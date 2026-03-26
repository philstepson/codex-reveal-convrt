from dataclasses import dataclass
import re
from typing import Dict, List, Optional, Tuple

from rapidfuzz import fuzz, process

from .models import NotesEntry, SlideData


@dataclass
class MatchResult:
    matches: List[Tuple[str, str, float]]
    unmatched_slides: List[str]
    unmatched_notes: List[str]
    warnings: List[str]


def match_notes_to_slides(slides: List[SlideData], notes: List[NotesEntry]) -> MatchResult:
    """
    Match notes to slides by title.
    Strategy:
    1) Exact match on normalized titles
    2) Fuzzy match (rapidfuzz) if no exact match
    """
    warnings: List[str] = []
    matches: List[Tuple[str, str, float]] = []
    unmatched_slides: List[str] = []
    unmatched_notes: List[str] = []

    slide_map: Dict[str, List[SlideData]] = {}
    for slide in sorted(slides, key=lambda s: (s.index, s.id)):
        key = _normalize(slide.title)
        slide_map.setdefault(key, []).append(slide)

    ambiguous_titles = [key for key, group in slide_map.items() if len(group) > 1 and key]
    if ambiguous_titles:
        warnings.append(f"Ambiguous slide titles detected: {len(ambiguous_titles)}")

    unmatched_slides = [slide.id for slide in slides]
    matched_slide_ids: set[str] = set()
    matched_note_indices: set[int] = set()

    note_map: Dict[str, List[NotesEntry]] = {}
    for note in notes:
        note_key = _normalize(note.title)
        note_map.setdefault(note_key, []).append(note)

    ambiguous_notes = [key for key, group in note_map.items() if len(group) > 1 and key]
    if ambiguous_notes:
        warnings.append(f"Ambiguous notes titles detected: {len(ambiguous_notes)}")

    # Exact matches first
    for idx, note in enumerate(notes):
        note_key = _normalize(note.title)
        if not note_key:
            unmatched_notes.append(note.title)
            continue
        candidates = slide_map.get(note_key, [])
        if len(candidates) == 1:
            slide = candidates[0]
            matches.append((slide.id, note.title, 1.0))
            matched_slide_ids.add(slide.id)
            matched_note_indices.add(idx)
        elif len(candidates) > 1:
            warnings.append(f"Ambiguous exact match for notes title: {note.title}")

    # Fuzzy matches for remaining notes
    slide_titles = [
        (slide.id, slide.title)
        for slide in sorted(slides, key=lambda s: (s.index, s.id))
        if slide.title
    ]
    normalized_titles = {slide_id: _normalize(title) for slide_id, title in slide_titles}

    for idx, note in enumerate(notes):
        if idx in matched_note_indices:
            continue
        note_key = _normalize(note.title)
        if not note_key:
            continue
        best = _best_fuzzy_match(note_key, normalized_titles)
        if best is None:
            unmatched_notes.append(note.title)
            continue
        slide_id, score = best
        if score < 80:
            unmatched_notes.append(note.title)
            continue
        if slide_id in matched_slide_ids:
            warnings.append(f"Ambiguous fuzzy match for notes title: {note.title}")
            continue
        matches.append((slide_id, note.title, score / 100.0))
        matched_slide_ids.add(slide_id)
        matched_note_indices.add(idx)

    for slide in slides:
        if slide.id not in matched_slide_ids:
            unmatched_slides.append(slide.id)

    return MatchResult(
        matches=matches,
        unmatched_slides=unmatched_slides,
        unmatched_notes=unmatched_notes,
        warnings=warnings,
    )


def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\\s]", "", text)
    text = re.sub(r"\\s+", " ", text)
    return text


def _best_fuzzy_match(
    note_key: str, normalized_titles: Dict[str, str]
) -> Optional[Tuple[str, float]]:
    if not normalized_titles:
        return None
    choices = sorted(normalized_titles.items(), key=lambda item: item[0])
    def _scorer(query, choice, **_kwargs):
        return fuzz.token_sort_ratio(query, choice[1])

    best = process.extractOne(
        note_key,
        choices,
        scorer=_scorer,
    )
    if not best:
        return None
    choice, score, _ = best
    slide_id = choice[0]
    return slide_id, float(score)
