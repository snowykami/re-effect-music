package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 水道尽头的海湾。云线铺成海面，海上的碎光再升入星空。 */
final class Origins {
    private static final double LIGHT=91.111, SKY=93.111, SEA=95.333, NIGHT=97.111;
    private static final double X=115.5, Z=99;
    private static final int GOLD=0xffd28c, PEARL=0xffefe4, BLUE=0x86deff;

    // 水道的夜色先转入晨曦，再用四句念白走完一天。跨零点时沿同一方向推进。
    static long skyTicks(double t) {
        double ticks=17100+6200*smooth((t-86)/(LIGHT-86))
                +13100*smooth((t-LIGHT)/(SEA-LIGHT))
                +1400*dusk(t)+3300*smooth((t-NIGHT)/1.778);
        return Math.round(ticks)%24000;
    }

    private static double dusk(double t) {
        return smooth((t-SEA)/(NIGHT-SEA));
    }

    static void draw(Points p,double t) {
        if(t<LIGHT || t>=111.111) return;
        // 星点散布在海湾深处，近岸的星随波光升起。
        double stars=smooth((t-SEA-.55)/(NIGHT-SEA-.55))*smooth((111.111-t)/1.1);
        if(stars>0) for(int i=1;i<=1200;i++) {
            double z=119+48*fract(i*.33989);
            double x=X+(z-90)*2.45*(fract(i*.75487767)-.5);
            double y=2+(z-90)*.97*fract(i*.56984029);
            double gain=stars*(.44+.23*cos(t*1.6+i));
            p.sprite(i%37==0?Sprite.STAR:Sprite.DOT,x,y,z,i%37==0?.32:.06,i%3==0?GOLD:PEARL,gain);
        }
        if(t>=99.4) return;
        double glow=smooth((99.4-t)/.511);
        double dawn=smooth((t-LIGHT)/1.83);
        double cloud=smooth((t-SKY)/1.35);
        double sea=smooth((t-SEA)/1.12);
        double day=1-dusk(t);

        // 光从谱面中央的重音升起，在水天交界处落下。
        double y=9.6+1.2*dawn-6.8*cloud;
        double sun=day*(.47+.25*dawn)*(1-.42*cloud);
        double sunZ=Z+9*sea;
        sunrise(p,t,y,sunZ,sun,dawn,cloud,day);
        if(t<SKY) return;
        clouds(p,t,cloud,sea,day);
        p.waterLight(X,y,sunZ,GOLD,day*.64);
        if(t<SEA) return;
        if(t<SEA+1.35) for(int side=-1;side<=1;side+=2) {
            p.waterRipple(X+side*1.8,0,98,BLUE,.46,t-SEA);
            p.sprite(Sprite.STAR,X+side*1.8,.21,98,.57,PEARL,exp(-11*(t-SEA)));
        }
        // 波峰上横向拉长的碎金沿纵深错动，和海面星点一同退去。
        for(int j=0;j<19;j++) {
            double d=j/19.,z=117-25*d;
            double phase=6*t-15*d;
            double waveY=.19+.08*sin(phase);
            double gain=smooth((t-SEA-.92*d)*3)*day;
            for(int k=-80;k<=80;k++) {
                double x=k*.095;
                double crest=cos(phase+.62*x+.47*sin(x*1.9+phase));
                if(crest<.15) continue;
                p.dot(X+x,waveY+.11*crest,z,.071,abs(x)<.52+1.24*d?GOLD:BLUE,
                      .65*gain*crest*smooth((7.6-abs(x))*.55));
            }
        }
        for(int i=0;i<1800;i++) {
            double z=92+19*fract(i*.75487767),x=19*(fract(i*.56984029)-.5);
            double r=hypot(abs(x)-1.8,z-98);
            double wave=t-SEA-r/6;
            double surface=.12;
            double shimmer=.55+.45*cos(4*r-6*t);
            double strength=smooth(wave*4)*smooth((9.5-abs(x))*.43);
            if(strength==0) continue;
            double rise=smooth((t-NIGHT-.37*fract(i*.618))/1.1);
            double height=surface+.17*shimmer+rise*(3.24+8.65*fract(i*.41421));
            int tint=abs(x)<1.22?GOLD:i%4==0?0xc7acff:BLUE;
            double alpha=glow*strength*(.64+.36*smooth(abs(x)/2.5))*(.25+.46*shimmer)*(i%4==0?1:1-.81*rise);
            double px=X+x+rise*.33*sin(i);
            p.dot(px,height,z,.065,tint,alpha);
            if(i%59==0) p.sprite(Sprite.STAR,px,height,z,.28,tint,alpha*(.4+.6*rise));
        }
    }

