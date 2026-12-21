package rem.dreams;

import org.joml.Quaterniond;
import org.joml.Vector3d;
import rem.api.Project.Points;
import rem.dreams.Dreams.Score.Point;
import static rem.api.Project.Sprite.*;
import static java.lang.Math.*;

/** 每帧按歌曲秒数求值。光晕与实心部分分层，保留场景的深度遮挡。 */
final class Lights {
    static final int WHITE=0xfff9ed, ICE=0xbff9ff, AMBER=0xffbf74;
    static double ease(double x) {
        x=clamp(x,0,1);
        return x*x*(3-2*x);
    }
    static double window(double t,double a,double b,double c,double d) {
        return ease((t-a)/(b-a))*ease((d-t)/(d-c));
    }
    static double hash(int i) {
        double x=sin(i*127.1+13.07)*43758.5453;
        return x-floor(x);
    }
    static void flare(Points p,double x,double y,double z,double r,int color,double a) {
        p.sprite(HALO,x,y,z,r*2.15,color,.46*a);
        p.sprite(STAR,x,y,z,r*1.6,color,a);
        p.sprite(STAR,x,y,z-.025,r*1.04,WHITE,a);
    }

    static void piano(Points p,double x,double y,double z,double age,double length,double hold,int color,boolean black) {
        // 触键后尾光随琴键收拢，保持与落下时相同的音长映射。
        if(age<.09) {
            double tail=1-ease(age/.09);
            double strength=.65*ease((age+1.5)/.28)*tail;
            double h=clamp(.65+length*.9,.84,2.15);
            for(int j=0;j<=28;j++) {
                double u=j/28.;
                double a=strength*(1-ease((u-.18)/.82));
                p.sprite(CORE,x,y+u*h*tail,z,black?.078:.098,color,a);
            }
            p.sprite(HALO,x,y+.08,z,.29,color,.37*strength);
        }
        if(age>=0) {
            double hit=exp(-8*age);
            double a=1-ease((age-hold)/Dreams.Score.RELEASE);
            p.sprite(HALO,x,y+.1,z,.42+.35*hit,color,.48*a);
            p.sprite(STAR,x,y+.1,z,.14+.23*hit,WHITE,a);
        }
    }

    // 局部坐标为翼展和前后距离。前翅长而尖，后翅圆润，翼根与身体相接。
    private record Feather(double span,double forward,boolean hind) {}
    private static final Feather[] WINGS=wingOutline();
    private static Feather[] wingOutline() {
        double[][] curves={
            {.04,.10, .27,.48, .87,.81, 1,.67},
            {1,.67, 1.04,.25, .74,-.11, .07,-.12},
            {.07,-.12, .46,-.10, .86,-.22, .63,-.62},
            {.63,-.62, .39,-.91, .13,-.54, .04,-.14}
        };
        var shape=new Feather[56];
        for(int i=0;i<shape.length;i++) {
            double t=i%14/14.,s=1-t;
            var c=curves[i/14];
            double a=s*s*s,b=3*s*s*t,d=3*s*t*t,e=t*t*t;
            shape[i]=new Feather(a*c[0]+b*c[2]+d*c[4]+e*c[6],a*c[1]+b*c[3]+d*c[5]+e*c[7],i>=28);
        }
        return shape;
    }
    static void butterfly(Points p,Point h,Quaterniond body,double phase,
                          int color,double gain,boolean escort,double settle) {
        final double size=1.04;
        var forward=body.transformPositiveZ(new Vector3d());
        var local=new Vector3d();
        p.sprite(STAR,h.x(),h.y(),h.z(),escort?.38:.68,WHITE,gain*.78*(1-.62*settle));
        for(int j=-5;j<=4;j++) {
            double q=size*j*.066;
            p.sprite(CORE,h.x()+forward.x*q,h.y()+forward.y*q,h.z()+forward.z*q,escort?.085:.105,WHITE,gain*.84);
        }
        for(int side=-1;side<=1;side+=2) {
            for(var w:WINGS) {
                // 后翅稍迟拍，翼尖随气流滞后。两翼绕身体长轴抬起。
                double beat=phase-(w.hind?.43:0)-.31*w.span;
                double fold=.49-.62*cos(beat)+.09*sin(2*beat);
                // 落稳后缓慢合翼，偶尔轻展，后翅稍迟于前翅。
                double breath=.5+.5*cos(phase/5+h.x()*.64-(w.hind?.12:0));
                fold+=(1.15-.34*pow(breath,3)-fold)*settle;
                double angle=side*fold;
                double reach=side*w.span*size;
                double lateral=reach*cos(angle),up=reach*sin(angle);
                double q=size*(w.forward-.09*w.span*sin(beat)*(1-settle));
                body.transform(local.set(lateral,up,q));
                double x=h.x()+local.x,y=h.y()+local.y,z=h.z()+local.z;
                double brightness=gain*.80*(w.hind?.73:1);
                p.sprite(CORE,x,y,z,.09+.026*size,color,brightness);
                if(w.span>.93) p.sprite(CORE,x,y,z,escort?.055:.067,WHITE,brightness*.66);
            }
        }
    }

