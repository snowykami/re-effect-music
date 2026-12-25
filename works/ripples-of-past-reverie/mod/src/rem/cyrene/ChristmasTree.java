package rem.cyrene;

import rem.api.Project.Points;
import rem.api.Project.Sprite;
import static java.lang.Math.*;

/**
 * 昔涟世界中央镜面水域的华丽粒子圣诞树与 "Merry Christmas" 英文艺术字。
 * 位于开阔镜面水域 (12, 0, 48)，面向北侧 (-Z)，与原有演出各机位互不干扰。
 */
final class ChristmasTree {
    static final double CX = 12.0;
    static final double BASE_Y = 3.4;
    static final double CZ = 48.0;

    private static final double TREE_BOTTOM = BASE_Y + 1.8; // 5.2
    private static final double TREE_HEIGHT = 18.4;         // 顶针至 23.6
    private static final double TREE_RADIUS = 6.6;
    private static final double STAR_Y = TREE_BOTTOM + TREE_HEIGHT + 1.05; // 24.65

    // 避免与 ParticleCheck 专检色号重叠的圣诞调色板
    private static final int PINE_DEEP   = 0x0b4825;
    private static final int PINE_MID    = 0x157038;
    private static final int PINE_BRIGHT = 0x26a652;
    private static final int FROST_TIP   = 0xd6f4ff;

    private static final int GOLD_RICH   = 0xffce45;
    private static final int GOLD_LIGHT  = 0xfff2ba;
    private static final int GOLD_WARM   = 0xffae33;
    private static final int RUBY        = 0xff2947;
    private static final int RUBY_LIGHT  = 0xff758c;
    private static final int SAPPHIRE    = 0x339eff;
    private static final int AMETHYST    = 0xc461ff;
    private static final int CYRENE_ROSE = 0xff78b8;
    private static final int SNOW_WHITE  = 0xf5fbff;
    private static final int ICE_CRYSTAL = 0xaeeeff;
    private static final int TRUNK_DARK  = 0x6b3a1e;
    private static final int TRUNK_LIGHT = 0x8f522c;
    private static final int TEXT_SHADOW = 0x070a18;

    private static final int[] BAUBLE_COLORS = {
        RUBY, GOLD_RICH, SAPPHIRE, CYRENE_ROSE, AMETHYST
    };

    static void draw(Points p, double t) {
        drawLights(p, t);
        drawPedestalAndTrunk(p, t);
        drawGifts(p, t);
        drawFoliage(p, t);
        drawGarlands(p, t);
        drawBaubles(p, t);
        drawCandles(p, t);
        drawCandyCanes(p, t);
        drawBells(p, t);
        drawSnowflakeMedallions(p, t);
        drawStarTopper(p, t);
        drawAmbientSnow(p, t);
        drawMerryChristmas(p, t);
    }

    private static void drawLights(Points p, double t) {
        double pulse = 0.88 + 0.12 * sin(t * 2.2);
        // 顶星暖金光
        p.pointLight(CX, STAR_Y, CZ, GOLD_LIGHT, 0.85 * pulse, 16.0);
        // 树身暖光与水面镜面反射光源
        p.waterLight(CX, STAR_Y * 0.65, CZ, GOLD_RICH, 1.15 * pulse);
        p.waterLight(CX - 3.2, TREE_BOTTOM + 4.0, CZ - 2.0, RUBY, 0.72);
        p.waterLight(CX + 3.2, TREE_BOTTOM + 4.0, CZ - 2.0, PINE_BRIGHT, 0.68);
        p.waterLight(CX, 2.2, CZ - 8.2, GOLD_RICH, 0.85);
    }

