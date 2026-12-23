package rem.cyrene;

import static java.lang.Math.*;

/** 局部横轴沿翼展，纵轴从腹端指向头。麦田、星图和离场蝶群共用同一套采样。 */
final class ButterflyShape {
    private static final double[][] PATH={
        // 前翅的前缘、外缘和后缘。
        {.02,.09,.22,.69,.92,1.14,1.07,.95},
        {1.07,.95,1.01,.59,.96,.32,.74,.16},
        {.74,.16,.56,.03,.25,-.01,.03,-.04},
        // 后翅的波缘与燕尾。
        {.03,-.04,.32,.12,.96,.15,.79,-.32},
        {.79,-.32,.74,-.54,.60,-.47,.62,-.83},
        {.62,-.83,.49,-.58,.46,-.76,.32,-.59},
        {.32,-.59,.15,-.48,.09,-.20,.03,-.04},
        // 翅脉与内侧斑纹。
        {.06,.08,.43,.34,.57,.65,.96,.87},
        {.06,.08,.42,.23,.62,.15,.89,.43},
        {.06,-.08,.45,-.48,.69,-.44,.66,-.13},
        {.66,-.13,.54,.02,.19,-.06,.06,-.08}
    };
    private static final int[] STEPS={32,20,18,22,12,10,14,20,20,20,20};
    static final int SIDE=208, BODY=SIDE*2, COUNT=BODY+37;
    static final double[] X=new double[COUNT], Y=new double[COUNT];
    static {
        for(int side=0;side<2;side++) {
            int i=side*SIDE;
            for(int k=0;k<PATH.length;k++) for(int j=0;j<STEPS[k];j++,i++) {
                double u=j/(double)STEPS[k];
                X[i]=(side==0?-1:1)*curve(PATH[k],0,u);
                Y[i]=curve(PATH[k],1,u);
            }
        }
        for(int j=0;j<37;j++) {
            double u=j<21?j/20.:(j-21)%8/7.;
            X[BODY+j]=j<21?0:(j<29?-1:1)*.18*u*u;
            Y[BODY+j]=j<21?-.48+.83*u:.35+.27*u;
        }
    }
    private static double curve(double[] c,int axis,double u) {
        double v=1-u;
        return v*v*v*c[axis]+3*u*v*v*c[axis+2]+3*u*u*v*c[axis+4]+u*u*u*c[axis+6];
    }
}
