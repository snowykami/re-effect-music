package rem.client;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.textures.FilterMode;
import java.util.Base64;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import rem.api.Project.Caption;

final class Captions {
    private static final Identifier ID=Identifier.parse("rem_engine:caption");
    private Caption current;
    void close() {
        if(current!=null) Minecraft.getInstance().getTextureManager().release(ID);
        current=null;
    }
    private static double fade(double u) {
        u=Math.clamp(u,0,1);
        return u*u*(3-2*u);
    }
    private static double cursor(double[][] spans,double t) {
        double x=spans[0][2];
        for(var s:spans) {
            if(t<s[0]) break;
            x=s[2]+(s[3]-s[2])*Math.clamp((t-s[0])/(s[1]-s[0]),0,1);
        }
        return x;
    }
    // 用过去 300 ms 的音节位置重建光痕，暂停和拖动时无需缓存。
    private static void trace(GuiGraphicsExtractor g,double[][] spans,double t,int opacity) {
        if(t<spans[0][0]) return;
        double head=cursor(spans,t);
        for(int i=24;i>=0;i--) {
            double f=i/24., past=t-.30*f;
            if(past<spans[0][0]) continue;
            double x=cursor(spans,past);
            if(i>0 && head-x<6) continue;
            int r=i==0?6:3;
            int color=i==0?0xffe4a6:0x9ce9ee;
            g.pose().pushMatrix();
            g.pose().translate((float)x,121+(float)(f*6*Math.sin(13*t-5*f))).rotate(.7854f);
            if(i==0) g.fill(-10,-10,10,10,(opacity/5)<<24|color);
            g.fill(-r,-r,r,r,(int)(opacity*(1-f))<<24|color);
            g.pose().popMatrix();
        }
    }
    void draw(GuiGraphicsExtractor g,Caption[] lines,double t,boolean panel) {
        if(lines==null) return;
        for(int i=lines.length-1;i>=0;i--) {
            var line=lines[i];
            var spans=line.spans();
            // 相邻歌词只在实际留白中淡入淡出，连唱时准确换行。
            double start=spans[0][0];
            if(t<start-.24) continue;
            double in=.24, out=.32;
            if(i>0) {
                var previous=lines[i-1].spans();
                in=Math.clamp((start-previous[previous.length-1][1])*.5,0,.24);
            }
            if(t<start-in) continue;
            double end=spans[spans.length-1][1];
            if(i+1<lines.length) out=Math.clamp((lines[i+1].spans()[0][0]-end)*.5,0,.32);
            if(t>end+out) return;
            if(current!=line) {
                try {
                    var pixels=NativeImage.read(Base64.getDecoder().decode(line.png()));
                    Minecraft.getInstance().getTextureManager().register(ID,new DynamicTexture(()->"REM 歌词",pixels) {
                        { sampler=RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR); }
                    });
                    current=line;
                } catch(java.io.IOException | IllegalArgumentException e) { return; }
            }
            int w=line.width();
            float scale=Math.min(g.guiWidth()*.78f/w,g.guiHeight()/2240f);
            float y=panel?7:g.guiHeight()*.947f-216*scale;
            double x=cursor(spans,t);
            int cut=t>=end?w:(int)x;
            double visibility=t<start?fade(1+(t-start)/in):t>end?fade(1-(t-end)/out):1;
            int opacity=(int)Math.round(255*visibility);
            g.pose().pushMatrix();
            g.pose().translate((g.guiWidth()-w*scale)/2,y).scale(scale);
            if(cut>0) g.blit(RenderPipelines.GUI_TEXTURED,ID,0,0,0,0,cut,120,w,216,opacity<<24|0xa6efea);
            if(cut<w) g.blit(RenderPipelines.GUI_TEXTURED,ID,cut,0,cut,0,w-cut,120,w,216,opacity<<24|0xfffaf3);
            g.blit(RenderPipelines.GUI_TEXTURED,ID,0,120,0,120,w,96,w,216,opacity<<24|0xe0e8f4);
            trace(g,spans,t,opacity);
            g.pose().popMatrix();
            return;
        }
    }
}
