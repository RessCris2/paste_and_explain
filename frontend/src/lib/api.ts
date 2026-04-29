import type {
  AnalyzeResponse,
  BatchDetail,
  BatchSummary,
  HistoryDetail,
  HistoryListItem,
} from '../types'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000'

async function parseError(response: Response): Promise<string> {
  try {
    const json = await response.json()
    return json.detail ?? '请求失败'
  } catch {
    return `请求失败 (${response.status})`
  }
}

export async function analyzeImage(file: File): Promise<AnalyzeResponse> {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(`${API_BASE}/api/analyze-image`, {
    method: 'POST',
    body: formData,
  })

  if (!response.ok) {
    throw new Error(await parseError(response))
  }

  return (await response.json()) as AnalyzeResponse
}

export async function listHistory(): Promise<HistoryListItem[]> {
  const response = await fetch(`${API_BASE}/api/history`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as HistoryListItem[]
}

export async function getHistory(recordId: string): Promise<HistoryDetail> {
  const response = await fetch(`${API_BASE}/api/history/${recordId}`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as HistoryDetail
}

export function toAbsoluteApiUrl(path: string): string {
  if (path.startsWith('http://') || path.startsWith('https://')) return path
  return `${API_BASE}${path}`
}

export async function uploadBatch(files: File[], batchName?: string): Promise<BatchDetail> {
  const formData = new FormData()
  files.forEach((file) => {
    formData.append('files', file)
    const relativePath = (file as File & { webkitRelativePath?: string }).webkitRelativePath || file.name
    formData.append('relative_paths', relativePath)
  })
  if (batchName) formData.append('batch_name', batchName)

  const response = await fetch(`${API_BASE}/api/batches/upload`, {
    method: 'POST',
    body: formData,
  })
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as BatchDetail
}

export async function listBatches(): Promise<BatchSummary[]> {
  const response = await fetch(`${API_BASE}/api/batches`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as BatchSummary[]
}

export async function getBatch(batchId: string): Promise<BatchDetail> {
  const response = await fetch(`${API_BASE}/api/batches/${batchId}`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return (await response.json()) as BatchDetail
}

export async function exportBatchMarkdown(batchId: string): Promise<Blob> {
  const response = await fetch(`${API_BASE}/api/batches/${batchId}/export-markdown`)
  if (!response.ok) {
    throw new Error(await parseError(response))
  }
  return await response.blob()
}

export async function exportMarkdown(payload: AnalyzeResponse): Promise<Blob> {
  const response = await fetch(`${API_BASE}/api/export-markdown`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    throw new Error(await parseError(response))
  }

  return await response.blob()
}
