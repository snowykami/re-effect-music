package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/**
 * 昔涟世界中央镜面水域的高精细度粒子圣诞树与 "Merry Christmas" 英文花体艺术字（v2）。
 * 位于开阔镜面水域 (12, 0, 48)，面向北侧 (-Z)，与原有演出各机位互不干扰。
 */
final class ChristmasTree {
    static final double CX = 12.0;
    static final double BASE_Y = 3.4;
    static final double CZ = 48.0;

    private static final double TREE_BOTTOM = BASE_Y + 1.8; // 5.2
    private static final double TREE_HEIGHT = 18.6;         // 顶针至 23.8
    private static final double TREE_RADIUS = 6.7;
    private static final double STAR_Y = TREE_BOTTOM + TREE_HEIGHT + 1.08; // 24.88

    // 避免与 ParticleCheck 专检色号重叠的圣诞调色板
    private static final int PINE_DEEP   = 0x0a4221;
    private static final int PINE_MID    = 0x146d36;
    private static final int PINE_BRIGHT = 0x28ad56;
    private static final int FROST_TIP   = 0xdcf6ff;

    private static final int GOLD_RICH   = 0xffce45;
    private static final int GOLD_LIGHT  = 0xfff3be;
    private static final int GOLD_WARM   = 0xffaa2b;
    private static final int RUBY        = 0xff2947;
    private static final int RUBY_LIGHT  = 0xff758c;
    private static final int SAPPHIRE    = 0x339eff;
    private static final int AMETHYST    = 0xc461ff;
    private static final int CYRENE_ROSE = 0xff78b8;
    private static final int SNOW_WHITE  = 0xf5fbff;
    private static final int ICE_CRYSTAL = 0xaeeeff;
    private static final int TRUNK_DARK  = 0x633419;
    private static final int TRUNK_LIGHT = 0x91532d;
    private static final int TEXT_SHADOW = 0x060916;

    private static final int[] BAUBLE_COLORS = {
        RUBY, GOLD_RICH, SAPPHIRE, CYRENE_ROSE, AMETHYST
    };

    static void draw(Points p, double t) {
        drawLights(p, t);
        drawPedestalAndTrunk(p, t);
        drawGifts(p, t);
        drawFoliage(p, t);
        drawMicroFairyLights(p, t);
        drawGarlands(p, t);
        drawBaubles(p, t);
        drawWreaths(p, t);
        drawCandles(p, t);
        drawCandyCanes(p, t);
        drawBells(p, t);
        drawMusicOrnaments(p, t);
        drawSnowflakeMedallions(p, t);
        drawStarTopper(p, t);
        drawAmbientSnow(p, t);
        drawMerryChristmas(p, t);
    }

    private static void drawLights(Points p, double t) {
        double pulse = 0.88 + 0.12 * sin(t * 2.2);
        p.pointLight(CX, STAR_Y, CZ, GOLD_LIGHT, 0.90 * pulse, 17.0);
        p.waterLight(CX, STAR_Y * 0.65, CZ, GOLD_RICH, 1.20 * pulse);
        p.waterLight(CX - 3.4, TREE_BOTTOM + 4.2, CZ - 2.0, RUBY, 0.74);
        p.waterLight(CX + 3.4, TREE_BOTTOM + 4.2, CZ - 2.0, PINE_BRIGHT, 0.70);
        p.waterLight(CX, 2.2, CZ - 8.5, GOLD_RICH, 0.88);
    }

