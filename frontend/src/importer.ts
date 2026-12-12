import { api, request, type Row } from './lib'
export type Progress = { stage: string; percent: number; processed: number; total: number }
export class ImportError extends Error {
  constructor(
    reason: string,
    readonly attempt?: number,
  ) {
    super(reason)
  }
}
// Report transport and server phases independently. A completed upload is not a committed batch.
export function sendLog(
  url: string,
  body: FormData,
  update: (p: Progress) => void,
  retry?: number,
): Promise<Row> {
  const token = crypto.randomUUID()
  const xhr = new XMLHttpRequest()
  const query = new URLSearchParams({ token })
  if (retry) query.set('retry_of', String(retry))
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
    }
    update({ stage: 'upload', percent: 0, processed: 0, total: 0 })
    xhr.open('POST', api + url + '&' + query)
    xhr.responseType = 'json'
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable)
        update({
          stage: 'upload',
          percent: Math.round((e.loaded / e.total) * 100),
          processed: 0,
          total: 0,
        })
    }
    xhr.upload.onload = () => {
      if (!finished) {
        update({ stage: 'queued', percent: 0, processed: 0, total: 0 })
        void poll()
      }
    }
    xhr.onload = () => {
      stop()
      if (xhr.status === 401) window.dispatchEvent(new Event('expired'))
      if (xhr.status >= 200 && xhr.status < 300 && xhr.response) resolve(xhr.response)
      else
        reject(
          new ImportError(
            xhr.response?.detail || xhr.statusText || 'Import failed',
            xhr.response?.attempt_id,
          ),
        )
    }
    xhr.onerror = xhr.onabort = () => {
      stop()
      reject(new ImportError('Connection lost. Check import history before retrying.'))
    }
    xhr.send(body)
  })
}
