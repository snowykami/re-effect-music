package rem.cyrene;

import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import rem.api.Frame;
import rem.api.Morph;
import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 轮廓按弧线顺序采样，同一束光的粒子从琴键展开为星图。 */
final class Constellations {
    private static final int[] COLORS={0xffaf76,0x74eaff,0xff91bb,0xffde79,0xb29aff,0x72ffd4,0xff96e2};
    private static final int[] ORDER={3,2,4,1,5,0,6};
    private static final double[] PLANE={-1,.27, 1,.8, -.1,-.84, -.28,-.18, 1,.8, -.49,-.51, -.49,-.05, -1,.27};
    private static final double[] BOOK={0,-.7,-.44,-.45,-1,-.43,-1,.64,-.42,.6,0,.38,.42,.6,1,.64,1,-.43,.44,-.45,0,-.7,0,.38};
    private static final int COUNT=180;
    private static final double[][] X=new double[7][COUNT], Y=new double[7][COUNT];
    static {
        for(int k=0;k<7;k++) for(int i=0;i<COUNT;i++) {
            double u=i/(double)COUNT,a=2*PI*u,c=cos(a),s=sin(a);
            double x=c,y=s;
            switch(k) {
                case 0 -> { // 等半径圆弧共享两个交点，外弧走 216°，内弧逆向返回。
                    double tip=.4*PI, offset=cos(tip);
                    boolean outer=i<COUNT*3/5;
                    double b=outer?tip+a:3*PI-tip-a;
                    x=cos(b)+(outer?0:2*offset)+(1-offset)/2;
                    y=sin(b);
                }
                case 1 -> { // 四翼
                    int j=i*ButterflyShape.COUNT/COUNT;
                    x=ButterflyShape.X[j]; y=ButterflyShape.Y[j];
                }
                case 2 -> {
                    x=s*s*s; y=(13*c-5*cos(2*a)-2*cos(3*a)-cos(4*a))/16;
                }
                case 3 -> {
                    double r=.38+.62*pow(.5+.5*cos(6*a),1.7);
                    x=c*r; y=s*r;
                }
                case 4,5 -> {
                    double[] line=k==4?BOOK:PLANE;
                    double q=u*(line.length/2-1);
                    int j=(int)q*2;
                    x=line[j]+(line[j+2]-line[j])*(q-floor(q));
                    y=line[j+1]+(line[j+3]-line[j+1])*(q-floor(q));
                }
                case 6 -> {x=c*c*c; y=s*s*s;}
            }
            X[k][i]=x; Y[k][i]=y;
        }
    }

    static void flower(Points p,double x,double y,double z,double size,int color,double opacity) {
        for(int i=0;i<COUNT;i+=2)
            p.dot(x+size*X[3][i],y+size*Y[3][i],z,size*.047,color,opacity);
        p.sprite(Sprite.STAR,x,y,z,.32*size,0xffe6a3,opacity);
    }

    // 镜头抬起时星图随之舒展，最上方的花留在画框内。
    private static double height(int k,double t) {
        return 8.6+.9*smooth((t-138)/12)-.23*(k-3)*(k-3);
    }
    private static final double MERGE=153.778;
    private static Morph.Key[] source;
    private static Morph morph;
    private static final int[] groups=new int[COUNT*7];

    private static final int[] wingIds=new int[COUNT*7];

