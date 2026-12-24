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
import rem.api.Project;
import rem.api.Project.Caption;

final class Captions {
    private final Identifier id;
    private final boolean secondary;
    Captions(boolean secondary) {
        this.secondary=secondary;
        id=Identifier.parse(secondary?"rem_engine:caption_secondary":"rem_engine:caption");
    }
    private String current;
    void close() {
        if(current!=null) Minecraft.getInstance().getTextureManager().release(id);
        current=null;
    }
    private boolean texture(String png) {
        if(current==png) return true;
        try {
            var pixels=NativeImage.read(Base64.getDecoder().decode(png));
            Minecraft.getInstance().getTextureManager().register(id,new DynamicTexture(()->"REM 字幕",pixels) {
                { sampler=RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR); }
            });
            current=png;
            return true;
        } catch(java.io.IOException | IllegalArgumentException e) { return false; }
    }
    // 与主字幕共用纹理槽，署名只占开场歌词之前的留白。
    boolean title(GuiGraphicsExtractor g,Project.Show show,String track,double t,boolean panel) {
        var card=show.titleCard(track);
        if(card==null || t<=card.start() || t>=card.end() || !texture(card.png())) return false;
        double alpha=fade((t-card.start())/.55)*fade((card.end()-t)/.55);
        int w=card.width(),h=card.height();
        float scale=Math.min(g.guiHeight()/2160f,g.guiWidth()*.38f/w);
        float bottom=panel?.77f:.926f;
        g.pose().pushMatrix();
        g.pose().translate(g.guiWidth()*.045f,g.guiHeight()*bottom-scale*h).scale(scale);
        if(card.motion()==null)
            g.blit(RenderPipelines.GUI_TEXTURED,id,0,0,0,0,w,h,w,h,(int)(255*alpha)<<24|0xffffff);
        else new Bookmark(g,id,card).draw(t-card.start(),card.end()-t,show.titleAccentAge(t));
        g.pose().popMatrix();
        return true;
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
    // 两条词轴独立换行，使用全曲最大行宽限制放大倍率，避免换行时上下跳动。
    static float scale(GuiGraphicsExtractor g,Project.Show show) {
        float scale=g.guiHeight()/2240f*show.captionScale();
        if(show.captionScale()<=1) return scale;
        int widest=1;
        if(show.captions()!=null) for(var line:show.captions()) widest=Math.max(widest,line.width());
        if(show.secondaryCaptions()!=null) for(var line:show.secondaryCaptions()) widest=Math.max(widest,line.width());
        return Math.min(scale,g.guiWidth()*.78f/widest);
    }
    void draw(GuiGraphicsExtractor g,Caption[] lines,double t,boolean panel,float baseScale,String track) {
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
            var art=line.art();
            if(art!=null && art.track().equals(track)) {
                if(i+1==lines.length) out=1.36;
                if(t>end+out) return;
                if(texture(art.png())) {
                    new Lettering(g,id,art).draw(line,t,panel,fade(1+(t-start)/Math.max(.001,in)),
                            (t-end)/Math.max(.001,out));
                    return;
                }
            }
            if(t>end+out) return;
            if(!texture(line.png())) return;
            int w=line.width();
            float scale=Math.min(g.guiWidth()*.78f/w,baseScale);
            float y=panel?7:g.guiHeight()*.947f-216*baseScale;
            if(secondary) {
                y+=126*baseScale;
                scale*=.81f;
            }
            double x=cursor(spans,t);
            int cut=t>=end?w:(int)x;
            double visibility=t<start?fade(1+(t-start)/in):t>end?fade(1-(t-end)/out):1;
            int opacity=(int)Math.round(255*visibility);
            g.pose().pushMatrix();
            g.pose().translate((g.guiWidth()-w*scale)/2,y).scale(scale);
            if(cut>0) g.blit(RenderPipelines.GUI_TEXTURED,id,0,0,0,0,cut,120,w,216,opacity<<24|0xa6efea);
            if(cut<w) g.blit(RenderPipelines.GUI_TEXTURED,id,cut,0,cut,0,w-cut,120,w,216,opacity<<24|0xfffaf3);
            if(!secondary) {
                g.blit(RenderPipelines.GUI_TEXTURED,id,0,120,0,120,w,96,w,216,opacity<<24|0xe0e8f4);
                trace(g,spans,t,opacity);
            }
            g.pose().popMatrix();
            return;
        }
    }
}
