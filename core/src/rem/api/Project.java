package rem.api;

import java.nio.file.Path;

/** 项目通过 Fabric 的 rem:project 入口提供演出，所有时间均为秒。 */
public interface Project {
    int MAX_POINTS = 65_536;
    String id();
    String worldName();
    default String stopTourCommand() { return ""; }
    Show load(Path folder) throws Exception;

    record Caption(int width,double[][] spans,String png) {}
    interface Show {
        default Caption[] captions() { return null; }
        double duration();
        double[] chapters();
        String[] audioTracks();
        default String chapterName(int index) { return "第"+(index+1)+"章"; }
        default String trackName(int index) { return "音轨 "+(index+1); }
        /** 客户端主世界天色，负值沿用存档时钟。 */
        default long skyTicks(double seconds) { return -1; }
        Pose camera(double seconds);
        void draw(Frame frame, Points points);
        default void models(Frame frame, Models models) {}
    }

    /** 客户端方块模型，绕远端上边缘旋转，角度单位为弧度。 */
    interface Models {
        void block(String material,double x,double top,double z,double width,double height,double depth,double pitch);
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
        /** 少量主光源供水面反射采样，未接入光影时忽略。 */
        default void waterLight(double x,double y,double z,int rgb,double gain) {}
        void dot(double x, double y, double z, double radius, int rgb, double opacity);
        default void rotatedSprite(Sprite type,double x,double y,double z,double radius,int rgb,double opacity,double radians) {
            sprite(type,x,y,z,radius,rgb,opacity);
        }
        default void sprite(Sprite type,double x,double y,double z,double radius,int rgb,double opacity) {
            dot(x,y,z,radius,rgb,opacity);
        }
    }
}
