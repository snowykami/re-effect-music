package rem.client.mixin;

import rem.client.Director;

import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
abstract class LifecycleMixin {
    @Inject(method="tick",at=@At("HEAD"))
    private void remTick(CallbackInfo ci) {
        var live=Director.active;
        if(live!=null) live.tick();
    }
    @Inject(method="stop",at=@At("HEAD"))
    private void remStop(CallbackInfo ci) {
        if(Director.active!=null) Director.active.close();
    }
}
