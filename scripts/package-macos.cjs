// Synced folders can add FinderInfo while codesign is signing nested bundles.
// Build in a local temporary directory and export a single archive.
const { execFileSync } = require('node:child_process')
const { mkdtempSync, mkdirSync, rmSync } = require('node:fs')
const { tmpdir } = require('node:os')
const { join, resolve } = require('node:path')

if (process.platform !== 'darwin') throw new Error('Build this preview on macOS')
const staging = mkdtempSync(join(tmpdir(), 'marvi-build-'))
const output = resolve('dist')
const arch = process.arch
try {
  const run = (command, args) => execFileSync(command, args, { stdio: 'inherit' })
  run('electron-builder', [
    '--mac',
    '--dir',
    '--publish',
    'never',
    '--' + arch,
    '-c.directories.output=' + staging
  ])
  const bundle = join(staging, arch === 'x64' ? 'mac' : 'mac-' + arch, 'Marvi OS.app')
  require('./mac-python.cjs')(bundle)
  run('/usr/bin/codesign', ['--force', '--deep', '--sign', '-', '--timestamp=none', bundle])
  run('/usr/bin/codesign', ['--verify', '--deep', '--strict', bundle])
  mkdirSync(output, { recursive: true })
  run('/usr/bin/ditto', [
    '-c',
    '-k',
    '--keepParent',
    bundle,
    join(output, 'Marvi-OS-mac-' + arch + '.zip')
  ])
} finally {
  rmSync(staging, { recursive: true, force: true })
}
