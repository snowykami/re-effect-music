import java.nio.file.Path;
import rem.api.*;
import rem.dreams.Dreams;

public class Checks {
    static long time;
    static void near(double actual, double expected) {
        if(Math.abs(actual-expected)>1e-8) throw new AssertionError(actual+" != "+expected);
    }
    static double depression(Project.Show show,double t,boolean black) {
        double[] down={0};
        show.models(new Frame(t),(material,x,y,z,w,h,d,angle)->{
            if(black==(w<.8)) down[0]=Math.max(down[0],-Math.sin(angle)*(black?3.8:6));
        });
        return down[0];
    }
    static java.util.List<Double> symbols(Project.Show show,double t,Project.Sprite match) {
        var heights=new java.util.ArrayList<Double>();
        show.draw(new Frame(t),new Project.Points(){
            public void dot(double x,double y,double z,double r,int color,double alpha) {}
            public void sprite(Project.Sprite type,double x,double y,double z,double r,int color,double alpha) {
                if(type==match && alpha>0) heights.add(y);
            }
        });
        return heights;
    }
    static int litKeys(Project.Show show,double t) {
        int[] count={0};
        show.models(new Frame(t),(material,x,y,z,w,h,d,angle)->{
            if(!material.equals("light_blue_concrete") && !material.equals("orange_concrete")) return;
            if(d<(w<.8?3.8:6) || h<(w<.8?.52:1)) throw new AssertionError("partial key");
            if(angle>=0) throw new AssertionError("unpressed lit key");
            count[0]++;
        });
        return count[0];
    }
    static double peak(Project.Show show,double t,int color,double z,double range) {
        double[] result={0};
        show.draw(new Frame(t),(x,y,d,r,rgb,alpha)->{
            if(rgb==color && Math.abs(d-z)<range) result[0]=Math.max(result[0],alpha);
        });
        return result[0];
    }
    record Position(double x,double y,double z) {}
    static java.util.Set<Position> dust(Project.Show show,double time,double threshold) {
        var points=new java.util.HashSet<Position>();
        show.draw(new Frame(time),(x,y,z,r,color,alpha)->{
            if(r==.072 && alpha>threshold) points.add(new Position(x,y,z));
        });
        return points;
    }
    // 两翼相应翼尖的空间距离不受身体偏航、俯仰和侧倾影响。
    static java.util.List<Position> bodies(Project.Show show,double t) {
        var points=new java.util.ArrayList<Position>();
        show.draw(new Frame(t),(x,y,z,r,color,alpha)->{
            if(r==.105 && color==0xfff9ed) points.add(new Position(x,y,z));
        });
        return points;
    }
    static java.util.Set<Position> resting(Project.Show show,double t) {
        var positions=new java.util.HashSet<Position>();
        show.draw(new Frame(t),(x,y,z,r,color,alpha)->{
            if(r==.38 && color==0xfff9ed && alpha>0) positions.add(new Position(x,y,z));
        });
        return positions;
    }
    static double wingSpan(Project.Show show,double t) {
        var tips=new java.util.ArrayList<Position>();
        boolean[] done={false};
        show.draw(new Frame(t),(x,y,z,r,color,alpha)->{
            if(r==.68 && !tips.isEmpty()) done[0]=true;
            if(!done[0] && r==.067 && color==0xfff9ed) tips.add(new Position(x,y,z));
        });
        if(tips.isEmpty()) throw new AssertionError("wing tips");
        var a=tips.getFirst();
        var b=tips.get(tips.size()/2);
        return Math.hypot(Math.hypot(a.x-b.x,a.y-b.y),a.z-b.z);
    }
    static void danceBlooms(Project.Show show,double t,int center,int left,int right) {
        int[] counts=new int[3];
        show.draw(new Frame(t),(x,y,z,r,color,alpha)->{
            if(alpha<=0) return;
            if(r==.32 && color==0xfff9ed && Math.abs(y-5.82)<1e-6) counts[0]++;
            if(r==.24 && y==4.1) counts[x<0?1:2]++;
        });
        if(counts[0]!=4*center || counts[1]!=4*left || counts[2]!=4*right)
            throw new AssertionError("dance blooms "+t+" "+java.util.Arrays.toString(counts));
    }
    static void morph() {
        var a=new Morph.Key(1,new double[][]{{0,0},{1,1}});
        var b=new Morph.Key(3,new double[][]{{1,0},{0,1}});
        var track=new Morph(java.util.List.of(a,b,new Morph.Key(5,a.points())),.25,.1);
        var points=new java.util.ArrayList<double[]>();
        Morph.Sink sink=(id,x,y,z)->points.add(new double[]{id,x,y,z});
        track.draw(new Frame(0),sink);
        track.draw(new Frame(6),sink);
        if(!points.isEmpty()) throw new AssertionError();
        for(double t:new double[]{2,5,3,2}) track.draw(new Frame(t),sink);
        if(points.size()!=8) throw new AssertionError();
        near(points.get(0)[1],0);
        near(points.get(0)[2],.25);
        near(points.get(2)[1],-.5);
        near(points.get(4)[1],.5);
        near(points.get(5)[3],0);
        for(int i=0;i<2;i++) if(!java.util.Arrays.equals(points.get(i),points.get(i+6)))
            throw new AssertionError("回跳后粒子发生变化");
    }
    public static void main(String[] args) throws Exception {
        morph();
        // 斜向、近垂直及前向轨迹上，轨道必须等半径且与切线垂直。
        for(double[] v:new double[][]{{3,-4,5},{0,1,.0001},{0,0,1},{1,0,0}}) {
            for(int j=-24;j<=24;j++) {
                var o=Orbit.offset(v[0],v[1],v[2],j*Math.PI/12,1.17);
                near(o.x()*v[0]+o.y()*v[1]+o.z()*v[2],0);
                near(Math.hypot(Math.hypot(o.x(),o.y()),o.z()),1.17);
            }
        }
        for(int m=1;m<=8;m++) for(int n=1;n<=8;n++) for(boolean unique:new boolean[]{false,true}) {
            var edges=Topology.connect(new double[m],new double[n],unique);
            near(edges.length,unique?n:Math.max(m,n));
            int[] from=new int[m],to=new int[n];
            for(var edge:edges) { from[edge.from()]++;to[edge.to()]++; }
            for(var degrees:new int[][]{from,to}) {
                var stats=java.util.Arrays.stream(degrees).summaryStatistics();
                if(stats.getMax()-stats.getMin()>1 || degrees==to && stats.getMin()<1)
                    throw new AssertionError("unbalanced");
            }
        }
        near(Topology.connect(new double[]{0,3,9},new double[]{3.1},true)[0].from(),1);
        // 3→1→3 时保留中间的角色，两侧回归时不增员、不交换位置。
        var cast=new Cast();
        double[] trio={-3,0,3},solo={0};
        var originalCast=cast.assign(0,1,solo,trio,Topology.connect(solo,trio,true));
        var middle=cast.assign(1,2,trio,solo,Topology.connect(trio,solo,true));
        var again=cast.assign(2,3,solo,trio,Topology.connect(solo,trio,true));
        if(originalCast[1]!=middle[0] || !java.util.Arrays.equals(originalCast,again))
            throw new AssertionError("cast reuse");
        var c=new Transport(5,()->time);
        c.play();
        time=1_123_456_789L;
        near(c.sample().seconds(),1.123456789);
        c.speed(.5);
        time+=500_000_000;
        near(c.sample().seconds(),1.373456789);
        c.pause();
        time+=100_000_000;
        near(c.sample().seconds(),1.373456789);
        c.seek(2);
        c.region(2,2.5,true);
        c.play();
        time+=1_200_000_000;
        near(c.sample().seconds(),2.1);
        c.region(0,5,false);
        c.seek(4.9);
        time+=500_000_000;
        near(c.sample().seconds(),5);
        if(c.playing()) throw new AssertionError();
        near(Frame.at(60,60).seconds(),1);
        for(int fps:new int[]{24,60,120,144}) {
            long emitted=0;
            for(int i=0;i<fps;i++) {
                long first=Frame.firstSample(Frame.at(i,fps).seconds(),120);
                long limit=Frame.firstSample(Frame.at(i+1,fps).seconds(),120);
                if(first!=emitted || limit<first) throw new AssertionError("sample order");
                emitted+=limit-first;
            }
            near(emitted,120);
        }
        near(Frame.firstSample(18.001,120),2161);
        near(new Frame(12.345).step(120).fraction(),.4);
        var show=new Dreams().load(Path.of(args[0]));
        near(show.skyTicks(227.44),18000);
        near(show.skyTicks(242.798),24400);
        near(show.skyTicks(0),18000);
        for(int i=227*60;i<242*60;i++) {
            long step=show.skyTicks((i+1)/60.)-show.skyTicks(i/60.);
            if(step<0 || step>17) throw new AssertionError("sky jump "+i);
        }
        for(double t:new double[]{90.292,176.327}) {
            double spread=wingSpan(show,t);
            near(wingSpan(show,t+60./98),spread);
            if(wingSpan(show,t+30./98)>=spread*.8) throw new AssertionError("wing beat");
        }
        // 90.53 秒两条青线和三条金线均需完整蝶身，不能用单颗星芒代替。
        var flowers=resting(show,111);
        var lamps=resting(show,210.8);
        if(flowers.size()!=9 || !flowers.equals(resting(show,119)) ||
            lamps.size()!=5 || !lamps.equals(resting(show,213)))
            throw new AssertionError("perches must stay fixed");
        var body=bodies(show,90.53);
        if(body.size()!=5*10) throw new AssertionError("parallel butterfly bodies "+body.size());
        // 急弯时蝶身横向分量应超过旧版固定摆幅，跳转后必须复现。
        boolean turning=false;
        for(int i=0;i<body.size();i+=10)
            turning|=Math.abs(body.get(i+9).x-body.get(i).x)>.2;
        if(!turning) throw new AssertionError("butterflies did not turn");
        bodies(show,176.44);
        if(!body.equals(bodies(show,90.53))) throw new AssertionError("orientation after seek");
        // 同拍三音合并为一次主线绽放，保留两侧三处；独立音节另开一次。
        danceBlooms(show,137.34,1,1,2);
        danceBlooms(show,138.01,2,0,1);
        danceBlooms(show,138.88,2,0,1);
        danceBlooms(show,137.34,1,1,2);
        var dance=dust(show,139.2,.45);
        if(dance.isEmpty() || !dust(show,139.7,0).containsAll(dance))
            throw new AssertionError("dance trail");
        // 灯桥 47.733 秒，降 D4、降 A2、降 G3、降 A3 共用一个 Z 截面。
        var hits=new java.util.HashSet<Double>();
        var planes=new java.util.HashSet<Double>();
        var rules=new java.util.HashSet<Double>();
        show.draw(new Frame(47.733),(x,y,z,r,color,alpha)->{
            if(color==0x84cddc || color==0xe7bd8a) {
                near(y,3.7);
                rules.add(x);
            }
            if(r==.66*1.04 && color==0xfff9ed) {
                near(y,3.7);
                hits.add(x);
                planes.add(z);
            }
        });
        if(!hits.equals(java.util.Set.of(-3.5,8.5,5.5,5.0)) || planes.size()!=1 ||
            !rules.equals(java.util.Set.of(-8.,-7.,-6.,-5.,-4.,5.,6.,7.,8.,9.)))
            throw new AssertionError("staff "+hits+" "+rules);
        // 确认谱线和远端音符确实提交给渲染器，避免只扩大区块视距。
        for(double at:new double[]{58,86,174}) {
            double[] range={Double.POSITIVE_INFINITY,Double.NEGATIVE_INFINITY};
            show.draw(new Frame(at),new Project.Points(){
                public void dot(double x,double y,double z,double r,int color,double alpha) {}
                public void sprite(Project.Sprite type,double x,double y,double z,double r,int color,double alpha) {
                    if(alpha<.005 || (at==58 ? color!=0x84cddc : type!=Project.Sprite.KEY)) return;
                    range[0]=Math.min(range[0],z);
                    range[1]=Math.max(range[1],z);
                }
            });
            if(range[1]-range[0]<150) throw new AssertionError("short preview "+at);
        }
        // 直接核对每次采样的三股星尘，120° 的弦长应为半径乘根号三。
        var stars=new java.util.ArrayList<Position>();
        show.draw(new Frame(176.44),(x,y,z,r,color,alpha)->{
            if(r==.32 && color==0xfff9ed) throw new AssertionError("visible orbit heads");
            if(r==.072 || r==.099) stars.add(new Position(x,y,z));
        });
        if(stars.isEmpty() || stars.size()%3!=0) throw new AssertionError("orbit count");
        for(int i=0;i<stars.size();i+=3) for(int j=0;j<3;j++) {
            var a=stars.get(i+j);
            var b=stars.get(i+(j+1)%3);
            near(Math.hypot(Math.hypot(a.x-b.x,a.y-b.y),a.z-b.z),.62*Math.sqrt(3));
        }
        // 亮度较高的年轻星尘在半秒后尚未消失，位置应保持不变。
        for(double t:new double[]{90.25,165.4,176.44,195.1}) {
            var fresh=dust(show,t,.45);
            if(fresh.isEmpty() || !dust(show,t+.5,0).containsAll(fresh))
                throw new AssertionError("moving trail "+t);
        }
        near(depression(show,19.39,false),.27);
        near(depression(show,19.85,true),.21);
        near(depression(show,19.85,false),0);
        near(depression(show,19.39,false),.27);
        near(depression(show,0,true),0);
        if(litKeys(show,0)!=0 || litKeys(show,19.39)!=1 || litKeys(show,20.74)!=0 || litKeys(show,20.87)!=4 || litKeys(show,19.85)!=5)
            throw new AssertionError("key lights");
        for(var type:Project.Sprite.values())
            if(type.name().startsWith("NOTE_") && !symbols(show,52.526,type).isEmpty())
                throw new AssertionError("staff preview should use dots");
        // 19.570 秒五个二分音符同时升起，回弹后仍保持高度，再淡出。
        var half=Project.Sprite.NOTE_960;
        if(!symbols(show,19.61,half).isEmpty() || symbols(show,19.63,half).size()!=5)
            throw new AssertionError("key flash before symbols");
        if(symbols(show,19.39,Project.Sprite.NOTE_240).size()!=2 || symbols(show,19.85,half).size()!=5)
            throw new AssertionError("written values");
        double low=symbols(show,19.67,half).getFirst(), mid=symbols(show,19.97,half).getFirst();
        double high=symbols(show,20.27,half).getFirst();
        if(!(mid-low>high-mid && high>mid)) throw new AssertionError("rise");
        near(symbols(show,20.4,half).getFirst(),symbols(show,20.57,half).getFirst());
        if(!symbols(show,20.74,half).isEmpty()) throw new AssertionError("fade");
        // 起笔前不能露出整条舞线，起笔后从落水点逐渐加亮。
        near(peak(show,119.98,0x42dcff,586,30),0);
        double early=peak(show,120.75,0x42dcff,586,30);
        if(early<=0 || early>=peak(show,121.85,0x42dcff,586,30)) throw new AssertionError("entry");
        var json=com.google.gson.JsonParser.parseString(java.nio.file.Files.readString(Path.of(args[0],"show.json")));
        var onsets=new java.util.TreeMap<Double,Integer>();
        for(var note:json.getAsJsonObject().getAsJsonArray("notes")) {
            double t=note.getAsJsonArray().get(0).getAsDouble();
            if(t>72 && t<105.6 || t>159 && t<206) onsets.merge(t,1,Integer::sum);
        }
        for(var entry:onsets.entrySet()) {
            var targets=new java.util.HashSet<String>();
            show.draw(new Frame(entry.getKey()),new Project.Points(){
                public void dot(double x,double y,double z,double r,int color,double alpha) {}
                public void sprite(Project.Sprite type,double x,double y,double z,double r,int color,double alpha) {
                    if(type==Project.Sprite.KEY && r==.48 && alpha>0) targets.add(x+","+y+","+z);
                }
            });
            if(targets.size()!=entry.getValue()) throw new AssertionError("targets "+entry);
        }
        System.err.println("Note targets "+onsets.values().stream().mapToInt(Integer::intValue).sum()+" / onsets "+onsets.size());
        int checked=0;
        for(String line:new String(System.in.readAllBytes()).lines().toList()) {
            double[] ref=java.util.Arrays.stream(line.split(" ")).mapToDouble(Double::parseDouble).toArray();
            class Match implements Project.Points {
                boolean head,target,impact,strike;
                int heads;
                public void dot(double x,double y,double z,double r,int color,double alpha) {}
                public void sprite(Project.Sprite type,double x,double y,double z,double r,int color,double alpha) {
                    if(type==Project.Sprite.STAR && r==.68 && alpha>0) heads++;
                    // 蝶身可掠过，仍须在同一时间截面，流光必须精确击中音符。
                    if(ref.length>2 && type==Project.Sprite.STAR && r==.68 && alpha>0 &&
                       Math.abs(z-ref[3])<1e-6 && Math.hypot(x-ref[1],y-ref[2])<(ref[4]==1?1.16:2.6)) head=true;
                    if(ref.length==2 || alpha<=0 || Math.abs(ref[1]-x)+Math.abs(ref[2]-y)+Math.abs(ref[3]-z)>1e-6) return;
                    strike|=type==Project.Sprite.CORE && r==.061;
                    target|=type==Project.Sprite.KEY;
                    impact|=type==Project.Sprite.STAR && r==1.1;
                }
            }
            Match match=new Match();
            show.draw(new Frame(ref[0]),match);
            if(ref.length==2) near(match.heads,ref[1]);
            else if(!match.head || match.target!=(ref[4]==1) || match.impact!=match.target || match.strike!=match.target)
                throw new AssertionError("ribbon "+line);
            checked++;
        }
        if(checked==0) throw new AssertionError("no ribbon samples");
        System.err.println("Ribbon samples "+checked);
        int[] count={0};
        int[] butterflies={0};
        Project.Points points=(x,y,z,r,rgb,alpha)->{
            if((r==.38 || r==.68) && rgb==0xfff9ed && alpha>0) butterflies[0]++;
            if(!Double.isFinite(x+y+z+alpha+r)) throw new AssertionError();
            count[0]++;
        };
        int max=0;
        for(int i=0;i<Math.ceil(show.duration()*60);i++){
            Frame f=Frame.at(i,60);
            count[0]=0;
            butterflies[0]=0;
            show.draw(f,points);
            double t=f.seconds();
            if((t>72 && t<125 && butterflies[0]!=9) || (t>=125 && t<210.45 && butterflies[0]!=5)
                || (t>217.2 && butterflies[0]!=0))
                throw new AssertionError("butterflies "+t+" "+butterflies[0]);
            max=Math.max(max,count[0]);
            var p=show.camera(f.seconds());
            System.out.printf(java.util.Locale.ROOT,"%.9f %.9f %.9f %.9f %.9f %.9f %.9f%n",
                p.x(),p.y(),p.z(),p.yaw(),p.pitch(),p.roll(),p.fov());
        }
        if(max>Project.MAX_POINTS) throw new AssertionError("peak "+max);
        System.err.println("Peak points "+max);
    }
}
