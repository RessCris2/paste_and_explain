import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.schemas.analysis import AnalyzeResponse, BatchDetail, BatchItemResult, BatchSummary
from app.utils.markdown import render_markdown


class BatchService:
    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or Path("data/batches")
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def _batch_dir(self, batch_id: str) -> Path:
        return self.base_dir / batch_id

    def _batch_json_path(self, batch_id: str) -> Path:
        return self._batch_dir(batch_id) / "batch.json"

    def create_batch(self, name: str | None = None) -> tuple[str, str]:
        batch_id = str(uuid4())
        created_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "id": batch_id,
            "name": name or f"批次-{created_at}",
            "created_at": created_at,
            "items": [],
        }
        batch_dir = self._batch_dir(batch_id)
        batch_dir.mkdir(parents=True, exist_ok=True)
        (batch_dir / "items").mkdir(parents=True, exist_ok=True)
        self._batch_json_path(batch_id).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return batch_id, created_at

    def _load_batch(self, batch_id: str) -> dict:
        path = self._batch_json_path(batch_id)
        if not path.exists():
            raise FileNotFoundError("批次不存在。")
        return json.loads(path.read_text(encoding="utf-8"))

    def _save_batch(self, batch_id: str, payload: dict) -> None:
        self._batch_json_path(batch_id).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def add_item(
        self,
        batch_id: str,
        filename: str,
        relative_path: str,
        content_type: str,
        image_bytes: bytes,
        result: AnalyzeResponse | None,
        error: str | None,
    ) -> str:
        payload = self._load_batch(batch_id)
        item_id = str(uuid4())
        item_dir = self._batch_dir(batch_id) / "items" / item_id
        item_dir.mkdir(parents=True, exist_ok=True)
        ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(
            content_type, "bin"
        )
        image_name = f"image.{ext}"
        (item_dir / image_name).write_bytes(image_bytes)
        item = {
            "id": item_id,
            "filename": filename,
            "relative_path": relative_path,
            "content_type": content_type,
            "image_name": image_name,
            "status": "done" if not error else "failed",
            "result": result.model_dump() if result else None,
            "error": error,
        }
        payload["items"].append(item)
        self._save_batch(batch_id, payload)
        return item_id

    def list_batches(self, limit: int = 50) -> list[BatchSummary]:
        all_batches: list[dict] = []
        for path in self.base_dir.glob("*/batch.json"):
            try:
                all_batches.append(json.loads(path.read_text(encoding="utf-8")))
            except json.JSONDecodeError:
                continue
        all_batches.sort(key=lambda it: it.get("created_at", ""), reverse=True)
        result: list[BatchSummary] = []
        for batch in all_batches[:limit]:
            items = batch.get("items") or []
            success_count = sum(1 for i in items if i.get("status") == "done")
            fail_count = sum(1 for i in items if i.get("status") == "failed")
            result.append(
                BatchSummary(
                    id=batch["id"],
                    name=batch.get("name") or batch["id"],
                    created_at=batch["created_at"],
                    total_count=len(items),
                    success_count=success_count,
                    fail_count=fail_count,
                )
            )
        return result

    def get_batch_detail(self, batch_id: str) -> BatchDetail:
        batch = self._load_batch(batch_id)
        items_payload = batch.get("items") or []
        items: list[BatchItemResult] = []
        for item in items_payload:
            result_data = item.get("result")
            analyze_result = AnalyzeResponse.model_validate(result_data) if result_data else None
            items.append(
                BatchItemResult(
                    id=item["id"],
                    filename=item.get("filename") or "",
                    relative_path=item.get("relative_path") or "",
                    status=item.get("status") or "failed",
                    image_url=f"/api/batches/{batch_id}/items/{item['id']}/image",
                    result=analyze_result,
                    error=item.get("error"),
                )
            )
        success_count = sum(1 for i in items if i.status == "done")
        fail_count = sum(1 for i in items if i.status == "failed")
        return BatchDetail(
            id=batch["id"],
            name=batch.get("name") or batch["id"],
            created_at=batch["created_at"],
            total_count=len(items),
            success_count=success_count,
            fail_count=fail_count,
            items=items,
        )

    def get_item_image_path(self, batch_id: str, item_id: str) -> tuple[Path, str]:
        batch = self._load_batch(batch_id)
        for item in batch.get("items") or []:
            if item.get("id") != item_id:
                continue
            image_path = self._batch_dir(batch_id) / "items" / item_id / str(item.get("image_name"))
            if not image_path.exists():
                raise FileNotFoundError("批次图片不存在。")
            return image_path, item.get("content_type") or "application/octet-stream"
        raise FileNotFoundError("批次条目不存在。")

    def export_batch_markdown(self, batch_id: str) -> str:
        detail = self.get_batch_detail(batch_id)
        lines = [
            f"# 批次结果导出 - {detail.name}",
            "",
            f"- 批次ID: `{detail.id}`",
            f"- 创建时间: {detail.created_at}",
            f"- 总数: {detail.total_count} / 成功: {detail.success_count} / 失败: {detail.fail_count}",
            "",
        ]
        for idx, item in enumerate(detail.items, start=1):
            lines.extend([f"## {idx}. {item.relative_path or item.filename}", ""])
            if item.result:
                lines.append(
                    render_markdown(
                        raw_text=item.result.raw_text,
                        analysis=item.result.analysis,
                    )
                )
            else:
                lines.extend(["（该条目处理失败）", item.error or "未知错误", ""])
            lines.append("")
        return "\n".join(lines)
