package rem.client;

import java.util.Locale;

/** 每轮播放分别统计 REM 槽位启用和 MC 实际入队。 */
final class DirectorStats {
    private long particles, activations;
    private String label;

    void added() {
        particles++;
        activations++;
        label=null;
    }

    void reused(int count) {
        if(count>0) {
            activations+=count;
            label=null;
        }
    }

    void reset() {
        particles=0;
        activations=0;
        label=null;
    }

    long particles() { return particles; }
    long activations() { return activations; }

    String label() {
        if(label==null) label=String.format(Locale.ROOT,"累计粒子 %,d   ·   MC 新增 %,d",activations,particles);
        return label;
    }
}
