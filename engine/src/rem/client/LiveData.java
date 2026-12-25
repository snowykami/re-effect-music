package rem.client;

import java.nio.file.*;
import java.nio.file.attribute.*;
import java.util.*;
import rem.api.Project;

/** 后台准备稳定快照，主线程一次切换；失败继续运行上一版。 */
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
    private final Path json,morph;
    final Path jar;
    private Path audio;
    private record Revision(Stamp json,Stamp audio,Stamp jar,Stamp morph) {}
    private Revision current,failed;
    private int ticks;
    private boolean loading;
    String error="";
    LiveData(Director d) {
        this.d=d;
        json=d.folder.resolve("show.json");
        String out=System.getProperty("rem.outDir");
        if(out==null && System.getProperty("rem.dataRoot")!=null)
            out=Path.of(System.getProperty("rem.dataRoot")).toAbsolutePath().getParent().toString();
        Path candidate=out==null?null:Path.of(out).resolve(d.project.id().replace('_','-')+".jar");
        // 现有作品的演出目录 ID 与 Fabric 模组 ID 不同，优先采用入口提供者的实际模组名。
        if(out!=null && !Files.isRegularFile(candidate)) {
            for(var entry:net.fabricmc.loader.api.FabricLoader.getInstance().getEntrypointContainers("rem:project",Project.class)) {
                if(entry.getEntrypoint().id().equals(d.project.id())) {
                    candidate=Path.of(out).resolve(entry.getProvider().getMetadata().getId().replace('_','-')+".jar");
                    break;
                }
            }
        }
        jar=candidate;
        String external=System.getProperty("rem.morph");
        morph=external==null?null:Path.of(external);
        current=revision();
        if(jar!=null) current=new Revision(current.json,current.audio,null,current.morph);
    }
    private Revision revision() { return new Revision(stamp(json),stamp(audio),stamp(jar),stamp(morph)); }
    void audio(Path path) {
        audio=path;
        if(current!=null) current=new Revision(current.json,stamp(path),current.jar,current.morph);
        failed=null;
        if(current.equals(revision())) error="";
    }
    void tick() {
        if(loading || ++ticks<10) return;
        ticks=0;
        var nextRevision=revision();
        if(nextRevision.equals(current) || nextRevision.equals(failed)) return;
        loading=true;
        var previous=current;
        var oldProject=d.project;
        var oldShow=d.show;
        Path oldAudio=audio;
        String oldTrack=d.visualTrack();
        Thread.startVirtualThread(()->{
            try {
                Thread.sleep(200);
                if(!nextRevision.equals(revision())) { d.mc.execute(()->loading=false); return; }
                boolean jarChanged=!Objects.equals(previous.jar,nextRevision.jar);
                ProjectLoader loader=jarChanged?new ProjectLoader(jar):null;
                if(loader!=null) StageProp.validate(loader);
                Project project=jarChanged?loader.project():oldProject;
                if(!project.id().equals(oldProject.id())) throw new IllegalArgumentException("作品标识不可变更");
                Project.Show show=jarChanged || !Objects.equals(previous.json,nextRevision.json)?project.load(d.folder):oldShow;
                if(!Double.isFinite(show.duration()) || show.duration()<=0) throw new IllegalArgumentException("无效演出时长");
                var chapters=show.chapters();
                if(chapters.length==0) throw new IllegalArgumentException("演出缺少章节");
                for(int i=0;i<chapters.length;i++) Objects.requireNonNull(show.chapterName(i));
                if(project.getClass().getClassLoader() instanceof ProjectLoader snapshot)
                    StageProp.validatePlan(snapshot,show.preload());
                for(double t:chapters) if(!Double.isFinite(t) || t<0 || t>show.duration())
                    throw new IllegalArgumentException("无效章节时间");
                var layer=MorphLayer.load(project);
                var declared=show.audioTracks();
                for(int i=0;i<declared.length;i++) {
                    String name=declared[i];
                    if(!name.matches("[a-zA-Z0-9_-]+")) throw new IllegalArgumentException("无效的音轨标识");
                    // 提前求值，避免损坏的名称表在面板绘制时才抛错。
                    if(!name.equals("note") && !name.equals("midi")) show.trackName(i);
                }
                String[] tracks=AudioSource.available(d.folder,declared);
                int selected=oldTrack.isEmpty()?-1:Arrays.asList(tracks).indexOf(oldTrack);
                if(selected<0 && !oldTrack.isEmpty() && tracks.length>0) selected=0;
                int index=selected;
                Path nextAudio=index<0 || tracks[index].equals("note") || tracks[index].equals("midi")
                    ?null:AudioSource.file(d.folder,tracks[index]);
                Stamp selectedStamp=stamp(nextAudio);
                boolean audioChanged=!Objects.equals(oldAudio,nextAudio) || !Objects.equals(previous.audio,nextRevision.audio);
                byte[] samples=audioChanged && nextAudio!=null?Pcm.decode(nextAudio):null;
                if(samples!=null && (samples.length==0 || samples.length%4!=0)) throw new IllegalArgumentException("无效音频");
                d.mc.execute(()->{
                    loading=false;
                    if(Director.active!=d || !Objects.equals(oldAudio,audio) || !oldTrack.equals(d.visualTrack())
                        || !nextRevision.equals(revision()) || !Objects.equals(selectedStamp,stamp(nextAudio))) return;
                    boolean playing=d.clock.playing();
                    d.clock.pause();
                    d.clock.duration(show.duration());
                    d.project=project;
                    d.show=show;
                    d.morph=layer;
                    d.chapters=chapters;
                    d.plannedShow=null;
                    d.tracks=tracks;
                    if(jarChanged) StageProp.reload(loader);
                    if(!oldTrack.equals(index<0?"":tracks[index]) || !Objects.equals(oldAudio,nextAudio)
                        || (index>=0 && d.pcm==null && nextAudio!=null)) d.audio(index,samples);
                    else {
                        d.track=index;
                        if(samples!=null && d.pcm!=null) d.pcm.replace(samples);
                    }
                    d.now=d.clock.sample();
                    if(d.now.seconds()>=show.duration()) d.resume=false;
                    else if(playing) d.clock.play();
                    audio=d.pcm==null?null:nextAudio;
                    current=new Revision(nextRevision.json,audio==null?null:selectedStamp,nextRevision.jar,nextRevision.morph);
                    failed=null;
                    error="";
                    System.out.println("REM 热重载完成");
                });
            } catch(Exception | LinkageError | AssertionError failure) {
                d.mc.execute(()->{
                    loading=false;
                    if(Director.active!=d || !Objects.equals(oldAudio,audio) || !nextRevision.equals(revision())) return;
                    failed=nextRevision;
                    error="热重载失败，已保留上一版演出";
                    failure.printStackTrace();
                });
            }
        });
    }
}
