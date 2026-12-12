import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cancelImport, ImportError, sendLog, watchImport, type Progress } from './importer'
import { request } from './lib'

vi.mock('./lib', () => ({ api: '/api/v1/', request: vi.fn() }))

class Transport {
  static last: Transport
  constructor() {
    Transport.last = this
  }
  status = 200
  statusText = 'OK'
  responseType = ''
  response: Record<string, unknown> | null = null
  onload?: () => void
  onerror?: () => void
  onabort?: () => void
  upload: {
    onload?: () => void
    onprogress?: (event: Partial<ProgressEvent>) => void
  } = {}
  open = vi.fn()
  send = vi.fn()
  abort = vi.fn(() => this.onabort?.())
}

beforeEach(() => {
  vi.useFakeTimers()
  vi.stubGlobal('XMLHttpRequest', Transport)
  vi.stubGlobal('fetch', vi.fn())
  vi.stubGlobal('window', {
    setTimeout: globalThis.setTimeout,
    clearTimeout: globalThis.clearTimeout,
    dispatchEvent: vi.fn(),
  })
  vi.mocked(request).mockReset()
})

afterEach(() => {
  vi.useRealTimers()
  vi.unstubAllGlobals()
})

describe('Log upload transport', () => {
  it('keeps the selected format and retry reference with a fresh tracking token', async () => {
    const body = new FormData()
    const pending = sendLog('ingest?format=ssh', body, vi.fn(), 23)
    const xhr = Transport.last
    const [method, path] = xhr.open.mock.calls[0]
    const url = new URL(String(path), 'https://sentinel.test')
    expect(method).toBe('POST')
    expect(url.searchParams.get('format')).toBe('ssh')
    expect(url.searchParams.get('retry_of')).toBe('23')
    expect(url.searchParams.get('token')).toMatch(/^[0-9a-f-]{36}$/)
    expect(xhr.send).toHaveBeenCalledWith(body)
    xhr.response = { id: 9, status: 'completed', accepted: 2 }
    xhr.onload?.()
    await expect(pending).resolves.toEqual(xhr.response)
  })

  it('distinguishes sending every byte from a completed server import', async () => {
    const changes: Progress[] = []
    vi.mocked(request).mockResolvedValue({ stage: 'parsing', percent: 5, processed: 0, total: 0 })
    const pending = sendLog('ingest?format=ssh', new FormData(), (p) => changes.push(p))
    const xhr = Transport.last
    xhr.upload.onprogress?.({ lengthComputable: true, loaded: 100, total: 100 })
    expect(changes.at(-1)?.stage).toBe('upload')
    expect(changes.at(-1)?.percent).toBe(100)
    xhr.upload.onload?.()
    expect(changes.at(-1)?.stage).toBe('queued')
    xhr.response = { id: 1, status: 'completed' }
    xhr.onload?.()
    await pending
    expect(changes.some((p) => p.stage === 'completed')).toBe(false)
  })

  it('does not apply a late polling response after the final response', async () => {
    let respond!: (value: Progress) => void
    vi.mocked(request).mockReturnValue(new Promise<Progress>((resolve) => (respond = resolve)))
    const update = vi.fn()
    const pending = sendLog('ingest?format=ssh', new FormData(), update)
    const xhr = Transport.last
    xhr.upload.onload?.()
    xhr.response = { id: 1, status: 'completed' }
    xhr.onload?.()
    await pending
    const count = update.mock.calls.length
    respond({ stage: 'storing', percent: 70, processed: 10, total: 10 })
    await Promise.resolve()
    await vi.advanceTimersByTimeAsync(1000)
    expect(update).toHaveBeenCalledTimes(count)
    expect(request).toHaveBeenCalledTimes(1)
  })

  it('retains the server attempt when a rejected import can be retried', async () => {
    const pending = sendLog('ingest?format=evtx', new FormData(), vi.fn())
    const rejection = expect(pending).rejects.toMatchObject({ attempt: 17, message: 'Invalid format' })
    const xhr = Transport.last
    xhr.status = 422
    xhr.response = { detail: 'Invalid format', attempt_id: 17 }
    xhr.onload?.()
    await rejection
  })

  it('signals session expiration without treating the response as success', async () => {
    const pending = sendLog('ingest?format=ssh', new FormData(), vi.fn())
    const rejection = expect(pending).rejects.toBeInstanceOf(ImportError)
    const xhr = Transport.last
    xhr.status = 401
    xhr.response = { detail: 'Session expired' }
    xhr.onload?.()
    await rejection
    expect(window.dispatchEvent).toHaveBeenCalledWith(expect.objectContaining({ type: 'expired' }))
  })

  it('stops polling on a broken connection and leaves the commit result uncertain', async () => {
    vi.mocked(request).mockResolvedValue({ stage: 'storing', percent: 80, processed: 1, total: 1 })
    const pending = sendLog('ingest?format=ssh', new FormData(), vi.fn())
    const rejection = expect(pending).rejects.toThrow('Check import history before retrying')
    const xhr = Transport.last
    xhr.upload.onload?.()
    await Promise.resolve()
    xhr.onerror?.()
    await rejection
    const count = vi.mocked(request).mock.calls.length
    await vi.advanceTimersByTimeAsync(2000)
    expect(request).toHaveBeenCalledTimes(count)
  })

  it('does not send when the caller has already stopped the upload', async () => {
    const signal = AbortSignal.abort()
    await expect(sendLog('ingest/jobs', new FormData(), vi.fn(), undefined, { signal }))
      .rejects.toMatchObject({ kind: 'aborted' })
    expect(Transport.last.send).not.toHaveBeenCalled()
  })
})

