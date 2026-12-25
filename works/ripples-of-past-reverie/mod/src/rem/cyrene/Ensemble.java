package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import rem.api.Project.Pose;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/** 以乐台中心为原点，观众沿 -Z 望向舞台。 */
final class Ensemble {
    private static final double REVEAL=86.444;
    static final double X=44.5,Y=9,Z=-62;
    static boolean active(double t) { return t>=80 && t<90.667; }
    private static final int[] INK={0x83eeff,0xffabd9,0xffd584,0x9cbaff};
    private static final String[] COMMANDS={"command_block","chain_command_block","repeating_command_block"};
    private static void commandRail(Models m,double x,double z,double direction,double push) {
        for(int i=0;i<COMMANDS.length;i++) {
            double cx=x+direction*(i-1)*.415;
            m.block(COMMANDS[i],cx-.18,Y+1.568,z-.18,.36,.36,.36,0);
            double level=Cyrene.Score.smooth((push-i*.32)/.18);
            m.block("redstone_lamp",cx-.078,Y+1.201,z+direction*.24-.06,.156,.105,.12,0);
            if(level>0) {
                double w=.124*level;
                m.luminous("shroomlight",cx-w/2,Y+1.19,z+direction*.303-.006,w,.078,.012,0,level);
            }
        }
    }
    static double dawn(double t) {
        return Cyrene.Score.smooth((t-89.333)/1.111);
    }
    private static boolean drum(double[] note) {
        return note[3]==1 && abs(note[0]*2.25-rint(note[0]*2.25))<.04;
    }
    private static double burst(int j) { return 79.88+j*1.777778; }

    // 从绝对时刻回查事件，暂停、跳转与离线导出都不依赖上一帧。
    private static void logTime(Models m,int row,double time) {
        m.prop("rem_cyrene:log_time",X-1.01+16*1.02/376,Y+2.135-(70+58*row)*.44/258,
                Z+9.936,0,0,0,1,round((time-80)*10));
    }
    private static void telemetry(Models m,double t) {
        // S/C 共享墙钟采样窗口，R 用当前帧率，A 显示 PCM 的 kHz。
        int hz=m.audioSampleRate();
        int[] rates={m.ticksPerSecond(true),m.ticksPerSecond(false),m.framesPerSecond(),
                     hz>0?hz/1000:-1};
        for(int row=0;row<rates.length;row++) {
            boolean ref=row<2 && m.offline();
            int rate=ref?20:rates[row];
            // 波形分档显示，读数单独选帧，不受图集波形档位上限影响。
            int density=row<2?rate:(rate+7)/8;
            int slot=ref?32:rate<0?31:min(density,30);
            int phase=rate<=0?0:(int)floor((t-REVEAL)*24)%8;
            double y=Y+3.5925-row*.125;
            m.prop("rem_cyrene:tps",X-2.86,y,Z+9.736,0,0,0,1,(row*33+slot)*8+phase);
            int value=rate<0?1000:rate>999?1001:rate;
            m.prop("rem_cyrene:clock_value",X-2.86,y,Z+9.738,0,0,0,1,value);
        }
        // 每行七位表示乐台周围客户端已加载区块，中心格标记乐台。
        for(int row=0;row<5;row++) {
            int mask=0;
            for(int i=0;i<7;i++)
                if(m.chunkLoaded((int)floor(X/16)+i-3,(int)floor(Z/16)+row-2)) mask|=1<<i;
            m.prop("rem_cyrene:chunks",X-2.86,Y+2.82-row*.10,Z+9.736,0,0,0,1,
                   mask+(row==2?128:0));
        }
    }

