# AGENTS.md

## Project Overview
This project is a Streamlit-based application that converts Reveal.js HTML presentations into editable PowerPoint (.pptx) files.

The application must follow a **hybrid conversion strategy**:
- Preserve editable text, titles, and simple images
- Convert complex regions (iframes, charts, heavy CSS, SVG) into images
- Maintain overall slide fidelity while optimizing for future editing

## Core Requirements
- Input: ZIP bundle containing Reveal.js HTML + assets
- Input: Markdown file for speaker notes
- Optional Input: Branded PowerPoint template (.pptx)
- Output:
  - PowerPoint presentation (.pptx)
  - Conversion report (.md or .json)

## Key Functional Behavior
- Each `<section>` in Reveal.js = one slide (flatten vertical slides)
- Titles extracted from headings (`h1`, `h2`, `h3`)
- Speaker notes mapped via Markdown headings matching slide titles
- Hyperlinks must be preserved where possible
- Iframes must be rendered as screenshots
- Code blocks: user-selectable (editable text or screenshot)
- Fragments: user-selectable per run (expand or multi-slide)

## Conversion Modes
Each slide must be classified as:
- editable
- hybrid
- screenshot

Hybrid mode must:
- preserve title and text as editable
- render only complex regions as images

## UI Requirements (Streamlit)
The app must include:

1. Upload Page
   - ZIP upload (Reveal + assets)
   - Markdown notes upload
   - Optional PPT template upload

2. Analysis Page
   - Slide count
   - Detection of fragments, iframes, code blocks
   - Missing assets warnings
   - Notes matching status

3. Options Page
   - Fragment handling (expand vs multi-slide)
   - Code block handling (text vs image)
   - Fallback strategy (hybrid preferred)
   - Aspect ratio (default 16:9)

4. Review Page
   - Slide preview thumbnails
   - Per-slide override controls:
     - mode (editable/hybrid/screenshot/skip)
     - fragment behavior
     - code handling
     - notes mapping

5. Export Page
   - Generate PPTX
   - Generate conversion report

## Technology Stack
- Python 3.10+
- Streamlit
- BeautifulSoup (HTML parsing)
- Playwright (browser rendering)
- python-pptx (PPT generation)
- Markdown parser (mistune or markdown-it-py)
- rapidfuzz (title matching)
- Pillow (image processing)

## Development Guidelines
- Modular architecture (parser, renderer, ppt builder, etc.)
- Avoid monolithic scripts
- Use clear data models for slide representation
- Separate analysis phase from conversion phase

## Critical Rules
- DO NOT attempt to fully replicate CSS layouts in PowerPoint
- ALWAYS fallback to image rendering for complex content
- PRIORITIZE editability over pixel perfection where reasonable
- ENSURE no broken images or missing assets in output
- ALL slides must produce a valid output (no silent failures)

## Testing Guidelines
- Test with:
  - simple Reveal deck
  - deck with fragments
  - deck with iframes
  - deck with code blocks
- Verify:
  - PPT opens without errors
  - text is editable where expected
  - images render correctly
  - notes map correctly

## Definition of Done
- User can upload ZIP + notes and export PPT successfully
- Slides are correctly parsed and classified
- Hybrid rendering works for mixed-content slides
- Notes are correctly attached to slides
- Conversion report is generated
