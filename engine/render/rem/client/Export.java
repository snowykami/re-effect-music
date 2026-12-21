package rem.client;

import com.replaymod.render.*;
import com.replaymod.render.rendering.*;
import com.replaymod.render.frame.BitmapFrame;
import com.replaymod.render.hooks.EntityRendererHandler.IEntityRenderer;
import com.replaymod.render.utils.ByteBufferPool;
import com.replaymod.lib.de.johni0702.minecraft.gui.utils.lwjgl.Dimension;
import java.util.Map;
import java.io.File;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import org.lwjgl.system.MemoryUtil;
import rem.export.WriterAccess;

/** 仅导出实例加载。以演出帧号驱动 REM，连同歌词交给 Replay 的编码器。 */
public final class Export {
    static final int total=Integer.getInteger("rem.frames",0);
    static final double start=Double.parseDouble(System.getProperty("rem.start","0"));
    static final int width=Integer.getInteger("rem.width",1920),height=Integer.getInteger("rem.height",1080);
    static final int fps=Integer.getInteger("rem.fps",60);
    static int issued,written;
    static long ready,firstFrame,lastUpdate,copyNs,writerNs;
    static VideoRenderer renderer;
    static FFmpegWriter writer;
    static boolean done;
    // 只写系统标题栏和日志，不进入截图或字幕层。
    private static void progress(Minecraft mc) {
        long now=System.nanoTime();
        if(written==1) firstFrame=now;
        if(written!=total && now-lastUpdate<1_000_000_000L) return;
        lastUpdate=now;
        double rate=(written-1)/Math.max(.001,(now-firstFrame)*1e-9);
        int left=(int)Math.ceil((total-written)/Math.max(.01,rate));
        int filled=(int)(20L*written/total);
        String status=String.format(java.util.Locale.ROOT,"导出 [%s%s] %.1f%%  %d/%d 帧  ",
            "█".repeat(filled),"░".repeat(20-filled),100.*written/total,written,total);
        status+=written==total?"正在收尾":written==1?"估算中":
            String.format(java.util.Locale.ROOT,"%.1f 帧/秒  预计剩余 %02d:%02d",rate,left/60,left%60);
        if(!Boolean.getBoolean("rem.background"))
            org.lwjgl.sdl.SDLVideo.SDL_SetWindowTitle(mc.getWindow().handle(),"REM · "+status);
        System.out.println("REM progress "+status);
    }
    public static void frame() {
        var d=Director.active;
        if(done || d==null) return;
        var mc=Minecraft.getInstance();
        try {
            // 导出时收起误开的界面，下一次渲染仍采集同一演出时刻。
            var screen=mc.gui.screen();
            if(screen instanceof net.minecraft.client.gui.screens.PauseScreen
                    || screen instanceof net.minecraft.client.gui.screens.inventory.InventoryScreen
                    || screen instanceof net.minecraft.client.gui.screens.ChatScreen) {
                mc.gui.setScreen(null);
                return;
            }
            if(d.waiting) return;
            if(ready==0) {
                d.audio(-1);
                mc.gui.setScreen(null);
                // macOS 会把带标题栏的窗口压到桌面可用高度。
                var window=mc.getWindow();
                if(window.getWidth()!=width || window.getHeight()!=height) {
                    double scale=(double)window.getWidth()/window.getScreenWidth();
                    org.lwjgl.sdl.SDLVideo.SDL_SetWindowBordered(window.handle(),false);
                    org.lwjgl.sdl.SDLVideo.SDL_SetWindowSize(window.handle(),
                        (int)Math.round(width/scale),(int)Math.round(height/scale));
                }
                ready=System.nanoTime()+4_000_000_000L;
                if(Boolean.getBoolean("rem.background"))
                    System.out.println("REM hidden "+org.lwjgl.sdl.SDLVideo.SDL_HideWindow(window.handle()));
                return;
            }
            if(System.nanoTime()<ready) return;
            if(renderer==null) {
                String codec=Boolean.getBoolean("rem.lossless")
                    ? "libx264rgb -preset veryfast -qp 0 -pix_fmt rgb24"
                    : "libx264 -preset veryfast -crf 15 -pix_fmt yuv420p";
                if(width==2560 && fps==60) {
                    codec="libx264 -preset medium -b:v 50M -maxrate 65M -bufsize 100M -g 120 -pix_fmt yuv420p"
                        +" -vf scale=out_color_matrix=bt709 -colorspace bt709 -color_primaries bt709 -color_trc bt709";
                } else if(width==3840 && fps==120) {
                    codec=(Boolean.getBoolean("rem.videotoolbox") ? "hevc_videotoolbox" : "libx265 -preset fast")
                        +" -b:v 50M -maxrate 60M -bufsize 60M -g 240 -tag:v hvc1 -pix_fmt yuv420p"
                        +" -vf scale=out_color_matrix=bt709 -colorspace bt709 -color_primaries bt709 -color_trc bt709";
                }
                var settings=new RenderSettings(RenderSettings.RenderMethod.DEFAULT,RenderSettings.EncodingPreset.MP4_CUSTOM,
                    width,height,fps,30000000,new File(mc.gameDirectory,"picture.mp4"),false,false,false,false,false,null,
                    360,180,false,false,false,RenderSettings.AntiAliasing.NONE,System.getProperty("rem.ffmpeg"),
                    "-f rawvideo -pix_fmt rgba -s %dx%d -r %d -i - -an -c:v %s picture.mp4".formatted(width,height,fps,codec),true);
                renderer=new VideoRenderer(settings,null,null);
                writer=((WriterAccess)renderer).remWriter();
                // 机位由 REM 驱动，解绑默认世界采集钩子，保留双语字幕合成层。
                var handler=((IEntityRenderer)(Object)mc.gameRenderer).replayModRender_getHandler();
                if(handler!=null) handler.close();
            }
            if(renderer.hasFailed()) throw new IllegalStateException("Replay 导出失败");
            if(written==total) {
                done=true;
                writer.close();
                System.out.println("REM exported "+written);
                mc.stop();
                return;
            }
            if(issued==total || mc.gui.screen()!=null) return;
            double time=start+issued/(double)fps;
            if(Math.abs(d.now.seconds()-time)>.000001) return;
            int number=issued++;
            Screenshot.takeScreenshot(mc.gameRenderer.mainRenderTarget(),image->{
                try(image) {
                    int w=image.getWidth(),h=image.getHeight();
                    if(w!=width || h!=height || written!=number)
                        throw new IllegalStateException("帧序或分辨率错误 "+number+" "+written+" "+w+"x"+h);
                    long before=System.nanoTime();
                    var pixels=ByteBufferPool.allocate(w*h*4);
                    MemoryUtil.memCopy(image.getPointer(),MemoryUtil.memAddress(pixels),w*h*4L);
                    long copied=System.nanoTime();
                    writer.consume(Map.of(Channel.BRGA,new BitmapFrame(number,new Dimension(w,h),4,pixels)));
                    copyNs+=copied-before;
                    writerNs+=System.nanoTime()-copied;
                    if((written+1)%300==0) {
                        System.out.printf(java.util.Locale.ROOT,"REM ms/frame copy %.3f writer %.3f%n",copyNs/3e8,writerNs/3e8);
                        copyNs=writerNs=0;
                    }
                    if(++written%300==0 || written==1) System.out.println("REM frames "+written+"/"+total);
                    progress(mc);
                }
            });
            if(issued<total) d.clock.seek(start+issued/(double)fps);
        } catch(Throwable e) {
            done=true;
            e.printStackTrace();
            mc.stop();
        }
    }
}
