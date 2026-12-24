package rem.cyrene;

import rem.api.Morph;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 轮廓按弧线顺序采样，同一束光的粒子从琴键展开为星图。 */
final class Constellations {
    private static final int[] COLORS={0xdce6f4,0xff5945,0x59caff,0xde63ff,0x41efb9,0x726aff,0xffcd39};
    private static final int[] ORDER={3,2,4,1,5,0,6};
    private static final int COUNT=210;

    // 其他章节的花朵独立于尾奏图案。
    static void flower(Points p,double x,double y,double z,double size,int color,double opacity) {
        for(int i=0;i<90;i++) {
            double a=2*PI*i/90,r=size*(.38+.62*pow(.5+.5*cos(6*a),1.7));
            p.dot(x+r*cos(a),y+r*sin(a),z,size*.047,color,opacity);
        }
        p.sprite(Sprite.STAR,x,y,z,.32*size,0xffe6a3,opacity);
    }

    // 镜头抬起时七种属性沿浅弧展开。
    private static double height(int k,double t) {
        return 8.6+.9*smooth((t-138)/12)-.23*(k-3)*(k-3);
    }
    static int tint(int a,int b,double u) {
        int rgb=0;
        for(int shift=0;shift<=16;shift+=8)
            rgb|=(int)round(((a>>shift)&255)*(1-u)+((b>>shift)&255)*u)<<shift;
        return rgb;
    }
    // 抱书线稿的两束外发。上端避开发饰，下端在手、书脊与肩线处收住。
    private static double hair(double x,double y,double t) {
        double side=abs(x);
        if(side<.085 || y>.056 || y<-.154) return 0;
        double inner=(x>0?.092:.085)+.045*smooth((-y-.038)/.082);
        double lock=smooth((side-inner)/.062)*smooth((.056-y)/.065)*smooth((y+.154)/.072);
        // 同一阵风先后拂过两侧，外卷随之稍晚抬起，再缓慢回落。
        double time=t-161.6-1.8*x+2.6*y;
        double breeze=.5-.5*cos(time*PI/(2.8*Stage.BEAT));
        return .0046*lock*(breeze+.12*sin(3.1*time));
    }

    // 每个属性点延续一颗主粒子。子粒子离开原点后再显现，避免叠亮。
    private static void scatter(Points p,double t,Morph.Key[] stars,double[] strokes) {
        double phase=(t-stars[0].time())/(stars[1].time()-stars[0].time());
        double gain=smooth((172-t)/.48);
        double[][] from=stars[0].points(),to=stars[1].points();
        for(int id=0;id<to.length;id++) {
            int index=id%from.length,k=index/COUNT;
            boolean main=id<from.length;
            double sx=((k-3)*5.3-1.8*from[index][0])/40;
            double sy=(-.23*(k-3)*(k-3)+1.8*from[index][1])/40;
            double seed=id*2.399963229728653;
            // 按飞行相位散开，沿每条笔画的弧长依次落笔。笔尖经过时短暂提亮。
            double arrive=.40+.60*strokes[id];
            double begin=.093*(1+sin(seed))+.026*abs(k-3);
            double u=smooth((phase-begin)/(arrive-begin));
            if(!main && u==0) continue;
            double arc=4*u*(1-u);
            // 每组主粒子共用一条弧线，外圈晚半拍脱离。子粒子在两侧散成薄雾。
            double a=k*2.4+u*PI*1.35+sin(seed*3.71)*(main?.26:1.8);
            double drift=hair(to[id][0]-.5,.5-to[id][1],t);
            double x=sx+u*(to[id][0]-.5+drift-sx);
            double y=sy+u*(.5-to[id][1]+.48*drift-sy);
            // 旋涡只在过渡中段展开，留出顶部歌词和底部琴键。
            x+=arc*(.084*cos(a)+.032*sin(seed*1.4));
            y+=arc*(.071*sin(a)+.021*sin(seed*.37));
            double z=arc*2.4*sin(a);
            int hue=COLORS[k];
            int color=tint(hue,tint(0x83eaff,0xffa3d2,smooth(.52+2*y-x)),smooth((u-.24)/.76));
            double light=gain*(.89+.065*cos(3*t+id));
            double ink=smooth((phase-arrive+.045)/.045);
            double nib=ink*(1-smooth((phase-arrive)/.026));
            double spread=smooth(u*1.7);
            if(!main) light*=spread*(.34+.66*ink);
            // 音阶扫过已经落定的笔迹，保持画像停留时间。
            double glint=1-smooth(abs(t-163-.95*x+.82*y)/.18);
            color=tint(color,0xfff4ca,nib+.68*glint);
            double radius=(main?.079-.044*spread:.035)+.038*nib+.017*glint;
            p.dot(110-40*x,112.5+40*y-.45*u,275.6-z,radius,color,light);
            if(main && arc>.01 && id%9==0) {
                // 沿曲线回采短尾，无需保存上一帧。
                for(int j=1;j<=6;j++) {
                    double v=smooth((phase-begin-j*.004)/(arrive-begin));
                    double b=a+(v-u)*PI*1.35, f=4*v*(1-v);
                    double tx=sx+v*(to[id][0]-.5+drift-sx)+f*(.084*cos(b)+.032*sin(seed*1.4));
                    double ty=sy+v*(.5-to[id][1]+.48*drift-sy)+f*(.071*sin(b)+.021*sin(seed*.37));
                    p.dot(110-40*tx,112.5+40*ty-.45*v,275.6-f*2.4*sin(b),.046,color,arc*(1-j/7.));
                }
            }
        }
    }

