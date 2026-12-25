import java.nio.file.Path;
import rem.api.Frame;
import rem.api.Project;
import rem.api.Project.Sprite;
import rem.cyrene.Cyrene;

/** 同一采样点从两侧进入时，粒子位置、颜色、尺寸、次序、机位都应相同。 */
public final class ParticleCheck implements Project.Points, Project.Models {
    private long hash;
    private int count, starPlane, outlines;
    private int contacts, melody, bass, plucks;
    private int wishHead, ring, streams, goldHalos;
    private double diary, booth, meters, dial;
    private final java.util.List<Integer> logTimes=new java.util.ArrayList<>();
    private int letters;
    private double letterX,letterY,letterZ;
    private long positions, face, locks;

    private void add(double value) {
        if(!Double.isFinite(value)) throw new AssertionError("粒子参数无效");
        hash=hash*31+Double.doubleToLongBits(value);
    }
    public void pointLight(double x,double y,double z,int rgb,double gain,double radius) {
        if(radius<=0 || gain<0) throw new AssertionError("光源半径或强度无效");
        add(x); add(y); add(z); add(rgb); add(gain); add(radius);
    }
    public void spotLight(double x,double y,double z,int rgb,double gain,double radius,
                          double tx,double ty,double tz,double angle) {
        if(angle<1 || angle>90 || (x==tx && y==ty && z==tz)) throw new AssertionError("聚光参数无效");
        pointLight(x,y,z,rgb,gain,radius);
        add(tx); add(ty); add(tz); add(angle);
    }
    public void dot(double x,double y,double z,double size,int color,double opacity) {
        if(color==0xffb8d8 && Math.abs(y-11.1)<1e-6 && opacity>0) ring++;
        if(Math.abs(z-275.6)<1e-7 && opacity>.1) {
            starPlane++;
            long xy=31*Double.doubleToLongBits(x)+Double.doubleToLongBits(y);
            // 发饰、脸部中线和书页底部均应固定，不能只锁住眼睛。
            if(Math.abs(x-110)<3 || y>114.5 || y<105.8) face=31*face+xy;
            if(Math.abs(x-110)>5) locks=31*locks+xy;
            // 轮廓有亮度脉冲，尺寸介于外围余尘与星芒之间。
            if(size>=.079 && size<=.123) outlines++;
        }
        add(x); add(y); add(z); add(size); add(color); add(opacity);
        if(++count>Project.MAX_POINTS) throw new AssertionError("超出单帧粒子预算");
    }
    public void sprite(Sprite type,double x,double y,double z,double r,int rgb,double alpha) {
        if(type==Sprite.HALO && rgb==0xffdc98 && alpha>.01) goldHalos++;
        if(type==Sprite.STAR && alpha>0) {
            if(rgb==0xffb8d8 || rgb==0xfff6cf) wishHead=rgb;
            if(y>90 && (rgb==0xff96bd || rgb==0x89efff)) streams++;
        }
        if(type==Sprite.STAR && alpha>.9999 && (rgb==0xfff0cf || (rgb==0xff96bd && z< -59))) plucks++;
        if(type==Sprite.STAR && alpha>.9999 && Math.abs(y-11.409)<1e-6) contacts++;
        if(type==Sprite.CORE && alpha>0) {
            if(rgb==0xffce80 || rgb==0xffebc9) {
                letters++;
                letterX+=x; letterY+=y; letterZ+=z;
                positions=31*positions+Double.doubleToLongBits(x);
                positions=31*positions+Double.doubleToLongBits(y);
                positions=31*positions+Double.doubleToLongBits(z);
            }
            if(rgb==0xff4f94) melody++;
            if(rgb==0x21dfff) bass++;
        }
        add(type.ordinal());
        dot(x,y,z,r,rgb,alpha);
    }
    public void rotatedSprite(Sprite type,double x,double y,double z,double r,int rgb,double alpha,double angle) {
        add(angle);
        sprite(type,x,y,z,r,rgb,alpha);
    }
    public void block(String material,double x,double top,double z,double w,double h,double d,double pitch) {
        add(material.hashCode()); add(x); add(top); add(z); add(w); add(h); add(d); add(pitch);
    }
    public void prop(String id,double x,double y,double z,double rx,double ry,double rz,double scale,double seconds) {
        if(id.equals("rem_cyrene:log_time")) logTimes.add((int)seconds);
        if(id.equals("rem_cyrene:booth")) booth=seconds;
        if(id.equals("rem_cyrene:meters")) meters=seconds;
        if(id.equals("rem_cyrene:dawn_dial")) dial=seconds;
        if(id.equals("rem_cyrene:diary")) diary=seconds;
        add(id.hashCode()); add(x); add(y); add(z); add(rx); add(ry); add(rz); add(scale); add(seconds);
    }
    private long sample(Project.Show show,int i) {
        return sample(show,i,"zh_piano");
    }
    private long sample(Project.Show show,int i,String track) {
        var frame=Frame.at(i,60);
        wishHead=ring=streams=goldHalos=0;
        letters=0; letterX=letterY=letterZ=0; positions=face=locks=0;
        hash=show.camera(frame.seconds()).hashCode();
        count=starPlane=outlines=0;
        logTimes.clear();
        show.models(frame,this,track);
        add(show.captionShade(frame.seconds()));
        show.draw(frame,this,track);
        return hash;
    }
    private void check(Project.Show show,int start,int end) {
        long[] values=new long[(end-start)*60];
        int peak=0;
        for(int i=0;i<values.length;i++) {
            values[i]=sample(show,start*60+i);
            peak=Math.max(peak,count);
        }
        for(int i=values.length-1;i>=0;i--)
            if(values[i]!=sample(show,start*60+i)) throw new AssertionError("不一致帧 "+(start*60+i));
        System.out.printf("%d–%d 秒，%d 帧正反向一致，粒子峰值 %d%n",start,end,values.length,peak);
    }
    // 从 MIDI 独立统计此刻尚在发声的双手音符，包含延音重叠和翻页首音。
    private void checkMusic(Project.Show show) throws Exception {
        record Note(double time, int hand, double duration) {}
        var notes=new java.util.ArrayList<Note>();
        var harp=new java.util.TreeMap<Double,Integer>();
        try(var reader=java.nio.file.Files.newBufferedReader(Path.of("engine/out/rem/ripples-of-past-reverie/show.json"))) {
            for(var row:com.google.gson.JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("notes")) {
                var n=row.getAsJsonArray();
                double time=n.get(0).getAsDouble();
                if((time>=80 && time<90.667) || (time>=111.111 && time<130.6665 && n.get(3).getAsInt()==1))
                    harp.merge(time,1,Integer::sum);
                if(time<31.111 || time>=172) notes.add(new Note(time,n.get(3).getAsInt(),n.get(4).getAsDouble()));
            }
        }
        for(var chord:harp.entrySet()) {
            plucks=count=0;
            show.draw(new Frame(chord.getKey()-1./60),this);
            if(plucks!=0) throw new AssertionError("琴弦提前响应 "+chord);
            show.draw(new Frame(chord.getKey()),this);
            if(plucks!=chord.getValue()) throw new AssertionError("拨弦数错误 "+chord);
        }
        System.out.println("四重奏与秋千拨弦核对通过，共 "+harp.size()+" 组");
        for(var note:notes) {
            melody=bass=count=0;
            show.draw(new Frame(note.time),this);
            for(var active:notes) {
                if(active.time<=note.time && note.time-active.time<active.duration) {
                    if(active.hand==0) melody--; else bass--;
                }
            }
            if(melody!=0 || bass!=0) throw new AssertionError("谱面高亮与演奏不符 "+note);
        }
        System.out.println("谱面双声部核对通过，共 "+notes.size()+" 音");
    }

