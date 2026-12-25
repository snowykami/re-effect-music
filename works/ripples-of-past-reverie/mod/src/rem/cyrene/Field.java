package rem.cyrene;

import java.util.List;
import rem.api.Project.Pose;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/** 许愿田野。高音的落点是流星最亮的时刻，低音在麦穗间传开。 */
final class Field {
    private static final double BEGIN=50.667, END=76;
    // 只缩放相对起音的飞行时间，保留尾迹的空间长度与真实的命中时刻。
    private static final double SPEED=.8;
    // 以屏幕中心为零、半高为一，命中线固定在自上而下 33% 处。
    private static final double HIT=.34;
    // 取自旋律延音的起音秒数。坐标落在 meadow.py 中真实麦田格的中心。
    record Landing(double time,double x,double z) {}
    // “尖”的长音。蝴蝶落下的光点与逆行星共用同一株麦穗。
    private static final Landing WISH=new Landing(72.888898,-121.5,194.5);
    private static final double FALL=1.1;
    static final double RELEASE=WISH.time-FALL/SPEED;
    static final List<Landing> LANDINGS=List.of(
        new Landing(54.888896,-112.5,163.5),
        new Landing(57.555563,-112.5,159.5),
        new Landing(62.222230,-105.5,169.5),
        new Landing(65.777786,-108.5,174.5),
        WISH);
    private static final double TOP=11.04;
    private record Grain(double x,double z,double h,double size) {}
    private static final Grain[] FIELD=seeds();

    // 麦穗坐标只采样一次。光浪经过时只改变亮度，细小星尘从同一处扬起。
    private static Grain[] seeds() {
        var rng=new java.util.Random(16795);
        var grains=new Grain[14500];
        for(int i=0;i<grains.length;i++) {
            double x=rng.nextDouble(-130,-90),z=rng.nextDouble(137,196);
            grains[i]=new Grain(x,z,.043*sin(x*2+z)+rng.nextDouble(-.025,.025),rng.nextDouble(.026,.062));
        }
        return grains;
    }
    // 从林窗出场时渐入冷色天光。近灯掠过林冠，远灯只照山脊，避开麦田暖灯。
    static void moonlight(Points p,double t) {
        double gain=Cyrene.Score.smooth((t-47)/3.8)*Cyrene.Score.smooth((END-t)/1.6);
        for(int i=-1;i<=1;i++) {
            p.pointLight(-110+i*58,53,234,0x8dbfff,.175*gain,90);
            p.pointLight(-110+i*43,32,198,0x86beeb,.094*gain,47);
        }
    }

    static void draw(Points p,double t,Cyrene.Score score) {
        var notes=score.notes();
        var camera=score.camera(t);
        NightSky.draw(p,camera);
        // 以低音作为和声根音的提示，逐次平滑改变麦浪的暖色。
        double warmth=.5;
        notesLoop: for(var n:notes) {
            if(n[0]<BEGIN-.001) continue;
            double age=t-n[0];
            if(age< -1.35/SPEED) break;
            if(n[0]>=END) break;
            if(n[3]!=0 && age>=0 && n[1]<54) {
                double shade=.5+.5*cos(n[1]*PI/6);
                warmth+=(shade-warmth)*min(1,age/.7);
            }
            if(age>4.2) continue;
            if(n[3]==0) {
                for(var hit:LANDINGS) if(abs(hit.time-n[0])<.001) {
                    if(hit==WISH) wish(p,age,n[4],n[2]/90.);
                    landing(p,age,hit,n[2]/90.);
                    continue notesLoop;
                }
                if(age<1.7/SPEED) meteor(p,age,n,score.camera(max(BEGIN,n[0])));
            } else if(age>=0) grain(p,age,n,warmth,score.camera(max(BEGIN,n[0])).z());
        }
        Wishes.draw(p,t,notes,camera.z());
    }

