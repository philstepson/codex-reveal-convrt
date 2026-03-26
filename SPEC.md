# SPEC.md

## Objective
Build a reusable Streamlit application that converts Reveal.js presentations into editable PowerPoint decks using a hybrid conversion model.

---

## Inputs

### Required
- ZIP file containing:
  - HTML (Reveal.js)
  - CSS
  - JS
  - images/assets

### Optional
- Markdown speaker notes file
- PowerPoint template (.pptx)

---

## Outputs

- converted_presentation.pptx
- conversion_report.md
- optional manifest.json

---

## Core Modules

### 1. Unzipper
- Extract ZIP into working directory
- Identify main HTML file
- Validate asset paths

---

### 2. Reveal Parser
- Parse HTML with BeautifulSoup
- Extract slides from `<section>` tags
- Flatten vertical slides
- Extract:
  - titles
  - text blocks
  - bullet lists
  - images
  - links
  - fragments
  - code blocks
  - iframes

---

### 3. Notes Parser
- Parse Markdown
- Extract headings and associated text
- Normalize titles
- Map notes to slides via fuzzy matching

---

### 4. Slide Classifier
Assign each slide a mode:
- editable
- hybrid
- screenshot

Heuristics:
- iframe → hybrid/screenshot
- SVG-heavy → hybrid
- simple text → editable

---

### 5. Renderer (Playwright)
- Load Reveal HTML
- Navigate slides programmatically
- Capture:
  - full slide screenshots
  - region screenshots (for hybrid mode)

---

### 6. Region Detection
- Identify complex DOM regions
- Compute bounding boxes
- Extract region images

Fallback:
- if region detection fails → full slide screenshot

---

### 7. PPT Builder
Use python-pptx:

Editable:
- title → title placeholder
- text → text boxes
- images → inserted pictures

Hybrid:
- title/text editable
- complex regions → images

Screenshot:
- full slide image

Also:
- apply template if provided
- map coordinates from browser → PPT

---

### 8. Link Mapper
- Convert `<a>` tags to PPT hyperlinks
- Preserve external links

---

### 9. Notes Writer
- Insert notes into PPT notes section

---

### 10. Manifest Builder
- Build internal representation of slides
- Track:
  - classification
  - notes mapping
  - warnings

---

### 11. Report Generator
Generate:
- slides editable/hybrid/screenshot
- missing assets
- unmatched notes
- iframe usage
- fallback decisions

---

## UI Flow (Streamlit)

### Page 1: Upload
- File upload widgets
- Show detected files

---

### Page 2: Analyze
- Metrics:
  - slide count
  - fragments
  - iframes
  - code blocks
- Display slide table

---

### Page 3: Options
- Fragment handling
- Code handling
- Fallback mode
- Aspect ratio

---

### Page 4: Review
- Slide preview
- Override controls

---

### Page 5: Export
- Generate PPTX
- Download outputs

---

## Data Model Example

```python
Slide:
    id: str
    title: str
    text_blocks: list[str]
    bullets: list[str]
    images: list[str]
    links: list[str]
    iframes: list[str]
    fragments: list
    code_blocks: list[str]
    mode: str
    notes: str
