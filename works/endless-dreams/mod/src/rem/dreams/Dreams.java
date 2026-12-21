package rem.dreams;

import org.joml.Quaterniond;
import org.joml.Vector3d;
import com.google.gson.Gson;
import java.nio.file.*;
import java.util.*;
import rem.api.*;
import static java.lang.Math.*;
import static rem.api.Project.Sprite.*;
import static rem.dreams.Lights.*;

public final class Dreams implements Project {
    public String id() { return "endless-dreams"; }
    public String stopTourCommand() { return "function rem:stop"; }
    public String worldName() { return "Endless Dreams · Midnight"; }
    public Show load(Path folder) throws Exception {
        var show = new Gson().fromJson(Files.readString(folder.resolve("show.json")), Score.class);
        if (show==null || show.keys==null || show.notes==null || show.keys.length<2 || show.duration()<=0 || show.notes.length==0)
            throw new IllegalArgumentException("Invalid show.json");
        double last=-1;
        for (var key : show.keys) {
            if(!Double.isFinite(key.t) || key.t<=last || key.ease==null) throw new IllegalArgumentException("key");
            last=key.t;
            finite(key.p,8);
            if (key.p.length!=8 || key.p[6]<1 || key.p[6]>=180) throw new IllegalArgumentException("camera");
        }
        if(show.tracks.length<2 || show.chapters.length==0 || show.speeds.length<2 || !Double.isFinite(show.end))
            throw new IllegalArgumentException("timeline");
        finite(show.chapters,1);
        for(var name:show.audioTracks) if(!name.matches("[a-zA-Z0-9_-]+")) throw new IllegalArgumentException("track");
        for(var row:show.notes) {
            finite(row,4);
            if(row[1]<0 || row[1]>127) throw new IllegalArgumentException("pitch");
        }
        for(int pitch:show.keyboard.keySet()) if(pitch<0 || pitch>127) throw new IllegalArgumentException("key");
        for(var row:show.keyboard.values()) finite(row,4);
        last=Double.NEGATIVE_INFINITY;
        for(var row:show.speeds) {
            finite(row,2);
            if(row[0]<=last) throw new IllegalArgumentException("speed");
            last=row[0];
        }
        last=Double.NEGATIVE_INFINITY;
        for(var node:show.corners) {
            if(!Double.isFinite(node.x+node.z) || node.z<=last) throw new IllegalArgumentException("corner");
            last=node.z;
        }
        for(var seq:show.tracks) for(var n:seq)
            if(!Double.isFinite(n.s+n.z)) throw new IllegalArgumentException("note");
        show.prepare();
        return show;
    }
    private static void finite(double[] row,int length) {
        if(row.length<length) throw new IllegalArgumentException("missing values");
        for(double v:row) if(!Double.isFinite(v)) throw new IllegalArgumentException("invalid number");
    }
    record Key(double t,double[] p,String ease) {}
    record Node(double x,double z,double time) {}
    record Motion(double vx,double vy,double phase,int spin,FlightPath path,Score.Point anchor,int actor) {}
    record Note(double s,int n,double z,int[] chord,Topology.Edge[] incoming,Motion[] motion) {}

