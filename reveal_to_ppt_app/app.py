from pathlib import Path
import tempfile

import streamlit as st

from converter.classifier import classify_slides
from converter.config import (
    AspectRatio,
    CodeBlockHandling,
    ConversionMode,
    FallbackMode,
    FragmentHandling,
)
from converter.manifest import build_manifest
from converter.models import AppState, ConversionSettings, SlideOverride
from converter.notes_parser import parse_notes_markdown
from converter.notes_writer import attach_notes
from converter.renderer import render_deck
from converter.reveal_parser import parse_reveal_html
from converter.unzipper import unzip_bundle
from converter.ppt_builder import build_pptx
from converter.report_writer import write_report


st.set_page_config(page_title="Reveal to PPTX", layout="wide")


def _init_state() -> None:
    if "app_state" not in st.session_state:
        st.session_state.app_state = AppState()
    if "playwright_available" not in st.session_state:
        st.session_state.playwright_available = _check_playwright()


def _check_playwright() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            browser.close()
        return True
    except Exception:
        return False


_init_state()
state: AppState = st.session_state.app_state


st.title("Reveal.js → PowerPoint (Hybrid Converter)")

pages = ["Upload", "Analyze", "Options", "Review", "Export"]
page = st.sidebar.radio("Navigation", pages)


if page == "Upload":
    st.header("Upload")
    st.file_uploader("Reveal.js ZIP bundle", type=["zip"], key="zip_file")
    st.file_uploader("Speaker notes (Markdown)", type=["md", "markdown"], key="notes_file")
    st.file_uploader("PPTX template (optional)", type=["pptx"], key="template_file")
    st.info("Upload files to begin analysis.")

elif page == "Analyze":
    st.header("Analyze")
    st.write("Slide count, fragments, iframes, and code blocks will appear here.")

    if st.button("Run Analysis"):
        zip_file = st.session_state.get("zip_file")
        notes_file = st.session_state.get("notes_file")

        if zip_file is None:
            st.error("Please upload a Reveal.js ZIP bundle.")
        else:
            try:
                with st.spinner("Unpacking ZIP and parsing slides..."):
                    work_dir = Path(tempfile.mkdtemp(prefix="reveal_unpack_"))
                    zip_path = work_dir / "bundle.zip"
                    zip_path.write_bytes(zip_file.getbuffer())

                    unzip_result = unzip_bundle(zip_path, work_dir)
                    if unzip_result.html_path is None:
                        st.error("No HTML entry file found.")
                    else:
                        slides = parse_reveal_html(unzip_result.html_path)
                        notes = []
                        if notes_file is not None:
                            notes_path = work_dir / "notes.md"
                            notes_path.write_bytes(notes_file.getbuffer())
                            notes = parse_notes_markdown(notes_path)

                        classify_slides(slides)
                        manifest = build_manifest(slides, notes)
                        manifest.html_path = str(unzip_result.html_path)
                        manifest.assets_root = (
                            str(unzip_result.assets_dir) if unzip_result.assets_dir else None
                        )
                        manifest.warnings.extend(unzip_result.warnings)
                        if unzip_result.missing_assets:
                            manifest.warnings.append(
                                f"Missing assets detected: {len(unzip_result.missing_assets)}"
                            )

                        attach_notes(manifest)
                        state.manifest = manifest
            except Exception as exc:
                st.error(f"Analysis failed: {exc}")

    if state.manifest.slides:
        st.subheader("Summary Metrics")
        st.dataframe(state.analysis_summary(), use_container_width=True)

        st.subheader("Slides Manifest")
        table = [
            {
                "index": slide.index,
                "id": slide.id,
                "title": slide.title,
                "mode": _format_slide_mode(slide),
                "elements": len(slide.elements),
                "fragments": sum(1 for el in slide.elements if el.is_fragment),
                "warnings": "; ".join(slide.warnings),
            }
            for slide in state.manifest.slides
        ]
        st.dataframe(table, use_container_width=True)

        matched_notes = sum(1 for note in state.manifest.notes if note.slide_id)
        if state.manifest.notes:
            st.info(
                f"Notes matched: {matched_notes} / {len(state.manifest.notes)}. "
                "Ensure slide titles and note headings match for full coverage."
            )

        if state.manifest.warnings:
            st.warning("Warnings:\n" + "\n".join(state.manifest.warnings))
    else:
        st.info("Run analysis to see results.")