const job = (status: string, stage = status) => ({
  id: 41,
  attempt_id: 41,
  background: true,
  status,
  stage,
  percent: status === 'completed' ? 100 : 35,
  processed: 3,
  total: 10,
})
const reply = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), { status, headers: { 'Content-Type': 'application/json' } })

describe('Saved import monitoring', () => {
  it('waits for a final job state after the upload is accepted', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(reply(job('running', 'parsing')))
      .mockResolvedValueOnce(reply({ ...job('completed'), accepted: 10 }))
    const registered = vi.fn()
    const update = vi.fn()
    const pending = sendLog('ingest/jobs?format=jsonl', new FormData(), update, undefined, { registered })
    const xhr = Transport.last
    xhr.upload.onload?.()
    expect(request).not.toHaveBeenCalled()
    expect(update).toHaveBeenLastCalledWith(expect.objectContaining({ stage: 'confirming' }))
    xhr.status = 202
    xhr.response = job('queued')
    xhr.onload?.()
    expect(registered).toHaveBeenCalledWith(xhr.response)
    await vi.advanceTimersByTimeAsync(0)
    expect(fetch).toHaveBeenCalledTimes(1)
    await vi.advanceTimersByTimeAsync(500)
    await expect(pending).resolves.toMatchObject({ status: 'completed', accepted: 10 })
  })

  it('does not mistake an invalid acceptance response for a completed import', async () => {
    const pending = sendLog('ingest/jobs?format=ssh', new FormData(), vi.fn())
    const rejection = expect(pending).rejects.toMatchObject({ kind: 'connection' })
    const xhr = Transport.last
    xhr.status = 202
    xhr.response = { status: 'queued' }
    xhr.onload?.()
    await rejection
    expect(fetch).not.toHaveBeenCalled()
  })

  it('keeps acceptance uncertain after a server outage, even when an ID was returned', async () => {
    const pending = sendLog('ingest/jobs?format=ssh', new FormData(), vi.fn())
    const rejection = expect(pending).rejects.toMatchObject({ kind: 'connection' })
    const xhr = Transport.last
    xhr.status = 503
    xhr.response = { detail: 'Storage unavailable', attempt_id: 41 }
    xhr.onload?.()
    await rejection
    expect(fetch).not.toHaveBeenCalled()
  })

  it('does not poll an invalid ID from an acceptance response', async () => {
    const pending = sendLog('ingest/jobs?format=ssh', new FormData(), vi.fn())
    const rejection = expect(pending).rejects.toMatchObject({ kind: 'connection' })
    const xhr = Transport.last
    xhr.status = 202
    xhr.response = { ...job('queued'), attempt_id: 0 }
    xhr.onload?.()
    expect(fetch).not.toHaveBeenCalled()
    await rejection
  })

  it.each([
    { ...job('completed'), id: 42 },
    { ...job('completed'), background: false },
    { ...job('completed'), attempt_id: [41] },
    job('unknown'),
  ])('rejects inconsistent job replies and waits for authoritative status %#', async (invalid) => {
    vi.mocked(fetch).mockResolvedValueOnce(reply(invalid)).mockResolvedValueOnce(reply(job('cancelled')))
    const update = vi.fn()
    const pending = watchImport(41, update)
    await vi.advanceTimersByTimeAsync(0)
    expect(update).toHaveBeenLastCalledWith(expect.objectContaining({ stage: 'checking', connection: 'lost' }))
    await vi.advanceTimersByTimeAsync(1000)
    await expect(pending).resolves.toMatchObject({ status: 'cancelled' })
  })

  it('keeps the last known state during an outage and recovers without declaring failure', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(reply(job('running', 'storing')))
      .mockRejectedValueOnce(new TypeError('Offline'))
      .mockResolvedValueOnce(reply({ ...job('partial'), accepted: 9, rejected: 1 }))
    const changes: Progress[] = []
    const pending = watchImport(41, (p) => changes.push(p))
    await vi.advanceTimersByTimeAsync(0)
    await vi.advanceTimersByTimeAsync(500)
    expect(changes.at(-1)).toMatchObject({ stage: 'storing', connection: 'lost', status: 'running' })
    expect(changes.some((p) => p.status === 'failed')).toBe(false)
    await vi.advanceTimersByTimeAsync(1000)
    await expect(pending).resolves.toMatchObject({ status: 'partial', accepted: 9, rejected: 1 })
    expect(changes.at(-1)?.connection).toBe('online')
  })

  it('treats an unreadable status response as uncertain and retries it', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(new Response('<html>Proxy error</html>'))
      .mockResolvedValueOnce(reply(job('completed')))
    const update = vi.fn()
    const pending = watchImport(41, update)
    await vi.advanceTimersByTimeAsync(0)
    expect(update).toHaveBeenLastCalledWith(expect.objectContaining({ connection: 'lost' }))
    await vi.advanceTimersByTimeAsync(1000)
    await expect(pending).resolves.toMatchObject({ status: 'completed' })
  })

  it('times out an unresponsive status request and reconnects', async () => {
    vi.mocked(fetch).mockImplementationOnce((_, options) => new Promise((_, reject) => {
      options?.signal?.addEventListener('abort', () => reject(new DOMException('Timed out', 'AbortError')))
    })).mockResolvedValueOnce(reply(job('completed')))
    const update = vi.fn()
    const pending = watchImport(41, update)
    await vi.advanceTimersByTimeAsync(10_000)
    expect(update).toHaveBeenLastCalledWith(expect.objectContaining({ connection: 'lost' }))
    await vi.advanceTimersByTimeAsync(1000)
    await expect(pending).resolves.toMatchObject({ status: 'completed' })
  })

  it('stops watching on session expiration without continuing requests', async () => {
    vi.mocked(fetch).mockResolvedValue(reply({ detail: 'Session expired' }, 401))
    const pending = watchImport(41, vi.fn())
    const rejection = expect(pending).rejects.toMatchObject({ kind: 'expired', attempt: 41 })
    await vi.advanceTimersByTimeAsync(0)
    await rejection
    await vi.advanceTimersByTimeAsync(5000)
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(window.dispatchEvent).toHaveBeenCalledWith(expect.objectContaining({ type: 'expired' }))
  })

  it('reports an unavailable job without describing its task as failed', async () => {
    vi.mocked(fetch).mockResolvedValue(reply({ detail: 'Import job unavailable' }, 404))
    const update = vi.fn()
    await expect(watchImport(41, update)).rejects.toMatchObject({ kind: 'unavailable', attempt: 41 })
    expect(update).not.toHaveBeenCalled()
  })

  it('detaches the browser monitor without sending a cancellation request', async () => {
    vi.mocked(fetch).mockResolvedValue(reply(job('running', 'detecting')))
    const control = new AbortController()
    const pending = watchImport(41, vi.fn(), control.signal)
    const rejection = expect(pending).rejects.toMatchObject({ kind: 'aborted', attempt: 41 })
    await vi.advanceTimersByTimeAsync(0)
    control.abort()
    await rejection
    await vi.advanceTimersByTimeAsync(5000)
    expect(fetch).toHaveBeenCalledTimes(1)
    expect(fetch).toHaveBeenCalledWith('/api/v1/ingest/jobs/41', expect.objectContaining({ method: 'GET' }))
  })

  it('requests cancellation explicitly and waits for its terminal state', async () => {
    vi.mocked(fetch).mockResolvedValueOnce(reply({ ...job('cancelling'), cancel_requested: true }, 202))
      .mockResolvedValueOnce(reply(job('cancelled')))
    await expect(cancelImport(41)).resolves.toMatchObject({ status: 'cancelling' })
    expect(fetch).toHaveBeenNthCalledWith(1, '/api/v1/ingest/jobs/41/cancel', expect.objectContaining({ method: 'POST', body: '{}' }))
    await expect(watchImport(41, vi.fn())).resolves.toMatchObject({ status: 'cancelled' })
  })

  it('surfaces the completion race when cancellation is too late', async () => {
    vi.mocked(fetch).mockResolvedValue(reply({ detail: 'Import already finished' }, 409))
    await expect(cancelImport(41)).rejects.toMatchObject({ kind: 'conflict', attempt: 41 })
  })
})
