export type VocabularyItem = {
  word: string
  part_of_speech: string
  meaning_zh: string
  example: string
}

export type GrammarPoint = {
  rule: string
  sentence_example: string
  explanation_zh: string
}

export type SentenceBreakdownItem = {
  original_sentence: string
  structure: string
  explanation_zh: string
}

export type AnalysisPayload = {
  summary: string
  vocabulary: VocabularyItem[]
  grammar_points: GrammarPoint[]
  sentence_breakdown: SentenceBreakdownItem[]
  full_translation: string
}

export type AnalyzeResponse = {
  raw_text: string
  analysis: AnalysisPayload | null
  analysis_error: string | null
  history_id: string | null
  image_url: string | null
}

export type HistoryListItem = {
  id: string
  created_at: string
  raw_text_preview: string
  has_analysis: boolean
  image_url: string
}

export type HistoryDetail = {
  id: string
  created_at: string
  content_type: string
  result: AnalyzeResponse
}

export type BatchItemResult = {
  id: string
  filename: string
  relative_path: string
  status: string
  image_url: string
  result: AnalyzeResponse | null
  error: string | null
}

export type BatchSummary = {
  id: string
  name: string
  created_at: string
  total_count: number
  success_count: number
  fail_count: number
}

export type BatchDetail = {
  id: string
  name: string
  created_at: string
  total_count: number
  success_count: number
  fail_count: number
  items: BatchItemResult[]
}
