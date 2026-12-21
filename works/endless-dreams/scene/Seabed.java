import java.io.BufferedOutputStream;
import java.io.DataOutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import net.minecraft.world.level.levelgen.XoroshiroRandomSource;
import net.minecraft.world.level.levelgen.synth.PerlinNoise;

/** 离线调用当前游戏版本的原版噪声，在连续的世界坐标上采样。 */
public final class Seabed {
    public static void main(String[] args) throws Exception {
        int width = Integer.parseInt(args[1]), length = Integer.parseInt(args[2]);
        var random = new XoroshiroRandomSource(1911225302L);
        try (var out = new DataOutputStream(new BufferedOutputStream(Files.newOutputStream(Path.of(args[0]))))) {
            for (int i = 3; i < args.length; i++) {
                var noise = new PerlinNoise(random);
                double scale = Double.parseDouble(args[i]);
                for (int z = -128; z < length-128; z++)
                    for (int x = -128; x < width-128; x++)
                        out.writeFloat(noise.get(x/scale, z/scale));
            }
        }
    }
}
