// Use the desktop subset of the same locked Python workspace as Windows.
const { execFileSync } = require('node:child_process')
const { cpSync, mkdtempSync, rmSync, writeFileSync } = require('node:fs')
const { tmpdir } = require('node:os')
const { dirname, join, resolve } = require('node:path')

const repo = resolve(__dirname, '..')
const python = '3.12.16'
const uv = (...args) => execFileSync('uv', args, { cwd: repo, encoding: 'utf8' }).trim()

function install(bundle) {
  const tmp = mkdtempSync(join(tmpdir(), 'marvi-python-'))
  try {
    uv('python', 'install', '--no-bin', python)
    const interpreter = uv('python', 'find', '--managed-python', python)
    const constraints = join(tmp, 'constraints.txt')
    writeFileSync(
      constraints,
      uv(
        'export',
        '--frozen',
        '--no-hashes',
        '--no-emit-workspace',
        '--package',
        'marvi-os-gateway'
      )
    )
    const args = [
      'pip',
      'install',
      '-c',
      constraints,
      '-r',
      'services/gateway/requirements-macos.in'
    ]
    if (!bundle) {
      uv('venv', '--allow-existing', '--python', interpreter, 'services/gateway/.venv')
      uv(...args, '--python', 'services/gateway/.venv/bin/python', 'pytest', 'pytest-asyncio')
      return
    }
    uv('run', '--no-project', '--script', 'scripts/mac-voice.py')
    const root = join(bundle, 'Contents', 'Resources', 'chat')
    const copy = (src, dst) =>
      cpSync(src, dst, {
        recursive: true,
        verbatimSymlinks: true,
        filter: (path) => !path.endsWith('/__pycache__') && !path.endsWith('/site-packages')
      })
    for (const path of [
      'VERSION',
      'config',
      'prompts',
      'services/gateway/src',
      'services/gateway/dist/mac-voice'
    ]) {
      copy(join(repo, path), join(root, path))
    }
    const runtime = join(root, 'python')
    copy(dirname(dirname(interpreter)), runtime)
    uv(
      ...args,
      '--python',
      interpreter,
      '--target',
      join(runtime, 'lib/python3.12/site-packages'),
      '--link-mode',
      'copy'
    )
  } finally {
    rmSync(tmp, { recursive: true, force: true })
  }
}

if (require.main === module) install()
module.exports = install
