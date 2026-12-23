package rem.client.mixin;

import net.minecraft.client.particle.ParticleGroup;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;
import rem.api.Project;
import rem.client.Director;

/** 导演模式下为演出预留空间，保留原版 4096 的概率过渡区。 */
@Mixin(ParticleGroup.class)
abstract class ParticleGroupMixin {
    // 仅统计成功入队的粒子。池中已有粒子的逐帧更新不会经过这里。
    @Inject(method="add",at=@At("RETURN"))
    private void remAccepted(CallbackInfoReturnable<Boolean> result) {
        var d=Director.active;
        if(d!=null && result.getReturnValueZ()) d.particleAdded();
    }

    @ModifyConstant(method="add",constant=@Constant(intValue=12288),require=1)
    private int remSoft(int value) { return Director.active==null?value:value+Project.MAX_POINTS; }

    @ModifyConstant(method="add",constant=@Constant(intValue=16384),require=2)
    private int remHard(int value) { return Director.active==null?value:value+Project.MAX_POINTS; }
}
