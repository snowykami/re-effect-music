package rem.client.mixin;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRenderDispatcher;
import net.minecraft.world.entity.Entity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import rem.client.Director;

/** 导演机位拉远时，留在原处的旁观玩家头部不能入镜。 */
@Mixin(EntityRenderDispatcher.class)
abstract class DirectorPlayerMixin {
    @Inject(method="shouldRender",at=@At("HEAD"),cancellable=true)
    private void remHideOperator(Entity entity,Frustum frustum,double x,double y,double z,float tick,
                                 CallbackInfoReturnable<Boolean> ci) {
        var d=Director.active;
        if(d!=null && !d.free && entity==Minecraft.getInstance().player && entity.isSpectator())
            ci.setReturnValue(false);
    }
}
