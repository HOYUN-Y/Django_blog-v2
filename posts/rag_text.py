"""RAG 문서용 텍스트 정제 유틸.

포스트 본문은 Markdown이며 그 안에 draw.io/Mermaid가 삽입한 원본 `<svg>`,
이미지 태그, 코드펜스 등이 섞여 있다. 이를 그대로 ChatDocument에 저장하면
검색 대상 텍스트가 태그로 오염돼(예: 수천 자짜리 SVG path 좌표) 정작 본문
내용이 밀려나고 검색 품질이 떨어진다. 이 함수로 사람이 읽는 순수 텍스트만 남긴다.
"""
import re

# <svg>...</svg> 통째 제거 (draw.io/Mermaid 삽입물 — path 좌표가 수천 자)
_SVG_RE = re.compile(r"<svg\b[^>]*>.*?</svg>", re.IGNORECASE | re.DOTALL)
# 남은 HTML 태그 제거
_TAG_RE = re.compile(r"<[^>]+>")
# 마크다운 이미지 ![alt](url) → alt만 남김
_IMG_RE = re.compile(r"!\[([^\]]*)\]\([^)]*\)")
# ```mermaid 등 코드펜스 블록 제거 (다이어그램 소스는 검색 가치 낮음)
_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
# 3줄 이상 연속 빈 줄 → 2줄로
_BLANKS_RE = re.compile(r"\n{3,}")


def clean_for_rag(text: str, limit: int = 2500) -> str:
    """Markdown/HTML 본문에서 사람이 읽는 순수 텍스트만 추려 반환한다."""
    if not text:
        return ""
    t = _SVG_RE.sub(" ", text)
    t = _FENCE_RE.sub(" ", t)
    t = _IMG_RE.sub(r"\1", t)
    t = _TAG_RE.sub(" ", t)
    # 남은 공백/빈 줄 정리
    t = _BLANKS_RE.sub("\n\n", t)
    t = "\n".join(line.rstrip() for line in t.splitlines())
    t = t.strip()
    return t[:limit]