    private static void wish(Points p,double age,double length,double power) {
        // 从右侧上翅分离，触麦前只保留纤细的粉色引线，长音托起金白星核。
        for(int j=0;j<112;j++) {
            double f=j/112.,a=age*SPEED-.58*f;
            if(a< -FALL || a>length+.4) continue;
            double x,y,z,fade;
            int tint;
            if(a<0) {
                if(age>=0) continue;
                double u=1+a/FALL;
                x=WISH.x+(Wishes.TIP_X-WISH.x)*(1-u)-1.8*sin(PI*u);
                y=TOP+(Wishes.TIP_Y-TOP)*(1-u*u);
                z=WISH.z+(Wishes.TIP_Z-WISH.z)*(1-u);
                fade=Cyrene.Score.smooth(u*12)*Cyrene.Score.smooth(1-f);
                tint=0xffb8d8;
            } else {
                // 落星熄灭，留十二帧涟漪，再从麦穗抽出新星。
                if(a<.2*SPEED) continue;
                a-=.2*SPEED;
                double u=a/(length-.2*SPEED);
                x=WISH.x+18*u+1.6*sin(PI*u);
                y=TOP+34*u*(.64+.36*u);
                z=WISH.z+9*u;
                // 逆行星在切向水道前收光，延音长度仍以原曲为准。
                fade=Cyrene.Score.smooth((length+.69-a/SPEED)/.62);
                tint=j<12?0xfff6cf:0xffce82;
            }
            double alpha=power*fade*(1-f)*(1-f);
            if(j==0) {
                p.pointLight(x,y,z,tint,.8*alpha,6);
                double size=a<0?.52:.86+.19*exp(-5*a);
                p.sprite(Sprite.HALO,x,y,z,2.4*size,tint,alpha*.52);
                p.sprite(Sprite.STAR,x,y,z,size,tint,alpha);
            }
            p.sprite(Sprite.CORE,x,y,z,(a<0?.14:.17)*(1-.69*f),tint,alpha);
            if(a>0 && j%3==0)
                p.dot(x+.64*f*sin(j*2.4),y-.6*f,z+.45*f*cos(j*2.4),.073,0xffe4ad,alpha*.72);
        }
    }

    private static void landing(Points p,double age,Landing hit,double power) {
        // 入射轨迹向右上方反推，头部触麦后尾迹继续滑进同一落点。
        if(hit!=WISH && age*SPEED<.29) for(int j=0;j<128;j++) {
            double u=j/128.,lead=.29*u-age*SPEED;
            if(lead<0) continue;
            double x=hit.x-49*lead, y=TOP+34*lead, z=hit.z+7*lead;
            double glow=power*(1-u)*(1-.62*u);
            if(j==0) {
                p.pointLight(x,y+.42,z,0x88dfff,.84*glow,5);
                p.sprite(Sprite.HALO,x,y,z,1.42,0x88dfff,.42*glow);
                p.sprite(Sprite.STAR,x,y,z,.72,0xd3f6ff,glow);
            }
            p.sprite(Sprite.CORE,x,y,z,.19-.13*u,0x8bdfff,glow);
        }
        if(age<0) return;
        if(age<.85) p.pointLight(hit.x,TOP+.56,hit.z,hit==WISH?0xffb8d8:0xffcd82,
                                 power*exp(-5*age),5.5);
        if(hit==WISH && age<1.5) {
            double radius=.32+4.8*age;
            for(int i=0;i<156;i++) {
                double angle=2*PI*i/156;
                p.dot(hit.x+radius*cos(angle),TOP+.06,hit.z+radius*sin(angle),
                      .082,0xffb8d8,power*(1-age/1.5));
            }
        }
        if(hit!=WISH && age<.7) {
            p.sprite(Sprite.STAR,hit.x,TOP,hit.z,.84,0xffedb2,power*exp(-6*age));
            p.sprite(Sprite.HALO,hit.x,TOP,hit.z,1.2+age,0xffd68e,.55*power*exp(-5*age));
        }
        double gain=power*(1-age/4.2);
        for(int j=0;j<FIELD.length;j++) {
            var g=FIELD[j];
            double dx=g.x-hit.x,dz=g.z-hit.z;
            double lag=age-(sqrt(dx*dx+dz*dz)+g.h*5)/4.8;
            if(lag<0 || lag>=1.45) continue;
            if(lag<.46) {
                double shine=sin(PI*lag/.46);
                p.dot(g.x,TOP+g.h,g.z,g.size*1.76,0xffcf72,gain*shine);
            }
            if(j%6==0) {
                double u=lag/1.45;
                p.dot(g.x+.57*u,TOP+g.h+u*(.3+g.size*21),g.z-.38*u,
                      g.size*.86,0xffe5a2,gain*sin(PI*u));
            }
        }
    }

