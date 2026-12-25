package rem.cyrene;

import com.google.gson.Gson;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import java.util.Arrays;
import rem.api.Frame;
import rem.api.Project;

/** 一页涟漪。 */
public final class Cyrene implements Project {
    public String id() { return "ripples-of-past-reverie"; }
    public String worldName() { return "昔涟 · 一页涟漪"; }
    public Show load(Path folder) throws Exception {
        var score=new Gson().fromJson(Files.readString(folder.resolve("show.json")), Score.class);
        if(score.words!=null) for(var entry:score.words.entrySet())
            if(entry.getValue().length>0)
                score.lettering.put(entry.getKey(),new WordArt(score,entry.getValue()));
        return score;
    }

    record Key(double t, double[] p, Wipe wipe) {}
    record Word(double start,double end,double[][] points) {}
    record Score(double duration, Key[] keys, double[][] notes, double[][] harpPins, rem.api.Morph.Key[] stars, double[] strokes, Constellations.Butterfly[] flock, String[][] sections, String[] audioTracks, Map<String,String> trackNames,
                 Map<String,TitleCard> titleCards, Caption[] captions, Caption[] secondaryCaptions, Caption[] japaneseCaptions, MusicStand.Mark[] notation,
                 Map<String,Word[]> words, Map<String,String> languages,
                 Map<String,WordArt> lettering) implements Show {
        @Override public int modelLightFloor() { return 12; }
        Score { lettering=new java.util.HashMap<>(); }
        public TitleCard titleCard(String track) {
            if(LAB || titleCards==null) return null;
            return titleCards.getOrDefault(track==null?"piano":track,titleCards.get("piano"));
        }
        @Override public double titleAccentAge(double seconds) {
            // 只取每簇琴音的首个起音，装饰音与和弦共用一次水纹。
            double previous=Double.NEGATIVE_INFINITY, accent=previous;
            for(var note:notes) {
                if(note[0]>seconds) break;
                if(note[0]-previous>.32) accent=note[0];
                previous=note[0];
            }
            return seconds-accent;
        }
        public boolean alternateCaptions() { return true; }
        private String language(String track) {
            return languages==null || track==null ? "zh" : languages.getOrDefault(track,"zh");
        }
        public boolean secondaryFirst(String track) {
            return !"zh".equals(language(track));
        }
        public Caption[] secondaryCaptions(String track) {
            return "ja".equals(language(track)) ? japaneseCaptions : secondaryCaptions;
        }
        public float captionScale() { return 1.12f; }
        public double captionShade(double t) {
            // 只在浅色琴键、翻页、草地和舞台亮阶经过字幕时压暗下缘。
            return .34*shadeWindow(t,21.333,27.111)+.29*shadeWindow(t,28.8,34.6)
                    +.21*shadeWindow(t,53,59)+.25*shadeWindow(t,79.55,81.15)
                    +.32*shadeWindow(t,130.28,131.15);
        }
        private static double shadeWindow(double t,double start,double end) {
            return smooth((t-start)/.28)*smooth((end-t)/.28);
        }
        public Map<String,Double> viewpoints() {
            return Map.of("椅子圈",35.0,"麦田",59.0,"逆飞星",74.0,"四重奏",84.0,"中控室",88.2,
                          "晨曦",91.6,"化蝶",170.0);
        }
        public double[] chapters() { return Arrays.stream(sections).mapToDouble(s -> Double.parseDouble(s[0])).toArray(); }
        public String chapterName(int index) { return sections[index][1]; }
        public String trackName(int index) { return trackNames.get(audioTracks[index]); }
        static double smooth(double u) {
            u=Math.clamp(u,0,1);
            return u*u*(3-2*u);
        }
        static int firstNoteAt(double[][] notes, double minTime) {
            int lo=0, hi=notes.length;
            while(lo<hi) {
                int mid=(lo+hi)>>>1;
                if(notes[mid][0]<minTime) lo=mid+1;
                else hi=mid;
            }
            return lo;
        }
        public double cloudSeconds(double t) {
            // 累加延时摄影的风程，跨午夜和镜头边界都不倒退。
            return 2.2*t+29*smooth((t-Crossing.START)/7.195)
                    +58*smooth((t-90.667)/7.555)+16*smooth((t-114)/16)
                    +10*smooth((t-172)/12);
        }
        public long skyTicks(double t) {
            if(LAB) return 19800;
            if(t<31.111) return 22900;
            if(t<50.667) return 8400+Math.round(3700*smooth((t-Crossing.START)/2.75)
                    +1300*smooth((t-46.222)/2.945)+4600*smooth((t-49.167)/1.5));
            if(t<76) return 18000;
            if(t<111.111) return Origins.skyTicks(t);
            if(t<130.667) return 12000+Math.round(4000*smooth((t-114)/16));
            if(t<172) return 18300;
            return 23100+Math.round(1700*smooth((t-154)/30));
        }
        private static final boolean LAB=Boolean.getBoolean("rem.props");
        private static final boolean TREE_PREVIEW=Boolean.getBoolean("rem.christmas");
        public Preload preload() {
            if(LAB) return null;
            // 以区块 (2,3) 为中心，16 区块可容纳全部机位和相邻一圈。
            var targets=Arrays.stream(keys).map(k->new Pose(k.p[0],k.p[1],k.p[2],0,0,0,0)).toArray(Pose[]::new);
            return new Preload(2,3,16,targets,"rem_cyrene:dawn_dial","rem_cyrene:luna","rem_cyrene:booth","rem_cyrene:meters","rem_cyrene:tps","rem_cyrene:clock_value","rem_cyrene:chunks","rem_cyrene:log_time","rem_cyrene:lyre","rem_cyrene:concert_harp","rem_cyrene:harpist","rem_cyrene:drummer","rem_cyrene:pipes",
                "rem_cyrene:snowykami","rem_cyrene:score","rem_cyrene:chair",
                "rem_cyrene:album","rem_cyrene:snapshot","rem_cyrene:maker",
                "rem_cyrene:bouquet","rem_cyrene:record","rem_cyrene:loose",
                "rem_cyrene:binding","rem_cyrene:leaves",
                "rem_cyrene:diary","rem_cyrene:telescope","rem_cyrene:trophy","rem_cyrene:cat",
                "rem_cyrene:blade","rem_cyrene:watch","rem_cyrene:chart","rem_cyrene:gifts");
        }
        public Transition[] transitions() {
            if(LAB) return new Transition[]{new Transition(3,.42,Wipe.DUSK)};
            return java.util.stream.Stream.concat(Arrays.stream(keys).filter(k->k.wipe!=null)
                .map(k->new Transition(k.t,k.wipe==Wipe.PAGE?.31:.36,k.wipe)),
                java.util.stream.Stream.of(new Transition(duration,1.65,Wipe.FADE))).toArray(Transition[]::new);
        }
        // 连续镜头共用两侧速度的调和平均；换向、转场或端点收至零，避免过冲。
        private double tangent(int i,int k) {
            if(i<=0 || i>=keys.length || !Arrays.equals(keys[i-1].p,keys[i].p)) return 0;
            Key left=keys[i-2], at=keys[i], right=keys[i+1];
            double u=(at.p[k]-left.p[k])/(at.t-left.t);
            double v=(right.p[k]-at.p[k])/(right.t-at.t);
            return u*v<=0 ? 0 : 2*u*v/(u+v);
        }
        public Pose camera(double t) {
            if(TREE_PREVIEW) {
                if(t<65) return new Pose(12.0, 10.2, 11.0, 0f, -2.2f, 0f, 52f);
                if(t<67) return new Pose(12.0, 6.2, 24.5, 0f, -1.5f, 0f, 52f);
                return new Pose(26.5, 11.5, 22.0, 29f, -4.5f, 0f, 52f);
            }
            if(LAB) return t<3 ? new Pose(0,83.4,5,180,23,0,41)
                : new Pose(0,83.1,3.1,180,47,0,44);
            int lo=0, hi=keys.length/2-1;
            while(lo<hi) {
                int mid=(lo+hi+1)>>>1;
                if(keys[mid*2].t<=t) lo=mid;
                else hi=mid-1;
            }
            int i=lo*2;
            Key a=keys[i], b=keys[i+1];
            double dt=b.t-a.t;
            double u=Math.clamp((t-a.t)/dt,0,1), f=smooth(u);
            double[] p=new double[7];
            for(int k=0;k<p.length;k++) {
                p[k]=a.p[k]+(b.p[k]-a.p[k])*f;
                p[k]+=dt*u*(1-u)*((1-u)*tangent(i,k)-u*tangent(i+2,k));
            }
            double dx=p[0]-p[3], dz=p[5]-p[2];
            return new Pose(p[0],p[1],p[2],(float)Math.toDegrees(Math.atan2(dx,dz)),
                (float)Math.toDegrees(Math.atan2(p[1]-p[4],Math.hypot(dx,dz))),0,(float)p[6]);
        }
        public void models(Frame frame, Models m) { models(frame,m,""); }
        public void models(Frame frame, Models m, String track) {
            double t=frame.seconds();
            if(LAB) {
                m.block("dark_oak_planks",-5,80,-3,10,.3,6,0);
                m.prop("rem_cyrene:banner",-2.7,80,-1,0,0,0,1,t%1.777778);
                m.prop("rem_cyrene:chair",-1.55,80,0,0,18,0,1,0);
                m.prop("rem_cyrene:record",-1.55,80.94,0,-20,18,0,1,0);
                m.prop("rem_cyrene:chair",0,80,-.75,0,0,0,1,0);
                m.prop("rem_cyrene:bouquet",0,80.94,-.75,0,0,0,1,0);
                m.prop("rem_cyrene:harp",1.6,80,0,0,-16,0,1,t);
                m.block("cherry_planks",-1.2,80.62,.2,2.4,.62,1.8,0);
                m.prop(t<3?"rem_cyrene:book":"rem_cyrene:album",0,80.62,1.1,0,0,0,1,t<3?t:t-3);
                return;
            }
            Stage.models(m,t,notes,language(track));
        }

        public void draw(Frame frame, Points points) {
            double t=frame.seconds();
            if(LAB) return;
            if(t>47 && t<76) Field.moonlight(points,t);
            if(t>=50.667 && t<76) Field.draw(points,t,this);
            else Stage.draw(points,t,notes,harpPins,stars,strokes,flock);
            if(t>=89.78 && t<90.667) Ensemble.unfold(points,t,camera(t),camera(90.667));
            if(t>=Crossing.START && t<52.444) Crossing.draw(points,t,this);
            if(t<31.111 || t>=172) MusicStand.draw(points,t,notation,notes);
            ChristmasTree.draw(points,t);
        }

        public void draw(Frame frame, Points points, String track) {
            double t=frame.seconds();
            // 字粒优先复用池首已入队的槽，避免海面和云带扩容时末尾笔画延迟出现。
            if(!LAB && words!=null && languages!=null && t>=90 && t<111) {
                var line=lettering.get(language(track));
                if(line!=null) line.draw(points,frame);
            }
            if(!LAB) WorldLyrics.draw(this,points,t,track);
            draw(frame,points);
        }
    }
}
