package rem.export;

import net.minecraft.client.renderer.texture.SpriteContents;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.Export;

/** 首次定位在 CPU 上补齐贴图状态，只上传目标刻。 */
@Mixin(SpriteContents.AnimationState.class)
abstract class StageSprite {
    @Shadow private int frame;
    @Shadow private int subFrame;
    @Shadow private boolean isDirty;
    @Shadow public abstract void tick();
    @Unique private boolean remSeeking;

    @Inject(method="tick",at=@At("HEAD"),cancellable=true)
    private void remSeek(CallbackInfo ci) {
        if(remSeeking || Export.seekTicks<0) return;
        remSeeking=true;
        try {
            frame=subFrame=0;
            for(int i=0;i<Export.seekTicks;i++) tick();
            isDirty=true;
        } finally {
            remSeeking=false;
        }
        ci.cancel();
    }
}
