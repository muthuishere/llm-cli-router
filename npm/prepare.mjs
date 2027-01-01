#!/usr/bin/env node
// Stage the built macOS arm64 binary inside the npm package folder.
// Usage: node npm/prepare.mjs [path-to-binary]   (default: ./llm-cli-router)

import {
  chmodSync,
  copyFileSync,
  mkdirSync,
  readFileSync,
  statSync,
} from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const src = resolve(process.argv[2] ?? join(root, 'llm-cli-router'));
const destDir = join(root, 'npm', 'vendor');
const dest = join(destDir, 'llm-cli-router-darwin-arm64');

let header;
try {
  header = readFileSync(src).subarray(0, 8);
} catch (err) {
  console.error(`prepare-npm: cannot read ${src}: ${err.message}`);
  console.error('Build it first with: blood build -o llm-cli-router');
  process.exit(1);
}

// Mach-O 64-bit little-endian, CPU_TYPE_ARM64. Refuse to stage anything else:
// the npm package declares os=darwin, cpu=arm64.
const MACHO_64_LE = 0xfeedfacf;
const CPU_TYPE_ARM64 = 0x0100000c;
if (
  header.length < 8 ||
  header.readUInt32LE(0) !== MACHO_64_LE ||
  header.readUInt32LE(4) !== CPU_TYPE_ARM64
) {
  console.error(
    `prepare-npm: ${src} is not a macOS arm64 Mach-O executable; ` +
      'this package only ships a darwin-arm64 binary.'
  );
  process.exit(1);
}

mkdirSync(destDir, { recursive: true });
copyFileSync(src, dest);
chmodSync(dest, 0o755);
console.log(`prepare-npm: staged ${dest} (${statSync(dest).size} bytes)`);
