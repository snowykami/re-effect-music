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
    public static int keepStageFrames;
    public void models(Project.Models models) {
        if(effects) show.models(now,models,visualTrack());
    }
    public static final boolean EXPORTING=Integer.getInteger("rem.frames",0)>0;
    // 导出器关闭声卡后仍需按目标音轨绘制粒子字幕。
    private static final String EXPORT_TRACK=System.getProperty("rem.exportTrack","");
    public static org.joml.Vector4f waterLight(int index) {
        var d=active;
        return d==null || !d.effects ? new org.joml.Vector4f(0f) : d.dots.light(index);
    }
    public static org.joml.Vector4f waterLightColor(int index) {
        var d=active;
        return d==null || !d.effects ? new org.joml.Vector4f(0f) : d.dots.lightColor(index);
    }
    public static org.joml.Vector4f sceneLight(int i,boolean color) {
        var d=active;
        if(d==null || !d.effects) return SceneLights.OFF;
        return color?d.dots.scene.color(i):d.dots.scene.position(i);
    }
    public static org.joml.Vector4f sceneCone(int i) {
        var d=active;
        return d==null || !d.effects?SceneLights.OFF:d.dots.scene.cone(i);
    }
    public static float cloudSeconds() {
        var d=active;
        return d==null || d.show==null ? -1f : (float)d.show.cloudSeconds(d.now.seconds());
    }
    public static float songTime() {
        var d=active;
        return d==null?0:(float)d.now.seconds();
    }
    private final Captions captions=new Captions(false), secondary=new Captions(true);
    private final Transitions transitions=new Transitions();
    public void captions(net.minecraft.client.gui.GuiGraphicsExtractor g) {
        if(!free && (panelOpen(mc) || mc.gui.screen()==null)) {
            double t=now.seconds();
            if(effects) transitions.draw(g,show.transitions(),t);
            float scale=Captions.scale(g,show);
            boolean swap=show.secondaryFirst(visualTrack()) && show.secondaryCaptions(visualTrack())!=null;
            boolean panel=mc.gui.screen() instanceof Panel controls && !controls.compact;
            if(captions.title(g,show,visualTrack(),t,panel)) return;
            double shade=show.captionShade(t);
            if(shade>0) {
                // 双语字幕随面板移到上方，渐变跟随文字，避免固定黑底。
                int h=g.guiHeight();
                for(int i=0;i<40;i++) {
                    int a=(int)(255*shade*Math.min(1,(40-i)/18.));
                    int y=panel?i*h/140:h-(i+1)*h/140;
                    int bottom=panel?(i+1)*h/140:h-i*h/140;
                    if(bottom>y) g.fill(0,y,g.guiWidth(),bottom,(a<<24)|0x071322);
                }
            }
            captions.draw(g,swap?show.secondaryCaptions(visualTrack()):show.captions(),t,panel,scale,effects?visualTrack():"");
            if(!show.alternateCaptions()) secondary.draw(g,swap?show.captions():show.secondaryCaptions(visualTrack()),t,panel,scale,effects?visualTrack():"");
        }
    }
    final Minecraft mc;
    final ClientLevel level;
    public final net.minecraft.world.clock.ClockInstance skyClock;
    public long skyTicks() { return show.skyTicks(now.seconds()); }
    Project project;
    Project.Show show;
    final LiveData live;
    Pcm pcm;
    final Transport clock;
    final Dots dots;
    final DirectorStats stats=new DirectorStats();

    public void particleAdded() {
        if(clock.playing()) stats.added();
    }
    MorphLayer morph;
    final Path folder;
    String[] tracks;
    double[] chapters;
    Frame now=new Frame(0);
    public Project.Pose pose;
    public volatile boolean free;
    Viewpoints viewpoints;
    private net.minecraft.client.CameraType previousCamera;
    private Project.Pose lens;
    private int lensTicks;
    private volatile int teleportId;
    boolean waiting, resume, effects=true;
    int track=-1, count, cooldown;
    Project.Show plannedShow;
    private Project.Preload preload;
    private int plannedDistance;
    private long preloadDeadline;
    private boolean prepared;
    private boolean loaded(Project.Pose p,int ahead) {
        int cx=(int)Math.floor(p.x()/16),cz=(int)Math.floor(p.z()/16);
        for(int x=-1;x<=1;x++) for(int z=-1;z<=ahead;z++)
            if(!level.hasChunk(cx+x,cz+z)) return false;
        return true;
    }
    private boolean preparedTargets() {
        if(prepared) return true;
        for(var target:preload.targets()) {
            if(!loaded(target,1)) {
                if(System.nanoTime()>preloadDeadline) {
                    System.out.println("REM preload timeout, following camera");
                    preload=null;
                    cooldown=0;
                }
                return false;
            }
        }
        prepared=true;
        System.out.println("REM preload ready center="+preload.chunkX()+","+preload.chunkZ());
        return true;
    }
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
            if(free) {
                recordSpectator(true);
                releaseCamera();
                seek(t);
            } else detach(pose);
        } else if(k==KEY_P) effects=!effects;
        else if(k==KEY_M) {
            int next=track+1;
            audio(next);
            // 仅记住手动切换。解码失败导致的静音、导出和测试脚本主动换轨都不写入。
            if(!EXPORTING && (track==next || next==tracks.length))
                TrackPreference.save(preference,track<0 ? null : tracks[track]);
        }
        else if(k==KEY_R) {
            int i=0;
            while(i<RATES.length && RATES[i]<=c.speed()) i++;
            c.speed(RATES[i%RATES.length]);
        } else if(k==KEY_O || k==KEY_L) {
            if(k==KEY_O && t-a>=.05) b=t;
            if(b-a>=.05) c.region(a,b,k==KEY_L?!c.looping():c.looping());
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
                    active.restoreTrack();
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
    final Path preference, spectatorFile;
    private SpectatorPose spectator, savedSpectator, previousFree;
    private int spectatorTicks;
    private SpectatorPose initialSpectator(Minecraft m) {
        var current=SpectatorPose.from(m.player);
        var pre=show.preload();
        if(pre!=null) {
            double dx=current.x()-(pre.chunkX()*16+8), dy=current.y()-64, dz=current.z()-(pre.chunkZ()*16+8);
            if(dx*dx+dy*dy+dz*dz<1) return null;
        }
        return current;
    }
    private void recordSpectator(boolean flush) {
        if(EXPORTING || mc.player==null) return;
        spectator=SpectatorPose.from(mc.player);
        if(flush) {
            spectatorTicks=0;
            if(!spectator.near(savedSpectator)) {
                spectator.save(spectatorFile);
                savedSpectator=spectator;
            }
        }
    }
    // 分镜用眼睛坐标；区块加载锚点和玩家存档用脚底坐标。
    private void detach(Project.Pose eye) {
        // 定时保存当前飞行位置时，不覆盖这次脱离之前的返回点。
        previousFree=free ? SpectatorPose.from(mc.player) : savedSpectator;
        if(!free) previousCamera=mc.options.getCameraType();
        mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
        free=true;
        if(mc.gui.screen() instanceof Panel p && p.compact) mc.gui.setScreen(null);
        lens=eye;
        lensTicks=0;
        spectator=new SpectatorPose(eye.x(),eye.y()-mc.player.getEyeHeight(),eye.z(),eye.yaw(),eye.pitch());
        restoreSpectator(true);
    }
    private void releaseCamera() {
        free=false;
        mc.options.setCameraType(previousCamera);
        lens=null;
    }
    Project.Pose currentView() {
        if(!free) return pose;
        var p=mc.player;
        float fov=freeFov(mc.options.fov().get(),0);
        return new Project.Pose(p.getX(),p.getEyeY(),p.getZ(),p.getYRot(),p.getXRot(),freeRoll(0),fov);
    }
    void inspect(double seconds,Project.Pose view) {
        clock.pause();
        resume=false;
        waiting=false;
        detach(view);
        seek(seconds);
    }
    boolean lastView() {
        var last=free?previousFree:savedSpectator;
        if(last==null) return false;
        if(waiting) return false;
        detach(new Project.Pose(last.x(),last.y()+mc.player.getEyeHeight(),last.z(),last.yaw(),last.pitch(),
                0,mc.options.fov().get()));
        return true;
    }
    // 保持脱离时的构图，开始移动或转头后用十个游戏刻平滑交还视场和横滚。
    private float lensWeight(float partial) {
        float u=lensTicks==0?0:Math.clamp((lensTicks-1+partial)/10,0,1);
        return 1-u*u*(3-2*u);
    }
    public float freeFov(float vanilla,float partial) {
        return lens==null?vanilla:vanilla+(lens.fov()-vanilla)*lensWeight(partial);
    }
    public float freeRoll(float partial) { return lens==null?0:lens.roll()*lensWeight(partial); }
    private void restoreSpectator(boolean whileFree) {
        if(EXPORTING || spectator==null || mc.player==null) return;
        var target=spectator;
        int request=++teleportId;
        mc.player.snapTo(target.x(),target.y(),target.z(),target.yaw(),target.pitch());
        mc.player.setDeltaMovement(net.minecraft.world.phys.Vec3.ZERO);
        var server=mc.getSingleplayerServer();
        if(server==null) return;
        var id=mc.player.getUUID();
        server.execute(()->{
            if(request!=teleportId) return;
            if(whileFree ? (active!=this || !free) : active!=null) return;
            var player=server.getPlayerList().getPlayer(id);
            if(player!=null && player.isSpectator() && player.level()==server.overworld())
                player.teleportTo(server.overworld(),target.x(),target.y(),target.z(),
                    java.util.Set.of(),target.yaw(),target.pitch(),true);
        });
    }
    private void restoreTrack() {
        if(EXPORTING) return;
        int index=TrackPreference.load(preference,tracks);
        audio(index);
        if(index>0 && track<0) audio(0);
    }
    private Director(Minecraft m,Project project) throws Exception {
        mc=m;
        level=m.level;
        skyClock=level.clockManager().getInstance(level.registryAccess().getOrThrow(net.minecraft.world.clock.WorldClocks.OVERWORLD));
        this.project=project;
        var remConfig=m.gameDirectory.toPath().resolve("config/rem");
        preference=remConfig.resolve(project.id()+".track");
        viewpoints=new Viewpoints(remConfig.resolve(project.id()+".views.json"));
        spectatorFile=remConfig.resolve(project.id()+".spectator");
        var defaultRoot=m.gameDirectory.toPath().resolve("rem");
        folder=Path.of(System.getProperty("rem.dataRoot",defaultRoot.toString())).resolve(project.id());
        live=new LiveData(this);
        show=project.load(folder);
        morph=MorphLayer.load(project);
        tracks=AudioSource.available(folder,show.audioTracks());
        chapters=show.chapters();
        clock=new Transport(show.duration(),System::nanoTime);
        dots=new Dots(m);
        pose=show.camera(0);
        if(!EXPORTING) {
            savedSpectator=SpectatorPose.load(spectatorFile);
            spectator=savedSpectator!=null ? savedSpectator : initialSpectator(m);
        }
    }
    String visualTrack() {
        return EXPORTING ? EXPORT_TRACK : (track<0 ? "" : tracks[track]);
    }
    String trackName() {
        if(track<0) return "静音";
        String name=tracks[track];
        if(name.equals("note")) return "音符盒";
        if(name.equals("midi")) return "MIDI 合成";
        var all=show.audioTracks();
        for(int i=0;i<all.length;i++) if(all[i].equals(name)) {
            String label=show.trackName(i);
            return label==null || label.isBlank()?name:label;
        }
        return "原唱";
    }
    void audio(int index) { audio(index,null); }
    void audio(int index,byte[] samples) {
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
                    pcm=samples==null?new Pcm(path):new Pcm(samples);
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
        if(!clock.playing() && !resume && now.seconds()>=show.duration()) stats.reset();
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
        if(keepStageFrames>0) keepStageFrames--;
        if(mc.level!=level) { close(); return; }
        if(mc.isPaused() && clock.playing()) clock.pause();
        now=clock.sample();
        pose=show.camera(now.seconds());
        dots.begin();
        dots.scene.begin(currentView());
        if(effects) show.draw(now,dots,visualTrack());
        if(effects && morph!=null) morph.draw(now,pose,dots);
        count=dots.finish();
        if(clock.playing()) stats.reused(dots.reused());
    }
    private long sampleStart;
    private int serverStart,clientTicks;
    int serverTps=-1,clientTps=-1;

    // 用同一个墙钟窗口统计两端，客户端计游戏 tick，不计渲染帧。
    private void sampleTicks(int serverTicks) {
        long now=System.nanoTime(),elapsed=now-sampleStart;
        if(sampleStart!=0) {
            clientTicks++;
            if(elapsed<1_000_000_000L) return;
            serverTps=(int)Math.round((serverTicks-serverStart)*1e9/elapsed);
            clientTps=(int)Math.round(clientTicks*1e9/elapsed);
        }
        sampleStart=now;
        serverStart=serverTicks;
        clientTicks=0;
    }

    public void tick() {
        var server=mc.getSingleplayerServer();
        if(mc.level!=level || server==null || server.isPublished() || mc.player==null || !mc.player.isSpectator()) {
            close();
            return;
        }
        if(!EXPORTING) {
            // 从聊天、暂停菜单或自由飞行返回时恢复底栏。离线导出不创建交互界面。
            if(!free && mc.gui.screen()==null && mc.gui.overlay()==null) {
                var bar=new Panel(this);
                bar.compact=true;
                mc.gui.setScreen(bar);
            }
            sampleTicks(server.getTickCount());
            live.tick();
        }
        if(free) {
            plannedShow=null;
            if(lens!=null && (lensTicks>0 || !spectator.near(SpectatorPose.from(mc.player)))) {
                if(++lensTicks>10) lens=null;
            }
            if(!EXPORTING) recordSpectator(++spectatorTicks>=20);
            return;
        }
        int distance=mc.options.renderDistance().get();
        if(plannedShow!=show || plannedDistance!=distance) {
            plannedShow=show;
            plannedDistance=distance;
            preload=show.preload();
            if(preload!=null && distance<preload.minDistance()) preload=null;
            if(preload!=null) for(String id:preload.props()) StageProp.get(id);
            prepared=false;
            preloadDeadline=System.nanoTime()+15_000_000_000L;
            cooldown=0;
        }
        var p=pose;
        // 分段起点不同也使用相同的区块中心，避免沿用上一段的玩家位置。
        double tx=EXPORTING ? Math.floor(p.x()/16)*16+8 : p.x();
        double tz=EXPORTING ? Math.floor(p.z()/16)*16+8 : p.z();
        // 相机独立运动。固定加载中心时，升降镜头也不移动旁观玩家。
        double ty=preload==null ? p.y()-1.62 : 64;
        final double px=preload==null ? tx : preload.chunkX()*16+8;
        final double pz=preload==null ? tz : preload.chunkZ()*16+8;
        double dist=mc.player.distanceToSqr(px,ty,pz);
        double follow=preload!=null ? 1 : EXPORTING ? 8*8 : 16*16;
        if((dist>48*48 || preload!=null && !prepared) && !waiting) {
            resume=clock.playing();
            clock.pause();
            waiting=true;
        }
        if(dist>follow && --cooldown<=0) {
            cooldown=10;
            var id=mc.player.getUUID();
            server.execute(()->{
                var player=server.getPlayerList().getPlayer(id);
                if(active==this && !free && player!=null && player.isSpectator() && player.level()==server.overworld())
                    player.teleportTo(px,ty,pz);
            });
        }
        if(waiting && dist<=follow) {
            if(preload!=null ? !preparedTargets() : !loaded(p,2)) return;
            waiting=false;
            if(resume) clock.play();
            resume=false;
        }
    }
    public void close() {
        if(active!=this) return;
        boolean wasFree=free;
        if(wasFree) { recordSpectator(true); releaseCamera(); }
        keepStageFrames=0;
        StageProp.reload(null);
        transitions.close();
        captions.close();
        secondary.close();
        active=null;
        if(!wasFree) restoreSpectator(false);
        dots.clear();
        clock.close();
        if(mc.gui.screen() instanceof Panel) mc.gui.setScreen(null);
    }
}
