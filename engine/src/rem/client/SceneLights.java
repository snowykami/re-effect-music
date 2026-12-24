package rem.client;

import org.joml.Vector4f;
import rem.api.Project;

/** 每帧由演出重建。和水面波纹分开选灯，避免密集落音抢占波纹槽位。 */
public final class SceneLights {
    public static final int LIMIT=16;
    static final Vector4f OFF=new Vector4f(0f);
    private final Vector4f[] positions=new Vector4f[LIMIT], colors=new Vector4f[LIMIT];
    private final Vector4f[] cones=new Vector4f[LIMIT];
    private final double[] scores=new double[LIMIT];
    private Project.Pose eye;
    private int count;

    void begin(Project.Pose view) {
        eye=view;
        count=0;
    }
    Vector4f position(int i) { return i<count?positions[i]:OFF; }
    Vector4f color(int i) { return i<count?colors[i]:OFF; }

    Vector4f cone(int i) { return i<count?cones[i]:OFF; }

    void add(double x,double y,double z,int rgb,double gain,double radius,Vector4f cone) {
        if(!(gain>.001 && gain<=Float.MAX_VALUE && radius>0 && radius<=Float.MAX_VALUE)
                || !Float.isFinite((float)x) || !Float.isFinite((float)y) || !Float.isFinite((float)z)
                || (rgb&0xffffff)==0) return;
        double dx=x-eye.x(),dy=y-eye.y(),dz=z-eye.z();
        double score=gain/(1+(dx*dx+dy*dy+dz*dz)/(radius*radius));
        int slot=count;
        if(count==LIMIT) {
            slot=0;
            for(int i=1;i<count;i++) if(scores[i]<scores[slot]) slot=i;
            if(score<=scores[slot]) return;
        } else count++;
        scores[slot]=score;
        cones[slot]=cone;
        positions[slot]=new Vector4f((float)x,(float)y,(float)z,(float)radius);
        colors[slot]=new Vector4f(Dots.linear(rgb>>16),Dots.linear(rgb>>8),Dots.linear(rgb),(float)gain);
    }
}
