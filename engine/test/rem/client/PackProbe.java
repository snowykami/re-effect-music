package rem.client;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.*;
import net.minecraft.client.input.*;
import java.nio.file.Files;
import java.util.concurrent.*;

public class PackProbe implements ClientModInitializer {
    private Minecraft m;
    private void run(Runnable r) throws Exception {
        CompletableFuture.runAsync(r,m).get(20,TimeUnit.SECONDS);
    }
    private void key(int k) {
        m.keyboardHandler.keyPress(m.getWindow().handle(),InputConstants.PRESS,new KeyEvent(k,0,0));
    }
    private void drag(double target) {
        var panel=(Panel)m.gui.screen();
        var d=Director.active;
        var left=new MouseButtonInfo(InputConstants.MOUSE_BUTTON_LEFT,0);
        double x=10+(panel.width-20)*target/d.show.duration();
        double y=panel.height-31;
        var point=new MouseButtonEvent(x,y-19,left);
        if(!panel.mouseClicked(new MouseButtonEvent(x-12,y,left),false)
           || !panel.mouseDragged(point,12,-19) || d.clock.playing()
           || Math.abs(d.now.seconds()-target)>1e-8 || !panel.mouseReleased(point))
            throw new AssertionError("drag");
        System.out.println("REM drag "+target+" resume "+d.resume);
    }
    public void onInitializeClient() {
        Thread.ofPlatform().daemon().start(()->{
            m=Minecraft.getInstance();
            try {
                while(!m.isGameLoadFinished()) Thread.sleep(200);
                Thread.sleep(2200);
                run(()->m.createWorldOpenFlows().openWorld(System.getProperty("rem.save"),m::stop));
                while(m.player==null) Thread.sleep(250);
                Thread.sleep(4500);
                run(()->key(InputConstants.KEY_I));
                Thread.sleep(1200);
                var d=Director.active;
                run(()->drag(19.3));
                Thread.sleep(2400);
                run(()->key(InputConstants.KEY_SPACE));
                for(int i=0;i<d.tracks.length;i++) {
                    Thread.sleep(1500);
                    int index=i;
                    run(()->{
                        System.out.println("REM audio "+d.trackName()+" "+d.now.seconds());
                        if(d.track!=index || !d.warning.isEmpty() || d.now.seconds()<=19.3)
                            throw new AssertionError(d.warning);
                        key(InputConstants.KEY_M);
                    });
                }
                run(()->{key(InputConstants.KEY_R); key(InputConstants.KEY_SPACE); key(InputConstants.KEY_M);});
                for(double t:new double[]{19.39,29.4,49.157,63.218,90.25,112.2,139.45,146.5,176.44,214.08,239.81}) {
                    run(()->d.seek(t));
                    Thread.sleep(3000);
                    run(()->{
                        if(d.waiting) throw new AssertionError("seek "+t);
                        Screenshot.grab(m.gameDirectory,m.gameRenderer.mainRenderTarget(),message->{});
                    });
                }
                if(!java.util.Arrays.asList(d.tracks).contains("original")) {
                    run(()->key(InputConstants.KEY_X));
                    try(var sample=PackProbe.class.getResourceAsStream("/assets/rem_engine/sounds/pluck60.ogg")) {
                        Files.copy(sample,d.folder.resolve("original.ogg"));
                    }
                    Thread.sleep(500);
                    run(()->key(InputConstants.KEY_I));
                    Thread.sleep(1500);
                    run(()->{
                        var reopened=Director.active;
                        int original=java.util.Arrays.asList(reopened.tracks).indexOf("original");
                        if(original<0) throw new AssertionError("missing original");
                        reopened.audio(original);
                        if(reopened.pcm==null) throw new AssertionError("OGG");
                        key(InputConstants.KEY_SPACE);
                    });
                }
                Thread.sleep(1000);
                System.out.println("REM pack passed");
            } catch(Throwable e) { e.printStackTrace(); }
            finally { m.execute(m::stop); }
        });
    }
}