    static void models(Models m,double t,String language,double[][] notes) {
        if(t>=REVEAL) {
            // 静态图集按语言选帧，仪表单独沿用演出时钟。
            m.prop("rem_cyrene:booth",X,Y,Z+9.5,0,0,0,1,"en".equals(language)?1:"ja".equals(language)?2:0);
            m.prop("rem_cyrene:meters",X,Y,Z+9.5,0,0,0,1,t-REVEAL);
            telemetry(m,t);
            double trail=-1,ring=-1;
            for(double[] note:notes) {
                if(note[0]>t) break;
                if(note[0]<80) continue;
                trail=note[0];
                if(drum(note)) ring=note[0];
            }
            if(trail>=0) logTime(m,0,trail);
            if(ring>=0) logTime(m,1,ring);
            for(int j=5;j>=0;j--) if(burst(j)<=t) {
                logTime(m,2,burst(j));
                break;
            }
            m.prop("rem_cyrene:luna",X+.75,Y,Z+11.2,0,180,0,1,t);
            double push=dawn(t);
            commandRail(m,X-2.54,Z+10.22,1,push);
            commandRail(m,X+2.68,Z+13.41,-1,push);
            m.prop("rem_cyrene:dawn_dial",X+.065,Y+1.09,Z+10.47,0,0,0,1,push);
            // 屏幕上的游标与本小节同步。
            m.luminous("sea_lantern",X-2.02+1.95*(t-REVEAL)/(90.667-REVEAL),Y+1.445,Z+9.94,.013,.285,.012,0,.9);
        }
        // 沿台口镶两道金边，中间嵌青色菱形纹。
        for(int i=0;i<2;i++)
            m.block("gold_block",X-5.94,Y+.006,Z+1.56+.31*i,11.88,.012,.036,0);
        for(int i=-13;i<=13;i++) for(int j=-2;j<=2;j++) {
            double w=.05*(3-abs(j));
            m.block(i%3==0?"waxed_oxidized_copper":"cut_sandstone",X+i*.42-w/2,Y+.005,Z+1.708+.042*j,w,.01,.042,0);
        }
        m.block("cherry_planks",X-1.53,Y+.22,Z-3.1,3.9,.22,2.72,0);
        Harp.QUARTET.model(m);
        m.prop("rem_cyrene:harpist",X-2.12,Y,Z+.36,0,0,0,1,t);
        m.prop("rem_cyrene:lyre",X-.49,Y,Z+.84,0,-6,0,1,t);
        m.prop("rem_cyrene:drummer",X+1.03,Y+.22,Z-1.65,0,-9,0,.94,t);
        m.prop("rem_cyrene:pipes",X+2.83,Y,Z+.04,0,-18,0,1,t);
    }

