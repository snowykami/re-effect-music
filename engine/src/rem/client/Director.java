package rem.client;

import java.nio.file.Path;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.network.chat.Component;
import net.minecraft.world.level.Level;
import rem.api.*;
import static com.mojang.blaze3d.platform.InputConstants.*;

public final class Director {
    public static volatile Director active;
    public void models(Project.Models models) {
        if(effects) show.models(now,models);
    }
    public static final boolean EXPORTING=Integer.getInteger("rem.frames",0)>0;
    public static org.joml.Vector4f waterLight(int index) {
        var d=active;
        return d==null || !d.effects ? new org.joml.Vector4f(0f) : d.dots.light(index);
    }
    public static float songTime() {
        var d=active;
        return d==null?0:(float)d.now.seconds();
    }
    private final Captions captions=new Captions();
    public void captions(net.minecraft.client.gui.GuiGraphicsExtractor g) {
        if(!free && (panelOpen(mc) || mc.gui.screen()==null))
            captions.draw(g,show.captions(),now.seconds(),panelOpen(mc));
    }
    final Minecraft mc;
    final ClientLevel level;
    public final net.minecraft.world.clock.ClockInstance skyClock;
    public long skyTicks() { return show.skyTicks(now.seconds()); }
    final Project project;
    Project.Show show;
    final LiveData live;
    Pcm pcm;
    final Transport clock;
    final Dots dots;
    final Path folder;
    final String[] tracks;
    double[] chapters;
    Frame now=new Frame(0);
    public Project.Pose pose;
    public boolean free;
    boolean waiting, resume, effects=true;
    int track=-1, count, cooldown;
    String warning="";

