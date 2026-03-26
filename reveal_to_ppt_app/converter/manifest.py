from typing import List

from .models import ConversionManifest, NotesEntry, SlideData


def build_manifest(slides: List[SlideData], notes: List[NotesEntry]) -> ConversionManifest:
    """
    Build a ConversionManifest from slides and notes.
    """
    # TODO: add warnings, mapping status, etc.
    return ConversionManifest(slides=slides, notes=notes, warnings=[])
