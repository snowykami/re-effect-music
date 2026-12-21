package rem.client.mixin;

import rem.client.Director;

import net.minecraft.client.*;
import net.minecraft.client.input.KeyEvent;
import static com.mojang.blaze3d.platform.InputConstants.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(KeyboardHandler.class)
abstract class InputMixin {
    @Inject(method="keyPress",at=@At("HEAD"),cancellable=true)
    private void remKey(long window,int action,KeyEvent key,CallbackInfo ci) {
        var mc=Minecraft.getInstance();
        if(action!=PRESS && action!=REPEAT || window!=mc.getWindow().handle()
                || Director.EXPORTING || mc.gui.overlay()!=null) return;
        var d=Director.active;
        int k=key.key();
        // 仅在导演模式中接管 Shift+I，聊天、菜单和系统组合键原样传递。
        if(k==KEY_I && (key.modifiers()&15)==MOD_SHIFT
                && d!=null && (mc.gui.screen()==null || Director.panelOpen(mc)) && !isKeyDown(KEY_F3)) {
            if(action==PRESS) d.markIn();
            ci.cancel();
            return;
        }
        if(mc.gui.screen()!=null) {
            // 面板自己处理按下和逐帧。其他界面（包括聊天）完全交给游戏。
            if(d!=null && Director.panelOpen(mc) && action==REPEAT && k!=KEY_LEFT && k!=KEY_RIGHT
                    && d.shortcut(k,true)) ci.cancel();
            return;
        }
        // 保留系统组合键和 F3 调试组合键，松键也始终交还游戏。
        if((key.modifiers()&15)!=0 || isKeyDown(KEY_F3)) return;
        if(k==KEY_I) {
            if(action==PRESS && Director.open(mc)) ci.cancel();
            return;
        }
        if(d==null || mc.player==null) return;
        if(d.free && (k==KEY_SPACE || k>=KEY_1 && k<=KEY_9)) return;
        if(d.shortcut(k,action==REPEAT)) ci.cancel();
    }
}
