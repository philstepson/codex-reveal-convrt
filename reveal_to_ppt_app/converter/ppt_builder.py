from copy import deepcopy
from pathlib import Path
from typing import Optional

from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import PP_PLACEHOLDER
from pptx.util import Inches, Pt

from .config import (
    DEFAULT_SLIDE_HEIGHT_INCHES,
    DEFAULT_SLIDE_WIDTH_INCHES,
    FragmentHandling,
    CodeBlockHandling,
    ConversionMode,
)
from .link_mapper import map_links
from .models import ConversionManifest, ConversionSettings, SlideElementType, SlideData
from .notes_writer import write_notes_to_ppt
from .region_capture import capture_complex_regions


def build_pptx(
    manifest: ConversionManifest,
    output_path: Path,
    settings: ConversionSettings,
    template_path: Optional[Path] = None,
) -> None:
    """
    Build a PPTX file from the manifest using python-pptx.
    """
    if template_path and template_path.exists():
        presentation = Presentation(str(template_path))
        use_template = True
    else:
        presentation = Presentation()
        use_template = False

    if not use_template:
        presentation.slide_width = Inches(DEFAULT_SLIDE_WIDTH_INCHES)
        presentation.slide_height = Inches(DEFAULT_SLIDE_HEIGHT_INCHES)
    else:
        _clear_existing_slides(presentation)

    blank_layout = (
        presentation.slide_layouts[6]
        if len(presentation.slide_layouts) > 6
        else presentation.slide_layouts[0]
    )
    title_layout = presentation.slide_layouts[61] if len(presentation.slide_layouts) > 61 else _find_title_body_layout(presentation) or presentation.slide_layouts[0]

    overrides_map = {override.slide_id: override for override in manifest.overrides}
    slides_for_export = _apply_fragment_handling(manifest.slides, settings, overrides_map)

    for slide in slides_for_export:
        layout = blank_layout if slide.mode.value == "screenshot" else title_layout
        ppt_slide = presentation.slides.add_slide(layout)

        effective_code_handling = settings.code_block_handling
        override = overrides_map.get(slide.id)
        if not override and hasattr(slide, "base_id"):
            override = overrides_map.get(getattr(slide, "base_id"))
        if override and override.code_block_handling:
            effective_code_handling = override.code_block_handling

        if (
            effective_code_handling == CodeBlockHandling.SCREENSHOT
            and any(el.type == SlideElementType.CODE for el in slide.elements)
            and slide.mode.value == "editable"
        ):
            slide.mode = ConversionMode.HYBRID
            slide.warnings.append("Code blocks set to screenshot; switched to hybrid mode.")

        if slide.mode.value == "screenshot" and slide.screenshot_path:
            _add_full_slide_image(ppt_slide, Path(slide.screenshot_path), presentation)
            continue

        if slide.mode.value == "hybrid":
            regions_added = False
            fallback_full = False
            if settings.enable_region_capture:
                include_code = effective_code_handling == CodeBlockHandling.SCREENSHOT
                regions_added, fallback_full = _add_complex_regions(
                    ppt_slide, slide, manifest, presentation, include_code
                )
                if include_code and not regions_added and any(
                    el.type == SlideElementType.CODE for el in slide.elements
                ):
                    slide.render_warnings.append("Code blocks not captured; using full-slide fallback.")
                    slide.region_capture_fallback = True
                    fallback_full = True
            if fallback_full and slide.screenshot_path:
                _add_full_slide_image(ppt_slide, Path(slide.screenshot_path), presentation, behind=True)

        force_visible = use_template
        _add_title(ppt_slide, slide.title, force_visible)
        _add_body_text(ppt_slide, slide, effective_code_handling, force_visible)
        _add_images(ppt_slide, slide, manifest)
        _add_links(ppt_slide, slide, settings)

    export_manifest = deepcopy(manifest)
    export_manifest.slides = slides_for_export
    write_notes_to_ppt(presentation, export_manifest)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(str(output_path))


