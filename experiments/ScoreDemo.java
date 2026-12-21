import java.util.*;

public class ScoreDemo {
    record Tempo(long tick, int microsPerQuarter) {}

    // 仅在导入时换算。分段累计分子，避免每次变速都丢掉小数微秒。
    static final class TempoMap {
        private final int ppq;
        private final long[] ticks, accumulated;
        private final int[] rates;

        TempoMap(int ppq, List<Tempo> changes) {
            if (ppq <= 0) throw new IllegalArgumentException("PPQ 必须为正");
            this.ppq = ppq;
            var sorted = new TreeMap<Long, Integer>();
            sorted.put(0L, 500_000);
            for (var change : changes) {
                if (change.tick < 0 || change.microsPerQuarter <= 0)
                    throw new IllegalArgumentException("无效的速度事件");
                sorted.put(change.tick, change.microsPerQuarter);
            }
            ticks = new long[sorted.size()];
            accumulated = new long[ticks.length];
            rates = new int[ticks.length];
            int i = 0;
            for (var entry : sorted.entrySet()) {
                ticks[i] = entry.getKey();
                rates[i] = entry.getValue();
                if (i > 0) accumulated[i] = numerator(i - 1, ticks[i]);
                i++;
            }
        }

        private long numerator(int i, long tick) {
            return Math.addExact(accumulated[i], Math.multiplyExact(tick - ticks[i], rates[i]));
        }

        long micros(long tick) {
            if (tick < 0) throw new IllegalArgumentException("负 tick");
            int i = Arrays.binarySearch(ticks, tick);
            return numerator(i < 0 ? -i - 2 : i, tick) / ppq;
        }
    }

    record Note(String track, int pitch, int velocity) {}
    record Word(String id, String singer, String text) {}
    record Style(String effect, String color) {}
    record Span<T>(long startUs, long endUs, T value) {
        Span {
            if (endUs <= startUs) throw new IllegalArgumentException("空区间");
        }
        boolean active(long us) { return startUs <= us && us < endUs; }
    }

    // 在全部起止边界建立快照。用于音符和歌词，粒子由这些事件派生。
    static final class Timeline {
        private final long[] times;
        private final List<List<Span<?>>> frames = new ArrayList<>();

        Timeline(List<Span<?>> spans) {
            var edges = new TreeMap<Long, List<Integer>>();
            for (int i = 0; i < spans.size(); i++) {
                var span = spans.get(i);
                edges.computeIfAbsent(span.startUs, k -> new ArrayList<>()).add(i);
                edges.computeIfAbsent(span.endUs, k -> new ArrayList<>()).add(i);
            }
            times = new long[edges.size()];
            var active = new TreeMap<Integer, Span<?>>();
            for (var edge : edges.entrySet()) {
                long time = edge.getKey();
                times[frames.size()] = time;
                for (int i : edge.getValue()) {
                    if (spans.get(i).active(time)) active.put(i, spans.get(i));
                    else active.remove(i);
                }
                frames.add(List.copyOf(active.values()));
            }
        }

        List<Span<?>> at(long us) {
            int i = Arrays.binarySearch(times, us);
            if (i < 0) i = -i - 2;
            return i < 0 ? List.of() : frames.get(i);
        }
    }

    static void check(boolean ok) {
        if (!ok) throw new AssertionError();
    }

    public static void main(String[] args) {
        var tempo = new TempoMap(480, List.of(new Tempo(480, 750_000)));
        check(tempo.micros(480) == 500_000 && tempo.micros(960) == 1_250_000);
        check(new TempoMap(3, List.of(new Tempo(1, 500_000))).micros(3) == 500_000);

        var lead = new Word("line1.w2", "主唱", "光");
        var styles = Map.of(lead.id, new Style("shimmer", "#89DEFF"));
        var events = List.<Span<?>>of(
            new Span<>(tempo.micros(240), tempo.micros(960), new Note("钢琴", 64, 96)),
            new Span<>(0, 500_000, new Word("line1.w1", "主唱", "星")),
            new Span<>(500_000, 1_250_000, lead),
            new Span<>(650_000, 950_000, new Word("bg1.w1", "和声", "啊"))
        );
        var score = new Timeline(events);
        var frame = score.at(800_000);
        check(frame.size() == 3);
        for (long us : new long[]{-1, 0, 249999, 250000, 499999, 500000, 650000,
                                  800000, 950000, 1250000, 800000, 800000}) {
            check(score.at(us).equals(events.stream().filter(e -> e.active(us)).toList()));
        }
        for (var event : frame) {
            System.out.println(event.value);
            if (event.value instanceof Word word && styles.containsKey(word.id))
                System.out.println(styles.get(word.id));
        }
        System.out.println("通过变速、重叠、边界、倒拖与暂停检查");
    }
}
