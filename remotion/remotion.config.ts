import {Config} from '@remotion/cli/config';
import {existsSync} from 'node:fs';

Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);

// En la nube usamos el Chromium ya instalado; si no existe, Remotion baja el suyo.
const chrome = process.env.REMOTION_CHROME ?? '/opt/pw-browsers/chromium';
if (existsSync(chrome)) {
  Config.setBrowserExecutable(chrome);
}
