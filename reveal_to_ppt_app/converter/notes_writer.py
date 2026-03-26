from pptx import Presentation

from .models import ConversionManifest
from .title_matcher import match_notes_to_slides


def attach_notes(manifest: ConversionManifest) -> None:
    """
    Attach notes to slide models before PPT generation.
    """
    if not manifest.slides or not manifest.notes:
        return None

    result = match_notes_to_slides(manifest.slides, manifest.notes)
    manifest.warnings.extend(result.warnings)

    slide_lookup = {slide.id: slide for slide in manifest.slides}
    notes_lookup: dict[str, list] = {}
    for note in manifest.notes:
        notes_lookup.setdefault(note.title, []).append(note)

    for slide_id, note_title, score in result.matches:
        slide = slide_lookup.get(slide_id)
        note_list = notes_lookup.get(note_title, [])
        note = next((entry for entry in note_list if entry.slide_id is None), None)
        if not slide or not note:
            continue
        slide.notes = note.body
        note.slide_id = slide_id
        note.match_score = score

    if result.unmatched_slides:
        manifest.warnings.append(f"Unmatched slides: {len(result.unmatched_slides)}")
    if result.unmatched_notes:
        manifest.warnings.append(f"Unmatched notes: {len(result.unmatched_notes)}")

    return None


def write_notes_to_ppt(presentation: Presentation, manifest: ConversionManifest) -> None:
    """
    Attach speaker notes to PPTX slides using slide.notes.
    """
    for slide in manifest.slides:
        if slide.index >= len(presentation.slides):
            continue
        if not slide.notes:
            continue
        ppt_slide = presentation.slides[slide.index]
        notes_frame = ppt_slide.notes_slide.notes_text_frame
        notes_frame.clear()
        notes_frame.text = slide.notes
