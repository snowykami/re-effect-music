package rem.client;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.*;
import net.minecraft.client.input.*;
import java.util.concurrent.*;
import java.nio.file.*;
import rem.api.Project;

public class Probe implements ClientModInitializer {
    private Minecraft m;
    private void run(Runnable r) throws Exception {
        CompletableFuture.runAsync(r,m).get(10,TimeUnit.SECONDS);
    }
    private void key(int k) {
        m.keyboardHandler.keyPress(m.getWindow().handle(),InputConstants.PRESS,new KeyEvent(k,0,0));
    }
    private boolean bottomBar() {
        return m.gui.screen() instanceof Panel p && p.compact && !m.mouseHandler.isMouseGrabbed();
    }
    private void drag(double target) {
        var panel=(Panel)m.gui.screen();
        var d=Director.active;
        var left=new MouseButtonInfo(InputConstants.MOUSE_BUTTON_LEFT,0);
        double x=10+(panel.width-20)*target/d.show.duration();
        double y=panel.height-(panel.compact?4:31);
        var point=new MouseButtonEvent(x,y-19,left);
        if(!panel.mouseClicked(new MouseButtonEvent(x-12,y,left),false)
           || !panel.mouseDragged(point,12,-19) || d.clock.playing()
           || Math.abs(d.now.seconds()-target)>1e-8 || !panel.mouseReleased(point))
            throw new AssertionError("drag");
        System.out.println("REM drag "+target+" resume "+d.resume);
    }
    public void onInitializeClient() {
        new Thread(()->{
            try {
                m=Minecraft.getInstance();
                while(!m.isGameLoadFinished()) Thread.sleep(200);
                Thread.sleep(2000);
                run(()->{
                    m.options.pauseOnLostFocus=false;
                    org.lwjgl.sdl.SDLVideo.SDL_HideWindow(m.getWindow().handle());
                    m.createWorldOpenFlows().openWorld(System.getProperty("rem.save"),m::stop);
                });
                while(m.player==null) Thread.sleep(250);
                Thread.sleep(4500);
                run(()->key(InputConstants.KEY_I));
                Thread.sleep(2000);
                run(()->{
                    var d=Director.active;
                    if(d==null || d.track!=0 || !(m.gui.screen() instanceof Panel)) throw new AssertionError("I");
                    System.out.println("REM ready "+d.track+" "+d.waiting);
                    if(!d.tracks[0].equals("piano")) throw new AssertionError("piano");
                    boolean full=m.options.fullscreen().get();
                    key(InputConstants.KEY_F);
                    if(m.options.fullscreen().get()==full) throw new AssertionError("fullscreen");
                    key(InputConstants.KEY_F);
                    if(m.options.fullscreen().get()!=full) throw new AssertionError("window");
                    d.seek(9.84);
                });
                Thread.sleep(1800);
                run(()->{
                    var d=Director.active;
                    if(d.waiting || d.count==0) throw new AssertionError("intro chord");
                    var shiftI=new KeyEvent(InputConstants.KEY_I,0,InputConstants.MOD_SHIFT);
                    m.keyboardHandler.keyPress(m.getWindow().handle(),InputConstants.PRESS,shiftI);
                    if(!Director.panelOpen(m) || d.clock.in()!=d.now.seconds()) throw new AssertionError("panel Shift+I");
                    key(InputConstants.KEY_I);
                    if(!bottomBar()) throw new AssertionError("close I");
                    d.clock.region(0,d.show.duration(),false);
                    m.keyboardHandler.keyPress(m.getWindow().handle(),InputConstants.PRESS,shiftI);
                    if(!bottomBar() || d.clock.in()!=d.now.seconds()) throw new AssertionError("hidden Shift+I");
                    key(InputConstants.KEY_I);
                    m.keyboardHandler.keyPress(m.getWindow().handle(),InputConstants.REPEAT,new KeyEvent(InputConstants.KEY_I,0,0));
                    if(!Director.panelOpen(m) || d.clock.in()!=d.now.seconds()) throw new AssertionError("reopen I");
                    d.clock.region(0,d.show.duration(),false);
                    Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                });
                Thread.sleep(650);
                run(()->{
                    var d=Director.active;
                    drag(49.157);
                    key(InputConstants.KEY_M);
                    key(InputConstants.KEY_M);
                    if(d.track!=2 || !d.tracks[d.track].equals("mix") || !d.show.trackName(d.track).equals("原曲＋红石"))
                        throw new AssertionError("mix");
                    System.out.println("REM mix ready");
                });
                Thread.sleep(3000);
                run(()->{
                    var d=Director.active;
                    if(d.waiting || Math.abs(d.pose.z()-16.944735)>.001 || d.count<72)
                        throw new AssertionError("bridge");
                    System.out.println("REM bridge "+d.pose+" dots "+d.count);
                    Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                });
                Thread.sleep(800);
                run(()->{
                    var d=Director.active;
                    d.audio(0);
                    key(InputConstants.KEY_H);
                    if(!((Panel)m.gui.screen()).help) throw new AssertionError("help");
                });
                Thread.sleep(500);
                run(()->Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{}));
                Thread.sleep(900);
                run(()->{
                    key(InputConstants.KEY_H);
                    if(((Panel)m.gui.screen()).help) throw new AssertionError("help close");
                    Director.active.seek(78.598);
                });
                Thread.sleep(3600);
                run(()->{
                    if(Director.active.waiting || Director.active.now.seconds()!=78.598) throw new AssertionError("transition");
                    Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                });
                Thread.sleep(750);
                run(()->{
                    Director.active.seek(139.45);
                });
                Thread.sleep(4500);
                run(()->{
                    var d=Director.active;
                    System.out.println("REM pose "+d.pose+" camera "+m.gameRenderer.mainCamera().position()+" count "+d.count+" wait "+d.waiting);
                    if(d.waiting || d.count==0 || Math.abs(m.gameRenderer.mainCamera().position().y-39)>.01) throw new AssertionError("islands");
                    Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                    key(InputConstants.KEY_SPACE);
                    drag(139.21);
                });
                Thread.sleep(1700);
                run(()->{
                    var d=Director.active;
                    d.toggle();
                    System.out.println("REM played "+d.now.seconds());
                    if(d.now.seconds()<=139.5) throw new AssertionError("clock");
                    d.seek(90.25);
                });
                Thread.sleep(3500);
                run(()->{
                    var d=Director.active;
                    if(d.waiting || d.count==0 || d.now.seconds()!=90.25) throw new AssertionError("river");
                    Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                    System.out.println("REM river "+d.pose+" count "+d.count);
                });
                for(double time:new double[]{112.2,119.96,120.75,121.85,123.1,176.327,176.439,176.79,176.88,176.939,177.05,178.94,214.08}){
                    Thread.sleep(800);
                    run(()->{
                        if(time==176.327) key(InputConstants.KEY_ESCAPE);
                        if(time>=176.327 && time<=178.94) Director.active.seek(time);
                        else {
                            if(time==214.08) key(InputConstants.KEY_I);
                            drag(time);
                        }
                    });
                    Thread.sleep(time>176.327 && time<=178.94 || time>119 && time<124?850:3400);
                    run(()->{
                        var d=Director.active;
                        if(d.waiting || d.clock.playing() || d.count==0) throw new AssertionError("chapter "+time);
                        System.out.println("REM chapter "+time+" dots "+d.count);
                        Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                    });
                }
                Thread.sleep(1200);
                run(()->{
                    var d=Director.active;
                    key(InputConstants.KEY_I);
                    if(!bottomBar()) throw new AssertionError("hide panel");
                    key(InputConstants.KEY_SPACE);
                    m.keyboardHandler.keyPress(m.getWindow().handle(),InputConstants.REPEAT,new KeyEvent(InputConstants.KEY_SPACE,0,0));
                    if(!d.clock.playing()) throw new AssertionError("hidden play");
                    key(InputConstants.KEY_SPACE);
                    key(InputConstants.KEY_P);
                    if(d.clock.playing() || d.effects || !bottomBar()) throw new AssertionError("hidden controls");
                    key(InputConstants.KEY_P);
                    double before=d.now.seconds();
                    key(InputConstants.KEY_RIGHT);
                    if(Math.abs(d.now.seconds()-before-1./60)>1e-6) throw new AssertionError("hidden step");
                    key(InputConstants.KEY_H);
                    if(!(m.gui.screen() instanceof Panel panel) || !panel.help) throw new AssertionError("hidden help");
                    key(InputConstants.KEY_ESCAPE);
                });
                Thread.sleep(650);
                run(()->{
                    key(InputConstants.KEY_R);
                    key(InputConstants.KEY_C);
                    var d=Director.active;
                    var lens=d.currentView();
                    var eye=d.pose;
                    if(Math.abs(eye.y()-lens.y())>.001 || eye.x()!=lens.x() || eye.z()!=lens.z()
                       || Math.abs(eye.fov()-lens.fov())>.001 || eye.roll()!=lens.roll())
                        throw new AssertionError("detach "+eye+" -> "+lens);
                    if(!Director.active.free || Director.active.clock.speed()!=1.25) throw new AssertionError("controls");
                });
                Thread.sleep(600);
                run(()->{
                    var d=Director.active;
                    var eye=d.pose;
                    if(m.gameRenderer.mainCamera().position().distanceToSqr(eye.x(),eye.y(),eye.z())>.0001)
                        throw new AssertionError("spectator drift "+m.gameRenderer.mainCamera().position()+" "+eye);
                    m.getConnection().sendCommand("rem:tp save 测试机位");
                    if(d.viewpoints.get("测试机位")==null) throw new AssertionError("save command");
                    key(InputConstants.KEY_C);
                    key(InputConstants.KEY_1);
                });
                Thread.sleep(4000);
                run(()->{
                    var d=Director.active;
                    if(d.waiting || d.now.seconds()!=0) throw new AssertionError("chapter");
                    d.seek(19.39);
                });
                Thread.sleep(900);
                run(()->Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{}));
                Thread.sleep(700);
                run(()->{
                    var d=Director.active;
                    d.seek(19.5);
                    d.clock.region(19.5,20.1,true);
                });
                Thread.sleep(500);
                run(()->Director.active.toggle());
                Thread.sleep(1250);
                run(()->{
                    var d=Director.active;
                    if(d.now.seconds()<19.5 || d.now.seconds()>=20.1 || !d.clock.playing()) throw new AssertionError("loop");
                    Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                    System.out.println("REM loop "+d.now.seconds());
                });
                Thread.sleep(900);
                var director=Director.active;
                var file=director.folder.resolve("show.json");
                var original=Files.readString(file);
                var score=director.show;
                Files.writeString(file,"{}");
                Thread.sleep(1600);
                run(()->{
                    if(director.show!=score || director.live.error.isEmpty()) throw new AssertionError("rollback");
                });
                Files.writeString(file,original.replace("月下琴台","测试琴台"));
                Files.setLastModifiedTime(director.folder.resolve("piano.pcm"),java.nio.file.attribute.FileTime.fromMillis(System.currentTimeMillis()));
                Thread.sleep(2000);
                long[] before={0};
                var stress=CompletableFuture.supplyAsync(()->new Dots(m),m).get(10,TimeUnit.SECONDS);
                run(()->{
                    var d=Director.active;
                    if(!d.show.chapterName(0).equals("测试琴台") || !d.live.error.isEmpty()
                       || !d.clock.playing() || !d.clock.looping() || d.clock.speed()!=1.25
                       || d.now.seconds()<19.5 || d.now.seconds()>=20.1) throw new AssertionError("reload");
                    before[0]=d.stats.particles();
                    for(int i=0;i<Project.MAX_POINTS+1;i++) stress.dot(0,-100,0,.1,0xffffff,1);
                    if(stress.finish()!=Project.MAX_POINTS) throw new AssertionError("pool");
                });
                Thread.sleep(1300);
                run(()->{
                    int size=Integer.parseInt(m.particleEngine.countParticles().split(" ")[1]);
                    System.out.println("REM stress "+size);
                    if(size<Project.MAX_POINTS) throw new AssertionError("particle group");
                    if(director.stats.particles()-before[0]<Project.MAX_POINTS)
                        throw new AssertionError("accepted particles");
                    stress.begin();
                    stress.finish();
                    stress.begin();
                    for(int i=0;i<100;i++) stress.dot(0,-100,0,.1,0xffffff,1);
                    if(stress.reused()!=100) throw new AssertionError("reactivation");
                    stress.finish();
                    stress.begin();
                    for(int i=0;i<100;i++) stress.dot(0,-100,0,.1,0xffffff,1);
                    if(stress.reused()!=0) throw new AssertionError("continuous redraw");
                    stress.finish();
                    stress.clear();
                    key(InputConstants.KEY_C);
                    if(!Director.active.free) throw new AssertionError("enter free");
                    m.player.snapTo(12.5,88.0,-34.25,135f,-20f);
                    key(InputConstants.KEY_C);
                    if(Director.active.free) throw new AssertionError("leave free");
                    m.player.snapTo(0,120,0,0f,0f);
                    key(InputConstants.KEY_X);
                    if(Director.active!=null) throw new AssertionError("exit");
                    if(Math.abs(m.player.getX()-12.5)>1e-4 || Math.abs(m.player.getY()-88.0)>1e-4
                       || Math.abs(m.player.getZ()+34.25)>1e-4 || Math.abs(m.player.getYRot()-135f)>1e-2f
                       || Math.abs(m.player.getXRot()+20f)>1e-2f)
                        throw new AssertionError("restore spectator on exit");
                    // 手动选过 mix，后续脚本切回钢琴不应覆盖偏好。
                    m.player.snapTo(0,120,0,0f,0f);
                    key(InputConstants.KEY_I);
                    var reopened=Director.active;
                    if(reopened.stats.particles()!=0 || reopened.stats.activations()!=0)
                        throw new AssertionError("particle reset");
                    if(reopened.track!=2 || reopened.clock.speed()!=1 || !reopened.effects || reopened.free)
                        throw new AssertionError("restore track only");
                    reopened.waiting=false;
                    key(InputConstants.KEY_C);
                    if(!reopened.free || Math.abs(m.player.getX()-reopened.pose.x())>.001)
                        throw new AssertionError("detach on reopen");
                });
                Thread.sleep(1350);
                run(()->{
                    var reopened=Director.active;
                    m.getConnection().sendCommand("rem:tp last");
                    if(Math.abs(m.player.getX()-12.5)>1e-4
                       || Math.abs(m.player.getZ()+34.25)>1e-4 || Math.abs(m.player.getYRot()-135f)>1e-2f)
                        throw new AssertionError("restore spectator on reopen");
                    var saved=reopened.viewpoints.get("测试机位");
                    m.getConnection().sendCommand("rem:tp save 测试机位");
                    if(reopened.viewpoints.get("测试机位")!=saved) throw new AssertionError("overwritten");
                    m.getConnection().sendCommand("rem:tp 测试机位");
                    if(saved==null || Math.abs(reopened.now.seconds()-saved.seconds())>.001
                        || Math.abs(m.player.getEyeY()-saved.eye().y())>.001) throw new AssertionError("jump saved");
                    m.getConnection().sendCommand("rem:tp 2");
                    if(!reopened.free || reopened.clock.playing() || reopened.now.seconds()!=reopened.chapters[1])
                        throw new AssertionError("jump chapter");
                    m.getConnection().sendCommand("rem:tp remove 测试机位");
                    if(reopened.viewpoints.get("测试机位")!=null) throw new AssertionError("remove");
                    for(int i=2;i<reopened.tracks.length;i++) key(InputConstants.KEY_M);
                    key(InputConstants.KEY_X);
                    key(InputConstants.KEY_I);
                    if(Director.active.track!=-1) throw new AssertionError("restore mute");
                    key(InputConstants.KEY_X);
                });
                System.out.println("REM passed");
            } catch(Throwable failure) {failure.printStackTrace();}
            finally {m.execute(m::stop);}
        },"REM test").start();
    }
}
