package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/** 午夜麦田的远星。按方向布星，只抵消机位平移，保留镜头抬升时的视角变化。 */
final class NightSky {
    private record Star(double x,double y,double z,double size,int rgb,double alpha) {}
    private static final Star[] SKY=stars();

    private static Star[] stars() {
        var rng=new java.util.Random(3316968660L);
        var sky=new Star[2160];
        for(int i=0;i<sky.length;i++) {
            // 在朝 +Z 的天幕上取方向。银河避开画面中心和顶部字幕，留一条暗尘带。
            double u=rng.nextDouble(-1.23,1.23);
            boolean band=i>=900;
            double lane=.47-.16*u+.025*sin(7*u);
            double v=band?lane+copySign(.024+.061*abs(rng.nextGaussian()),rng.nextDouble()-.5)
                         :rng.nextDouble(.065,.99);
            double z=135/sqrt(1+u*u+v*v);
            double brightness=pow(rng.nextDouble(),5);
            double gain=band?.22+.22*brightness:.18+.45*brightness;
            gain*=1-.82*max(0,1-abs(u)*1.6)*Math.clamp((v-.49)/.14,0,1);
            gain*=Math.clamp((v-.065)/.16,0,1);
            int color=switch(rng.nextInt(10)) {
                case 0 -> 0xffdea7;
                case 1,2 -> 0xe1caff;
                case 3,4 -> 0xe8faff;
                default -> 0x9bcfff;
            };
            double radius=z*(band?.00102+.00055*brightness:.00097+.00126*brightness);
            sky[i]=new Star(z*u,z*v,z,radius,color,gain);
        }
        return sky;
    }

    static void draw(Points p,rem.api.Project.Pose camera) {
        double x=camera.x(),y=camera.y(),z=camera.z();
        for(var s:SKY) {
            p.sprite(Sprite.CORE,x+s.x,y+s.y,z+s.z,s.size,s.rgb,s.alpha);
            if(s.alpha>.56)
                p.sprite(Sprite.STAR,x+s.x,y+s.y,z+s.z,2.15*s.size,s.rgb,.33*s.alpha);
        }
    }
}
