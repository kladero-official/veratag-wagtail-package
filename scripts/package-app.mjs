import { readdirSync, readFileSync, writeFileSync, lstatSync } from 'node:fs';
import { resolve, relative, sep } from 'node:path';
import { deflateRawSync } from 'node:zlib';
const text=/\.(?:py|json|toml|md|txt|html|css|m?js|tsx?|svg|in)$/i;
export function list(root) {
  const walk=dir=>readdirSync(dir).flatMap(name=>{
    const file=resolve(dir,name); const stat=lstatSync(file);
    if(stat.isSymbolicLink()) throw Error(`Symlink forbidden: ${file}`);
    if(stat.isDirectory()) return walk(file);
    if(!stat.isFile()) throw Error(`Nonregular file: ${file}`);
    return [file];
  });
  return walk(root).map(file=>relative(root,file).split(sep).join('/')).sort();
}
export function crc32(data) {
  let crc=0xffffffff;
  for(const byte of data) { crc^=byte; for(let i=0;i<8;i++) crc=(crc>>>1)^((crc&1)?0xedb88320:0); }
  return (crc^0xffffffff)>>>0;
}
export function zip(root, output) {
  const chunks=[], central=[]; let offset=0;
  const names = new Set();
  for(const path of list(root)) {
    if(path.split('/').some(part=>!part||part==='..'||part==='.')||path.includes('\\')||path.startsWith('/')||/^[A-Za-z]:/.test(path)) throw Error(`Unsafe path: ${path}`);
    const normalized = path.normalize('NFC').toLowerCase();
    if (names.has(normalized)) throw Error(`Archive entry collision: ${path}`);
    names.add(normalized);
    const name=Buffer.from(path); const raw=readFileSync(resolve(root,path));
    if (name.length > 65535 || raw.length > 0xffffffff || offset > 0xffffffff) throw Error(`ZIP32 entry limit exceeded: ${path}`);
    const reused = /^(?:assets|src\/python\/veratag\/static\/veratag)\/(?:flags|icons|logos|poppins)\//.test(path);
    const body=!reused && (text.test(path)||path==='LICENSE')?Buffer.from(raw.toString('utf8').replaceAll('\r\n','\n')):raw;
    const data=deflateRawSync(body,{level:9}), crc=crc32(body);
    const h=Buffer.alloc(30); h.writeUInt32LE(0x04034b50); h.writeUInt16LE(20,4); h.writeUInt16LE(0x800,6); h.writeUInt16LE(8,8); h.writeUInt16LE(0x5021,12); h.writeUInt32LE(crc,14); h.writeUInt32LE(data.length,18); h.writeUInt32LE(body.length,22); h.writeUInt16LE(name.length,26);
    const c=Buffer.alloc(46); c.writeUInt32LE(0x02014b50); c.writeUInt16LE(20,4); c.writeUInt16LE(20,6); h.copy(c,8,6,28); c.writeUInt32LE(offset,42);
    chunks.push(h,name,data); central.push(c,name); offset+=h.length+name.length+data.length;
  }
  const directory=Buffer.concat(central);
  if (central.length / 2 > 65535 || directory.length > 0xffffffff || offset > 0xffffffff) throw Error("ZIP32 directory limit exceeded");
  const end=Buffer.alloc(22); end.writeUInt32LE(0x06054b50); end.writeUInt16LE(central.length/2,8); end.writeUInt16LE(central.length/2,10); end.writeUInt32LE(directory.length,12); end.writeUInt32LE(offset,16);
  writeFileSync(output,Buffer.concat([...chunks,directory,end]));
}

export function centralCrcs(data) {
  const end=data.length-22;
  if(end<0||data.readUInt32LE(end)!==0x06054b50||data.readUInt16LE(end+20)!==0) throw Error('Unsupported ZIP directory structure');
  const count=data.readUInt16LE(end+10), size=data.readUInt32LE(end+12);
  let offset=data.readUInt32LE(end+16);
  if(offset+size!==end) throw Error('Invalid ZIP directory size');
  const result=new Map();
  for(let i=0;i<count;i++) {
    if(offset+46>end||data.readUInt32LE(offset)!==0x02014b50) throw Error('Invalid ZIP central entry');
    const crc=data.readUInt32LE(offset+16), length=data.readUInt16LE(offset+28), extra=data.readUInt16LE(offset+30), comment=data.readUInt16LE(offset+32);
    const name=data.subarray(offset+46,offset+46+length).toString('utf8');
    if(result.has(name)) throw Error(`Duplicate ZIP entry: ${name}`);
    result.set(name,crc); offset+=46+length+extra+comment;
  }
  if(offset!==end) throw Error('ZIP directory entry count mismatch');
  return result;
}
