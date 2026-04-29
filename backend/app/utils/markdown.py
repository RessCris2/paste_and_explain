from app.schemas.analysis import AnalysisPayload


def render_markdown(raw_text: str, analysis: AnalysisPayload | None) -> str:
    lines: list[str] = [
        "# OCR 学习讲解结果",
        "",
        "## OCR 原文",
        "",
        raw_text.strip() or "(空)",
        "",
        "## 整体摘要",
        "",
        analysis.summary if analysis else "未生成讲解（可能未配置 DeepSeek 或分析失败）。",
        "",
    ]

    if not analysis:
        return "\n".join(lines)

    lines.extend(["## 词汇讲解", ""])

    for item in analysis.vocabulary:
        lines.append(
            f"- **{item.word}** ({item.part_of_speech or '词性未标注'})：{item.meaning_zh}"
        )
        if item.example:
            lines.append(f"  - 例句：{item.example}")

    lines.extend(["", "## 语法点", ""])

    for idx, point in enumerate(analysis.grammar_points, start=1):
        lines.extend(
            [
                f"{idx}. 规则：{point.rule}",
                f"   - 句中示例：{point.sentence_example}",
                f"   - 说明：{point.explanation_zh}",
            ]
        )

    lines.extend(["", "## 句子拆解", ""])
    for idx, item in enumerate(analysis.sentence_breakdown, start=1):
        lines.extend(
            [
                f"{idx}. 原句：{item.original_sentence}",
                f"   - 结构：{item.structure}",
                f"   - 讲解：{item.explanation_zh}",
            ]
        )

    lines.extend(["", "## 全文翻译", "", analysis.full_translation, ""])
    return "\n".join(lines)