    // 按横坐标分配七组粒子，保持同一粒子在两张线稿里的配对。
    private static void prepare(Morph.Key[] stars) {
        double[][] start=new double[groups.length][2];
        Integer[] ids=new Integer[groups.length];
        Arrays.setAll(ids,i->i);
        Arrays.sort(ids,Comparator.comparingDouble(i->stars[0].points()[i][0]));
        for(int i=0;i<ids.length;i++) {
            int k=i/COUNT,j=i%COUNT,id=ids[i];
            groups[id]=k;
            wingIds[i]=id;
            start[id][0]=.5+((k-3)*5.3-1.8*X[k][j])/40;
            start[id][1]=.5-(height(k,MERGE)-9.5+1.8*Y[k][j])/40;
        }
        morph=new Morph(List.of(new Morph.Key(MERGE,start),stars[0],
            new Morph.Key(stars[1].time(),stars[0].points())),.17,.055);
        source=stars;
    }
    static int tint(int a,int b,double u) {
        int rgb=0;
        for(int shift=0;shift<=16;shift+=8)
            rgb|=(int)round(((a>>shift)&255)*(1-u)+((b>>shift)&255)*u)<<shift;
        return rgb;
    }
    // 归一化时间只由帧号和粒子编号决定，起止速度为零。翼上的主粒子不断光，
    // 其余粒子离开原点后才显现，避免重叠十余层半透明粒子造成闪烁。
    private static void scatter(Points p,double t,Morph.Key[] stars,double[] strokes) {
        double phase=(t-stars[1].time())/(stars[2].time()-stars[1].time());
        double gain=smooth((172-t)/.48);
        double[][] from=stars[1].points(),to=stars[2].points();
        for(int id=0;id<from.length;id++) {
            boolean main=id<groups.length;
            double seed=id*2.399963229728653;
            // 按飞行相位散开，沿每条笔画的弧长依次落笔。笔尖经过时短暂提亮。
            double arrive=.44+.56*strokes[id];
            double begin=.068*(1+sin(seed));
            double u=smooth((phase-begin)/(arrive-begin));
            if(!main && u==0) continue;
            double arc=4*u*(1-u);
            double a=seed*3.71+u*PI*1.35;
            double x=from[id][0]-.5+u*(to[id][0]-from[id][0]);
            double y=.5-from[id][1]+u*(from[id][1]-to[id][1]);
            // 旋涡只在过渡中段展开，留出顶部歌词和底部琴键。
            x+=arc*(.12*cos(a)+.065*sin(seed*1.4));
            y+=arc*(.055*sin(a)+.025*sin(seed*.37));
            double z=arc*3.1*sin(seed*.57+u*PI);
            int hue=tint(Stage.PINK,Stage.ICE,smooth(2*abs(x)));
            int color=tint(hue,tint(0x83eaff,0xffa3d2,smooth(.52+2*y-x)),u);
            double light=gain*(.86+.13*cos(5*t+id));
            double ink=smooth((phase-arrive+.045)/.045);
            double nib=ink*(1-smooth((phase-arrive)/.026));
            double spread=smooth(u*1.7);
            if(!main) light*=spread*(.27+.73*ink);
            // 音阶扫过已经落定的笔迹，保持画像停留时间。
            double glint=1-smooth(abs(t-163-.95*x+.82*y)/.18);
            color=tint(color,0xfff4ca,nib+.68*glint);
            double radius=(main?.085-.050*spread:.035)+.038*nib+.017*glint;
            p.dot(110-40*x,112.5+40*y-.45*u,275.6-z,radius,color,light);
        }
    }

