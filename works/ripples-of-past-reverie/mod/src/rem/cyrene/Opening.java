package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

final class Opening {
    static void draw(Points p,double t) {
        if(t>=5) return;
        double fade=smooth((5-t)/2);
        // 灯影沿视线碎成短横纹，中心留给落音涟漪。
        for(int side:new int[]{-1,1}) {
            p.waterLight(110.5+side*1.29,2.29,-147.92,0xffb456,.86*fade);
            for(int i=0;i<38;i++) {
                double u=i/37., phase=5*i+2.5*t+side;
                double x=110.5+side*(.52+.48*u)+.085*sin(phase);
                double z=-155.95+4.6*u+.04*cos(phase);
                double gain=fade*sin(PI*u)*(.38+.19*cos(phase*1.6));
                for(int j=-3;j<=3;j++)
                    p.sprite(Sprite.CORE,x+j*(.025+.013*sin(phase)),.038,z,
                        .043,abs(j)<2?0xffdb90:0xff9e58,gain*(1-.2*abs(j)));
            }
        }
        for(int i=0;i<42;i++) {
            double a=i*2.4+.38*t;
            double x=110.5+3.35*sin(i*7.3)+.14*t;
            double z=-154+2.7*cos(i*4.91)+.09*sin(a);
            for(int j=-2;j<=2;j++)
                p.sprite(Sprite.CORE,x+.024*j*cos(a),.052+.008*sin(a),z+.024*j*sin(a),
                    .046-.008*abs(j),j>0?0xff9db6:0xffd5de,.79*fade);
        }
    }

    static void models(Models m,double t) {
        if(t>=31.111) {
            // 照片夹在左下角，右页越过书脊后覆盖它。
            m.prop("rem_cyrene:snapshot",-109.5,11.174,-.29,0,180,0,1.3,0);
            return;
        }
        if(t<27.111) return;
        // 先沿谱架从纸层间抽出，再随翻页向前飘，按绝对时间取样。
        double slide=smooth((t-27.111)/1.42);
        double fly=smooth((t-28.39)/2.64);
        double a=MusicStand.ANGLE, up=.25+.47*slide, lift=.058+.088*smooth((t-28.4)/.4);
        double y=MusicStand.Y+up*sin(a)+lift*cos(a);
        double z=MusicStand.Z+up*cos(a)-lift*sin(a);
        m.prop("rem_cyrene:snapshot",110.5-(.34+.12*slide)*(1-fly),
            y+(3.24-y)*fly,z+(-148.49-z)*fly,
            toDegrees(a)+16*fly+7*sin(PI*fly),180,0,1,0);
    }
}