    private static void meteor(Points p,double age,double[] n,Pose camera) {
        // 反投影到音头时相机前方的固定平面。路径在世界空间为直线，运镜不会牵动已飞出的尾迹。
        double yaw=toRadians(camera.yaw()),pitch=-toRadians(camera.pitch());
        double sy=sin(yaw),cy=cos(yaw);
        double sp=sin(pitch), cp=cos(pitch);
        double depth=44+5*cos(n[1]);
        double height=depth*tan(toRadians(camera.fov()*.5));
        double seed=n[1]*2.39996+n[0]*3;
        // 同一音高始终击中同一点，屏幕从左至右对应低音到高音。
        double target=(n[1]-80)*.068;
        double speed=4.6+.32*cos(seed);
        // 蝶群升起后让出中央亮度，保留每个音头的独立闪光。
        double focus=Cyrene.Score.smooth((n[0]-61)/5);
        // 星核倒飞时让出夜空，保留极淡的旋律落点。
        double hush=Cyrene.Score.smooth((n[0]+age-RELEASE)/1.28);
        double power=n[2]/96.*(.77-.53*focus)*(1-.92*hush);
        double flash=age<0?0:exp(-age*age*110);
        int tint=n[1]>=85 ? 0xc5f5ff : 0x80d6ff;
        // 以视口半高为单位。延迟每一粒自己的进入和退出，避免整条尾巴一起截断。
        for(int j=0;j<=128;j++) {
            double f=j/128., a=age*SPEED-.19*f;
            double u=target-speed*a;
            if(abs(u)>4.5) continue;
            double v=HIT-(.89+.15*sin(seed))*a;
            double right=u*height, up=v*height;
            double forward=depth*cp-up*sp;
            double x=camera.x()-right*cy-forward*sy;
            double y=camera.y()+depth*sp+up*cp;
            double z=camera.z()-right*sy+forward*cy;
            double gain=power*(.84+.30*flash)*(1-f)*(1-.64*f);
            if(j==0) {
                p.sprite(Sprite.HALO,x,y,z,1.46+.52*flash,tint,(.36+.32*flash)*power);
                p.sprite(Sprite.STAR,x,y,z,.61+.58*flash,0xe1faff,gain);
            }
            p.sprite(Sprite.CORE,x,y,z,.174*(1-.67*f),tint,gain);
        }
    }

    private static void grain(Points p,double age,double[] n,double warmth,double cameraZ) {
        boolean bass=n[1]<54;
        if(age>=(bass?3.2:1.25)) return;
        double center=-110+(52-n[1])*.52, z0=cameraZ+7;
        double power=n[2]/90.;
        int tint=0xff0000 | ((181+(int)(48*warmth))<<8) | (76+(int)(55*warmth));
        if(age<.24) p.sprite(Sprite.STAR,center,TOP,z0,.16,0xffecb9,power*exp(-14*age));
        for(var g:FIELD) {
            double dx=g.x-center,dz=g.z-z0;
            if(abs(dx)>(bass?16:5.8) || dz<0 || dz>23) continue;
            // 低音横跨田野，较高伴奏由小片麦穗应答。
            double lag=age-(bass?(dz+.031*dx*dx+.75*sin(dx*.71)+g.h*6)/8.5
                                  :sqrt(dx*dx+dz*dz)/7);
            double phase=lag/(bass?.56:.28);
            if(phase<=0 || phase>=1) continue;
            double gloss=power*(bass?.54:.77)*sin(PI*phase)*(1-abs(dx)/(bass?16:5.8));
            p.dot(g.x,TOP+g.h,g.z,g.size,tint,gloss);
        }
    }
}