    /** 精细树干与十二芒冰晶雪花曼陀罗底座圆环。 */
    private static void drawPedestalAndTrunk(Points p, double t) {
        // 树干：更细腻的竖向树皮纹理
        int rings = 18;
        for (int i = 0; i < rings; i++) {
            double u = i / (double) (rings - 1);
            double y = BASE_Y + u * 2.9;
            double r = 0.94 - 0.26 * u;
            int segs = 18;
            for (int j = 0; j < segs; j++) {
                double a = 2 * PI * j / segs + (i % 2) * (PI / segs);
                int col = ((i + j * 2) % 3 == 0) ? TRUNK_LIGHT : TRUNK_DARK;
                p.dot(CX + cos(a) * r, y, CZ + sin(a) * r, 0.072, col, 0.88);
            }
        }
        // 三重冰金同心圆环
        double outerR = 7.05, midR = 5.55, innerR = 3.85;
        for (int i = 0; i < 160; i++) {
            double a = 2 * PI * i / 160.0;
            double twinkle = 0.74 + 0.26 * sin(t * 1.9 + i * 0.35);
            int col = (i % 4 == 0) ? GOLD_RICH : ICE_CRYSTAL;
            p.dot(CX + cos(a) * outerR, BASE_Y, CZ + sin(a) * outerR, 0.052, col, 0.78 * twinkle);
            if (i % 2 == 0) {
                p.dot(CX + cos(a) * midR, BASE_Y + 0.02, CZ + sin(a) * midR, 0.044, GOLD_LIGHT, 0.56);
            }
            if (i % 3 == 0) {
                p.dot(CX + cos(a) * innerR, BASE_Y + 0.03, CZ + sin(a) * innerR, 0.042, ICE_CRYSTAL, 0.52);
            }
        }
        // 十二芒雪花冰晶射线地纹
        for (int arm = 0; arm < 12; arm++) {
            double a = 2 * PI * arm / 12.0;
            double ca = cos(a), sa = sin(a);
            for (int k = 2; k <= 12; k++) {
                double r = 1.2 + (outerR - 1.4) * (k / 12.0);
                p.dot(CX + ca * r, BASE_Y + 0.01, CZ + sa * r, 0.038,
                      (arm % 2 == 0) ? ICE_CRYSTAL : GOLD_LIGHT, 0.48);
                // 外圈冰晶 V 字支棱
                if (k == 9) {
                    for (int side : new int[]{-1, 1}) {
                        double ba = a + side * 0.22;
                        p.dot(CX + cos(ba) * (r + 0.55), BASE_Y + 0.01, CZ + sin(ba) * (r + 0.55),
                              0.036, SNOW_WHITE, 0.55);
                    }
                }
            }
        }
        // 外圈 12 盏多层冰金小灯柱
        for (int i = 0; i < 12; i++) {
            double a = 2 * PI * i / 12.0 + PI / 12.0;
            double lx = CX + cos(a) * outerR;
            double lz = CZ + sin(a) * outerR;
            boolean gold = (i % 2 == 0);
            p.sprite(Sprite.STAR, lx, BASE_Y + 0.46, lz, 0.22, gold ? GOLD_LIGHT : ICE_CRYSTAL, 0.94);
            p.sprite(Sprite.HALO, lx, BASE_Y + 0.46, lz, 0.42, gold ? GOLD_WARM : SAPPHIRE, 0.34);
            for (int k = 0; k < 4; k++) {
                p.dot(lx, BASE_Y + k * 0.11, lz, 0.042, GOLD_RICH, 0.80);
            }
        }
    }

    /** 9 层精细扇贝垂枝针叶：更细密的针叶颗粒 + 枝梢霜雪描边，层次立体通透。 */
    private static void drawFoliage(Points p, double t) {
        int tiers = 9;
        for (int tier = 0; tier < tiers; tier++) {
            double u0 = tier / (double) tiers;
            double u1 = min(1.0, (tier + 1.22) / tiers);
            double yBottom = TREE_BOTTOM + u0 * TREE_HEIGHT;
            double yTop = TREE_BOTTOM + u1 * TREE_HEIGHT;
            double rBottom = TREE_RADIUS * pow(1.0 - u0 * 0.89, 0.92);
            double rTop = TREE_RADIUS * pow(1.0 - u1 * 0.96, 0.92) * 0.50;
            int lobes = 11 - tier / 2;
            double phase = tier * 0.69;

            int rows = 8;
            for (int row = 0; row < rows; row++) {
                double v = row / (double) (rows - 1);
                double baseR = rBottom + (rTop - rBottom) * v;
                double baseY = yBottom + (yTop - yBottom) * v;
                int count = max(26, (int) round(baseR * 18.5));
                for (int i = 0; i < count; i++) {
                    double a = 2 * PI * i / count + row * 0.15 + phase;
                    double lobeWave = 0.5 + 0.5 * cos(lobes * (a - phase));
                    double skirtFactor = 1.0 - v;
                    double r = baseR * (0.83 + 0.24 * lobeWave * skirtFactor);
                    double droop = -0.56 * skirtFactor * (0.32 + 0.68 * lobeWave);
                    double jitterR = 0.075 * sin(i * 12.7 + tier * 5.3 + row * 3.1);
                    double jitterY = 0.050 * cos(i * 9.3 + tier * 7.1);

                    double x = CX + cos(a) * (r + jitterR);
                    double y = baseY + droop + jitterY;
                    double z = CZ + sin(a) * (r + jitterR);

                    int col;
                    double size;
                    double alpha;
                    if (row == 0 && lobeWave > 0.66) {
                        col = FROST_TIP;
                        size = 0.050;
                        alpha = 0.84;
                    } else if (v < 0.36 && lobeWave > 0.42) {
                        col = PINE_BRIGHT;
                        size = 0.052;
                        alpha = 0.72;
                    } else if ((i + row) % 3 == 0) {
                        col = PINE_MID;
                        size = 0.054;
                        alpha = 0.64;
                    } else {
                        col = PINE_DEEP;
                        size = 0.058;
                        alpha = 0.58;
                    }
                    p.dot(x, y, z, size, col, alpha);
                }
            }
        }
    }

    /** 130 颗掩映在松针间的暖白微光串灯，异步轻闪。 */
    private static void drawMicroFairyLights(Points p, double t) {
        double golden = 2.39996323;
        for (int i = 0; i < 130; i++) {
            double u = 0.05 + 0.90 * (i / 129.0);
            double a = i * golden * 1.37 + 0.15;
            double r = envelopeRadius(u) * (0.92 + 0.10 * sin(i * 3.1));
            double y = TREE_BOTTOM + 0.3 + u * (TREE_HEIGHT - 0.8);
            double twinkle = 0.42 + 0.58 * pow(0.5 + 0.5 * sin(t * (2.6 + (i % 5) * 0.45) + i * 1.9), 2.0);
            int col = (i % 4 == 0) ? ICE_CRYSTAL : ((i % 2 == 0) ? GOLD_LIGHT : GOLD_WARM);
            p.sprite(Sprite.CORE, CX + cos(a) * r, y, CZ + sin(a) * r, 0.048, col, 0.88 * twinkle);
        }
    }

