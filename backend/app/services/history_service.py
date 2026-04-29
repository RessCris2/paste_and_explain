import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.schemas.analysis import AnalysisPayload, AnalyzeResponse, HistoryDetail, HistoryListItem


class HistoryService:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or Path("data/history")
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _record_dir(self, record_id: str) -> Path:
        return self.base_dir / record_id

    def save_record(
        self,
        image_bytes: bytes,
        content_type: str,
        raw_text: str,
        analysis: AnalysisPayload | None,
        analysis_error: str | None,
    ) -> tuple[str, str]:
        record_id = str(uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        record_dir = self._record_dir(record_id)
        record_dir.mkdir(parents=True, exist_ok=True)

        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(
            content_type, "bin"
        )
        image_name = f"image.{ext}"
        image_path = record_dir / image_name
        image_path.write_bytes(image_bytes)

        payload = {
            "id": record_id,
            "created_at": created_at,
            "content_type": content_type,
            "image_name": image_name,
            "raw_text": raw_text,
            "analysis": analysis.model_dump() if analysis else None,
            "analysis_error": analysis_error,
        }
        (record_dir / "record.json").write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return record_id, created_at

    def _load_record(self, record_id: str) -> dict:
        record_path = self._record_dir(record_id) / "record.json"
        if not record_path.exists():
            raise FileNotFoundError("历史记录不存在。")
        return json.loads(record_path.read_text(encoding="utf-8"))

    def list_records(self, limit: int = 50) -> list[HistoryListItem]:
        records: list[dict] = []
        for record_json in self.base_dir.glob("*/record.json"):
            try:
                records.append(json.loads(record_json.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
        records.sort(key=lambda item: item.get("created_at", ""), reverse=True)

        result: list[HistoryListItem] = []
        for item in records[:limit]:
            result.append(
                HistoryListItem(
                    id=item["id"],
                    created_at=item["created_at"],
                    raw_text_preview=(item.get("raw_text") or "")[:120],
                    has_analysis=bool(item.get("analysis")),
                    image_url=f"/api/history/{item['id']}/image",
                )
            )
        return result

    def get_record(self, record_id: str) -> HistoryDetail:
        item = self._load_record(record_id)
        analysis_data = item.get("analysis")
        analysis = AnalysisPayload.model_validate(analysis_data) if analysis_data else None
        response = AnalyzeResponse(
            raw_text=item.get("raw_text") or "",
            analysis=analysis,
            analysis_error=item.get("analysis_error"),
            history_id=item["id"],
            image_url=f"/api/history/{item['id']}/image",
        )
        return HistoryDetail(
            id=item["id"],
            created_at=item["created_at"],
            content_type=item.get("content_type") or "application/octet-stream",
            result=response,
        )

    def get_image_path(self, record_id: str) -> tuple[Path, str]:
        item = self._load_record(record_id)
        image_name = item.get("image_name")
        content_type = item.get("content_type") or "application/octet-stream"
        image_path = self._record_dir(record_id) / str(image_name)
        if not image_path.exists():
            raise FileNotFoundError("历史图片不存在。")
        return image_path, content_type