    static void draw(Points p,double t,double[][] notes,double[][] pins) {
        // 舞台两侧交叉打光，光锥止于台口，避免照亮后面的控制室。
        for(int side:new int[]{-1,1})
            p.spotLight(X+side*3.3,Y+4.8,Z+2.8,side<0?0xffd4b1:0xc3e4ff,.78,9,
                        X-side*.75,Y+1.2,Z,39);
        if(t>=REVEAL) {
            double push=dawn(t);
            // 主屏与两翼投冷色柔光，拨盘转动时暖光沿桌面向上展开。
            p.pointLight(X+.48,Y+1.78,Z+10.12,0x78e7ff,.34,2.6);
            for(int side:new int[]{-1,1})
                p.pointLight(X+side*2.5,Y+2.1,Z+10.42,0x67ffc6,.27,3);
            p.pointLight(X+.065,Y+1.36,Z+10.47,0xffb451,.15+.55*push,1.1+push);
            for(int j=0;j<7*11;j++) {
                int i=j%7;
                double power=.5+.44*sin(8*t+j*4.);
                p.dot(X-3.38+i*1.19,Y+.35+.29*(j/7),Z+13.86,.016,0x70efed,power);
            }
            // 顺时针逐格点亮外圈，中心红石将信号交给晨曦的谱线。
            for(int i=0;i<=48;i++) {
                double a=toRadians(93*(i/48.-.5));
                double x=X+.065+.32*cos(a),z=Z+10.47+.32*sin(a);
                double lit=Cyrene.Score.smooth((push-i/48.)*24+1);
                p.dot(x,Y+1.17,z,i%8==0?.025:.012,0xffd277,.1+.8*lit);
            }
            p.sprite(Sprite.CORE,X+.065,Y+1.25,Z+10.47,.054,0xff6341,.72);
            p.sprite(Sprite.HALO,X+.065,Y+1.25,Z+10.47,.118,0xff9158,.28+.16*push);
            // 指针接近日出时，金光依次越过窗沿与脸侧。
            if(t>89.94) {
                double light=Cyrene.Score.smooth((t-89.94)/.42);
                p.sprite(Sprite.HALO,X+.065,Y+1.26,Z+10.47,.11+.16*light,0xffbf61,.54*light);
                for(int i=0;i<15;i++) {
                    double u=i/14.;
                    p.sprite(Sprite.HALO,X+.32-2*u,Y+1.19,Z+9.68,.26,0xffd391,.32*Cyrene.Score.smooth(2*light-u));
                }
                p.sprite(Sprite.HALO,X-.38,Y+1.82,Z+10.32,.42,0xffd590,.12*light*light);
            }
        }
        // 灯芯及自花池升起的浮尘。只在台侧活动，避开四声部的音符轨迹。
        for(int side:new int[]{-1,1}) {
            for(int j=0;j<3;j++) {
                double x=X+side*5,z=Z+.5-2*j;
                p.sprite(Sprite.HALO,x,Y+1.45,z,.27,0xffcd76,.38+.04*sin(t*4+j));
                p.sprite(Sprite.CORE,x,Y+1.45,z,.067,0xffedbb,.83);
            }
            for(int j=0;j<34;j++) {
                double a=t*.24+j*.618034,u=a-floor(a);
                p.dot(X+side*(4.5+.43*sin(j*7+t)),Y+.35+1.62*u,Z+.6-6*(j/34.),
                      .015,0xffce85,.67*sin(PI*u));
            }
        }
        Harp.QUARTET.draw(p,t,notes,pins);
        Harp.LYRE.draw(p,t,notes,pins);
        for(double[] n:notes) {
            if(n[0]>t) break;
            double a=t-n[0];
            if(n[0]<80 || a>1.34) continue;
            if(drum(n)) {
                voice(p,a,2,.436,1.30,-1.145);
                if(a<.16) p.sprite(Sprite.CORE,X+.87,Y+.643,Z-.63,.14,INK[2],1-a/.16);
                // 金色波纹沿鼓皮向外走，抵达鼓圈前消退。
                if(a<.38) for(int k=0;k<40;k++) {
                    double r=.05+.31*sqrt(a/.38), dx=r*cos(k*PI/20);
                    p.dot(X+.87+.988*dx,Y+.643+r*sin(k*PI/20),Z-.63+.156*dx,
                          .034,INK[2],1-a/.38);
                }
            } else if(n[3]==0 && (n[4]>.26 || n[1]>=72)) {
                breath(p,n[0],a);
            }
        }
        for(int j=0;j<6;j++) {
            double a=t-burst(j);
            if(a<0 || a>2.42) continue;
            double x=X+(j%2==0?-1:1)*(3.4+2.5*sin(j*2.4)),y=Y+4.85+.9*sin(j*4.);
            p.pointLight(x,y,Z-6,INK[j%4],.92*(1-exp(-24*a))*exp(-3*a),17);
            for(int k=0;k<35;k++) {
                double angle=k*2.4,r=1.94+.46*sin(k*41.);
                for(int i=0;i<7;i++) {
                    double b=a-i*.036;
                    if(b<0) break;
                    double d=r*(1-exp(-2*b));
                    p.sprite(i==0?Sprite.CORE:Sprite.DOT,x+d*cos(angle),y+d*sin(angle)-.44*b*b,Z-6+sin(k)*d,
                        i==0?.078:.038,INK[j%4],.94*(1-i/7.)*(1-a/2.42));
                }
            }
        }
    }
    // 将晨曦入口的谱线转入时盘镜头的局部坐标，按视角缩放，切点两侧保持同一投影。
    static void unfold(Points p,double t,Pose eye,Pose gate) {
        double yaw=toRadians(eye.yaw()),pitch=toRadians(eye.pitch()-gate.pitch());
        double scale=.064, zoom=tan(toRadians(eye.fov()/2))/tan(toRadians(gate.fov()/2));
        double fan=Cyrene.Score.smooth((t-90.02)/.59);
        double x0=X+.065,y0=Y+1.25,z0=Z+10.47;
        double lift=Cyrene.Score.smooth((t-89.78)/.52);
        for(int i=0;i<=300;i++) {
            double u=i/300., wave=Stage.wave(t,u);
            double reach=lift*Cyrene.Score.smooth((t-89.96-.34*abs(2*u-1))/.32);
            if(reach==0 && i!=150) continue;
            double right=(10-20*u)*zoom;
            double depth=Stage.rail(t)+10+3*wave-gate.z();
            for(int line=-2;line<=2;line++) {
                double up=(9.5+.29*line*fan+.46*wave-gate.y())*zoom;
                double forward=depth*cos(pitch)+up*sin(pitch);
                double x=eye.x()-scale*(forward*sin(yaw)+right*cos(yaw));
                double y=eye.y()+scale*(up*cos(pitch)-depth*sin(pitch));
                double z=eye.z()+scale*(forward*cos(yaw)-right*sin(yaw));
                if(i==150 && line==0) {
                    for(int j=0;j<48;j++) {
                        double r=j/47.,a=r*lift;
                        p.sprite(j==47?Sprite.STAR:Sprite.DOT,
                            x0+(x-x0)*a,y0+(y-y0)*a,z0+(z-z0)*a,
                            j==47?.045:.009,0xffdfa0,(1-fan)*lift*(.26+.74*r));
                    }
                }
                double gain=sin(PI*u)*reach*(.44+.26*sin(PI*reach))*(line==0?1:fan);
                p.dot(x0+(x-x0)*reach,y0+(y-y0)*reach,z0+(z-z0)*reach,
                      .043*scale*zoom*(2-reach),0xffdda2,gain);
            }
        }
    }