    /** 树干与悬浮于镜面水域上的雪金底座圆环。 */
    private static void drawPedestalAndTrunk(Points p, double t) {
        // 树干 (y: BASE_Y .. TREE_BOTTOM + 1.0)
        int rings = 14;
        for (int i = 0; i < rings; i++) {
            double u = i / (double) (rings - 1);
            double y = BASE_Y + u * 2.8;
            double r = 0.92 - 0.24 * u;
            int segs = 14;
            for (int j = 0; j < segs; j++) {
                double a = 2 * PI * j / segs + (i % 2) * (PI / segs);
                int col = ((i + j) % 3 == 0) ? TRUNK_LIGHT : TRUNK_DARK;
                p.dot(CX + cos(a) * r, y, CZ + sin(a) * r, 0.095, col, 0.86);
            }
        }
        // 雪晶底座双层圆环 + 十二芒星地纹
        double outerR = 6.9, innerR = 4.6;
        for (int i = 0; i < 120; i++) {
            double a = 2 * PI * i / 120.0;
            double twinkle = 0.72 + 0.28 * sin(t * 1.8 + i * 0.45);
            int col = (i % 4 == 0) ? GOLD_RICH : ICE_CRYSTAL;
            p.dot(CX + cos(a) * outerR, BASE_Y, CZ + sin(a) * outerR, 0.068, col, 0.75 * twinkle);
            if (i % 2 == 0) {
                p.dot(CX + cos(a) * innerR, BASE_Y + 0.04, CZ + sin(a) * innerR, 0.055, GOLD_LIGHT, 0.55);
            }
        }
        // 底座外圈 12 盏冰金小灯柱
        for (int i = 0; i < 12; i++) {
            double a = 2 * PI * i / 12.0 + PI / 12.0;
            double lx = CX + cos(a) * outerR;
            double lz = CZ + sin(a) * outerR;
            p.sprite(Sprite.STAR, lx, BASE_Y + 0.38, lz, 0.22, (i % 2 == 0) ? GOLD_LIGHT : ICE_CRYSTAL, 0.92);
            p.sprite(Sprite.HALO, lx, BASE_Y + 0.38, lz, 0.42, (i % 2 == 0) ? GOLD_WARM : SAPPHIRE, 0.34);
            for (int k = 0; k < 3; k++) {
                p.dot(lx, BASE_Y + k * 0.12, lz, 0.048, GOLD_RICH, 0.75);
            }
        }
    }

    /** 7 层扇贝垂枝针叶：内深松绿、中翠绿、外缘微覆霜雪，保证轮廓清晰不糊成一团。 */
    private static void drawFoliage(Points p, double t) {
        int tiers = 7;
        for (int tier = 0; tier < tiers; tier++) {
            double u0 = tier / (double) tiers;
            double u1 = min(1.0, (tier + 1.18) / tiers);
            double yBottom = TREE_BOTTOM + u0 * TREE_HEIGHT;
            double yTop = TREE_BOTTOM + u1 * TREE_HEIGHT;
            double rBottom = TREE_RADIUS * pow(1.0 - u0 * 0.88, 0.92);
            double rTop = TREE_RADIUS * pow(1.0 - u1 * 0.96, 0.92) * 0.52;
            int lobes = 10 - tier / 2;
            double phase = tier * 0.73;

            int rows = 7;
            for (int row = 0; row < rows; row++) {
                double v = row / (double) (rows - 1); // 0 = 枝裙下缘，1 = 枝裙上缘
                double baseR = rBottom + (rTop - rBottom) * v;
                double baseY = yBottom + (yTop - yBottom) * v;
                int count = max(24, (int) round(baseR * 15.5));
                for (int i = 0; i < count; i++) {
                    double a = 2 * PI * i / count + row * 0.17 + phase;
                    // 扇贝形枝瓣外展与微垂
                    double lobeWave = 0.5 + 0.5 * cos(lobes * (a - phase));
                    double skirtFactor = (1.0 - v);
                    double r = baseR * (0.84 + 0.22 * lobeWave * skirtFactor);
                    double droop = -0.52 * skirtFactor * (0.35 + 0.65 * lobeWave);
                    double jitterR = 0.09 * sin(i * 12.7 + tier * 5.3 + row * 3.1);
                    double jitterY = 0.06 * cos(i * 9.3 + tier * 7.1);

                    double x = CX + cos(a) * (r + jitterR);
                    double y = baseY + droop + jitterY;
                    double z = CZ + sin(a) * (r + jitterR);

                    int col;
                    double size;
                    double alpha;
                    if (row == 0 && lobeWave > 0.72) {
                        // 枝梢霜雪高光，勾勒层叠轮廓
                        col = FROST_TIP;
                        size = 0.064;
                        alpha = 0.82;
                    } else if (v < 0.35 && lobeWave > 0.45) {
                        col = PINE_BRIGHT;
                        size = 0.066;
                        alpha = 0.70;
                    } else if ((i + row) % 3 == 0) {
                        col = PINE_MID;
                        size = 0.068;
                        alpha = 0.64;
                    } else {
                        col = PINE_DEEP;
                        size = 0.072;
                        alpha = 0.60;
                    }
                    p.dot(x, y, z, size, col, alpha);
                }
            }
        }
    }

