package rem.client;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.renderpearl.api.textures.FilterMode;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.client.renderer.texture.DynamicTexture;
import net.minecraft.resources.Identifier;
import rem.api.Project.Transition;
import rem.api.Project.Wipe;

/** 在世界和歌词之间绘制一层低分辨率软遮罩。相同时间跳转到相同相位。 */
final class Transitions {
    private static final Identifier ID=Identifier.parse("rem_engine:transition");
    private static final int W=256, H=144;
    private DynamicTexture texture;
    private double phase=Double.NaN, aspect;
    private Wipe style;

    void close() {
        if(texture!=null) Minecraft.getInstance().getTextureManager().release(ID);
        texture=null;
    }

    void draw(GuiGraphicsExtractor g,Transition[] cues,double t) {
        if(cues==null) return;
        // 区间相交时优先保证最接近切点的遮罩完整。
        double u=1;
        Wipe selected=null;
        for(var cue:cues) {
            double d=(t-cue.cut())/cue.halfDuration();
            if(Math.abs(d)<Math.abs(u)) {
                u=d;
                selected=cue.style();
            }
        }
        if(selected==null) return;
        // 暗场直接提交一个矩形，避免每帧生成再上传 256×144 纹理。
        if(selected==Wipe.DUSK || selected==Wipe.FADE) {
            g.fill(0,0,g.guiWidth(),g.guiHeight(),color(selected,u,0,0,1,1));
            return;
        }
        double ratio=(double)g.guiWidth()/g.guiHeight();
        if(texture==null || phase!=u || style!=selected || aspect!=ratio) {
            phase=u;
            style=selected;
            aspect=ratio;
            NativeImage image=texture==null ? new NativeImage(W,H,false) : texture.getPixels();
            double radius=Math.hypot(ratio,1);
            for(int y=0;y<H;y++) {
                double v=(y+.5)*2/H-1;
                for(int x=0;x<W;x++) {
                    double h=(x+.5)*2/W-1;
                    image.setPixel(x,y,color(style,u,h,v,ratio,radius));
                }
            }
            if(texture==null) {
                texture=new DynamicTexture(()->"REM 转场",image) {
                    { sampler=RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR); }
                };
                Minecraft.getInstance().getTextureManager().register(ID,texture);
            } else texture.upload();
        }
        g.pose().pushMatrix();
        g.pose().scale((float)g.guiWidth()/W,(float)g.guiHeight()/H);
        g.blit(RenderPipelines.GUI_TEXTURED,ID,0,0,0,0,W,H,W,H,0xffffffff);
        g.pose().popMatrix();
    }

    static int color(Wipe style,double u,double x,double y,double aspect,double radius) {
        double dx=x*aspect, r=Math.sqrt(dx*dx+y*y)/radius;
        double order, spread, glow;
        int ground,edge;
        switch(style) {
            case FADE -> {
                double f=Math.clamp(1-Math.abs(u),0,1);
                return ((int)Math.round(255*f*f*(3-2*f))<<24)|0x030710;
            }
            case DAWN -> {
                // 沿地平线晕开，在房间与室外之间短暂保留同一层霞光。
                double horizon=y+.035-.066*Math.cos(4.25*dx+.63*u);
                double distance=Math.abs(horizon);
                double a=Math.clamp((1-Math.abs(u)*(1+.55*distance))/.97,0,1);
                // 在霞光最亮的几帧仍留一条随风弯曲的谱带。
                double gap=.041+.006*Math.cos(4.25*dx+.63*u);
                double d=horizon-gap*Math.clamp(Math.rint(horizon/gap),-2,2);
                double lines=Math.max(0,1-Math.abs(dx)*.8)/(1+24000*d*d);
                double head=dx-2.6*u;
                double warmth=.62/(1+14*horizon*horizon+1.5*dx*dx)+.47*lines
                        +.45/(1+26*head*head+90*horizon*horizon);
                int sky=blend(0x35415c,0xb47767,1-distance);
                return (int)Math.round(255*a*a*(3-2*a))<<24 | blend(sky,0xfff5cc,warmth);
            }
            case STAFF -> {
                // 单束斜光在切点展开成五根谱线，暗部保留蓝绿天空。
                double fan=Math.clamp(1+u*1.4,0,1);
                double mid=.23*x*(fan-1)+.045*Math.sin(4*x+u*2);
                double v=y-mid;
                double step=.009+.036*fan;
                double dist=v-step*Math.clamp(Math.rint(v/step),-2,2);
                glow=.12/(1+10*v*v)+.65/(1+24000*dist*dist)
                    +.54/(1+80*((x-u*1.7)*(x-u*1.7)+v*v));
                ground=0x102637;
                edge=0xffeac0;
                order=.5+.4*x;
                spread=.32;
            }
            case FIREFLIES, PETALS -> {
                boolean petal=style==Wipe.PETALS;
                double sx=dx*5+u*3+.54*Math.sin(3*y),sy=y*5+u*1.7+.29*Math.sin(4*dx);
                int i=(int)Math.floor(sx),j=(int)Math.floor(sy);
                double h=hash(i,j);
                double px=sx-i-.2-.6*h,py=sy-j-.2-.6*hash(j,i+91);
                double slant=px+(h>.5?py:-py)*.72;
                double d=petal?26*slant*slant+140*py*py:155*(px*px+py*py);
                glow=.08*(1-r)+(.18+.82*h)/(1+d*d);
                ground=petal?0x392437:0x132a2e;
                edge=petal?0xffc2cd:0xffdc8d;
                order=.5-.34*x+.12*y;
                spread=.35;
            }
            case PAGE -> {
                // 弯曲的纸边从右往左掠过，暖色折痕随页边移动。
                order=.5-.46*x+.035*y;
                spread=.76;
                double fold=x+u*1.55-.19*y-.09*(1-y*y);
                double seam=1/(1+fold*fold*55);
                double margin=Math.abs(fold+.40);
                double filigree=Math.max(0,1-60*Math.min(margin,Math.abs(margin-.038)));
                double grain=hash((int)((x+1)*W),(int)((y+1)*H));
                // 同一张弯曲谱纸上的成组细线，随折痕形变，给近景留下比例线索。
                double paper=y+.09*fold+.045*seam;
                double row=paper-.55*Math.rint(paper/.55);
                double staff=Math.abs(row)<.115 ? Math.max(0,1-95*Math.abs(row-.048*Math.rint(row/.048))) : 0;
                glow=.68-.17*r-.32*seam+.17/(1+100*(fold-.2)*(fold-.2))
                    -.29*filigree-.39*staff+.035*grain;
                ground=0xac674c;
                edge=0xfff3d1;
            }
            case RIPPLE -> {
                order=r;
                spread=.44;
                double wave=r-.32*u+.012*Math.sin(dx*9+y*6-4*u);
                double ring=.5+.5*Math.cos(wave*37);
                double crest=ring*ring*ring;
                glow=(.27+.52*crest*crest)*(1-r)+.09*ring+.16*(1-y);
                ground=0x09263f;
                edge=0xb3f4e7;
            }
            case STAR -> {
                // 十字星芒先照亮横纵轴，随后向四角铺开。
                order=.42*r+.58*Math.sqrt(Math.abs(x*y));
                spread=.35;
                double cross=Math.abs(dx*y);
                double sheen=1/(1+16*r*r);
                double rays=1/(1+110*cross+8*r*r);
                // 固定格点内的星尘只改变亮度，跳转时保持原位。
                double sx=dx*8, sy=y*8;
                int col=(int)Math.floor(sx),row=(int)Math.floor(sy);
                double seed=hash(col,row);
                double px=sx-col-.15-.7*seed,py=sy-row-.15-.7*hash(row+17,col);
                double dust=seed>.68 ? Math.max(0,1-85*(px*px+py*py)) : 0;
                glow=.04+.47*sheen+.65*rays+.42*dust*(1-Math.abs(u));
                ground=blend(0x241f53,0xaf8ecb,.82-.62*r+.12*y);
                edge=0xffebd0;
            }
            default -> {
                order=0;
                spread=0;
                glow=.56*(1-r)+.16*(1+y);
                ground=0x090b18;
                edge=0x252d4b;
            }
        }
        // 正向铺开再同向揭开，翻页缩短全遮挡时间。
        double delay=spread*(u<0 ? order : 1-order);
        double cover=style==Wipe.PAGE?.99:.94;
        double a=Math.clamp((1-Math.abs(u)-delay)/(cover-spread),0,1);
        a=a*a*(3-2*a);
        double f=4*a*(1-a);
        if(style==Wipe.FIREFLIES || style==Wipe.STAFF || style==Wipe.PETALS) f*=.06;
        if(style==Wipe.PAGE) f*=.28;
        if(style==Wipe.RIPPLE) f*=.65+.35*Math.cos(a*15);
        return ((int)Math.round(a*255)<<24) | blend(ground,edge,glow+(1-glow)*f);
    }

    private static double hash(int x,int y) {
        int n=x*73856093 ^ y*19349663;
        n=(n^(n>>>16))*0x45d9f3b;
        return (n>>>16)/65535.;
    }

    private static int blend(int base,int light,double value) {
        double f=Math.clamp(value,0,1);
        return channel(base,light,f,16) | channel(base,light,f,8) | channel(base,light,f,0);
    }

    private static int channel(int from,int to,double f,int bits) {
        int a=from>>bits&255,b=to>>bits&255;
        return (int)Math.round(a+(b-a)*f)<<bits;
    }
}
