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
    static void models(Models m,double t) {
        for(int i=0;i<3;i++) {
            m.block("smooth_quartz",X-6-.32*i,Y-.24*i,Z-6,12+.64*i,.24,8+.34*i,0);
            m.block("gold_block",X-6-.32*i,Y-.24*i-.09,Z+2+.34*i,12+.64*i,.028,.02,0);
        }
        for(int side:new int[]{-1,1}) for(int i=0;i<4;i++) {
            double x=X+side*(4.85-.43*i),z=Z+.12-1.86*i,h=4.6-.56*i;
            m.block("quartz_pillar",x-.24,Y+h,z-.24,.48,h,.48,0);
            for(int k=0;k<3;k++) {
                double r=.32+.05*k;
                m.block(k==1?"gold_block":"quartz_bricks",x-r,Y+h+k*.12,z-r,2*r,.12,2*r,0);
                m.block("smooth_quartz",x-r,Y+.36-k*.12,z-r,2*r,.12,2*r,0);
            }
            m.luminous("ochre_froglight",x-.22,Y+.54,z+.23,.44,.12,.05,0,.75);
        }
        // 檐口沿两侧收向山花，中央留空透出极光。
        for(int i=-7;i<=7;i++) {
            double h=3.72-.145*abs(i);
            m.block("quartz_bricks",X+i*.45-.225,Y+h,Z-5.77,.45,.19,.52,0);
            m.block("gold_block",X+i*.45-.225,Y+h-.19,Z-5.74,.45,.044,.51,0);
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
