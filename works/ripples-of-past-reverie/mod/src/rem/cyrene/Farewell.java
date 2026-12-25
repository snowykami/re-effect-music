package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 从星图飞向镜头，切回水庭后沿同一方向掠过琴台。 */
final class Farewell {
    static final int GOLD=0xffdc98;
    private record Position(double x,double y,double z) {}

    private static Position path(double t,double end,double x) {
        double left=(end-t)/(end-172);
        double phase=left*PI*3.5;
        // 接住星空右上方的出画点，从琴手外侧掠过，回到原有落水曲线。
        double entry=1-smooth((t-172)/2.75);
        return new Position(x+(.44+.61*left)*sin(phase)+1.04*entry+.25*entry*entry,
                .045+3.28*left+.46*smooth((t-173.4)/1.2)*smooth((176.7-t)/1.2)+.16*sin(phase*2)*smooth(left*5)-.42*entry,
                -154+4.56*left-.72*entry-.15*entry*entry);
    }

    static void draw(Points p,double t,double[][] notes) {
        if(notes.length==0) return;
        double[] last=notes[notes.length-1];
        double end=last[0],x=110.5+(88-last[1])*.14;
        if(t>=end) {
            double age=t-end;
            if(age>=3.5) return;
            p.waterRipple(x,.045,-154,GOLD,1.12,age);
            p.sprite(Sprite.STAR,x,.06,-154,.56,GOLD,exp(-age*6));
            // 波峰上只留几段断续的翅粉，随余音散开。
            double radius=.08+1.12*log1p(age);
            for(int i=0;i<144;i++) {
                double a=i*PI/72;
                double gain=pow(.5+.5*cos(5*a+age),3)*smooth((3.5-age)/3);
                p.dot(x+radius*cos(a),.048,-154+radius*sin(a),.023,GOLD,.56*gain);
            }
            return;
        }
        Position c=path(t,end,x),a=path(t-.02,end,x),b=path(t+.02,end,x);
        // 两侧采样保持在同一场景。速度决定头向，横向加速度决定压翼方向。
        double vx=b.x-a.x,vy=(b.y-a.y)*smooth((end-t)/.48),vz=b.z-a.z;
        double flat=hypot(vx,vz),length=hypot(flat,vy);
        double fx=vx/length,fy=vy/length,fz=vz/length;
        double rx=vz/flat,rz=-vx/flat;
        double bank=-atan2((a.x+b.x-2*c.x)*rx,.02*.02*3.6);
        double beat=(t-end)*PI*5.5;
        double open=smooth((end-t)/.58);
        double flap=.94+open*(.74*sin(beat)-.55);
        p.pointLight(c.x,c.y,c.z,GOLD,.44*(.9+.1*sin(beat)),2.4);
        double scale=.192;
        for(int i=0;i<ButterflyShape.COUNT;i++) {
            double dx=ButterflyShape.X[i],dy=ButterflyShape.Y[i];
            double angle=bank+copySign(1,dx)*(flap-.13*abs(dx)*cos(beat));
            double across=dx*cos(angle),up=dx*sin(angle);
            boolean vein=i<ButterflyShape.BODY && i%ButterflyShape.SIDE>=128;
            p.dot(c.x+scale*(dy*fx+across*rx+up*fy*rz),
                  c.y+scale*(dy*fy+up*flat/length),
                  c.z+scale*(dy*fz+across*rz-up*fy*rx),
                  scale*.055,vein?Stage.PINK:GOLD,(vein?.32:.74));
        }
        p.sprite(Sprite.HALO,c.x,c.y,c.z,.96*scale,GOLD,.32);
    }
}
