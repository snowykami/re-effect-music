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

    // 像素照片的横轴朝画面右侧，纵轴由底边指向树冠。
    private record Photo(Models m,double x,double y,double z,double angle,double pixel) {
        void rect(String mat,int left,int bottom,int width,int height,double layer) {
            double up=(bottom+height-10)*pixel;
            double top=y+up*sin(angle)+layer*cos(angle);
            double back=z+up*cos(angle)-layer*sin(angle);
            m.block(mat,x+(pixel*(15-left-width)),top,back-height*pixel,
                width*pixel,.003,height*pixel,-angle);
        }
        void chair(int left) {
            String wood="dark_oak_planks";
            rect(wood,left,4,1,6,.010);
            rect(wood,left+4,4,1,6,.010);
            rect(wood,left+1,9,3,1,.010);
            rect(wood,left+1,6,3,1,.010);
        }
        void paint() {
            rect("smooth_quartz",0,0,30,20,0);
            rect("light_blue_concrete",1,3,28,16,.002);
            rect("lime_terracotta",1,3,28,4,.004);
            rect("ochre_froglight",23,13,4,4,.004);
            rect("stripped_spruce_log",6,5,2,9,.006);
            rect("stripped_spruce_log",8,11,3,1,.006);
            rect("pink_concrete",1,13,15,4,.008);
            rect("pink_concrete",3,17,9,2,.008);
            rect("pink_concrete",3,12,4,1,.008);
            rect("pink_concrete",10,12,8,2,.010);
            rect("cherry_planks",2,15,5,2,.010);
            rect("cherry_planks",8,16,6,1,.010);
            rect("cherry_planks",16,10,1,1,.010);
            rect("cherry_planks",22,11,1,1,.010);
            chair(10);
            chair(20);
            rect("red_terracotta",16,5,3,1,.010);
            rect("smooth_quartz",16,6,3,1,.010);
        }
    }

    static void models(Models m,double t) {
        if(t>=31.111) {
            // 将同一张照片夹在相册左下角，翻页骨骼覆盖另一侧。
            new Photo(m,-109.5,11.194,-.29,0,.026).paint();
            return;
        }
        if(t<27.111) return;
        // 先沿谱架从纸层间抽出，再随翻页向前飘，按绝对时间取样。
        double slide=smooth((t-27.111)/1.42);
        double fly=smooth((t-28.39)/2.64);
        double a=MusicStand.ANGLE, up=.25+.47*slide, lift=.058+.088*smooth((t-28.4)/.4);
        double y=MusicStand.Y+up*sin(a)+lift*cos(a);
        double z=MusicStand.Z+up*cos(a)-lift*sin(a);
        new Photo(m,110.5-(.34+.12*slide)*(1-fly),
            y+(3.24-y)*fly,z+(-148.93-z)*fly,
            a+toRadians(16*fly+7*sin(PI*fly)),.02).paint();
    }
}