    private static double envelopeRadius(double hFrac) {
        return TREE_RADIUS * pow(max(0.02, 1.0 - hFrac * 0.94), 0.92);
    }

    /** 精细双螺旋金红垂弧彩带 + 垂弧最低点悬挂金色流苏珠坠。 */
    private static void drawGarlands(Points p, double t) {
        int steps = 480;
        double turns = 5.4;
        for (int strand = 0; strand < 2; strand++) {
            double offset = strand * PI;
            boolean gold = (strand == 0);
            for (int i = 0; i < steps; i++) {
                double u = i / (double) (steps - 1);
                double a = u * turns * 2 * PI + offset;
                double swagWave = abs(sin(a * 3.0));
                double swag = -0.26 * swagWave * (1.0 - u * 0.55);
                double r = envelopeRadius(u) + 0.34;
                double y = TREE_BOTTOM + 0.45 + u * (TREE_HEIGHT - 0.95) + swag;
                double x = CX + cos(a) * r;
                double z = CZ + sin(a) * r;

                double shimmer = 0.74 + 0.26 * sin(t * 3.1 - u * 20.0 + strand * 2.1);
                if (i % 16 == 0) {
                    p.sprite(Sprite.STAR, x, y, z, 0.18, gold ? GOLD_LIGHT : RUBY_LIGHT, 0.94 * shimmer);
                    // 彩带节点下方悬挂迷你流苏珠坠
                    if (u < 0.78 && i % 32 == 0) {
                        for (int d = 1; d <= 3; d++) {
                            p.dot(x, y - d * 0.13, z, 0.042 - d * 0.005,
                                  (d == 3) ? GOLD_LIGHT : (gold ? GOLD_RICH : RUBY), 0.85);
                        }
                    }
                } else {
                    int col = gold ? ((i % 3 == 0) ? GOLD_LIGHT : GOLD_RICH)
                                   : ((i % 3 == 0) ? RUBY_LIGHT : RUBY);
                    p.sprite(Sprite.CORE, x, y, z, 0.056, col, 0.88 * shimmer);
                }
            }
        }
    }

    /** 36 枚精细宝石彩球（4 圈经纬 + 赤道金丝纹 + 白色高光 + 金扣与挂丝）。 */
    private static void drawBaubles(Points p, double t) {
        int count = 36;
        double goldenAngle = 2.39996323;
        for (int i = 0; i < count; i++) {
            double u = 0.07 + 0.82 * (i / (double) (count - 1));
            double a = i * goldenAngle + 0.35;
            double r = envelopeRadius(u) + 0.48;
            double bx = CX + cos(a) * r;
            double by = TREE_BOTTOM + 0.5 + u * (TREE_HEIGHT - 1.3);
            double bz = CZ + sin(a) * r;

            int color = BAUBLE_COLORS[i % BAUBLE_COLORS.length];
            double br = 0.33 - 0.08 * u;
            double pulse = 0.84 + 0.16 * sin(t * 2.4 + i * 1.3);

            // 4 圈精细球面点阵，赤道镶金丝纹
            double[] lats = {-0.78, -0.28, 0.28, 0.78};
            for (int rIdx = 0; rIdx < lats.length; rIdx++) {
                double lat = lats[rIdx];
                double rr = br * cos(lat);
                double yy = by + br * sin(lat);
                int segs = (abs(lat) < 0.4) ? 10 : 6;
                for (int s = 0; s < segs; s++) {
                    double sa = 2 * PI * s / segs + rIdx * 0.35;
                    p.dot(bx + cos(sa) * rr, yy, bz + sin(sa) * rr, 0.048, color, 0.92 * pulse);
                }
            }
            // 赤道金丝装饰圈
            for (int s = 0; s < 8; s++) {
                double sa = 2 * PI * s / 8.0;
                p.dot(bx + cos(sa) * (br + 0.015), by, bz + sin(sa) * (br + 0.015), 0.036, GOLD_LIGHT, 0.86);
            }
            p.sprite(Sprite.CORE, bx, by, bz, br * 0.48, color, 0.52 * pulse);
            p.dot(bx - br * 0.25, by + br * 0.34, bz - br * 0.45, 0.046, SNOW_WHITE, 0.96);
            // 顶部金冠扣与细挂丝
            p.dot(bx, by + br + 0.06, bz, 0.056, GOLD_RICH, 0.94);
            p.dot(bx, by + br + 0.16, bz, 0.032, GOLD_LIGHT, 0.72);
        }
    }

