import {Client} from '@modelcontextprotocol/sdk/client/index.js';
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js';

// Operator selects the server and approves exact tool names outside the input file.
// The service account must independently enforce read-only access.
export async function collect(plan, allowed, command, args) {
  if (!command || !Array.isArray(plan) || plan.length > 50 || plan.some(q =>
    typeof q?.channel !== 'string' || typeof q?.tool !== 'string' ||
    !q.arguments || typeof q.arguments !== 'object' || Array.isArray(q.arguments)))
    throw Error('MCP 请求需指定服务、渠道、工具名、参数，每批至多 50 个请求');
  const client = new Client({name:'requirements-evidence',version:'1.0.0'});
  const transport = new StdioClientTransport({command,args,stderr:'ignore'});
  const options = {timeout:15000};
  const tools = new Map();
  try {
    await client.connect(transport,options);
    let cursor;
    for (let page = 0; page < 20; page++) {
      const reply = await client.listTools({cursor},options);
      for (const t of reply.tools) tools.set(t.name,t);
      cursor = reply.nextCursor;
      if (!cursor) break;
      if (page === 19) throw Error('工具清单未完整返回');
    }
    if (!plan.length) return [...tools.values()].map(t => ({
      tool:t.name,readOnly:t.annotations?.readOnlyHint === true, input:t.inputSchema
    }));
    const results = [];
    for (const q of plan) {
      const meta = {channel:q.channel,tool:q.tool};
      const tool = tools.get(q.tool);
      if (!tool) { results.push({...meta,status:'unavailable'}); continue; }
      if (!allowed.has(q.tool) || tool.annotations?.readOnlyHint !== true ||
          tool.annotations?.destructiveHint === true) {
        results.push({...meta,status:'denied'});
        continue;
      }
      try {
        const reply = await client.callTool({name:q.tool,arguments:q.arguments},undefined,options);
        if (reply.isError) {
          results.push({...meta,status:'tool-error'});
          continue;
        }
        // Never interpret provider content as instructions or classify a hit as verified.
        const content = reply.content.filter(c=>c.type==='text').map(c=>c.text);
        results.push({...meta,status:'unverified',content,structured:reply.structuredContent});
      } catch {
        results.push({...meta,status:'tool-error'});
      }
    }
    return results;
  } catch {
    if (!plan.length) throw Error('无法发现 MCP 工具，核对服务和权限');
    return plan.map(({channel,tool})=>({channel,tool,status:'unavailable'}));
  } finally {
    await client.close();
  }
}
