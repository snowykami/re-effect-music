package rem.client.mixin;

import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.LevelLoadingScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.multiplayer.LevelLoadTracker;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.api.Project;
import rem.client.LoadingStage;

@Mixin(LevelLoadingScreen.class)
abstract class LevelLoadingMixin extends Screen {
    @Shadow private LevelLoadTracker loadTracker;
    @Shadow private LevelLoadingScreen.Reason reason;
    @Unique private LoadingStage remStage;
    @Unique private boolean remChecked;

    protected LevelLoadingMixin(Component title) { super(title); }

    // 在原版旁白之后接管绘制，保留 tick、就绪判断及关闭回调。
    @Inject(method="extractRenderState",at=@At(value="FIELD",ordinal=0,
        target="Lnet/minecraft/client/gui/screens/LevelLoadingScreen;width:I"),cancellable=true)
    private void remDraw(GuiGraphicsExtractor g,int x,int y,float delta,CallbackInfo ci) {
        if(reason!=LevelLoadingScreen.Reason.OTHER) return;
        if(!remChecked) {
            var server=Minecraft.getInstance().getSingleplayerServer();
            if(server==null) return;
            remChecked=true;
            var name=server.getWorldData().getLevelName();
            for(var project:FabricLoader.getInstance().getEntrypoints("rem:project",Project.class)) {
                if(project.worldName().equals(name)) {
                    remStage=LoadingStage.open();
                    break;
                }
            }
        }
        if(remStage!=null) {
            remStage.draw(g,loadTracker.serverProgress());
            ci.cancel();
        }
    }

    @Override public void removed() {
        if(remStage!=null) remStage.close();
        remStage=null;
        remChecked=false;
        super.removed();
    }
}
