import { spawnSync } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
export function run(command, args, options = {}) {
  const result = spawnSync(command, args, {stdio:'inherit', ...options});
  if (result.error) throw Error(`${command}: ${result.error.message}`);
  if (result.status !== 0) throw Error(`${command} ${args.join(' ')} exited ${result.status ?? result.signal}`);
}
export function npm(args, options = {}) {
  const cli = [process.env.npm_execpath, resolve(dirname(process.execPath),'../lib/node_modules/npm/bin/npm-cli.js'), resolve(dirname(process.execPath),'node_modules/npm/bin/npm-cli.js')].find(p => p && existsSync(p));
  if (!cli) throw Error('Cannot locate npm-cli.js');
  run(process.execPath,[cli,...args],options);
}
