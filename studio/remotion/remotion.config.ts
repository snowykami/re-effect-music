import {Config} from '@remotion/cli/config'
import {existsSync} from 'node:fs'
import {resolve} from 'node:path'

Config.setVideoImageFormat('png')
Config.setConcurrency(2)
Config.setChromiumOpenGlRenderer('swangle')
const browser = resolve('../../../video-workspace/node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell')
if (existsSync(browser)) Config.setBrowserExecutable(browser)