    /** 树身半径包络函数，供彩带、彩球、蜡烛、铃铛贴合外缘排布。 */
    private static double envelopeRadius(double hFrac) {
        return TREE_RADIUS * pow(max(0.02, 1.0 - hFrac * 0.94), 0.92);
    }

    /** 双螺旋金红灯串彩带：5.2 圈盘旋上升，带垂弧波浪与星点微闪。 */
    private static void drawGarlands(Points p, double t) {
        int steps = 380;
        double turns = 5.2;
        for (int strand = 0; strand < 2; strand++) {
            double offset = strand * PI;
            boolean gold = (strand == 0);
            for (int i = 0; i < steps; i++) {
                double u = i / (double) (steps - 1);
                double a = u * turns * 2 * PI + offset;
                // 轻微垂弧感
                double swag = -0.22 * abs(sin(a * 3.0)) * (1.0 - u * 0.6);
                double r = envelopeRadius(u) + 0.34;
                double y = TREE_BOTTOM + 0.4 + u * (TREE_HEIGHT - 0.9) + swag;
                double x = CX + cos(a) * r;
                double z = CZ + sin(a) * r;

                double shimmer = 0.72 + 0.28 * sin(t * 3.1 - u * 18.0 + strand * 2.1);
                if (i % 14 == 0) {
                    p.sprite(Sprite.STAR, x, y, z, 0.20, gold ? GOLD_LIGHT : RUBY_LIGHT, 0.92 * shimmer);
                } else {
                    int col = gold ? ((i % 3 == 0) ? GOLD_LIGHT : GOLD_RICH)
                                   : ((i % 3 == 0) ? RUBY_LIGHT : RUBY);
                    p.sprite(Sprite.CORE, x, y, z, 0.072, col, 0.88 * shimmer);
                }
            }
        }
    }

    /** 30 枚宝石色立体圣诞彩球（球面经纬点 + 白色高光 + 金色吊扣）。 */
    private static void drawBaubles(Points p, double t) {
        int count = 30;
        double goldenAngle = 2.39996323;
        for (int i = 0; i < count; i++) {
            double u = 0.08 + 0.80 * (i / (double) (count - 1));
            double a = i * goldenAngle + 0.35;
            double r = envelopeRadius(u) + 0.48;
            double bx = CX + cos(a) * r;
            double by = TREE_BOTTOM + 0.5 + u * (TREE_HEIGHT - 1.4);
            double bz = CZ + sin(a) * r;

            int color = BAUBLE_COLORS[i % BAUBLE_COLORS.length];
            double br = 0.32 - 0.08 * u;
            double pulse = 0.84 + 0.16 * sin(t * 2.4 + i * 1.3);

            // 球面三圈纬线点阵
            for (int ring = -1; ring <= 1; ring++) {
                double lat = ring * 0.62;
                double rr = br * cos(lat);
                double yy = by + br * sin(lat);
                int segs = (ring == 0) ? 8 : 6;
                for (int s = 0; s < segs; s++) {
                    double sa = 2 * PI * s / segs + ring * 0.4;
                    p.dot(bx + cos(sa) * rr, yy, bz + sin(sa) * rr, 0.062, color, 0.92 * pulse);
                }
            }
            // 球心暖光 + 前向白色高光点 + 顶部金扣
            p.sprite(Sprite.CORE, bx, by, bz, br * 0.52, color, 0.55 * pulse);
            p.dot(bx - br * 0.25, by + br * 0.32, bz - br * 0.45, 0.055, SNOW_WHITE, 0.95);
            p.dot(bx, by + br + 0.07, bz, 0.065, GOLD_RICH, 0.92);
        }
    }

