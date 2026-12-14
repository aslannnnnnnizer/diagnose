// Only the host selects the approved MCP client, server method and result mapping.
export function mcpReader({ name, description, client, method, decode }) {
  return {
    name, description,
    async read(target, signal) {
      const reply = await client.callTool({ name: method, arguments: { target } }, undefined, { signal })
      return reply.isError ? { status: 'unavailable', reason: 'MCP 调用失败' } : decode(reply)
    }
  }
}

// Skill text is curated by the host, never loaded by a model-supplied file path.
export function skillReader(skills) {
  const catalog = new Map(Object.entries(skills))
  return {
    name: 'read_skill', description: '按 ID 查阅内部排查手册。可选 ID 为 ' + [...catalog.keys()].join(', '),
    async read(target) {
      if (!catalog.has(target)) return { status: 'missing', reason: '无此手册' }
      return { status: 'ok', locator: 'skill/' + target, value: catalog.get(target), truncated: false, redacted: false }
    }
  }
}
