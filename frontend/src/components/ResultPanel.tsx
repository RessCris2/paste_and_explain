import type { AnalyzeResponse } from '../types'

type Props = {
  data: AnalyzeResponse | null
  loading: boolean
  error: string
  onCopy: () => Promise<void>
  onExport: () => Promise<void>
}

export function ResultPanel({ data, loading, error, onCopy, onExport }: Props) {
  if (loading) {
    return (
      <section className="panel">
        <h2>分析结果</h2>
        <p>OCR 与讲解生成中，请稍候...</p>
      </section>
    )
  }

  if (error) {
    return (
      <section className="panel">
        <h2>分析结果</h2>
        <p className="error">{error}</p>
      </section>
    )
  }

  if (!data) {
    return (
      <section className="panel">
        <h2>分析结果</h2>
        <p>上传或粘贴图片后，会在这里展示 OCR 与中文讲解。</p>
      </section>
    )
  }

  const { raw_text, analysis } = data
  return (
    <section className="panel">
      <div className="result-actions">
        <h2>分析结果</h2>
        <div className="action-buttons">
          <button type="button" onClick={onCopy}>
            复制结果
          </button>
          <button type="button" onClick={onExport}>
            导出 Markdown
          </button>
        </div>
      </div>
      {data.analysis_error ? <p className="warn">{data.analysis_error}</p> : null}
      <h3>OCR 原文</h3>
      <pre>{raw_text}</pre>
      {!analysis ? (
        <p>当前未生成中文讲解。你可以先复制 OCR 文本，配置 DeepSeek Key 后再生成讲解。</p>
      ) : null}
      {analysis ? (
        <>
      <h3>整体摘要</h3>
      <p>{analysis.summary}</p>
      <h3>词汇讲解</h3>
      <ul>
        {analysis.vocabulary.map((item, idx) => (
          <li key={`${item.word}-${idx}`}>
            <strong>{item.word}</strong>（{item.part_of_speech || '词性未标注'}）：{item.meaning_zh}
            {item.example ? `；例句：${item.example}` : ''}
          </li>
        ))}
      </ul>
      <h3>语法点</h3>
      <ul>
        {analysis.grammar_points.map((point, idx) => (
          <li key={`${point.rule}-${idx}`}>
            <strong>{point.rule}</strong>：{point.explanation_zh}（示例：{point.sentence_example}）
          </li>
        ))}
      </ul>
      <h3>句子拆解</h3>
      <ul>
        {analysis.sentence_breakdown.map((item, idx) => (
          <li key={`${item.original_sentence}-${idx}`}>
            <strong>{item.original_sentence}</strong>
            <div>结构：{item.structure}</div>
            <div>说明：{item.explanation_zh}</div>
          </li>
        ))}
      </ul>
      <h3>全文翻译</h3>
      <p>{analysis.full_translation}</p>
        </>
      ) : null}
    </section>
  )
}
