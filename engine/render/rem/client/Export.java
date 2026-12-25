package rem.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.buffers.GpuBuffer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.TextureAtlas;

/** 按演出帧号采集含字幕的主颜色缓冲。 */
public final class Export {
    static final int total=Integer.getInteger("rem.frames",0);
    static final double start=Double.parseDouble(System.getProperty("rem.outputStart","0"));
    static final int width=Integer.getInteger("rem.width",1920),height=Integer.getInteger("rem.height",1080);
    static final int fps=Integer.getInteger("rem.fps",60);
    static final boolean hdr=Boolean.getBoolean("rem.hdr");
    static final int pixelBytes=hdr?8:4;
    static final double[] stills=System.getProperty("rem.stills")==null?null:
        java.util.Arrays.stream(System.getProperty("rem.stills").split(",")).mapToDouble(Double::parseDouble).toArray();
    static int issued,written;
    static int warmup=Integer.getInteger("rem.warmup",0);
    // 对齐整帧起点，避免分段加法的舍入误差改变音符边界。
    static double timeAt(int offset) {
        if(stills!=null) return stills[offset];
        double frame=start*fps;
        if(Math.abs(frame-Math.round(frame))<1e-8) return (Math.round(frame)+offset)/(double)fps;
        return start+offset/(double)fps;
    }
    public static int seekTicks=-1;
    private static int lastTick=-1;
    private static void textures(Minecraft mc,double time) {
        int tick=(int)Math.floor(time*20+1e-8);
        if(lastTick==tick) return;
        var atlas=(TextureAtlas)mc.getTextureManager().getTexture(TextureAtlas.LOCATION_BLOCKS);
        seekTicks=lastTick>=0 && tick==lastTick+1 ? -1 : tick;
        try {
            atlas.cycleAnimationFrames();
            lastTick=tick;
        } finally {
            seekTicks=-1;
        }
    }
    static long ready,firstFrame,lastUpdate,copyNs,writerNs;
    private static int chunks=-1;
    private static long stableSince;
    private static boolean settled;
    public static boolean hidden;
    static Encoder writer;
    static final java.util.ArrayDeque<GpuBuffer> pool=new java.util.ArrayDeque<>();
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
                textures(mc,timeAt(-warmup));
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
                    hidden=org.lwjgl.sdl.SDLVideo.SDL_HideWindow(window.handle());
                System.out.println("REM hidden "+hidden);
                return;
            }
            if(!settled) {
                long now=System.nanoTime();
                int loaded=mc.level.getChunkSource().getLoadedChunksCount();
                if(loaded!=chunks || !mc.levelRenderer.hasRenderedAllSections()) {
                    chunks=loaded;
                    stableSince=now;
                }
                if(now<ready || now-stableSince<1_000_000_000L) {
                    if(now-ready>60_000_000_000L)
                        throw new IllegalStateException("场景区块加载超时，请检查视距和地图");
                    return;
                }
                settled=true;
                System.out.println("REM scene ready chunks="+chunks);
            }
            // 逐帧恢复时域历史，预热画面不提交编码器。
            if(warmup>0) {
                if(Math.abs(d.now.seconds()-timeAt(-warmup))<.000001) {
                    warmup--;
                    textures(mc,timeAt(-warmup));
                    d.clock.seek(timeAt(-warmup));
                }
                return;
            }
            if(writer==null) {
                writer=new Encoder(width,height,fps,System.getProperty("rem.codec"));
            }
            if(written==total) {
                done=true;
                writer.finish();
                pool.forEach(GpuBuffer::close);
                System.out.println("REM exported "+written);
                mc.stop();
                return;
            }
            if(issued==total || issued-written>=4 || mc.gui.screen()!=null) return;
            double time=timeAt(issued);
            if(Math.abs(d.now.seconds()-time)>.000001) return;
            var target=mc.gameRenderer.mainRenderTarget();
            var texture=target.getColorTexture();
            if(target.width!=width || target.height!=height || texture.getFormat().blockSize()!=pixelBytes)
                throw new IllegalStateException("导出画面尺寸或颜色格式错误 "+target.width+"x"+target.height+" bytes="+texture.getFormat().blockSize());
            var device=RenderSystem.getDevice();
            var buffer=pool.isEmpty()?device.createBuffer(()->"REM readback",
                GpuBuffer.USAGE_COPY_DST|GpuBuffer.USAGE_MAP_READ,(long)pixelBytes*width*height):pool.removeFirst();
            int number=issued++;
            device.createCommandEncoder().copyTextureToBuffer(texture,buffer,0L,()->{
                if(done) return;
                try {
                    if(written!=number) throw new IllegalStateException("回读帧序错误 "+number);
                    long before=System.nanoTime();
                    byte[] pixels=writer.acquire();
                    long acquired=System.nanoTime();
                    int stride=width*pixelBytes;
                    try(var view=buffer.map(true,false)) {
                        var data=view.data();
                        for(int row=0,dst=0,src=(height-1)*stride;row<height;row++,dst+=stride,src-=stride)
                            data.get(src,pixels,dst,stride);
                    }
                    pool.addLast(buffer);
                    copyNs+=System.nanoTime()-acquired;
                    writerNs+=acquired-before;
                    writer.submit(pixels);
                    if((written+1)%300==0) {
                        System.out.printf(java.util.Locale.ROOT,"REM ms/frame readback %.3f queueWait %.3f%n",copyNs/3e8,writerNs/3e8);
                        copyNs=writerNs=0;
                    }
                    if(++written%300==0 || written==1) System.out.println("REM frames "+written+"/"+total);
                    progress(mc);
                } catch(Throwable error) {
                    fail(mc,error);
                }
            },0);
            if(issued<total) {
                textures(mc,timeAt(issued));
                if(stills==null) d.clock.seek(timeAt(issued));
                else {
                    // 跳转后重新等待周围区块和光影稳定。
                    d.seek(timeAt(issued));
                    settled=false;
                    ready=stableSince=System.nanoTime();
                }
            }
        } catch(Throwable e) {
            fail(mc,e);
        }
    }
    private static void fail(Minecraft mc,Throwable e) {
        done=true;
        if(writer!=null) writer.abort();
        e.printStackTrace();
        mc.stop();
    }
}
