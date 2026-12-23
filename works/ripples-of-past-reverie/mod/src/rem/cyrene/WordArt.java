package rem.cyrene;

import rem.api.Project;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 随导演机位运动的小型粒子字幕。以画高为单位，避免推进时字形放大。 */
final class WordArt {
    static void draw(Project.Points p, Project.Pose pose, double[][] glyphs, double age, double remaining) {
        if(age<=0 || remaining<=0) return;
        double yaw=toRadians(pose.yaw()),pitch=toRadians(pose.pitch());
        double sy=sin(yaw),cy=cos(yaw),sp=sin(pitch),cp=cos(pitch);
        double depth=2, height=2*depth*tan(toRadians(pose.fov())*.5), unit=height/540;
        double alpha=smooth(age/.24)*smooth(remaining/.34);
        double half=0;
        for(var point:glyphs) half=max(half,abs(point[0]));
        double back=depth+.025, low=-.24*height*back/depth, plane=back*cp+low*sp;
        for(int i=-6;i<=6;i++) {
            double dx=unit*i*(half+14)/6;
            p.sprite(Sprite.HALO,pose.x()-sy*plane-cy*dx,pose.y()-back*sp+low*cp,
                     pose.z()+cy*plane-sy*dx,unit*46,0x07091a,.55*alpha);
        }
        for(int i=0;i<glyphs.length;i++) {
            double[] point=glyphs[i];
            double phase=i*2.399963;
            double drift=(1-alpha)*(2+4*abs(sin(i*1.57)));
            double right=(point[0]+drift*cos(phase))*unit;
            double up=(point[1]+drift*sin(phase))*unit-.24*height;
            double horizontal=depth*cp+up*sp;
            double x=pose.x()-sy*horizontal-cy*right;
            double y=pose.y()-depth*sp+up*cp;
            double z=pose.z()+cy*horizontal-sy*right;
            // 地砖反光较亮，暗色描边略向后错开，避免盖住字面。
            p.sprite(Sprite.CORE,x-.012*sy*cp,y-.012*sp,z+.012*cy*cp,unit*2.25,0x100d21,.59*alpha);
            p.sprite(Sprite.CORE,x,y,z,unit*1.04,i%5==0?0xffce80:0xffebc9,.72*alpha);
        }
    }
}
