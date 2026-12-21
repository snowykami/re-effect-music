package rem.client;

import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.Minecraft;

/** 仅供独立预览启动器使用，发布的两个模组不会自动进入存档。 */
public final class Boot implements ClientModInitializer {
    public void onInitializeClient() {
        Thread.ofPlatform().daemon().name("REM preview").start(()->{
            var mc=Minecraft.getInstance();
            try {
                while(!mc.isGameLoadFinished()) Thread.sleep(250);
                Thread.sleep(2200);
                mc.execute(()->{
                    // 首次启动的图形预设会覆盖 options.txt，应用后再设置新实例的视距。
                    var view=Integer.getInteger("rem.initialView");
                    if(view!=null) mc.options.renderDistance().set(view);
                    mc.createWorldOpenFlows().openWorld(System.getProperty("rem.save"),mc::stop);
                });
                while(mc.player==null) Thread.sleep(250);
                Thread.sleep(3000);
                mc.execute(()->{
                    if(Director.open(mc) && Director.active!=null) {
                        double start=Double.parseDouble(System.getProperty("rem.start","0"));
                        if(start>0) Director.active.seek(start);
                        System.out.println("REM preview ready at "+Director.active.now.seconds());
                    }
                });
            } catch(InterruptedException e) {
                Thread.currentThread().interrupt();
            }
        });
    }
}
