from typing import List

from .config import ConversionMode
from .models import SlideData, SlideElementType


def classify_slides(slides: List[SlideData]) -> None:
    """
    Mutates slides in-place with a classification mode.
    """
    for slide in slides:
        iframe_count = _count(slide, SlideElementType.IFRAME)
        code_count = _count(slide, SlideElementType.CODE)
        image_count = _count(slide, SlideElementType.IMAGE)
        link_count = _count(slide, SlideElementType.LINK)
        svg_count = _count(slide, SlideElementType.SVG)
        html_count = _count(slide, SlideElementType.HTML)
        fragment_count = sum(1 for el in slide.elements if el.is_fragment)

        density_score = image_count + link_count
        complex_score = iframe_count + svg_count + html_count

        if iframe_count > 0:
            slide.mode = ConversionMode.SCREENSHOT
            slide.warnings.append("Iframe detected; using screenshot mode.")
            continue

        if complex_score > 0:
            slide.mode = ConversionMode.HYBRID
            continue

        if code_count >= 2:
            slide.mode = ConversionMode.HYBRID
            slide.warnings.append("Multiple code blocks; using hybrid mode.")
            continue

        if density_score >= 6:
            slide.mode = ConversionMode.HYBRID
            slide.warnings.append("High link/image density; using hybrid mode.")
            continue

        if fragment_count >= 4:
            slide.mode = ConversionMode.HYBRID
            slide.warnings.append("Many fragments; using hybrid mode.")
            continue

        slide.mode = ConversionMode.EDITABLE


def _count(slide: SlideData, element_type: SlideElementType) -> int:
    return sum(1 for element in slide.elements if element.type == element_type)
