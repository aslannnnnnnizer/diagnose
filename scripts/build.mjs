import fs from 'node:fs'
import path from 'node:path'
import { build } from 'esbuild'
import { parse } from 'yaml'
const modules = JSON.parse(fs.readFileSync('dsh/paths.json'))
const rows = ['base','headless'].flatMap(k=>parse(fs.readFileSync('dsh/packages/bundle/'+k+'/cordis.patch.yml','utf8'))[0].insert)
const imports = [...new Set([...rows.map(r=>r.name),'@deepseek-ai/dsh-mcp-client'])]
const result = await build({
  entryPoints:['dsh/apps/cli/main.ts'],bundle:true,format:'esm',platform:'node',target:'node24',
  outfile:'build/worker.mjs',metafile:true,keepNames:true,
  plugins:[{name:'diagnose',setup(b){
    b.onResolve({filter:/^profile:registry$/},()=>({path:'registry',namespace:'profile'}))
    b.onLoad({filter:/.*/,namespace:'profile'},()=>({
      resolveDir:process.cwd(),
      contents: imports.map((n,i)=>'import * as P'+i+' from '+JSON.stringify(n)).join('\n')+
        '\nexport const catalog={'+imports.map((n,i)=>JSON.stringify(n)+':P'+i).join(',')+'};export const rows='+JSON.stringify(rows)
    }))
    b.onResolve({filter:/^[^./]/},({path:n})=>{
      const key=n.split('/').slice(0,n.startsWith('@')?2:1).join('/')
      if (key.startsWith('@deepseek-ai/') && !modules[key] && key!=='@deepseek-ai/node-addon-system') throw Error('excluded import '+n)
      if (!modules[key]) return {external:true}
      const m=modules[key]
      const file=m.exports['.'+n.slice(key.length)]||'src/index.ts'
      return {path:path.resolve('dsh',m.dir,file)}
    })
  }}]
})
const inputs=Object.keys(result.metafile.inputs).sort()
fs.writeFileSync('build/sources.json',JSON.stringify(inputs,null,2))
console.log('DSH sources',inputs.length)
