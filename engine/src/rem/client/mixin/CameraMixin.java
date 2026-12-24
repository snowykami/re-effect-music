package rem.client.mixin;

import rem.client.Director;

import net.minecraft.client.Camera;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(Camera.class)
abstract class CameraMixin {
    @Shadow protected abstract void setPosition(double x,double y,double z);
    @Shadow protected abstract void setRotation(float yaw,float pitch);
    @Shadow @Final private Quaternionf rotation;
    @Shadow @Final private Vector3f left;
    @Shadow @Final private Vector3f up;
    @Shadow private boolean detached;

    @Inject(method="alignWithEntity",at=@At("TAIL"))
    private void remCamera(float partial,CallbackInfo ci) {
        var live=Director.active;
        if(live==null) return;
        live.frame();
        if(live.free) {
            float roll=live.freeRoll(partial);
            if(roll!=0) remRoll(roll);
            return;
        }
        var p=live.pose;
        detached=true;
        setPosition(p.x(),p.y(),p.z());
        setRotation(p.yaw(),p.pitch());
        remRoll(p.roll());
    }
    @Unique private void remRoll(float roll) {
        rotation.rotateZ((float)Math.toRadians(roll));
        rotation.transform(-1,0,0,left);
        rotation.transform(0,1,0,up);
    }
    @Inject(method="calculateFov",at=@At("RETURN"),cancellable=true)
    private void remFov(float partial,CallbackInfoReturnable<Float> ci) {
        var live=Director.active;
        if(live!=null) ci.setReturnValue(live.free?live.freeFov(ci.getReturnValue(),partial):live.pose.fov());
    }
}