    /** 18 支枝头小蜡烛：乳白烛身 + 轻颤暖橙烛火。 */
    private static void drawCandles(Points p, double t) {
        int count = 18;
        for (int i = 0; i < count; i++) {
            double u = 0.12 + 0.72 * (i / (double) (count - 1));
            double a = i * 1.92 + 0.9;
            double r = envelopeRadius(u) + 0.42;
            double cx = CX + cos(a) * r;
            double cy = TREE_BOTTOM + 0.65 + u * (TREE_HEIGHT - 1.8);
            double cz = CZ + sin(a) * r;

            // 烛身 4 点
            for (int k = 0; k < 4; k++) {
                p.dot(cx, cy + k * 0.13, cz, 0.056, SNOW_WHITE, 0.90);
            }
            // 摇曳烛焰
            double flick = sin(t * 7.5 + i * 2.7) * 0.025;
            double fx = cx + flick;
            double fy = cy + 0.56 + abs(flick) * 0.6;
            p.sprite(Sprite.CORE, fx, fy, cz, 0.11, GOLD_LIGHT, 0.96);
            p.sprite(Sprite.HALO, fx, fy + 0.03, cz, 0.28, GOLD_WARM, 0.42);
        }
    }

    /** 8 根红白条纹立体拐杖糖（6 根悬挂树身，2 根立于礼物圈两侧）。 */
    private static void drawCandyCanes(Points p, double t) {
        // 6 根悬挂在树身中下层
        for (int i = 0; i < 6; i++) {
            double u = 0.16 + 0.42 * (i / 5.0);
            double a = (i * 2 * PI / 6.0) - PI * 0.5 + 0.22;
            double r = envelopeRadius(u) + 0.58;
            double x = CX + cos(a) * r;
            double y = TREE_BOTTOM + 0.6 + u * (TREE_HEIGHT - 2.0);
            double z = CZ + sin(a) * r;
            drawOneCandyCane(p, x, y, z, a + PI * 0.5, 0.95, 0.22 * ((i % 2 == 0) ? 1 : -1));
        }
        // 2 根大号拐杖糖分列底座前侧左右
        drawOneCandyCane(p, CX - 5.4, BASE_Y + 0.2, CZ - 3.6, 0.18, 1.85, -0.15);
        drawOneCandyCane(p, CX + 5.4, BASE_Y + 0.2, CZ - 3.6, -0.18, 1.85, 0.15);
    }

    private static void drawOneCandyCane(Points p, double ox, double oy, double oz, double yaw, double scale, double tilt) {
        double cosY = cos(yaw), sinY = sin(yaw);
        double cosT = cos(tilt), sinT = sin(tilt);
        int pts = 26;
        for (int i = 0; i < pts; i++) {
            double s = i / (double) (pts - 1);
            double lx, ly;
            if (s < 0.68) {
                // 笔直糖杆
                lx = 0;
                ly = (s / 0.68) * 1.15 * scale;
            } else {
                // 顶部 J 形弯钩
                double ang = ((s - 0.68) / 0.32) * PI;
                double hr = 0.26 * scale;
                lx = hr - hr * cos(ang);
                ly = 1.15 * scale + hr * sin(ang);
            }
            // 平面倾斜 + 绕 Y 轴朝向
            double rx = lx * cosT - ly * sinT;
            double ry = lx * sinT + ly * cosT;
            double wx = ox + rx * cosY;
            double wy = oy + ry;
            double wz = oz + rx * sinY;
            int col = ((i / 2) % 2 == 0) ? RUBY : SNOW_WHITE;
            p.dot(wx, wy, wz, 0.068 * min(1.25, scale), col, 0.95);
        }
    }

