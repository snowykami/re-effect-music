package rem.client.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.state.level.LevelRenderState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.*;

@Mixin(LevelRenderer.class)
abstract class ModelMixin {
    @Inject(method="submitEntities",at=@At("TAIL"))
    private void remModels(PoseStack stack,LevelRenderState state,SubmitNodeCollector nodes,CallbackInfo ci) {
        var live=Director.active;
        if(live!=null) live.models(new StageModels(stack,nodes,state.cameraRenderState.pos));
    }
}
