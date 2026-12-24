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
    @Unique private static final int remFps = Integer.getInteger("rem.fps", 60);
    @Unique private static int remFrame() {
        return Math.round(Director.songTime() * remFps);
    }

    @Inject(method="addNonDynamicUniforms",at=@At("TAIL"))
    private static void remTime(UniformHolder uniforms,IdMap ids,PackDirectives pack,
                                FrameUpdateNotifier frames,CallbackInfo ci) {
        uniforms.uniform1f(UniformUpdateFrequency.PER_FRAME,"remStageSeconds",
            (FloatSupplier)()->Director.EXPORTING && Director.active!=null?Director.songTime():-1f);
        if(Director.EXPORTING) {
            var update=UniformUpdateFrequency.PER_FRAME;
            uniforms.uniform1i(update,"remFrameIndex",IrisMixin::remFrame);
            uniforms.uniform1f(update,"remFrameDuration",(FloatSupplier)()->1f/remFps);
            uniforms.uniform1f(update,"remPhase2",(FloatSupplier)()->remFrame()%2);
            uniforms.uniform1f(update,"remPhase8",(FloatSupplier)()->remFrame()%8);
        }
        for(int i=0;i<rem.client.SceneLights.LIMIT;i++) {
            final int index=i;
            uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME,"remCone"+i,()->Director.sceneCone(index));
            uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME,"remLamp"+i,()->Director.sceneLight(index,false));
            uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME,"remTint"+i,()->Director.sceneLight(index,true));
        }
        for(int i=0;i<16;i++) {
            final int index=i;
            uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME,"remLight"+i,()->Director.waterLight(index));
            uniforms.uniform4f(UniformUpdateFrequency.PER_FRAME,"remLightColor"+i,()->Director.waterLightColor(index));
        }
        uniforms.uniform1f(UniformUpdateFrequency.PER_FRAME,"remCloudSeconds",(FloatSupplier)Director::cloudSeconds);
        uniforms.uniform1f(UniformUpdateFrequency.PER_FRAME,"remSongSeconds",(FloatSupplier)Director::songTime);
    }
}