def _add_title(ppt_slide, title: str, force_visible: bool) -> None:
    if not title:
        return
    placeholder = _get_placeholder(ppt_slide, PP_PLACEHOLDER.TITLE)
    if placeholder is not None:
        placeholder.text = title
        if force_visible:
            for paragraph in placeholder.text_frame.paragraphs:
                for run in paragraph.runs:
                    run.font.color.rgb = _visible_text_color()
        return
    textbox = ppt_slide.shapes.add_textbox(Inches(0.6), Inches(0.3), Inches(12.0), Inches(0.7))
    frame = textbox.text_frame
    frame.clear()
    run = frame.paragraphs[0].add_run()
    run.text = title
    run.font.size = Pt(32)
    if force_visible:
        run.font.color.rgb = _visible_text_color()
    frame.paragraphs[0].alignment = PP_ALIGN.LEFT


def _add_body_text(ppt_slide, slide, code_handling: CodeBlockHandling, force_visible: bool) -> None:
    body_lines = []
    bullets = []
    code_blocks = []
    for element in slide.elements:
        if element.type == SlideElementType.TEXT:
            body_lines.append(element.text)
        elif element.type == SlideElementType.BULLET:
            bullets.append(element.text)
        elif element.type == SlideElementType.CODE:
            if code_handling == CodeBlockHandling.EDITABLE_TEXT:
                code_blocks.append(element.text)
            else:
                slide.warnings.append("Code block skipped due to screenshot mode.")

    if not body_lines and not bullets:
        return

    placeholder = _get_placeholder(ppt_slide, PP_PLACEHOLDER.BODY)
    if placeholder is not None:
        frame = placeholder.text_frame
    else:
        textbox = ppt_slide.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(8.5), Inches(4.8))
        frame = textbox.text_frame
    frame.word_wrap = True
    frame.clear()

    first = True
    for line in body_lines:
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        paragraph.text = line
        paragraph.level = 0
        if force_visible:
            for run in paragraph.runs:
                run.font.color.rgb = _visible_text_color()
        first = False

    for bullet in bullets:
        paragraph = frame.add_paragraph()
        paragraph.text = bullet
        paragraph.level = 1
        if force_visible:
            for run in paragraph.runs:
                run.font.color.rgb = _visible_text_color()

    for code in code_blocks:
        paragraph = frame.add_paragraph()
        run = paragraph.add_run()
        run.text = code
        run.font.name = "Consolas"
        run.font.size = Pt(12)
        if force_visible:
            run.font.color.rgb = _visible_text_color()


def _visible_text_color():
    from pptx.dml.color import RGBColor

    return RGBColor(0x00, 0x00, 0x00)


def _get_placeholder(ppt_slide, placeholder_type):
    for shape in ppt_slide.shapes:
        if not shape.is_placeholder:
            continue
        if shape.placeholder_format.type == placeholder_type:
            return shape
    return None


def _find_title_body_layout(presentation: Presentation):
    for layout in presentation.slide_layouts:
        has_title = False
        has_body = False
        for shape in layout.shapes:
            if not shape.is_placeholder:
                continue
            if shape.placeholder_format.type == PP_PLACEHOLDER.TITLE:
                has_title = True
            if shape.placeholder_format.type == PP_PLACEHOLDER.BODY:
                has_body = True
        if has_title and has_body:
            return layout
    return None


def _clear_existing_slides(presentation: Presentation) -> None:
    """
    Remove all existing slides from a template so we can add new ones.
    """
    slide_id_list = presentation.slides._sldIdLst  # type: ignore[attr-defined]
    for slide_id in list(slide_id_list):
        r_id = slide_id.rId
        presentation.part.drop_rel(r_id)
        slide_id_list.remove(slide_id)


def _add_images(ppt_slide, slide, manifest: ConversionManifest) -> None:
    images = [el for el in slide.elements if el.type == SlideElementType.IMAGE and el.src]
    if not images:
        return

    left = Inches(9.2)
    top = Inches(1.3)
    max_width = Inches(3.5)
    max_height = Inches(4.8)
    y = top

    for element in images:
        path = _resolve_asset_path(manifest, element.src)
        if not path or not path.exists():
            slide.missing_assets.append(element.src or "")
            continue
        try:
            ppt_slide.shapes.add_picture(str(path), left, y, width=max_width)
            y += Inches(1.6)
            if y > top + max_height:
                break
        except Exception:
            slide.warnings.append(f"Failed to insert image: {element.src}")


