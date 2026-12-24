package rem.client;

import com.google.gson.Gson;
import com.mojang.blaze3d.vertex.PoseStack;
import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/** 道具资源按标识共享。每个实例的姿态只取决于传入的局部时间。 */
final class StageProp {
    private static final ConcurrentHashMap<String,StageProp> CACHE=new ConcurrentHashMap<>();
    private final Identifier texture;
    private final Bone[] bones;

    static StageProp get(String id) {
        return CACHE.computeIfAbsent(id,StageProp::new);
    }
    private StageProp(String id) {
        var key=Identifier.parse(id);
        texture=Identifier.parse(key.getNamespace()+":textures/rem_models/"+key.getPath()+".png");
        var path=Identifier.parse(key.getNamespace()+":rem_models/"+key.getPath()+".json");
        try(var reader=Minecraft.getInstance().getResourceManager().openAsReader(path)) {
            bones=new Gson().fromJson(reader,Bone[].class);
        } catch(IOException e) {
            throw new UncheckedIOException("无法加载道具 "+id,e);
        }
    }
    private static Quaternionf rotation(double x,double y,double z) {
        return new Quaternionf().rotationZYX((float)Math.toRadians(z),(float)Math.toRadians(y),(float)Math.toRadians(x));
    }
    // 可选的逐帧图集。只偏移 UV，不依赖客户端 tick 或上一次播放位置。
    record Sheet(int columns,int rows,double fps) {}
    record Bone(int parent,float[] offset,float[][] keys,float[][][] faces,Sheet sheet) {
        Quaternionf pose(double t) {
            int i=0;
            while(i+1<keys.length && keys[i+1][0]<=t) i++;
            float[] a=keys[i], b=keys[Math.min(i+1,keys.length-1)];
            var q=rotation(a[1],a[2],a[3]);
            if(t<=a[0] || a==b) return q;
            return q.slerp(rotation(b[1],b[2],b[3]),(float)((t-a[0])/(b[0]-a[0])));
        }
    }
    void submit(PoseStack stack,SubmitNodeCollector nodes,double x,double y,double z,
                double rx,double ry,double rz,float scale,double seconds,int light) {
        stack.pushPose();
        stack.translate(x,y,z);
        stack.rotate(rotation(rx,ry,rz));
        stack.scale(scale,scale,scale);
        var poses=new org.joml.Matrix4f[bones.length];
        for(int i=0;i<bones.length;i++) {
            var bone=bones[i];
            var transform=new org.joml.Matrix4f();
            if(bone.parent>=0) transform.set(poses[bone.parent]);
            float[] p=bone.offset;
            poses[i]=transform.translate(p[0],p[1],p[2]).rotate(bone.pose(seconds));
        }
        nodes.submitCustomGeometry(stack,RenderTypes.entityCutout(texture),(pose,out)->{
            var a=new Vector3f();
            var normal=new Vector3f();
            var point=new Vector3f();
            for(int i=0;i<bones.length;i++) {
                var mat=poses[i];
                var sheet=bones[i].sheet;
                float du=0,dv=0;
                if(sheet!=null) {
                    int frame=Math.floorMod((long)Math.floor(seconds*sheet.fps),sheet.columns*sheet.rows);
                    du=(float)(frame%sheet.columns)/sheet.columns;
                    dv=(float)(frame/sheet.columns)/sheet.rows;
                }
                for(var face:bones[i].faces) {
                    a.set(face[0]);
                    normal.set(face[1]).sub(a).cross(point.set(face[2]).sub(a));
                    if(normal.lengthSquared()==0) continue;
                    mat.transformDirection(normal.normalize());
                    for(var v:face) {
                        mat.transformPosition(point.set(v));
                        out.addVertex(pose,point).setColor(-1).setUv(v[3]+du,v[4]+dv)
                            .setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose,normal);
                    }
                }
            }
        });
        stack.popPose();
    }
}
