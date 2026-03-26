# PLAYBOOK.md

## Purpose
This file defines the **standard Codex workflow** for developing and extending the Reveal.js → PowerPoint Streamlit application.

Use this playbook to:
- guide Codex sessions
- maintain consistent development sequencing
- avoid scope creep and brittle implementations
- ensure each iteration remains runnable and testable

---

## Project Status Model

Each session should begin by stating the current status:

- Analysis → Review → Export pipeline status
- PPT export status
- Report status
- Known gaps

Example:

- Analysis → Review → Export works end-to-end
- PPTX export functional (basic layout)
- Report generation functional
- Gaps:
  - fragment handling
  - code block modes
  - region capture

---

## Current Status

_Codex should update this block at the end of each session._
_Last updated: 2026-03-26_

- Analysis → Review → Export works end-to-end
- PPTX export functional (basic layout)
- Report generation functional
- Region capture functional with fallback to full-slide
- Gaps:
  - layout fidelity improvements
  - inline hyperlink placement
  - template/master layout usage

---

## Development Phases

### Phase v1 — Foundation (Complete)
- Project scaffolding
- Reveal parsing
- Notes parsing
- Slide classification
- Streamlit UI (Upload → Analyze → Options → Review → Export)
- Basic PPT generation
- Report generation

---

### Phase v1.1 — Semantic Enhancements
**Priority: HIGH (Complete)**

Implement:

- Fragment handling
  - expand_final
  - multi_slide

- Code block handling
  - editable_text
  - screenshot

- Settings:
  - global defaults
  - per-slide overrides

- Report updates:
  - fragment decisions
  - code handling decisions

---

### Phase v1.2 — Hybrid Rendering Improvements
**Priority: HIGH (Complete)**

Implement:

- Region capture via Playwright
- DOM bounding box extraction
- Partial slide image insertion
- Fallback to full-slide screenshot when uncertain

---

### Phase v1.3 — Usability & Fidelity
**Priority: MEDIUM (Active)**

- Hyperlink overlays on image slides
- Template integration improvements
- Notes diagnostics
- Asset validation improvements
- UI polish

---

### Phase v2 — Advanced Features
**Priority: LOW**

- Batch conversion
- Saved profiles
- Theme/style presets
- Enhanced layout reconstruction

---

## Codex Prompting Strategy

### Rule 1 — Always anchor to AGENTS.md and SPEC.md
Start prompts with:

"Read AGENTS.md and SPEC.md and follow them as the source of truth."

---

### Rule 2 — Constrain scope tightly
Always specify:

- exact priority
- what NOT to implement yet
- definition of done

---

### Rule 3 — Keep the app runnable
Every session must:
- preserve working pipeline
- avoid breaking UI flow
- avoid partial integration

---

### Rule 4 — Favor robustness over perfection
- avoid brittle DOM assumptions
- use fallback strategies
- document approximations

---

### Rule 5 — Prefer incremental improvements
- do not attempt multiple major subsystems in one prompt
- complete one feature fully before moving on

---

## Standard Prompt Templates

---

### Template: Feature Implementation
