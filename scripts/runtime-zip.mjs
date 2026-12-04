import { cpSync, mkdirSync, mkdtempSync, rmSync, copyFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve } from 'node:path';
import { zip } from './package-app.mjs';
export function runtimeZip(root, output) {
  const stage=mkdtempSync(resolve(tmpdir(),'veratag-package-'));
  try {
    for(const file of ['pyproject.toml','MANIFEST.in','PYPI.md','LICENSE','TRADEMARKS.md','THIRD_PARTY_NOTICES.txt']) copyFileSync(resolve(root,file),resolve(stage,file));
    cpSync(resolve(root,'src/python/veratag'),resolve(stage,'src/python/veratag'),{recursive:true,filter:source=>!/(?:^|[\\/])__pycache__(?:[\\/]|$)|\.(?:pyc|map)$/.test(source)});
    const staticDir=resolve(stage,'src/python/veratag/static/veratag'); mkdirSync(staticDir,{recursive:true});
    for(const dir of ['admin','flags','icons','logos','poppins']) { rmSync(resolve(staticDir,dir),{recursive:true,force:true}); cpSync(resolve(root,'assets',dir),resolve(staticDir,dir),{recursive:true}); }
    zip(stage,output);
  } finally { rmSync(stage,{recursive:true,force:true}); }
}
