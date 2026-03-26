"""Converter package for Reveal.js to PPTX hybrid conversion."""

from .config import ConversionMode
from .models import (
    AppState,
    ConversionManifest,
    ConversionReport,
    ConversionSettings,
    NotesEntry,
    SlideData,
    SlideElement,
    SlideOverride,
)

__all__ = [
    "ConversionMode",
    "ConversionSettings",
    "SlideElement",
    "SlideData",
    "NotesEntry",
    "SlideOverride",
    "ConversionManifest",
    "ConversionReport",
    "AppState",
]
