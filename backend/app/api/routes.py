import httpx
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from app.config import settings
from app.schemas.analysis import (
    AnalyzeResponse,
    BatchDetail,
    BatchSummary,
    ExportMarkdownRequest,
    HistoryDetail,
    HistoryListItem,
)
from app.services.batch_service import BatchService
from app.services.deepseek_service import DeepSeekService
from app.services.history_service import HistoryService
from app.services.ocr_service import OCRService
from app.utils.markdown import render_markdown

router = APIRouter(prefix="/api", tags=["ocr-learning"])
ocr_service = OCRService()
deepseek_service = DeepSeekService()
history_service = HistoryService()
batch_service = BatchService()


async def _analyze_bytes(image_bytes: bytes, content_type: str) -> AnalyzeResponse:
    try:
        raw_text = ocr_service.extract_text(image_bytes)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not raw_text:
        raise HTTPException(status_code=400, detail="OCR 未识别到文本，请尝试更清晰的图片。")

    if not settings.deepseek_api_key:
        return AnalyzeResponse(
            raw_text=raw_text,
            analysis=None,
            analysis_error="未配置 DEEPSEEK_API_KEY，当前仅返回 OCR 文本。",
        )

    try:
        analysis = await deepseek_service.analyze_text(raw_text)
    except httpx.HTTPStatusError as exc:
        return AnalyzeResponse(
            raw_text=raw_text,
            analysis=None,
            analysis_error=f"DeepSeek 请求失败（{exc.response.status_code}），当前仅返回 OCR 文本。",
        )
    except Exception as exc:
        return AnalyzeResponse(
            raw_text=raw_text,
            analysis=None,
            analysis_error=f"分析失败: {exc}。当前仅返回 OCR 文本。",
        )

    return AnalyzeResponse(raw_text=raw_text, analysis=analysis, analysis_error=None)


@router.post("/analyze-image", response_model=AnalyzeResponse)
async def analyze_image(file: UploadFile = File(...)) -> AnalyzeResponse:
    content_type = file.content_type or ""
    if content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=400, detail="仅支持 jpg/png/webp 图片。")

    image_bytes = await file.read()
    max_bytes = settings.max_image_size_mb * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise HTTPException(status_code=400, detail=f"图片不能超过 {settings.max_image_size_mb}MB。")

    response = await _analyze_bytes(image_bytes=image_bytes, content_type=content_type)
    history_id, _ = history_service.save_record(
        image_bytes=image_bytes,
        content_type=content_type,
        raw_text=response.raw_text,
        analysis=response.analysis,
        analysis_error=response.analysis_error,
    )
    response.history_id = history_id
    response.image_url = f"/api/history/{history_id}/image"
    return response


@router.post("/export-markdown")
async def export_markdown(body: ExportMarkdownRequest) -> StreamingResponse:
    markdown = render_markdown(raw_text=body.raw_text, analysis=body.analysis)
    filename = "ocr-learning-result.md"
    return StreamingResponse(
        iter([markdown.encode("utf-8")]),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/history", response_model=list[HistoryListItem])
async def list_history() -> list[HistoryListItem]:
    return history_service.list_records(limit=100)


@router.get("/history/{record_id}", response_model=HistoryDetail)
async def get_history(record_id: str) -> HistoryDetail:
    try:
        return history_service.get_record(record_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/history/{record_id}/image")
async def get_history_image(record_id: str) -> FileResponse:
    try:
        image_path, content_type = history_service.get_image_path(record_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path=image_path, media_type=content_type)


@router.post("/batches/upload", response_model=BatchDetail)
async def upload_batch(
    files: list[UploadFile] = File(...),
    relative_paths: list[str] = Form(...),
    batch_name: str | None = Form(default=None),
) -> BatchDetail:
    if len(files) != len(relative_paths):
        raise HTTPException(status_code=400, detail="files 和 relative_paths 数量不一致。")

    batch_id, _ = batch_service.create_batch(name=batch_name)
    max_bytes = settings.max_image_size_mb * 1024 * 1024

    for file, relative_path in zip(files, relative_paths):
        content_type = file.content_type or ""
        if content_type not in {"image/jpeg", "image/png", "image/webp"}:
            batch_service.add_item(
                batch_id=batch_id,
                filename=file.filename or "unknown",
                relative_path=relative_path,
                content_type=content_type or "application/octet-stream",
                image_bytes=b"",
                result=None,
                error="不支持的图片格式。",
            )
            continue

        image_bytes = await file.read()
        if len(image_bytes) > max_bytes:
            batch_service.add_item(
                batch_id=batch_id,
                filename=file.filename or "unknown",
                relative_path=relative_path,
                content_type=content_type,
                image_bytes=image_bytes,
                result=None,
                error=f"图片超过 {settings.max_image_size_mb}MB 限制。",
            )
            continue

        try:
            result = await _analyze_bytes(image_bytes=image_bytes, content_type=content_type)
            batch_service.add_item(
                batch_id=batch_id,
                filename=file.filename or "unknown",
                relative_path=relative_path,
                content_type=content_type,
                image_bytes=image_bytes,
                result=result,
                error=None,
            )
        except HTTPException as exc:
            batch_service.add_item(
                batch_id=batch_id,
                filename=file.filename or "unknown",
                relative_path=relative_path,
                content_type=content_type,
                image_bytes=image_bytes,
                result=None,
                error=str(exc.detail),
            )

    return batch_service.get_batch_detail(batch_id)


@router.get("/batches", response_model=list[BatchSummary])
async def list_batches() -> list[BatchSummary]:
    return batch_service.list_batches(limit=100)


@router.get("/batches/{batch_id}", response_model=BatchDetail)
async def get_batch(batch_id: str) -> BatchDetail:
    try:
        return batch_service.get_batch_detail(batch_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/batches/{batch_id}/items/{item_id}/image")
async def get_batch_item_image(batch_id: str, item_id: str) -> FileResponse:
    try:
        image_path, content_type = batch_service.get_item_image_path(batch_id=batch_id, item_id=item_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path=image_path, media_type=content_type)


@router.get("/batches/{batch_id}/export-markdown")
async def export_batch_markdown(batch_id: str) -> StreamingResponse:
    try:
        markdown = batch_service.export_batch_markdown(batch_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    filename = f"batch-{batch_id}.md"
    return StreamingResponse(
        iter([markdown.encode("utf-8")]),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
