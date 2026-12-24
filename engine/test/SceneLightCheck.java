package rem.client;

import org.joml.Vector4f;
import rem.api.Project;

/** 检查选灯预算、聚光参数同步替换和跨帧清空。 */
public final class SceneLightCheck {
    public static void main(String[] args) {
        var lamps=new SceneLights();
        var eye=new Project.Pose(0,0,0,0,0,0,60);
        lamps.begin(eye);
        var cone=new Vector4f(0,-1,0,.8f);
        for(int i=0;i<SceneLights.LIMIT;i++)
            lamps.add(i+1,0,0,0xffffff,1,2,cone);
        lamps.add(0,0,0,0xff0000,1,2,SceneLights.OFF);
        int last=SceneLights.LIMIT-1;
        if(lamps.position(last).x!=0 || lamps.cone(last).w!=0 || lamps.color(last).y!=0
                || lamps.color(last).x!=1 || lamps.cone(0).w!=.8f) throw new AssertionError("替换远灯时参数错位");
        lamps.begin(eye);
        lamps.add(0,0,0,0xffffff,1,0,cone);
        lamps.add(Double.NaN,0,0,0xffffff,1,2,cone);
        for(int i=0;i<SceneLights.LIMIT;i++)
            if(lamps.position(i).w!=0 || lamps.color(i).w!=0 || lamps.cone(i).w!=0)
                throw new AssertionError("错误光源或上一帧残留");
    }
}
