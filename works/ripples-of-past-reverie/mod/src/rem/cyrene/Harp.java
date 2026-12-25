package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 琴架与弦共用刚体变换。两段竖琴按各自音域定弦，里拉琴沿用相同的拨弦响应。 */
final class Harp {
    static final Harp QUARTET=new Harp(Ensemble.X-2.69,Ensemble.Y,Ensemble.Z-.31,0,1,
            38,39,41,43,44,46,48,50,51,53,54,55,57,58,60);
    static final Harp GARDEN=new Harp(114.90,3,270.18,167,1.24,
            48,50,51,53,55,57,58,60,62,63,65,66,67,69,70);
    static final Harp LYRE=new Harp(Ensemble.X-.49,Ensemble.Y,Ensemble.Z+.84,-6,1,
            65,67,69,70,72,74,75);
    private static final int PEARL=0xfff0cf;
    private final double x,y,z,yaw,scale,cs,sn;
    private final int[] pitches;

    private Harp(double x,double y,double z,double yaw,double scale,int... pitches) {
        this.x=x; this.y=y; this.z=z; this.yaw=yaw; this.scale=scale;
        this.pitches=pitches;
        cs=cos(toRadians(yaw))*scale;
        sn=sin(toRadians(yaw))*scale;
    }

    void model(Models m) {
        m.prop("rem_cyrene:concert_harp",x,y,z,0,yaw,0,scale,0);
    }

    // 连击时让触弦闪光和弦共用同一限幅，弦幅不超过弦距的一半。
    private static double offset(boolean lyre,double v,double a,double b,double c) {
        double value=a*sin(PI*v)+b*sin(2*PI*v)+c*sin(3*PI*v);
        double limit=lyre?.021:.037;
        return Math.clamp(value,-limit,limit);
    }

    void draw(Points p,double t,double[][] notes,double[][] pins) {
        boolean garden=this==GARDEN, lyre=this==LYRE;
        double start=garden?111.111:80, age=t-start;
        double fade=garden?smooth(age/.17)*smooth((130.6665-t)/.38):1;
        double pluck=lyre?.50:.36;
        int color=lyre?Stage.PINK:Stage.ICE;
        double size=garden?1:lyre?.53:.78;
        int firstNote=Cyrene.Score.firstNoteAt(notes,max(start,t-1.66));
        for(int i=0;i<pitches.length;i++) {
            // 坐标与 ensemble.py 的琴颈、斜共鸣箱和里拉横梁对齐。
            double u=(i+1.)/(pitches.length+1);
            double x0=lyre?-.08+i*.043:pins[i][0];
            double x1=lyre?-.02+i*.063:x0;
            double z0=lyre?.61:pins[i][4], z1=lyre?.55:pins[i][3];
            double base=lyre?1.12:pins[i][1];
            double top=lyre?1.77:pins[i][2];
            double length=(top-base)*scale;
            double reach=garden?smooth((age-.48-.09*u)/.27):1;
            if(garden && age<1.1) {
                double d=1-smooth(age/.48);
                p.sprite(Sprite.STAR,x+cs*x1+sn*z1+.8*d*sin(i*7),y+scale*top+d*cos(i),
                        z+cs*z1-sn*x1,.10,PEARL,fade*(1-reach));
            }
            if(reach==0) continue;
            double a=0,b=0,c=0,lit=0,front=-1;
            for(int idx=firstNote;idx<notes.length;idx++) {
                var n=notes[idx];
                if(n[0]>t) break;
                double dt=t-n[0];
                if(n[0]<start || dt>1.65 || n[3]!=(lyre?0:1) || n[1]!=pitches[i]) continue;
                // 两端固定，较短的弦频率更高，高阶模态衰减更快。
                double phase=2*PI*(3.05+2.15*u)*dt;
                double amp=(lyre?.022:.042)*min(1,n[2]/72.)*exp(-2.25*dt);
                a+=amp*sin(PI*pluck)*cos(phase);
                b+=amp*.25*sin(2*PI*pluck)*cos(2*phase)*exp(-3*dt);
                c+=amp/9*sin(3*PI*pluck)*cos(3*phase)*exp(-6*dt);
                lit=max(lit,exp(-2.6*dt));
                front=dt*5.2;
                double life=dt/1.16;
                if(life<1) {
                    double sx=x0+(x1-x0)*pluck, sz=z0+(z1-z0)*pluck;
                    double px=x+cs*sx+sn*sz, py=y+scale*base+pluck*length, pz=z+cs*sz-sn*sx;
                    double hit=offset(lyre,pluck,a,b,c);
                    if(dt<.42) p.pointLight(px+cs*hit,py,pz-sn*hit,color,.36*fade*exp(-8*dt),1.45*size);
                    p.sprite(Sprite.STAR,px+cs*hit,py,pz-sn*hit,.135*size,lyre?color:PEARL,fade*exp(-8*dt));
                    p.sprite(Sprite.HALO,px+cs*hit,py,pz-sn*hit,.205*size,color,.38*fade*exp(-9*dt));
                    p.rotatedSprite(Piano.glyph(n[0],n[4]),px+(garden?-.48:-.74)*life,
                            py+1.48*life,pz+(garden?-.45:.28)*life,.215*size,color,
                            fade*smooth(dt/.075)*(1-smooth((life-.45)/.55)),.2*sin(4*life));
                }
            }
            int steps=(int)ceil(length/(garden?.018:lyre?.009:.012));
            for(int j=0;j<=steps;j++) {
                double v=(double)j/steps;
                if(v<1-reach) continue;
                double sx=x0+(x1-x0)*v+offset(lyre,v,a,b,c);
                double sz=z0+(z1-z0)*v;
                double px=x+cs*sx+sn*sz, py=y+scale*base+length*v, pz=z+cs*sz-sn*sx;
                double behind=front-abs(v-pluck)*length;
                double glow=behind>=0?lit:0;
                p.dot(px,py,pz,(.016+.017*glow)*size,glow>.36?PEARL:color,fade*(.34+.66*glow));
                if(behind>=0 && behind<.16)
                    p.sprite(Sprite.CORE,px,py,pz,.032*size,PEARL,fade*(1-behind/.16));
            }
        }
    }
}
