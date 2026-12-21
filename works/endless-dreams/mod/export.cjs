// 地图与客户端共用原谱节奏和运镜，TTML 不参与音符计时。
const studio = '../../../studio/'
const data = require('../../../engine/out/assets/endless-dreams/scene.json')
const motion = require(studio+'motion')
const {notes} = data
const {speeds,tracks,distance} = motion(notes)
const layout = require(studio+'world')(data,motion)
const {keyboard,corners,end} = layout
const {frame} = require(studio+'camera-track')
const keys = require(studio+'bridge-camera')(require(studio+'score')(frame),frame)
const {sections,tracks:audioTracks,orbitTurnsPerBeat} = require('./project.json')
const chapterNames = sections.map(([,name])=>name)
const chapters = sections.map(([seconds])=>seconds)
module.exports = {layout,keys,distance}
if (require.main === module) {
 console.log(JSON.stringify({keys,speeds,tracks,keyboard,corners,end,notes,chapters,chapterNames,audioTracks,orbitTurnsPerBeat,lyrics:data.lyrics,translations:data.translations,japanese:require("./lyrics.ja.json")}))
}
