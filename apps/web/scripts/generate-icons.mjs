/**
 * Render the app icons from one SVG drawing.
 *
 * Run with `npm run icons` after changing the logo or the brand colors.
 * The PNG files are committed so that builds do not depend on this script.
 */
import { mkdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';

import sharp from 'sharp';

const YELLOW = '#FFD23F';
const INK = '#14213D';
const outputDir = fileURLToPath(new URL('../public/', import.meta.url));

/** A simple toolbox: handle, body, seam, and latch. */
function logo({ cornerRadius }) {
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <rect width="512" height="512" rx="${cornerRadius}" fill="${YELLOW}"/>
  <path d="M200 184v-24a28 28 0 0 1 28-28h56a28 28 0 0 1 28 28v24" fill="none" stroke="${INK}" stroke-width="30" stroke-linecap="round"/>
  <rect x="120" y="184" width="272" height="196" rx="30" fill="${INK}"/>
  <rect x="120" y="262" width="272" height="18" fill="${YELLOW}"/>
  <rect x="230" y="245" width="52" height="52" rx="12" fill="${YELLOW}"/>
</svg>`;
}

const rounded = logo({ cornerRadius: 112 });
const fullBleed = logo({ cornerRadius: 0 }); // Maskable icons are cropped by the system.

async function png(svg, size, name) {
  await sharp(Buffer.from(svg)).resize(size, size).png().toFile(`${outputDir}${name}`);
}

await mkdir(outputDir, { recursive: true });
await writeFile(`${outputDir}favicon.svg`, rounded);
await png(rounded, 192, 'icon-192.png');
await png(rounded, 512, 'icon-512.png');
await png(fullBleed, 512, 'icon-maskable-512.png');
await png(fullBleed, 180, 'apple-touch-icon.png');
console.log('Icons written to public/');
