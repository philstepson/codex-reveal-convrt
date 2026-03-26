from enum import Enum
from typing import Dict, List, Tuple


class ConversionMode(str, Enum):
    EDITABLE = "editable"
    HYBRID = "hybrid"
    SCREENSHOT = "screenshot"
    SKIP = "skip"


class FragmentHandling(str, Enum):
    EXPAND_FINAL = "expand_final"
    MULTI_SLIDE = "multi_slide"


class CodeBlockHandling(str, Enum):
    EDITABLE_TEXT = "editable_text"
    SCREENSHOT = "screenshot"


class FallbackMode(str, Enum):
    HYBRID_PREFERRED = "hybrid_preferred"
    SCREENSHOT_PREFERRED = "screenshot_preferred"


class AspectRatio(str, Enum):
    WIDE_16_9 = "16:9"
    STANDARD_4_3 = "4:3"


SUPPORTED_EXTENSIONS: Dict[str, List[str]] = {
    "reveal_zip": ["zip"],
    "notes_markdown": ["md", "markdown"],
    "pptx_template": ["pptx"],
    "html": ["html", "htm"],
}

DEFAULT_SLIDE_WIDTH_INCHES = 13.333
DEFAULT_SLIDE_HEIGHT_INCHES = 7.5
DEFAULT_SLIDE_PIXELS: Tuple[int, int] = (1280, 720)

DEFAULT_SETTINGS = {
    "fragment_handling": FragmentHandling.EXPAND_FINAL,
    "code_block_handling": CodeBlockHandling.EDITABLE_TEXT,
    "fallback_mode": FallbackMode.HYBRID_PREFERRED,
    "aspect_ratio": AspectRatio.WIDE_16_9,
}