    record Butterfly(int[] members,double x,double y) {}
    // 八次起音，各揭起四片相邻的画线。轮廓继承麦田的翅形，余点留作飞尘。
    private static final double[] RELEASE={166.666687,166.88891,167.111132,167.333354,
            167.555576,168.000021,168.444465,168.88891};
    // 最后一批里靠近书页左侧的一束，沿用原来的 453 颗粒子飞向水庭。
    private static final int GUIDE=19;
    static void depart(Points p,double t,double[][] portrait,Butterfly[] flock) {
        for(int i=0;i<flock.length;i++) {
            Butterfly b=flock[i];
            double age=t-RELEASE[(i*5)%8],seed=i*2.399963;
            double fold=smooth(age/.95),flight=max(0,age-.32);
            double scale=.36+.29*(.5+.5*sin(seed));
            double cx=110-40*(b.x-.5),cy=112.05+40*(.5-b.y);
            double side=b.x<.5?1:-1;
            // 局部轴为航迹切线、横轴和背部法线。水平转向时根据侧向加速度压低内翼。
            double turn=1.72*flight+seed,climb=2.6*flight+seed;
            double speed=3.65+1.8*cos(seed),rise=2.45+1.4*sin(3*seed);
            double x=cx+side*(speed*flight+.72*(sin(turn)-sin(seed)));
            double y=cy+rise*flight+.44*(sin(climb)-sin(seed));
            double z=275.6+3.7*flight+1.25*(cos(turn)-cos(seed));
            double vx=side*(speed+.72*1.72*cos(turn)),vy=rise+.44*2.6*cos(climb),vz=3.7-1.25*1.72*sin(turn);
            boolean guide=i==GUIDE;
            double gold=guide?smooth((age-.75)/1.28):0;
            double ax=-1.72*1.72*side*.72*sin(turn),az=-1.72*1.72*1.25*cos(turn);
            if(guide) {
                // 先与同伴上升，绕小弧转向镜头。位置与切线共用同一飞行时间。
                double u=flight,a=2.3*u;
                x=cx-4.05*u+1.38*sin(a);
                y=cy+2.25*u+.64*sin(2.8*u);
                z=275.6-1.25*u-1.25*u*u;
                vx=-4.05+1.38*2.3*cos(a);
                vy=2.25+.64*2.8*cos(2.8*u);
                vz=-1.25-2.5*u;
                ax=-1.38*2.3*2.3*sin(a);
                az=-2.5;
                scale=.55+.54*smooth(u/2.8);
            }
            double horizontal=hypot(vx,vz),length=hypot(horizontal,vy);
            double fx=vx/length,fy=vy/length,fz=vz/length;
            double rx=vz/horizontal,rz=-vx/horizontal;
            double ux=fy*rz,uy=horizontal/length,uz=-fy*rx;
            double bank=-atan2(ax*rx+az*rz,9.81);
            double beat=flight*PI*6/Stage.BEAT+seed;
            double flap=.38+.84*sin(beat);
            double dissolve=guide?0:smooth((age-2.1)/1.35);
            int hue=tint(0x83eaff,0xffa3d2,(i%5)*.25);
            if(guide) p.sprite(Sprite.HALO,x,y,z,.96*scale,Farewell.GOLD,.32*gold);
            for(int j=0;j<b.members.length;j++) {
                int id=b.members[j];
                double px=portrait[id][0]-.5,py=.5-portrait[id][1];
                double drift=hair(px,py,t);
                px+=drift;
                py+=.48*drift;
                int sample=j%ButterflyShape.COUNT;
                double dx=scale*ButterflyShape.X[sample],dy=scale*ButterflyShape.Y[sample];
                double angle=bank+copySign(1,dx)*(flap-.16*abs(dx)*cos(beat));
                double lateral=dx*cos(angle),up=dx*sin(angle);
                double tx=x+dy*fx+lateral*rx+up*ux+dissolve*1.8*sin(id);
                double ty=y+dy*fy+up*uy+dissolve*(2+2*cos(id*3.7));
                double tz=z+dy*fz+lateral*rz+up*uz+dissolve*sin(id*1.71);
                double alpha=(.89+.065*cos(3*t+id))*(guide?1:smooth((172-t)/.65))*(1-dissolve);
                boolean vein=sample<ButterflyShape.BODY && sample%ButterflyShape.SIDE>=128;
                alpha*=1-fold*(vein?.72:.43);
                int color=tint(tint(0x83eaff,0xffa3d2,smooth(.52+2*py-px)),hue,fold);
                if(guide) {
                    color=tint(color,vein?Stage.PINK:Farewell.GOLD,gold);
                    alpha+=gold*((vein?.32:.74)-alpha);
                }
                p.dot((110-40*px)*(1-fold)+tx*fold,(112.05+40*py)*(1-fold)+ty*fold,
                      275.6+(tz-275.6)*fold,.035-.003*fold+gold*(scale*.055-.032),color,alpha);
            }
        }
    }

