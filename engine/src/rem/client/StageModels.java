package rem.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import java.util.HashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.*;
import net.minecraft.client.renderer.entity.DisplayRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.phys.Vec3;
import rem.api.Project;

/** 每个材质每帧只解析一次，所有模型都不进入存档。 */
public final class StageModels implements Project.Models {
    private final PoseStack stack;
    private final SubmitNodeCollector nodes;
    private final Vec3 eye;
    private final int floor;
    private int ambient(double x,double y,double z) {
        var level=Minecraft.getInstance().level;
        if(floor<0 || level==null) return 0xd000d0;
        var pos=net.minecraft.core.BlockPos.containing(x,y,z);
        int block=level.getBrightness(net.minecraft.world.level.LightLayer.BLOCK,pos);
        int sky=level.getBrightness(net.minecraft.world.level.LightLayer.SKY,pos);
        // 保留满亮通道给琴键等主动发光的模型。
        return (Math.max(floor,sky)<<20) | (Math.clamp(block,floor,13)<<4);
    }
    private final HashMap<String,BlockModelRenderState> models=new HashMap<>();
    public StageModels(PoseStack stack,SubmitNodeCollector nodes,Vec3 eye) {
        this.stack=stack;
        this.nodes=nodes;
        this.eye=eye;
        var director=Director.active;
        floor=director==null?-1:Math.min(13,director.show.modelLightFloor());
    }
    @Override public boolean offline() { return Director.EXPORTING; }
    @Override public int ticksPerSecond(boolean server) {
        var d=Director.active;
        return d==null ? -1 : server ? d.serverTps : d.clientTps;
    }
    @Override public int framesPerSecond() {
        return offline() ? Integer.getInteger("rem.fps",60) : Minecraft.getInstance().getFps();
    }
    @Override public int audioSampleRate() {
        var d=Director.active;
        return offline() || (d!=null && d.pcm!=null) ? Pcm.HZ : -1;
    }
    @Override public boolean chunkLoaded(int x,int z) {
        var level=Minecraft.getInstance().level;
        return level!=null && level.hasChunk(x,z);
    }
    @Override
    public void prop(String id,double x,double y,double z,double rx,double ry,double rz,double scale,double seconds) {
        if(eye.distanceToSqr(x,y,z)>384*384) return;
        StageProp.get(id).submit(stack,nodes,x-eye.x,y-eye.y,z-eye.z,rx,ry,rz,(float)scale,seconds,ambient(x,y+.5*scale,z));
    }
    private BlockModelRenderState resolve(String name) {
        var model=new BlockModelRenderState();
        var block=BuiltInRegistries.BLOCK.getValue(Identifier.parse(name));
        new BlockModelResolver(Minecraft.getInstance().getModelManager())
            .update(model,block.defaultBlockState(),DisplayRenderer.BLOCK_DISPLAY_CONTEXT);
        return model;
    }
    public void block(String material,double x,double top,double z,double width,double height,double depth,double pitch) {
        render(material,x,top,z,width,height,depth,pitch,ambient(x+width*.5,top,z+depth*.5));
    }
    public void luminous(String material,double x,double top,double z,double width,double height,double depth,double pitch,double intensity) {
        // 发光模型使用满方块光，天空光通道传递亮度包络。
        int level=(int)Math.round(15*Math.clamp(intensity,0,1));
        render(material,x,top,z,width,height,depth,pitch,(level<<20)|0xf0);
    }
    private void render(String material,double x,double top,double z,double width,double height,double depth,double pitch,int light) {
        if(eye.distanceToSqr(x,top,z)>384*384) return;
        var model=models.computeIfAbsent(material,this::resolve);
        stack.pushPose();
        stack.translate(x-eye.x,top-eye.y,z+depth-eye.z);
        stack.rotate(Axis.XP,(float)pitch);
        stack.translate(0,-height,-depth);
        stack.scale((float)width,(float)height,(float)depth);
        model.submit(stack,nodes,light,OverlayTexture.NO_OVERLAY,0);
        stack.popPose();
    }
}
