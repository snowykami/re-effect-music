package rem.client;

import com.google.gson.GsonBuilder;
import com.google.gson.reflect.TypeToken;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;
import rem.api.Project;

/** 自定义机位按作品保存。只保存绝对演出时间和观察视角，不保存加载锚点。 */
final class Viewpoints {
    record Point(double seconds,Project.Pose eye) {
        boolean valid() {
            return eye!=null && Double.isFinite(seconds) && seconds>=0
                && Math.abs(eye.x())<30_000_000 && Math.abs(eye.z())<30_000_000
                && Math.abs(eye.y())<20_000_000 && Float.isFinite(eye.yaw()+eye.roll())
                && Math.abs(eye.pitch())<=90 && eye.fov()>0 && eye.fov()<180;
        }
    }
    private final Path file;
    private static final com.google.gson.Gson JSON=new GsonBuilder().setPrettyPrinting().create();
    private final Map<String,Point> saved=new TreeMap<>();
    private boolean unreadable;

    Viewpoints(Path file) {
        this.file=file;
        if(!Files.exists(file)) return;
        try {
            Map<String,Point> data=JSON.fromJson(Files.readString(file),new TypeToken<Map<String,Point>>() {});
            if(data==null || data.values().stream().anyMatch(v->v==null || !v.valid()))
                throw new IOException("无效机位");
            saved.putAll(data);
        } catch(IOException | com.google.gson.JsonParseException e) {
            unreadable=true;
            System.err.println("REM 读取传送点失败 "+file+" "+e);
        }
    }
    Set<String> names() { return Collections.unmodifiableSet(saved.keySet()); }
    Point get(String name) { return saved.get(name); }
    boolean unreadable() { return unreadable; }
    void update(String name,Point point) throws IOException {
        if(unreadable || point!=null && !point.valid()) throw new IOException("无法更新传送点");
        var next=new TreeMap<>(saved);
        if(point==null) next.remove(name);
        else next.put(name,point);
        Files.createDirectories(file.getParent());
        Path tmp=Files.createTempFile(file.getParent(),"views-",".tmp");
        try {
            Files.writeString(tmp,JSON.toJson(next));
            Files.move(tmp,file,StandardCopyOption.REPLACE_EXISTING);
        } finally { Files.deleteIfExists(tmp); }
        saved.clear();
        saved.putAll(next);
    }
}