def _add_links(ppt_slide, slide, settings: ConversionSettings) -> None:
    if not settings.preserve_hyperlinks:
        return

    links, warnings = map_links(slide)
    slide.warnings.extend(warnings)
    if not links:
        return

    textbox = ppt_slide.shapes.add_textbox(Inches(0.6), Inches(6.2), Inches(8.5), Inches(0.8))
    frame = textbox.text_frame
    frame.clear()
    first = True
    for text, href in links:
        paragraph = frame.paragraphs[0] if first else frame.add_paragraph()
        run = paragraph.add_run()
        run.text = text
        run.hyperlink.address = href
        run.font.size = Pt(12)
        first = False


def _add_full_slide_image(ppt_slide, image_path: Path, presentation: Presentation, behind: bool = False) -> None:
    if not image_path.exists():
        return
    pic = ppt_slide.shapes.add_picture(
        str(image_path),
        Inches(0),
        Inches(0),
        width=presentation.slide_width,
        height=presentation.slide_height,
    )
    if behind:
        # Move image to back
        pic.element.getparent().remove(pic.element)
        ppt_slide.shapes._spTree.insert(2, pic.element)


def _add_complex_regions(
    ppt_slide,
    slide,
    manifest: ConversionManifest,
    presentation: Presentation,
    include_code_blocks: bool,
) -> tuple[bool, bool]:
    if not manifest.html_path:
        return False, False
    output_dir = Path(manifest.html_path).parent / ".region_cache"
    try:
        result = capture_complex_regions(
            Path(manifest.html_path),
            slide.index,
            output_dir,
            include_code_blocks=include_code_blocks,
        )
    except Exception as exc:
        slide.render_warnings.append(f"Region capture failed: {exc}")
        slide.region_capture_fallback = True
        return False, True
    if result.warnings:
        slide.render_warnings.extend(result.warnings)
    if result.fallback_full_slide:
        slide.render_warnings.append("Region capture fallback to full slide.")
        slide.region_capture_fallback = True
        return False, True
    if not result.regions:
        return False, False
    slide.region_capture_used = True

    for region in result.regions:
        if (
            not region.image_path
            or not region.image_path.exists()
            or not region.bbox
            or not region.bbox_norm
        ):
            continue
        x, y, w, h = region.bbox_norm
        left = presentation.slide_width * x
        top = presentation.slide_height * y
        width = presentation.slide_width * w
        height = presentation.slide_height * h
        try:
            ppt_slide.shapes.add_picture(
                str(region.image_path),
                left,
                top,
                width=width,
                height=height,
            )
        except Exception:
            slide.warnings.append(f"Failed to insert region image: {region.reason}")

    return True, False


def _resolve_asset_path(manifest: ConversionManifest, src: str) -> Optional[Path]:
    if src.startswith(("http://", "https://", "data:")):
        return None
    if manifest.assets_root:
        candidate = Path(manifest.assets_root) / src
        if candidate.exists():
            return candidate
    if manifest.html_path:
        candidate = Path(manifest.html_path).parent / src
        if candidate.exists():
            return candidate
    return None


def _apply_fragment_handling(
    slides: list[SlideData],
    settings: ConversionSettings,
    overrides_map,
) -> list[SlideData]:
    expanded: list[SlideData] = []
    for slide in slides:
        effective_handling = settings.fragment_handling
        override = overrides_map.get(slide.id)
        if override and override.fragment_handling:
            effective_handling = override.fragment_handling

        if slide.mode.value == "screenshot":
            if effective_handling == FragmentHandling.MULTI_SLIDE:
                slide.warnings.append("Fragment expansion skipped for screenshot slide.")
            expanded.append(slide)
            continue

        if effective_handling != FragmentHandling.MULTI_SLIDE:
            expanded.append(slide)
            continue

        fragments = [el for el in slide.elements if el.is_fragment]
        base_elements = [el for el in slide.elements if not el.is_fragment]

        if not fragments:
            expanded.append(slide)
            continue

        for idx in range(len(fragments) + 1):
            clone = deepcopy(slide)
            clone.id = f"{slide.id}-frag{idx}"
            setattr(clone, "base_id", slide.id)
            clone.index = len(expanded)
            clone.elements = base_elements + fragments[:idx]
            if idx > 0:
                clone.notes = ""
                clone.warnings.append("Fragment expansion slide.")
            if clone.screenshot_path:
                clone.warnings.append("Fragment expansion reuses slide screenshot.")
            expanded.append(clone)

    return expanded
