package rem.client;

import java.nio.file.*;
import java.nio.file.attribute.*;
import java.util.Arrays;
import java.util.Objects;

/** 后台读取稳定版本，仅在主线程替换仍属于当前预览的数据。 */
final class LiveData {
    private record Stamp(FileTime modified,long bytes,Object key) {}
    private static Stamp stamp(Path path) {
        if(path==null) return null;
        try {
            var a=Files.readAttributes(path,BasicFileAttributes.class);
            return new Stamp(a.lastModifiedTime(),a.size(),a.fileKey());
        } catch(java.io.IOException e) { return null; }
    }
    private final Director d;
    private final Path json;
    private Path audio;
    private Stamp scoreStamp,audioStamp;
    private record Revision(Stamp json,Stamp audio) {}
    private Revision failed;
    private int ticks;
    private boolean loading;
    String error="";

    LiveData(Director d) {
        this.d=d;
        json=d.folder.resolve("show.json");
        scoreStamp=stamp(json);
    }
    void audio(Path path) {
        failed=null;
        error="";
        audio=path;
        audioStamp=stamp(path);
    }
    void tick() {
        if(loading || ++ticks<10) return;
        ticks=0;
        Path path=audio;
        var s=stamp(json);
        var a=stamp(path);
        boolean scoreChanged=!Objects.equals(s,scoreStamp);
        boolean audioChanged=!Objects.equals(a,audioStamp);
        if(!scoreChanged && !audioChanged) return;
        var revision=new Revision(s,a);
        if(revision.equals(failed)) return;
        loading=true;
        var old=d.show;
        Thread.startVirtualThread(()->{
            try {
                Thread.sleep(200);
                var next=scoreChanged?d.project.load(d.folder):old;
                if(next.duration()!=old.duration() || !Arrays.equals(next.audioTracks(),old.audioTracks()))
                    throw new IllegalArgumentException("duration or track list changed");
                byte[] samples=audioChanged?Pcm.decode(path):null;
                if(samples!=null && (samples.length==0 || samples.length%4!=0))
                    throw new IllegalArgumentException("invalid PCM");
                d.mc.execute(()->{
                    if(!accept(path,s,a)) return;
                    scoreStamp=s;
                    audioStamp=a;
                    failed=null;
                    d.show=next;
                    d.chapters=next.chapters();
                    if(samples!=null) {
                        boolean playing=d.clock.playing();
                        d.clock.pause();
                        d.pcm.replace(samples);
                        if(playing) d.clock.play();
                    }
                    error="";
                    System.out.println("REM reloaded score="+scoreChanged+" audio="+audioChanged);
                });
            } catch(Exception failure) {
                d.mc.execute(()->{
                    if(!accept(path,s,a)) return;
                    failed=revision;
                    error="更新失败，沿用旧版，请检查文件或重开导演模式";
                    failure.printStackTrace();
                });
            }
        });
    }
    private boolean accept(Path path,Stamp s,Stamp a) {
        loading=false;
        if(Director.active!=d || path!=audio || !Objects.equals(s,stamp(json))
            || !Objects.equals(a,stamp(audio))) return false;
        return true;
    }
}
