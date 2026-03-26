from pathlib import Path
from typing import List, Optional

from bs4 import BeautifulSoup, Tag

from .models import SlideData, SlideElement, SlideElementType


def parse_reveal_html(html_path: Path) -> List[SlideData]:
    """
    Parse Reveal.js HTML and return a list of SlideData objects.
    """
    soup = _load_soup(html_path)
    slide_sections = _collect_slide_sections(soup)

    slides: List[SlideData] = []
    for index, section in enumerate(slide_sections):
        slide_id = section.get("id") or f"slide-{index + 1}"
        title = _extract_title(section) or f"Slide {index + 1}"
        elements = _extract_elements(section)

        slides.append(
            SlideData(
                id=slide_id,
                index=index,
                title=title,
                elements=elements,
                raw_html=str(section),
            )
        )

    return slides


def _load_soup(html_path: Path) -> BeautifulSoup:
    try:
        return BeautifulSoup(html_path.read_text(encoding="utf-8"), "lxml")
    except UnicodeDecodeError:
        return BeautifulSoup(html_path.read_text(encoding="latin-1"), "lxml")


def _collect_slide_sections(soup: BeautifulSoup) -> List[Tag]:
    slides_root = soup.select_one(".reveal .slides") or soup
    sections = slides_root.find_all("section", recursive=True)

    flattened: List[Tag] = []
    for section in sections:
        child_sections = section.find_all("section", recursive=False)
        if child_sections:
            for child in child_sections:
                flattened.append(child)
        else:
            flattened.append(section)

    return flattened


def _extract_title(section: Tag) -> Optional[str]:
    for tag_name in ("h1", "h2", "h3"):
        heading = section.find(tag_name)
        if heading and heading.get_text(strip=True):
            return heading.get_text(" ", strip=True)
    strong = section.find("strong")
    if strong and strong.get_text(strip=True):
        return strong.get_text(" ", strip=True)
    return None


def _extract_elements(section: Tag) -> List[SlideElement]:
    elements: List[SlideElement] = []
    order = 0

    def add_element(element: SlideElement) -> None:
        nonlocal order
        element.order = order
        elements.append(element)
        order += 1

    # Text blocks
    for node in section.find_all(["p"]):
        text = node.get_text(" ", strip=True)
        if text:
            add_element(
                SlideElement(
                    id=_element_id("text", order),
                    type=SlideElementType.TEXT,
                    text=text,
                    is_fragment=_is_fragment(node),
                    raw_html=str(node),
                )
            )

    # Bullet items
    for li in section.find_all("li"):
        text = li.get_text(" ", strip=True)
        if text:
            add_element(
                SlideElement(
                    id=_element_id("bullet", order),
                    type=SlideElementType.BULLET,
                    text=text,
                    is_fragment=_is_fragment(li),
                    raw_html=str(li),
                )
            )

    # Images
    for img in section.find_all("img"):
        src = img.get("src")
        if src:
            add_element(
                SlideElement(
                    id=_element_id("image", order),
                    type=SlideElementType.IMAGE,
                    src=src,
                    text=img.get("alt", ""),
                    is_fragment=_is_fragment(img),
                    raw_html=str(img),
                )
            )

    # Links
    for link in section.find_all("a"):
        href = link.get("href")
        text = link.get_text(" ", strip=True)
        if href:
            add_element(
                SlideElement(
                    id=_element_id("link", order),
                    type=SlideElementType.LINK,
                    href=href,
                    text=text,
                    is_fragment=_is_fragment(link),
                    raw_html=str(link),
                )
            )

    # Code blocks
    for pre in section.find_all("pre"):
        code = pre.find("code")
        content = code.get_text("\n", strip=True) if code else pre.get_text("\n", strip=True)
        if content:
            add_element(
                SlideElement(
                    id=_element_id("code", order),
                    type=SlideElementType.CODE,
                    text=content,
                    is_fragment=_is_fragment(pre),
                    raw_html=str(pre),
                )
            )

    # Iframes
    for iframe in section.find_all("iframe"):
        src = iframe.get("src")
        add_element(
            SlideElement(
                id=_element_id("iframe", order),
                type=SlideElementType.IFRAME,
                src=src,
                is_fragment=_is_fragment(iframe),
                raw_html=str(iframe),
            )
        )

    # SVG and complex embeds
    for svg in section.find_all("svg"):
        add_element(
            SlideElement(
                id=_element_id("svg", order),
                type=SlideElementType.SVG,
                raw_html=str(svg),
                is_fragment=_is_fragment(svg),
            )
        )

    for tag_name in ("canvas", "video", "object", "embed"):
        for node in section.find_all(tag_name):
            add_element(
                SlideElement(
                    id=_element_id("html", order),
                    type=SlideElementType.HTML,
                    src=node.get("src"),
                    raw_html=str(node),
                    is_fragment=_is_fragment(node),
                )
            )

    return elements


def _is_fragment(node: Tag) -> bool:
    classes = node.get("class", [])
    if "fragment" in classes:
        return True
    for parent in node.parents:
        if isinstance(parent, Tag) and "fragment" in (parent.get("class") or []):
            return True
    return False


def _element_id(prefix: str, order: int) -> str:
    return f"{prefix}-{order}"
