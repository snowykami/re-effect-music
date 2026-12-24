package rem.client;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Locale;
import net.minecraft.world.entity.player.Player;

/** 按作品记住旁观者在自由机位的位置与朝向，避免被导演加载锚点覆盖。 */
record SpectatorPose(double x,double y,double z,float yaw,float pitch) {
    static SpectatorPose from(Player player) {
        return new SpectatorPose(player.getX(),player.getY(),player.getZ(),player.getYRot(),player.getXRot());
    }

    boolean near(SpectatorPose other) {
        if(other==null) return false;
        double dx=x-other.x, dy=y-other.y, dz=z-other.z;
        return dx*dx+dy*dy+dz*dz<1e-6
            && Math.abs(yaw-other.yaw)<1e-3f && Math.abs(pitch-other.pitch)<1e-3f;
    }

    static SpectatorPose load(Path file) {
        try {
            if(!Files.isRegularFile(file)) return null;
            String[] parts=Files.readString(file).strip().split("\\s+");
            if(parts.length!=5) return null;
            double x=Double.parseDouble(parts[0]);
            double y=Double.parseDouble(parts[1]);
            double z=Double.parseDouble(parts[2]);
            float yaw=Float.parseFloat(parts[3]);
            float pitch=Float.parseFloat(parts[4]);
            if(Double.isFinite(x+y+z) && Float.isFinite(yaw+pitch))
                return new SpectatorPose(x,y,z,yaw,pitch);
        } catch(IOException | NumberFormatException e) {
            System.err.println("REM 读取旁观位置失败："+e);
        }
        return null;
    }

    void save(Path file) {
        try {
            Files.createDirectories(file.getParent());
            Path temp=file.resolveSibling(file.getFileName()+".tmp");
            Files.writeString(temp,String.format(Locale.ROOT,"%.6f %.6f %.6f %.4f %.4f%n",x,y,z,yaw,pitch));
            Files.move(temp,file,StandardCopyOption.REPLACE_EXISTING);
        } catch(IOException e) {
            System.err.println("REM 保存旁观位置失败："+e);
        }
    }
}
