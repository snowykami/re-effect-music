package rem.cyrene;

import rem.api.Project;
import rem.api.Project.Points;
import rem.api.Project.Sprite;

import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 固定字面的麦田，以及末句从字幕落到水面的交接。 */
final class WorldLyrics {
    private static final int GOLD=0xffdf96, IVORY=0xffefd3, ICE=0x9bf7ff;

    static void draw(Cyrene.Score score,Points p,double t,String track) {
        for(var line:score.secondaryFirst(track)?score.secondaryCaptions(track):score.captions()) {
            var art=line.art();
            if(art==null || !art.track().equals(track)) continue;
            var spans=line.spans();
            double end=spans[spans.length-1][1];
            if(art.style()==Project.LetterStyle.WORLD && t>=spans[0][0]-.23 && t<end+.32)
                fixed(p,line,t,end);
            if(art.style()==Project.LetterStyle.WATER && t>end && t<end+3.94)
                settle(score,p,line,t,end);
        }
    }

    private static void fixed(Points p,Project.Caption line,double t,double end) {
        var art=line.art();
        var spans=line.spans();
        double fade=smooth((t-spans[0][0]+.13)/.13);
        for(int i=0;i<spans.length;i++) {
            var s=spans[i];
            double age=t-s[0];
            if(age<-.64) continue;
            double attack=smooth(age/.11), hold=attack*(1-smooth((t-s[1])/.17));
            double progress=clamp(age/(s[1]-s[0]),0,1);
            double out=smooth((t-end+.06-.04*i/spans.length)/.17);
            var slot=art.layout()[i];
            double unit=slot[3]/120, x=slot[0], y=slot[1], z=slot[2];
            int j=0;
            for(int point:art.dust()[i]) {
                double u=(point%160-80)*slot[4], v=80-point/160;
                double phase=++j*2.39996+17*i;
                double gather=smooth((age+.56+.08*sin(phase))/.54);
                double drift=1-gather+out;
                double px=x-unit*(u+drift*(42+33*cos(phase)));
                double py=y+unit*(v+drift*(28*sin(phase)+68*(2*out-1)));
                double pz=z+unit*drift*32*cos(phase*3);
                double alpha=fade*(1-out)*gather*(.22+.40*attack);
                if(alpha<=.003) continue;
                double radius=unit*3.66;
                p.sprite(Sprite.CORE,px,py,pz+unit*2,radius*1.85,0x0b1022,.84*alpha*(1-drift));
                p.sprite(Sprite.CORE,px,py,pz,radius,hold>.22?ICE:IVORY,alpha);
                if(j%13==0 && drift>0)
                    p.sprite(Sprite.STAR,px,py,pz,unit*13,GOLD,alpha*drift);
            }
            if(hold>0) {
                double tip=x+slot[3]*slot[4]*(.5-progress);
                p.sprite(Sprite.STAR,tip,y-slot[3]*.61,z,unit*13,GOLD,hold);
                p.pointLight(tip,y-slot[3]*.61,z,GOLD,.32*hold,2.2);
            }
        }
    }

    private static void settle(Cyrene.Score score,Points p,Project.Caption line,double t,double end) {
        var art=line.art();
        var eye=score.camera(t);
        double age=t-end, yaw=toRadians(eye.yaw()), pitch=toRadians(eye.pitch());
        // 与二维字格按同一视锥重合，再让字粒落在水庭固定坐标。收束后不再跟随机位。
        double scale=2*tan(toRadians(eye.fov()/2))/1080;
        double land=smooth((age-.20)/1.68), gain=smooth(age/.44);
        for(int i=0;i<art.layout().length;i++) {
            double[] cell=art.layout()[i];
            double x=110.5-(cell[0]-960)*.00265;
            double z=-154.15+.09*cos(i*.57);
            double time=age-2.58-.055*i, dissolve=smooth(time/.72);
            if(time>=0) p.waterRipple(x,.045,z,GOLD,.21,time);
            if(dissolve>=1) continue;
            int j=0;
            for(int point:art.dust()[i]) {
                double u=(point%160-80)*cell[3]*cell[2]/120, v=(80-point/160)*cell[2]/120;
                double dx=(cell[0]+u-960)*scale, dy=(540-cell[1]+v)*scale;
                double forward=cos(pitch)+dy*sin(pitch);
                double ax=eye.x()-sin(yaw)*forward-cos(yaw)*dx;
                double ay=eye.y()-sin(pitch)+cos(pitch)*dy;
                double az=eye.z()+cos(yaw)*forward-sin(yaw)*dx;
                double phase=++j*2.39996;
                double px=ax+(x-u*.00265-ax)*land+.13*dissolve*cos(phase);
                double py=ay+(.31+v*.00265-ay)*land-.24*dissolve;
                double pz=az+(z-az)*land+.12*dissolve*sin(phase);
                double size=(scale+(.00265-scale)*land)*cell[2]/120;
                double alpha=gain*(1-dissolve);
                p.sprite(Sprite.CORE,px,py,pz,size*3.65,IVORY,alpha*.60);
                if(j%19==0 && dissolve>0)
                    p.sprite(Sprite.STAR,px,py,pz,size*13,ICE,alpha*dissolve);
            }
        }
    }
}
