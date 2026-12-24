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
        float sub=min(.76f,1450f/line.width());
        g.pose().pushMatrix();
        g.pose().translate(960,art.style()==VERSE && art.layout()[0][1]<300?250:panel?810:965).scale(sub);
        strip(-line.width()/2,-48,0,160,line.width(),96,0xe5efff,.93*alpha);
        g.pose().popMatrix();
        g.pose().popMatrix();
    }

    // 在 160 格字图中只细分正在移动的半个字宽渐变，前后两段各画一次。
    private double sweep(int i,boolean vertical,double progress,double ratio,
                       int color,double alpha,double dim) {
        int u=160*i;
        int[] bounds=art.inkBounds()==null?null:art.inkBounds()[i];
        int first=bounds==null?20:bounds[0], last=bounds==null?140:bounds[1];
        double feather=min(60/ratio,(last-first)*.65);
        double front=first+progress*(last-first+feather);
        int left=progress<=0?0:progress>=1?160:(int)max(0,floor(front-feather));
        int right=progress<=0?0:max(left,(int)min(160,ceil(front)));
        for(int start=0;start<160;) {
            int end=start<left?left:start>=right?160:min(right,start+max(1,(int)round(feather/16)));
            double weight=start<left?1:start>=right?0:ease((front-(start+end)*.5)/feather);
            double opacity=dim+(alpha-dim)*weight;
            int tint=blend(MILK,color,weight);
            if(vertical) strip(-80,start-80,u,start,160,end-start,tint,opacity);
            else strip(start-80,-80,u+start,0,end-start,160,tint,opacity);
            start=end;
        }
        return clamp(front-feather*.5,first,last)-80;
    }

    private static int blend(int from,int to,double weight) {
        int rgb=0;
        for(int shift=0;shift<=16;shift+=8) {
            int a=(from>>shift)&255,b=(to>>shift)&255;
            rgb|=(int)round(a+(b-a)*weight)<<shift;
        }
        return rgb;
    }

    private void letter(int i,double t,double[] span,double enter,double exit) {
        var mode=art.style();
        var slot=art.layout()[i];
        double age=t-span[0], duration=max(.001,span[1]-span[0]);
        double progress=clamp(age/duration,0,1);
        double active=ease(age/min(.18,duration*.5))*(1-ease((age-duration)/.22));
        double vanish=mode==WATER?ease(exit*3):ease(exit);
        double x=slot[0], y=slot[1]-2*active;
        if(mode==WIND) {
            x+=15*sin(t*.65)+32*vanish;
            y+=5*sin(.98*t+i*.36)-22*vanish;
        }
        if(mode==WATER) y+=3*sin(1.6*t+i*.48);
        double a=enter*(1-vanish);
        double ratio=slot.length>3?slot[3]:1;
        double size=slot[2];
        g.pose().pushMatrix();
        g.pose().translate((float)x,(float)y).scale((float)(ratio*size/120),(float)(size/120));
        int u=160*i;
        double dim=.48*a;
        if(mode==VERSE) strip(-80,-77,u,0,160,160,0x071124,.78*a);
        int color=mode==WIND?GOLD:BLUE;
        if(mode==WATER) color=blend(color,MILK,ease(exit*3));
        double edge=sweep(i,mode==INK,progress,ratio,color,a,dim)*size/120;
        g.pose().popMatrix();
        if(active>0) {
            if(mode==INK) star(x+size*.62,y+edge,6,active*a,GOLD);
            else star(x+ratio*edge,y+size*.64,6,active*a,mode==WIND?BLUE:GOLD);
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
            double dx=(point%160-80)*ratio*size/120,dy=(point/160-80)*size/120;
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
