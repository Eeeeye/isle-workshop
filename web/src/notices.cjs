const fs = require('node:fs')
const modules = ['react', 'react-dom', 'scheduler', 'lucide-react', 'three']
const notice = modules.map((name) => {
  const root = 'node_modules/' + name + '/'
  const pkg = JSON.parse(fs.readFileSync(root + 'package.json', 'utf8'))
  return name + ' ' + pkg.version + '\n\n' + fs.readFileSync(root + 'LICENSE', 'utf8').trim()
})
fs.writeFileSync('../dist/THIRD-PARTY.txt', notice.join('\n\n------------------\n\n') + '\n')