    record Butterfly(int[] members,double x,double y) {}
    // 八次起音，各揭起四片相邻的画线。轮廓继承麦田的翅形，余点留作飞尘。
    private static final double[] RELEASE={166.666687,166.88891,167.111132,167.333354,
            167.555576,168.000021,168.444465,168.88891};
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
            double horizontal=hypot(vx,vz),length=hypot(horizontal,vy);
            double fx=vx/length,fy=vy/length,fz=vz/length;
            double rx=vz/horizontal,rz=-vx/horizontal;
            double ux=fy*rz,uy=horizontal/length,uz=-fy*rx;
            double bank=-atan2(1.72*1.72*(-side*.72*sin(turn)*rx-1.25*cos(turn)*rz),9.81);
            double beat=flight*PI*6/Stage.BEAT+seed;
            double flap=.38+.84*sin(beat);
            double dissolve=smooth((age-2.1)/1.35);
            int hue=tint(0x83eaff,0xffa3d2,(i%5)*.25);
            for(int j=0;j<b.members.length;j++) {
                int id=b.members[j];
                double px=portrait[id][0]-.5,py=.5-portrait[id][1];
                int sample=j%ButterflyShape.COUNT;
                double dx=scale*ButterflyShape.X[sample],dy=scale*ButterflyShape.Y[sample];
                double angle=bank+copySign(1,dx)*(flap-.16*abs(dx)*cos(beat));
                double lateral=dx*cos(angle),up=dx*sin(angle);
                double tx=x+dy*fx+lateral*rx+up*ux+dissolve*1.8*sin(id);
                double ty=y+dy*fy+up*uy+dissolve*(2+2*cos(id*3.7));
                double tz=z+dy*fz+lateral*rz+up*uz+dissolve*sin(id*1.71);
                double alpha=(.86+.13*cos(5*t+id))*smooth((172-t)/.65)*(1-dissolve);
                boolean vein=sample<ButterflyShape.BODY && sample%ButterflyShape.SIDE>=128;
                alpha*=1-fold*(vein?.72:.43);
                int color=tint(tint(0x83eaff,0xffa3d2,smooth(.52+2*py-px)),hue,fold);
                p.dot((110-40*px)*(1-fold)+tx*fold,(112.05+40*py)*(1-fold)+ty*fold,
                      275.6+(tz-275.6)*fold,.035-.003*fold,color,alpha);
            }
        }
    }

    static void rise(Points p,double t,double[][] notes,Piano piano,Morph.Key[] stars,double[] strokes) {
        if(t>=stars[1].time()) {
            scatter(p,t,stars,strokes);
            return;
        }
        if(source!=stars) prepare(stars);
        if(t>=MERGE) {
            double wings=smooth((t-MERGE)/(stars[0].time()-MERGE));
            morph.draw(new Frame(t),(id,x,y,z)->{
                int hue=tint(Stage.PINK,Stage.ICE,smooth(2*abs(x)));
                int color=tint(COLORS[groups[id]],hue,wings);
                double light=.86+.13*cos(5*t+id);
                p.dot(110-40*x,112.5+40*y,275.6-40*z,.085,color,light);
                if(id%36==0) p.sprite(Sprite.STAR,110-40*x,112.5+40*y,275.6-40*z,.22,color,
                    light*wings*smooth((stars[1].time()-t)/.42));
            });
            return;
        }
        double settle=smooth((t-MERGE+.20)/.20);
        int pos=0;
        for(int i=0;i<ORDER.length;i++) {
            int k=ORDER[i];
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
                trace(p,t,piano,note,k,stroke,end,settle);
            }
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
    private static void trace(Points p,double t,Piano piano,double[] note,int k,int stroke,double end,double settle) {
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
                double px=origin+(x+1.8*X[k][first]-origin)*u+sin(PI*u)*sin(k+u*4);
                double py=piano.y()+(y+1.8*Y[k][first]-piano.y())*u;
                double pz=piano.z()-1.4+5*u;
                double alpha=(1-j/48.)*(.5+.5*power);
                p.dot(px,py,pz,.074,color,alpha);
                if(j==0) p.sprite(note[3]==0?Sprite.NOTE_240:Sprite.NOTE_480,px,py,pz,.5,color,alpha);
            }
        }
        if(age<FLIGHT) return;
        double head=first+(limit-first)*smooth((age-FLIGHT)/(end-note[0]-FLIGHT));
        for(int j=first;j<limit && j<=head;j++) {
            double px=x+1.8*X[k][j],py=y+1.8*Y[k][j];
            double opacity=.86+.13*cos(5*t+wingIds[k*COUNT+j]);
            p.dot(px,py,z,.085,color,opacity);
            if(j==(int)head) p.sprite(Sprite.STAR,px,py,z,.37,color,1-settle);
        }
    }
}
