# Reveal to PPTX (Hybrid Converter)

Streamlit app that converts Reveal.js HTML presentations into editable PowerPoint decks using a hybrid conversion strategy.

## Setup

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install
```

## Run

```bash
streamlit run app.py
```

## Supported Inputs
- Reveal.js ZIP bundle with HTML + assets
- Optional Markdown notes file
- Optional PowerPoint template (`.pptx`)

## Known Limitations
- Layout is approximate; not a pixel-perfect reproduction.
- Hybrid mode uses full-slide screenshots as a background when available.
- Hyperlinks are preserved only for external URLs and are placed in a dedicated links box.
- Region-level capture is conservative and may fall back to full-slide images.

## Notes
- The input pipeline (`converter/unzipper.py`, `converter/reveal_parser.py`) can be run independently for testing.
- Report export is available; PPTX export is functional but layout is basic.
