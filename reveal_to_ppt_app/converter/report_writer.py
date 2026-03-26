from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .config import ConversionMode
from .models import ConversionManifest, SlideElementType


def write_report(
    manifest: ConversionManifest,
    output_path: Path,
    manifest_json_path: Optional[Path] = None,
) -> None:
    """
    Write a conversion report to Markdown and optionally manifest.json.
    """
    report = _build_report(manifest)
    markdown = _render_markdown(report)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown)

    if manifest_json_path:
        manifest_json_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_json_path.write_text(json.dumps(report, indent=2))


def _build_report(manifest: ConversionManifest) -> Dict:
    mode_counts = {mode.value: 0 for mode in ConversionMode}
    missing_assets: List[str] = []
    unmatched_notes: List[str] = []
    iframe_slides: List[str] = []
    region_capture_slides: List[str] = []
    fallback_slides: List[str] = []
    fallback_decisions: List[str] = []
    link_results: Dict[str, int] = {"external_links": 0, "skipped_links": 0}

    for slide in manifest.slides:
        mode_counts[slide.mode.value] += 1
        missing_assets.extend(slide.missing_assets)
        if any(el.type == SlideElementType.IFRAME for el in slide.elements):
            iframe_slides.append(slide.id)
        if slide.render_warnings:
            fallback_decisions.append(f"{slide.id}: {'; '.join(slide.render_warnings)}")
        if slide.region_capture_used:
            region_capture_slides.append(slide.id)
        if slide.region_capture_fallback:
            fallback_slides.append(slide.id)

        for el in slide.elements:
            if el.type == SlideElementType.LINK:
                href = el.href or ""
                if href.startswith(("http://", "https://")):
                    link_results["external_links"] += 1
                else:
                    link_results["skipped_links"] += 1

    for note in manifest.notes:
        if note.slide_id is None:
            unmatched_notes.append(note.title)

    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "slide_counts": mode_counts,
        "missing_assets": sorted(set(missing_assets)),
        "unmatched_notes": unmatched_notes,
        "iframe_slides": iframe_slides,
        "region_capture_slides": region_capture_slides,
        "fallback_slides": fallback_slides,
        "fallback_decisions": fallback_decisions,
        "hyperlinks": link_results,
        "warnings": manifest.warnings,
    }
    return report


def _render_markdown(report: Dict) -> str:
    lines = [
        "# Conversion Report",
        "",
        f"Generated: {report['generated_at']}",
        "",
        "## Slide Counts",
    ]
    for mode, count in report["slide_counts"].items():
        lines.append(f"- {mode}: {count}")

    lines.append("")
    lines.append("## Missing Assets")
    if report["missing_assets"]:
        lines.extend([f"- {item}" for item in report["missing_assets"]])
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Unmatched Notes")
    if report["unmatched_notes"]:
        lines.extend([f"- {item}" for item in report["unmatched_notes"]])
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Iframe Slides")
    if report["iframe_slides"]:
        lines.extend([f"- {item}" for item in report["iframe_slides"]])
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Fallback Decisions")
    if report["fallback_decisions"]:
        lines.extend([f"- {item}" for item in report["fallback_decisions"]])
    else:
        lines.append("- None")

    lines.append("")
    lines.append("## Region Capture")
    if report["region_capture_slides"]:
        lines.extend([f"- region_capture_slide: {item}" for item in report["region_capture_slides"]])
    else:
        lines.append("- region_capture_slides: None")
    if report["fallback_slides"]:
        lines.extend([f"- fallback_slide: {item}" for item in report["fallback_slides"]])
    else:
        lines.append("- fallback_slides: None")

    lines.append("")
    lines.append("## Hyperlink Preservation")
    lines.append(f"- external_links: {report['hyperlinks']['external_links']}")
    lines.append(f"- skipped_links: {report['hyperlinks']['skipped_links']}")

    if report["warnings"]:
        lines.append("")
        lines.append("## Warnings")
        lines.extend([f"- {item}" for item in report["warnings"]])

    lines.append("")
    return "\n".join(lines)
