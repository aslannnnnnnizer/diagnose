// Host implementations own permissions, downloads, association checks and parsing.
// Only a genuinely unavailable local source may fall back to the URL.
export class PreparationError extends Error {
  constructor(code) {
    super(code)
    this.code = code
  }
}

const codes = new Set(['source_missing', 'access_denied', 'download_failed', 'parse_failed', 'mismatch'])
export function reason(error) {
  return error instanceof PreparationError && codes.has(error.code) ? error.code : 'invalid_snapshot'
}

export function prepareWith({ local, download, verifyAndOpen }) {
  return async (row, signal) => {
    signal.throwIfAborted()
    let source
    if (row.dm_log_path?.trim()) source = await local(row.dm_log_path, signal)
    signal.throwIfAborted()
    if (source == null && row.dm_log_url?.trim()) source = await download(row.dm_log_url, signal)
    if (source == null) throw new PreparationError('source_missing')
    signal.throwIfAborted()
    return verifyAndOpen(row, source, signal)
  }
}