    // 让星核外的微尘沿倾斜轨道流动，日落时收成一线倒影。
    private static void sunrise(Points p,double t,double y,double z,double sun,double dawn,double cloud,double day) {
        if(day<=0) return;
        p.sprite(Sprite.HALO,X,y,z,1.48*sun,GOLD,.28*day);
        p.sprite(Sprite.STAR,X,y,z,1.46*sun,PEARL,day);
        double age=t-LIGHT;
        for(int i=1;i<=620;i++) {
            double a=i*2.39996+age*.26;
            double r=(.22+1.65*pow(fract(i*.6187),2))*(.35+.65*dawn);
            double gain=sun*(.22+.78*pow(.5+.5*cos(3*age+i),3))/(1+r*r);
            p.dot(X+r*cos(a),y+r*sin(a),z+.24*sin(i),.026+.035*fract(i*.317),i%4==0?PEARL:GOLD,gain);
        }
        for(int k=0;k<2;k++) for(int i=0;i<240;i++) {
            double a=2*PI*i/240+age*(k==0?.51:-.84);
            double r=(k==0?1.06:2.14)*dawn;
            double x=r*cos(a), h=k==0?r*sin(a):.32*sin(a)+x*(.27-.34*cloud);
            double gain=sun*dawn*(.26+.74*pow(.5+.5*cos(a*2-age-k),2))*(k==0?1:1-cloud);
            p.dot(X+x,y+h,z+(k==0?0:.8*sin(a)),.055,k==0?GOLD:PEARL,gain);
            if(i%80==0) p.sprite(Sprite.STAR,X+x,y+h,z+(k==0?0:.8*sin(a)),.18,PEARL,gain);
        }
    }

    // 纱状云霞从日轮两侧舒展，远近两层的薄边翻卷后铺平为波峰。
    private static void clouds(Points p,double t,double cloud,double sea,double day) {
        if(day<=0 || sea>=1) return;
        for(int layer=0;layer<2;layer++) for(int i=-220;i<=220;i++) {
            double u=i/220., x=u*10.5;
            double phase=.78*x-(t-SKY)*.68+layer*2.3;
            double h=5.65+layer*1.72+.13*abs(x)+.57*sin(phase)+.23*cos(.51*x+layer);
            double opacity=day*(1-sea*sea)*smooth((1-abs(u))*4)*smooth((abs(u)-.05)*5)
                    *smooth((cloud*1.5-abs(u))/.5);
            if(opacity<=0) continue;
            int tint=layer==0?0xff91c0:0x78eaff;
            double width=(.58+.27*cos(phase*.64))*(1-sea);
            for(int j=0;j<5;j++) {
                double v=j*.25;
                double fold=width*v*sin(phase*.77+v*.86);
                double level=h+(3.91-layer*.16-h)*sea+fold;
                double z=Z-layer*.75+26*sea+v*(1.2+sea);
                double gain=opacity*(.86-.37*v)*(.74+.26*cos(phase+v));
                p.dot(X+x,level,z,j==0?.056:.043,j==0?PEARL:tint,gain*(j==0?1:.68));
                if(j%2!=0) continue;
                double dust=fract((i+221)*.754877+j*.4142);
                double lift=(dust-.54)*width*(1.1+v);
                double pulse=.5+.5*sin(i*36.17+j*19.2+t*2);
                p.dot(X+x+.09*sin(i+j),level+lift,z+.4*dust,.035+.034*pulse,tint,gain*pulse);
                if(j==2 && i%31==0) p.sprite(Sprite.STAR,X+x,level+lift,z,.24,PEARL,gain*(.3+.7*pulse));
            }
        }
    }

    private static double fract(double x) { return x-floor(x); }
}