    /** 6 枚金色圣诞铃铛（配红丝带蝴蝶结与摇摆铃舌）。 */
    private static void drawBells(Points p, double t) {
        int count = 6;
        for (int i = 0; i < count; i++) {
            double a = (i * 2 * PI / count) - PI * 0.5;
            double u = 0.24 + (i % 2) * 0.12;
            double r = envelopeRadius(u) + 0.62;
            double bx = CX + cos(a) * r;
            double by = TREE_BOTTOM + 0.8 + u * (TREE_HEIGHT - 2.0);
            double bz = CZ + sin(a) * r;
            double swing = 0.10 * sin(t * 2.1 + i * 1.1);

            // 铃铛喇叭形轮廓（5 圈）
            for (int ring = 0; ring < 5; ring++) {
                double v = ring / 4.0; // 0 = 顶部，1 = 铃口
                double rad = 0.12 + 0.32 * pow(v, 1.35);
                double yy = by + 0.42 - v * 0.68;
                int segs = 6 + ring * 2;
                for (int s = 0; s < segs; s++) {
                    double sa = 2 * PI * s / segs;
                    p.dot(bx + swing * v + cos(sa) * rad, yy, bz + sin(sa) * rad,
                          0.058, (ring == 4) ? GOLD_LIGHT : GOLD_RICH, 0.93);
                }
            }
            // 铃舌
            p.sprite(Sprite.CORE, bx + swing * 1.25, by - 0.34, bz, 0.085, GOLD_WARM, 0.95);
            // 顶部红色蝴蝶结（左右两环）
            double tx = -sin(a), tz = cos(a);
            for (int side : new int[]{-1, 1}) {
                for (int k = 0; k < 6; k++) {
                    double ka = 2 * PI * k / 6.0;
                    double off = side * (0.16 + 0.11 * cos(ka));
                    double dy = 0.50 + 0.09 * sin(ka);
                    p.dot(bx + tx * off, by + dy, bz + tz * off, 0.052, RUBY, 0.95);
                }
            }
            p.dot(bx, by + 0.49, bz, 0.062, RUBY_LIGHT, 0.96);
        }
    }

    /** 8 枚环绕树身缓缓自转的六角冰晶雪花挂饰。 */
    private static void drawSnowflakeMedallions(Points p, double t) {
        int count = 8;
        for (int i = 0; i < count; i++) {
            double u = 0.28 + 0.58 * (i / (double) (count - 1));
            double a = i * 2.15 + 0.55;
            double r = envelopeRadius(u) + 1.15;
            double sx = CX + cos(a) * r;
            double sy = TREE_BOTTOM + 0.8 + u * (TREE_HEIGHT - 1.6) + 0.18 * sin(t * 1.4 + i);
            double sz = CZ + sin(a) * r;
            double rot = t * 0.45 * ((i % 2 == 0) ? 1 : -1) + i;
            double size = 0.52 - 0.12 * u;

            // 让雪花面向外侧切平面
            double nx = -sin(a), nz = cos(a);
            p.sprite(Sprite.STAR, sx, sy, sz, 0.16, SNOW_WHITE, 0.94);
            for (int arm = 0; arm < 6; arm++) {
                double ang = rot + arm * PI / 3.0;
                double dx = cos(ang), dy = sin(ang);
                for (int step = 1; step <= 4; step++) {
                    double d = size * step / 4.0;
                    double px = sx + nx * dx * d;
                    double py = sy + dy * d;
                    double pz = sz + nz * dx * d;
                    p.dot(px, py, pz, 0.044, (step == 4) ? SNOW_WHITE : ICE_CRYSTAL, 0.88);
                    // 第 3 节加 V 形侧枝
                    if (step == 3) {
                        for (int side : new int[]{-1, 1}) {
                            double ba = ang + side * 0.72;
                            double bd = size * 0.28;
                            p.dot(px + nx * cos(ba) * bd, py + sin(ba) * bd, pz + nz * cos(ba) * bd,
                                  0.036, ICE_CRYSTAL, 0.80);
                        }
                    }
                }
            }
        }
    }

