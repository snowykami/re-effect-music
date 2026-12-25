package rem.client;

import java.util.ArrayList;
import net.minecraft.client.Minecraft;
import net.minecraft.client.particle.SingleQuadParticle;
import net.minecraft.data.AtlasIds;
import net.minecraft.resources.Identifier;
import rem.api.Project;
import rem.api.Project.Sprite;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;

/** 复用客户端粒子批次。位置由当前演出帧确定，避免游戏刻再次插值。 */
final class Dots implements Project.Points {
    private final Minecraft mc;
    private final ArrayList<Dot> pool = new ArrayList<>();
    private int used,visible,reused,windowPeak,idleFrames;
    private final org.joml.Vector4f[] lights=new org.joml.Vector4f[16];
    private final org.joml.Vector4f[] colors=new org.joml.Vector4f[lights.length];
    final SceneLights scene=new SceneLights();
    @Override public void pointLight(double x,double y,double z,int rgb,double gain,double radius) {
        scene.add(x,y,z,rgb,gain,radius,SceneLights.OFF);
    }
    @Override public void spotLight(double x,double y,double z,int rgb,double gain,double radius,
                                    double targetX,double targetY,double targetZ,double halfAngle) {
        double dx=targetX-x,dy=targetY-y,dz=targetZ-z;
        double length=Math.hypot(Math.hypot(dx,dy),dz);
        if(!(length>0 && Double.isFinite(length) && halfAngle>=1 && halfAngle<=90)) return;
        scene.add(x,y,z,rgb,gain,radius,new org.joml.Vector4f((float)(dx/length),(float)(dy/length),
                    (float)(dz/length),(float)Math.cos(Math.toRadians(halfAngle))));
    }
    static float linear(int value) {
        double c=(value&255)/255.;
        return (float)(c<=.04045?c/12.92:Math.pow((c+.055)/1.055,2.4));
    }
    private int lightCount;
    void begin() { lightCount=0; reused=0; }
    int reused() { return reused; }
    public void waterLight(double x,double y,double z,int rgb,double gain) {
        addLight(x,y,z,rgb,gain,1f);
    }
    public void waterRipple(double x,double y,double z,int rgb,double gain,double age) {
        if(!Double.isFinite(age) || age<0 || age>=1.35) return;
        addLight(x,y,z,rgb,gain,(float)(1+Math.max(.00001,age)));
    }
    private void addLight(double x,double y,double z,int rgb,double gain,float tag) {
        if(!Double.isFinite(gain) || gain<=.001) return;
        // 远景先绘制，满额后保留最亮的光源，避免弱尾迹挤掉近处落音。
        int slot=lightCount;
        if(slot==lights.length) {
            slot=0;
            for(int i=1;i<lightCount;i++)
                if(Math.abs(lights[i].w)<Math.abs(lights[slot].w)) slot=i;
            if(gain<=Math.abs(lights[slot].w)) return;
        } else lightCount++;
        // 保留旧光影使用的强度符号。新光影从同一槽读取线性 RGB。
        double sign=(rgb>>16&255)>(rgb&255)?-1:1;
        lights[slot]=new org.joml.Vector4f((float)x,(float)y,(float)z,(float)(gain*sign));
        colors[slot]=new org.joml.Vector4f(linear(rgb>>16),linear(rgb>>8),linear(rgb),tag);
    }
    org.joml.Vector4f lightColor(int i) {
        return i<lightCount?colors[i]:new org.joml.Vector4f(0f);
    }
    org.joml.Vector4f light(int i) {
        // JOML 无参构造的 w 为 1，会在世界原点产生满亮的假光源。
        return i<lightCount?lights[i]:new org.joml.Vector4f(0f);
    }
    private final TextureAtlasSprite[] sprites=new TextureAtlasSprite[Sprite.values().length];
    Dots(Minecraft mc) {
        this.mc=mc;
        var atlas=mc.getAtlasManager().getAtlasOrThrow(AtlasIds.PARTICLES);
        for(var type:Sprite.values()) {
            String name=type==Sprite.DOT?"minecraft:glitter_2":"rem_engine:"+type.name().toLowerCase(java.util.Locale.ROOT);
            sprites[type.ordinal()]=atlas.getSprite(Identifier.parse(name));
        }
    }

    private static final class Dot extends SingleQuadParticle {
        Dot(Minecraft m,TextureAtlasSprite icon) { super(m.level,0,0,0,icon); }
        void icon(TextureAtlasSprite icon) { setSprite(icon); }
        public void tick() {}
        public Layer getLayer() { return Layer.TRANSLUCENT; }
        // 天光 14、方块光 15，供派生光影识别 REM 粒子。
        public int getLightCoords(float partial) { return 0xe000f0; }
        void update(double x,double y,double z,double size,int rgb,double opacity,double radians) {
            roll=oRoll=(float)radians;
            setPos(x,y,z);
            xo=x; yo=y; zo=z;
            quadSize=(float)size;
            setColor((rgb>>16&255)/255f,(rgb>>8&255)/255f,(rgb&255)/255f);
            setAlpha((float)Math.clamp(opacity,0,1));
        }
    }
    public void dot(double x,double y,double z,double size,int rgb,double opacity) {
        sprite(Sprite.DOT,x,y,z,size,rgb,opacity);
    }
    public void sprite(Sprite type,double x,double y,double z,double size,int rgb,double opacity) {
        rotatedSprite(type,x,y,z,size,rgb,opacity,0);
    }
    public void rotatedSprite(Sprite type,double x,double y,double z,double size,int rgb,double opacity,double radians) {
        if (used>=Project.MAX_POINTS || opacity<=.002) return;
        if (used==pool.size() || !pool.get(used).isAlive()) {
            var dot=new Dot(mc,sprites[type.ordinal()]);
            if (used==pool.size()) pool.add(dot);
            else pool.set(used,dot);
            mc.particleEngine.add(dot);
        } else if(used>=visible) {
            // 只算前一帧已隐藏、现在重新使用的存活对象。新对象由 MC 成功入队时计数。
            reused++;
        }
        pool.get(used).icon(sprites[type.ordinal()]);
        pool.get(used++).update(x,y,z,size,rgb,opacity,radians);
    }
    int finish() {
        int count=used;
        for(int i=used;i<visible;i++) pool.get(i).update(0,0,0,0,0,0,0);
        visible=count;
        used=0;
        if(count>windowPeak) windowPeak=count;
        if(++idleFrames>=120) {
            int keep=Math.max(count+256,windowPeak+(windowPeak>>3));
            if(pool.size()>keep+512) {
                for(int i=pool.size()-1;i>=keep;i--) pool.remove(i).remove();
            }
            windowPeak=count;
            idleFrames=0;
        }
        return count;
    }
    void clear() {
        pool.forEach(Dot::remove);
        pool.clear();
        visible=0;
        used=0;
        windowPeak=0;
        idleFrames=0;
    }
}
