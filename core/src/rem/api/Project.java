package rem.api;

import java.nio.file.Path;

/** 项目通过 Fabric 的 rem:project 入口提供演出，所有时间均为秒。 */
public interface Project {
    int MAX_POINTS = 65_536;
    String id();
    String worldName();
    default String stopTourCommand() { return ""; }
    Show load(Path folder) throws Exception;

    record TitleMotion(int titleWidth,int column,int studioWidth,int[] rows) {}
    record TitleCard(double start,double end,int width,int height,String png,TitleMotion motion) {
        public TitleCard(double start,double end,int width,int height,String png) {
            this(start,end,width,height,png,null);
        }
    }
    enum LetterStyle { INK, WIND, WATER, VERSE, WORLD }
    record LetterArt(String track,LetterStyle style,double[][] layout,String png,int width,int[][] dust,int[][] inkBounds) {
        public LetterArt(String track,LetterStyle style,double[][] layout,String png,int width,int[][] dust) {
            this(track,style,layout,png,width,dust,null);
        }
    }
    record Caption(int width,double[][] spans,String png,LetterArt art) {
        public Caption(int width,double[][] spans,String png) { this(width,spans,png,null); }
    }
    enum Wipe { PAGE, RIPPLE, STAR, DUSK, FIREFLIES, STAFF, PETALS, FADE, DAWN }
    /** cut 为换机位的演出秒数，halfDuration 为切点前后各自的时长。 */
    record Transition(double cut,double halfDuration,Wipe style) {
        public Transition {
            if(!Double.isFinite(cut) || !Double.isFinite(halfDuration) || halfDuration<=0 || style==null)
                throw new IllegalArgumentException("转场需要有效切点、正时长和样式");
        }
    }
    /** 固定旁观玩家的区块中心，目标机位在开播前加载。 */
    record Preload(int chunkX,int chunkZ,int minDistance,Pose[] targets,String... props) {}
    interface Show {
        /** 普通模型的最低环境补光级别，0～13。负值沿用旧作品的固定亮度。 */
        default int modelLightFloor() { return -1; }
        default Preload preload() { return null; }
        default Transition[] transitions() { return null; }
        /** 距上一个片头重音的秒数。没有重音时只播放书签自身动画。 */
        default double titleAccentAge(double seconds) { return Double.POSITIVE_INFINITY; }
        default TitleCard titleCard(String track) { return null; }
        default Caption[] captions() { return null; }
        default Caption[] secondaryCaptions(String track) { return secondaryCaptions(); }
        default Caption[] secondaryCaptions() { return null; }
        /** 两套字幕各带译文时，按音轨只显示其中一套。 */
        default boolean alternateCaptions() { return false; }
        default boolean secondaryFirst(String track) { return false; }
        /** 字幕相对字号，双语作品两行共用。 */
        default float captionScale() { return 1f; }
        /** 亮景中为歌词留出的局部暗部，0 为关闭。 */
        default double captionShade(double seconds) { return 0; }
        double duration();
        double[] chapters();
        /** 章节之外可直接查看的场景，值为演出秒数。 */
        default java.util.Map<String,Double> viewpoints() { return java.util.Map.of(); }
        String[] audioTracks();
        default String chapterName(int index) { return "第"+(index+1)+"章"; }
        default String trackName(int index) { return "音轨 "+(index+1); }
        /** 客户端主世界天色，负值沿用存档时钟。 */
        default long skyTicks(double seconds) { return -1; }
        /** 云与云影共用的风场时间，负值沿用光影自身的时钟。 */
        default double cloudSeconds(double seconds) { return -1; }
        Pose camera(double seconds);
        void draw(Frame frame, Points points);
        /** 当前音轨标识，预览静音时为空串。离线画面使用封装所选的音轨。 */
        default void draw(Frame frame, Points points, String track) { draw(frame,points); }
        default void models(Frame frame, Models models) {}
        /** 场景内文字与字幕、粒子使用相同的预览或导出音轨。 */
        default void models(Frame frame, Models models, String track) { models(frame,models); }
    }

    /** 客户端方块模型，绕远端上边缘旋转，角度单位为弧度。 */
    interface Models {
        /** 实时采样，负值表示未就绪。离线导出没有实际时钟。 */
        default int ticksPerSecond(boolean server) { return -1; }
        /** 实机帧率或导出目标帧率，音频采样率以 Hz 表示。 */
        default int framesPerSecond() { return -1; }
        default int audioSampleRate() { return -1; }
        default boolean offline() { return true; }
        default boolean chunkLoaded(int x,int z) { return false; }
        void block(String material,double x,double top,double z,double width,double height,double depth,double pitch);
        /** 作品资源名、世界原点、XYZ 欧拉角（度）、统一缩放、动画局部秒数。 */
        default void prop(String id,double x,double y,double z,double rx,double ry,double rz,double scale,double seconds) {}
        default void luminous(String material,double x,double top,double z,double width,double height,double depth,double pitch,double intensity) {
            block(material,x,top,z,width,height,depth,pitch);
        }
    }

    record Pose(double x, double y, double z, float yaw, float pitch, float roll, float fov) {}

    enum Sprite { DOT, HALO, STAR, KEY, CORE,
        NOTE_48, NOTE_120, NOTE_240, NOTE_360, NOTE_480, NOTE_720, NOTE_960,
        NOTE_1200, NOTE_1440, NOTE_1680, NOTE_1920, NOTE_2640, NOTE_3120, NOTE_5760 }

    @FunctionalInterface
    interface Points {
        /** 世界坐标彩色点光。rgb 为 sRGB，gain 为线性强度，radius 单位为格。每帧重新提交。 */
        default void pointLight(double x,double y,double z,int rgb,double gain,double radius) {}
        /** 柔边聚光。目标为世界坐标，halfAngle 为外锥半角（度），有效范围 1～90。 */
        default void spotLight(double x,double y,double z,int rgb,double gain,double radius,
                               double targetX,double targetY,double targetZ,double halfAngle) {}
        /** 少量主光源供水面反射采样，未接入光影时忽略。 */
        default void waterLight(double x,double y,double z,int rgb,double gain) {}
        /** 触水后经过 age 秒的水面光源与扩散波。 */
        default void waterRipple(double x,double y,double z,int rgb,double gain,double age) {
            waterLight(x,y,z,rgb,gain);
        }
        void dot(double x, double y, double z, double radius, int rgb, double opacity);
        default void rotatedSprite(Sprite type,double x,double y,double z,double radius,int rgb,double opacity,double radians) {
            sprite(type,x,y,z,radius,rgb,opacity);
        }
        default void sprite(Sprite type,double x,double y,double z,double radius,int rgb,double opacity) {
            dot(x,y,z,radius,rgb,opacity);
        }
    }
}