    /** 树顶立体八芒伯利恒之星 + 光环 + 环绕钻星。 */
    private static void drawStarTopper(Points p, double t) {
        double pulse = 0.88 + 0.12 * sin(t * 2.8);
        // 中心强光核与柔光晕
        p.sprite(Sprite.HALO, CX, STAR_Y, CZ, 1.95 * pulse, GOLD_WARM, 0.48);
        p.sprite(Sprite.STAR, CX, STAR_Y, CZ, 1.05 * pulse, GOLD_LIGHT, 0.98);
        p.sprite(Sprite.CORE, CX, STAR_Y, CZ, 0.32, SNOW_WHITE, 0.98);

        // 4 条主星芒（上下左右）+ 4 条斜向星芒
        for (int ray = 0; ray < 8; ray++) {
            double ang = ray * PI / 4.0;
            boolean main = (ray % 2 == 0);
            double len = main ? 1.75 : 1.08;
            int steps = main ? 12 : 8;
            for (int k = 1; k <= steps; k++) {
                double f = k / (double) steps;
                double px = CX + cos(ang) * len * f;
                double py = STAR_Y + sin(ang) * len * f;
                int col = (f < 0.45) ? SNOW_WHITE : GOLD_RICH;
                p.sprite(Sprite.CORE, px, py, CZ, 0.095 * (1.0 - 0.55 * f), col, 0.95 * (1.0 - 0.25 * f));
            }
        }
        // 前后 Z 轴立体星芒，侧看同样饱满
        for (int side : new int[]{-1, 1}) {
            for (int k = 1; k <= 7; k++) {
                double f = k / 7.0;
                p.sprite(Sprite.CORE, CX, STAR_Y, CZ + side * 0.85 * f,
                         0.082 * (1.0 - 0.5 * f), (f < 0.4) ? SNOW_WHITE : GOLD_LIGHT, 0.90);
            }
        }
        // 外环金丝光圈与 6 颗环绕钻星
        for (int i = 0; i < 48; i++) {
            double a = 2 * PI * i / 48.0 + t * 0.35;
            p.dot(CX + cos(a) * 1.48, STAR_Y + sin(a) * 1.48, CZ, 0.044, GOLD_LIGHT, 0.62);
        }
        for (int i = 0; i < 6; i++) {
            double a = 2 * PI * i / 6.0 + t * 0.65;
            double ox = CX + cos(a) * 1.95;
            double oy = STAR_Y + sin(a) * 1.95 * 0.62;
            double oz = CZ + sin(a) * 0.95;
            p.sprite(Sprite.STAR, ox, oy, oz, 0.22, GOLD_LIGHT, 0.88);
        }
    }

