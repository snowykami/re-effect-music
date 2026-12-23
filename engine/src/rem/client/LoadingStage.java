package rem.client;

import com.google.gson.Gson;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.textures.FilterMode;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Random;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import net.minecraft.util.Util;
import static java.lang.Math.*;

/** 世界加载期间不依赖场景、光影或演出时钟。琴体采样来自 experiments/stage-loading.html。 */
public final class LoadingStage {
    private static final Identifier ID=Identifier.parse("rem_engine:loading_stage");
    private static final int[] COLORS={0x69f7ff,0xa5bcff,0xeda2ff,0xffd888,0xfffaff};
    private record Point(int x,int y,int color,double angle,double radius,double start) {}
    private final Point[] points;
    private final NativeImage sky;
    private final DynamicTexture texture;
    private final long start=Util.getMillis();
    private long last=start-33;
    private double progress;

    public static LoadingStage open() {
        try(var data=LoadingStage.class.getResourceAsStream("/rem-loading/piano.json");
            var image=LoadingStage.class.getResourceAsStream("/rem-loading/sky.png")) {
            if(data==null || image==null) return null;
            int[][] rows=new Gson().fromJson(new InputStreamReader(data,StandardCharsets.UTF_8),int[][].class);
            return new LoadingStage(rows,NativeImage.read(image));
        } catch(java.io.IOException | RuntimeException e) {
            System.err.println("REM 舞台加载页不可用："+e);
            return null;
        }
    }
    private LoadingStage(int[][] rows,NativeImage image) {
        var rng=new Random(1337);
        points=new Point[rows.length];
        for(int i=0;i<rows.length;i++) {
            var p=rows[i];
            points[i]=new Point(p[0],p[1],COLORS[p[2]],rng.nextDouble()*2*PI,
                240+610*rng.nextDouble(),(585-p[1])*.016+1.55*rng.nextDouble());
        }
        sky=image;
        texture=new DynamicTexture(()->"REM 舞台加载",new NativeImage(960,540,false)) {
            { sampler=RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR); }
        };
        Minecraft.getInstance().getTextureManager().register(ID,texture);
    }
    public void close() {
        Minecraft.getInstance().getTextureManager().release(ID);
        sky.close();
    }
    private static double ease(double x) {
        x=clamp(x,0,1);
        return x*x*(3-2*x);
    }
    // 小范围加色光斑，整屏合并为一次纹理上传。
    private void dot(double x,double y,int color,double gain) {
        int cx=(int)round(x*.6),cy=(int)round(y*.6);
        if(cx<2||cx>=958||cy<2||cy>=538||gain<.01) return;
        var pixels=texture.getPixels();
        for(int j=-2;j<=2;j++) for(int i=-2;i<=2;i++) {
            double v=gain/(1+5*(i*i+j*j));
            int bg=pixels.getPixel(cx+i,cy+j);
            int r=min(255,(bg>>16&255)+(int)(v*(color>>16&255)));
            int g=min(255,(bg>>8&255)+(int)(v*(color>>8&255)));
            int b=min(255,(bg&255)+(int)(v*(color&255)));
            pixels.setPixel(cx+i,cy+j,0xff000000|r<<16|g<<8|b);
        }
    }
    private void paint(double t,double phase) {
        texture.getPixels().copyFrom(sky);
        double fall=ease(phase/1.6);
        if(fall<1) {
            for(int i=0;i<22;i++) {
                dot(800,175+390*fall-i*2,COLORS[0],(1-i/22.)*(1-fall));
                dot(800+i-11,175+390*fall,COLORS[4],(1-abs(i-11)/11.)*(1-fall));
            }
        }
        for(int i=0;i<5;i++) {
            double u=(t*.25+i*.2)%1;
            double r=610*pow(u,.74);
            for(int j=0;j<380;j++) {
                double a=j*2*PI/380+t*.06;
                dot(800+r*cos(a),565+.14*r*sin(a),COLORS[i%3],.44*sin(PI*u));
            }
        }
        for(var p:points) {
            double u=ease((phase-p.start)/3.4);
            if(u==0) continue;
            double q=1-u, a=p.angle+q*1.7;
            double x=p.x+q*p.radius*cos(a),y=p.y+q*(.6*p.radius*sin(a)-115);
            double light=ease(3*u)*(.84+.22*sin(p.angle+2*t));
            dot(x,y,p.color,light);
            if(u==1 && p.angle<2.2) dot(x+6*sin(2*t+y),598+(585-y)*.24,p.color,light*.22);
        }
        if(phase>6) for(int i=0;i<39;i++) {
            double age=(phase-6+max(0,t-4)-i*.064)%4;
            if(age>=0 && age<.7) dot(608+i*7,395+i*1.23-age*72,COLORS[3],2*(1-age/.7));
        }
        texture.upload();
    }
    public void draw(GuiGraphicsExtractor g,float raw) {
        long now=Util.getMillis();
        // 进度来自服务端，短暂平滑突跳。等待客户端就绪时继续播放涟漪。
        if(now-last>=33) {
            progress+=max(0,clamp(raw,0,1)-progress)*(1-exp(-(now-last)/180.));
            paint((now-start)*.001,13.5*progress);
            last=now;
        }
        int w=g.guiWidth(),h=g.guiHeight(),cx=w/2;
        int height=min(h,w),width=height*16/9;
        g.fill(0,0,w,h,0xff050919);
        g.blit(RenderPipelines.GUI_TEXTURED,ID,cx-width/2,(h-height)/2,0,0,width,height,960,540,960,540,-1);
        int y=(h-height)/2+height*87/100,span=height/4;
        int end=cx-span+(int)round(2*span*progress);
        g.fill(cx-span,y,cx+span,y+1,0xff334061);
        g.fill(cx-span,y,end,y+1,0xff9beaff);
        g.fill(end-1,y-1,end+1,y+2,0xffffffff);
        var font=Minecraft.getInstance().font;
        String status=progress<.12?"正在唤醒星光":progress<.55?"正在搭建场景":progress<.82?"正在点亮琴键":progress<.99?"正在汇聚星尘":"正在进入舞台";
        g.centeredText(font,status,cx,y-max(15,height/12),0xffeff6ff);
        g.centeredText(font,round(progress*100)+"%",cx,y+6,0xffbdd5fe);
    }
}
