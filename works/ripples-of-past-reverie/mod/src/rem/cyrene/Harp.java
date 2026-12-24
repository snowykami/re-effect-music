package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 秋千后方的光弦。左手分解和弦从低到高映射到由长到短的弦。 */
final class Harp {
    private static final double START=111.111, END=130.6665, PLUCK=.36;
    private static final int GOLD=0xffd28d, PEARL=0xfff0cf;
    private static final int[] PITCH={48,50,51,53,55,57,58,60,62,63,65,66,67,69,70};

    // 琴身略向舞台中心转，弦架与共鸣箱同时给出弦的两个固定端。
    private static double x(double u){return 116.65-2.84*u;}
    private static double z(double u){return 269.55-.65*u;}
    private static double neck(double u){return 6.54-.65*u-.4*sin(1.28*PI*u);}
    private static double board(double u){return 3.46+2.27*u-.21*sin(PI*u);}

    private static void frame(Points p,double t,double fade){
        for(int j=0;j<=200;j++){
            double u=j/200., x=x(u), z=z(u), y=neck(u), b=board(u);
            double light=fade*(.74+.2*cos(u*12-t*2));
            p.dot(x,y,z,.031,GOLD,light);
            p.dot(x,y+.095,z,.016,PEARL,.75*fade);
            p.dot(x,b,z,.036,GOLD,light);
            p.dot(x,b-.27*(1-u)-.06,z,.024,PEARL,light);
            double bow=.14*sin(PI*u);
            p.dot(x(0)+bow,board(0)+(neck(0)-board(0))*u,z(0),.034,GOLD,light);
            p.dot(x(0)+bow+.105,board(0)+(neck(0)-board(0))*u,z(0),.018,PEARL,light);
            if(j<=32) {
                double f=j/32.;
                p.dot(x(1)-.09*sin(PI*f),board(1)+(neck(1)-board(1))*f,z(1),.024,GOLD,fade);
            }
            if(j%8==0) p.dot(x,b-.03-.135*(1-u),z,.028,Stage.PINK,.7*fade);
        }
        for(int j=0;j<96;j++){
            double a=2*PI*j/96;
            p.dot(x(0)+.15+.43*cos(a),3.22+.12*sin(a),z(0)+.15*sin(a),.037,GOLD,fade);
            double r=.24*j/96;
            p.dot(x(0)+r*cos(2*a),6.64+r*sin(2*a),z(0),.026,PEARL,fade);
        }
        if(t>=START+.48) p.sprite(Sprite.STAR,x(0),6.64,z(0),.31,GOLD,fade*smooth((t-START-.48)/.14));
    }

    // 每粒金粉以自己的落点为种子，先收拢成琴框，再从弦轴向下铺弦。
    private static Points dust(Points p,double age) {
        if(age>=.48) return p;
        return (x,y,z,r,rgb,gain)->{
            double phase=x*217+y*137+z*83;
            double drift=1-smooth(age/(.40+.08*cos(phase)));
            p.dot(x+drift*1.65*cos(phase+age*3),y+drift*1.34*sin(phase+age*3),
                z+drift*sin(phase*4),r*(1-.38*drift),rgb,gain*(1-.37*drift));
        };
    }

    static void draw(Points p,double t,double[][] notes){
        double elapsed=t-START, fade=smooth(elapsed/.17)*smooth((END-t)/.38);
        frame(dust(p,elapsed),t,fade*(1-.4*smooth((t-125.5)/.85)));
        if(elapsed<.48) return;
        for(int i=0;i<PITCH.length;i++){
            double u=(i+1.)/(PITCH.length+1), x=x(u), z=z(u), base=board(u), len=neck(u)-base;
            double reach=smooth((elapsed-.48-.09*u)/.27);
            double a=0,b=0,c=0,lit=0,front=-1;
            for(var n:notes){
                if(n[0]>t) break;
                double age=t-n[0];
                if(n[0]<START || n[0]>=END || age>1.65 || n[3]!=1 || n[1]!=PITCH[i]) continue;
                // 三角形初位移的前三阶正弦模态，高阶衰减更快。频率降到 60 帧下可辨认的范围。
                double strength=min(1,n[2]/90.), phase=2*PI*4.5*pow(2,(n[1]-48)/18)*age;
                double amp=.078*strength*exp(-3.8*age);
                a+=amp*sin(PI*PLUCK)*cos(phase);
                b+=amp*.25*sin(2*PI*PLUCK)*cos(2*phase)*exp(-3*age);
                c+=amp/9*sin(3*PI*PLUCK)*cos(3*phase)*exp(-6*age);
                lit=max(lit,exp(-3*age));
                front=age*4.2;
                double life=age/1.16;
                if(life<1){
                    double y=base+PLUCK*len;
                    double hit=x+a*sin(PI*PLUCK)+b*sin(2*PI*PLUCK)+c*sin(3*PI*PLUCK);
                    p.sprite(Sprite.STAR,hit,y,z,.28,PEARL,fade*exp(-8*age));
                    p.sprite(Sprite.HALO,hit,y,z,.43,Stage.ICE,.62*fade*exp(-5*age));
                    p.rotatedSprite(Piano.glyph(n[0],n[4]),x+.68*life,y+1.48*life,z-.45*life,
                        .26,Stage.ICE,fade*smooth(age/.075)*(1-smooth((life-.45)/.55)),.2*sin(4*life));
                }
            }
            p.dot(x,neck(u)+.05,z,.055,PEARL,fade*reach);
            int steps=(int)ceil(len/.024);
            for(int j=0;j<=steps;j++){
                double v=(double)j/steps;
                if(v<1-reach) continue;
                double dx=a*sin(PI*v)+b*sin(2*PI*v)+c*sin(3*PI*v);
                // 拨弦点的亮线向两端传播，波头通过后留下短暂余辉。
                double behind=front-abs(v-PLUCK)*len;
                double glow=behind>=0?lit:0;
                p.dot(x+dx,base+len*v,z,.018+.018*glow,Stage.ICE,fade*(.38+.62*glow));
                if(behind>=0 && behind<.23)
                    p.sprite(Sprite.CORE,x+dx,base+len*v,z,.045,PEARL,fade*(1-behind/.23));
            }
        }
    }
}