    /** 4 枚立体松枝圣诞花环（绿环 + 红丝带蝴蝶结 + 3 颗浆果 + 金星点缀）。 */
    private static void drawWreaths(Points p, double t) {
        double[] angles = {-2.25, -1.57, -0.88, 1.57};
        for (int i = 0; i < angles.length; i++) {
            double a = angles[i];
            double u = 0.34 + (i % 2) * 0.08;
            double r = envelopeRadius(u) + 0.64;
            double wx = CX + cos(a) * r;
            double wy = TREE_BOTTOM + 0.8 + u * (TREE_HEIGHT - 2.0);
            double wz = CZ + sin(a) * r;
            double tx = -sin(a), tz = cos(a);
            double wr = 0.46;

            // 松枝双层绿环
            for (int k = 0; k < 24; k++) {
                double ka = 2 * PI * k / 24.0;
                double rad = wr + ((k % 2 == 0) ? 0.04 : -0.04);
                double ox = cos(ka) * rad, oy = sin(ka) * rad;
                p.dot(wx + tx * ox, wy + oy, wz + tz * ox, 0.048,
                      (k % 3 == 0) ? PINE_BRIGHT : PINE_MID, 0.92);
                if (k % 6 == 0) {
                    p.sprite(Sprite.CORE, wx + tx * ox, wy + oy, wz + tz * ox, 0.044, GOLD_LIGHT, 0.90);
                }
            }
            // 底部 3 颗红浆果
            p.sprite(Sprite.CORE, wx, wy - wr, wz, 0.056, RUBY, 0.96);
            p.sprite(Sprite.CORE, wx + tx * 0.10, wy - wr + 0.06, wz + tz * 0.10, 0.048, RUBY_LIGHT, 0.94);
            p.sprite(Sprite.CORE, wx - tx * 0.10, wy - wr + 0.06, wz - tz * 0.10, 0.048, RUBY, 0.94);
            // 顶部红色蝴蝶结与垂尾
            drawMiniBow(p, wx, wy + wr + 0.04, wz, tx, tz, 0.16, RUBY);
        }
    }

    /** 复用立体双环蝴蝶结 + 两条垂落丝带尾。 */
    private static void drawMiniBow(Points p, double bx, double by, double bz,
                                    double tx, double tz, double size, int color) {
        for (int side : new int[]{-1, 1}) {
            for (int k = 0; k < 7; k++) {
                double ka = 2 * PI * k / 7.0;
                double off = side * (size + size * 0.72 * cos(ka));
                double dy = size * 0.58 * sin(ka);
                p.dot(bx + tx * off, by + dy, bz + tz * off, 0.044, color, 0.96);
            }
            // 丝带垂尾
            for (int s = 1; s <= 4; s++) {
                double f = s / 4.0;
                double off = side * (0.04 + f * size * 0.85);
                double dy = -f * size * 1.45;
                p.dot(bx + tx * off, by + dy, bz + tz * off, 0.038, color, 0.92);
            }
        }
        p.dot(bx, by, bz, 0.054, RUBY_LIGHT, 0.98);
    }

    /** 20 支枝头小蜡烛：乳白细烛身 + 金色烛托 + 轻颤暖橙烛火。 */
    private static void drawCandles(Points p, double t) {
        int count = 20;
        for (int i = 0; i < count; i++) {
            double u = 0.11 + 0.74 * (i / (double) (count - 1));
            double a = i * 1.92 + 0.9;
            double r = envelopeRadius(u) + 0.42;
            double cx = CX + cos(a) * r;
            double cy = TREE_BOTTOM + 0.65 + u * (TREE_HEIGHT - 1.8);
            double cz = CZ + sin(a) * r;

            // 金色迷你烛托
            p.dot(cx, cy - 0.04, cz, 0.058, GOLD_RICH, 0.88);
            // 烛身 5 点
            for (int k = 0; k < 5; k++) {
                p.dot(cx, cy + k * 0.11, cz, 0.046, SNOW_WHITE, 0.92);
            }
            double flick = sin(t * 7.5 + i * 2.7) * 0.022;
            double fx = cx + flick;
            double fy = cy + 0.56 + abs(flick) * 0.6;
            p.sprite(Sprite.CORE, fx, fy, cz, 0.095, GOLD_LIGHT, 0.96);
            p.sprite(Sprite.HALO, fx, fy + 0.03, cz, 0.25, GOLD_WARM, 0.40);
        }
    }

    /** 8 根精细红白金条纹立体拐杖糖（配迷你绿丝带结）。 */
    private static void drawCandyCanes(Points p, double t) {
        for (int i = 0; i < 6; i++) {
            double u = 0.16 + 0.44 * (i / 5.0);
            double a = (i * 2 * PI / 6.0) - PI * 0.5 + 0.22;
            double r = envelopeRadius(u) + 0.58;
            double x = CX + cos(a) * r;
            double y = TREE_BOTTOM + 0.6 + u * (TREE_HEIGHT - 2.0);
            double z = CZ + sin(a) * r;
            drawOneCandyCane(p, x, y, z, a + PI * 0.5, 0.98, 0.20 * ((i % 2 == 0) ? 1 : -1));
        }
        drawOneCandyCane(p, CX - 5.5, BASE_Y + 0.2, CZ - 3.6, 0.18, 1.90, -0.14);
        drawOneCandyCane(p, CX + 5.5, BASE_Y + 0.2, CZ - 3.6, -0.18, 1.90, 0.14);
    }