    private void checkSeats(Project.Show show) throws Exception {
        var chords=new java.util.TreeMap<Double,Integer>();
        try(var reader=java.nio.file.Files.newBufferedReader(Path.of("engine/out/rem/ripples-of-past-reverie/show.json"))) {
            for(var row:com.google.gson.JsonParser.parseReader(reader).getAsJsonObject().getAsJsonArray("notes")) {
                double t=row.getAsJsonArray().get(0).getAsDouble();
                if(t>=31.111 && Math.round(t*1000)<50667) chords.merge(t,1,Integer::sum);
            }
        }
        for(var chord:chords.entrySet()) {
            contacts=count=0;
            show.draw(new Frame(chord.getKey()-.0001),this);
            if(contacts!=0) throw new AssertionError("椅面提前响应 "+chord);
            count=0;
            show.draw(new Frame(chord.getKey()),this);
            if(contacts!=chord.getValue()) throw new AssertionError("座面命中数错误 "+chord);
        }
        double previous=0;
        for(int i=31*60+7;i<50*60+40;i++) {
            diary=-1;
            show.models(Frame.at(i,60),this);
            if(diary<previous || diary>11) throw new AssertionError("日记页序错误 "+i);
            previous=diary;
        }
        if(previous!=11) throw new AssertionError("日记未翻完");
        System.out.println("座面起音核对通过，共 "+chords.size()+" 组");
    }

