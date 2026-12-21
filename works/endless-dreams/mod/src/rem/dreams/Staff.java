package rem.dreams;

import rem.api.Project.Points;
import static rem.api.Project.Sprite.CORE;
import static rem.dreams.Lights.*;
import static java.lang.Math.*;

/** 灯桥的双谱表平铺在 XZ 平面。Z 轴向前，画面从左到右音高递增。 */
final class Staff {
    // 降 D 大调。本段 47、59 按下一组的降 C 记谱。
    private static final int[] DEGREE={0,1,1,2,2,3,4,4,5,5,6,7};
    private static final double STEP=.5, HEIGHT=3.7;
    // STEP 为半个线距，圆点直径取线距的 0.618 倍。
    static final double DOT_RADIUS=STEP*.618;

    // 高音第一线 E4，低音第一线 G2。一个自然音级占半个线距。
    static int step(int pitch,boolean treble) {
        return (pitch/12-1)*7+DEGREE[pitch%12]-(treble?30:18);
    }
    static double x(boolean treble,int step) {
        return .5+(treble?-6.5:6.5)-(step-4)*STEP;
    }
    static void draw(Points fx,double z,double gain) {
        // 远端随透视逐步降低采样密度，保持线条连续。
        for(double dz=-12;dz<192;) {
            double spacing=.1+max(0,dz-20)*.0018;
            double a=.17*gain*window(dz,-12,-4,68,192);
            for(int line=0;line<=8;line+=2) {
                fx.sprite(CORE,x(true,line),HEIGHT,z+dz,.95*spacing,0x84cddc,a);
                fx.sprite(CORE,x(false,line),HEIGHT,z+dz,.95*spacing,0xe7bd8a,a);
            }
            dz+=spacing;
        }
    }
    static void drop(Points fx,int pitch,boolean treble,double z,double age,int color,double gain) {
        if(age>.46) return;
        int step=step(pitch,treble);
        if(age< -1) {
            double preview=window(age,-Dreams.Score.LOOKAHEAD,-10,-1.5,-1);
            fx.sprite(CORE,x(treble,step),HEIGHT,z,DOT_RADIUS,color,.54*gain*preview);
            if(age< -1.5) return;
        }
        double a=gain*window(age,-1.2,-.55,0,.46);
        for(int line=step<0?-2:10;step<0?line>=step:line<=step;line+=step<0?-2:2) {
            for(int i=-7;i<=7;i++) fx.sprite(CORE,x(treble,line),HEIGHT,z+i*.1,.10,color,.32*a);
        }
        Dreams.Score.fall(fx,x(treble,step),HEIGHT,z,age,color,gain,false);
    }
}
