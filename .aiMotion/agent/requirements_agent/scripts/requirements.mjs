import { load,validateReview,run,pool,render } from './workflow.mjs';

const [command,...args] = process.argv.slice(2);
const json = x => console.log(JSON.stringify(x,null,2));
try {
  if (command === 'check' && args.length === 1) {
    const r = load(args[0]);
    validateReview(r);
    json({id:r.id,revision:r.revision,structure:'valid'});
  } else if (['run','spec'].includes(command) && [1,2].includes(args.length)) {
    const [s,previous] = args.map(load);
    if (command === 'spec') console.log(render(s,previous));
    else json(run(s,previous));
  } else if (command === 'pool' && args.length) {
    json(pool(args.map(load)));
  } else if (command === 'mcp' && args[2] === '--' && args.length>=4) {
    const {collect} = await import('./mcp.mjs');
    const [file,allow,,program,...argv] = args;
    json(await collect(file === 'list' ? [] : load(file),new Set(allow.split(',')),program,argv));
  } else {
    throw Error('check <review> | run/spec <session> [previous] | pool <sessions...> | mcp <list|plan> <allowed-tools> -- <trusted-program> [args...]');
  }
} catch (e) {
  console.error(e instanceof SyntaxError ? '输入 JSON 格式错误' : e.message);
  process.exitCode = 1;
}
