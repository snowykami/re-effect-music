package rem.client;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import rem.api.Project;

import static java.lang.Math.*;

/** 片头星光书签。图集分区见 captions.title_card，所有相位按演出秒数求值。 */
final class Bookmark {
    private final GuiGraphicsExtractor g;
    private final Identifier id;
    private final Project.TitleMotion layout;
    private final int w,h,strip;

    Bookmark(GuiGraphicsExtractor g,Identifier id,Project.TitleCard card) {
        this.g=g;
        this.id=id;
        layout=card.motion();
        w=card.width();
        h=card.height();
        strip=160+96*layout.rows().length;
    }

    private static double ease(double u) {
        u=clamp(u,0,1);
        return u*u*(3-2*u);
    }

    private void part(int x,int y,int u,int v,int width,int height,double alpha) {
        int opacity=(int)round(255*clamp(alpha,0,1));
        if(opacity==0 || width<=0 || height<=0) return;
        g.blit(RenderPipelines.GUI_TEXTURED,id,x,y,u,v,width,height,w,strip+192,opacity<<24|0xffffff);
    }

    private void ornament(int u,int width,double x,double y,double scale,double alpha) {
        if(scale<.01 || alpha<=0) return;
        g.pose().pushMatrix();
        g.pose().translate((float)x,(float)y).scale((float)scale);
        part(-width/2,-34,u,strip+6,width,68,alpha);
        g.pose().popMatrix();
    }

    void draw(double age,double left,double accentAge) {
        double pulse=.5+.5*sin(3.15*age);
        double pin=ease(age/.24)*ease(left/.19);
        double stem=ease((age-.06)/.46)*ease((left-.09)/.37);
        double collapse=ease((.31-left)/.17);
        part(0,0,0,0,58,119,pin*(1-collapse));
        ornament(0,80,34,74,.95*ease(left/.14),pin*collapse);
        part(0,119,0,119,58,(int)round((h-119)*stem),pin);
        ornament(80,80,34,74,1.4+.36*pulse,.34*pin);

        // 展开时只对前沿分带淡入，停留期间整行一次绘制。
        double reveal=ease((age-.30)/.60), title=ease((left-.22)/.30);
        int end=75+layout.titleWidth()+14;
        if(reveal>=1) part(58,0,58,0,end-58,156,title);
        else if(reveal>0) {
            double edge=58+(end-58+80)*reveal;
            int solid=max(58,(int)edge-80);
            part(58,0,58,0,solid-58,156,title);
            for(int x=solid;x<min(end,edge);x+=5)
                part(x,0,x,0,min(5,end-x),156,title*ease((edge-x)/80));
            ornament(0,80,edge-40,74,.46,.82*sin(PI*reveal)*title);
        }

        int cx=w-109;
        double line=ease((age-.60)/.48)*ease((left-.22)/.30);
        int length=(int)round((cx-106)*line);
        part(40,133,40,strip+77,length,15,pin);
        double glint=ease((age-2.45)/1.45);
        ornament(80,80,49+(cx-118)*glint,140,.72,sin(PI*glint)*pin);

        // 落星触线后轻弹，两圈水纹错时舒展。
        double drop=ease((age-.70)/.40);
        double impact=age-1.10;
        double back=ease(impact/.30);
        double show=ease((age-.70)/.22)*ease((left-.32)/.23);
        // 主星在琴音起拍时上扬，伴星错相漂浮，余波沿横线向两侧扩散。
        double floatIn=ease(impact/.36);
        double beat=ease(accentAge/.085)*(1-ease((accentAge-.085)/.40))*floatIn;
        double drift=sin(4.1*impact)*floatIn;
        double starY=44+96*drop-27*back-5*drift-10*beat;
        ornament(0,80,cx,starY,1+.09*pulse+.22*sin(PI*back)+.23*beat,show);
        ornament(80,80,cx-30-5*drift,92+7*drift-4*beat,.58+.24*beat,show*(.55+.45*pulse));
        ornament(80,80,cx+32+5*drift,76-6*drift-5*beat,.82+.13*drift,show*(1-.45*pulse));
        ornament(160,160,cx,140,(.91+.09*drift)*ease(impact/.52),.69*show);
        ornament(160,160,cx,140,(.57-.08*drift)*ease((impact-.10)/.48),show);
        double wave=ease(accentAge/.64);
        ornament(160,160,cx,140,.18+1.19*wave,show*floatIn*ease(accentAge/.05)*(1-wave));
        ornament(320,40,cx,140,1,show*ease(impact/.08));

        for(int i=0;i<layout.rows().length;i++) {
            double enter=ease((age-.90-i*.14)/.38);
            double exit=ease((left-.42+i*.075)/.27);
            int y=layout.rows()[i]-48+(int)round(10*(1-enter));
            part(58,y,58,160+96*i,w-58,96,enter*exit);
        }
        // 白色字形蒙版只扫过出品方，不照亮透明背景。
        int width=layout.studioWidth();
        if(width>0 && age>2 && age<3) {
            int center=(int)round((width+128)*(age-2))-64;
            for(int x=max(0,center-64);x<min(width,center+64);x+=8)
                part(layout.column()+x,layout.rows()[2]-44,12+x,strip+92,min(8,width-x),88,
                        .52*ease(1-abs(x-center)/64.));
        }
    }
}
