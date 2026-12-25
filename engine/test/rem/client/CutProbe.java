package rem.client;

import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.input.*;
import static com.mojang.blaze3d.platform.InputConstants.*;

/** 在真实客户端跨过每个切点，区分定位等待与播放中断。 */
public final class CutProbe implements ClientModInitializer {
    private Minecraft mc;
    private void run(Runnable action) throws Exception {
        CompletableFuture.runAsync(action,mc).get(15,TimeUnit.SECONDS);
    }
    private void key(int k) {
        mc.keyboardHandler.keyPress(mc.getWindow().handle(),PRESS,new KeyEvent(k,0,0));
    }
    private void checkBar(Director d) {
        if(!(mc.gui.screen() instanceof Panel panel) || !panel.compact || mc.mouseHandler.isMouseGrabbed())
            throw new AssertionError("导演底栏或鼠标状态异常");
        var left=new MouseButtonInfo(MOUSE_BUTTON_LEFT,0);
        double x=10+(panel.width-20)*59.861/d.show.duration();
        var hit=new MouseButtonEvent(x,panel.height-1,left);
        var start=new MouseButtonEvent(x-10,panel.height-4,left);
        if(panel.mouseClicked(new MouseButtonEvent(x,panel.height-31,left),false)
            || !panel.mouseClicked(start,false) || !panel.mouseDragged(hit,10,3)
            || !panel.mouseReleased(hit) || Math.abs(d.now.seconds()-59.861)>.001 || d.resume)
            throw new AssertionError("底栏拖动定位失败");
    }
    private void checkReload(Director d) throws Exception {
        String out=System.getProperty("rem.outDir");
        if(out==null || !java.nio.file.Path.of(out).toRealPath().equals(mc.gameDirectory.toPath().resolve("reload").toRealPath()))
            throw new AssertionError("缺少独立测试目录");
        long initialDeadline=System.nanoTime()+15_000_000_000L;
        boolean[] ready={false};
        do {
            Thread.sleep(100);
            run(()->ready[0]=d.project.getClass().getClassLoader() instanceof ProjectLoader && !d.waiting);
        } while(!ready[0] && System.nanoTime()<initialDeadline);
        if(!ready[0]) throw new AssertionError("初次作品加载超时");
        final rem.api.Project[] before={null};
        final double[] position={0};
        run(()->{ d.clock.pause(); before[0]=d.project; position[0]=d.clock.sample().seconds(); });
        var jar=d.live.jar;
        var temp=java.nio.file.Files.createTempFile(jar.getParent(),"reload-test-",".jar.part");
        try {
            java.nio.file.Files.copy(jar,temp,java.nio.file.StandardCopyOption.REPLACE_EXISTING);
            java.nio.file.Files.move(temp,jar,java.nio.file.StandardCopyOption.ATOMIC_MOVE,
                java.nio.file.StandardCopyOption.REPLACE_EXISTING);
        } finally { java.nio.file.Files.deleteIfExists(temp); }
        long deadline=System.nanoTime()+10_000_000_000L;
        boolean[] changed={false};
        do {
            Thread.sleep(100);
            run(()->changed[0]=d.project!=before[0]);
        } while(!changed[0] && System.nanoTime()<deadline);
        run(()->{
            if(!changed[0] || d.project.getClass()==before[0].getClass() || d.clock.playing()
                || Math.abs(d.clock.sample().seconds()-position[0])>.001 || !d.live.error.isEmpty())
                throw new AssertionError("作品热重载或暂停位置保持失败");
            System.out.println("REM 实机作品 JAR 热重载验证通过");
        });
    }
    private void checkAssets(Director d) throws Exception {
        var game=mc.gameDirectory.toPath();
        var hot=game.resolve("reload");
        String pack=Boolean.getBoolean("rem.stageShader")?"REM-Stage.zip":"REM-Midnight.zip";
        java.nio.file.Files.copy(game.resolve("shaderpacks").resolve(pack),hot.resolve(pack));
        java.nio.file.Files.createDirectories(d.preference.getParent());
        java.nio.file.Files.writeString(d.preference,"mute");
        java.nio.file.Files.writeString(d.viewpoints.file,"""
            {"测试":{"seconds":1,"eye":{"x":1,"y":10,"z":2,"yaw":0,"pitch":0,"roll":0,"fov":70}}}
            """);
        java.nio.file.Files.setLastModifiedTime(hot.resolve("rem-engine.jar"),
            java.nio.file.attribute.FileTime.fromMillis(System.currentTimeMillis()+1000));
        var patch=game.resolve("blocks.json");
        java.nio.file.Files.writeString(patch,"""
            [{"x":32,"y":200,"z":48,"before":"minecraft:air","after":"minecraft:gold_block"},
             {"x":33,"y":200,"z":48,"before":"minecraft:stone","after":"minecraft:gold_block"}]
            """);
        long deadline=System.nanoTime()+30_000_000_000L;
        while(java.nio.file.Files.exists(patch) && System.nanoTime()<deadline) Thread.sleep(100);
        var server=mc.getSingleplayerServer();
        CompletableFuture.runAsync(()->{
            var world=server.overworld();
            if(!world.getBlockState(new net.minecraft.core.BlockPos(32,200,48)).is(net.minecraft.world.level.block.Blocks.GOLD_BLOCK)
                || !world.getBlockState(new net.minecraft.core.BlockPos(33,200,48)).isAir())
                throw new AssertionError("地图增量或冲突保护失败");
        },server).get(10,TimeUnit.SECONDS);
        boolean[] ready={false};
        do {
            Thread.sleep(100);
            run(()->ready[0]=d.viewpoints.get("测试")!=null && d.track==-1);
        } while(!ready[0] && System.nanoTime()<deadline);
        if(!ready[0]) throw new AssertionError("机位更新失败");
        System.out.println("REM 地图增量验证通过");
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
                checkReload(d);
                checkAssets(d);
                if(d.show.transitions()==null || d.show.transitions().length==0)
                    throw new AssertionError("no cuts");
                run(()->{
                    d.clock.pause();
                    d.resume=false;
                    key(KEY_I);
                    checkBar(d);
                    key(KEY_I);
                    if(!(mc.gui.screen() instanceof Panel panel) || panel.compact)
                        throw new AssertionError("展开面板失败");
                    key(KEY_ESCAPE);
                    checkBar(d);
                });
                Thread.sleep(3500);
                run(()->Screenshot.grab(mc.gameDirectory,mc.gameRenderer.mainRenderTarget(),message->{}));
                run(()->{
                    var bar=(Panel)mc.gui.screen();
                    d.toggle();
                    var click=new MouseButtonEvent(bar.width*.5,bar.height-3,
                            new MouseButtonInfo(MOUSE_BUTTON_LEFT,0));
                    if(!bar.mouseClicked(click,false) || !bar.mouseReleased(click) || !d.resume
                            || Math.abs(d.now.seconds()-d.show.duration()*.5)>.001)
                        throw new AssertionError("播放中点击底栏后未恢复");
                    d.toggle();
                });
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
                Thread.sleep(600);
                run(()->checkBar(d));
                System.out.println("REM passed");
            } catch(Throwable e) {
                e.printStackTrace();
            } finally {
                mc.execute(mc::stop);
            }
        });
    }
}
