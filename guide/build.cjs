const path = require('node:path')
const fs = require('node:fs')
const assert = require('node:assert/strict')
const { execFileSync } = require('node:child_process')
const esbuild = require('../web/node_modules/esbuild')
const data = require('../work/reader.json')
const probes = require('../work/probes.json')
const { measure } = require('./measure.cjs')
const base = path.resolve(__dirname, '..'),
  root = path.join(base, 'docs'),
  out = path.join(root, 'reader')
execFileSync(process.execPath, [path.join(__dirname, 'check.cjs')], { cwd: base, stdio: 'inherit' })
const w = path.join(base, 'web')
assert.equal(Object.keys(data.samples).length, 18)
assert.equal(probes.length, 684)
for (const r of Object.values(data.samples)) {
  const checks = measure(data, r, r.measure, r.workshop)
  assert.deepEqual(
    checks.filter((x) => !x.ok).map((x) => x.id),
    r.expected,
  )
}
for (const t of probes) {
  const checks = measure(data, data.samples[t.id], t.measures, t.workshop)
  assert.deepEqual(
    checks.map((x) => [x.id, x.value, x.bound, x.ok, x.proposal]),
    t.checks,
  )
}
console.log('18 cases · 684 parameter and workshop comparisons agree')
fs.mkdirSync(path.join(base, 'dist'), { recursive: true })
execFileSync(process.execPath, ['src/notices.cjs'], { cwd: w })
fs.copyFileSync(path.join(base, 'dist/THIRD-PARTY.txt'), path.join(out, 'THIRD-PARTY.txt'))
fs.copyFileSync(path.join(__dirname, 'index.html'), path.join(root, 'index.html'))
esbuild.buildSync({
  entryPoints: [path.join(__dirname, 'reader.jsx')],
  absWorkingDir: base,
  outdir: out,
  bundle: true,
  charset: 'utf8',
  nodePaths: [path.join(w, 'node_modules')],
  minify: true,
  legalComments: 'linked',
  target: 'es2022',
  external: ['/assets/*'],
})
// Normalize indentation in the bundled multiline GLSL sources.
const script = path.join(out, 'reader.js')
const source = fs.readFileSync(script, 'utf8')
fs.writeFileSync(script, source.replace(/[ \t]+$/gm, '').replace(/^ +(?=\t)/gm, ''))
const sheet = path.join(out, 'reader.css')
fs.writeFileSync(sheet, fs.readFileSync(sheet, 'utf8').replaceAll('/assets/studio/', './'))
assert(!fs.readFileSync(sheet, 'utf8').includes('/assets/'))
console.log('Static project guide ready in docs')
