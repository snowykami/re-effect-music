package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/** 以乐台中心为原点，观众沿 -Z 望向舞台。 */
final class Ensemble {
    static final double X=115.5,Y=74,Z=74;
    static boolean active(double t) { return t>=80 && t<90.667; }
    private static final int[] INK={0x83eeff,0xffabd9,0xffd584,0x9cbaff};
    private static final String[] COMMANDS={"command_block","chain_command_block","repeating_command_block"};
    private static void commandRail(Models m,double x,double z,double direction,double push) {
        for(int i=0;i<COMMANDS.length;i++) {
            double cx=x+direction*(i-1)*.415;
            m.block(COMMANDS[i],cx-.18,Y+1.568,z-.18,.36,.36,.36,0);
            double level=Cyrene.Score.smooth((push-i*.32)/.18);
            m.block("redstone_lamp",cx-.078,Y+1.201,z+direction*.24-.06,.156,.105,.12,0);
            if(level>0) {
                double w=.124*level;
                m.luminous("shroomlight",cx-w/2,Y+1.19,z+direction*.303-.006,w,.078,.012,0,level);
            }
        }
    }
    private static double dawn(double t) {
        return Cyrene.Score.smooth((t-89.333)/1.111);
    }
    static void models(Models m,double t) {
        if(t>=87.111) {
            m.prop("rem_cyrene:booth",X,Y,83.5,0,0,0,1,0);
            m.prop("rem_cyrene:luna",X+.75,Y,85.2,0,180,0,1,t);
            double push=dawn(t);
            commandRail(m,X-2.54,84.22,1,push);
            commandRail(m,X+2.68,87.41,-1,push);
            m.luminous("gold_block",X+.191,Y+1.18,84.65-.39*push,.26,.075,.095,0,.5);
            // 屏幕上的游标与本小节同步。
            m.luminous("sea_lantern",X-2.02+1.95*(t-87.111)/3.556,Y+1.56,83.94,.013,.40,.012,0,.9);
        }
        for(int i=0;i<3;i++) {
            m.block("smooth_quartz",X-6-.32*i,Y-.24*i,Z-6,12+.64*i,.24,8+.34*i,0);
            m.block("gold_block",X-6-.32*i,Y-.24*i-.09,Z+2+.34*i,12+.64*i,.028,.02,0);
        }
        for(int side:new int[]{-1,1}) for(int i=0;i<4;i++) {
            double x=X+side*(4.85+.28*i),z=Z+.12-1.86*i,h=4.6-.56*i;
            m.block("quartz_pillar",x-.24,Y+h,z-.24,.48,h,.48,0);
            for(int k=0;k<3;k++) {
                double r=.32+.05*k;
                m.block(k==1?"gold_block":"quartz_bricks",x-r,Y+h+k*.12,z-r,2*r,.12,2*r,0);
                m.block("smooth_quartz",x-r,Y+.36-k*.12,z-r,2*r,.12,2*r,0);
            }
            m.luminous("ochre_froglight",x-.22,Y+.54,z+.23,.44,.12,.05,0,.75);
        }
        m.prop("rem_cyrene:terraces",X,Y,Z,0,0,0,1,0);
        // 沿台口镶两道金边，中间嵌青色菱形纹。
        for(int i=0;i<2;i++)
            m.block("gold_block",X-5.94,Y+.006,Z+1.56+.31*i,11.88,.012,.036,0);
        for(int i=-13;i<=13;i++) for(int j=-2;j<=2;j++) {
            double w=.05*(3-abs(j));
            m.block(i%3==0?"waxed_oxidized_copper":"cut_sandstone",X+i*.42-w/2,Y+.005,Z+1.708+.042*j,w,.01,.042,0);
        }
        for(int side:new int[]{-1,1}) for(int j=0;j<12;j++) {
            double x=X+side*(4.94+.19*sin(9*j)),z=Z-5.4+j*.51;
            m.block("flowering_azalea_leaves",x-.5,Y+.49+.17*cos(j*3),z,1,.65,.64,0);
            if(j%3==1) m.block("cherry_leaves",x-.39,Y+.87,z,.84,.59,.7,0);
        }
        m.block("cherry_planks",X-1.53,Y+.22,Z-3.1,3.9,.22,2.72,0);
        m.prop("rem_cyrene:harpist",X-2.05,Y,Z,0,0,0,1,t);
        m.prop("rem_cyrene:lyre",X-.49,Y,Z+.84,0,-6,0,1,t);
        m.prop("rem_cyrene:drummer",X+1.03,Y+.22,Z-1.65,0,-9,0,.94,t);
        m.prop("rem_cyrene:pipes",X+2.83,Y,Z+.04,0,-18,0,1,t);
    }

