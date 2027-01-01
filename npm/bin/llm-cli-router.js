#!/usr/bin/env node
'use strict';

// Launcher for the native llm-cli-router binary bundled in this package.
// This package ships a macOS arm64 binary only; there are no install scripts.

const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');

const SUPPORTED = 'darwin-arm64';
const here = `${process.platform}-${process.arch}`;
if (here !== SUPPORTED) {
  process.stderr.write(
    `llm-cli-router: this npm package only ships a ${SUPPORTED} binary (got ${here}).\n` +
      'Build from source on other platforms: https://github.com/muthuishere/llm-cli-router\n'
  );
  process.exit(1);
}

const binary = path.join(__dirname, '..', 'vendor', `llm-cli-router-${SUPPORTED}`);
if (!fs.existsSync(binary)) {
  process.stderr.write(`llm-cli-router: packaged binary is missing at ${binary}\n`);
  process.exit(1);
}

const child = spawn(binary, process.argv.slice(2), { stdio: 'inherit' });
child.on('error', (err) => {
  process.stderr.write(`llm-cli-router: could not start ${binary}: ${err.message}\n`);
  process.exit(1);
});
child.on('exit', (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code === null ? 1 : code);
});
