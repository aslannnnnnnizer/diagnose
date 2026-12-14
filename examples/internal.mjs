// Copy to private/plugin.mjs. Implement ports.mjs inside the private deployment.
import { prepareWith, PreparationError } from '../src/prepare.js'
import { modelWith } from '../src/model.js'
import { mcpReader, skillReader } from '../src/extensions.js'
import * as ports from './ports.mjs'

export default {
  version: '1.0',
  choose: modelWith(ports.complete),
  prepare: prepareWith({
    local: ports.openApprovedPath,
    download: ports.downloadApprovedUrl,
    async verifyAndOpen(row, source, signal) {
      const trace = await ports.parse(source, signal)
      try {
        if (!await ports.belongsTo(row, trace, signal)) throw new PreparationError('mismatch')
      } catch (error) {
        await ports.release(trace)
        throw error
      }
      return {
        snapshot: trace.revision,
        views: trace.catalog,
        read: (target, signal) => ports.read(trace, target, signal),
        close: () => ports.release(trace),
        // Optional. No connection is needed in basic mode.
        get extensions() {
          return [
            skillReader(ports.manuals),
            mcpReader({
              name: 'lookup_rule', description: 'target 为内部规则检索词',
              client: ports.mcp, method: 'search_rules', decode: ports.decodeRule
            })
          ]
        }
      }
    }
  })
}
