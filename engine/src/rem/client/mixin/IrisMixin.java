package rem.client.mixin;

import net.irisshaders.iris.gl.uniform.*;
import net.irisshaders.iris.shaderpack.IdMap;
import net.irisshaders.iris.shaderpack.properties.PackDirectives;
import net.irisshaders.iris.uniforms.FrameUpdateNotifier;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import rem.client.Director;

@Pseudo
@Mixin(targets="net.irisshaders.iris.uniforms.CommonUniforms",remap=false)
abstract class IrisMixin {
    @Inject(method="addNonDynamicUniforms",at=@At("TAIL"))
    private static void remTime(UniformHolder uniforms,IdMap ids,PackDirectives pack,
                                FrameUpdateNotifier frames,CallbackInfo ci) {
        uniforms.uniform1f(UniformUpdateFrequency.PER_FRAME,"remStageSeconds",
            (FloatSupplier)()->Director.EXPORTING && Director.active!=null?Director.songTime():-1f);
        for(int i=0;i<16;i++) {
            final int index=i;
            uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME,"remLight"+i,()->Director.waterLight(index));
        }
        uniforms.uniform1f(UniformUpdateFrequency.PER_FRAME,"remSongSeconds",(FloatSupplier)Director::songTime);
    }
}
