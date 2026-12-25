package rem.client.mixin;

import com.mojang.blaze3d.pipeline.PipelineCache;
import com.mojang.renderpearl.api.pipeline.CompiledRenderPipeline;
import com.mojang.renderpearl.api.pipeline.RenderPipeline;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import rem.client.HdrFormatBridge;

/** 记录 CompiledRenderPipeline 与其源 RenderPipeline 描述的映射，供 16-bit HDR 主缓冲按需派生管线。 */
@Mixin(PipelineCache.class)
abstract class HdrColorState {
    @Inject(method = "insert", at = @At("HEAD"))
    private void remRecordInsert(RenderPipeline rp, CompiledRenderPipeline cp, CallbackInfo ci) {
        HdrFormatBridge.record(rp, cp);
    }

    @Inject(method = "get", at = @At("RETURN"))
    private void remRecordGet(RenderPipeline rp, CallbackInfoReturnable<CompiledRenderPipeline> cir) {
        HdrFormatBridge.record(rp, cir.getReturnValue());
    }
}
