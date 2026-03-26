from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from playwright.sync_api import sync_playwright


@dataclass
class RegionCapture:
    image_path: Optional[Path]
    bbox: Optional[tuple[int, int, int, int]]
    bbox_norm: Optional[Tuple[float, float, float, float]]
    reason: str


@dataclass
class RegionCaptureResult:
    regions: List[RegionCapture]
    fallback_full_slide: bool
    warnings: List[str]


def capture_complex_regions(
    html_path: Path,
    slide_index: int,
    output_dir: Path,
    include_code_blocks: bool = False,
) -> RegionCaptureResult:
    """
    Identify complex regions and capture them as images.
    Robust-first approach: detect elements likely to require rasterization and
    fallback to full-slide if detection is uncertain.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    warnings: List[str] = []
    regions: List[RegionCapture] = []
    fallback_full_slide = False

    viewport_width = 1280
    viewport_height = 720

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": viewport_width, "height": viewport_height})
        page.goto(html_path.resolve().as_uri())
        page.wait_for_timeout(800)

        try:
            page.evaluate(
                "index => window.Reveal ? window.Reveal.slide(index, 0) : null", slide_index
            )
            page.wait_for_timeout(200)
        except Exception:
            warnings.append("Reveal navigation unavailable; region capture may be inaccurate.")

        # Detect complex elements by tag type
        complex_selectors = ["iframe", "svg", "canvas", "video", "object", "embed"]
        if include_code_blocks:
            complex_selectors.append("pre")
        for selector in complex_selectors:
            nodes = page.query_selector_all(f".reveal .slides section.present {selector}")
            for idx, node in enumerate(nodes):
                try:
                    box = node.bounding_box()
                except Exception:
                    box = None
                if not box:
                    fallback_full_slide = True
                    warnings.append("Bounding box detection failed; using full-slide fallback.")
                    continue
                if box["width"] <= 8 or box["height"] <= 8:
                    warnings.append("Region too small; ignoring.")
                    continue
                if box["x"] < 0 or box["y"] < 0:
                    fallback_full_slide = True
                    warnings.append("Region outside viewport; using full-slide fallback.")
                    continue
                if box["x"] + box["width"] > viewport_width * 1.05 or box["y"] + box["height"] > viewport_height * 1.05:
                    fallback_full_slide = True
                    warnings.append("Region exceeds viewport; using full-slide fallback.")
                    continue
                image_path = output_dir / f"region_{selector}_{idx:02d}.png"
                try:
                    node.screenshot(path=str(image_path))
                    regions.append(
                        RegionCapture(
                            image_path=image_path,
                            bbox=(int(box["x"]), int(box["y"]), int(box["width"]), int(box["height"])),
                            bbox_norm=(
                                float(box["x"]) / viewport_width,
                                float(box["y"]) / viewport_height,
                                float(box["width"]) / viewport_width,
                                float(box["height"]) / viewport_height,
                            ),
                            reason=f"{selector} detected",
                        )
                    )
                except Exception:
                    fallback_full_slide = True
                    warnings.append("Region screenshot failed; using full-slide fallback.")

        browser.close()

    return RegionCaptureResult(
        regions=regions, fallback_full_slide=fallback_full_slide, warnings=warnings
    )
