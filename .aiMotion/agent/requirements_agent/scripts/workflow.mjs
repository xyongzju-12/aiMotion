import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import Ajv from 'ajv';

export const load = file => JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
const schema = name => load(new URL(`../schemas/${name}.schema.json`, import.meta.url));
const ajv = new Ajv({ allErrors: true });
ajv.addSchema(schema('review'), 'review.schema.json');
const checkReview = ajv.getSchema('review.schema.json');
const checkSession = ajv.compile(schema('session'));
function requireValid(test, value) {
  if (!test(value)) {
    throw Error(test.errors.map(e => `${e.instancePath} ${e.message}`).join('\n'));
  }
}
function index(items, label) {
  const ids = new Set(items.map(x => x.id));
  if (ids.size !== items.length) throw Error('重复编号 ' + label);
  return ids;
}
function references(ids, refs) {
  for (const id of refs) if (!ids.has(id)) throw Error('悬空证据 ' + id);
}

export function validateReview(r) {
  requireValid(checkReview, r);
  const evidence = index(r.evidence, 'evidence');
  index(r.acceptance, 'acceptance');
  references(evidence, [...r.analysis.based_on, ...r.acceptance.flatMap(a => a.basis)]);
  const history = r.history.map(h => h.revision);
  if (history.at(-1) !== r.revision || history.some((v,i) => i && v <= history[i-1]))
    throw Error('修订历史与当前版本不符');
  if (r.dependencies.includes(r.id)) throw Error('需求依赖自身');
  return evidence;
}

const pending = /^(?:unknown|TBD|TODO|待定|待确认|未知|未定|无|N\/A|[-?]+)$/i;
export function inspect(s) {
  requireValid(checkSession, s);
  const r = s.review;
  const ids = validateReview(r);
  const reg = index(s.register, 'register');
  references(reg, ids);
  references(ids, reg);
  const blockers = [...r.conflicts, ...r.questions.map(q => q.question)];
  if (!r.scope.board || pending.test(r.scope.board.trim())) blockers.push('未确定适用板型');
  if (r.constraints.safety !== 'assessed' || !r.constraints.assessment_ref ||
      pending.test(r.constraints.assessment_ref.trim())) blockers.push('缺评估依据');
  for (const kind of ['normal','boundary','exception'])
    if (!r.acceptance.some(a => a.kind === kind)) blockers.push('缺验收类别 ' + kind);
  const used = new Set([...r.analysis.based_on, ...r.acceptance.flatMap(a => a.basis)]);
  for (const c of s.coverage) {
    if (c.blocking || c.status === 'simulated') blockers.push(c.channel + ' · ' + c.note);
  }
  for (const e of s.register) {
    references(ids, [...e.related, ...e.conflicts_with]);
    if ([...e.related,...e.conflicts_with].includes(e.id)) throw Error('证据自引用 ' + e.id);
    for (const d of [e.retrieved,e.published].filter(Boolean)) {
      if (!Number.isFinite(Date.parse(d)) || new Date(d).toISOString().slice(0,10) !== d)
        throw Error('非法日期 ' + e.id);
    }
    if (e.published && e.published > e.retrieved) throw Error('日期倒置 ' + e.id);
    const available = s.coverage.some(c => c.channel === e.channel &&
      ['verified','partial','simulated'].includes(c.status));
    if (!available) throw Error('缺可用来源记录 ' + e.id);
    if (e.conflicts_with.length) blockers.push('证据冲突 ' + e.id + ' / ' + e.conflicts_with.join(','));
    if (used.has(e.id) && (e.currency === 'unverified' || e.category === 'lead'))
      blockers.push('待核来源 ' + e.id);
  }
  const direct = new Set(s.register.filter(e => e.currency === 'current' &&
    !['discussion','lead'].includes(e.category) && e.confidence !== 'low').map(e => e.id));
  for (const a of r.acceptance) {
    if (!a.basis.some(id => direct.has(id))) blockers.push('缺当前直接依据 ' + a.id);
    if ([a.given,a.when,a.then,a.method].some(x => pending.test(x.trim())))
      blockers.push('验收待补 ' + a.id);
  }
  const local = new Set(r.evidence.filter(e => ['product','test'].includes(e.kind)).map(e=>e.id));
  if (!r.analysis.based_on.some(id => direct.has(id) && local.has(id))) blockers.push('缺当前产品判断依据');
  if (r.state === 'review' && blockers.length) throw Error('提审阻断 · ' + blockers.join(' / '));
  return [...new Set(blockers)];
}

// Stable semantic fingerprint for replay only. Formal approvals bind immutable artifact bytes.
function stable(x) {
  if (Array.isArray(x)) return x.map(stable);
  if (x && typeof x === 'object')
    return Object.fromEntries(Object.keys(x).sort().map(k => [k,stable(x[k])]));
  return x;
}
const digest = value => createHash('sha256').update(JSON.stringify(stable(value))).digest('hex');
function delta(a,b) {
  const prev = new Map(a.map(x => [x.id,digest(x)]));
  const now = new Map(b.map(x => [x.id,digest(x)]));
  return [...new Set([...prev.keys(),...now.keys()])].filter(id => prev.get(id) !== now.get(id));
}

