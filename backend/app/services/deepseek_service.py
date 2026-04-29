import json
from typing import Any

import httpx

from app.config import settings
from app.schemas.analysis import AnalysisPayload


class DeepSeekService:
    @staticmethod
    def _extract_json_text(content: str) -> str:
        stripped = content.strip()
        if stripped.startswith("```"):
            lines = stripped.splitlines()
            if len(lines) >= 3:
                return "\n".join(lines[1:-1]).strip()
        return stripped

    def _build_messages(self, text: str) -> list[dict[str, str]]:
        system_prompt = (
            "你是英语学习讲解助手。你必须只输出 JSON，不要输出任何额外文本。"
            "输出格式固定为: "
            '{"summary":"","vocabulary":[{"word":"","part_of_speech":"","meaning_zh":"","example":""}],'
            '"grammar_points":[{"rule":"","sentence_example":"","explanation_zh":""}],'
            '"sentence_breakdown":[{"original_sentence":"","structure":"","explanation_zh":""}],'
            '"full_translation":""}'
        )
        user_prompt = (
            "请分析以下 OCR 文本，并用中文输出词汇、语法、句子结构与整体翻译。\n"
            f"OCR 文本:\n{text}"
        )
        return [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

    async def analyze_text(self, text: str) -> AnalysisPayload:
        if not settings.deepseek_api_key:
            raise ValueError("未配置 DEEPSEEK_API_KEY。")

        payload: dict[str, Any] = {
            "model": settings.deepseek_model,
            "messages": self._build_messages(text),
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        headers = {"Authorization": f"Bearer {settings.deepseek_api_key}"}

        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                f"{settings.deepseek_base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]

        data = json.loads(self._extract_json_text(content))
        try:
            return AnalysisPayload.model_validate(data)
        except Exception:
            payload["messages"].append(
                {
                    "role": "user",
                    "content": "你上次输出不符合 schema。请严格按 JSON 字段重新输出。",
                }
            )
            async with httpx.AsyncClient(timeout=45.0) as client:
                retry_resp = await client.post(
                    f"{settings.deepseek_base_url}/chat/completions",
                    json=payload,
                    headers=headers,
                )
                retry_resp.raise_for_status()
                retry_content = retry_resp.json()["choices"][0]["message"]["content"]
            retry_data = json.loads(self._extract_json_text(retry_content))
            return AnalysisPayload.model_validate(retry_data)
