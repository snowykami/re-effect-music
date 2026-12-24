package rem.client;

import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.renderer.RenderPipelines;
import net.minecraft.resources.Identifier;
import rem.api.Project;

import static java.lang.Math.*;
import static rem.api.Project.LetterStyle.*;

/** 以演出时间直接求值。字粒从笔画采样，定位或倒放不依赖上一帧。 */
record Lettering(GuiGraphicsExtractor g, Identifier id, Project.LetterArt art) {
    private static final int GOLD=0xffdb93, MILK=0xfff6dc, BLUE=0xaff6ff;

    private static double ease(double x) {
        x=clamp(x,0,1);
        return x*x*(3-2*x);
    }
    private static int tint(int color,double alpha) {
        return (int)round(255*clamp(alpha,0,1))<<24 | color;
    }
    private void star(double x,double y,double r,double alpha,int color) {
        if(r<.3 || alpha<.01) return;
        g.pose().pushMatrix();
        g.pose().translate((float)x,(float)y).scale((float)(r/5));
        g.fill(-1,-9,1,9,tint(color,alpha));
        g.fill(-6,-1,6,1,tint(color,alpha));
        g.pose().rotate(.7854f);
        g.fill(-3,-3,3,3,tint(color,alpha));
        g.pose().popMatrix();
    }
    private void strip(int x,int y,int u,int v,int w,int h,int color,double alpha) {
        if(w>0 && h>0 && alpha>.004)
            g.blit(RenderPipelines.GUI_TEXTURED,id,x,y,u,v,w,h,art.width(),336,tint(color,alpha));
    }
    void draw(Project.Caption line,double t,boolean panel,double enter,double exit) {
        float scale=min(g.guiWidth()/1920f,g.guiHeight()/1080f);
        g.pose().pushMatrix();
        g.pose().translate((g.guiWidth()-1920*scale)/2,(g.guiHeight()-1080*scale)/2).scale(scale);
        double alpha=enter*(1-ease(exit));
        var spans=line.spans();
        double age=t-spans[0][0];
        if(art.style()==INK) {
            double length=ease((age+.24)/.94);
            int pin=(int)art.layout()[0][0]+73;
            double low=0;
            for(var point:art.layout()) low=max(low,point[1]);
            int bottom=126+(int)((low-126)*length);
            g.fill(pin-1,126,pin+1,bottom,tint(GOLD,.68*alpha));
            star(pin,113,9,alpha,GOLD);
            star(pin,bottom+8,5,alpha,BLUE);
        }
        if(art.style()==WIND) {
            for(int k=0;k<58;k++) {
                double u=k/58., a=ease((age+.22-u*.78)/.35);
                star(990+710*u,384-71*u+9*sin(u*6-t*1.5),k%19==0?4:1.2,a*alpha*.77,GOLD);
            }
        }
        g.pose().pushMatrix();
        if(panel && (art.style()==WATER || art.style()==VERSE && art.layout()[0][1]>700)) g.pose().translate(0,-180);
        if(art.style()!=WORLD) {
            for(int i=0;i<spans.length;i++) letter(i,t,spans[i],enter,exit);
        }
        g.pose().popMatrix();
        // 译文独立留在下缘，不随主字移动。
        float sub=min(.52f,1450f/line.width());
        g.pose().pushMatrix();
        g.pose().translate(960,panel?810:996).scale(sub);
        strip(-line.width()/2,-48,0,160,line.width(),96,0xe5efff,.93*alpha);
        g.pose().popMatrix();
        g.pose().popMatrix();
    }

    private void letter(int i,double t,double[] span,double enter,double exit) {
        var mode=art.style();
        var slot=art.layout()[i];
        double age=t-span[0], duration=span[1]-span[0];
        double approach=ease((age+.35)/.35);
        double active=ease(age/.055)*(1-ease((age-duration+.04)/.20));
        double write=ease(age/min(.24,.76*duration));
        double vanish=mode==WATER?ease(exit*3):ease(exit);
        double x=slot[0], y=slot[1]-5*active;
        if(mode==WIND) {
            x+=15*sin(t*.65)+32*vanish;
            y+=5*sin(.98*t+i*.36)-22*vanish;
        }
        if(mode==WATER) y+=3*sin(1.6*t+i*.48);
        double a=enter*(1-vanish);
        double size=slot[2]*(1+.076*active);
        g.pose().pushMatrix();
        g.pose().translate((float)x,(float)y).scale((float)(size/120));
        // 先以淡墨提示下一个字。起音后沿阅读方向注入亮色，长音保持高亮。
        int cut=(int)round(160*write);
        int u=160*i;
        double faint=(.30*ease((age+.86)/.36)+.22*approach)*a;
        int ink=mode==WIND?GOLD:BLUE;
        if(mode==INK) {
            strip(-80,-80,u,0,160,cut,MILK,a);
            strip(-80,cut-80,u,cut,160,160-cut,MILK,faint);
        } else {
            strip(-80,-80,u,0,cut,160,MILK,a);
            strip(cut-80,-80,u+cut,0,160-cut,160,MILK,faint);
        }
        strip(-80,-80,u,0,160,160,ink,active*a);
        if(mode==WATER && write>0) {
            // 将倒影分成窄带，水纹沿着整行传播。
            for(int k=0;k<12;k++) {
                int shift=(int)round((2+k*.58)*sin(i*.78+k*.91-t*3.2));
                strip(shift-80,76+k*5,u,266+5*k,160,5,BLUE,.56*write*a*(1-k/14.));
            }
        }
        g.pose().popMatrix();
        if(mode==WATER && age>=0 && age<.88) {
            double radius=68*(1-pow(1-age/.88,2));
            for(int j=0;j<42;j++) {
                double angle=j*PI/21;
                star(x+radius*cos(angle),y+42+radius*.115*sin(angle),
                        1.4,(1-age/.88)*a*.74,BLUE);
            }
        }
        if(active>0) {
            double p=clamp(age/duration,0,1);
            if(mode==INK) star(x+size*.62,y+size*(p-.5),6,active*a,GOLD);
            else star(x+size*(p-.5),y+size*.64,6,active*a,mode==WIND?BLUE:GOLD);
        }
        // 笔画的落点和散开的起点相同，不在换字时重置随机数。
        if(age<-.44 || age>.42 && (exit<=0 || mode==WATER)) return;
        int j=0;
        int[] dust=art.dust()[i];
        for(int k=0;k<dust.length;k+=max(1,dust.length/24)) {
            int point=dust[k];
            double seed=++j*2.4+i*1.7;
            double p=ease((age+.34-.09*sin(seed))/.39);
            double v=exit>0?vanish:1-p;
            double light=exit>0?sin(PI*v):sin(PI*p);
            if(light<.01) continue;
            double dx=(point%160-80)*size/120,dy=(point/160-80)*size/120;
            if(mode==INK) {
                dx+=v*(art.layout()[0][0]+73-x+14*cos(seed));
                dy+=v*(-45+22*sin(seed));
            } else if(mode==WIND) {
                dx+=v*(exit>0?1:-1)*(106+65*cos(seed));
                dy+=v*38*sin(seed+v*3)-30*v;
            } else if(mode==VERSE) {
                dy+=v*(exit>0?-28:28);
            } else {
                dx+=v*66*cos(seed);
                dy+=v*(exit>0?-96:58)+v*32*sin(seed);
            }
            star(x+dx,y+dy,1.7+.9*cos(seed),enter*light,j%3==0?GOLD:BLUE);
        }
    }
}
