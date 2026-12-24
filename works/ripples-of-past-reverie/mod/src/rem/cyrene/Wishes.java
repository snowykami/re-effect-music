package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;
import static rem.cyrene.Field.RELEASE;

/** 麦田的回声。所有位置均由落点、粒子编号和演出秒数直接求得。 */
final class Wishes {
    private static final int GOLD=0xffd078, ROSE=0xffaed7, LILAC=0xd3bcff;
    private static double fraction(double seed) {
        double value=sin(seed*78.233)*43758.5453;
        return value-floor(value);
    }

    static void draw(Points p,double t,double[][] notes,double cameraZ) {
        double sustain=0,accent=0;
        for(double[] n:notes) {
            double age=t-n[0];
            if(age<0) break;
            if(n[0]<50.6665 || n[3]!=0 || age>3) continue;
            sustain=max(sustain,smooth(age*4)*smooth((n[4]+.8-age)/.8)*min(1,n[4]));
            accent=max(accent,exp(-6*age)*n[2]/100);
        }
        double fade=smooth((76-t)/1.78);
        for(int i=1;i<=84;i++) {
            double z=136+43*fraction(i)+.45*cos(t*.7+i);
            double d=z-cameraZ;
            if(d<2 || d>25) continue;
            double x=-110+23*(fraction(i+91)-.5)+.61*sin(t*.63+i);
            double y=11.7+2.8*fraction(i+187)+.53*cos(t*.85+i);
            double gain=fade*smooth((d-2)/4)*smooth((25-d)/8)*(.42+.3*sustain)*(.58+.42*sin(t*2+i));
            p.sprite(Sprite.CORE,x,y,z,.041,GOLD,gain);
            p.sprite(Sprite.HALO,x,y,z,.18,GOLD,gain*.31);
        }
        for(var hit:Field.LANDINGS) {
            double age=t-hit.time();
            if(age<.3 || age>10) continue;
            double strength=.26+.74*smooth((hit.time()-57)/8);
            for(int i=1;i<=240;i++) {
                double id=i+hit.x()*11;
                double radius=9*fraction(id);
                double u=(age-.3-radius*.23)/(4+3*fraction(id+411));
                if(u<=0 || u>=1) continue;
                double angle=i*2.39996;
                double x=hit.x()+radius*cos(angle)*(1+.66*u)+2*u*sin(5*u+angle);
                double z=hit.z()+radius*sin(angle)+9*u;
                double y=11.1+u*(3+strength*16)*(.32+fraction(id+91));
                double alpha=fade*strength*.68*smooth(7*u)*smooth((1-u)*3);
                p.sprite(Sprite.CORE,x,y,z,.038+.045*u,u<.24?GOLD:i%3==0?LILAC:ROSE,alpha);
            }
        }
        if(t>=Field.LANDINGS.get(0).time() && t<75.11) butterfly(p,t,accent);
    }

    // 前两只从落星处先行，其余依次随起音离开麦田。每只携带大蝶的一段相邻笔画，沿切线飞行后散入翅脉。
    private static final double[] LIFT={62.222230,63.333341,63.555564,63.777786,64.000008,
            64.222230,64.888897,65.111119,65.777786};

    private static double beat(double t) {
        return .18+.24*cos((t-68)*PI/Stage.BEAT);
    }
    // 粉线从右前翅尖离开，固定分离瞬间的位置，避免尾迹随振翅摆动。
    static final double TIP_X=-110.5-4.31*1.07*cos(beat(RELEASE));
    static final double TIP_Y=25.12+4.31*.95;
    static final double TIP_Z=188.5+4.31*1.07*sin(beat(RELEASE));

    private static void butterfly(Points p,double t,double accent) {
        double wingBeat=beat(t);
        double fade=smooth((75.11-t)/.6);
        for(int k=0;k<2*LIFT.length;k++) {
            // 前两处落星各惊起一只蝶，之后与同伴一起合成大蝶。
            var hit=k==1 || k==3 ? Field.LANDINGS.get(k/2) : null;
            double start=hit!=null?hit.time():LIFT[k/2];
            double age=t-start;
            if(age<=0) continue;
            double side=k%2==0?1:-1, phase=k*2.399963;
            double span=68.35+.55*sin(phase)-start;
            double u=min(1,age/span);
            double x0=hit!=null?hit.x()+110:k==0?4.5:side*(2+12*fraction(k+3));
            double z0=hit!=null?hit.z():k==0?169.5:163+14*fraction(k+73);
            double bend=sin(PI*u),turn=phase+6*u;
            double x=-110+x0*(1-u)+side*4*u+2.2*bend*sin(turn);
            double y=11.18+12.8*u+.68*bend*sin(9*u+phase);
            double z=z0+(187-z0)*u;
            double vx=side*4-x0+2.2*(PI*cos(PI*u)*sin(turn)+6*bend*cos(turn));
            double vy=12.8+.68*(PI*cos(PI*u)*sin(9*u+phase)+9*bend*cos(9*u+phase));
            double vz=187-z0,h=hypot(vx,vz),len=hypot(h,vy);
            double rx=vz/h,rz=-vx/h;
            double beat=phase+age*(15+1.5*sin(phase));
            double size=.53+.24*fraction(k+106);
            int color=k%4==0?LILAC:k%4==1?0xffe5be:ROSE;
            if(age<1.3) p.pointLight(x,y,z,color,.4*fade*smooth(age/.15)*smooth((1.3-age)/.7),3.8);
            for(int j=0;j<151;j++) {
                int id=k*151+j;
                int small=3*j;
                double dx=size*ButterflyShape.X[small],dy=size*ButterflyShape.Y[small];
                double angle=.39*cos(turn)+signum(dx)*(.37+.83*sin(beat-.28*abs(dx)));
                double lat=dx*cos(angle),up=dx*sin(angle);
                double sx=x+dy*vx/len+lat*rx+up*vy*rz/len;
                double sy=y+dy*vy/len+up*h/len;
                double sz=z+dy*vz/len+lat*rz-up*vy*rx/len;

                int a=id*ButterflyShape.COUNT/(151*LIFT.length*2);
                double join=smooth((u-.56-.09*fraction(id+35))/.35);
                double dust=smooth((t-RELEASE-.74*fraction(id+16))/2.5);
                double jitter=.042+.38*(1-join);
                double wx=4.31*ButterflyShape.X[a],wy=4.31*ButterflyShape.Y[a];
                double tx=-110.5+wx*cos(wingBeat)+jitter*sin(id*1.27);
                double ty=25.12+wy+jitter*cos(id*3.87);
                double tz=188.5+abs(wx)*sin(wingBeat)+.13*cos(id);
                double px=sx+(tx-sx)*join+dust*(30*fraction(id+27)-14);
                double py=sy+(ty-sy)*join+dust*(4+14*fraction(id+42));
                double pz=sz+(tz-sz)*join+dust*7;
                boolean vein=a<ButterflyShape.BODY && a%ButterflyShape.SIDE>=128;
                boolean fine=small<ButterflyShape.BODY && small%ButterflyShape.SIDE>=128;
                double alpha=fade*smooth(age*3)*(.78+.19*accent)*(1-dust)
                        *((fine?.38:.82)*(1-join)+(vein?.46:.86)*join);
                p.dot(px,py,pz,.031+.028*join,Constellations.tint(color,vein?LILAC:ROSE,join),alpha);
                if(j==0 || j==71) p.sprite(Sprite.STAR,px,py,pz,.11+.16*join,0xffedc9,alpha);
            }
        }
    }
}
