package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 从相册飞出的三道光，沿林窗进入麦田。尾迹与翅膀都从绝对时间重建。 */
final class Crossing {
    static final double START=43.472; // “请把我模糊的字迹当作笑脸”
    private static final int[] COLORS={0xffb1d5,0x94edff,0xffc78b};
    static double start(int i) { return START+i*.17; }
    static int color(int i) { return COLORS[i]; }
    private record Point(double x,double y,double z) {}

    private static Point path(Cyrene.Score score,double t,int i) {
        var eye=score.camera(t);
        double u=smooth((t-start(i))/1.53);
        double free=smooth((t-50.3)/2.1);
        double phase=2.68*(t+.26*max(0,50.667-t))+2.094*i;
        double depth=10+1.35*i+free*10;
        double yaw=toRadians(eye.yaw()),pitch=toRadians(eye.pitch());
        // 穿过倒木旁的林窗时收拢队形，出林后再展开。
        double window=smooth((t-45.68)/.48)*smooth((47.1-t)/.48);
        double spread=((1.4+free*4)*sin(phase)+.7*(i-1))*(1-.43*window);
        double x=eye.x()-depth*sin(yaw)*cos(pitch)+spread;
        double y=eye.y()-depth*sin(pitch)+.81*cos(phase*1.5+i)+free*(i-1)*1.6;
        double z=eye.z()+depth*cos(yaw)*cos(pitch);
        return new Point(-110+(x+110)*u,11.25+(y-11.25)*u+1.1*sin(PI*u),z*u);
    }

    // 预告方块锁定在起音时的航迹上，命中后十二条棱沿各自法线散开。
    private static void strikes(Points p,double t,Cyrene.Score score,int hand) {
        double last=-1;
        int color=COLORS[hand];
        var notes=score.notes();
        for(int idx=Cyrene.Score.firstNoteAt(notes,max(44.2,t-.32));idx<notes.length;idx++) {
            var n=notes[idx];
            double age=t-n[0];
            if(age<-.46) break;
            if(age>.31 || n[0]<44.2 || n[0]>=50.667 || n[3]!=hand || n[0]==last) continue;
            last=n[0];
            Point q=path(score,last,hand);
            double burst=max(0,age)/.31;
            double gain=smooth((age+.46)/.19)*(1-smooth(burst));
            double r=.31+.07*smooth((age+.2)/.2);
            if(age>=0) {
                p.sprite(Sprite.STAR,q.x,q.y,q.z,.44,color,.67*exp(-13*age));
                p.sprite(Sprite.HALO,q.x,q.y,q.z,.67,color,.22*exp(-11*age));
            }
            for(int axis=0;axis<3;axis++) for(int a=-1;a<=1;a+=2) for(int b=-1;b<=1;b+=2) {
                for(int k=0;k<12;k++) {
                    double d=r+.55*burst*(2-burst);
                    double along=r*(k/6.-1)*(1-burst);
                    double x=axis==0?along:a*d;
                    double y=axis==1?along:(axis==0?a:b)*d;
                    double z=axis==2?along:b*d;
                    p.dot(q.x+.93*x+.37*z,q.y+y-.22*burst*burst,q.z+.93*z-.37*x,
                            age<0?.046:.052,age>=0 && age<.066?0xfff6de:color,gain*(age<0?.65:.78));
                }
            }
        }
    }

    static void draw(Points p,double t,Cyrene.Score score) {
        double pulse=0;
        var notes=score.notes();
        for(int idx=Cyrene.Score.firstNoteAt(notes,max(START,t-.41));idx<notes.length;idx++) {
            var n=notes[idx];
            if(n[0]>t) break;
            if(n[0]>=START && n[0]<50.667 && t-n[0]<.4)
                pulse=max(pulse,n[2]/90.*exp(-10*(t-n[0])));
        }
        double cameraZ=score.camera(t).z();
        // 中央支渠的水面在 9 + 8/9，沿视线留下几段被水波打碎的蝶光。
        double shine=smooth((t-48)/.85)*smooth((52.444-t)/1.5);
        if(shine>0) for(int j=0;j<170;j++) {
            double z=110+j*.26;
            if(z-cameraZ<1 || abs(z-157)<2) continue;
            double wave=sin(.97*z-3*t)+.44*cos(2.9*z+4*t);
            double strength=shine*smooth((z-cameraZ-1)/4)*smooth((1.4-abs(wave))*.78);
            double x=-109.5+.23*sin(2.1*z+1.9*t)+.08*wave;
            for(int k=-2;k<=2;k++)
                p.sprite(Sprite.CORE,x+.065*k,9.91,z,.086,j%7==0?0xffda96:0x89daff,
                         strength*(.59-.16*abs(k)));
        }
        for(int i=0;i<3;i++) {
            double start=start(i);
            double fade=smooth((t-start)/.4)*smooth((52.444-t-i*.19)/1.18);
            if(fade<=0) continue;
            int color=COLORS[i];
            if(i<2) strikes(p,t,score,i);
            Point a=path(score,t,i),b=path(score,t+.055,i),c=path(score,t-.055,i);
            // 用航迹切线定头尾，转弯时向内压翼。拍翅与尾部的起伏错开。
            double vx=b.x-c.x,vy=b.y-c.y,vz=b.z-c.z;
            double yaw=atan2(vx,vz),pitch=atan2(vy,hypot(vx,vz));
            double bank=-.48*tanh(7*(b.x+c.x-2*a.x));
            double beat=PI*6*t/Stage.BEAT+i*2.4;
            double size=(.32+.055*i)*smooth((t-start)/.55)
                    *(1+.23*smooth((t-46.2)/.94)*smooth((49-t)/1.04));
            for(int j=0;j<ButterflyShape.COUNT;j+=2) {
                double dx=size*ButterflyShape.X[j],dy=size*ButterflyShape.Y[j];
                double flap=bank+copySign(1,dx)*(.45+.84*sin(beat-.38*abs(dx)));
                double right=dx*cos(flap),up=dx*sin(flap);
                double forward=dy*cos(pitch)-up*sin(pitch);
                boolean vein=j<ButterflyShape.BODY && j%ButterflyShape.SIDE>=128;
                p.dot(a.x+right*cos(yaw)+forward*sin(yaw),a.y+dy*sin(pitch)+up*cos(pitch),
                      a.z-right*sin(yaw)+forward*cos(yaw),vein?.024:.036,color,fade*(vein?.32:.79));
            }
            p.pointLight(a.x,a.y,a.z,color,fade*(.3+.28*pulse),3.6);
            p.sprite(Sprite.STAR,a.x,a.y,a.z,.21+.31*pulse,color,fade*(.54+.42*pulse));
            // 固定采样网格使回看同一颗微尘时，位置和离散方向保持一致。
            int hz=i<2?720:240;
            for(int j=0;j<hz*.45;j++) {
                double sample=(floor(t*hz)-j)/hz;
                if(sample<start) break;
                Point q=path(score,sample,i);
                double age=t-sample;
                double gain=fade*smooth((q.z-cameraZ-2)/5)*smooth(1-age/.45);
                if(gain<=0) continue;
                p.dot(q.x,q.y,q.z,i<2?.063-.07*age:.04,color,.74*gain);
                if(i<2 && j%3!=0) continue;
                double phase=sample*613+i;
                p.sprite(Sprite.CORE,q.x+age*1.8*cos(phase),q.y+age*2.1*sin(phase),
                         q.z,.056,color,gain*.55);
            }
        }
    }
}
