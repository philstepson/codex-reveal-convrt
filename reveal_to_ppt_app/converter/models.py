from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple

from .config import (
    AspectRatio,
    CodeBlockHandling,
    ConversionMode,
    DEFAULT_SETTINGS,
    FallbackMode,
    FragmentHandling,
)


class SlideElementType(str, Enum):
    TEXT = "text"
    BULLET = "bullet"
    IMAGE = "image"
    LINK = "link"
    IFRAME = "iframe"
    CODE = "code"
    SVG = "svg"
    HTML = "html"


@dataclass
class SlideElement:
    id: str
    type: SlideElementType
    text: str = ""
    src: Optional[str] = None
    href: Optional[str] = None
    bbox: Optional[Tuple[int, int, int, int]] = None
    is_fragment: bool = False
    order: int = 0
    raw_html: Optional[str] = None


@dataclass
class SlideData:
    id: str
    index: int
    title: str = ""
    elements: List[SlideElement] = field(default_factory=list)
    mode: ConversionMode = ConversionMode.HYBRID
    notes: str = ""
    warnings: List[str] = field(default_factory=list)
    missing_assets: List[str] = field(default_factory=list)
    raw_html: Optional[str] = None
    thumbnail_path: Optional[str] = None
    screenshot_path: Optional[str] = None
    render_warnings: List[str] = field(default_factory=list)
    region_capture_used: bool = False
    region_capture_fallback: bool = False


@dataclass
class NotesEntry:
    title: str
    body: str
    slide_id: Optional[str] = None
    match_score: Optional[float] = None


@dataclass
class ConversionSettings:
    fragment_handling: FragmentHandling = DEFAULT_SETTINGS["fragment_handling"]
    code_block_handling: CodeBlockHandling = DEFAULT_SETTINGS["code_block_handling"]
    fallback_mode: FallbackMode = DEFAULT_SETTINGS["fallback_mode"]
    aspect_ratio: AspectRatio = DEFAULT_SETTINGS["aspect_ratio"]
    preserve_hyperlinks: bool = True
    enable_region_capture: bool = True


@dataclass
class SlideOverride:
    slide_id: str
    mode: Optional[ConversionMode] = None
    fragment_handling: Optional[FragmentHandling] = None
    code_block_handling: Optional[CodeBlockHandling] = None
    notes_title: Optional[str] = None


@dataclass
class ConversionManifest:
    slides: List[SlideData] = field(default_factory=list)
    notes: List[NotesEntry] = field(default_factory=list)
    overrides: List[SlideOverride] = field(default_factory=list)
    html_path: Optional[str] = None
    assets_root: Optional[str] = None
    deck_title: Optional[str] = None
    warnings: List[str] = field(default_factory=list)


@dataclass
class ConversionReport:
    total_slides: int
    mode_counts: Dict[str, int]
    missing_assets: List[str]
    unmatched_notes: List[str]
    iframe_slides: List[str]
    warnings: List[str]
    generated_at: str


@dataclass
class AppState:
    settings: ConversionSettings = field(default_factory=ConversionSettings)
    manifest: ConversionManifest = field(default_factory=ConversionManifest)

    def analysis_summary(self) -> List[dict]:
        # TODO: populate with real metrics once analysis is implemented
        return [
            {
                "metric": "slides",
                "value": len(self.manifest.slides),
            },
            {
                "metric": "iframes",
                "value": sum(
                    1
                    for slide in self.manifest.slides
                    for element in slide.elements
                    if element.type == SlideElementType.IFRAME
                ),
            },
            {
                "metric": "code_blocks",
                "value": sum(
                    1
                    for slide in self.manifest.slides
                    for element in slide.elements
                    if element.type == SlideElementType.CODE
                ),
            },
            {
                "metric": "fragments",
                "value": sum(
                    1
                    for slide in self.manifest.slides
                    for element in slide.elements
                    if element.is_fragment
                ),
            },
        ]