elif page == "Options":
    st.header("Options")
    st.subheader("Global Conversion Settings")

    settings = ConversionSettings(
        fragment_handling=st.selectbox(
            "Fragment handling",
            list(FragmentHandling),
            format_func=lambda item: item.value,
            index=0,
        ),
        code_block_handling=st.selectbox(
            "Code block handling",
            list(CodeBlockHandling),
            format_func=lambda item: item.value,
            index=0,
        ),
        fallback_mode=st.selectbox(
            "Fallback strategy",
            list(FallbackMode),
            format_func=lambda item: item.value,
            index=0,
        ),
        aspect_ratio=st.selectbox(
            "Aspect ratio",
            list(AspectRatio),
            format_func=lambda item: item.value,
            index=0,
        ),
    )
    preserve_links = st.toggle("Preserve hyperlinks", value=True)
    settings.preserve_hyperlinks = preserve_links
    enable_region_capture = st.toggle(
        "Enable region capture (hybrid)", value=st.session_state.playwright_available
    )
    if not st.session_state.playwright_available:
        st.caption("Playwright is not available; enable it by running `playwright install`.")
    settings.enable_region_capture = enable_region_capture
    state.settings = settings
    st.success("Settings captured for this session.")

elif page == "Review":
    st.header("Review")
    st.write("Per-slide preview and overrides.")

    if not state.manifest.slides:
        st.info("Run analysis first to see slides.")
    else:
        if not st.session_state.playwright_available:
            st.warning("Playwright is not available. Run `playwright install` to enable previews.")

        if st.button("Generate Previews", disabled=not st.session_state.playwright_available):
            if not state.manifest.html_path:
                st.error("No HTML path found; run analysis first.")
            else:
                try:
                    with st.spinner("Rendering slide previews..."):
                        render_dir = Path(tempfile.mkdtemp(prefix="reveal_previews_"))
                        deck = render_deck(Path(state.manifest.html_path), render_dir)
                        for slide, render in zip(state.manifest.slides, deck.slides):
                            slide.thumbnail_path = (
                                str(render.thumbnail_path) if render.thumbnail_path else None
                            )
                            slide.screenshot_path = (
                                str(render.screenshot_path) if render.screenshot_path else None
                            )
                            slide.render_warnings.extend(render.warnings)
                        state.manifest.warnings.extend(deck.warnings)
                except Exception as exc:
                    st.error(f"Preview rendering failed: {exc}")

        note_titles = [note.title for note in state.manifest.notes]
        overrides_by_id = {override.slide_id: override for override in state.manifest.overrides}

        for slide in state.manifest.slides:
            override = overrides_by_id.get(slide.id)

            with st.container(border=True):
                cols = st.columns([1, 2, 2, 2, 2, 2])
                with cols[0]:
                    st.write(f"#{slide.index + 1}")
                    st.caption(slide.id)
                    if slide.thumbnail_path and Path(slide.thumbnail_path).exists():
                        st.image(slide.thumbnail_path, use_column_width=True)
                    else:
                        st.write("Preview TBD")
                with cols[1]:
                    st.write(slide.title)
                    st.caption(f"Mode: {_format_slide_mode(slide)}")
                with cols[2]:
                    mode_override = st.selectbox(
                        "Mode override",
                        [None] + list(ConversionMode),
                        format_func=lambda item: "" if item is None else item.value,
                        index=0,
                        key=f"mode_override_{slide.id}",
                    )
                with cols[3]:
                    fragment_override = st.selectbox(
                        "Fragment override",
                        [None] + list(FragmentHandling),
                        format_func=lambda item: "" if item is None else item.value,
                        index=0,
                        key=f"fragment_override_{slide.id}",
                    )
                with cols[4]:
                    code_override = st.selectbox(
                        "Code override",
                        [None] + list(CodeBlockHandling),
                        format_func=lambda item: "" if item is None else item.value,
                        index=0,
                        key=f"code_override_{slide.id}",
                    )
                with cols[5]:
                    note_override = st.selectbox(
                        "Notes remap",
                        [None] + note_titles,
                        format_func=lambda item: "" if item is None else item,
                        index=0,
                        key=f"notes_override_{slide.id}",
                    )
            if slide.render_warnings:
                st.caption("Render warnings: " + "; ".join(slide.render_warnings))

            # Persist overrides into manifest
            override = overrides_by_id.get(slide.id)
            if override is None:
                override = SlideOverride(slide_id=slide.id)
                state.manifest.overrides.append(override)

            override.mode = mode_override
            override.fragment_handling = fragment_override
            override.code_block_handling = code_override
            override.notes_title = note_override

        if state.manifest.warnings:
            st.warning("Warnings:\n" + "\n".join(state.manifest.warnings))

