package rem.client;

import com.google.gson.Gson;
import com.mojang.blaze3d.platform.NativeImage;
import java.util.HashMap;
import java.util.Map;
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
    private static ProjectLoader resources;
    private static final java.util.Set<Identifier> dynamic=new java.util.HashSet<>();
    record Image(int width,int height,byte[] data) {
        NativeImage unpack() {
            var pixels=new NativeImage(width,height,false);
            pixels.getPixelBytes().put(data);
            return pixels;
        }
    }
    record Prepared(ProjectLoader loader,Map<String,Bone[]> models,Map<String,Image> images) {}
    private static Prepared pending;
    static void reload(Prepared next) {
        ProjectLoader loader=next==null?null:next.loader;
        CACHE.entrySet().removeIf(e->{
            var key=Identifier.parse(e.getKey());
            String base="assets/"+key.getNamespace()+"/";
            return loader==null || !loader.same(resources,base+"rem_models/"+key.getPath()+".json")
                || !loader.same(resources,base+"textures/rem_models/"+key.getPath()+".png");
        });
        dynamic.removeIf(id->{
            if(loader!=null && loader.same(resources,file(id))) return false;
            Minecraft.getInstance().getTextureManager().release(id);
            return true;
        });
        resources=loader;
        pending=next;
    }
    private static String file(Identifier id) { return "assets/"+id.getNamespace()+"/"+id.getPath(); }
    /** 切换前先解析作品模型和纹理，损坏资源不会清掉正在使用的缓存。 */
    static void validatePlan(ProjectLoader loader,rem.api.Project.Preload plan) throws IOException {
        if(plan==null) return;
        for(var id:plan.props()) {
            var key=Identifier.parse(id);
            String file="assets/"+key.getNamespace()+"/rem_models/"+key.getPath()+".json";
            if(!loader.resourceNames().contains(file)) throw new IOException("缺少预热道具 "+id);
        }
    }
    static Prepared prepare(ProjectLoader loader,ProjectLoader previous) throws IOException {
        var models=new HashMap<String,Bone[]>();
        var images=new HashMap<String,Image>();
        for(String name:loader.resourceNames()) {
            if(name.startsWith("assets/") && name.contains("/rem_models/") && name.endsWith(".json")) {
                String png=name.replace("/rem_models/","/textures/rem_models/").replaceFirst("[.]json$",".png");
                if(!loader.resourceNames().contains(png)) throw new IOException("缺少道具贴图 "+png);
                if(loader.same(previous,name)) continue;
                try(var reader=new java.io.InputStreamReader(loader.getResourceAsStream(name),java.nio.charset.StandardCharsets.UTF_8)) {
                    var bones=new Gson().fromJson(reader,Bone[].class);
                    models.put(name,bones);
                    if(bones==null || bones.length==0) throw new IOException("道具缺少骨骼");
                    for(int i=0;i<bones.length;i++) {
                        var b=bones[i];
                        if(b.parent< -1 || b.parent>=i || b.offset==null || b.offset.length!=3
                            || b.keys==null || b.keys.length==0 || b.faces==null) throw new IOException("道具骨骼无效");
                        var sheet=b.sheet;
                        if(sheet!=null && (sheet.columns<1 || sheet.columns>4096 || sheet.rows<1 || sheet.rows>4096
                            || !(sheet.fps>0 && sheet.fps<=1000))) throw new IOException("道具图集无效");
                        for(var key:b.keys) if(key.length!=4) throw new IOException("道具动作无效");
                        for(var face:b.faces) {
                            if(face.length!=4) throw new IOException("道具面无效");
                            for(var vertex:face) if(vertex.length!=5) throw new IOException("道具顶点无效");
                        }
                    }
                }
            }
            if(name.startsWith("assets/") && name.contains("/textures/rem_models/") && name.endsWith(".png")) {
                if(loader.same(previous,name)) continue;
                try(var stream=loader.getResourceAsStream(name);
                    var pixels=com.mojang.blaze3d.platform.NativeImage.read(stream)) {
                    var bytes=pixels.getPixelBytes();
                    byte[] data=new byte[bytes.remaining()];
                    bytes.get(data);
                    images.put(name,new Image(pixels.getWidth(),pixels.getHeight(),data));
                }
            }
        }
        return new Prepared(loader,models,images);
    }
    private static java.io.InputStream open(Identifier id) throws IOException {
        if(resources!=null) {
            var stream=resources.getResourceAsStream("assets/"+id.getNamespace()+"/"+id.getPath());
            if(stream!=null) return stream;
        }
        return Minecraft.getInstance().getResourceManager().open(id);
    }
    private final Identifier texture;
    private final Bone[] bones;
    private final boolean[] bakedStatic;
    private final boolean allStatic;
    private final float[] staticQuads;
    private final float[][] localNormals;

    static StageProp get(String id) {
        return CACHE.computeIfAbsent(id,StageProp::new);
    }
    private StageProp(String id) {
        var key=Identifier.parse(id);
        texture=Identifier.parse(key.getNamespace()+":textures/rem_models/"+key.getPath()+".png");
        var path=Identifier.parse(key.getNamespace()+":rem_models/"+key.getPath()+".json");
        try(var reader=new java.io.InputStreamReader(open(path),java.nio.charset.StandardCharsets.UTF_8)) {
            var baked=pending==null?null:pending.models.remove(file(path));
            bones=baked!=null?baked:new Gson().fromJson(reader,Bone[].class);
            if(resources!=null && !dynamic.contains(texture)) {
                try(var stream=open(texture)) {
                    var image=pending.images.remove(file(texture));
                    var pixels=image==null?NativeImage.read(stream):image.unpack();
                    Minecraft.getInstance().getTextureManager().register(texture,
                        new net.minecraft.client.renderer.texture.DynamicTexture(()->"REM 道具",pixels) {
                            { sampler=com.mojang.blaze3d.systems.RenderSystem.getSamplerCache()
                                .getClampToEdge(com.mojang.renderpearl.api.textures.FilterMode.NEAREST); }
                        });
                    dynamic.add(texture);
                }
            }
        } catch(IOException e) {
            throw new UncheckedIOException("无法加载道具 "+id,e);
        }
        bakedStatic=new boolean[bones.length];
        localNormals=new float[bones.length][];
        var staticPoses=new org.joml.Matrix4f[bones.length];
        int staticFaceCount=0;
        boolean everyStatic=true;
        var a=new Vector3f();
        var n=new Vector3f();
        var pt=new Vector3f();
        for(int i=0;i<bones.length;i++) {
            var bone=bones[i];
            boolean isStatic=bone.keys.length==1 && bone.sheet==null && (bone.parent<0 || bakedStatic[bone.parent]);
            bakedStatic[i]=isStatic;
            if(!isStatic) everyStatic=false;
            if(isStatic) {
                var transform=new org.joml.Matrix4f();
                if(bone.parent>=0) transform.set(staticPoses[bone.parent]);
                float[] p=bone.offset;
                float[] k=bone.keys[0];
                staticPoses[i]=transform.translate(p[0],p[1],p[2]).rotate(rotation(k[1],k[2],k[3]));
                for(var face:bone.faces) {
                    a.set(face[0]);
                    n.set(face[1]).sub(a).cross(pt.set(face[2]).sub(a));
                    if(n.lengthSquared()!=0) staticFaceCount++;
                }
            } else {
                float[] norms=new float[bone.faces.length*3];
                for(int f=0;f<bone.faces.length;f++) {
                    var face=bone.faces[f];
                    a.set(face[0]);
                    n.set(face[1]).sub(a).cross(pt.set(face[2]).sub(a));
                    if(n.lengthSquared()!=0) {
                        n.normalize();
                        norms[f*3]=n.x;
                        norms[f*3+1]=n.y;
                        norms[f*3+2]=n.z;
                    }
                }
                localNormals[i]=norms;
            }
        }
        allStatic=everyStatic;
        staticQuads=new float[staticFaceCount*23];
        int cursor=0;
        for(int i=0;i<bones.length;i++) {
            if(!bakedStatic[i]) continue;
            var mat=staticPoses[i];
            for(var face:bones[i].faces) {
                a.set(face[0]);
                n.set(face[1]).sub(a).cross(pt.set(face[2]).sub(a));
                if(n.lengthSquared()==0) continue;
                mat.transformDirection(n.normalize());
                staticQuads[cursor++]=n.x;
                staticQuads[cursor++]=n.y;
                staticQuads[cursor++]=n.z;
                for(var v:face) {
                    mat.transformPosition(pt.set(v));
                    staticQuads[cursor++]=pt.x;
                    staticQuads[cursor++]=pt.y;
                    staticQuads[cursor++]=pt.z;
                    staticQuads[cursor++]=v[3];
                    staticQuads[cursor++]=v[4];
                }
            }
        }
    }
    private static Quaternionf rotation(double x,double y,double z) {
        return new Quaternionf().rotationZYX((float)Math.toRadians(z),(float)Math.toRadians(y),(float)Math.toRadians(x));
    }
    // 可选的逐帧图集。只偏移 UV，不依赖客户端 tick 或上一次播放位置。
    record Sheet(int columns,int rows,double fps) {}
    record Bone(int parent,float[] offset,float[][] keys,float[][][] faces,Sheet sheet) {
        Quaternionf pose(double t) {
            int last=keys.length-1;
            if(last==0 || t<=keys[0][0]) {
                float[] a=keys[0];
                return rotation(a[1],a[2],a[3]);
            }
            if(t>=keys[last][0]) {
                float[] a=keys[last];
                return rotation(a[1],a[2],a[3]);
            }
            int lo=0, hi=last;
            while(lo+1<hi) {
                int mid=(lo+hi)>>>1;
                if(keys[mid][0]<=t) lo=mid;
                else hi=mid;
            }
            float[] a=keys[lo], b=keys[hi];
            return rotation(a[1],a[2],a[3]).slerp(rotation(b[1],b[2],b[3]),(float)((t-a[0])/(b[0]-a[0])));
        }
    }
    void submit(PoseStack stack,SubmitNodeCollector nodes,double x,double y,double z,
                double rx,double ry,double rz,float scale,double seconds,int light) {
        stack.pushPose();
        stack.translate(x,y,z);
        stack.rotate(rotation(rx,ry,rz));
        stack.scale(scale,scale,scale);
        org.joml.Matrix4f[] poses=null;
        if(!allStatic) {
            poses=new org.joml.Matrix4f[bones.length];
            for(int i=0;i<bones.length;i++) {
                var bone=bones[i];
                var transform=new org.joml.Matrix4f();
                if(bone.parent>=0) transform.set(poses[bone.parent]);
                float[] p=bone.offset;
                poses[i]=transform.translate(p[0],p[1],p[2]).rotate(bone.pose(seconds));
            }
        }
        final var activePoses=poses;
        nodes.submitCustomGeometry(stack,RenderTypes.entityCutout(texture),(pose,out)->{
            var normal=new Vector3f();
            var point=new Vector3f();
            for(int q=0;q<staticQuads.length;q+=23) {
                normal.set(staticQuads[q],staticQuads[q+1],staticQuads[q+2]);
                for(int v=q+3;v<q+23;v+=5) {
                    point.set(staticQuads[v],staticQuads[v+1],staticQuads[v+2]);
                    out.addVertex(pose,point).setColor(-1).setUv(staticQuads[v+3],staticQuads[v+4])
                        .setOverlay(OverlayTexture.NO_OVERLAY).setLight(light).setNormal(pose,normal);
                }
            }
            if(activePoses==null) return;
            for(int i=0;i<bones.length;i++) {
                if(bakedStatic[i]) continue;
                var mat=activePoses[i];
                var sheet=bones[i].sheet;
                float du=0,dv=0;
                if(sheet!=null) {
                    int frame=Math.floorMod((long)Math.floor(seconds*sheet.fps),sheet.columns*sheet.rows);
                    du=(float)(frame%sheet.columns)/sheet.columns;
                    dv=(float)(frame/sheet.columns)/sheet.rows;
                }
                var faces=bones[i].faces;
                float[] norms=localNormals[i];
                for(int f=0;f<faces.length;f++) {
                    float nx=norms[f*3], ny=norms[f*3+1], nz=norms[f*3+2];
                    if(nx==0 && ny==0 && nz==0) continue;
                    mat.transformDirection(normal.set(nx,ny,nz));
                    for(var v:faces[f]) {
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