    /** 树下 8 个立体包装礼物盒（盒身 + 十字丝带 + 顶结）。 */
    private static void drawGifts(Points p, double t) {
        // {角度, 半径, 宽, 高, 朝向, 盒身色, 丝带色}
        double[][] specs = {
            {-2.35, 3.3, 1.35, 1.15,  0.25, RUBY,        GOLD_RICH},
            {-1.80, 4.1, 1.15, 0.95, -0.30, SAPPHIRE,    SNOW_WHITE},
            {-1.28, 3.6, 1.45, 1.25,  0.15, PINE_BRIGHT, GOLD_RICH},
            {-0.78, 4.0, 1.15, 1.00, -0.20, CYRENE_ROSE, GOLD_LIGHT},
            { 0.35, 3.5, 1.30, 1.10,  0.40, AMETHYST,    GOLD_LIGHT},
            { 1.15, 3.8, 1.20, 0.95, -0.35, RUBY,        SNOW_WHITE},
            { 2.05, 3.6, 1.35, 1.15,  0.22, GOLD_WARM,   RUBY},
            { 2.85, 3.9, 1.10, 0.90, -0.18, SAPPHIRE,    GOLD_RICH},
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
        int edgeSteps = 6;
        // 12 条立体棱边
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
                      0.056, boxCol, 0.88);
            }
        }
        // 四个侧面与顶面十字丝带
        for (int k = 0; k <= 6; k++) {
            double f = -hw + w * k / 6.0;
            // 顶面两条十字带
            p.dot(cx + f * cosY, y0 + h + 0.02, cz + f * sinY, 0.058, ribCol, 0.96);
            p.dot(cx - f * sinY, y0 + h + 0.02, cz + f * cosY, 0.058, ribCol, 0.96);
            // 侧面四条竖直丝带
            double fy = h * k / 6.0;
            for (int s : new int[]{-1, 1}) {
                double sx = s * hw;
                p.dot(cx + sx * cosY, y0 + fy, cz + sx * sinY, 0.055, ribCol, 0.94);
                p.dot(cx - sx * sinY, y0 + fy, cz + sx * cosY, 0.055, ribCol, 0.94);
            }
        }
        // 顶部立体蝴蝶结（4 瓣小环）
        for (int loop = 0; loop < 4; loop++) {
            double la = yaw + loop * PI * 0.5 + PI * 0.25;
            for (int k = 0; k < 5; k++) {
                double ka = 2 * PI * k / 5.0;
                double rad = 0.14 + 0.10 * cos(ka);
                double dy = h + 0.14 + 0.11 * sin(ka);
                p.dot(cx + cos(la) * rad, y0 + dy, cz + sin(la) * rad, 0.052, ribCol, 0.96);
            }
        }
        p.sprite(Sprite.CORE, cx, y0 + h + 0.14, cz, 0.09, ribCol, 0.95);
    }

    /** 树周轻柔飘雪与上升星尘（保持稀疏，不遮挡树身与艺术字）。 */
    private static void drawAmbientSnow(Points p, double t) {
        // 140 片缓慢飘落雪花
        for (int i = 0; i < 140; i++) {
            double a = i * 2.399963 + 0.12 * sin(t * 0.4 + i);
            double r = 7.6 + 6.5 * ((i * 37 % 100) / 100.0);
            double fall = ((i * 0.193 + t * (0.55 + (i % 5) * 0.08)) % 1.0);
            double y = 26.5 - fall * 25.5;
            double drift = 0.45 * sin(t * 0.7 + i * 1.7);
            double x = CX + cos(a) * r + drift;
            double z = CZ + sin(a) * r;
            double alpha = 0.62 * sin(PI * fall);
            p.dot(x, y, z, 0.048 + (i % 3) * 0.012, (i % 3 == 0) ? ICE_CRYSTAL : SNOW_WHITE, alpha);
        }
        // 环绕树身的柔和星尘螺旋
        for (int i = 0; i < 90; i++) {
            double u = (i / 90.0 + t * 0.025) % 1.0;
            double a = u * 4.0 * PI + t * 0.25;
            double r = envelopeRadius(u) + 1.85 + 0.35 * sin(u * 12.0 + t);
            double y = TREE_BOTTOM + u * TREE_HEIGHT;
            double alpha = 0.55 * sin(PI * u);
            p.sprite(Sprite.STAR, CX + cos(a) * r, y, CZ + sin(a) * r, 0.14,
                     (i % 2 == 0) ? GOLD_LIGHT : ICE_CRYSTAL, alpha);
        }
    }

    /** 树下正前方 "Merry Christmas" 英文花体艺术字（深色衬底 + 金香槟渐变 + 两侧卷草冬青纹饰）。 */
    private static void drawMerryChristmas(Points p, double t) {
        double textY = 2.05;
        double textZ = CZ - 8.6; // 39.4，位于底座前缘之外，从正北观看时清晰落在树下水面之上
        double textHeight = 2.35; // 对应总宽约 16.4 格

        for (int i = 0; i < ChristmasText.COUNT; i++) {
            double nx = ChristmasText.XY[i * 2] / 1000.0;
            double ny = ChristmasText.XY[i * 2 + 1] / 1000.0;

            // 面向 -Z 观察者：屏幕从左到右对应世界坐标 X 减小
            double wx = CX - nx * textHeight;
            double wy = textY + ny * textHeight;
            // 轻微柔和弧度，让文字优雅环抱圣诞树底缘
            double wz = textZ + 0.012 * (wx - CX) * (wx - CX);

            // 沿文字横向流动的香槟金微光波
            double wave = 0.5 + 0.5 * sin(t * 2.2 - nx * 1.45);
            int col = (ny > 0.12 || wave > 0.72) ? GOLD_LIGHT : GOLD_RICH;
            double alpha = 0.90 + 0.10 * wave;

            // 深色背衬，保证在镜面反光和树底礼物前依旧字迹锐利清晰
            p.sprite(Sprite.CORE, wx, wy, wz + 0.09, 0.095, TEXT_SHADOW, 0.72);
            p.sprite(Sprite.CORE, wx, wy, wz, 0.056, col, alpha);

            if (i % 53 == 0 && wave > 0.65) {
                p.sprite(Sprite.STAR, wx, wy, wz - 0.04, 0.19, SNOW_WHITE, 0.85 * wave);
            }
        }

        // 下方优雅金丝底线与居中菱星
        double halfSpan = textHeight * ChristmasText.ASPECT * 0.44;
        for (int i = -60; i <= 60; i++) {
            double f = i / 60.0;
            if (abs(f) < 0.045) continue; // 中央留给菱星
            double wx = CX - f * halfSpan;
            double wy = textY - textHeight * 0.62 + 0.12 * cos(f * PI * 0.5);
            double wz = textZ + 0.012 * (wx - CX) * (wx - CX);
            double taper = 1.0 - abs(f);
            p.dot(wx, wy, wz, 0.042 * (0.5 + 0.5 * taper), GOLD_RICH, 0.78 * sqrt(taper));
        }
        p.sprite(Sprite.STAR, CX, textY - textHeight * 0.50, textZ, 0.26, GOLD_LIGHT, 0.95);

        // 左右两侧冬青叶与红浆果纹饰
        for (int side : new int[]{-1, 1}) {
            double fx = CX + side * (halfSpan + 1.05);
            double fy = textY - 0.05;
            double fz = textZ + 0.012 * (fx - CX) * (fx - CX);
            // 3 颗红浆果
            p.sprite(Sprite.CORE, fx, fy, fz, 0.088, RUBY, 0.96);
            p.sprite(Sprite.CORE, fx + side * 0.16, fy + 0.11, fz, 0.078, RUBY, 0.94);
            p.sprite(Sprite.CORE, fx + side * 0.15, fy - 0.12, fz, 0.078, RUBY_LIGHT, 0.94);
            // 2 片舒展冬青绿叶 + 金色卷须
            for (int leaf : new int[]{-1, 1}) {
                for (int k = 1; k <= 8; k++) {
                    double s = k / 8.0;
                    double lx = fx + side * (0.18 + s * 0.78);
                    double ly = fy + leaf * (0.12 + s * 0.46) + 0.10 * sin(s * PI);
                    p.dot(lx, ly, fz, 0.050, (k > 5) ? PINE_BRIGHT : PINE_MID, 0.88);
                }
            }
            p.sprite(Sprite.STAR, fx + side * 1.15, fy, fz, 0.18, GOLD_LIGHT, 0.85);
        }
    }
}
