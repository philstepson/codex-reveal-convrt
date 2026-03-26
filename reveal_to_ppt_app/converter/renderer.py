from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

from playwright.sync_api import sync_playwright


@dataclass
class RenderResult:
    slide_image: Optional[Path]
    warnings: list[str]

@dataclass
class SlideRender:
    index: int
    thumbnail_path: Optional[Path]
    screenshot_path: Optional[Path]
    warnings: List[str] = field(default_factory=list)


@dataclass
class DeckRender:
    slides: List[SlideRender]
    warnings: List[str]


def render_deck(
    html_path: Path,
    output_dir: Path,
    viewport: Tuple[int, int] = (1280, 720),
    thumbnail_width: int = 320,
) -> DeckRender:
    """
    Render slide thumbnails and full screenshots using Playwright.
    """
    warnings: List[str] = []
    output_dir.mkdir(parents=True, exist_ok=True)

    try:
        p = sync_playwright().start()
        browser = p.chromium.launch()
    except Exception as exc:
        return DeckRender(slides=[], warnings=[f"Playwright launch failed: {exc}"])

    try:
        page = browser.new_page(viewport={"width": viewport[0], "height": viewport[1]})
        page.goto(html_path.resolve().as_uri())

        page.wait_for_timeout(800)
        slide_coords = _collect_slide_coords(page)
        if not slide_coords:
            warnings.append("Unable to detect slides; fallback to a single screenshot.")
            slide_coords = [(0, 0)]

        slide_renders: List[SlideRender] = []
        for idx, (h, v) in enumerate(slide_coords):
            slide_warnings: List[str] = []
            try:
                page.evaluate(
                    "([h, v]) => window.Reveal ? window.Reveal.slide(h, v) : null",
                    [h, v],
                )
                page.wait_for_timeout(200)
            except Exception:
                slide_warnings.append("Reveal navigation unavailable; screenshot may be approximate.")

            slide_area = page.locator(".reveal").first
            screenshot_path = output_dir / f"slide_{idx + 1:03d}.png"
            try:
                slide_area.screenshot(path=str(screenshot_path))
            except Exception:
                slide_warnings.append("Failed to capture slide area; using full-page screenshot.")
                page.screenshot(path=str(screenshot_path), full_page=True)

            thumbnail_path = output_dir / f"slide_{idx + 1:03d}_thumb.png"
            try:
                slide_area.screenshot(path=str(thumbnail_path), width=thumbnail_width)
            except Exception:
                slide_warnings.append("Failed to capture thumbnail; using full screenshot.")
                thumbnail_path = screenshot_path

            slide_renders.append(
                SlideRender(
                    index=idx,
                    thumbnail_path=thumbnail_path,
                    screenshot_path=screenshot_path,
                    warnings=slide_warnings,
                )
            )

        browser.close()
        p.stop()
    except Exception as exc:
        warnings.append(f"Playwright render error: {exc}")
        try:
            browser.close()
            p.stop()
        except Exception:
            pass
        return DeckRender(slides=slide_renders, warnings=warnings)

    return DeckRender(slides=slide_renders, warnings=warnings)


def render_slide(html_path: Path, slide_index: int, output_dir: Path) -> RenderResult:
    """
    Render a full slide screenshot using Playwright.
    """
    deck = render_deck(html_path, output_dir)
    if slide_index < 0 or slide_index >= len(deck.slides):
        return RenderResult(slide_image=None, warnings=["Slide index out of range."])
    slide = deck.slides[slide_index]
    return RenderResult(slide_image=slide.screenshot_path, warnings=slide.warnings)


def _collect_slide_coords(page) -> List[Tuple[int, int]]:
    try:
        return page.evaluate(
            """
            () => {
                const sections = Array.from(document.querySelectorAll('.reveal .slides section'));
                const leaves = sections.filter(section => !section.querySelector('section'));
                return leaves.map(section => {
                    const h = parseInt(section.getAttribute('data-index-h') || '0', 10);
                    const v = parseInt(section.getAttribute('data-index-v') || '0', 10);
                    return [h, v];
                });
            }
            """
        )
    except Exception:
        return []
