package rem.client;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

/** 作品之间独立，按音轨标识恢复，缺失的音轨保留偏好并暂用第一轨。 */
final class TrackPreference {
    static int load(Path file,String[] tracks) {
        try {
            if(!Files.isRegularFile(file)) return 0;
            String value=Files.readString(file).strip();
            if(value.equals("mute")) return -1;
            if(value.startsWith("track="))
                return Math.max(0,Arrays.asList(tracks).indexOf(value.substring(6)));
        } catch(IOException e) {
            System.err.println("REM 读取音轨偏好失败："+e);
        }
        return 0;
    }

    static void save(Path file,String track) {
        try {
            Files.createDirectories(file.getParent());
            Files.writeString(file,track==null ? "mute" : "track="+track);
        } catch(IOException e) {
            System.err.println("REM 保存音轨偏好失败："+e);
        }
    }
}
