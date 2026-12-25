package rem.client.mixin;

import com.mojang.renderpearl.api.commands.RenderPassDescriptor;
import com.mojang.renderpearl.api.pipeline.CompiledRenderPipeline;
import com.mojang.renderpearl.frontend.FrontendRenderPass;
import java.util.List;
import java.util.Optional;
import org.joml.Vector4fc;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.ModifyVariable;
import rem.client.HdrFormatBridge;

/** 当渲染目标为 16-bit RGBA16_UNORM 主帧缓冲时，自动切换为 RGBA16_UNORM 编译管线。 */
@Mixin(value = FrontendRenderPass.class, remap = false)
abstract class HdrPipelines {
    @Shadow
    @Final
    private List<RenderPassDescriptor.Attachment<Optional<Vector4fc>>> colorAttachments;

    @ModifyVariable(method = "setPipeline", at = @At("HEAD"), argsOnly = true)
    private CompiledRenderPipeline remAdaptHdrPipeline(CompiledRenderPipeline pipeline) {
        return HdrFormatBridge.adapt(pipeline, this.colorAttachments);
    }
}
