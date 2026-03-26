from typing import List, Tuple
from urllib.parse import urlparse

from .models import SlideData, SlideElementType


def map_links(slide: SlideData) -> Tuple[List[Tuple[str, str]], List[str]]:
    """
    Return (links, warnings) where links are (text, href).
    Only external links are considered safe to map.
    """
    links: List[Tuple[str, str]] = []
    warnings: List[str] = []

    for element in slide.elements:
        if element.type != SlideElementType.LINK:
            continue
        href = element.href or ""
        text = element.text or href
        if not _is_external(href):
            warnings.append(f"Non-external link skipped: {href}")
            continue
        links.append((text, href))

    return links, warnings


def _is_external(href: str) -> bool:
    try:
        parsed = urlparse(href)
    except Exception:
        return False
    return parsed.scheme in {"http", "https"}