    // 两侧只绽开四束短星芒，舞线的小菱形与转角的双层方框呼应。
    static void smallBloom(Points fx,double x,double y,double z,double u,int color,double gain,boolean side) {
        if(u<0 || u>=1) return;
        double expand=1-pow(1-min(1,u/.72),3);
        double radius=(side?.72:1.12)*(.16+.84*expand);
        double alpha=gain*ease(u/.09)*(1-ease((u-.32)/.68));
        for(int arm=0;arm<4;arm++) {
            double angle=arm*PI/2+(side?PI/4:0), c=cos(angle), s=sin(angle);
            int steps=side?5:14;
            for(int j=0;j<steps;j++) {
                double q=j/(double)steps;
                double a=side?1-.55*q:1-q, b=side?0:q;
                double dx=radius*(a*c-b*s), dz=radius*(a*s+b*c);
                fx.sprite(CORE,x+dx,y,z+dz,side?.104:.098,color,alpha*(side?.85-.6*q:.73));
            }
            fx.sprite(STAR,x+radius*c,y,z+radius*s,side?.24:.32,side?color:WHITE,.78*alpha);
        }
    }

    // 音符展开四片菱形星芒，折点沿地面展开双层方框。
    static void bloom(Points p,double x,double y,double z,double u,int color,double gain,Quaterniond arrival) {
        boolean corner=arrival==null;
        var v=new Vector3d();
        if(u<0 || u>=1) return;
        // 保留击拍的快速展开，只拉长停留与余辉。
        double expand=min(1,u*(corner?1.4:1.53));
        double fade=gain*(1-ease((u-.18)/.82)), r=(corner?2.24:.86)*(1-pow(1-expand,3))+.12;
        for(int arm=0;arm<4;arm++) {
            double angle=arm*PI/2+.42*u+(corner?0:PI/4);
            double c=cos(angle),s=sin(angle);
            int steps=corner?28:16;
            for(int i=0;i<steps;i++) {
                double f=i/(double)steps;
                double a=corner?1-f:.66+.34*(1-4*abs(f-.5));
                double b=corner?f:.15*(abs(4*f-3)-abs(4*f-1))*(1-abs(2*f-1));
                double dx=r*(a*c-b*s),d=r*(a*s+b*c);
                if(corner) v.set(dx,0,d);
                else arrival.transform(v.set(dx,d,0));
                p.sprite(CORE,x+v.x,y+v.y,z+v.z,corner?.16:.09,color,fade);
                if(corner) p.sprite(CORE,x+dx*.71,y+.06,z+d*.71,.106,ICE,fade*.85);
            }
            if(corner) v.set(r*c,0,r*s);
            else arrival.transform(v.set(r*c,r*s,0));
            p.sprite(STAR,x+v.x,y+v.y,z+v.z,corner?.65:.36,WHITE,fade);
        }
    }

    static void sky(Points p,double t,double z) {
        // 星屑固定在世界坐标，经过镜头后再循环。
        for(int i=0;i<160;i++){
            double d=hash(i)*108-z;
            d-=floor((d+8)/108)*108;
            double x=(hash(i+700)-.5)*91, y=1.2+hash(i+3000)*37;
            double twinkle=.5+.5*sin(i+t*(1+hash(i+2000)*2));
            double a=(.28+.68*twinkle)*ease((100-d)/15)*ease((d-3)/16);
            p.sprite(STAR,x,y+.55*sin(t+i),d+z,.06+.17*hash(3*i)*twinkle,i%6==0?AMBER:ICE,a);
        }
    }

    static void wave(Points p,double x,double z,double age,int color) {
        if(age<0 || age>1.45) return;
        for(int i=0;i<72;i++){
            double a=i*TAU/72,r=.15+age*4;
            p.dot(x+r*cos(a),.16+.15*sin(6*a+age*8),z+r*sin(a),.16,color,1-ease(age/1.45));
        }
    }

    static void strike(Points p,double x,double y,double z,double age,int color,double gain) {
        if(age<0 || age>.72) return;
        double a=gain*(1-ease(age/.72));
        flare(p,x,y,z,1.5*exp(-4*age)+.32,color,a);
        for(int k=0;k<54;k++){
            double angle=k*TAU/54,r=.16+age*4.6;
            p.dot(x+r*cos(angle),y+r*sin(angle),z+.3*cos(2*angle),.16,color,a);
            if(k%2==0) {
                double d=age*(4+6*hash(k));
                p.sprite(STAR,x+d*cos(angle),y+d*sin(angle)-age*age*5,z+age*(hash(k+3)-.5)*7,
                    .17+.23*hash(k+1),k%4==0?WHITE:color,a);
            }
        }
    }

}
