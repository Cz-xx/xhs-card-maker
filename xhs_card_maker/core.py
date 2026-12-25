"""Core card rendering for xhs-card-maker.

Turns Markdown / plain text into 1080x1440 PNG text cards (the 3:4 ratio
used by Xiaohongshu / RedNote), with automatic CJK-aware line wrapping,
pagination and several colour themes. Pillow only.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

CARD_W, CARD_H = 1080, 1440

THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "cream": {"bg": (250, 243, 231), "card": (255, 252, 245),
              "text": (62, 50, 38), "muted": (150, 132, 110), "accent": (214, 120, 64)},
    "mint": {"bg": (226, 243, 234), "card": (250, 255, 252),
             "text": (35, 66, 54), "muted": (110, 150, 132), "accent": (46, 160, 113)},
    "pink": {"bg": (253, 232, 238), "card": (255, 250, 251),
             "text": (88, 44, 58), "muted": (180, 130, 145), "accent": (232, 92, 130)},
    "sky": {"bg": (227, 238, 250), "card": (251, 253, 255),
            "text": (38, 56, 84), "muted": (120, 142, 170), "accent": (66, 124, 214)},
    "lemon": {"bg": (252, 246, 214), "card": (255, 253, 240),
              "text": (84, 70, 28), "muted": (168, 150, 92), "accent": (224, 168, 32)},
    "dark": {"bg": (32, 34, 40), "card": (44, 47, 56),
             "text": (238, 240, 244), "muted": (160, 166, 178), "accent": (255, 176, 92)},
}

_FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/PingFang.ttc",
    "C:/Windows/Fonts/msyhbd.ttc",
    "C:/Windows/Fonts/msyh.ttc",
]


def find_font(size: int, font_path: str | None = None) -> ImageFont.ImageFont:
    """Load a CJK-capable TrueType font, falling back to Pillow's default."""
    for path in ([font_path] if font_path else []) + _FONT_CANDIDATES:
        if path and os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


@dataclass
class Section:
    heading: str = ""
    blocks: list[str] = field(default_factory=list)


@dataclass
class Document:
    title: str = ""
    subtitle: str = ""
    sections: list[Section] = field(default_factory=list)


def parse_markdown(text: str) -> Document:
    """Parse a small Markdown subset into a Document.

    ``# Title`` -> cover title, the first plain line after it -> subtitle,
    ``## Heading`` starts a new card, ``- item`` / ``1. item`` become bullet
    lines, ``---`` starts a new card, other lines are paragraphs.
    Plain text without any markup also works (first line = title).
    """
    doc = Document()
    current: Section | None = None
    lines = [ln.rstrip() for ln in text.splitlines()]
    if not any(ln.lstrip().startswith("#") for ln in lines):
        non_empty = [ln.strip() for ln in lines if ln.strip()]
        if non_empty:
            doc.title = non_empty[0]
            body = "\n".join(non_empty[1:])
            if body:
                doc.sections.append(Section(blocks=[body]))
        return doc

    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# ") or line == "#":
            doc.title = line[1:].strip()
        elif line.startswith("## "):
            current = Section(heading=line[3:].strip())
            doc.sections.append(current)
        elif line.startswith("### "):
            if current is None:
                current = Section()
                doc.sections.append(current)
            current.blocks.append(line[4:].strip())
        elif line in ("---", "***", "___"):
            current = Section()
            doc.sections.append(current)
        elif re.match(r"^[-*+]\s+", line):
            if current is None:
                current = Section()
                doc.sections.append(current)
            current.blocks.append("• " + re.sub(r"^[-*+]\s+", "", line))
        elif re.match(r"^\d+[.、)]\s*", line):
            if current is None:
                current = Section()
                doc.sections.append(current)
            current.blocks.append(line)
        elif line.startswith("> "):
            if current is None:
                current = Section()
                doc.sections.append(current)
            current.blocks.append(line[2:].strip())
        else:
            if current is None and doc.title and not doc.subtitle:
                doc.subtitle = line
            else:
                if current is None:
                    current = Section()
                    doc.sections.append(current)
                if current.blocks and not current.blocks[-1].startswith("• "):
                    current.blocks[-1] += line
                else:
                    current.blocks.append(line)
    doc.sections = [s for s in doc.sections if s.heading or s.blocks]
    if not doc.title and doc.sections and doc.sections[0].heading:
        doc.title = doc.sections[0].heading
    return doc


def _is_cjk(ch: str) -> bool:
    return ("一" <= ch <= "鿿" or "぀" <= ch <= "ヿ"
            or "가" <= ch <= "힯" or ch in "，。！？、；：…—·「」『』（）【】《》")


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int,
              draw: ImageDraw.ImageDraw) -> list[str]:
    """Wrap *text* to *max_width* px. Breaks between CJK chars and at
    spaces, keeps Latin words whole where possible."""
    lines: list[str] = []
    for paragraph in text.split("\n"):
        if not paragraph:
            lines.append("")
            continue
        tokens: list[str] = []
        buf = ""
        for ch in paragraph:
            if _is_cjk(ch):
                if buf:
                    tokens.append(buf)
                    buf = ""
                tokens.append(ch)
            else:
                buf += ch
                if ch == " ":
                    tokens.append(buf)
                    buf = ""
        if buf:
            tokens.append(buf)

        current = ""
        for token in tokens:
            candidate = current + token
            if current and draw.textlength(candidate, font=font) > max_width:
                lines.append(current.rstrip())
                while draw.textlength(token, font=font) > max_width and len(token) > 1:
                    cut = len(token) - 1
                    while cut > 1 and draw.textlength(token[:cut], font=font) > max_width:
                        cut -= 1
                    lines.append(token[:cut])
                    token = token[cut:]
                current = token.lstrip()
            else:
                current = candidate
        if current.strip():
            lines.append(current.rstrip())
    return lines


