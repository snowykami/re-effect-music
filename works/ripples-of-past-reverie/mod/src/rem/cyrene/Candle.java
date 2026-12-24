package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;
import static rem.cyrene.Cyrene.Score.smooth;

/** 领鸟衔来星火。两束光在下方托起它，从同一点画出心形。 */
final class Candle {
    static final double X=115.5, Y=6.6, Z=103.5;
    static final double LIGHT=104.888902;
    private static final double OPEN=106.66668, END=111.111;
    private static final int GOLD=0xffcb72;

    static void draw(Points p,double t) {
        if(t<LIGHT || t>=END) return;
        double age=t-LIGHT, draw=smooth((t-OPEN)/1.06);
        double lift=smooth(age/1.6);
        double fade=smooth((END-t)/1.1);
        double y=Y+1.16*lift+.14*draw;
        double flame=1-.68*draw;
        double size=(.55+.36*lift+.08*cos(age*2*PI/Stage.BEAT))*flame;
        p.sprite(Sprite.HALO,X,y,Z,1.25*size,GOLD,.36*fade);
        p.sprite(Sprite.STAR,X,y,Z,size,0xffebad,fade);
        p.pointLight(X,y,Z,GOLD,.85*size*fade,12);
        p.waterLight(X,y,Z,GOLD,.55*fade);
        // 星芒从鸟喙的接触点舒展成四角星，中心给后续心形留白。
        for(int i=0;i<176;i++) {
            double a=i*PI/88, r=1.16*size*smooth(age/.48);
            p.dot(X+r*pow(cos(a),3),y+1.32*r*pow(sin(a),3),Z,.045,GOLD,fade*.69*flame);
        }
        for(int side=-1;side<=1;side+=2) {
            int color=side>0?Stage.ICE:Stage.PINK;
            for(int i=0;i<=124;i++) {
                double u=i/124.;
                double cup=smooth((age-.68*u)/.65)*fade;
                double x=X+side*(.12+3.17*u);
                double h=Y-.62+1.35*u*u+.16*sin(PI*u);
                double z=Z-.82*sin(PI*u);
                for(int j=0;j<3;j++)
                    p.dot(x,h-j*.13*sin(PI*u),z+.09*j,.047-j*.007,color,
                          cup*(.8-.22*j)*(1-u*u));
            }
            if(draw<=0) continue;
            // 笔尖沿两边从下向上收拢，闭合后从心尖开始化为上升的光尘。
            double scale=2.18+.065*sin((t-OPEN)*2*PI/Stage.BEAT)*draw;
            for(int i=0;i<=180;i++) {
                double u=i/180.;
                if(u>draw) break;
                double a=PI*(1-u), s=sin(a);
                double x=scale*s*s*s;
                double h=scale*(13*cos(a)-5*cos(2*a)-2*cos(3*a)-cos(4*a))/16;
                double fly=smooth((t-109.4-.82*u-.25*sin(i*7.3))/.94);
                double px=X+side*(x+fly*.86*sin(i*3.81));
                double py=Y-.62+scale*17/16+h+fly*(2.1+sin(i));
                double pz=Z+.42*s+fly*2;
                double alpha=fade*(1-fly);
                int rose=Constellations.tint(color,0xffa0c6,smooth(u*2));
                p.dot(px,py,pz,.063,rose,alpha);
                if(i%9==0) p.sprite(Sprite.HALO,px,py,pz,.25,rose,alpha*.31);
                if(i==(int)(180*draw) && draw<1)
                    p.sprite(Sprite.STAR,px,py,pz,.31,0xffedce,alpha*(1-smooth((draw-.95)*20)));
            }
        }
    }
}