elif page == "Export":
    st.header("Export")
    st.write("Generate PPTX and conversion report.")
    if not st.session_state.playwright_available:
        st.info("Playwright is unavailable; region capture will be disabled during export.")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Generate PPTX"):
            if not state.manifest.slides:
                st.error("Run analysis first.")
            else:
                try:
                    with st.spinner("Building PPTX..."):
                        out_dir = Path(tempfile.mkdtemp(prefix="reveal_export_"))
                        output_path = out_dir / "converted_presentation.pptx"

                        if not st.session_state.playwright_available:
                            state.settings.enable_region_capture = False

                        # Apply per-slide overrides before rendering/export
                        if state.manifest.overrides:
                            note_lookup = {note.title: note for note in state.manifest.notes}
                            for override in state.manifest.overrides:
                                slide = next(
                                    (s for s in state.manifest.slides if s.id == override.slide_id),
                                    None,
                                )
                                if not slide:
                                    continue
                                if override.mode:
                                    slide.mode = override.mode
                                if override.notes_title:
                                    note = note_lookup.get(override.notes_title)
                                    if note:
                                        slide.notes = note.body
                                    else:
                                        slide.warnings.append(
                                            f"Notes override not found: {override.notes_title}"
                                        )

                        if any(
                            slide.mode.value in {"screenshot", "hybrid"}
                            and not slide.screenshot_path
                            for slide in state.manifest.slides
                        ):
                            render_dir = Path(tempfile.mkdtemp(prefix="reveal_export_renders_"))
                            deck = render_deck(Path(state.manifest.html_path), render_dir)
                            for slide, render in zip(state.manifest.slides, deck.slides):
                                slide.screenshot_path = (
                                    str(render.screenshot_path) if render.screenshot_path else None
                                )
                                slide.thumbnail_path = (
                                    str(render.thumbnail_path) if render.thumbnail_path else None
                                )
                                slide.render_warnings.extend(render.warnings)
                            state.manifest.warnings.extend(deck.warnings)

                        template_file = st.session_state.get("template_file")
                        template_path = None
                        if template_file is not None:
                            template_path = out_dir / "template.pptx"
                            template_path.write_bytes(template_file.getbuffer())

                        build_pptx(state.manifest, output_path, state.settings, template_path)
                        st.session_state.pptx_bytes = output_path.read_bytes()
                        st.success("PPTX generated.")
                except Exception as exc:
                    st.error(f"PPTX export failed: {exc}")
    with col2:
        if st.button("Generate Report"):
            if not state.manifest.slides:
                st.error("Run analysis first.")
            else:
                try:
                    with st.spinner("Building report..."):
                        out_dir = Path(tempfile.mkdtemp(prefix="reveal_report_"))
                        report_path = out_dir / "conversion_report.md"
                        manifest_path = out_dir / "manifest.json"
                        write_report(state.manifest, report_path, manifest_path)
                        st.session_state.report_md = report_path.read_text()
                        st.session_state.manifest_json = manifest_path.read_text()
                        st.success("Report generated.")
                except Exception as exc:
                    st.error(f"Report generation failed: {exc}")
    if st.session_state.get("pptx_bytes"):
        st.download_button(
            "Download PPTX",
            data=st.session_state.pptx_bytes,
            file_name="converted_presentation.pptx",
            mime="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
    if st.session_state.get("report_md"):
        st.download_button(
            "Download Report (Markdown)",
            data=st.session_state.report_md,
            file_name="conversion_report.md",
            mime="text/markdown",
        )
    if st.session_state.get("manifest_json"):
        st.download_button(
            "Download Manifest (JSON)",
            data=st.session_state.manifest_json,
            file_name="manifest.json",
            mime="application/json",
        )
    st.info("Export pipeline is partial; report export is available.")


def _format_slide_mode(slide) -> str:
    if slide.mode.value == "hybrid":
        if slide.region_capture_used:
            return "hybrid (regions)"
        if slide.region_capture_fallback:
            return "hybrid (fallback)"
    return slide.mode.value