    private static void drawOneCandyCane(Points p, double ox, double oy, double oz, double yaw, double scale, double tilt) {
        double cosY = cos(yaw), sinY = sin(yaw);
        double cosT = cos(tilt), sinT = sin(tilt);
        int pts = 34;
        for (int i = 0; i < pts; i++) {
            double s = i / (double) (pts - 1);
            double lx, ly;
            if (s < 0.68) {
                lx = 0;
                ly = (s / 0.68) * 1.15 * scale;
            } else {
                double ang = ((s - 0.68) / 0.32) * PI;
                double hr = 0.26 * scale;
                lx = hr - hr * cos(ang);
                ly = 1.15 * scale + hr * sin(ang);
            }
            double rx = lx * cosT - ly * sinT;
            double ry = lx * sinT + ly * cosT;
            double wx = ox + rx * cosY;
            double wy = oy + ry;
            double wz = oz + rx * sinY;
            int col = (i % 6 == 0) ? GOLD_LIGHT : (((i / 2) % 2 == 0) ? RUBY : SNOW_WHITE);
            p.dot(wx, wy, wz, 0.056 * min(1.22, scale), col, 0.95);
        }
        // 糖杆中段系一朵迷你冬青绿蝴蝶结
        double midY = 0.72 * scale;
        double bx = ox + (-midY * sinT) * cosY;
        double by = oy + (midY * cosT);
        double bz = oz + (-midY * sinT) * sinY;
        drawMiniBow(p, bx, by, bz, cosY, sinY, 0.11 * min(1.3, scale), PINE_BRIGHT);
    }

    /** 6 枚高精细金色圣诞铃铛（6 层喇叭轮廓 + 金边 + 红丝带蝴蝶结与垂尾）。 */
    private static void drawBells(Points p, double t) {
        int count = 6;
        for (int i = 0; i < count; i++) {
            double a = (i * 2 * PI / count) - PI * 0.5;
            double u = 0.23 + (i % 2) * 0.13;
            double r = envelopeRadius(u) + 0.64;
            double bx = CX + cos(a) * r;
            double by = TREE_BOTTOM + 0.8 + u * (TREE_HEIGHT - 2.0);
            double bz = CZ + sin(a) * r;
            double swing = 0.10 * sin(t * 2.1 + i * 1.1);

            for (int ring = 0; ring < 6; ring++) {
                double v = ring / 5.0;
                double rad = 0.11 + 0.34 * pow(v, 1.38);
                double yy = by + 0.44 - v * 0.70;
                int segs = 8 + ring * 2;
                for (int s = 0; s < segs; s++) {
                    double sa = 2 * PI * s / segs;
                    int col = (ring == 5 || ring == 3) ? GOLD_LIGHT : GOLD_RICH;
                    p.dot(bx + swing * v + cos(sa) * rad, yy, bz + sin(sa) * rad, 0.048, col, 0.94);
                }
            }
            p.sprite(Sprite.CORE, bx + swing * 1.25, by - 0.35, bz, 0.082, GOLD_WARM, 0.96);
            double tx = -sin(a), tz = cos(a);
            drawMiniBow(p, bx, by + 0.50, bz, tx, tz, 0.15, RUBY);
        }
    }

    /** 6 枚漂浮金色与冰蓝音符挂饰（致敬《昔涟》音乐主题）。 */
    private static void drawMusicOrnaments(Points p, double t) {
        for (int i = 0; i < 6; i++) {
            double u = 0.42 + 0.38 * (i / 5.0);
            double a = (i * 2 * PI / 6.0) - PI * 0.35 + t * 0.08;
            double r = envelopeRadius(u) + 1.35;
            double x = CX + cos(a) * r;
            double y = TREE_BOTTOM + 0.8 + u * (TREE_HEIGHT - 1.8) + 0.22 * sin(t * 1.6 + i * 1.2);
            double z = CZ + sin(a) * r;
            p.rotatedSprite((i % 2 == 0) ? Sprite.NOTE_240 : Sprite.NOTE_480,
                            x, y, z, 0.36, (i % 2 == 0) ? GOLD_LIGHT : ICE_CRYSTAL,
                            0.86, 0.14 * sin(t * 1.4 + i));
        }
    }

