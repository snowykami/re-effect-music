package rem.cyrene;

import java.util.ArrayList;
import rem.api.Frame;
import rem.api.Morph;
import rem.api.Project;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 只在载入时按分镜选取海湾中的字面，演出时按绝对时间在这些固定位置间迁飞。 */
final class WordArt {
    // 以画幅高度为单位，沿水面缓缓换侧，幼苗和花茎右边留出读字空间。
    private static final double[] OFFSET={-.025,.076,.078,.09,.105,.135,.035,.057,.038};
    private static final double[] DROP={.24,.195,.212,.245,.235,.23,.19,.235,.236};
    private final double[] flights;
    private record Site(double time,double x,double y,double z,double unit,double density) {}
    private final Site[] sites;
    private final Morph morph;
    private final double begin,end;

    WordArt(Cyrene.Score score,Cyrene.Word[] words) {
        sites=new Site[words.length];
        flights=new double[words.length];
        begin=words[0].start()-.14;
        end=min(110.85,words[words.length-1].end()+.85);
        int count=0;
        for(var word:words) count=max(count,word.points().length);
        var keys=new ArrayList<Morph.Key>();
        for(int i=0;i<words.length;i++) {
            var word=words[i];
            var pose=score.camera((word.start()+word.end())*.5);
            double depth=(i==1 || i==2)?8.3:9.6, height=2*depth*tan(toRadians(pose.fov())*.5);
            double x=pose.x()-depth*tan(toRadians(pose.yaw()))-height*OFFSET[i];
            double y=max(1.52,pose.y()-depth*tan(toRadians(pose.pitch()))-DROP[i]*height);
            double time=i==0?begin:word.start()+.38;
            sites[i]=new Site(time,x,y,pose.z()+depth,height/540.*(i==0?1.18:1),(double)word.points().length/count);
            if(i>0) {
                Site a=sites[i-1];
                double distance=hypot(hypot(x-a.x,y-a.y),pose.z()+depth-a.z);
                // 镜头推进时纵深跨度更大，按距离提前起飞，短词也留出稳定读字时间。
                flights[i]=min(time-words[i-1].start()-1.1,min(1.16,.78+.075*distance));
                keys.add(new Morph.Key(time-flights[i],keys.getLast().points()));
            }
            // 等距重采样保留每个笔画，重复的点按密度减光，停留期间两个关键帧完全相同。
            var points=new double[count][2];
            for(int j=0;j<count;j++) {
                var xy=word.points()[j*word.points().length/count];
                points[j][0]=.5+xy[0]/540;
                points[j][1]=.5-xy[1]/540;
            }
            keys.add(new Morph.Key(time,points));
        }
        keys.add(new Morph.Key(end,keys.getLast().points()));
        morph=new Morph(keys,.14,.024);
    }

    void draw(Project.Points p,Frame frame) {
        double t=frame.seconds();
        if(t<=begin || t>=end) return;
        int k=0;
        while(k+1<sites.length && t>=sites[k+1].time) k++;
        Site a=sites[k],b=sites[min(k+1,sites.length-1)];
        double u=a==b?0:smooth(1+(t-b.time)/flights[k+1]), flight=4*u*(1-u);
        double unit=a.unit+(b.unit-a.unit)*u;
        double fade=smooth((t-begin)/.33)*smooth((end-t)/.52);
        double alpha=fade*(a.density+(b.density-a.density)*u);
        morph.draw(frame,(id,x,y,z)->{
            // 飞行中分散成高低不同的短弧，翅振只作用于中段，收笔后不漂移。
            double phase=id*2.399963, wing=phase+u*PI*2;
            double travel=u+flight*.062*sin(phase);
            double px=a.x+(b.x-a.x)*travel-unit*540*x+flight*(.095*cos(phase)+.022*sin(wing));
            double py=a.y+(b.y-a.y)*travel+unit*540*y+flight*(.26+.14*sin(phase*3)+.028*cos(wing));
            double pz=a.z+(b.z-a.z)*travel-unit*540*z+.14*flight*cos(phase*5);
            double light=alpha*(1-.44*flight);
            p.sprite(Sprite.CORE,px,py,pz+.025,unit*2.35,0x100d21,.67*light*(1-flight));
            p.sprite(Sprite.CORE,px,py,pz,unit*1.1,id%5==0?0xffce80:0xffebc9,.83*light);
            if(flight>0 && id%11==0) {
                p.sprite(Sprite.STAR,px,py,pz,unit*4.5,0xffdc90,flight*fade*.68);
                // 用当前弧线的切向给领飞的小光点留短尾，不依赖上一帧。
                for(int j=1;j<=4;j++) {
                    double lag=j*.014*flight;
                    p.sprite(Sprite.CORE,px-lag*(b.x-a.x),py-lag*(b.y-a.y+1.04*(1-2*u)),
                            pz-lag*(b.z-a.z),unit*(1.6-.18*j),0xffdb95,flight*fade*(.59-.11*j));
                }
            }
        });
    }
}
