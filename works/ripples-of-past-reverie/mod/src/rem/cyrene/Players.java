package rem.cyrene;

import rem.api.Project.Models;
import rem.api.Project.Points;
import static java.lang.Math.*;

/** 草坡上的三位伙伴。局部时间以四分音符计，位置可直接跳转。 */
final class Players {
    private static final double BEAT=.888889;
    private static final String[] COAT={"cyan_concrete","pink_concrete","yellow_concrete"};
    private static final String[] HAIR={"dark_oak_planks","spruce_planks","brown_terracotta"};
    private static final int[] LIGHT={0x85eeff,0xffabc8,0xffdc78};

    private record Runner(double x,double z,double step) {}

    private static double local(double t){
        if(t>=7.111 && t<26.667) return max(0,t/BEAT-8);
        if(t>=50.667 && t<64.889) return max(0,t/BEAT-57);
        return -1;
    }

    private static Runner runner(int i,double b,boolean reprise){
        // 副歌的两次弱起和第一颗伴奏分别起跑。
        double age=max(0,b-(i==2?1:i*.25));
        double u=min(1,age/(reprise?16:21));
        double x=-110+(i-1)*(2.25+.86*cos(PI*u*4))+.9*sin(6*u+i);
        return new Runner(x,-133+43*u-abs(i-1)*.75,age*PI*2);
    }

    static void models(Models m,double t){
        double b=local(t);
        if(b<0) return;
        boolean reprise=t>40;
        for(int i=0;i<3;i++){
            Runner r=runner(i,b,reprise);
            double x=r.x, z=r.z;
            double y=10+.115*pow(sin(r.step),2);
            // 面朝跑道，帽缘、白背带及围巾在跟拍中可见。
            m.block(COAT[i],x-.32,y+1.39,z-.18,.64,.72,.36,0);
            m.block("smooth_sandstone",x-.34,y+1.98,z-.32,.68,.62,.64,0);
            m.block(HAIR[i],x-.35,y+2,z-.35,.7,.52,.32,0);
            m.block(COAT[i],x-.4,y+2.09,z-.4,.8,.15,.8,0);
            m.block(COAT[i],x-.32,y+2.23,z-.31,.64,.14,.62,0);
            m.block("white_wool",x-.34,y+1.44,z-.235,.68,.12,.47,0);
            m.block("white_wool",x-.16,y+1.38,z-.78,.19,.07,.56,-.32+.15*sin(r.step));
            for(int side:new int[]{-1,1}){
                double swing=.73*side*sin(r.step);
                m.block("blue_terracotta",x+side*.16-.13,y+.74,z-.16,.26,.74,.3,swing);
                m.block(COAT[i],x+side*.43-.11,y+1.34,z-.1,.22,.63,.22,-swing);
                m.block("white_wool",x+side*.2-.043,y+1.33,z-.2,.086,.46,.025,0);
            }
        }
    }

    static void draw(Points p,double t){
        double b=local(t);
        if(b<0) return;
        boolean reprise=t>40;
        double pass=reprise?6:12;
        Runner left=runner(0,b,reprise), right=runner(2,b,reprise);
        // 球在两个伙伴之间来回抛接，首次经过球场时落地反弹。
        double phase=b/pass;
        double u=phase-floor(phase);
        double w=.5-.5*cos(PI*phase);
        double x=left.x+(right.x-left.x)*w;
        double z=left.z+(right.z-left.z)*w;
        double y=11.37+8*u*(1-u);
        if(!reprise && b>=12){
            double v=(b-12)/4;
            x=right.x+(right.x+110)*-min(v,1)+max(0,v-1)*7;
            z=right.z+max(0,v-1)*14;
            y=v<=1 ? 11.37+8*v*(1-v)-1.06*v : 10.31+11*(v-1)*(3.1-v);
        }
        p.dot(x,y,z,.34,0xffac45,1);
        for(int j=0;j<40;j++){
            double a=j*PI/20+b*PI;
            p.dot(x+.32*cos(a),y+.32*sin(a),z,.034,0xffedb2,.9);
        }
        double kx=-110+3.8*sin(.58*b), ky=16+.78*sin(1.35*b), kz=z+4;
        double hold=Math.clamp((b-pass+.4)/.8,0,1);
        for(int j=0;j<=80;j++){
            double f=j/80.;
            double sx=left.x+(right.x-left.x)*hold;
            p.dot(sx+(kx-sx)*f,11.4+(ky-11.4)*f-1.5*f*(1-f),
                  left.z+(kz-left.z)*f,.022,0xffefd3,.77);
        }
        for(int side:new int[]{-1,1}){
            for(int j=0;j<=32;j++){
                double f=j/32.;
                double width=side*(f<.4?2.5*f:(1-f)/.6);
                p.dot(kx+width,ky+1-2.6*f,kz,.069,LIGHT[side+1],1);
                p.dot(kx,ky+1-2.6*f,kz,.04,0xfff8dd,.78);
            }
        }
        for(int j=0;j<38;j++)
            p.dot(kx+.33*sin(j*.19)*sin(.22*j-b*PI),ky-1.6-.054*j,kz-.04*j,.055,LIGHT[1],.92);
        for(int i=0;i<3;i++){
            for(int j=0;j<85 && b>=j*.018;j++){
                Runner r=runner(i,b-j*.018,reprise);
                double h=reprise && i!=2 ? 1.4*Math.clamp((b-10.5)*2,0,1) : 0;
                p.dot(r.x,10.08+h+.08*abs(sin(r.step)),r.z,.049,LIGHT[i],.92*(1-j/85.));
            }
        }
    }
}
