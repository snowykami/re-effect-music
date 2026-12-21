package rem.client.mixin;

import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.Director;

/** 持久树叶仍会随机飘花。逐帧导出时只停用布景樱叶的环境粒子。 */
@Mixin(LeavesBlock.class)
abstract class LeavesMixin {
    @Inject(method="animateTick",at=@At("HEAD"),cancellable=true)
    private void remPetals(BlockState state,Level level,BlockPos pos,RandomSource random,CallbackInfo ci) {
        if(Director.EXPORTING && Director.active!=null && state.is(Blocks.CHERRY_LEAVES) && state.getValue(LeavesBlock.PERSISTENT))
            ci.cancel();
    }
}
