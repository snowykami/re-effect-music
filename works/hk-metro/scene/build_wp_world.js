// script.name=Build HK WorldPainter Project
// script.description=Import 16-bit heightmap into a ready-to-preview Minecraft 1.18+ (.world) file

var heightMapPath = arguments[0];
var outWorldPath = arguments[1];
var worldName = arguments[2] || 'HK-Victoria-1to1';

if (!heightMapPath || !outWorldPath) {
    throw "Usage: wpscript build_wp_world.js <heightmap.png> <out.world> [name]";
}

print("Loading 16-bit heightmap: " + heightMapPath);
var heightMap = wp.getHeightMap().fromFile(heightMapPath).go();

// 精确线性映射：16-bit [0, 65535] -> MC Y [-64, 319]，海平面 Y = 0
var world = wp.createWorld()
    .fromHeightMap(heightMap)
    .fromLevels(0, 65535)
    .toLevels(-64, 319)
    .withWaterLevel(0)
    .withLowerBuildLimit(-64)
    .withUpperBuildLimit(320)
    .go();

world.setName(worldName);

print("Saving WorldPainter project: " + outWorldPath);
wp.saveWorld(world).toFile(outWorldPath).go();
print("Done: " + outWorldPath);
