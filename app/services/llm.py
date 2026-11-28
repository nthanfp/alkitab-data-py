import json
import re

import httpx

from app.core.config import settings

SYSTEM_PROMPT = """You are a Bible reference extractor. Given any text, extract Bible verse references.

RESPOND WITH ONLY VALID JSON. NO OTHER TEXT.

Format: {"references": [{"book": "nama kitab Indonesia", "chapter": number, "verse": number, "end_verse": number_or_null}]}

Examples:
- Input: "Yohanes 3:16" → {"references": [{"book": "Yohanes", "chapter": 3, "verse": 16, "end_verse": null}]}
- Input: "Roma 8:28-30" → {"references": [{"book": "Roma", "chapter": 8, "verse": 28, "end_verse": 30}]}
- Input: "1 Korintus 13:4" → {"references": [{"book": "1 Korintus", "chapter": 13, "verse": 4, "end_verse": null}]}

Rules:
- Max 3 references
- Use full Indonesian book names
- ONLY return JSON, nothing else
"""

_VERSE_RE = re.compile(
    r"((?:[123]\s+)?[A-Za-z]+(?:\s+[A-Za-z]+)*)\s+(\d+):(\d+)(?:\s*[-–]\s*(\d+))?"
)


def _regex_extract(text: str) -> list[dict]:
    results = []
    for m in _VERSE_RE.finditer(text):
        book = m.group(1).strip()
        chapter = int(m.group(2))
        verse = int(m.group(3))
        end_verse = int(m.group(4)) if m.group(4) else None
        results.append({"book": book, "chapter": chapter, "verse": verse, "end_verse": end_verse})
    return results[:3]


def _parse_json_from_text(text: str) -> list[dict]:
    content = text.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1].rsplit("```", 1)[0]

    brace_start = content.find('{')
    brace_end = content.rfind('}')
    if brace_start == -1 or brace_end == -1:
        return []

    json_str = content[brace_start:brace_end + 1]
    try:
        parsed = json.loads(json_str)
        return parsed.get("references", [])
    except json.JSONDecodeError:
        return []


async def extract_references(text: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{settings.LLM_BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.LLM_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.LLM_MODEL,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.0,
                },
            )
            resp.raise_for_status()
            response_text = resp.text

            try:
                data = json.loads(response_text)
            except json.JSONDecodeError:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                if start != -1 and end > start:
                    data = json.loads(response_text[start:end])
                else:
                    return []

            message = data.get("choices", [{}])[0].get("message", {})
            content = message.get("content", "")
            if not content:
                content = message.get("reasoning_content", "")

            parsed = _parse_json_from_text(content)
            if parsed:
                return parsed

            # Fallback to regex extraction on raw content or original text
            return _regex_extract(content) or _regex_extract(text)
    except Exception:
        return _regex_extract(text)