    private void checkWords(Project.Show show,String track) {
        sample(show,92*60,track);
        int particles=letters;
        double prevX=0,prevY=0,peakSpeed=0;
        for(int i=91*60;i<110*60;i++) {
            sample(show,i,track);
            if(letters==0 || letters!=particles) throw new AssertionError("换词时字粒中断 "+track+i);
            // 检测投影后字群中心的跳变，以每秒画面高度为单位，包含运镜造成的位移。
            var eye=show.camera(i/60.);
            double yaw=Math.toRadians(eye.yaw()),pitch=Math.toRadians(eye.pitch());
            double x=letterX/letters-eye.x(),y=letterY/letters-eye.y(),z=letterZ/letters-eye.z();
            double forward=z*Math.cos(yaw)-x*Math.sin(yaw);
            double h=2*(forward*Math.cos(pitch)-y*Math.sin(pitch))*Math.tan(Math.toRadians(eye.fov()/2));
            double sx=-(x*Math.cos(yaw)+z*Math.sin(yaw))/h;
            double sy=(y*Math.cos(pitch)+forward*Math.sin(pitch))/h;
            if(i>91*60) peakSpeed=Math.max(peakSpeed,60*Math.hypot(sx-prevX,sy-prevY));
            prevX=sx; prevY=sy;
        }
        System.out.printf("%s 念白字群峰值速度 %.3f 画高/秒%n",track,peakSpeed);
        if(peakSpeed>.65) throw new AssertionError("换词过快 "+track);
        for(double t:new double[]{91.5,93.5,95.7,97.5,99.3,101,102.6,105.3,107.1}) {
            int frame=(int)Math.round(t*60);
            sample(show,frame,track);
            long fixed=positions;
            sample(show,frame+27,track);
            if(positions!=fixed) throw new AssertionError("字粒随镜头移动 "+track+t);
        }
    }

