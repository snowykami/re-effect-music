package rem.client;

import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;

/** 在真实客户端跨过每个切点，区分定位等待与播放中断。 */
public final class CutProbe implements ClientModInitializer {
    private Minecraft mc;
    private void run(Runnable action) throws Exception {
        CompletableFuture.runAsync(action,mc).get(15,TimeUnit.SECONDS);
    }
    private int waits;
    private boolean finished;
    private double last,maxGap;
    private long start;
    public void onInitializeClient() {
        Thread.ofPlatform().daemon().start(()->{
            mc=Minecraft.getInstance();
            try {
                while(!mc.isGameLoadFinished()) Thread.sleep(200);
                Thread.sleep(2200);
                run(()->{
                    mc.options.renderDistance().set(16);
                    mc.options.pauseOnLostFocus=false;
                    org.lwjgl.sdl.SDLVideo.SDL_HideWindow(mc.getWindow().handle());
                    mc.createWorldOpenFlows().openWorld(System.getProperty("rem.save"),mc::stop);
                });
                while(mc.player==null) Thread.sleep(200);
                Thread.sleep(3000);
                run(()->{
                    Director.open(mc);
                    Director.active.audio(-1);
                });
                var d=Director.active;
                if(d.show.transitions()==null || d.show.transitions().length==0)
                    throw new AssertionError("no cuts");
                int interrupted=0;
                for(var cue:d.show.transitions()) {
                    // 片尾淡出不换场，也没有切点后一秒的播放区间。
                    if(cue.cut()>=d.show.duration()) continue;
                    run(()->{
                        d.clock.pause();
                        d.seek(cue.cut()-1);
                        d.toggle();
                        waits=0;
                        finished=false;
                        last=maxGap=0;
                        start=0;
                    });
                    long timeout=System.nanoTime()+30_000_000_000L;
                    do {
                        Thread.sleep(5);
                        run(()->{
                            if(start==0 && !d.waiting) start=System.nanoTime();
                            if(start==0) return;
                            if(d.waiting) waits++;
                            double t=d.now.seconds();
                            if(last>0) maxGap=Math.max(maxGap,t-last);
                            last=t;
                            finished=t>=cue.cut()+1;
                        });
                        if(System.nanoTime()>timeout) throw new AssertionError("timeout "+cue.cut());
                    } while(!finished);
                    if(waits>0) interrupted++;
                    System.out.printf("REM cut %.3f waiting=%d elapsed=%.3f maxStep=%.3f%n",
                        cue.cut(),waits,(System.nanoTime()-start)*1e-9,maxGap);
                }
                if(interrupted!=0) throw new AssertionError("interrupted cuts "+interrupted);
                run(()->{
                    mc.getConnection().sendCommand("rem:tp 中控室");
                    if(!d.free || d.waiting || d.clock.playing() || Math.abs(d.now.seconds()-88.2)>.001)
                        throw new AssertionError("inspect control room");
                });
                Thread.sleep(1200);
                run(()->{
                    var eye=d.show.camera(88.2);
                    if(mc.gameRenderer.mainCamera().position().distanceToSqr(eye.x(),eye.y(),eye.z())>.0001)
                        throw new AssertionError("preload anchor overwrote free camera");
                    mc.getConnection().sendCommand("rem:tp 麦田");
                });
                Thread.sleep(1200);
                run(()->{
                    var eye=d.show.camera(59);
                    if(mc.gameRenderer.mainCamera().position().distanceToSqr(eye.x(),eye.y(),eye.z())>.0001)
                        throw new AssertionError("field jump");
                    d.shortcut(com.mojang.blaze3d.platform.InputConstants.KEY_C,false);
                    if(d.free || d.now.seconds()!=59) throw new AssertionError("return director");
                });
                System.out.println("REM passed");
            } catch(Throwable e) {
                e.printStackTrace();
            } finally {
                mc.execute(mc::stop);
            }
        });
    }
}