    // 翻页余光沿两条交错弧线回落，前端与第一笔共用琴键和起音。
    static void prelude(Points p,double t,Piano piano,double[][] notes) {
        if(t<133.8 || t>138.95) return;
        for(double[] n:notes) {
            if(round(n[0]*1000)!=CUES[0][0]) continue;
            double target=piano.keyX((int)n[1]);
            for(int side=-1;side<=1;side+=2) for(int i=0;i<240;i++) {
                double lag=i/240., time=t-lag*.72;
                double u=(time-133.8)/(n[0]-133.8);
                u=u*(.48+.52*u);
                if(u<=0 || u>=1) continue;
                double angle=2*PI*u+.35*side, dust=lag*lag;
                double x=target+(1-u)*(piano.x()-target+side*12*cos(angle)+dust*sin(i*2.4));
                double y=piano.y()+(1-u)*(10+side*2.6*sin(angle)+dust*cos(i*4.1));
                double z=piano.z()-1.4+side*3*sin(PI*u);
                double gain=smooth((time-133.8)/.68)*(1-lag)*smooth((n[0]-time)/.14);
                int color=side>0?Stage.PINK:Stage.ICE;
                p.dot(x,y,z,.065+.019*cos(i*3),color,.82*gain);
                if(i==0) p.sprite(Sprite.STAR,x,y,z,.32,color,gain);
            }
            return;
        }
    }

