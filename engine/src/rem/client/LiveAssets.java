package rem.client;

import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.systems.RenderSystem;
import java.nio.file.*;
import java.util.*;
import java.util.zip.ZipInputStream;
import net.irisshaders.iris.Iris;
import net.minecraft.data.AtlasIds;
import rem.api.Project.Sprite;

/** 独立资源各自确认版本，单个损坏文件不阻塞其他更新。 */
final class LiveAssets {
    private final Director d;
    private final Map<String,List<LiveData.Stamp>> seen=new HashMap<>();
    private final Map<String,String> errors=new LinkedHashMap<>();
    private final Set<String> busy=new HashSet<>();
    private final Path hot,engine;
    private static final String PACK=Boolean.getBoolean("rem.stageShader")?"REM-Stage.zip":"REM-Midnight.zip";
    private String message="",buildStatus="";
    private long until;
    private interface Apply { void run() throws Exception; }
    private interface Load { Apply read() throws Exception; }
    LiveAssets(Director d,Path jar) {
        this.d=d;
        hot=jar==null?null:Path.of(System.getProperty("rem.hot",d.folder.resolve("hot").toString()));
        engine=jar==null?null:jar.resolveSibling("rem-engine.jar");
        if(hot!=null) {
            seen.put("光影",version(hot.resolve(PACK)));
            seen.put("粒子图集",version(engine));
        }
        seen.put("机位",version(d.viewpoints.file));
        seen.put("音轨偏好",version(d.preference));
    }
    private static List<LiveData.Stamp> version(Path... paths) {
        return Arrays.stream(paths).map(LiveData::stamp).toList();
    }
    String status() {
        if(!buildStatus.isEmpty()) return buildStatus;
        if(!errors.isEmpty()) return errors.values().iterator().next();
        if(!busy.isEmpty()) return "正在更新"+busy.iterator().next()+"…";
        return System.nanoTime()<until?message:"";
    }
    void done(String name,long start) {
        message=name+"已更新 · "+(System.nanoTime()-start)/1_000_000+" 毫秒";
        until=System.nanoTime()+3_000_000_000L;
        System.out.println("REM "+message);
    }
    private void watch(String name,Load load,Path... paths) {
        var stamp=version(paths);
        var old=seen.putIfAbsent(name,stamp);
        if(old==null || old.equals(stamp) || !busy.add(name)) return;
        long start=System.nanoTime();
        Thread.startVirtualThread(()->{
            try {
                Thread.sleep(200);
                var apply=load.read();
                d.mc.execute(()->finish(name,stamp,paths,start,apply));
            } catch(Exception | LinkageError e) {
                d.mc.execute(()->finish(name,stamp,paths,start,()->{ throw new java.io.IOException(e); }));
            }
        });
    }
    private void finish(String name,List<LiveData.Stamp> stamp,Path[] paths,long start,Apply apply) {
        busy.remove(name);
        if(Director.active!=d || !stamp.equals(version(paths))) return;
        seen.put(name,stamp);
        try {
            apply.run();
            errors.remove(name);
            done(name,start);
        } catch(Exception | LinkageError e) {
            errors.put(name,name+"更新失败，请检查文件");
            e.printStackTrace();
        }
    }
    void tick() {
        Path views=d.viewpoints.file;
        watch("机位",()->{
            var next=new Viewpoints(views);
            if(next.unreadable()) throw new java.io.IOException("机位文件无效");
            return ()->d.viewpoints=next;
        },views);
        watch("音轨偏好",()->()->{
            int next=TrackPreference.load(d.preference,d.tracks);
            if(next!=d.track) d.audio(next);
        },d.preference);
        String track=d.visualTrack();
        if(track.equals("note") || track.equals("midi")) {
            boolean midi=track.equals("midi");
            watch("演奏",()->{
                var events=NoteAudio.read(d.folder);
                return ()->{
                    if(d.visualTrack().equals(track)) d.clock.output(new NoteAudio(d.folder,midi,events));
                };
            },d.folder.resolve("performance.json"),midi?d.folder.resolve("instrument.sf2"):null);
        } else {
            seen.remove("演奏");
            errors.remove("演奏");
        }
        if(hot==null) return;
        var status=hot.resolve("watch.status");
        try {
            buildStatus=Files.isRegularFile(status)?switch(Files.readString(status)) {
                case "building" -> "正在构建作品…";
                case "failed" -> "构建失败，请检查终端输出";
                default -> "";
            }:"";
        } catch(java.io.IOException ignored) { buildStatus=""; }
        Path shader=hot.resolve(PACK);
        watch("光影",()->{
            byte[] data=Files.readAllBytes(shader);
            return ()->shader(data);
        },shader);
        watch("粒子图集",()->{
            Map<String,byte[]> png=new HashMap<>();
            try(var zip=new ZipInputStream(new java.io.ByteArrayInputStream(Files.readAllBytes(engine)))) {
                for(var e=zip.getNextEntry();e!=null;e=zip.getNextEntry())
                    if(e.getName().startsWith("assets/rem_engine/textures/particle/"))
                        png.put(e.getName(),zip.readAllBytes());
            }
            return ()->sprites(png);
        },engine);
    }
    private void sprites(Map<String,byte[]> png) throws Exception {
        var atlas=d.mc.getAtlasManager().getAtlasOrThrow(AtlasIds.PARTICLES);
        var images=new HashMap<net.minecraft.client.renderer.texture.TextureAtlasSprite,NativeImage>();
        try {
            for(var type:Sprite.values()) {
                if(type==Sprite.DOT) continue;
                String name=type.name().toLowerCase(Locale.ROOT);
                var icon=atlas.getSprite(net.minecraft.resources.Identifier.parse("rem_engine:"+name));
                var image=NativeImage.read(png.get("assets/rem_engine/textures/particle/"+name+".png"));
                images.put(icon,image);
                if(icon==atlas.missingSprite() || image.getWidth()!=icon.contents().width() ||
                    image.getHeight()!=icon.contents().height()) throw new java.io.IOException("粒子尺寸变化，需要重新拼图");
            }
            var encoder=RenderSystem.getDevice().createCommandEncoder();
            images.forEach((icon,image)->encoder.writeToTexture(atlas.getTexture(),image,0,0,icon.getX(),icon.getY()));
        } finally { images.values().forEach(NativeImage::close); }
    }
    private static void detachBuffers() {
        // macOS OpenGL 会在 Sodium 重建缓冲时访问已删除的旧绑定。
        if(!System.getProperty("os.name").startsWith("Mac")) return;
        org.lwjgl.opengl.GL30.glBindVertexArray(0);
        int slots=org.lwjgl.opengl.GL11.glGetInteger(org.lwjgl.opengl.GL31.GL_MAX_UNIFORM_BUFFER_BINDINGS);
        for(int i=0;i<slots;i++) org.lwjgl.opengl.GL30.glBindBufferBase(org.lwjgl.opengl.GL31.GL_UNIFORM_BUFFER,i,0);
    }
    private static void reloadIris() throws Exception {
        detachBuffers();
        Iris.reload();
        detachBuffers();
    }
    private void shader(byte[] data) throws Exception {
        var target=d.mc.gameDirectory.toPath().resolve("shaderpacks").resolve(PACK);
        byte[] old=Files.readAllBytes(target);
        replace(target,data);
        try {
            reloadIris();
            if(Iris.isFallback() || Iris.getCurrentPack().isEmpty()) throw new java.io.IOException("光影加载失败");
        } catch(Exception | LinkageError e) {
            replace(target,old);
            reloadIris();
            throw e;
        }
    }
    private static void replace(Path path,byte[] data) throws Exception {
        Path tmp=Files.createTempFile(path.getParent(),"rem-",".part");
        try {
            Files.write(tmp,data);
            Files.move(tmp,path,StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE);
        } finally { Files.deleteIfExists(tmp); }
    }
}
