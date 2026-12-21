package rem.export;

import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
abstract class RenderHook {
    @Inject(method="renderFrame",at=@At("RETURN"))
    private void remExport(boolean tick,CallbackInfo ci) {
        rem.client.Export.frame();
    }
}