export function run(s, before) {
  const blockers = inspect(s);
  const r = s.review;
  let change = { action:'new' };
  if (before) {
    inspect(before);
    const p = before.review;
    if (p.id !== r.id) throw Error('恢复对象不匹配');
    if (digest(s) === digest(before)) change = { action:'replay' };
    else {
      if (p.event === r.event || r.revision !== p.revision + 1)
        throw Error('内容变化需新事件及下一修订');
      if (digest(r.history.slice(0,-1)) !== digest(p.history)) throw Error('历史被改写');
      const changed = [...new Set([...delta(p.evidence,r.evidence), ...delta(before.register,s.register)])];
      const recheckAll = ['scope','requirement','constraints','analysis'].some(k => digest(p[k]) !== digest(r[k])) ||
        digest(before.coverage) !== digest(s.coverage);
      const affected = [...new Set([...delta(p.acceptance,r.acceptance),
        ...r.acceptance.filter(a => recheckAll || a.basis.some(id => changed.includes(id))).map(a=>a.id)])];
      change = { action:'reassess', previous:digest(before), changed, affected, reuseApproval:false };
    }
  }
  const access = ['restricted','internal','public'].find(level => s.register.some(e=>e.access===level));
  return { id:r.id, revision:r.revision, state:r.state, access, fingerprint:digest(s), change,
    status:blockers.length ? 'blocked' : r.state === 'review' ? 'human-review' : 'draft',
    blockers, next:r.next_action, gaps:s.coverage.filter(c=>c.status !== 'verified' || c.blocking),
    trace:r.acceptance.map(a=>({ac:a.id,evidence:a.basis})), owner:r.owner };
}

const normalize = s => s.normalize('NFKC').trim().replace(/\s+/g,' ').toLowerCase();
export function pool(items) {
  const accepted = [], events = new Map(), ids = new Map(), matches = [];
  for (const s of items) {
    const result = run(s);
    const r = s.review;
    if (events.has(r.event)) {
      if (events.get(r.event) !== result.fingerprint) throw Error('事件内容冲突');
      continue;
    }
    if (ids.has(r.id)) throw Error('同一需求请先比较修订');
    for (const t of accepted) {
      const p = t.review;
      const key = x => [x.review.scope.product,x.capability,x.trigger].map(normalize);
      if (digest(key(s)) !== digest(key(t))) continue;
      const same = r.scope.board && p.scope.board && !pending.test(r.scope.board.trim()) &&
        ['board','baseline','in_scope','excluded'].every(k=>normalize(r.scope[k])===normalize(p.scope[k]));
      matches.push({ids:[p.id,r.id],relation:!same ? 'related' :
        normalize(s.outcome)===normalize(t.outcome) ? 'possible-duplicate' : 'possible-conflict'});
    }
    events.set(r.event,result.fingerprint);
    ids.set(r.id,r.dependencies);
    accepted.push(s);
  }
  const seen = new Set(), path = new Set();
  function visit(id) {
    if (path.has(id)) throw Error('循环依赖 ' + id);
    if (!ids.has(id) || seen.has(id)) return;
    path.add(id);
    for (const dep of ids.get(id)) visit(dep);
    path.delete(id);
    seen.add(id);
  }
  for (const id of ids.keys()) visit(id);
  return { candidates:accepted.map(s => ({id:s.review.id,title:s.review.title,
    priority:s.review.priority, next:s.review.next_action, blockers:inspect(s)})), matches };
}

export function render(s, before) {
  const result = run(s,before), r = s.review;
  const lines = [`# ${r.id} · r${r.revision} · ${r.title}`,
    `评审草稿 · ${result.status} · ${r.owner} · 证据权限 ${result.access}`,
    `${r.scope.product} / ${r.scope.board ?? '板型待定'} / ${r.scope.baseline}`,
    r.scope.in_scope, '排除范围 · '+r.scope.excluded,'## 目标与反证',r.requirement,
    '推断 · '+r.analysis.inference,'假设 · '+r.analysis.hypothesis,
    '反证 · '+r.analysis.counterevidence,'价值 · '+r.analysis.value,
    '备选 · '+r.analysis.alternative, '## 约束与优先建议',
    ...Object.values(r.constraints).filter(Boolean),...Object.values(r.priority),
    '依赖 · '+(r.dependencies.join('、') || '未登记'),'## 验收场景'];
  for (const a of r.acceptance)
    lines.push(`### ${a.id} · ${a.kind} · ${a.basis.join(', ')}`,
      `给定 ${a.given}，当 ${a.when}，预期 ${a.then}`,a.method);
  lines.push('## 证据与边界');
  for (const e of r.evidence) lines.push(`- ${e.id} · ${e.fact} ${e.limit} （${e.source} · ${e.locator} · ${e.version}）`);
  lines.push('## 检索覆盖',...s.coverage.map(c=>'- '+c.channel+' · '+c.status+' · '+c.note),
    '## 未决与交接',...result.blockers.map(b=>'- '+b),
    ...r.questions.map(q=>`- ${q.owner} · ${q.close_with}`),r.next_action,
    '工作记录指纹 · '+result.fingerprint);
  // Keep imported excerpts inert in Markdown previews.
  return lines.map(line => line.replace(/[\r\n]+/g,' ').replaceAll('<','&lt;')
    .replaceAll('[','&#91;').replaceAll(']','&#93;')).join('\n\n');
}
