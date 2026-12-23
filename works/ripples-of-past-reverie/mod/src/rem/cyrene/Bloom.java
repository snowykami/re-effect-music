package rem.cyrene;

import rem.api.Project;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 海湾。种子落在苔岛，三片花瓣沿原来的轮廓分出双翼。 */
final class Bloom {
    private static final double SEED=98.888901, FLOWER=100.666679, WICK=Candle.LIGHT;
    private static final double[] FLIGHTS={101.555568,101.844457,102.111124};
    private static final double X=118, BASE=1.06, Z=99.5;
    private static final int GOLD=0xffdb86, JADE=0x89ffe4;

    static void draw(Project.Points p,double t) {
        if(t<98.222234 || t>=WICK) return;
        double age=t-SEED;
        if(age<.3) {
            for(int j=0;j<56;j++) {
                double u=(age-j*.004)*1.5;
                if(u< -1 || u>0) continue;
                double y=BASE-10.94*u*(2+u);
                p.dot(X,y,Z,.108,GOLD,(1-j/56.)*smooth((1+u)*6));
            }
        }
        if(age<0) return;
        double fade=1-smooth((t-FLIGHTS[0])/.89);
        double growth=smooth(age/(FLOWER-SEED));
        if(fade>0) {
            p.sprite(Sprite.STAR,X,BASE,Z,.94,GOLD,fade*exp(-age*2));
            for(int j=0;j<144;j++) {
                double u=j/144.;
                if(u>growth) break;
                p.dot(X+.32*sin(u*2*PI),BASE+7.7*u,Z,.058,JADE,fade*.74);
            }
            for(int side:new int[]{-1,1}) {
                double root=side<0?.25:.44;
                double length=1.46*smooth((growth-root)*3);
                if(length<=0) continue;
                for(int j=0;j<88;j++) {
                    double a=2*PI*j/88,u=(1-cos(a))*.5;
                    p.dot(X+.32*sin(root*2*PI)+side*length*u,
                        BASE+7.7*root+length*(u+.22*sin(a)),Z+.21*u,.047,JADE,fade*length*.45);
                }
            }
            p.sprite(Sprite.STAR,X,BASE+7.7*growth,Z,.38+.35*exp(-abs(t-FLOWER)*6),GOLD,fade);
        }
        if(t<FLOWER) return;
        for(int k=0;k<8;k++) {
            double open=smooth((t-FLOWER-(k%2)*.31)/.76);
            double angle=k*PI/4;
            int bird=k==7?0:k==0?1:k==1?2:-1;
            double flight=bird<0?0:max(0,t-FLIGHTS[bird]);
            double spread=smooth(flight/.46);
            double alpha=fade+(1-fade)*spread;
            if(bird>0) alpha*=smooth((WICK-t)/.43);
            if(alpha<=0 || open<=0) continue;
            // 起飞先向外展翅，末段滑翔，领鸟仍准时抵达烛火。
            double progress=bird<0?0:flight/(WICK-FLIGHTS[bird]);
            double u=1-pow(1-progress,2);
            double arc=sin(PI*u);
            double dx=bird==0?Candle.X-X:bird==1?-7:2.1;
            double dy=bird==0?Candle.Y-BASE-7.7:bird==1?.55:.17;
            double cx=X+dx*u-arc*.94, cy=BASE+7.7+dy*u+arc*1.13, cz=Z+u*(Candle.Z-Z);
            // 沿弧线切向转身。过最高点时短暂滑翔，领鸟在星火处收翼。
            double yaw=atan2(dx-.94*PI*cos(PI*u),Candle.Z-Z);
            double pitch=atan2(dy+1.13*PI*cos(PI*u),hypot(dx-.94*PI*cos(PI*u),Candle.Z-Z));
            double size=bird==0?1.09-.93*smooth((u-.81)/.19):.83;
            int tint=k%2==0?0xff99c3:0xffcca4;
            Swallow model=spread>0?new Swallow(p,cx,cy,cz,yaw,pitch,size,arc,flight,spread,alpha,tint):null;
            for(int j=0;j<144;j++) {
                // 外缘保持连续，内层较稀的花脉沿弧面向前隆起，展开后变成飞羽。
                boolean vein=j>=96;
                double a=vein?(j-96)*2*PI/48:j*2*PI/96,v=(1-cos(a))*.5;
                double r=.12+2.01*open*v*(vein?.84:1),w=(vein?.21:.51)*open*sin(a);
                double x=r*sin(angle)+w*cos(angle);
                double y=r*cos(angle)-w*sin(angle);
                double z=open*(.48*v-(vein?.61:.42)*sin(PI*v));
                double opacity=alpha*open*(vein?.37:.68+.12*spread);
                if(model==null) p.dot(cx+x,cy+y,cz+z,vein?.043:.055,vein?0xffecc4:tint,opacity);
                else model.petal(a,vein,x,y,z,opacity);
            }
            if(model!=null) model.details();
        }
    }
}
