package rem.cyrene;

import rem.api.Project.Models;

/** 水湾四重奏。面朝 -Z，按左右声部重建每个动作。 */
final class Band {
    private static final String GOLD="gold_block", IVORY="smooth_quartz", DARK="black_concrete";
    private static final String[] COATS={"cyan_concrete","red_terracotta","purple_concrete","blue_terracotta"};
    private static final String[] HAIR={"dark_oak_planks","black_terracotta","waxed_cut_copper","spruce_planks"};
    private static final double[] Z={0,-1,1,0};

    static void models(Models m,double t,double[][] notes) {
        if(t<26.666 || t>=31.112) return;
        double[] pulse=new double[4], accent=new double[4];
        for(var n:notes) {
            double age=t-n[0];
            if(age<-.12 || age>.4) continue;
            // 预备动作短，击中瞬间最大，回程稍慢。
            double u=age<0?-age/.12:age/.4;
            double power=(1-u*u*(3-2*u))*Math.min(1,n[2]/85.);
            int i=n[3]==1 ? (n[1]<55?2:0) : (n[1]<79?1:3);
            if(power>pulse[i]) {
                pulse[i]=power;
                accent[i]=power*((Math.round(n[0]*4.5)&1)==0?1:-1);
            }
        }
        for(int i=0;i<4;i++) {
            double x=121.5-4*i, z=Z[i], p=pulse[i];
            player(m,x,z,i,p,accent[i],t);
            switch(i) {
                case 0 -> {
                    // 将样品琴弦的拨动峰值对准本段伴奏。
                    m.prop("rem_cyrene:harp",x+.43,5,z-.97,0,162,0,1.04,.222+.04*p);
                    m.luminous("sea_lantern",x-.25,5.18,z-1.16,1.34,.045,.04,0,p);
                }
                case 1 -> lyre(m,x,z-.98,p);
                case 2 -> drums(m,x,z-1.18,p,accent[i]);
                case 3 -> pipes(m,x,z,p);
            }
        }
    }

    private static final String SKIN="white_terracotta";

    // 头的所有小方块围绕同一个颈部枢轴俯仰。
    private record Head(Models m,double x,double y,double z,double a) {
        void part(String b,double dx,double dy,double dz,double w,double h,double d) {
            double far=dz+d;
            m.block(b,x+dx,y+dy*Math.cos(a)-far*Math.sin(a),
                    z+far*Math.cos(a)+dy*Math.sin(a)-d,w,h,d,a);
        }
    }

    private static void player(Models m,double x,double z,int i,double p,double accent,double t) {
        String coat=COATS[i],hair=HAIR[i];
        double phase=t*Math.PI/.888889+i*1.43;
        double sway=.062*Math.sin(phase)+.04*accent;
        double y=7.4-.075*p+.025*Math.cos(phase*2)-(i==2?.18:0);
        double cx=x+sway, cz=z-.07*p;
        for(int side=-1;side<=1;side+=2) {
            double foot=x+(.26+i*.015)*side, fz=z+side*(i%2==0?.19:-.15);
            m.block(DARK,foot-.18,5.28,fz-.34,.36,.28,.61,0);
            m.block("brown_terracotta",foot-.17,5.48,fz-.2,.34,.24,.43,0);
            m.block(GOLD,foot-.18,5.5,fz-.21,.36,.05,.45,0);
            m.block(IVORY,foot-.15,6.18,fz-.18,.30,.74,.36,0);
            double handX=x+side*.53, wrist=6.86, handZ=z-.93;
            switch(i) {
                case 0 -> {
                    handX=x+.36+side*.31+.12*accent;
                    wrist=6.56+.21*side+.19*p;
                    handZ=z-.89+.09*side;
                }
                case 1 -> {
                    if(side>0) {
                        handX=x+.23-.30*p;
                        handZ=z-1.05;
                        wrist=6.92+.16*accent;
                    } else wrist=6.7;
                }
                case 2 -> wrist=drumWrist(p,side*accent);
                case 3 -> {
                    double u=.54+.14*side+.045*p;
                    handX=x+side*(.06+.75*u);
                    handZ=z-.6-.88*u;
                    wrist=7.7-.88*u;
                }
            }
            double elbow=cx+side*(.57+.065*p), ey=y-.55+.06*side;
            m.block(coat,elbow-.155,y-.05,cz-.28,.31,.62,.45,0);
            m.block(GOLD,elbow-.165,y-.14,cz-.29,.33,.06,.47,0);
            // 以前臂的关节连线分段，手掌始终停在实际弦、管和鼓槌上。
            for(int k=0;k<6;k++) {
                double u=k/6.;
                m.block(k==5?GOLD:IVORY,elbow+(handX-elbow)*u-.109,ey+(wrist-ey)*u,
                        cz-.2+(handZ-cz+.2)*u-.135,.218,.21,.27,0);
            }
            m.block(SKIN,handX-.12,wrist,handZ-.12,.24,.23,.24,0);
        }
        m.block(coat,cx-.43,y,cz-.25,.86,y-6,.5,0);
        m.block(coat,cx-.48,6.23,cz-.29,.96,i==0?.66:.34,.58,0);
        m.block(GOLD,cx-.46,6.31,cz-.28,.92,.09,.56,0);
        m.block(IVORY,cx-.3,y-.02,cz-.28,.6,.15,.1,0);
        for(int j=0;j<3;j++) {
            m.block(GOLD,cx-.04,y-.31-.22*j,cz-.30,.08,.075,.05,0);
            for(int side=-1;side<=1;side+=2)
                m.block(IVORY,cx+side*(.32-j*.08)-.06,y-.12-j*.09,cz-.31,.12,.13,.05,0);
        }
        m.block("red_wool",cx-.105,y-.16,cz-.36,.21,.22,.09,0);
        m.block(SKIN,cx-.2,y+.14,cz-.19,.4,.22,.38,0);
        Head h=new Head(m,cx+sway*.45,y+.055,cz-.04,
                        i==3?-.02:-.085-.12*p+.04*Math.sin(phase));
        h.part(SKIN,-.46,.94,-.46,.92,.94,.92);
        h.part(hair,-.505,1.05,-.49,1.01,.29,.99);
        h.part(hair,-.505,.84,.27,1.01,i==0?1.52:.92,.24);
        for(int j=0;j<3;j++)
            h.part(hair,-.46+j*.15,.8,-.50,.15,.17-j*.045,.06);
        for(int side=-1;side<=1;side+=2) {
            h.part(hair,side*.45-.07,.85,-.4,.14,i==0?.84:.53,.72);
            h.part(DARK,side*.194-.065,.51,-.48,.13,.095,.035);
            h.part(IVORY,side*.194-.053,.5,-.49,.032,.028,.02);
            h.part("pink_terracotta",side*.31-.055,.34,-.47,.11,.04,.02);
        }
        if(i!=3) h.part("brown_terracotta",-.068,.22,-.47,.136,.026,.02);
        if(i==0) {
            h.part(IVORY,.32,.91,-.52,.23,.22,.17);
            h.part(GOLD,.38,.86,-.54,.11,.11,.07);
        } else if(i==1) {
            h.part(coat,-.53,1.02,-.53,1.06,.105,1.06);
            h.part(GOLD,-.125,1.07,-.55,.25,.21,.08);
        } else if(i==2) {
            h.part(hair,-.33,1.14,-.33,.66,.16,.67);
            h.part(coat,-.21,1.23,-.17,.42,.12,.4);
        } else {
            h.part(coat,-.54,1.05,-.55,1.08,.14,1.1);
            h.part(coat,-.5,1.21,-.42,1,.18,.88);
            h.part(GOLD,.25,1.17,-.51,.15,.15,.16);
        }
    }