    /** 10 枚双层侧枝六角冰晶雪花挂饰（含内六边形晶核）。 */
    private static void drawSnowflakeMedallions(Points p, double t) {
        int count = 10;
        for (int i = 0; i < count; i++) {
            double u = 0.22 + 0.66 * (i / (double) (count - 1));
            double a = i * 2.15 + 0.55;
            double r = envelopeRadius(u) + 1.18;
            double sx = CX + cos(a) * r;
            double sy = TREE_BOTTOM + 0.8 + u * (TREE_HEIGHT - 1.6) + 0.18 * sin(t * 1.4 + i);
            double sz = CZ + sin(a) * r;
            double rot = t * 0.42 * ((i % 2 == 0) ? 1 : -1) + i;
            double size = 0.54 - 0.12 * u;

            double nx = -sin(a), nz = cos(a);
            p.sprite(Sprite.STAR, sx, sy, sz, 0.15, SNOW_WHITE, 0.95);
            for (int arm = 0; arm < 6; arm++) {
                double ang = rot + arm * PI / 3.0;
                double dx = cos(ang), dy = sin(ang);
                // 内六边形晶核顶点
                double hr = size * 0.26;
                p.dot(sx + nx * dx * hr, sy + dy * hr, sz + nz * dx * hr, 0.036, SNOW_WHITE, 0.85);
                for (int step = 1; step <= 5; step++) {
                    double d = size * step / 5.0;
                    double px = sx + nx * dx * d;
                    double py = sy + dy * d;
                    double pz = sz + nz * dx * d;
                    p.dot(px, py, pz, 0.038, (step == 5) ? SNOW_WHITE : ICE_CRYSTAL, 0.90);
                    if (step == 2 || step == 4) {
                        for (int side : new int[]{-1, 1}) {
                            double ba = ang + side * 0.72;
                            double bd = size * (step == 2 ? 0.20 : 0.26);
                            p.dot(px + nx * cos(ba) * bd, py + sin(ba) * bd, pz + nz * cos(ba) * bd,
                                  0.032, ICE_CRYSTAL, 0.82);
                        }
                    }
                }
            }
        }
    }

    /** 树顶立体棱面八芒伯利恒之星（完整星形轮廓线 + 内部星脊 + 双层逆转金丝环）。 */
    private static void drawStarTopper(Points p, double t) {
        double pulse = 0.88 + 0.12 * sin(t * 2.8);
        p.sprite(Sprite.HALO, CX, STAR_Y, CZ, 2.05 * pulse, GOLD_WARM, 0.46);
        p.sprite(Sprite.STAR, CX, STAR_Y, CZ, 1.10 * pulse, GOLD_LIGHT, 0.98);
        p.sprite(Sprite.CORE, CX, STAR_Y, CZ, 0.30, SNOW_WHITE, 0.98);

        // 16 顶点交替外尖/内谷，连成清晰锐利的八芒星轮廓线
        int verts = 16;
        double[] vx = new double[verts], vy = new double[verts];
        for (int i = 0; i < verts; i++) {
            double ang = i * PI / 8.0;
            double r = (i % 2 == 1) ? 0.54 : ((i % 4 == 0) ? 1.85 : 1.18);
            vx[i] = CX + cos(ang) * r;
            vy[i] = STAR_Y + sin(ang) * r;
        }
        for (int i = 0; i < verts; i++) {
            int j = (i + 1) % verts;
            for (int k = 0; k < 6; k++) {
                double f = k / 6.0;
                double px = vx[i] + (vx[j] - vx[i]) * f;
                double py = vy[i] + (vy[j] - vy[i]) * f;
                p.sprite(Sprite.CORE, px, py, CZ, 0.056, (k == 0 && i % 2 == 0) ? SNOW_WHITE : GOLD_LIGHT, 0.94);
            }
        }
        // 内部 8 条星脊线 + Z 轴前后立体星芒
        for (int ray = 0; ray < 8; ray++) {
            double ang = ray * PI / 4.0;
            boolean main = (ray % 2 == 0);
            double len = main ? 1.85 : 1.18;
            int steps = main ? 12 : 8;
            for (int k = 1; k <= steps; k++) {
                double f = k / (double) steps;
                p.sprite(Sprite.CORE, CX + cos(ang) * len * f, STAR_Y + sin(ang) * len * f, CZ,
                         0.072 * (1.0 - 0.5 * f), (f < 0.45) ? SNOW_WHITE : GOLD_RICH, 0.94);
            }
        }
        for (int side : new int[]{-1, 1}) {
            for (int k = 1; k <= 8; k++) {
                double f = k / 8.0;
                p.sprite(Sprite.CORE, CX, STAR_Y, CZ + side * 0.92 * f,
                         0.070 * (1.0 - 0.45 * f), (f < 0.4) ? SNOW_WHITE : GOLD_LIGHT, 0.90);
            }
        }
        // 双层逆向缓缓旋转的金丝光环 + 8 颗环绕钻星
        for (int i = 0; i < 64; i++) {
            double a = 2 * PI * i / 64.0 + t * 0.32;
            p.dot(CX + cos(a) * 1.56, STAR_Y + sin(a) * 1.56, CZ, 0.038, GOLD_LIGHT, 0.64);
            if (i % 2 == 0) {
                double b = 2 * PI * i / 64.0 - t * 0.24;
                p.dot(CX + cos(b) * 1.98, STAR_Y + sin(b) * 1.98, CZ + 0.30 * sin(b * 2), 0.034, ICE_CRYSTAL, 0.48);
            }
        }
        for (int i = 0; i < 8; i++) {
            double a = 2 * PI * i / 8.0 + t * 0.55;
            p.sprite(Sprite.STAR, CX + cos(a) * 2.08, STAR_Y + sin(a) * 1.35, CZ + sin(a) * 0.95,
                     0.20, (i % 2 == 0) ? GOLD_LIGHT : SNOW_WHITE, 0.88);
        }
    }