    // 按起音瞬间的头、躯干和舞台朝向求双管出口，气流离管后不随头摆动。
    private static void breath(Points p,double t,double age) {
        double turn=toRadians(3*sin(t+3.9)), nod=toRadians(4.6);
        double roll=toRadians(2*sin(3.53*t+3.9)), yaw=toRadians(3*sin(2*t+3.9));
        double pitch=toRadians(5), facing=toRadians(-18);
        for(int side=-1;side<=1;side+=2) {
            double y=.936-.876*cos(nod)-.862*sin(nod), z=.862*cos(nod)-.876*sin(nod);
            double x=side*.419*cos(turn)+z*sin(turn);
            z=z*cos(turn)-side*.419*sin(turn);
            double up=y*cos(pitch)-z*sin(pitch), far=z*cos(pitch)+y*sin(pitch);
            double right=x*cos(yaw)+far*sin(yaw);
            far=far*cos(yaw)-x*sin(yaw);
            double dx=right*cos(roll)-up*sin(roll);
            double px=2.83+dx*cos(facing)+far*sin(facing), py=.936+up*cos(roll)+right*sin(roll);
            double pz=.04+far*cos(facing)-dx*sin(facing);
            if(side>0) voice(p,age,3,px,py,pz);
            for(int j=0;j<14;j++) {
                double u=(age-j*.012)/.37;
                if(u<0 || u>=1) continue;
                p.dot(X+px+side*.23*u,Y+py-.20*sin(PI*u),Z+pz+.31*u,
                      .023,INK[3],(1-u)*(1-j/14.));
            }
        }
    }

    private static void voice(Points p,double age,int part,double x,double y,double z) {
        double sign=part<2?-1:1;
        if(age<.35) p.pointLight(X+x,Y+y+.12,Z+z,INK[part],.42*exp(-9*age),1.35);
        if(age<.35) p.sprite(Sprite.STAR,X+x,Y+y,Z+z,.156,INK[part],1-age/.35);
        for(int j=0;j<16;j++) {
            double u=age-j*.019;
            if(u<0) break;
            double dx=sign*(u*1.04+.24*sin(u*4)),dy=u*(1.2+.22*part);
            p.sprite(j==0?Sprite.NOTE_480:Sprite.DOT,X+x+dx,Y+y+dy,Z+z+u*.27,
                j==0?.205:.021,INK[part],(1-j/16.)*(1-age/1.34));
        }
    }
}