    private static double drumWrist(double p,double side) {
        return 7.05-.29*p-.09*side;
    }

    private static void lyre(Models m,double x,double z,double p) {
        m.block("acacia_planks",x-.56,6.61,z-.12,1.12,.34,.25,0);
        m.block(GOLD,x-.68,7.35,z-.07,1.36,.1,.14,0);
        for(int i=-1;i<=1;i+=2)
            m.block(GOLD,x+i*.53-.07,7.46,z-.09,.14,.97,.18,0);
        for(int j=-3;j<=3;j++)
            m.luminous(IVORY,x+j*.12+.025*p,7.26,z-.015,.028,.68,.03,0,p);
    }

    private static void drums(Models m,double x,double z,double p,double accent) {
        for(int i=-4;i<=4;i++) {
            double h=Math.sqrt(21-i*i)*.15;
            m.block("red_terracotta",x+i*.15-.075,5.7+h,z-.4,.15,h*2,.8,0);
            m.block(IVORY,x+i*.15-.075,5.7+h-.07,z-.42,.15,h*2-.14,.04,0);
        }
        m.luminous(GOLD,x-.16,5.86,z-.46,.32,.32,.06,0,p);
        for(int s:new int[]{-1,1}) {
            double xx=x+s*.55;
            m.block("red_terracotta",xx-.35,6.48,z-.3,.7,.49,.6,0);
            m.block(IVORY,xx-.36,6.53,z-.32,.72,.08,.64,0);
            double wrist=drumWrist(p,s*accent);
            double swing=.72-.93*p-.22*s*accent;
            m.block("birch_planks",xx-.04,wrist-.08,z-.47,.08,.08,.72,swing);
            xx=x+s*1.17;
            m.block("iron_block",xx-.04,6.94,z-.04,.08,1.94,.08,0);
            m.block(GOLD,xx-.42,6.99,z-.38,.84,.06,.76,.09*s*p);
            m.block(GOLD,xx-.12,7.05,z-.12,.24,.07,.24,0);
        }
    }

    private static void pipes(Models m,double x,double z,double p) {
        for(int s:new int[]{-1,1}) {
            for(int i=0;i<14;i++) {
                double u=i/13.;
                m.block(i%5==0?GOLD:"dark_oak_planks",x+s*(.06+u*.75)-.06,
                        7.6-u*.88,z-.67-u*.88,.12,.16,.16,0);
            }
            m.luminous("sea_lantern",x+s*.81-.095,6.72,z-1.62,.19,.17,.16,0,p);
        }
    }
}
