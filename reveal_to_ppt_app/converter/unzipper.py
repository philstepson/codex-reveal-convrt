from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set, Tuple
import zipfile

from bs4 import BeautifulSoup


@dataclass
class UnzipResult:
    root_dir: Path
    html_path: Optional[Path]
    assets_dir: Optional[Path]
    html_candidates: List[Path]
    assets: List[Path]
    referenced_assets: List[Path]
    missing_assets: List[Path]
    warnings: list[str]


def unzip_bundle(zip_path: Path, work_dir: Path) -> UnzipResult:
    """
    Extract a Reveal.js ZIP bundle and locate the main HTML file.
    """
    warnings: list[str] = []
    work_dir.mkdir(parents=True, exist_ok=True)

    if not zip_path.exists():
        raise FileNotFoundError(f"ZIP not found: {zip_path}")

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(work_dir)

    html_candidates = _find_html_candidates(work_dir)
    html_path = _pick_main_html(html_candidates)

    assets = _inventory_assets(work_dir)
    referenced_assets, missing_assets = _scan_html_assets(html_candidates)

    if not html_candidates:
        warnings.append("No HTML files found in the ZIP bundle.")
    if missing_assets:
        warnings.append(f"Missing assets detected: {len(missing_assets)}")

    assets_dir = _guess_assets_dir(work_dir)

    return UnzipResult(
        root_dir=work_dir,
        html_path=html_path,
        assets_dir=assets_dir,
        html_candidates=html_candidates,
        assets=assets,
        referenced_assets=referenced_assets,
        missing_assets=missing_assets,
        warnings=warnings,
    )


def _find_html_candidates(root_dir: Path) -> List[Path]:
    html_files = list(root_dir.rglob("*.html")) + list(root_dir.rglob("*.htm"))
    filtered = []
    for path in html_files:
        if "__MACOSX" in path.parts:
            continue
        if path.name.startswith("._"):
            continue
        filtered.append(path)
    return sorted(set(filtered))


def _pick_main_html(candidates: List[Path]) -> Optional[Path]:
    if not candidates:
        return None
    for candidate in candidates:
        if candidate.name.lower() == "index.html":
            return candidate
    # Prefer files that look like Reveal decks
    best_score = -1
    best_path = candidates[0]
    for candidate in candidates:
        try:
            text = candidate.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        score = 0
        if "reveal" in text.lower():
            score += 2
        if "<section" in text.lower():
            score += 1
        if score > best_score:
            best_score = score
            best_path = candidate
    return best_path


def _inventory_assets(root_dir: Path) -> List[Path]:
    assets: List[Path] = []
    for path in root_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() not in {".html", ".htm"}:
            assets.append(path)
    return sorted(assets)


def _scan_html_assets(html_files: List[Path]) -> Tuple[List[Path], List[Path]]:
    referenced: Set[Path] = set()
    missing: Set[Path] = set()
    for html_file in html_files:
        try:
            soup = BeautifulSoup(html_file.read_text(encoding="utf-8"), "lxml")
        except UnicodeDecodeError:
            soup = BeautifulSoup(html_file.read_text(encoding="latin-1"), "lxml")

        for tag, attr in (("img", "src"), ("script", "src"), ("link", "href")):
            for node in soup.find_all(tag):
                ref = node.get(attr)
                if not ref:
                    continue
                if _is_external_ref(ref):
                    continue
                ref_path = (html_file.parent / ref).resolve()
                referenced.add(ref_path)
                if not ref_path.exists():
                    missing.add(ref_path)

        for node in soup.find_all("source"):
            ref = node.get("src")
            if not ref or _is_external_ref(ref):
                continue
            ref_path = (html_file.parent / ref).resolve()
            referenced.add(ref_path)
            if not ref_path.exists():
                missing.add(ref_path)

    return sorted(referenced), sorted(missing)


def _guess_assets_dir(root_dir: Path) -> Optional[Path]:
    for candidate in ("assets", "img", "images", "media"):
        path = root_dir / candidate
        if path.exists() and path.is_dir():
            return path
    return None


def _is_external_ref(ref: str) -> bool:
    lowered = ref.lower()
    return lowered.startswith(("http://", "https://", "data:", "mailto:", "//"))