    record Score(Key[] keys,double[][] speeds,Note[][] tracks,Map<Integer,double[]> keyboard,
                 Node[] corners,double end,double[][] notes,double[] chapters,String[] chapterNames,String[] audioTracks,Map<String,String> trackNames,Caption[] captions,Double orbitTurnsPerBeat, NavigableSet<Double> danceHits,Flock[] flocks) implements Show {
        Score {
            flocks=new Flock[4];
            danceHits=new TreeSet<>();
            if(orbitTurnsPerBeat==null) orbitTurnsPerBeat=.5;
            if(!Double.isFinite(orbitTurnsPerBeat) || orbitTurnsPerBeat<0)
                throw new IllegalArgumentException("orbitTurnsPerBeat");
        }
        static final int CYAN=0x68faff, GOLD=0xffbd74;
        public double duration() { return keys[keys.length-1].t; }
        public String chapterName(int i) {
            return chapterNames!=null && i<chapterNames.length ? chapterNames[i] : Show.super.chapterName(i);
        }
        public String trackName(int i) {
            return trackNames==null ? Show.super.trackName(i)
                : trackNames.getOrDefault(audioTracks[i],Show.super.trackName(i));
        }
        double distance(double t) {
            double z=0;
            for (int i=1;i<speeds.length;i++) {
                var a=speeds[i-1];
                var b=speeds[i];
                double dt=clamp(t-a[0],0,b[0]-a[0]);
                z+=dt*(a[1]+(b[1]-a[1])*dt/(2*(b[0]-a[0])));
            }
            return z;
        }
        public long skyTicks(double t) {
            // 末句随拉远镜头破晓，余韵停在清晨。
            return 18000+round(6400*ease((t-227.44)/(237.25-227.44)));
        }
        public Pose camera(double t) {
            int i=1;
            while (i<keys.length-1 && keys[i].t<=t) i++;
            Key a=keys[i-1], b=keys[i];
            double u=clamp((t-a.t)/(b.t-a.t),0,1);
            double f=switch(a.ease) {
                case "linear" -> u;
                case "cut" -> u==1?1:0;
                default -> u*u*(3-2*u);
            };
            double[] p=new double[8];
            for(int k=0;k<8;k++) p[k]=a.p[k]+f*(b.p[k]-a.p[k]);
            double x=p[3]-p[0],y=p[4]-p[1],z=p[5]-p[2];
            return new Pose(p[0]+.5,p[1],p[2]+distance(t),(float)-toDegrees(atan2(x,z)),
                (float)-toDegrees(atan2(y,hypot(x,z))),(float)p[7],(float)p[6]);
        }
        static final Sprite[] SYMBOLS=Sprite.values();
        static final double CAP=.34, RELEASE=.07;
        void prepare() {
            // 将转角位置反查为歌曲时间，变速段的绽放也按秒淡出。
            for(int i=1;i<corners.length;i++) {
                var node=corners[i];
                double lo=0,hi=duration();
                for(int k=0;k<40;k++) {
                    double mid=(lo+hi)/2;
                    if(distance(mid)+6<node.z) lo=mid; else hi=mid;
                }
                corners[i]=new Node(node.x,node.z,hi);
            }
            // 和弦共用一次主线绽放。音节与起音相差不到 50 ms 时优先跟琴，转角优先级最高。
            for(var n:notes) if(n[0]>=LAUNCH && n[0]<163) danceHits.add(n[0]);
            if(captions!=null) for(var line:captions) for(var span:line.spans()) {
                double s=span[0];
                if(s>=LAUNCH && s<163 && danceHits.subSet(s-.05,true,s+.05,true).isEmpty())
                    danceHits.add(s);
            }
            for(int i=1;i<corners.length;i++) {
                double s=corners[i].time;
                danceHits.subSet(s-.05,true,s+.05,true).clear();
            }
            // 只缩短视觉按键。第 5 列是开始回弹的秒数，原始松键时间留给谱面。
            Arrays.sort(notes,Comparator.comparingDouble(n->n[0]));
            double[] next=new double[128];
            Arrays.fill(next,Double.POSITIVE_INFINITY);
            var melody=new HashSet<Double>();
            for(var n:tracks[0]) melody.add(n.s);
            var groups=List.of(new TreeMap<Double,List<Integer>>(),new TreeMap<Double,List<Integer>>());
            for(int i=notes.length-1;i>=0;i--) {
                var n=Arrays.copyOf(notes[i],7);
                // 在计算回弹前把原谱时值解析成图集索引，旧谱没有时值时不猜音符。
                n[5]=n[4]==0 ? -1 : Sprite.valueOf("NOTE_"+(int)n[4]).ordinal();
                int pitch=(int)n[1];
                double hold=min(.72,(n[3]-n[0])*.78);
                n[4]=n[0]+max(.045,min(hold,next[pitch]-n[0]-RELEASE-.042));
                // 同键连击时让前一个符号先停稳淡出，仍保留每次触键。
                n[6]=clamp(next[pitch]-n[0]+.18,.4,1.12);
                next[pitch]=n[0];
                notes[i]=n;
                // 无主旋律的同拍和声挂在伴奏线上，每个音都保留。
                int lane=n[2]==0 || n[2]==2 && melody.contains(n[0])?0:1;
                groups.get(lane).computeIfAbsent(n[0],k->new ArrayList<>()).add(pitch);
            }
            for(int lane=0;lane<2;lane++) {
                var group=groups.get(lane);
                for(var guide:tracks[lane]) {
                    var pitches=group.get(guide.s);
                    if(pitches!=null && pitches.remove(Integer.valueOf(guide.n))) pitches.add(0,guide.n);
                }
                tracks[lane]=group.entrySet().stream().map(e->new Note(e.getKey(),e.getValue().getFirst(),
                    distance(e.getKey()),e.getValue().stream().mapToInt(Integer::intValue).toArray(),null,null)).toArray(Note[]::new);
                double[] prev={};
                for(int j=0;j<tracks[lane].length;j++) {
                    var n=tracks[lane][j];
                    double[] at=new double[n.chord.length];
                    for(int h=0;h<at.length;h++) at[h]=target(n,h,lane,0).x;
                    tracks[lane][j]=new Note(n.s,n.n,n.z,n.chord,Topology.connect(prev,at,true),new Motion[at.length]);
                    prev=at;
                }
                prepareMotion(tracks[lane],lane,melody);
            }
        }
        static double press(double t,double[] n) {
            return ease((t-n[0])/.045)*(1-ease((t-n[4])/RELEASE));
        }
        static double tilt(boolean black,double amount) {
            return -asin((black?.21:.27)*amount/(black?3.8:6));
        }
        // 所有启动装置都是导演模型。拖动时间轴不会给真实世界发送红石信号。
        static void switchStand(Models m,double t) {
            m.block("polished_deepslate",-.25,1.57,-33.25,1.5,1.57,1.5,0);
            m.block("chiseled_quartz_block",-.12,1.77,-33.12,1.24,.2,1.24,0);
            m.block("command_block",0,2.77,-33,1,1,1,0);
            m.block("cobblestone",.31,2.52,-33.16,.38,.5,.16,0);
            double a=.78-1.56*ease((t-.52)/.16);
            double top=2.27+.055*cos(a), z=-33.15+.055*sin(a);
            m.block("oak_planks",.445,top,z-.53,.11,.11,.53,a);
            m.block("polished_blackstone",.425,top+.42*sin(a),z-.42*cos(a)-.14,.15,.15,.14,a);
            if(t>=.68) m.block("redstone_block",.44,2.48,-33.19,.12,.07,.03,0);
        }
        public void models(Frame frame,Models models) {
            double t=frame.seconds();
            if(t<keys[1].t && "cut".equals(keys[0].ease)) switchStand(models,t);
            if(t>56 && t<188) return;
            double base=t<100?0:end;
            double[] down=new double[128];
            int[] voice=new int[128];
            for(var n:notes) {
                if(n[0]>t || n[4]+RELEASE<t) continue;
                int pitch=(int)n[1];
                double amount=press(t,n);
                if(amount>down[pitch]) {
                    down[pitch]=amount;
                    voice[pitch]=(int)n[2];
                }
            }
            for(var entry:keyboard.entrySet()){
                var key=entry.getValue();
                int pitch=entry.getKey();
                boolean black=key[3]<.8;
                double w=black?.59:.976, length=black?3.8:6;
                double x=key[0]+.5-w/2, top=key[1]+CAP, z=base+6-length;
                double angle=tilt(black,down[pitch]);
                if(down[pitch]>.06) {
                    // 白键前缘包住地图里的石英底座，转轴仍固定在键尾。
                    double lip=black?.046:.066;
                    models.luminous(voice[pitch]==0?"light_blue_concrete":"orange_concrete",
                        x,top,z-lip,w,black?.58:1.08,length+lip,angle,down[pitch]);
                } else models.block(black?"black_concrete":"smooth_quartz",x,top,z,w,black?.52:.35,length,angle);
            }
        }
        public void draw(Frame frame, Points fx) {
            double t=frame.seconds(), z=distance(t);
            sky(fx,t,z);
            double bridgeGain=window(t,36,45,71,77);
            if(bridgeGain>0) Staff.draw(fx,z+6,bridgeGain);
            double zig=window(t,LAUNCH,LAUNCH+1.65,156,163);
            if(zig>0) trail(t,z,fx,zig);
            double lines=window(t,72,79,103,105.6)+window(t,159,165,194,206);
            if(lines>0) rivers(t,fx,lines);
            // 蝶群独立于两段光轨，间奏在花上停留，随后伴随舞线。
            if(t>63 && t<218) {
                double gain=Flock.brightness(t);
                for(int i=0;i<flocks.length;i++) flocks[i].draw(fx,t,i%2==0?CYAN:GOLD,gain*(i%2==0?1:.88));
            }
            for(var n:notes) {
                double age=t-n[0];
                if(age < -LOOKAHEAD || age > 5) continue;
                int color=n[2]==0?CYAN:GOLD;
                if(n[0]<43.2 || n[0]>=196) {
                    if(age < -1.5 || age>1.12) continue;
                    var key=keyboard.get((int)n[1]);
                    if(key==null) continue;
                    double angle=tilt(key[3]<.8,press(t,n));
                    // 落在各自可见键面的中部，与前沿上浮的符号错开。
                    boolean black=key[3]<.8;
                    double base=n[0]<43.2?0:end, landing=black?3.85:1.1;
                    double x=key[0]+.5,top=key[1]+CAP;
                    double y=top+.06+(6-landing)*sin(angle)+max(0,-age)*6;
                    if(age>=.05 && age<n[6] && n[5]>=0) {
                        double progress=(age-.05)/(n[6]-.05);
                        double rise=1-pow(max(0,1-progress/.7),3);
                        double drift=ease(progress/.75);
                        double side=tanh((x-.5)/4);
                        var symbol=SYMBOLS[(int)n[5]];
                        double radius=symbol==NOTE_48?.62:.98;
                        double front=black?2.45:.25;
                        fx.rotatedSprite(symbol,x+.86*side*drift,top+.42+2.82*rise,base+front-1.25*rise,
                            radius,n[2]==0?0xaffaff:0xffda9e,.9*window(progress,0,.075,.7,1),side*.13*drift);
                    }
                    if(t>n[4]+RELEASE) continue;
                    fx.waterLight(x,y,base+landing,color,.48*window(age,-1.5,-.8,0,.2));
                    piano(fx,x,y,base+landing,age,n[3]-n[0],n[4]-n[0],color,black);
                } else if(bridgeGain>0 && n[0]<77) {
                    Staff.drop(fx,(int)n[1],n[2]==0,distance(n[0])+6,age,color,bridgeGain);
                } else if(zig>0 && n[0]>=124 && n[0]<161) {
                    double d=distance(n[0])+6, side=n[2]==0?-1:1;
                    double x=.5+side*(13.3+Math.floorMod((int)n[1],7)*.64);
                    fall(fx,x,4.1,d,age,color,zig,true);
                } else if(t>=102 && t<126 && age>=-1.25 && age<1.45) {
                    double x=rainX(n[1]), d=rainZ(n[0],n[1]);
                    fx.waterLight(x,max(.24,-age*16),d,color,.88*window(age,-1.25,-1,0,.56));
                    if(age<0) {
                        flare(fx,x,-age*16,d,.44,color,ease((age+1.25)*4));
                        for(int j=1;j<15;j++) fx.dot(x,-age*16+j*.27,d,.15,color,1-j/15.);
                    } else {
                        wave(fx,x,d,age,color);
                        strike(fx,x,.24,d,age,color,.85);
                    }
                }
            }
        }
        static void fall(Points fx,double x,double y,double z,double age,int color,double gain,boolean side) {
            if(age< -1.5 || age>.46) return;
            double a=gain*window(age,-1.5,-1,0,.46)*(side?.75:1);
            double h=max(0,-age)*(side?5:7);
            fx.waterLight(x,y+h,z+(side?h*.69:0),color,a*(age<0?.84:1.18));
            double size=side?.16:.21;
            fx.sprite(CORE,x,y,z,side?size:Staff.DOT_RADIUS,color,.52*a);
            for(int k=0;k<20;k++) {
                double u=k/20.;
                double rise=h+u*(side?1.8:1.5);
                fx.sprite(CORE,x,y+rise,z+(side?rise*.69:0),size*(1-.44*u),color,a*(1-u));
            }
            if(age>=0) {
                flare(fx,x,y,z,(side?.39:.66)*exp(-3*age),color,a);
                if(side) smallBloom(fx,x,y,z,age/.46,color,gain,true);
            }
        }
        // 接住 01:59.991 的星雨，在落水点拉出第一段舞线。
        static final double LAUNCH=119.991, DROP_PITCH=68;
        static double rainX(double pitch) { return .5+(pitch-57)*.65; }
        double rainZ(double t,double pitch) { return distance(t)+13+6*sin(pitch); }

        static Point opening(Node b,double f,double origin) {
            double x=rainX(DROP_PITCH)+(.5+b.x-rainX(DROP_PITCH))*f-3.3*sin(PI*f);
            return new Point(x,.24+5.41*ease(f/.76),origin+(b.z-origin)*f);
        }
        double danceHead(double t,double z,double origin) {
            return z+6+(origin-distance(LAUNCH)-6)*(1-ease((t-LAUNCH)/1.7));
        }
        Point dancePoint(double z,double origin) {
            int lo=1,hi=corners.length-1;
            while(lo<hi) {
                int mid=(lo+hi)/2;
                if(corners[mid].z<z) lo=mid+1; else hi=mid;
            }
            Node a=corners[lo-1],b=corners[lo];
            if(lo==1) return opening(b,clamp((z-origin)/(b.z-origin),0,1),origin);
            return new Point(.5+a.x+(b.x-a.x)*(z-a.z)/(b.z-a.z),5.65,z);
        }
        void trail(double t,double z,Points fx,double gain) {
            if(corners.length<2) return;
            double origin=rainZ(LAUNCH,DROP_PITCH);
            double head=danceHead(t,z,origin);
            for(int i=0;i<5;i++) {
                double when=t-i*.085;
                if(when<LAUNCH) continue;
                var spot=dancePoint(danceHead(when,distance(when),origin),origin);
                fx.waterLight(spot.x,spot.y,spot.z,CYAN,gain*exp(-.55*i));
            }
            // 用触发瞬间的线头坐标固定花心，避免拖动进度时图案跟着线头跑。
            for(double s:danceHits.subSet(t-.54,false,t,true)) {
                double d=danceHead(s,distance(s),origin);
                if(d<origin || d>=corners[corners.length-1].z) continue;
                Point p=dancePoint(d,origin);
                fx.waterLight(p.x,p.y+.17,p.z,AMBER,gain*.72*(1-(t-s)/.54));
                smallBloom(fx,p.x,p.y+.17,p.z,(t-s)/.54,AMBER,gain,false);
            }
            // 跨折点连续采样，短弦平滑旋转面，主线保留原有硬折角。
            var samples=new Frame(t).samples(DUST_HZ,1.2,LAUNCH,corners[corners.length-1].time);
            for(long tick=samples.first();tick<samples.end();tick++) {
                double when=samples.time(tick);
                double alpha=gain*visibility(t-when)*ease((when-LAUNCH)/1.65);
                if(alpha<=0) continue;
                double d=danceHead(when,distance(when),origin);
                if(d<=origin) continue;
                var from=dancePoint(d-.85,origin);
                var to=dancePoint(d+.85,origin);
                var plane=new Quaterniond().rotationTo(0,0,1,to.x-from.x,to.y-from.y,to.z-from.z);
                spiral(fx,dancePoint(d,origin),plane,
                    omega()*(when-LAUNCH),.88,CYAN,alpha,(int)(tick%6));
            }
            // 预示线也从星点向前生长，避免第二段先悬在空中。
            double reveal=ease((t-LAUNCH-.55)/2.5);
            for(int i=corners.length-1;i>0;i--) {
                Node a=corners[i-1], b=corners[i];
                boolean first=i==1;
                double start=first?origin:a.z;
                if(start>head+84 || b.z<head-40 || start>=b.z) continue;
                double age=t-b.time;
                if(age>=0 && age<.78)
                    bloom(fx,.5+b.x,5.84,b.z,age/.78,AMBER,gain,null);
                double dz=b.z-start;
                int steps=first?200:(int)ceil(hypot(b.x-a.x,dz)*12);
                for(int j=steps;j>=0;j--) {
                    double f=j/(double)steps;
                    Point p=first?opening(b,f,origin):new Point(.5+a.x+(b.x-a.x)*f,5.65,start+dz*f);
                    double behind=head-p.z;
                    if(behind<0) {
                        double preview=ease((reveal*88+behind)/4);
                        if(j%2==0) fx.sprite(CORE,p.x,p.y,p.z,.22,0x78b4e9,.49*gain*preview*ease(1+behind/84));
                        continue;
                    }
                    double taper=first?ease(f/.38):1;
                    double a1=gain*ease((40-behind)/26)*taper;
                    double width=.35+.65*taper;
                    fx.sprite(CORE,p.x,p.y,p.z,.47*width,0x42dcff,a1);
                    fx.sprite(CORE,p.x,p.y+.10,p.z,.18*width,WHITE,a1);
                    if(j%3==0) fx.sprite(HALO,p.x,p.y,p.z,.98*width,0x3daeff,.27*a1);
                }
                if(start<=head && b.z>head) {
                    double f=(head-start)/dz;
                    Point p=first?opening(b,f,origin):new Point(.5+a.x+(b.x-a.x)*f,5.65,head);
                    flare(fx,p.x,p.y+.25,p.z,1.03,AMBER,first?ease((t-LAUNCH)/.65):gain);
                }
            }
        }
        record Point(double x,double y,double z) {}
        static Point target(Note n,int h,int lane,double lift) {
            double pitch=(n.n-(lane==0?66:48))*.16;
            double x=.5+(lane==0?-1:1)*(5.6+1.55*h)+clamp(pitch*2.25,-4,4);
            // 同拍共享同一个 Z 截面。音高只参与横向排布，两侧沿圆弧抬高。
            double dx=x-.5;
            return new Point(x,6+lift+42-sqrt(42*42-dx*dx),n.z+5);
        }
        // 本曲两段的四分音符约 0.612 秒，相位按歌曲时间求值。
        static final double BEATS_PER_SECOND=98./60;
        double omega() { return TAU*BEATS_PER_SECOND*orbitTurnsPerBeat; }
        // 取相邻两侧的声部趋势。沿拓扑回溯父线，向前取最近分支，保留和弦间距。
        static Point glide(Note[] seq,int j,int h,int lane) {
            Point p=target(seq[j],h,lane,0);
            double x=p.x, weight=1;
            for(int dir:new int[]{-1,1}) {
                int index=h;
                for(int step=1;step<=3;step++) {
                    int k=j+step*dir;
                    if(k<0 || k>=seq.length) break;
                    double dt=abs(seq[k].s-seq[j].s);
                    if(dt>.92) break;
                    if(dir<0) index=seq[k+1].incoming[index].from();
                    else {
                        int child=-1;
                        double best=Double.POSITIVE_INFINITY;
                        for(var edge:seq[k].incoming) if(edge.from()==index) {
                            double d=abs(target(seq[k],edge.to(),lane,0).x-p.x);
                            if(d<best) { best=d; child=edge.to(); }
                        }
                        if(child<0) break;
                        index=child;
                    }
                    double w=exp(-dt*dt/.22);
                    x+=w*target(seq[k],index,lane,0).x;
                    weight+=w;
                }
            }
            double dx=clamp(x/weight-p.x,-1.05,1.05);
            return new Point(p.x+dx,p.y+.32+.09*sin(2.6*seq[j].s+lane+h),p.z);
        }
        void prepareMotion(Note[] seq,int lane,Set<Double> melody) {
            flocks[lane]=new Flock(this,lane,72,105.6);
            flocks[lane+2]=new Flock(this,lane,159,206);
            Point[][] anchors=new Point[seq.length][];
            for(int j=0;j<seq.length;j++) {
                anchors[j]=new Point[seq[j].chord.length];
                for(int h=0;h<anchors[j].length;h++) anchors[j][h]=glide(seq,j,h,lane);
            }
            for(int j=0;j<seq.length;j++) {
                var n=seq[j];
                var flock=flocks[n.s<120?lane:lane+2];
                int[] actors=null;
                if(j>0 && n.z-seq[j-1].z>=.02 && flock.includes(seq[j-1].s,n.s)) {
                    var a=seq[j-1];
                    double[] from=new double[a.chord.length],to=new double[n.chord.length];
                    for(int i=0;i<from.length;i++) from[i]=target(a,i,lane,0).x;
                    for(int i=0;i<to.length;i++) to[i]=target(n,i,lane,0).x;
                    actors=flock.cast.assign(a.s,n.s,from,to,n.incoming);
                }
                for(int h=0;h<n.chord.length;h++) {
                    int spin=lane==0 && h==0 && melody.contains(n.s)?1:-1;
                    double phase=spin*omega()*n.s, vx=0,vy=0;
                    // 单入段在节点处共享同一速度。分叉用子线平均方向，收尾沿来向减速。
                    if(j>0) {
                        var a=seq[j-1];
                        var edge=n.incoming[h];
                        int parent=edge.from();
                        var source=anchors[j-1][parent];
                        var here=anchors[j][h];
                        double dt=n.s-a.s;
                        phase=a.motion[parent].phase+spin*omega()*dt;
                        if(j+1<seq.length) {
                            var next=seq[j+1];
                            double x=0,y=0;
                            int count=0;
                            for(var e:next.incoming) if(e.from()==h) {
                                var dest=anchors[j+1][e.to()];
                                x+=dest.x; y+=dest.y; count++;
                            }
                            if(count>0) {
                                double span=next.s-a.s;
                                vx=clamp((x/count-source.x)/span,-6,6);
                                vy=clamp((y/count-source.y)/span,-3,3);
                            } else {
                                vx=clamp((here.x-source.x)/dt,-3,3);
                                vy=clamp((here.y-source.y)/dt,-1.5,1.5);
                            }
                        }
                    }
                    FlightPath path=null;
                    if(actors!=null) {
                        var a=seq[j-1];
                        int parent=n.incoming[h].from();
                        var in=a.motion[parent];
                        var out=new Motion(vx,vy,phase,spin,null,anchors[j][h],actors[h]);
                        var start=in.anchor;
                        var end=out.anchor;
                        var body=flock.take(actors[h],a.s,start);
                        path=new FlightPath(in.path,body,a.s,n.s,u->flight(a,n,start,end,u,lane,in,out));
                        flock.land(actors[h],n.s,end,path.body(n.s));
                    }
                    n.motion[h]=new Motion(vx,vy,phase,spin,path,anchors[j][h],actors==null?-1:actors[h]);
                }
            }
            flocks[lane].finish();
            flocks[lane+2].finish();
            flocks[lane].handoff(flocks[lane+2]);
        }
        // 保留击拍坐标与端点速度，额外起伏只由音符间隔决定。
        Point flight(Note a,Note b,Point start,Point end,double u,int lane,Motion in,Motion out) {
            double dt=b.s-a.s, t=a.s+dt*u;
            double f=ease(u),arc=sin(PI*u);
            // 短连音减小两轴的拱幅，端点保持同一速度。
            arc*=arc*ease(dt*BEATS_PER_SECOND);
            double x=start.x+(end.x-start.x)*f+(lane==0?-1:1)*arc*min(.24,(b.z-a.z)*.04);
            double y=start.y+(end.y-start.y)*f+arc*.12;
            double k=dt*u*(1-u);
            x+=k*((1-u)*in.vx-u*out.vx);
            y+=k*((1-u)*in.vy-u*out.vy);
            return new Point(x,y+liftAt(t),distance(t)+5);
        }
        static double liftAt(double t) { return window(t,154,167,193,206)*2.55; }
        static final int DUST_HZ=120;
        static final double LOOKAHEAD=15, GUIDE=7.5;
        void rivers(double t,Points fx,double gain) {
            // 水上的零散星屑留在谱面外侧，不形成连续的引导线。
            double travel=distance(t);
            for(int i=0;i<420;i++) {
                double z=hash(23*i)*80;
                z+=80*floor((travel+55-z)/80);
                double d=z-travel;
                double x=.5+(i%2==0?-1:1)*(10.5+hash(i+47)*14);
                double twinkle=.5+.5*sin(.97*t+i);
                double a=gain*window(d,-25,-10,23,55)*(.12+.42*twinkle);
                fx.sprite(CORE,x,.35+hash(i+63)*2,z,.06+.12*hash(i+54),i%5==0?AMBER:ICE,a);
                if(i%8==0) fx.sprite(HALO,x,.35,z,.8,0x479eee,.4*a);
            }
            for(int lane=0;lane<2;lane++) {
                var seq=tracks[lane];
                int color=lane==0?CYAN:GOLD;
                double alpha=gain*(lane==0?1:.88);
                // 远端先提交。只给未抵达的音符画稀疏的提示点。
                for(int j=seq.length-1;j>=0;j--) {
                    var b=seq[j];
                    double age=t-b.s;
                    if(age>1.2) break;
                    if(age>=-LOOKAHEAD && b.s<(t<120?109:205)) for(int h=0;h<b.chord.length;h++)
                        landing(fx,target(b,h,lane,liftAt(b.s)),age,color,alpha,b.motion[h].path);
                    if(j==0) continue;
                    var a=seq[j-1];
                    double dt=b.s-a.s;
                    if(b.s>=(t<120?109:205) || a.s>t+GUIDE || dt<=0 || b.motion[0].path==null) continue;
                    for(var edge:b.incoming) {
                        var start=a.motion[edge.from()].anchor;
                        var end=b.motion[edge.to()].anchor;
                        if(age>=-min(.15,dt*.55) && age<.09) {
                            // 流光先沿蝶身飞出，击拍时抵达真实音符，随后从根部收走。
                            var goal=target(b,edge.to(),lane,liftAt(b.s));
                            double lead=min(.15,dt*.55);
                            var origin=flight(a,b,start,end,clamp(1+min(age,0)/dt,0,1),lane,
                                a.motion[edge.from()],b.motion[edge.to()]);
                            double front=ease(1+age/lead), fade=1-ease(age/.09);
                            for(int i=0;i<=20;i++) {
                                double f=front*(1-fade+fade*i/20.);
                                fx.sprite(CORE,origin.x+(goal.x-origin.x)*f,origin.y+(goal.y-origin.y)*f,
                                    origin.z+(goal.z-origin.z)*f,.061,color,alpha*fade*front*.73);
                            }
                        }
                        segment(fx,t,a,b,start,end,lane,color,alpha,a.motion[edge.from()],b.motion[edge.to()]);
                    }
                }
            }
        }
        void segment(Points fx,double t,Note a,Note b,Point start,Point end,int lane,int color,double alpha,Motion in,Motion out) {
            double dt=b.s-a.s;
            // 每只蝴蝶和最近两段尾迹各取一个水反采样点，跨节点时仍按原轨迹采样。
            for(int i=0;i<3;i++) {
                double when=t-i*.125;
                if(when<a.s || when>=b.s) continue;
                var spot=flight(a,b,start,end,(when-a.s)/dt,lane,in,out);
                fx.waterLight(spot.x,spot.y,spot.z,color,alpha*(i==0?1:.52/i));
            }
            int steps=max(64,(int)ceil((b.z-a.z)*16));
            for(int k=steps-1;k>=0;k--) {
                double u=k/(double)steps,elapsed=t-(a.s+dt*u);
                if(elapsed>1.2 || elapsed< -GUIDE) continue;
                if(elapsed<0 && k%7!=0) continue;
                var p=flight(a,b,start,end,u,lane,in,out);
                if(elapsed<0) {
                    fx.sprite(CORE,p.x,p.y,p.z,.093,color,.52*alpha*(1+elapsed/GUIDE));
                    continue;
                }
                double f=alpha*exp(-2.1*elapsed)*ease((1.2-elapsed)/.36);
                double width=.52+.48*ease(elapsed/.24);
                fx.sprite(CORE,p.x,p.y,p.z,.122*width,color,.88*f);
                fx.sprite(CORE,p.x,p.y,p.z,.047*width,WHITE,.65*f);
                if(k%2==0) fx.sprite(HALO,p.x,p.y,p.z,.33*width,color,.18*f);
            }
            // 公转星尘独立按歌曲时间采样，只重建仍可见的 1.2 秒，拖动和倒放无需追赶历史刻。
            if(a.s<=t && b.s>t-1.2) {
                var samples=new Frame(t).samples(DUST_HZ,1.2,a.s,b.s);
                for(long tick=samples.first();tick<samples.end();tick++) {
                    double when=samples.time(tick);
                    // 留出蝶翼轮廓，按星尘年龄淡入，跨音符也不重置。
                    double age=t-when;
                    if(age<=.045) continue;
                    double u=(when-a.s)/dt;
                    var p=flight(a,b,start,end,u,lane,in,out);
                    double phase=out.phase-out.spin*omega()*(b.s-when);
                    spiral(fx,p,out.path.plane(tick),phase,.62,color,alpha*visibility(age),(int)(tick%6));
                }
            }
            if(a.s<=t && t<b.s) {
                double u=(t-a.s)/dt;
                var head=flight(a,b,start,end,u,lane,in,out);
                double bodyGain=Flock.brightness(t)*(lane==0?1:.88);
                butterfly(fx,head,out.path.body(t),Flock.phase(t,out.actor),color,bodyGain,false,0);
            }
        }
        static double visibility(double age) {
            return ease((age-.045)/.12)*(1-ease(age/1.2));
        }
        static void spiral(Points fx,Point p,Quaterniond plane,double phase,double radius,
                           int color,double alpha,int sample) {
            for(int arm=0;arm<3;arm++) {
                double angle=phase+arm*TAU/3;
                var v=plane.transform(new Vector3d(radius*cos(angle),radius*sin(angle),0));
                double x=p.x+v.x(),y=p.y+v.y(),z=p.z+v.z();
                boolean sparkle=(sample+arm*2)%6==0;
                fx.sprite(CORE,x,y,z,sparkle?.099:.072,sparkle?ICE:color,alpha*.58);
            }
        }
        static void landing(Points fx,Point p,double age,int color,double gain,FlightPath path) {
            double f=gain*(age<0?ease((LOOKAHEAD+age)/4):exp(-6*age));
            double size=age<0?.36-.032*max(-8,age):.48*exp(-4*age);
            fx.sprite(KEY,p.x,p.y,p.z,size,color,f);
            if(age>-.8) fx.waterLight(p.x,p.y,p.z,color,.58*f*ease((age+.8)/.8));
            fx.sprite(HALO,p.x,p.y,p.z,.83,color,.52*f);
            if(age<0 || age>.66) return;
            fx.sprite(STAR,p.x,p.y,p.z,1.1,WHITE,f);
            bloom(fx,p.x,p.y,p.z,age/.66,color,gain,path==null?new Quaterniond():path.arrival());
        }
    }
}