    static void rise(Points p,double t,double[][] notes,Piano piano,Morph.Key[] stars,double[] strokes) {
        if(t>=stars[0].time()) {
            scatter(p,t,stars,strokes);
            return;
        }
        double settle=smooth((t-stars[0].time()+.20)/.20);
        int pos=0;
        for(int i=0;i<ORDER.length;i++) {
            int k=ORDER[i];
            // 收笔后才运动，聚形前回到采样点，保证同一颗星无跳变。
            double age=t-CUES[i][0]/1000.-3.78;
            double until=stars[0].time()-t;
            double motion=smooth(age/.78)*smooth(until/.94);
            // 风轮匀缓转过一圈，首尾缓入缓出，终点与聚形使用的原始点序一致。
            double angle=k==4 ? -2*PI*smooth(age/(age+until)) : 0;
            int start=pos;
            for(int stroke=0;stroke<3;stroke++) {
                int cue=CUES[i][stroke];
                if(t<cue/1000.-.001) break;
                while(pos<notes.length && round(notes[pos][0]*1000)<cue) pos++;
                if(stroke==0) start=pos;
                if(pos==notes.length || round(notes[pos][0]*1000)!=cue) continue;
                double[] note=notes[pos];
                if(t<note[0]) continue;
                double end=stroke<2 ? CUES[i][stroke+1]/1000.+FLIGHT : CUES[i][0]/1000.+3.78;
                trace(p,t,piano,note,k,stroke,end,settle,motion,angle,stars[0].points());
            }
            if(motion>0) wisps(p,t,k,piano,motion,angle);
            pos=start;
        }
    }

    // 从 MIDI 选取三个独立起音（毫秒），各自从对应按键飞起，接力画出三段轮廓。
    private static final int[][] CUES={
        {138222,139556,140444}, {140444,141778,142889}, {142222,143556,144444},
        {144000,145333,146444}, {145778,147111,148222}, {147556,148889,150000},
        {149333,150667,152000}
    };
    private static final double FLIGHT=.78;
    private static void trace(Points p,double t,Piano piano,double[] note,int k,int stroke,double end,double settle,double motion,double angle,double[][] symbols) {
        int first=stroke*COUNT/3,limit=first+COUNT/3;
        double age=t-note[0],power=min(1,note[2]/90.);
        double x=110+(3-k)*5.3,y=piano.y()+height(k,t),z=piano.z()+3.6;
        int color=COLORS[k];
        if(age<FLIGHT+.38) {
            double origin=piano.keyX((int)note[1]);
            for(int j=0;j<48;j++) {
                double a=age-j*.008;
                if(a<0) break;
                if(a>FLIGHT) continue;
                double u=smooth(a/FLIGHT);
                double px=origin+(x+1.8*symbols[k*COUNT+first][0]-origin)*u+sin(PI*u)*sin(k+u*4);
                double py=piano.y()+(y+1.8*symbols[k*COUNT+first][1]-piano.y())*u;
                double pz=piano.z()-1.4+5*u;
                double alpha=(1-j/48.)*(.5+.5*power);
                p.dot(px,py,pz,.074,color,alpha);
                if(j==0) p.sprite(note[3]==0?Sprite.NOTE_240:Sprite.NOTE_480,px,py,pz,.5,color,alpha);
            }
        }
        if(age<FLIGHT) return;
        double head=first+(limit-first)*smooth((age-FLIGHT)/(end-note[0]-FLIGHT));
        double beat=(t-138.222)/Stage.BEAT;
        double flash=1-smooth(abs(beat-2*round(beat/2))/.21);
        double c=cos(angle),s=sin(angle);
        for(int j=first;j<limit && j<=head;j++) {
            double dx=symbols[k*COUNT+j][0],dy=symbols[k*COUNT+j][1];
            double px=x+1.8*(dx*c-dy*s),py=y+1.8*(dx*s+dy*c);
            double shine=0;
            switch(k) {
                case 0 -> shine=1-smooth(abs(dx+dy-2.6*sin(PI*beat/2))/.75);
                case 1 -> {
                    double tip=motion*smooth((dy+.94)/1.98);
                    px+=tip*(.105*sin(4.6*t-2*dy)+.042*sin(7*t-3*dy+dx));
                    py+=tip*.094*sin(4*t-2*dy);
                    shine=.45+.42*sin(6*t-4*dy);
                }
                case 2 -> shine=pow(dx*dx+dy*dy,2)*(.5+.5*sin(3*t+dx*3+dy));
                case 3 -> shine=flash*(stroke==2?.48:1);
                case 4 -> shine=.35+.32*sin(t*3-(j-first)*2*PI/70);
                case 5 -> {
                    if(stroke<2) {
                        double orbit=(j-first)/70.-(stroke==0?1:-1)*beat/2;
                        shine=1-smooth(abs(orbit-rint(orbit))/.105);
                    }
                }
                case 6 -> {
                    shine=.5+.5*cos(PI*beat);
                    shine*=1-.45*abs(dx);
                }
            }
            shine*=motion;
            double opacity=.89+.065*cos(3*t+(k*COUNT+j));
            p.dot(px,py,z,.079+.043*shine,tint(color,0xfff7db,.64*shine),opacity);
            if(j==(int)head) p.sprite(Sprite.STAR,px,py,z,.37,color,1-settle);
        }
    }

