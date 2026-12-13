import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync,readdirSync} from 'node:fs';
import {join,dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {spawnSync} from 'node:child_process';
import {parse} from 'yaml';
import {run,pool,load,validateReview,render} from '../scripts/workflow.mjs';
import {collect} from '../scripts/mcp.mjs';

const root=fileURLToPath(new URL('../',import.meta.url));
const repo=resolve(root,'../../..');
const example=name=>load(join(root,'examples',name+'.json'));
const pilot=()=>example('pilot');
const server=join(root,'tests/mock-mcp.mjs');
const plan=example('enterprise-plan');
function ready(){
  const s=pilot();
  s.review.state='review';
  s.review.questions=[];
  s.review.scope.board='QA-test-board';
  s.review.constraints.safety='assessed';
  s.review.constraints.assessment_ref='test-only-0001';
  s.coverage=s.coverage.slice(0,1);
  return s;
}
test('主入口、宿主注册、技能链接与名称对应',()=>{
  const paths=['requirements-agent.agent.md',...readdirSync(join(root,'skills')).map(n=>'skills/'+n+'/SKILL.md')];
  assert.equal(paths.length,5);
  const read=p=>readFileSync(p,'utf8');
  function meta(p,base=dirname(p)) {
    const text=read(p);
    for (const [,href] of text.matchAll(/\]\(([^)]+)\)/g)) {
      if(!href.startsWith('https:')) assert(existsSync(resolve(base,href)),href);
    }
    return parse(text.split(/^---\r?$/m)[1]);
  }
  for(const path of paths){
    const entry=join(root,'integrations/github',path.startsWith('skills')?'':'agents',path);
    const main=join(root,path),m=meta(main);
    const installed=join(repo,'.github',path.startsWith('skills')?'':'agents',path);
    assert.deepEqual(m,meta(entry,dirname(installed)));
    assert.equal(resolve(dirname(installed),read(entry).match(/\]\(([^)]+)\)/)[1]),main);
    if(path.startsWith('skills')) assert.equal(m.name,path.split('/')[1]);
    assert(m.description.length>10);
  }
  assert(read(join(root,'../README.md')).includes('requirements_agent/requirements-agent.agent.md'));
});
test('兼容原始需求契约，三组样例可生成可追溯规格',()=>{
  assert.deepEqual(example('review'),pilot().review);
  for (const name of ['pilot','competitor','literature']) {
    const s=example(name),out=run(s);
    assert.equal(out.status,'blocked');
    assert.equal(out.trace.length,3);
    assert(render(s).includes(s.review.requirement));
    for(const e of s.review.evidence) assert(render(s).includes(e.locator));
  }
});
test('演练证据可追溯至原始记录',()=>{
  for(const name of ['pilot','pilot-r2','competitor','literature']){
    for(const e of example(name).review.evidence)if(e.kind==='product')
      assert.equal(load(join(root,e.source))[e.locator],e.fact);
  }
});
test('提审只产生待人工审核状态，拒绝自批',()=>{
  const s=ready();
  assert.equal(run(s).status,'human-review');
  s.review.state='confirmed';
  assert.throws(()=>run(s));
});
for(const [label,mutate] of Object.entries({
  缺少证据:s=>s.review.evidence=[],
  重复编号:s=>s.review.evidence[1].id='E1',
  悬空引用:s=>s.review.acceptance[0].basis=['E999'],
  重复验收项:s=>s.review.acceptance[1].id='AC-1',
  历史丢失:s=>s.review.revision++,
  未知板型:s=>s.review.scope.board='待定',
  缺专项评估:s=>s.review.constraints.assessment_ref=null,
  验收不完整:s=>s.review.acceptance.pop(),
  模拟证据:s=>s.coverage[0].status='simulated',
  仅有讨论:s=>s.register.forEach(e=>e.category='discussion'),
  来源过期:s=>s.register.forEach(e=>e.currency='historical'),
  证据冲突:s=>s.register[0].conflicts_with=['E3'],
  无权限:s=>s.coverage[0].status='denied',
  伪造日期:s=>s.register[0].retrieved='2026-02-30',
  未决问题:s=>s.review.questions=pilot().review.questions
})) test('禁止提审 · '+label,()=>{const s=ready();mutate(s);assert.throws(()=>run(s))});
test('重放保持指纹，变化必须新修订并标出受影响 AC',()=>{
  const p=pilot(),s=pilot();
  assert.equal(run(s,p).change.action,'replay');
  s.review.evidence[0].version='new';
  assert.throws(()=>run(s,p));
  s.review.revision++;
  s.review.event+='-2';
  s.review.history.push({revision:2,change:'更新 E1',decision_ref:null});
  const change=run(s,p).change;
  assert.deepEqual(change.changed,['E1']);
  assert.equal(change.affected.length,3);
  assert.equal(change.reuseApproval,false);
  s.review.history[0].change='rewritten';
  assert.throws(()=>run(s,p));
});
test('事件去重、板型隔离、冲突建议与依赖环',()=>{
  const a=ready(), b=ready();
  assert.equal(pool([a,b]).candidates.length,1);
  b.review.id='REQ-DEMO-002';
  assert.throws(()=>pool([a,b]));
  b.review.event+='-2';
  assert.equal(pool([a,b]).matches[0].relation,'possible-duplicate');
  b.outcome='拒绝写入';
  assert.equal(pool([a,b]).matches[0].relation,'possible-conflict');
  b.review.scope.board='other-board';
  assert.equal(pool([a,b]).matches[0].relation,'related');
  b.review.dependencies=[a.review.id];
  a.review.dependencies=[b.review.id];
  assert.throws(()=>pool([a,b]),/循环依赖/);
});
test('真实 stdio 协议与模拟企业源 · 分页、关联邮件和会议、拒绝写操作',async()=>{
  const extra=tool=>({tool,channel:'other',arguments:{query:'demo'}});
  const calls=[...plan,extra('send_mail'),extra('private_file'),extra('missing')];
  const allowed=new Set(calls.map(q=>q.tool));
  allowed.delete('search_files');
  const output=await collect(calls,allowed,process.execPath,[server]);
  assert.deepEqual(output.map(x=>x.status),['unverified','unverified','unverified','denied','denied','tool-error','unavailable']);
  assert(output[0].content[0].includes('D01') && output[1].content[0].includes('D01'));
  assert(output[2].content[0].includes('send_mail'));
  assert.equal(output.length,calls.length);
});
test('连接器离线时保留查询缺口',async()=>{
  const out=await collect(plan,new Set(),process.execPath,['-e','process.exit(1)']);
  assert(out.length===4 && out.every(x=>x.status==='unavailable'));
});
test('企业资料演练 · 从模拟原始记录提取受限事实到规格，不继承讨论中的操作',async()=>{
  const hits=await collect(plan,new Set(plan.map(q=>q.tool)),process.execPath,[server]);
  const s=example('literature');
  const [mail,minutes,chat,files]=hits.map(h=>h.content[0]);
  assert(mail.includes('D01') && minutes.includes('等待新板') && chat.includes('T01') && files.includes('旧板'));
  // The analyst maps the sources to scoped facts. Raw provider payloads stay out of the review.
  const notes=[
    ['M01','discussion','旧板上的提议曾暂缓。'],
    ['D01','decision','会议要求先测新板资源，没有批准产品承诺。'],
    ['T01','discussion','有人建议重启提案。'],
    ['F01','observation','现有资料只覆盖旧板。']
  ];
  for (const [i,[key,category,fact]] of notes.entries()) {
    const {channel}=hits[i],id='E'+(4+i);
    s.coverage.push({channel,scope:'DEMO',status:'simulated',blocking:true,note:'仅模拟'});
    s.review.evidence.push({id,kind:'business',source:'DEMO/'+key,locator:key,version:'demo',fact,limit:'仅供测试'});
    s.register.push({...s.register[0],id,channel,category,access:'restricted',currency:'historical',
      confidence:'medium',reason:'模拟纪要和线索',verify:'需要新板配置与测量记录'});
    s.review.analysis.based_on.push(id);
  }
  s.review.questions.push({question:'有无新板测量结果？',owner:'平台负责人',close_with:'受控测量记录'});
  const spec=render(s);
  assert(spec.includes('DEMO/D01') && spec.includes('有无新板测量结果'));
  assert(!spec.includes('send_mail'));
  assert.equal(run(s).access,'restricted');
  assert.equal(run(s).status,'blocked');
});
test('试点修订补入配置反证后，三个验收前提均需重新核实',()=>{
  const s=example('pilot-r2'),result=run(s,pilot());
  assert.deepEqual(result.change.changed,['E4']);
  assert.equal(result.change.affected.length,3);
  assert.equal(result.status,'blocked');
  assert(render(s).includes('DEMO_BOARD_B'));
});
test('评审输入不能只依赖外部论文',()=>{
  const s=ready();
  s.review.evidence.forEach(e=>e.kind='literature');
  assert.throws(()=>run(s),/产品判断依据/);
});
test('CLI 可以从任意工作目录运行，错误包返回非零退出码',()=>{
  const cli=(...args)=>spawnSync(process.execPath,[join(root,'scripts/requirements.mjs'),...args],{cwd:repo,encoding:'utf8'});
  const file=join(root,'examples/pilot.json');
  const out=cli('run',file,file);
  assert.equal(out.status,0,out.stderr);
  assert.equal(JSON.parse(out.stdout).change.action,'replay');
  assert.equal(cli('check',file).status,1);
  assert(validateReview(pilot().review).size===3);
});