    public static boolean panelOpen(Minecraft m) { return m.gui.screen() instanceof Panel; }
    private static final double[] RATES={.25,.5,.75,1,1.25,1.5,2};
    public void markIn() {
        double t=now.seconds();
        if(clock.out()-t>=.05) clock.region(t,clock.out(),clock.looping());
    }
    public boolean shortcut(int k,boolean repeat) {
        if(repeat && k!=KEY_LEFT && k!=KEY_RIGHT) {
            return switch(k) {
                case KEY_SPACE,KEY_F,KEY_H,KEY_X,KEY_HOME,KEY_C,KEY_P,KEY_M,
                     KEY_R,KEY_I,KEY_O,KEY_L -> true;
                default -> k>=KEY_1 && k<=KEY_9 && k-KEY_1<chapters.length;
            };
        }
        if(k==KEY_H) {
            var panel=new Panel(this);
            panel.help=true;
            mc.gui.setScreen(panel);
            return true;
        }
        var c=clock;
        double t=now.seconds(),a=c.in(),b=c.out();
        if(k>=KEY_1 && k<=KEY_9 && k-KEY_1<chapters.length) seek(chapters[k-KEY_1]);
        else if(k==KEY_F) {
            var options=mc.options;
            options.fullscreen().set(!options.fullscreen().get());
            options.save();
        } else if(k==KEY_SPACE) toggle();
        else if(k==KEY_X) close();
        else if(k==KEY_HOME) seek(0);
        else if(k==KEY_LEFT || k==KEY_RIGHT) {
            c.pause();
            resume=false;
            seek(t+(k==KEY_LEFT?-1:1)/60.);
        } else if(k==KEY_C) {
            if(waiting) return true;
            free=!free;
            if(!free) seek(t);
        } else if(k==KEY_P) effects=!effects;
        else if(k==KEY_M) audio(track+1);
        else if(k==KEY_R) {
            int i=0;
            while(i<RATES.length && RATES[i]<=c.speed()) i++;
            c.speed(RATES[i%RATES.length]);
        } else if(k==KEY_O || k==KEY_L) {
            if(k==KEY_O && t-a>=.05) b=t;
            c.region(a,b,k==KEY_L?!c.looping():c.looping());
        } else return false;
        return true;
    }
    public static boolean open(Minecraft m) {
        var server=m.getSingleplayerServer();
        if(server==null || server.isPublished() || m.player==null || m.level.dimension()!=Level.OVERWORLD) return false;
        for(var project:FabricLoader.getInstance().getEntrypoints("rem:project",Project.class)) {
            if(!project.worldName().equals(server.getWorldData().getLevelName())) continue;
            if(!m.player.isSpectator()) {
                m.player.sendSystemMessage(Component.literal("REM · 请先进入旁观模式"));
                return true;
            }
            try {
                if(active==null) {
                    active=new Director(m,project);
                    if(!project.stopTourCommand().isBlank()) m.getConnection().sendCommand(project.stopTourCommand());
                    active.audio(0);
                    active.seek(0);
                }
                m.gui.setScreen(new Panel(active));
            } catch(Exception e) {
                if(active!=null) active.close();
                m.player.sendSystemMessage(Component.literal("REM · 演出加载失败，请检查工程文件与预览日志"));
                e.printStackTrace();
            }
            return true;
        }
        return false;
    }
    private Director(Minecraft m,Project project) throws Exception {
        mc=m;
        level=m.level;
        skyClock=level.clockManager().getInstance(level.registryAccess().getOrThrow(net.minecraft.world.clock.WorldClocks.OVERWORLD));
        this.project=project;
        var defaultRoot=m.gameDirectory.toPath().resolve("rem");
        folder=Path.of(System.getProperty("rem.dataRoot",defaultRoot.toString())).resolve(project.id());
        live=new LiveData(this);
        show=project.load(folder);
        tracks=AudioSource.available(folder,show.audioTracks());
        chapters=show.chapters();
        clock=new Transport(show.duration(),System::nanoTime);
        dots=new Dots(m);
        pose=show.camera(0);
    }
    String trackName() {
        if(track<0) return "静音";
        String name=tracks[track];
        if(name.equals("note")) return "音符盒";
        if(name.equals("midi")) return "MIDI 合成";
        var all=show.audioTracks();
        for(int i=0;i<all.length;i++) if(all[i].equals(name)) return show.trackName(i);
        return "原唱";
    }
    void audio(int index) {
        boolean play=clock.playing();
        clock.pause();
        clock.output(null);
        pcm=null;
        live.audio(null);
        track=-1;
        warning="";
        if(index>=0 && index<tracks.length) {
            try {
                String name=tracks[index];
                if(name.equals("note") || name.equals("midi")) {
                    clock.output(new NoteAudio(folder,name.equals("midi")));
                } else {
                    var path=AudioSource.file(folder,name);
                    pcm=new Pcm(path);
                    live.audio(path);
                    clock.output(pcm);
                }
                track=index;
            } catch(Exception e) {
                live.audio(null);
                warning="音轨加载失败，已静音";
                e.printStackTrace();
            }
        }
        if(play) clock.play();
    }
    void toggle() {
        if(waiting) resume=!resume;
        else if(clock.playing()) clock.pause();
        else clock.play();
    }
    void seek(double seconds) {
        resume=clock.playing() || (waiting && resume);
        clock.pause();
        if(clock.looping() && (seconds<clock.in() || seconds>=clock.out()))
            clock.region(clock.in(),clock.out(),false);
        clock.seek(seconds);
        now=clock.sample();
        pose=show.camera(now.seconds());
        waiting=!free;
        cooldown=0;
        if(!waiting && resume) clock.play();
    }
    public void frame() {
        if(mc.level!=level) { close(); return; }
        if(mc.isPaused() && clock.playing()) clock.pause();
        now=clock.sample();
        pose=show.camera(now.seconds());
        dots.begin();
        if(effects) show.draw(now,dots);
        count=dots.finish();
    }
    public void tick() {
        var server=mc.getSingleplayerServer();
        if(mc.level!=level || server==null || server.isPublished() || mc.player==null || !mc.player.isSpectator()) {
            close();
            return;
        }
        if(!EXPORTING) live.tick();
        if(free) return;
        var p=pose;
        // 分段起点不同也使用相同的区块中心，避免沿用上一段的玩家位置。
        double tx=EXPORTING ? Math.floor(p.x()/16)*16+8 : p.x();
        double tz=EXPORTING ? Math.floor(p.z()/16)*16+8 : p.z();
        double dist=mc.player.distanceToSqr(tx,p.y()-1.62,tz);
        double follow=EXPORTING ? 8*8 : 16*16;
        if(dist>48*48 && !waiting) {
            resume=clock.playing();
            clock.pause();
            waiting=true;
        }
        if(dist>follow && --cooldown<=0) {
            cooldown=10;
            var id=mc.player.getUUID();
            server.execute(()->{
                var player=server.getPlayerList().getPlayer(id);
                if(active==this && player!=null && player.isSpectator() && player.level()==server.overworld())
                    player.teleportTo(tx,p.y()-1.62,tz);
            });
        }
        if(waiting && dist<=follow) {
            int cx=(int)Math.floor(p.x()/16),cz=(int)Math.floor(p.z()/16);
            for(int x=-1;x<=1;x++) for(int z=-1;z<=2;z++) if(!level.hasChunk(cx+x,cz+z)) return;
            waiting=false;
            if(resume) clock.play();
            resume=false;
        }
    }
    public void close() {
        captions.close();
        active=null;
        dots.clear();
        clock.close();
        if(mc.gui.screen() instanceof Panel) mc.gui.setScreen(null);
    }
}