    /** 树下 10 个高精细立体包装礼物盒（加密棱边 + 盒面星点 + 十字丝带 + 立体四瓣蝴蝶结与垂尾）。 */
    private static void drawGifts(Points p, double t) {
        double[][] specs = {
            {-2.42, 3.2, 1.40, 1.20,  0.25, RUBY,        GOLD_RICH},
            {-1.95, 4.3, 1.15, 0.95, -0.32, SAPPHIRE,    SNOW_WHITE},
            {-1.57, 3.3, 1.50, 1.32,  0.08, PINE_BRIGHT, GOLD_RICH},
            {-1.12, 4.2, 1.18, 1.02, -0.22, CYRENE_ROSE, GOLD_LIGHT},
            {-0.65, 3.4, 1.32, 1.12,  0.34, GOLD_WARM,   RUBY},
            { 0.15, 3.7, 1.28, 1.08,  0.40, AMETHYST,    GOLD_LIGHT},
            { 0.95, 3.9, 1.22, 0.98, -0.35, RUBY,        SNOW_WHITE},
            { 1.78, 3.6, 1.38, 1.18,  0.20, SAPPHIRE,    GOLD_RICH},
            { 2.52, 4.0, 1.15, 0.94, -0.18, CYRENE_ROSE, SNOW_WHITE},
            {-1.57, 5.1, 0.96, 0.78,  0.38, AMETHYST,    GOLD_LIGHT},
        };
        for (double[] g : specs) {
            double gx = CX + cos(g[0]) * g[1];
            double gz = CZ + sin(g[0]) * g[1];
            drawGiftBox(p, gx, BASE_Y, gz, g[2], g[3], g[4], (int) g[5], (int) g[6]);
        }
    }

    private static void drawGiftBox(Points p, double cx, double y0, double cz,
                                    double w, double h, double yaw, int boxCol, int ribCol) {
        double hw = w * 0.5;
        double cosY = cos(yaw), sinY = sin(yaw);
        int edgeSteps = 8;
        double[][] corners = {
            {-hw, 0, -hw}, {hw, 0, -hw}, {hw, 0, hw}, {-hw, 0, hw},
            {-hw, h, -hw}, {hw, h, -hw}, {hw, h, hw}, {-hw, h, hw}
        };
        int[][] edges = {
            {0,1},{1,2},{2,3},{3,0},
            {4,5},{5,6},{6,7},{7,4},
            {0,4},{1,5},{2,6},{3,7}
        };
        for (int[] e : edges) {
            double[] a = corners[e[0]], b = corners[e[1]];
            for (int k = 0; k <= edgeSteps; k++) {
                double f = k / (double) edgeSteps;
                double lx = a[0] + (b[0] - a[0]) * f;
                double ly = a[1] + (b[1] - a[1]) * f;
                double lz = a[2] + (b[2] - a[2]) * f;
                p.dot(cx + lx * cosY - lz * sinY, y0 + ly, cz + lx * sinY + lz * cosY,
                      0.046, boxCol, 0.90);
            }
        }
        // 四个侧面与顶面加密十字丝带
        for (int k = 0; k <= 8; k++) {
            double f = -hw + w * k / 8.0;
            p.dot(cx + f * cosY, y0 + h + 0.02, cz + f * sinY, 0.050, ribCol, 0.96);
            p.dot(cx - f * sinY, y0 + h + 0.02, cz + f * cosY, 0.050, ribCol, 0.96);
            double fy = h * k / 8.0;
            for (int s : new int[]{-1, 1}) {
                double sx = s * hw;
                p.dot(cx + sx * cosY, y0 + fy, cz + sx * sinY, 0.048, ribCol, 0.94);
                p.dot(cx - sx * sinY, y0 + fy, cz + sx * cosY, 0.048, ribCol, 0.94);
            }
        }
        // 顶部立体四瓣蝴蝶结
        for (int loop = 0; loop < 4; loop++) {
            double la = yaw + loop * PI * 0.5 + PI * 0.25;
            for (int k = 0; k < 6; k++) {
                double ka = 2 * PI * k / 6.0;
                double rad = 0.14 + 0.11 * cos(ka);
                double dy = h + 0.14 + 0.12 * sin(ka);
                p.dot(cx + cos(la) * rad, y0 + dy, cz + sin(la) * rad, 0.044, ribCol, 0.96);
            }
        }
        p.sprite(Sprite.CORE, cx, y0 + h + 0.14, cz, 0.082, ribCol, 0.96);
    }

