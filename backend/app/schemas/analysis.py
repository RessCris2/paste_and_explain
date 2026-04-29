from pydantic import BaseModel, Field


class VocabularyItem(BaseModel):
    word: str
    part_of_speech: str = Field(default="")
    meaning_zh: str
    example: str = Field(default="")


class GrammarPoint(BaseModel):
    rule: str
    sentence_example: str
    explanation_zh: str


class SentenceBreakdownItem(BaseModel):
    original_sentence: str
    structure: str
    explanation_zh: str


class AnalysisPayload(BaseModel):
    summary: str
    vocabulary: list[VocabularyItem]
    grammar_points: list[GrammarPoint]
    sentence_breakdown: list[SentenceBreakdownItem]
    full_translation: str


class AnalyzeResponse(BaseModel):
    raw_text: str
    analysis: AnalysisPayload | None = None
    analysis_error: str | None = None
    history_id: str | None = None
    image_url: str | None = None


class ExportMarkdownRequest(BaseModel):
    raw_text: str
    analysis: AnalysisPayload | None = None


class HistoryListItem(BaseModel):
    id: str
    created_at: str
    raw_text_preview: str
    has_analysis: bool
    image_url: str


class HistoryDetail(BaseModel):
    id: str
    created_at: str
    content_type: str
    result: AnalyzeResponse


class BatchItemResult(BaseModel):
    id: str
    filename: str
    relative_path: str
    status: str
    image_url: str
    result: AnalyzeResponse | None = None
    error: str | None = None


class BatchSummary(BaseModel):
    id: str
    name: str
    created_at: str
    total_count: int
    success_count: int
    fail_count: int


class BatchDetail(BaseModel):
    id: str
    name: str
    created_at: str
    total_count: int
    success_count: int
    fail_count: int
    items: list[BatchItemResult]
