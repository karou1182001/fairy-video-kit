// Copia ../brand a public/brand para que las plantillas usen el logo y las fuentes.
import {cpSync, mkdirSync, rmSync} from 'node:fs';
import {dirname, join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const dest = join(root, 'public', 'brand');
rmSync(dest, {recursive: true, force: true});
mkdirSync(join(root, 'public'), {recursive: true});
cpSync(join(root, '..', 'brand'), dest, {recursive: true});
console.log('brand/ copiado a remotion/public/brand');
