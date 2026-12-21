package rem.client.mixin;

import net.minecraft.client.gui.Hud;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.DeltaTracker;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.Director;

@Mixin(Hud.class)
abstract class CaptionMixin {
    @Inject(method="extractRenderState",at=@At("TAIL"))
    private void remLyrics(GuiGraphicsExtractor g,DeltaTracker delta,CallbackInfo ci) {
        var d=Director.active;
        if(d!=null) d.captions(g);
    }
}