    /** 树周轻柔飘雪与双股上升星尘。 */
    private static void drawAmbientSnow(Points p, double t) {
        for (int i = 0; i < 160; i++) {
            double a = i * 2.399963 + 0.12 * sin(t * 0.4 + i);
            double r = 7.8 + 7.2 * ((i * 37 % 100) / 100.0);
            double fall = ((i * 0.193 + t * (0.52 + (i % 5) * 0.08)) % 1.0);
            double y = 27.0 - fall * 26.0;
            double drift = 0.45 * sin(t * 0.7 + i * 1.7);
            double alpha = 0.60 * sin(PI * fall);
            p.dot(CX + cos(a) * r + drift, y, CZ + sin(a) * r,
                  0.042 + (i % 3) * 0.010, (i % 3 == 0) ? ICE_CRYSTAL : SNOW_WHITE, alpha);
        }
        for (int strand = 0; strand < 2; strand++) {
            for (int i = 0; i < 60; i++) {
                double u = (i / 60.0 + t * 0.025 + strand * 0.5) % 1.0;
                double a = u * 4.5 * PI + t * 0.25 + strand * PI;
                double r = envelopeRadius(u) + 1.95 + 0.32 * sin(u * 12.0 + t);
                double y = TREE_BOTTOM + u * TREE_HEIGHT;
                double alpha = 0.52 * sin(PI * u);
                p.sprite(Sprite.STAR, CX + cos(a) * r, y, CZ + sin(a) * r, 0.13,
                         (strand == 0) ? GOLD_LIGHT : ICE_CRYSTAL, alpha);
            }
        }
    }

    /** 树下正前方 2703 点高精细 "Merry Christmas" 英文花体艺术字 + 卷草冬青纹饰。 */
    private static void drawMerryChristmas(Points p, double t) {
        double textY = 2.05;
        double textZ = CZ - 8.6;
        double textHeight = 2.38;

        for (int i = 0; i < ChristmasText.COUNT; i++) {
            double nx = ChristmasText.XY[i * 2] / 1000.0;
            double ny = ChristmasText.XY[i * 2 + 1] / 1000.0;

            double wx = CX - nx * textHeight;
            double wy = textY + ny * textHeight;
            double wz = textZ + 0.012 * (wx - CX) * (wx - CX);

            double wave = 0.5 + 0.5 * sin(t * 2.2 - nx * 1.45);
            int col = (ny > 0.12 || wave > 0.72) ? GOLD_LIGHT : GOLD_RICH;
            double alpha = 0.90 + 0.10 * wave;

            // 更精细锐利的背衬与笔锋，让连笔如液态金丝般丝滑清晰
            p.sprite(Sprite.CORE, wx, wy, wz + 0.09, 0.076, TEXT_SHADOW, 0.74);
            p.sprite(Sprite.CORE, wx, wy, wz, 0.044, col, alpha);

            if (i % 79 == 0 && wave > 0.65) {
                p.sprite(Sprite.STAR, wx, wy, wz - 0.04, 0.17, SNOW_WHITE, 0.85 * wave);
            }
        }

        // 双层精致金丝底线与居中菱星
        double halfSpan = textHeight * ChristmasText.ASPECT * 0.45;
        for (int i = -80; i <= 80; i++) {
            double f = i / 80.0;
            if (abs(f) < 0.042) continue;
            double wx = CX - f * halfSpan;
            double wy = textY - textHeight * 0.62 + 0.12 * cos(f * PI * 0.5);
            double wz = textZ + 0.012 * (wx - CX) * (wx - CX);
            double taper = 1.0 - abs(f);
            p.dot(wx, wy, wz, 0.036 * (0.45 + 0.55 * taper), GOLD_RICH, 0.82 * sqrt(taper));
            if (abs(f) < 0.55) {
                p.dot(wx, wy - 0.12, wz, 0.028 * taper, GOLD_LIGHT, 0.55 * sqrt(1.0 - abs(f) / 0.55));
            }
        }
        p.sprite(Sprite.STAR, CX, textY - textHeight * 0.50, textZ, 0.25, GOLD_LIGHT, 0.96);

        // 两侧精致冬青三叶簇 + 浆果 + 金色 S 形卷草纹饰
        for (int side : new int[]{-1, 1}) {
            double fx = CX + side * (halfSpan + 1.05);
            double fy = textY - 0.05;
            double fz = textZ + 0.012 * (fx - CX) * (fx - CX);
            p.sprite(Sprite.CORE, fx, fy, fz, 0.082, RUBY, 0.96);
            p.sprite(Sprite.CORE, fx + side * 0.15, fy + 0.11, fz, 0.072, RUBY, 0.94);
            p.sprite(Sprite.CORE, fx + side * 0.14, fy - 0.12, fz, 0.072, RUBY_LIGHT, 0.94);
            for (int leaf : new int[]{-1, 1}) {
                for (int k = 1; k <= 10; k++) {
                    double s = k / 10.0;
                    double lx = fx + side * (0.16 + s * 0.86);
                    double ly = fy + leaf * (0.10 + s * 0.48) + 0.11 * sin(s * PI);
                    p.dot(lx, ly, fz, 0.042, (k > 6) ? PINE_BRIGHT : PINE_MID, 0.90);
                }
            }
            // 金色 S 卷草曲线
            for (int k = 0; k <= 14; k++) {
                double s = k / 14.0;
                double sx = fx + side * (0.95 + s * 0.95);
                double sy = fy + 0.22 * sin(s * 2 * PI);
                p.dot(sx, sy, fz, 0.032, GOLD_LIGHT, 0.78 * (1.0 - 0.35 * s));
            }
            p.sprite(Sprite.STAR, fx + side * 1.98, fy, fz, 0.18, GOLD_LIGHT, 0.88);
        }
    }
}
