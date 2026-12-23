package rem.cyrene;

import rem.api.Project.Points;
import static java.lang.Math.*;

/** 光燕。局部坐标依次为翼展、向上、向前，绕飞行切线侧倾。 */
final class Swallow {
    private static final int IVORY=0xfff3dc;
    private final Points points;
    private final double x,y,z,sy,cy,sp,cp,sb,cb,size,beat,stroke,spread,gain;
    private final int tint;

    Swallow(Points points,double x,double y,double z,double yaw,double pitch,double size,
            double arc,double flight,double spread,double alpha,int tint) {
        this.points=points;
        this.x=x; this.y=y; this.z=z;
        sy=sin(yaw); cy=cos(yaw);
        sp=sin(pitch); cp=cos(pitch);
        double bank=-.38*arc;
        sb=sin(bank); cb=cos(bank);
        this.size=size;
        this.spread=spread;
        this.tint=tint;
        gain=alpha*spread*spread;
        beat=4*PI*flight/Stage.BEAT;
        stroke=.69*(1-.9*pow(arc,6));
    }

    private void mark(double side,double up,double forward,double radius,int color,double opacity,
                      double px,double py,double pz) {
        double right=cb*side-sb*up, lift=sb*side+cb*up;
        double flat=cp*forward-sp*lift;
        double scale=size*spread;
        points.dot(x+px*(1-spread)+scale*(cy*right+sy*flat),
                   y+py*(1-spread)+scale*(cp*lift+sp*forward),
                   z+pz*(1-spread)+scale*(cy*flat-sy*right),
                   radius*min(1,size*1.6),color,opacity);
    }

    // 肩、腕、翼尖依次换向，外侧初级飞羽向后掠。弦向厚度在翼尖收零。
    private void wing(double span,double chord,double radius,int color,double opacity,
                      double px,double py,double pz) {
        double u=abs(span);
        double shoulder=.19+stroke*sin(beat);
        double wrist=-.03+stroke*1.18*sin(beat-1.05);
        // 在腕部两侧逐渐交接弯曲量，避免张翼时出现折角。
        double bend=max(0,min(.4,u-.26));
        double outer=bend*bend/.8+max(0,u-.66), inner=u-outer;
        double width=(.33+.12*sin(PI*u))*sqrt(max(0,1-u*u));
        double across=inner*cos(shoulder)+outer*cos(wrist);
        double lift=inner*sin(shoulder)+outer*sin(wrist)+.13*sin(PI*u)
                    -.11*chord*width+.06*sin(PI*chord)*sin(PI*u);
        double forward=.19+.18*sin(PI*u)-.51*u*u-chord*width;
        mark(copySign(across,span),lift,forward,radius,color,opacity,px,py,pz);
    }

    void petal(double a,boolean vein,double px,double py,double pz,double opacity) {
        wing(sin(a)*(vein?.82:1),cos(a)>0?(vein?.31:0):(vein?.68:1),
             vein?.043-.006*spread:.055-.007*spread,vein?IVORY:tint,opacity,px,py,pz);
    }

    private void dot(double side,double up,double forward,double radius,int color,double opacity) {
        mark(side,up,forward,radius,color,gain*opacity,0,0,0);
    }

    void details() {
        // 梭形胸腹收至尾根，头部微抬，喙尖沿前进方向。
        for(int i=0;i<32;i++) {
            double u=i/31., f=-.43+.97*u;
            double r=.105*pow(sin(PI*u),.76)+.045*exp(-pow((u-.85)*14,2));
            double h=.10*u*u-.024;
            for(int j=0;j<6;j++) {
                double a=j*PI/3;
                dot(r*cos(a),h+.95*r*sin(a),f,.035,j<3?IVORY:tint,.43);
            }
        }
        for(int i=0;i<6;i++) dot(0,.078,.54+.021*i,.041-.004*i,0xffcb72,.88);
        for(int side=-1;side<=1;side+=2) {
            // 飞羽从翼骨扇出，羽端留出透光的细隙。
            for(int j=0;j<10;j++) {
                double root=.11+.073*j, tip=root+.064+.016*j;
                for(int i=0;i<=15;i++) {
                    double v=i/15.;
                    wing(side*(root+(tip-root)*v),.23+.86*v,.035,
                         i<8?IVORY:tint,gain*(.22+.35*v),0,0,0);
                }
            }
            for(int j=0;j<4;j++) for(int i=0;i<=20;i++) {
                double v=i/20., fan=j/3.;
                dot(side*(.018+.23*fan*v),.04*v-.09*sin(PI*v),
                    -.32-v*(.31+.32*fan*fan),.036,j==3?IVORY:tint,.59-.24*v);
            }
        }
    }
}