    // 轮廓以外只给火、冰、雷、风和虚数留少量带方向的余光。
    private static void wisps(Points p,double t,int k,Piano piano,double motion,double angle) {
        double x=110+(3-k)*5.3,y=piano.y()+height(k,t),z=piano.z()+3.6;
        if(k==0 || k==5) return;
        if(k==6) {
            p.sprite(Sprite.STAR,x,y,z,.39+.16*sin(t*4),0xffdf89,.85*motion);
            return;
        }
        if(k==3) {
            double beat=(t-138.222)/(2*Stage.BEAT);
            double pulse=motion*(1-smooth(abs(beat-rint(beat))/.115));
            if(pulse==0) return;
            for(int side:new int[]{-1,1}) for(int i=0;i<28;i++) {
                double u=i/28.,a=PI*4*u;
                double jag=.21*sin(a)+.12*sin(2*a)*cos(rint(beat));
                p.dot(x+side*(1.06+1.32*u),y+side*(.3+.65*u+jag),z,.061,0xefafff,pulse*(1-u));
            }
            return;
        }
        int count=k==1?24:k==2?16:12;
        for(int i=0;i<count;i++) {
            double seed=i*2.399963;
            double age=t*(k==1?.78:k==2?.43:.62)+i*.618034,u=age-floor(age);
            double alpha=motion*sin(PI*u);
            if(k==1) {
                // 余烬沿火舌两侧上升，越高越细，避免绕成封闭的光环。
                double side=(i%2==0?1:-1);
                double dx=side*(1.16+.24*sin(seed)-.65*u*u)+.23*sin(5*u+seed);
                double dy=-.83+u*(2.7+.62*cos(seed))+.54*u*u;
                p.dot(x+dx,y+dy,z+.22*sin(seed),.074-.047*u,0xffa651,alpha);
            } else if(k==2) {
                double a=seed+.18*u;
                p.dot(x+(1.6+.6*u)*cos(a),y+(1.6+.6*u)*sin(a)-.58*u*u,z,.045,0xbdefff,.72*alpha);
            } else {
                // 气流从三片叶尖甩出，逐渐散开。
                for(int j=0;j<7;j++) {
                    double v=u-.012*j;
                    if(v<=0) break;
                    double a=angle+2.52+i*2*PI/3-1.6*v,r=1.74+v*(.58+.18*cos(seed));
                    p.dot(x+r*cos(a),y+r*sin(a),z,.048-.003*j,0x8bffdc,alpha*(1-j/7.));
                }
            }
        }
    }
}
