import { api, request, type Row } from './lib'
export type Progress = {
  stage: string
  percent: number
  processed: number
  total: number
  attempt_id?: number
  status?: string
  connection?: 'online' | 'lost'
  cancel_requested?: boolean
}
export type ImportJob = Row & Progress & { attempt_id: number; status: string; background: true }
type Failure = 'response' | 'connection' | 'aborted' | 'expired' | 'unavailable' | 'conflict'
export class ImportError extends Error {
  constructor(
    reason: string,
    readonly attempt?: number,
    readonly kind: Failure = 'response',
  ) {
    super(reason)
  }
}

export const importFinished = (status: string) =>
  ['completed', 'partial', 'failed', 'cancelled'].includes(status)

// Acceptance, polling and cancellation return the same owner-scoped job envelope.
// An inconsistent response cannot establish that the requested job finished.
function confirmedJob(value: ImportJob | null, expectedId?: number): value is ImportJob {
  return (
    value?.background === true &&
    Number.isSafeInteger(value.attempt_id) &&
    value.attempt_id > 0 &&
    value.id === value.attempt_id &&
    (expectedId === undefined || expectedId === value.attempt_id) &&
    typeof value.stage === 'string' &&
    (['queued', 'running', 'cancelling'].includes(value.status) || importFinished(value.status))
  )
}

async function jobRequest(id: number, action = '', signal?: AbortSignal): Promise<ImportJob> {
  const response = await fetch(api + 'ingest/jobs/' + id + action, {
    method: action ? 'POST' : 'GET',
    signal,
    ...(action ? { headers: { 'Content-Type': 'application/json' }, body: '{}' } : {}),
  })
  const value = await response.json().catch(() => null)
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new Event('expired'))
    throw new ImportError(
      typeof value?.detail === 'string' ? value.detail : 'Import status unavailable',
      id,
      response.status === 401
        ? 'expired'
        : [403, 404].includes(response.status)
          ? 'unavailable'
          : response.status === 409
            ? 'conflict'
            : response.status >= 500
              ? 'connection'
              : 'response',
    )
  }
  if (!confirmedJob(value, id))
    throw new ImportError('The server did not return an import status.', id, 'connection')
  return value
}

export const cancelImport = (id: number) => jobRequest(id, '/cancel', AbortSignal.timeout(10_000))

// Closing this monitor only stops browser requests. Cancellation is a separate server action.
export function watchImport(
  id: number,
  update: (p: Progress) => void,
  signal?: AbortSignal,
): Promise<ImportJob> {
  return new Promise((resolve, reject) => {
    let stopped = false
    let timer: number | undefined
    let inFlight: AbortController | undefined
    let failures = 0
    let latest: Progress = {
      stage: 'checking',
      percent: 0,
      processed: 0,
      total: 0,
      attempt_id: id,
    }
    const stop = () => {
      stopped = true
      window.clearTimeout(timer)
      inFlight?.abort()
      signal?.removeEventListener('abort', abort)
    }
    const abort = () => {
      stop()
      reject(new ImportError('Import monitoring stopped.', id, 'aborted'))
    }
    const poll = async () => {
      inFlight = new AbortController()
      const deadline = window.setTimeout(() => inFlight?.abort(), 10_000)
      try {
        const current = await jobRequest(id, '', inFlight.signal)
        if (stopped) return
        failures = 0
        latest = { ...current, connection: 'online' }
        update(latest)
        if (importFinished(current.status)) {
          stop()
          resolve(current)
          return
        }
      } catch (error) {
        if (stopped) return
        if (error instanceof ImportError && error.kind !== 'connection') {
          stop()
          reject(error)
          return
        }
        failures += 1
        update({ ...latest, connection: 'lost' })
      } finally {
        window.clearTimeout(deadline)
      }
      if (!stopped)
        timer = window.setTimeout(
          poll,
          failures ? Math.min(1000 * 2 ** (failures - 1), 5000) : 500,
        )
    }
    if (signal?.aborted) abort()
    else {
      signal?.addEventListener('abort', abort, { once: true })
      void poll()
    }
  })
}

// Report transport and server phases independently. A completed upload is not a committed batch.
export function sendLog(
  url: string,
  body: FormData,
  update: (p: Progress) => void,
  retry?: number,
  options: { signal?: AbortSignal; registered?: (job: ImportJob) => void } = {},
): Promise<Row> {
  const token = crypto.randomUUID()
  const xhr = new XMLHttpRequest()
  const query = new URLSearchParams({ token })
  if (retry) query.set('retry_of', String(retry))
  const background = url.split('?')[0] === 'ingest/jobs'
  const { signal } = options
  return new Promise((resolve, reject) => {
    let finished = false
    let timer: number
    const poll = async () => {
      try {
        const current = await request<Progress>('progress/' + token)
        if (!finished) update(current)
      } catch {
        /* Unknown until the server registers the token. The POST is authoritative. */
      }
      if (!finished) timer = window.setTimeout(poll, 300)
    }
    const stop = () => {
      finished = true
      window.clearTimeout(timer)
      signal?.removeEventListener('abort', abort)
    }
    const abort = () => xhr.abort()
    update({ stage: 'upload', percent: 0, processed: 0, total: 0 })
    xhr.open('POST', api + url + (url.includes('?') ? '&' : '?') + query)
    xhr.responseType = 'json'
    xhr.upload.onprogress = (e) => {
      if (!finished && e.lengthComputable)
        update({
          stage: 'upload',
          percent: Math.round((e.loaded / e.total) * 100),
          processed: 0,
          total: 0,
        })
    }
    xhr.upload.onload = () => {
      if (!finished) {
        update({ stage: background ? 'confirming' : 'queued', percent: 0, processed: 0, total: 0 })
        if (!background) void poll()
      }
    }
    xhr.onload = () => {
      stop()
      if (xhr.status === 401) window.dispatchEvent(new Event('expired'))
      if (background && xhr.status === 202 && confirmedJob(xhr.response)) {
        const job = xhr.response
        options.registered?.(job)
        update({ ...job, percent: 0, processed: 0, total: 0, connection: 'online' })
        void watchImport(job.attempt_id, update, signal).then(resolve, reject)
      } else if (xhr.status >= 200 && xhr.status < 300 && xhr.response && !background)
        resolve(xhr.response)
      else {
        const detail = xhr.response?.detail
        const uncertain =
          background && ((xhr.status >= 200 && xhr.status < 300) || xhr.status >= 500)
        reject(
          new ImportError(
            uncertain
              ? 'The server did not confirm acceptance. Check import history before retrying.'
              : typeof detail === 'string'
                ? detail
                : Array.isArray(detail)
                  ? detail.map((item) => item.msg).join(', ')
                  : xhr.statusText || 'Import failed',
            xhr.response?.attempt_id,
            xhr.status === 401 ? 'expired' : uncertain ? 'connection' : 'response',
          ),
        )
      }
    }
    xhr.onerror = () => {
      stop()
      reject(
        new ImportError('Connection lost. Check import history before retrying.', undefined, 'connection'),
      )
    }
    xhr.onabort = () => {
      stop()
      reject(
        new ImportError('Sending stopped. Check import history before retrying.', undefined, 'aborted'),
      )
    }
    if (signal?.aborted) {
      stop()
      reject(new ImportError('Sending stopped.', undefined, 'aborted'))
    } else {
      signal?.addEventListener('abort', abort, { once: true })
      xhr.send(body)
    }
  })
}
