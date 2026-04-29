import { useEffect, useState } from 'react'
import './App.css'
import { ImageInput } from './components/ImageInput'
import { ResultPanel } from './components/ResultPanel'
import {
  analyzeImage,
  exportBatchMarkdown,
  exportMarkdown,
  getBatch,
  getHistory,
  listBatches,
  listHistory,
  toAbsoluteApiUrl,
  uploadBatch,
} from './lib/api'
import type { AnalyzeResponse, BatchDetail, BatchSummary, HistoryListItem } from './types'

function App() {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<AnalyzeResponse | null>(null)
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [historyItems, setHistoryItems] = useState<HistoryListItem[]>([])
  const [historyLoading, setHistoryLoading] = useState(false)
  const [activeHistoryId, setActiveHistoryId] = useState<string | null>(null)
  const [batchLoading, setBatchLoading] = useState(false)
  const [batches, setBatches] = useState<BatchSummary[]>([])
  const [activeBatch, setActiveBatch] = useState<BatchDetail | null>(null)
  const [activeBatchId, setActiveBatchId] = useState<string | null>(null)

  const refreshHistory = async () => {
    setHistoryLoading(true)
    try {
      const items = await listHistory()
      setHistoryItems(items)
    } catch {
      // keep main flow unaffected when history panel fails
    } finally {
      setHistoryLoading(false)
    }
  }

  const refreshBatches = async () => {
    try {
      const items = await listBatches()
      setBatches(items)
    } catch {
      // ignore batch refresh error in background
    }
  }

  const handleFileSelected = async (file: File) => {
    setPreviewUrl((previousUrl) => {
      if (previousUrl?.startsWith('blob:')) URL.revokeObjectURL(previousUrl)
      return URL.createObjectURL(file)
    })
    setLoading(true)
    setError('')
    try {
      const response = await analyzeImage(file)
      setResult(response)
      if (response.history_id) {
        setActiveHistoryId(response.history_id)
      }
      if (response.image_url) {
        setPreviewUrl(toAbsoluteApiUrl(response.image_url))
      }
      await refreshHistory()
      await refreshBatches()
    } catch (err) {
      setResult(null)
      setError(err instanceof Error ? err.message : '分析失败')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refreshHistory()
    void refreshBatches()
  }, [])

  useEffect(() => {
    return () => {
      if (previewUrl?.startsWith('blob:')) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  const handleSelectHistory = async (recordId: string) => {
    setLoading(true)
    setError('')
    try {
      const detail = await getHistory(recordId)
      setActiveHistoryId(recordId)
      setResult(detail.result)
      if (detail.result.image_url) {
        setPreviewUrl(toAbsoluteApiUrl(detail.result.image_url))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '读取历史失败')
    } finally {
      setLoading(false)
    }
  }

  const handleCopy = async () => {
    if (!result) return
    const content = [`OCR 原文:\n${result.raw_text}`]
    if (result.analysis_error) {
      content.push(`\n提示:\n${result.analysis_error}`)
    }
    if (result.analysis) {
      content.push(
        `\n整体摘要:\n${result.analysis.summary}`,
        '\n词汇讲解:',
        ...result.analysis.vocabulary.map(
          (v) => `- ${v.word} (${v.part_of_speech || '词性未标注'}): ${v.meaning_zh}${v.example ? `; 例句: ${v.example}` : ''}`,
        ),
        '\n语法点:',
        ...result.analysis.grammar_points.map(
          (g) => `- ${g.rule}: ${g.explanation_zh} (示例: ${g.sentence_example})`,
        ),
        '\n句子拆解:',
        ...result.analysis.sentence_breakdown.map(
          (s) => `- ${s.original_sentence}\n  结构: ${s.structure}\n  说明: ${s.explanation_zh}`,
        ),
        `\n全文翻译:\n${result.analysis.full_translation}`,
      )
    }
    await navigator.clipboard.writeText(content.join('\n'))
  }

  const handleFolderSelected = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = event.target.files
    if (!fileList || fileList.length === 0) return
    const files = Array.from(fileList).filter((file) => file.type.startsWith('image/'))
    if (files.length === 0) {
      setError('该文件夹内没有可用图片（jpg/png/webp）。')
      return
    }

    setBatchLoading(true)
    setError('')
    try {
      const batch = await uploadBatch(files, '文件夹批量任务')
      setActiveBatch(batch)
      setActiveBatchId(batch.id)
      await refreshBatches()
      const firstDoneItem = batch.items.find((item) => item.result)
      if (firstDoneItem?.result) {
        setResult(firstDoneItem.result)
        setPreviewUrl(toAbsoluteApiUrl(firstDoneItem.image_url))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : '批量任务失败')
    } finally {
      setBatchLoading(false)
      event.target.value = ''
    }
  }

  const handleSelectBatch = async (batchId: string) => {
    setBatchLoading(true)
    setError('')
    try {
      const batch = await getBatch(batchId)
      setActiveBatchId(batch.id)
      setActiveBatch(batch)
    } catch (err) {
      setError(err instanceof Error ? err.message : '读取批次失败')
    } finally {
      setBatchLoading(false)
    }
  }

  const handleSelectBatchItem = (itemId: string) => {
    if (!activeBatch) return
    const item = activeBatch.items.find((it) => it.id === itemId)
    if (!item) return
    setPreviewUrl(toAbsoluteApiUrl(item.image_url))
    if (item.result) {
      setResult(item.result)
      setError('')
    } else {
      setResult(null)
      setError(item.error || '该条目没有结果')
    }
  }

  const handleExportBatch = async () => {
    if (!activeBatchId) return
    const blob = await exportBatchMarkdown(activeBatchId)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `batch-${activeBatchId}.md`
    link.click()
    URL.revokeObjectURL(url)
  }

  const handleExport = async () => {
    if (!result) return
    const blob = await exportMarkdown(result)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = 'ocr-learning-result.md'
    link.click()
    URL.revokeObjectURL(url)
  }

  return (
    <main className="container">
      <header>
        <h1>OCR 学习讲解网站</h1>
        <p>粘贴截图或上传图片，自动提取文本并生成中文学习讲解。</p>
      </header>
      <ImageInput loading={loading} onFileSelected={handleFileSelected} />
      <section className="panel">
        <div className="history-header">
          <h2>批量处理（文件夹）</h2>
          <div className="action-buttons">
            <label className="folder-upload-btn">
              {batchLoading ? '处理中...' : '选择文件夹批量上传'}
              <input
                type="file"
                multiple
                onChange={handleFolderSelected}
                disabled={batchLoading}
                hidden
                {...({ webkitdirectory: 'true', directory: 'true' } as Record<string, string>)}
              />
            </label>
            <button type="button" onClick={() => void refreshBatches()} disabled={batchLoading}>
              刷新批次
            </button>
            <button type="button" onClick={handleExportBatch} disabled={!activeBatchId}>
              导出当前批次 Markdown
            </button>
          </div>
        </div>
        {batches.length === 0 ? (
          <p>暂无批次。你可以选择一个本地文件夹开始批量处理。</p>
        ) : (
          <div className="batch-layout">
            <div className="batch-list">
              {batches.map((batch) => (
                <button
                  key={batch.id}
                  type="button"
                  className={`history-item${activeBatchId === batch.id ? ' active' : ''}`}
                  onClick={() => void handleSelectBatch(batch.id)}
                >
                  <span>{batch.name}</span>
                  <span>{new Date(batch.created_at).toLocaleString()}</span>
                  <span>
                    {batch.success_count}/{batch.total_count} 成功，失败 {batch.fail_count}
                  </span>
                </button>
              ))}
            </div>
            <div className="batch-items">
              {!activeBatch ? (
                <p>点击左侧批次查看明细。</p>
              ) : (
                <>
                  <p>
                    当前批次：{activeBatch.name}（{activeBatch.success_count}/{activeBatch.total_count}）
                  </p>
                  <div className="history-list">
                    {activeBatch.items.map((item) => (
                      <button
                        key={item.id}
                        type="button"
                        className="history-item"
                        onClick={() => handleSelectBatchItem(item.id)}
                      >
                        <span>{item.status === 'done' ? '已完成' : '失败'}</span>
                        <span>{item.relative_path || item.filename}</span>
                        <span className="history-preview">{item.error || item.result?.raw_text || ''}</span>
                      </button>
                    ))}
                  </div>
                </>
              )}
            </div>
          </div>
        )}
      </section>
      <section className="panel">
        <div className="history-header">
          <h2>历史记录</h2>
          <button type="button" onClick={() => void refreshHistory()} disabled={historyLoading}>
            {historyLoading ? '刷新中...' : '刷新'}
          </button>
        </div>
        {historyItems.length === 0 ? (
          <p>暂无历史记录。上传或粘贴图片后会自动保存。</p>
        ) : (
          <div className="history-list">
            {historyItems.map((item) => (
              <button
                key={item.id}
                type="button"
                className={`history-item${activeHistoryId === item.id ? ' active' : ''}`}
                onClick={() => void handleSelectHistory(item.id)}
              >
                <span>{new Date(item.created_at).toLocaleString()}</span>
                <span>{item.has_analysis ? '含讲解' : '仅 OCR'}</span>
                <span className="history-preview">{item.raw_text_preview || '(空文本)'}</span>
              </button>
            ))}
          </div>
        )}
      </section>
      <section className="compare-grid">
        <section className="panel preview-panel">
          <h2>原图预览</h2>
          {previewUrl ? (
            <img src={previewUrl} alt="已粘贴或上传的图片预览" className="preview-image" />
          ) : (
            <p>上传或粘贴后会在这里显示原图，方便与结果对照。</p>
          )}
        </section>
        <ResultPanel
          data={result}
          loading={loading}
          error={error}
          onCopy={handleCopy}
          onExport={handleExport}
        />
      </section>
    </main>
  )
}

export default App
