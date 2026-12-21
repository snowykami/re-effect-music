package rem;
import net.minecraft.client.Minecraft;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.client.particle.Particle;
import static java.lang.Math.*;
public class Aurora {
 // 琴台前方的两层极光帘，沿水面弯折，粒子亮度随高度衰减。
 public static void draw(Minecraft m, double t) {
  draw(m,t,null);
 }
 public static void draw(Minecraft m, double t, Particle[] particles) {
  if(m.gui.screen() instanceof net.minecraft.client.gui.screens.PauseScreen)m.gui.setScreen(null);
  int index=0;
  for(int layer=0;layer<2;layer++) for(int i=-292;i<=292;i++){
   double x=i*.36,z=84+Math.max(0,m.player.getZ()+12)+layer*24+13*sin(x*.075+t*.16);
   double y=29+layer*9+7*sin(x*.061+t*.24)+3*cos(x*.16+t*.1);
   double h=9+5*cos(x*.17+layer)+3*sin(x*.8);
   for(int j=0;j<13;j++){
    double f=(j+.6*sin(i*342.1+j*871.))/13.,v=(1-f)*(.6+.22*sin(x*1.9)+.18*sin(x*.38));
    var p=particles==null ? null : particles[index];
    if(p!=null){
     p.setPos(x+f*4,y+f*h,z);
     index++;
     continue;
    }
    p=m.particleEngine.createParticle(ParticleTypes.END_ROD,x+f*4,y+f*h,z,0,0,0);
    if(particles!=null)particles[index++]=p;
    if(p!=null){
     p.setParticleSpeed(0,0,0);
     p.setLifetime(particles==null?36:7200);
     ((net.minecraft.client.particle.SingleQuadParticle)p).setColor((float)(v*(layer==0?.12:.46)),(float)(v*(layer==0?.94:.46)),(float)v);
     p.scale((float)(3.6-1.9*f));
    }
   }
  }
 }
}
