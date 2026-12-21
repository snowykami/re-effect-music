package rem.dreams;

import java.util.*;
import org.joml.Quaterniond;
import rem.api.Cast;
import rem.api.Project.Points;
import rem.dreams.Dreams.Score;
import rem.dreams.Dreams.Score.Point;
import static rem.dreams.Dreams.Score.BEATS_PER_SECOND;
import static rem.dreams.Lights.*;
import static rem.api.Project.Sprite.CORE;
import static java.lang.Math.*;

/** 每段演出各声部的蝴蝶始终在场。空档短时轻轻让开，长时在两侧上方伴飞。 */
final class Flock {
    final Cast cast=new Cast();
    private record Rest(double time,Point p,Quaterniond body) {}
    private final Map<Integer,Rest> last=new TreeMap<>();
    private final List<Pass> passes=new ArrayList<>();
    private final Score score;
    private final int side;
    private final double begin,finish;

    Flock(Score score,int lane,double begin,double finish) {
        this.score=score; side=lane==0?-1:1;
        this.begin=begin; this.finish=finish;
    }
    boolean includes(double a,double b) { return a>=begin && b<=finish && b<205; }
    Quaterniond take(int id,double t,Point p) {
        Rest old=last.get(id);
        if(old==null && begin==159) {
            old=new Rest(launch(id),null,perched(id));
        }
        if(old==null) old=new Rest(68.6+.52*id+(side>0?.26:0),null,perched(id));
        if(old.time>=t) return old.body;
        var pass=new Pass(id,old,t,p);
        passes.add(pass);
        return pass.path.body(t);
    }
    void land(int id,double t,Point p,Quaterniond body) { last.put(id,new Rest(t,p,body)); }
    void finish() {
        last.forEach((id,old)->{
            passes.add(new Pass(id,old,finish,null));
        });
    }
    // 两段以声部和编号识别同一只蝴蝶，后段沿用前段的停靠点和朝向。
    private double launch(int id) { return Score.LAUNCH+.38*id+(side>0?.24:0); }
    private Quaterniond perched(int id) {
        return new Quaterniond().rotationYXZ(PI+side*(.48+.17*sin(id*2.3)),-.13,0);
    }
    void handoff(Flock next) {
        for(var pass:passes) if(pass.rest!=null && next.last.containsKey(pass.id))
            pass.depart=launch(pass.id);
    }
    // 第一座浮岛从 Z=591 开始，花丛错落排在岛前水面。
    private static final double[] BANK={6.3,8.9,11.6,7.6,10.5}, DEPTH={6.4,7.1,6.2,11.3,10.4};
    private Point flower(int id) {
        return new Point(.5+side*BANK[id],.64,score.distance(110)+DEPTH[id]+.36*side);
    }
    // piano_sets.py 的琴台前沿每四格一盏灯，沿弧形岸线向外退。
    private Point perch(int id) {
        int x=4*(id+1);
        double z=score.end()+.5+round(-3-(x-4)*(x-4)*.027);
        return new Point(.5+side*x,2.82,z);
    }
    // 灯桥两侧海晶灯与蛙明灯的顶面中心，按靠近镜头的先后起飞。
    private static final Point[] EAST={
        new Point(23.5,9.16,156.5),new Point(24.5,7.16,157.5),new Point(22.5,10.16,168.5),
        new Point(23.5,7.16,169.5),new Point(18.5,14.16,180.5)};
    private static final Point[] WEST={
        new Point(-21.5,3.16,156.5),new Point(-22.5,3.16,157.5),new Point(-26.5,4.16,168.5),
        new Point(-27.5,3.16,169.5),new Point(-27.5,6.16,180.5)};
    static double brightness(double t) { return ease((t-63)/3)*(.58+.42*ease((t-69)/6)); }
    private final class Pass {
        final double start,end,offset;
        final Point a,b,rest,pillar;
        final int id;
        final boolean lake,launching;
        double depart=Double.POSITIVE_INFINITY;
        final FlightPath path;
        Pass(int id,Rest old,double end,Point b) {
            this.id=id; offset=id*2.4+side;
            start=old.time; a=old.p; this.b=b;
            lake=begin==72;
            launching=!lake && a==null;
            pillar=lake && a==null?(side>0?EAST:WEST)[id]:null;
            rest=b!=null?null:lake?flower(id):perch(id);
            this.end=rest==null?end:lake?108.3+.46*id+(side>0?.32:0):208.25+id*.96+(side>0?.49:0);

            path=new FlightPath(null,old.body,start,this.end,this::point);
        }
        Point point(double u) {
            double t=start+u*(end-start), f=ease(u);
            // 伴飞队形随镜头前进，横向、纵深和高度错开，避免在俯视下叠成一只。
            // 慢滑翔叠加不同步的小幅升沉，风向和振翅节拍互不重置。
            double wind=sin(.79*t+offset);
            double angle=(1.21+.08*id)*t+offset+.43*wind;
            double x=.5+side*(9.6+1.22*id+.89*sin(angle)+.34*sin(2.13*t+offset));
            double y=9.8+1.16*(id%3)+.63*cos(angle)+.24*sin(3.24*t+offset);
            double z=4.1+1.1*(id%2)+1.04*wind+.48*cos(angle*1.7);
            double out=a==null?1:ease((t-start)*BEATS_PER_SECOND/1.65);
            double back=b==null?1:ease((end-t)*BEATS_PER_SECOND/1.65);
            double w=out*back;
            if(a!=null || b!=null) {
                Point left=a==null?b:a, right=b==null?a:b;
                x=w*x+(1-w)*(left.x()+(right.x()-left.x())*f);
                y=w*y+(1-w)*(left.y()+(right.y()-left.y())*f);
            }
            y+=Score.liftAt(t);
            z=score.distance(t)+5+w*z;
            if(pillar!=null) {
                double rise=ease((t-start)/2.15);
                double arc=sin(PI*rise);
                x=pillar.x()+(x-pillar.x())*rise-side*arc*1.25;
                y=pillar.y()+(y-pillar.y())*rise+arc*(2.1+.42*sin(6*t+offset));
                z=pillar.z()+(z-pillar.z())*rise+arc*1.3;
            }
            if(launching) {
                // 先离开花心，再并入舞线两侧；只轻跟随转弯，留出主线。
                var p=flower(id);
                double rise=ease((t-start)/2.7);
                double follow=window(t,121,126,154,158);
                if(follow>0 && score.corners().length>1) {
                    double origin=score.rainZ(Score.LAUNCH,Score.DROP_PITCH);
                    double head=score.danceHead(t,score.distance(t),origin);
                    double bend=(score.dancePoint(head-3,origin).x()+score.dancePoint(head,origin).x()
                        +score.dancePoint(head+3,origin).x())/3-.5;
                    x+=follow*.34*bend;
                    z-=follow*(3+id*1.2);
                }
                x=p.x()+(x-p.x())*rise;
                y=p.y()+(y-p.y())*ease((t-start)/2.25);
                z=p.z()+(z-p.z())*rise;
            }
            if(rest!=null) {
                // 先越过琴键，再从灯笼上方缓降。到达时三轴速度都归零。
                double approach=lake?max(start,103.9+.21*id):203.15+.42*id+(side>0?.22:0);
                double progress=(t-approach)/(end-approach);
                double settle=ease(progress);
                double drift=sin(PI*settle);

                x+=(rest.x()-x)*settle+side*drift*(1.4*sin(TAU*settle+offset));
                y+=(rest.y()-y)*ease((progress-.14)/.86)+drift*(1.05+.34*wind);
                z+=(rest.z()-z)*ease(progress/.88);
            }
            return new Point(x,y,z);
        }
        void draw(Points fx,double t,int color,double gain) {
            if(rest!=null && lake) {
                if(t>=125) return;
                double flowers=window(t,102,105,122,125);
                if(flowers>0) lotus(fx,rest,flowers);
                if(t>=depart) return;
                gain*=1-ease((t-122)/3);
            } else if(t>=end+(rest==null?.28:6.5)) return;
            if(t<start) {
                if(pillar!=null) butterfly(fx,pillar,perched(id),phase(t,id),color,gain,true,
                    .92-.17*ease((t-start+.55)/.55));
                return;
            }
            for(int i=1;i<=12;i++) {
                double age=i*.022, u=(t-age-start)/(end-start);
                if(u<0 || u>=1) continue;
                Point p=point(u);
                fx.sprite(CORE,p.x(),p.y(),p.z(),.08,color,.39*gain*(1-age/.28));
            }
            if(rest==null && t>=end) return;
            double fade=(a==null?1:ease((t-start)/.18))*(b==null?1:ease((end-t)/.18));
            Point pos=t>=end?rest:point((t-start)/(end-start));
            var attitude=path.body(min(t,end));
            double fold=0;
            if(pillar!=null) fold=.75*(1-ease((t-start)/.48));
            if(launching) {
                fold=.75*(1-ease((t-start)/.65));
                gain*=.78+.22*ease((t-start)/.9);
            }
            if(rest!=null) {
                var perched=perched(id);
                attitude=new Quaterniond(attitude).slerp(perched,ease((t-end+2.5)/2.5));
                fold=ease((t-end+.35)/1.4);
                if(lake) {
                    fold*=1-ease((t-depart+.6)/.6)*.25;
                    gain*=1-.22*ease((t-end)/.9);
                } else gain*=1-ease((t-end-2.2)/4.3);
            }
            // 收翅后仅保留缓慢呼吸，避免满亮的星芒盖住花心。
            double brightness=gain*(1-.42*fade);
            fx.waterLight(pos.x(),pos.y(),pos.z(),color,.65*brightness);
            butterfly(fx,pos,attitude,phase(t,id),color,brightness,true,fold);
        }
    }
    // 水面睡莲，双层花瓣围绕固定的落脚点展开。
    private void lotus(Points fx,Point p,double gain) {
        for(int layer=0;layer<2;layer++) for(int i=0;i<7;i++) {
            double a=TAU*(i+.5*layer)/7;
            for(int j=0;j<9;j++) {
                double u=j/8., r=(.92-.38*layer)*u;
                double h=.14+.12*layer+.19*u*u;
                fx.sprite(CORE,p.x()+r*cos(a),h,p.z()+r*sin(a),.12+.14*sin(PI*u),
                    layer==0?0xc875a3:0xffcfce,.29*gain);
            }
        }
        fx.sprite(CORE,p.x(),.44,p.z(),.33,0xffd593,.8*gain);
    }
    static double phase(double t,int id) {
        // 同一拍速，个体相位随身份保留，分叉和返场时不重新起拍。
        double correction=141-(176.327-90.292)*BEATS_PER_SECOND;
        return TAU*((t-90.292)*BEATS_PER_SECOND+correction*ease((t-125)/30))+.28*sin(id*2.4);
    }
    void draw(Points fx,double t,int color,double gain) {
        for(var pass:passes) pass.draw(fx,t,color,gain);
    }
}