MARGIN = 72
CONTENT_W = CARD_W - 2 * MARGIN
TITLE_SIZE = 76
HEADING_SIZE = 56
BODY_SIZE = 42
BODY_LINE_H = 68
BLOCK_GAP = 34


def _base_card(theme: dict) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (CARD_W, CARD_H), theme["bg"])
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([36, 36, CARD_W - 36, CARD_H - 36], radius=40,
                           fill=theme["card"])
    draw.rounded_rectangle([MARGIN, 84, MARGIN + 96, 96], radius=6,
                           fill=theme["accent"])
    return img, draw


def _footer(draw: ImageDraw.ImageDraw, theme: dict, footer: str,
            page: int, total: int, font_path: str | None) -> None:
    font = find_font(30, font_path)
    if footer:
        draw.text((MARGIN, CARD_H - 108), footer, font=font, fill=theme["muted"])
    label = f"{page} / {total}"
    width = draw.textlength(label, font=font)
    draw.text((CARD_W - MARGIN - width, CARD_H - 108), label,
              font=font, fill=theme["muted"])


def _render_cover(doc: Document, theme: dict, font_path: str | None) -> Image.Image:
    img, draw = _base_card(theme)
    title_font = find_font(TITLE_SIZE, font_path)
    lines = wrap_text(doc.title or "Untitled", title_font, CONTENT_W, draw)
    y = 360
    for line in lines:
        draw.text((MARGIN, y), line, font=title_font, fill=theme["text"])
        y += TITLE_SIZE + 28
    if doc.subtitle:
        sub_font = find_font(40, font_path)
        y += 24
        for line in wrap_text(doc.subtitle, sub_font, CONTENT_W, draw):
            draw.text((MARGIN, y), line, font=sub_font, fill=theme["muted"])
            y += 60
    draw.rounded_rectangle([MARGIN, y + 40, MARGIN + 160, y + 52], radius=6,
                           fill=theme["accent"])
    return img


def _section_pages(section: Section, theme: dict,
                   font_path: str | None) -> list[Image.Image]:
    """Render one section, paginating when the body overflows a card."""
    heading_font = find_font(HEADING_SIZE, font_path)
    body_font = find_font(BODY_SIZE, font_path)
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))

    items: list[tuple[str, int]] = []
    for block in section.blocks:
        wrapped = wrap_text(block, body_font, CONTENT_W, probe)
        for i, line in enumerate(wrapped):
            items.append((line, BLOCK_GAP if i == 0 and items else 0))

    top = 190
    if section.heading:
        heading_lines = wrap_text(section.heading, heading_font, CONTENT_W, probe)
        top += len(heading_lines) * (HEADING_SIZE + 18) + 36
    else:
        heading_lines = []
    capacity = (CARD_H - 170) - top

    pages: list[list[tuple[str, int]]] = []
    page: list[tuple[str, int]] = []
    used = 0
    for line, gap in items:
        needed = BODY_LINE_H + (gap if page else 0)
        if page and used + needed > capacity:
            pages.append(page)
            page, used = [], 0
            needed = BODY_LINE_H
        page.append((line, gap if len(page) > 0 else 0))
        used += needed
    if page or not pages:
        pages.append(page)

    images = []
    for page_index, page_items in enumerate(pages):
        img, draw = _base_card(theme)
        y = 190
        if heading_lines:
            heading = section.heading + ("（续）" if page_index else "")
            for line in wrap_text(heading, heading_font, CONTENT_W, draw):
                draw.text((MARGIN, y), line, font=heading_font, fill=theme["text"])
                y += HEADING_SIZE + 18
            y += 36
        for line, gap in page_items:
            y += gap
            draw.text((MARGIN, y), line, font=body_font, fill=theme["text"])
            y += BODY_LINE_H
        images.append(img)
    return images


def render_document(doc: Document, theme_name: str = "cream",
                    footer: str = "", cover: bool = True,
                    font_path: str | None = None) -> list[Image.Image]:
    """Render a Document to a list of 1080x1440 card images."""
    if theme_name not in THEMES:
        raise ValueError(f"Unknown theme {theme_name!r}; choose from {sorted(THEMES)}")
    theme = THEMES[theme_name]
    cards: list[Image.Image] = []
    if cover and doc.title:
        cards.append(_render_cover(doc, theme, font_path))
    for section in doc.sections:
        cards.extend(_section_pages(section, theme, font_path))
    if not cards:
        cards.append(_render_cover(doc, theme, font_path))
    total = len(cards)
    for i, img in enumerate(cards, start=1):
        _footer(ImageDraw.Draw(img), theme, footer, i, total, font_path)
    return cards


def make_cards(text: str, out_dir: str | Path, theme_name: str = "cream",
               footer: str = "", cover: bool = True,
               font_path: str | None = None, prefix: str = "card") -> list[Path]:
    """Parse *text*, render cards and save them as PNGs. Returns the paths."""
    doc = parse_markdown(text)
    cards = render_document(doc, theme_name=theme_name, footer=footer,
                            cover=cover, font_path=font_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, img in enumerate(cards, start=1):
        path = out_dir / f"{prefix}-{i:02d}.png"
        img.save(path)
        paths.append(path)
    return paths
