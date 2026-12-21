package rem.client.mixin;

import net.minecraft.client.ClientClockManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import rem.client.Director;

/** 只覆盖导演实例的主世界读数，服务器和游戏刻照常推进。 */
@Mixin(ClientClockManager.ClientClockInstance.class)
abstract class SkyClockMixin {
    @Inject(method="totalTicks",at=@At("HEAD"),cancellable=true)
    private void remSky(CallbackInfoReturnable<Long> ci) {
        var d=Director.active;
        if(d==null || d.skyClock!=(Object)this) return;
        long ticks=d.skyTicks();
        if(ticks>=0) ci.setReturnValue(ticks);
    }
}
