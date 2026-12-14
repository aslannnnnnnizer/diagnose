// Optional transport for internal gateways with Chat Completions-style tool calls.
// Supply a preconfigured, approved client. This module has no default endpoint.
export function modelWith(complete) {
  return async ({ messages, tools }, signal) => {
    const reply = await complete({
      messages, tools: tools.map(tool => ({ type: 'function', function: tool })),
      tool_choice: 'required', parallel_tool_calls: false
    }, signal)
    const calls = reply.choices?.[0]?.message?.tool_calls
    if (!Array.isArray(calls) || calls.length !== 1) throw Error('expected one tool call')
    const call = calls[0].function
    return { name: call.name, arguments: JSON.parse(call.arguments) }
  }
}
