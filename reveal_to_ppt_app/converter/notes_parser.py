from pathlib import Path
from typing import List

from .models import NotesEntry


def parse_notes_markdown(md_path: Path) -> List[NotesEntry]:
    """
    Parse Markdown speaker notes into NotesEntry objects.
    Headings (#, ##, ###, etc.) are treated as slide titles.
    """
    if not md_path.exists():
        raise FileNotFoundError(f"Notes file not found: {md_path}")

    text = md_path.read_text(encoding="utf-8")
    lines = text.splitlines()
    headings = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            level = len(stripped.split(" ")[0])
            title = stripped.lstrip("#").strip()
            headings.append((level, title))

    def is_slide_marker(title: str) -> bool:
        lowered = title.lower().strip()
        return lowered.startswith("slide") or "slide:" in lowered

    slide_markers = [title for _, title in headings if is_slide_marker(title)]
    has_slide_prefix = len(slide_markers) > 0

    entries: List[NotesEntry] = []
    current_title: str | None = None
    current_body: List[str] = []
    current_level: int | None = None

    def is_slide_heading(level: int, title: str) -> bool:
        if has_slide_prefix:
            # If only a few slide markers exist, fall back to all level<=2 headings in order
            if len(slide_markers) < 3:
                return level <= 2
            return is_slide_marker(title)
        return level <= 2

    def normalize_title(title: str) -> str:
        lowered = title.strip()
        if is_slide_marker(lowered):
            # Remove common slide prefixes like "Slide:", "Slide -", "Slide —"
            lowered = lowered.split("slide", 1)[-1]
            lowered = lowered.lstrip(":–—- ").strip()
        return lowered

    def flush() -> None:
        nonlocal current_title, current_body, current_level
        if current_title is None:
            return
        body_text = "\n".join(current_body).strip()
        entries.append(NotesEntry(title=normalize_title(current_title), body=body_text))
        current_title = None
        current_body = []
        current_level = None

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            level = len(stripped.split(" ")[0])
            title = stripped.lstrip("#").strip()
            if is_slide_heading(level, title):
                flush()
                current_title = title
                current_level = level
            else:
                if current_title is not None and current_level is not None and level > current_level:
                    current_body.append(title)
            continue
        if current_title is not None:
            current_body.append(line)

    flush()
    return entries
