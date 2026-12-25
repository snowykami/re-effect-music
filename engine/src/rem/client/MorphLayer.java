package rem.client;

import com.google.gson.Gson;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.joml.Quaterniond;
import org.joml.Vector3d;
import rem.api.*;
import static java.lang.Math.*;

/** 作品可选的导演机位粒子层。自由镜头下仍留在原分镜位置。 */
final class MorphLayer {
    private record Data(int version, double bend, double depth, double distance, double width,
                        double radius, List<Morph.Key> frames, double[][] pairs) {}
    private final Morph morph;
    private final double distance, width, radius;

    static MorphLayer load(Project project) throws Exception {
        String path=System.getProperty("rem.morph");
        String resource="assets/"+project.id()+"/morph.json";
        var loader=project.getClass().getClassLoader();
        if(path==null && loader instanceof ProjectLoader snapshot && !snapshot.resourceNames().contains(resource)) return null;
        try(var stream=path==null ? loader.getResourceAsStream(resource)
                                  : Files.newInputStream(Path.of(path))) {
            if(stream==null) return null;
            return new MorphLayer(new Gson().fromJson(new InputStreamReader(stream,StandardCharsets.UTF_8),Data.class));
        }
    }

    private MorphLayer(Data data) {
        // 兼容前端实验的双图配对文件。
        if(data.version==1) {
            int n=data.pairs.length;
            double[][] a=new double[n][2], b=new double[n][2];
            for(int i=0;i<n;i++) {
                double[] p=data.pairs[i];
                if(p.length!=4) throw new IllegalArgumentException("配对需要四个坐标");
                System.arraycopy(p,0,a[i],0,2);
                System.arraycopy(p,2,b[i],0,2);
            }
            data=new Data(2,data.bend,0,6,4,.014,List.of(new Morph.Key(0,a),new Morph.Key(4,b)),null);
        }
        if(data.version!=2 || !(data.width>0 && data.radius>0 && data.distance>abs(data.depth)*data.width)
                || !Double.isFinite(data.distance+data.width+data.radius))
            throw new IllegalArgumentException("请检查粒子素材版本、距离、宽度和半径");
        morph=new Morph(data.frames,data.bend,data.depth);
        distance=data.distance;
        width=data.width;
        radius=data.radius;
    }

    void draw(Frame frame, Project.Pose pose, Project.Points dots) {
        var rotation=new Quaterniond().rotationYXZ(PI-toRadians(pose.yaw()),-toRadians(pose.pitch()),toRadians(pose.roll()));
        var p=new Vector3d();
        morph.draw(frame,(id,x,y,z)->{
            rotation.transform(p.set(x*width,y*width,z*width-distance));
            dots.dot(pose.x()+p.x,pose.y()+p.y,pose.z()+p.z,radius,0x8aeaff,.88);
        });
    }
}