    static void draw(Points p,double t,double[][] notes) {
        if(t>=87.111) {
            double push=dawn(t);
            for(int j=0;j<7*11;j++) {
                int i=j%7;
                double power=.5+.44*sin(8*t+j*4.);
                p.dot(X-3.38+i*1.19,Y+.35+.29*(j/7),87.86,.016,0x70efed,power);
            }
            p.sprite(Sprite.HALO,X+.24,Y+1.19,84.69-.39*push,.09+.058*push,0xffcb77,.26+.18*push);
            if(push>0) for(int j=0;j<44;j++) {
                double u=j/44.,a=push-u*.5;
                if(a>0) p.dot(X+.24-u*.8,Y+1.18+u*u*.86,84.69-.39*push-.31*u,.021,0xffdc92,sin(PI*a));
            }
        }
        // 灯芯及自花池升起的浮尘。只在台侧活动，避开四声部的音符轨迹。
        for(int side:new int[]{-1,1}) {
            for(int j=0;j<3;j++) {
                double x=X+side*(4.33-j*.43),z=Z+1.08-1.86*j;
                p.sprite(Sprite.HALO,x,Y+.58,z,.27,0xffcd76,.38+.04*sin(t*4+j));
                p.sprite(Sprite.CORE,x,Y+.58,z,.067,0xffedbb,.83);
            }
            for(int j=0;j<34;j++) {
                double a=t*.24+j*.618034,u=a-floor(a);
                p.dot(X+side*(4.5+.43*sin(j*7+t)),Y+.35+1.62*u,Z+.6-6*(j/34.),
                      .015,0xffce85,.67*sin(PI*u));
            }
        }
        for(double[] n:notes) {
            if(n[0]>t) break;
            double a=t-n[0];
            if(n[0]<79.99 || a>1.34) continue;
            if(n[3]==1) {
                double u=.64+.06*sin(n[0]*3-1);
                voice(p,a,0,-3.73+1.22*u,1.54+.08*sin(n[0]*3-1),.35);
                if(abs(n[0]*2.25-rint(n[0]*2.25))<.04) {
                    voice(p,a,2,.45,1.31,-1.02);
                    if(a<.38) for(int k=0;k<32;k++) {
                        double r=.12+.74*a;
                        p.dot(X+.45+r*cos(k*PI/16),Y+1.33+.31*a,Z-1.02+r*sin(k*PI/16),.026,INK[2],1-a/.38);
                    }
                }
            } else {
                voice(p,a,1,-.52,1.48,1.52);
                if(n[4]>.26 || n[1]>=72) voice(p,a,3,2.8,1,.96);
            }
        }
        for(int j=0;j<6;j++) {
            double a=t-79.88-j*1.777778;
            if(a<0 || a>2.42) continue;
            double x=X+(j%2==0?-1:1)*(3.4+2.5*sin(j*2.4)),y=Y+4.85+.9*sin(j*4.);
            for(int k=0;k<35;k++) {
                double angle=k*2.4,r=1.94+.46*sin(k*41.);
                for(int i=0;i<7;i++) {
                    double b=a-i*.036;
                    if(b<0) break;
                    double d=r*(1-exp(-2*b));
                    p.sprite(i==0?Sprite.CORE:Sprite.DOT,x+d*cos(angle),y+d*sin(angle)-.44*b*b,Z-6+sin(k)*d,
                        i==0?.078:.038,INK[j%4],.94*(1-i/7.)*(1-a/2.42));
                }
            }
        }
    }
    private static void voice(Points p,double age,int part,double x,double y,double z) {
        double sign=part<2?-1:1;
        if(age<.35) p.sprite(Sprite.STAR,X+x,Y+y,Z+z,.156,INK[part],1-age/.35);
        for(int j=0;j<16;j++) {
            double u=age-j*.019;
            if(u<0) break;
            double dx=sign*(u*1.04+.24*sin(u*4)),dy=u*(1.2+.22*part);
            p.sprite(j==0?Sprite.NOTE_480:Sprite.DOT,X+x+dx,Y+y+dy,Z+z+u*.27,
                j==0?.205:.021,INK[part],(1-j/16.)*(1-age/1.34));
        }
    }
}