    public static void main(String[] args) throws Exception {
        var show=new Cyrene().load(Path.of("engine/out/rem/ripples-of-past-reverie"));
        var probe=new ParticleCheck();
        double last=0;
        for(int i=89*60;i<=90*60+36;i++) {
            probe.dial=-1;
            show.models(Frame.at(i,60),probe,"zh_piano");
            if(probe.dial<last || probe.dial>1 ||
                    show.skyTicks(i/60.)!=Math.round(17100+6200*probe.dial))
                throw new AssertionError("时盘与天色不同步 "+i);
            last=probe.dial;
        }
        if(last!=1) throw new AssertionError("时盘未到达晨曦刻度");
        if(!show.alternateCaptions() || show.captions().length!=28 || show.secondaryCaptions().length!=39)
            throw new AssertionError("原唱歌词行数错误");
        if(!java.util.Arrays.equals(show.audioTracks(),new String[]{"piano","zh_piano","en_piano","ja_piano"}))
            throw new AssertionError("音轨顺序错误");
        for(String track:new String[]{"zh_piano","ja_piano","en_piano","piano",""})
            if(show.secondaryFirst(track)!=(track.equals("en_piano") || track.equals("ja_piano"))) throw new AssertionError("主字幕错误 "+track);
        for(String language:new String[]{"zh_piano","en_piano","ja_piano"}) {
            var lines=show.secondaryFirst(language)?show.secondaryCaptions(language):show.captions();
            if(lines.length!=(show.secondaryFirst(language)?39:28)) throw new AssertionError(language);
            for(var line:lines) {
                var art=line.art();
                if(art==null) throw new AssertionError("艺术歌词缺失 "+language);
                int count=line.spans().length;
                if(!language.equals(art.track()) || art.layout().length!=count || art.dust().length!=count)
                    throw new AssertionError("艺术歌词的布局与原唱字轴不一致");
                for(int i=0;i<count;i++) {
                    var pos=art.layout()[i];
                    if(art.style()==Project.LetterStyle.WORLD) {
                        if(pos.length!=5 || pos[3]<=0 || art.dust()[i].length==0)
                            throw new AssertionError("世界歌词缺少坐标、尺寸或字粒");
                        for(double time=line.spans()[i][0];time<line.spans()[count-1][1];time+=1./30) {
                            var eye=show.camera(time);
                            double yaw=Math.toRadians(eye.yaw()), pitch=Math.toRadians(eye.pitch());
                            double x=pos[0]-eye.x(),y=pos[1]-eye.y(),z=pos[2]-eye.z();
                            double f=z*Math.cos(yaw)-x*Math.sin(yaw);
                            double h=2*(f*Math.cos(pitch)-y*Math.sin(pitch))*Math.tan(Math.toRadians(eye.fov()/2));
                            if(Math.abs(x*Math.cos(yaw)+z*Math.sin(yaw))+pos[3]*pos[4]/2>h*.855
                                    || Math.abs(y*Math.cos(pitch)+f*Math.sin(pitch))+pos[3]/2>h*.465)
                                throw new AssertionError("世界歌词越界 "+time+" 字序 "+i);
                        }
                        continue;
                    }
                    if((pos.length!=3 && pos.length!=4) || pos[2]<=0 || pos[0]<pos[2] || pos[0]>1920-pos[2]
                            || pos[1]<pos[2] || pos[1]>1080-pos[2] || art.dust()[i].length==0
                            || line.spans()[i][1]<=line.spans()[i][0])
                        throw new AssertionError("艺术歌词越界、缺少字粒或字时长无效");
                }
            }
        }
        // 在世界歌词出现时切轨，其他版本不应继承中文的场景字粒。
        for(double t:new double[]{54.6,57.5,59.4,68.5,179.6}) {
            int frame=(int)Math.round(t*60);
            long base=probe.sample(show,frame,"piano");
            if(probe.sample(show,frame,"zh_piano")==base || probe.sample(show,frame,"en_piano")==base
                    || probe.sample(show,frame,"ja_piano")!=probe.sample(show,frame,"en_piano"))
                throw new AssertionError("场景歌词切轨错误 "+t);
        }
        var cards=new java.util.HashSet<String>();
        for(String track:show.audioTracks()) {
            var card=show.titleCard(track);
            var first=show.secondaryFirst(track)?show.secondaryCaptions(track)[0]:show.captions()[0];
            if(card==null || card.start()>=card.end() || card.end()>first.spans()[0][0]-.24
                    || !cards.add(card.png()))
                throw new AssertionError("片头署名缺失、重复或遮挡歌词 "+track);
        }
        if(show.titleCard(null)!=show.titleCard("piano") || show.titleCard("")!=show.titleCard("piano"))
            throw new AssertionError("未选择音轨时应使用钢琴署名");
        for(double t:new double[]{91.5,93.5,95.7,97.5,99.3,101,102.6,105.3,107.1}) {
            int i=(int)Math.round(t*60);
            long zh=probe.sample(show,i,"zh_piano"), en=probe.sample(show,i,"en_piano");
            long ja=probe.sample(show,i,"ja_piano");
            if(ja==zh || ja==en) throw new AssertionError("日语注音未切换");
            long piano=probe.sample(show,i,"piano");
            if(piano!=probe.sample(show,i,"") || zh==en || zh!=piano || en==piano)
                throw new AssertionError("旁白字幕分轨错误 "+t);
        }
        // 暂停切轨时仅切换文字，不能重置监看墙的动画相位。
        probe.sample(show,88*60,"zh_piano");
        double phase=probe.meters;
        for(String track:new String[]{"ja_piano","en_piano","piano","en_piano","","zh_piano"}) {
            probe.booth=probe.meters=Double.NaN;
            probe.sample(show,88*60,track);
            if(probe.booth!=(track.equals("en_piano")?1:track.equals("ja_piano")?2:0) || probe.meters!=phase)
                throw new AssertionError("导播间语言或仪表相位错误 "+track);
        }
        // 88.7 秒时旋律已起音，鼓环仍是上一拍，下一轮烟花尚未触发。
        for(String track:new String[]{"en_piano","zh_piano"}) {
            probe.sample(show,88*60+42,track);
            if(!probe.logTimes.equals(java.util.List.of(87,84,70)))
                throw new AssertionError("粒子日志时间错误 "+probe.logTimes);
            probe.sample(show,88*60+48,track);
            if(!probe.logTimes.equals(java.util.List.of(87,84,88)))
                throw new AssertionError("烟花日志未更新 "+probe.logTimes);
        }
        probe.checkWords(show,"zh_piano");
        probe.checkWords(show,"en_piano");
        probe.checkWords(show,"ja_piano");
        var jaLines=show.secondaryCaptions("ja_piano");
        if(jaLines.length!=39 || jaLines==show.secondaryCaptions()) throw new AssertionError("日语字幕缺失");
        // 两端点数量不同，避免只绘制与七种属性等量的画像点。
        probe.sample(show,154*60);
        if(probe.outlines!=1470 || probe.starPlane<=probe.outlines)
            throw new AssertionError("属性轮廓或余尘不完整 "+probe.outlines+"/"+probe.starPlane);
        probe.sample(show,155*60+6);
        if(probe.starPlane!=1470) throw new AssertionError("聚形前余尘未收束 "+probe.starPlane);
        probe.sample(show,162*60);
        if(probe.starPlane!=14500) throw new AssertionError("画像不完整 "+probe.starPlane);
        long face=probe.face, locks=probe.locks;
        for(int i=162*60+15;i<166*60+40;i+=15) {
            probe.sample(show,i);
            if(face==0 || face!=probe.face || locks==probe.locks)
                throw new AssertionError("发束应随风移动，脸、发饰和书页保持稳定 "+i);
            locks=probe.locks;
        }
        // 触麦后的十二帧只留涟漪，随后逆飞星才出现。
        int hit=(int)Math.ceil(72.888898*60);
        probe.sample(show,hit-1);
        if(probe.wishHead!=0xffb8d8) throw new AssertionError("缺少下落星核");
        for(int i=hit;i<hit+12;i++) {
            probe.sample(show,i);
            if(probe.wishHead!=0 || probe.ring==0) throw new AssertionError("逆飞前未留出涟漪 "+i);
        }
        probe.sample(show,hit+12);
        if(probe.wishHead!=0xfff6cf) throw new AssertionError("逆飞星起飞延迟");
        for(int i=136*60;i<Math.ceil(138.222*60);i++) {
            probe.sample(show,i);
            if(probe.streams!=2) throw new AssertionError("星图起笔前星尘断流 "+i);
        }
        // 引路蝶在同伴仍在飞行时已变金，跨过原来的淡入点和水纹切点都只有一只。
        for(int i=170*60+12;i<174*60;i++) {
            probe.sample(show,i);
            if(probe.goldHalos!=1) throw new AssertionError("金蝶中断或重复 "+i);
        }
        for(int i=1;i<187*60;i++) {
            double step=show.cloudSeconds(i/60.)-show.cloudSeconds((i-1)/60.);
            if(!(step>0 && step<.3)) throw new AssertionError("云层时钟停顿或跳变 "+i);
        }
        if(show.cloudSeconds(96)-show.cloudSeconds(91)<40)
            throw new AssertionError("念白延时摄影未带动云层");
        probe.checkMusic(show);
        probe.checkSeats(show);
        probe.check(show,0,30);
        probe.check(show,30,77);
        probe.check(show,77,113);
        probe.check(show,113,131);
        probe.check(show,131,187);
    }
}
