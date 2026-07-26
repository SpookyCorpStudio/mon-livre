# -*- coding: utf-8 -*-
"""
Build MONDE.pdf — livre complet avec couverture, corps, colophon, 4e de couverture.
"""
import re
from pathlib import Path
from fpdf import FPDF
from fpdf.enums import XPos, YPos

HERE = Path(__file__).parent
SOURCE = HERE / "MONDE.md"
COVER = HERE / "pexels-photo-1671325.jpeg"
OUTPUT = HERE / "MONDE.pdf"

AUTHOR_NAME = "[VOTRE NOM]"  # à remplacer
DEDICACE = ""  # laisser vide si pas de dédicace
YEAR = "2026"

# Format Folio / poche français : 125 x 190 mm
PAGE_W_MM = 125
PAGE_H_MM = 190
MARGIN_MM = 15


class Book(FPDF):
    def __init__(self):
        super().__init__(orientation="P", unit="mm", format=(PAGE_W_MM, PAGE_H_MM))
        self.set_auto_page_break(auto=True, margin=MARGIN_MM)
        self.set_margins(MARGIN_MM, MARGIN_MM, MARGIN_MM)
        # Core font that supports latin-1 with most accents via encoding
        # We use built-in 'helvetica' which is safe; italic works
        self.set_font("helvetica", size=11)

    def header(self):
        pass

    def footer(self):
        # no page number on special pages
        if getattr(self, "_no_footer", False):
            return
        self.set_y(-12)
        self.set_font("helvetica", "", 8)
        self.set_text_color(100, 100, 100)
        self.cell(0, 10, str(self.page_no()), align="C")
        self.set_text_color(0, 0, 0)


def clean_text(s: str) -> str:
    """Fallback to latin-1 compatible characters."""
    replacements = {
        "'": "'",
        "'": "'",
        """: '"',
        """: '"',
        "—": "--",
        "–": "-",
        "…": "...",
        "œ": "oe",
        "Œ": "OE",
        " ": " ",  # narrow no-break space
    }
    for a, b in replacements.items():
        s = s.replace(a, b)
    return s


def parse_markdown(text: str):
    """Parse MONDE.md into structured blocks."""
    lines = text.split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("# "):
            i += 1
            continue
        if line.startswith("## "):
            # chapter title
            title = line[3:].strip()
            blocks.append(("chapter", title))
            i += 1
            continue
        if line == "---":
            # could be a separator; check if next non-empty line is an italic single-phrase interstice
            j = i + 1
            while j < len(lines) and lines[j].strip() == "":
                j += 1
            if j < len(lines) and lines[j].strip().startswith("*") and lines[j].strip().endswith("*") and lines[j].count("*") == 2:
                # It's an interstice block between --- and ---
                phrase = lines[j].strip().strip("*").strip()
                blocks.append(("interstice", phrase))
                # skip past the closing ---
                k = j + 1
                while k < len(lines) and lines[k].strip() != "---":
                    k += 1
                i = k + 1
                continue
            # Otherwise just a separator, ignore
            i += 1
            continue
        if line.startswith("**") and line.endswith("**") and len(line) > 4:
            # subsection (e.g. **Avant** in Louise)
            subtitle = line.strip("*").strip()
            blocks.append(("subsection", subtitle))
            i += 1
            continue
        # Check if this is the "&nbsp;" blocks before *48*
        if line.strip() == "&nbsp;":
            blocks.append(("blank_line", ""))
            i += 1
            continue
        if line.strip() == "*48*":
            blocks.append(("final_number", "48"))
            i += 1
            continue
        # Regular paragraph (may be empty line between)
        if line.strip() == "":
            blocks.append(("blank", ""))
            i += 1
            continue
        blocks.append(("paragraph", line))
        i += 1
    return blocks


def render_text_with_italic(pdf: FPDF, text: str, h: float = 6):
    """Render text with *word* → italic, justified paragraph."""
    text = clean_text(text)
    # Parse italic segments
    parts = re.split(r"(\*[^*]+\*)", text)
    # use multi_cell with inline style... fpdf2 does not support mixed styles in multi_cell easily
    # Workaround: build the paragraph as a sequence of write() calls with justify=False
    # Since we want justified text, we'll fake italic by using write()
    current_x = pdf.l_margin
    pdf.set_x(current_x)
    # Use write which handles multiline but doesn't justify
    for part in parts:
        if part.startswith("*") and part.endswith("*") and len(part) > 1:
            pdf.set_font("helvetica", "I", 11)
            pdf.write(h, part[1:-1])
            pdf.set_font("helvetica", "", 11)
        else:
            pdf.write(h, part)
    pdf.ln(h)


def cover_page(pdf: Book, image_path: Path, title: str, author: str):
    """Full-bleed cover with title overlay."""
    pdf._no_footer = True
    pdf.add_page()
    # Full bleed image
    pdf.image(str(image_path), x=0, y=0, w=PAGE_W_MM, h=PAGE_H_MM)
    # Title overlay
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("helvetica", "B", 44)
    pdf.set_xy(0, 30)
    pdf.cell(PAGE_W_MM, 18, "MONDE", align="C")
    # Author at bottom
    pdf.set_font("helvetica", "", 12)
    pdf.set_xy(0, PAGE_H_MM - 30)
    pdf.cell(PAGE_W_MM, 6, author, align="C")
    pdf.set_text_color(0, 0, 0)
    pdf._no_footer = False


def blank_page(pdf: Book):
    pdf._no_footer = True
    pdf.add_page()
    pdf._no_footer = False


def faux_titre(pdf: Book):
    pdf._no_footer = True
    pdf.add_page()
    pdf.set_y(PAGE_H_MM / 2 - 10)
    pdf.set_font("helvetica", "", 18)
    pdf.cell(0, 10, "MONDE", align="C")
    pdf._no_footer = False


def title_page(pdf: Book, author: str):
    pdf._no_footer = True
    pdf.add_page()
    pdf.set_y(40)
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 8, author, align="C")
    pdf.set_y(90)
    pdf.set_font("helvetica", "B", 36)
    pdf.cell(0, 14, "MONDE", align="C")
    pdf.set_y(115)
    pdf.set_font("helvetica", "I", 11)
    pdf.cell(0, 8, "roman", align="C")
    pdf._no_footer = False


def copyright_page(pdf: Book, author: str, year: str):
    pdf._no_footer = True
    pdf.add_page()
    pdf.set_y(PAGE_H_MM - 60)
    pdf.set_font("helvetica", "", 8)
    pdf.set_text_color(70, 70, 70)
    copyright_text = [
        f"(c) {author}, {year}",
        "",
        "Tous droits reserves.",
        "",
        "Aucune partie de ce livre ne peut etre reproduite",
        "sans l'autorisation ecrite de l'auteur.",
        "",
        f"Premiere edition : {year}",
        "",
        "ISBN : [a attribuer]",
    ]
    for line in copyright_text:
        pdf.cell(0, 4, clean_text(line), align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf._no_footer = False


def dedication_page(pdf: Book, text: str):
    if not text:
        return
    pdf._no_footer = True
    pdf.add_page()
    pdf.set_y(60)
    pdf.set_font("helvetica", "I", 11)
    pdf.cell(0, 8, clean_text(text), align="R")
    pdf._no_footer = False


def chapter_page(pdf: Book, title: str):
    pdf.add_page()
    pdf.set_y(30)
    pdf.set_font("helvetica", "B", 14)
    pdf.cell(0, 10, clean_text(title), align="C")
    pdf.ln(12)
    pdf.set_font("helvetica", "", 11)


def interstice_page(pdf: Book, phrase: str):
    """Interstice: standalone page, centered italic."""
    pdf._no_footer = True
    pdf.add_page()
    pdf.set_y(PAGE_H_MM / 2 - 5)
    pdf.set_font("helvetica", "I", 12)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 8, clean_text(phrase), align="C")
    pdf.set_text_color(0, 0, 0)
    pdf._no_footer = False


def paragraph(pdf: FPDF, text: str):
    text = clean_text(text)
    pdf.set_font("helvetica", "", 11)
    # Handle italics within text
    if "*" in text:
        # write inline-styled
        parts = re.split(r"(\*[^*]+\*)", text)
        # measure line by line using write()
        for part in parts:
            if part.startswith("*") and part.endswith("*") and len(part) > 1:
                pdf.set_font("helvetica", "I", 11)
                pdf.write(6, part[1:-1])
                pdf.set_font("helvetica", "", 11)
            else:
                pdf.write(6, part)
        pdf.ln(6)
    else:
        pdf.multi_cell(0, 6, text, align="J")
    pdf.ln(2)


def subsection(pdf: FPDF, title: str):
    pdf.ln(3)
    pdf.set_font("helvetica", "B", 11)
    pdf.cell(0, 7, clean_text(title), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)
    pdf.set_font("helvetica", "", 11)


def final_number(pdf: FPDF, number: str):
    """The floating 48 at the very end."""
    pdf.ln(25)
    pdf.set_font("helvetica", "I", 16)
    pdf.cell(0, 10, number, align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def colophon(pdf: Book, year: str):
    pdf._no_footer = True
    pdf.add_page()
    pdf.set_y(PAGE_H_MM - 60)
    pdf.set_font("helvetica", "", 8)
    pdf.set_text_color(70, 70, 70)
    lines = [
        f"Acheve d'imprimer en {year}",
        "",
        "pour le compte de l'auteur",
        "",
        f"Depot legal : {year}",
        "",
        "ISBN : [a attribuer]",
        "",
        "Composition : Helvetica, 11pt",
    ]
    for line in lines:
        pdf.cell(0, 4, clean_text(line), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(0, 0, 0)
    pdf._no_footer = False


def back_cover(pdf: Book, image_path: Path):
    pdf._no_footer = True
    pdf.add_page()
    # Full-bleed image
    pdf.image(str(image_path), x=0, y=0, w=PAGE_W_MM, h=PAGE_H_MM)
    # Semi-transparent dark overlay via black rectangle with alpha — fpdf2 supports alpha via set_alpha
    pdf.set_fill_color(0, 0, 0)
    try:
        pdf.set_alpha(0.55)
    except Exception:
        pass
    pdf.rect(0, 0, PAGE_W_MM, PAGE_H_MM, style="F")
    try:
        pdf.set_alpha(1.0)
    except Exception:
        pass
    # Text overlay
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("helvetica", "I", 10)
    pdf.set_xy(MARGIN_MM, 35)
    blurb = [
        "Il est deux heures du matin.",
        "Dans l'ecran d'un autre, quelqu'un vit a sa place.",
        "",
        "A vingt-cinq ans, il regarde les autres avancer",
        "et appelle ca sa vie. Il y a sa mere qu'il n'appelle",
        "pas. Louise, dont il a garde le pull. Naima, morte",
        "a quinze ans. Et, chaque semaine, une chose minuscule",
        "qui parait et qui le tient debout -- sans qu'il ose",
        "dire a personne ce que c'est.",
        "",
        "MONDE est l'auto-fiction d'une generation qui a tout",
        "vu passer sur des ecrans et qui ne sait plus comment",
        "bouger. Quatorze chapitres, treize voix qui se faufilent",
        "entre eux, un chien qui aboie la nuit sans que personne",
        "l'appelle.",
        "",
        "Un livre sur ce qu'il reste quand on enleve tout.",
    ]
    for line in blurb:
        pdf.cell(PAGE_W_MM - 2 * MARGIN_MM, 5, clean_text(line), align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_x(MARGIN_MM)
    pdf.set_text_color(0, 0, 0)
    pdf._no_footer = False


def main():
    source_text = SOURCE.read_text(encoding="utf-8")
    blocks = parse_markdown(source_text)

    pdf = Book()

    # Front matter
    cover_page(pdf, COVER, "MONDE", AUTHOR_NAME)
    blank_page(pdf)          # verso de couverture
    faux_titre(pdf)
    blank_page(pdf)          # verso du faux-titre
    title_page(pdf, AUTHOR_NAME)
    copyright_page(pdf, AUTHOR_NAME, YEAR)
    if DEDICACE:
        dedication_page(pdf, DEDICACE)
        blank_page(pdf)

    # Body: render blocks
    current_chapter_set = False
    for kind, value in blocks:
        if kind == "chapter":
            chapter_page(pdf, value)
            current_chapter_set = True
        elif kind == "interstice":
            interstice_page(pdf, value)
        elif kind == "subsection":
            subsection(pdf, value)
        elif kind == "paragraph":
            paragraph(pdf, value)
        elif kind == "blank":
            pass  # spacing handled by multi_cell
        elif kind == "blank_line":
            pdf.ln(4)
        elif kind == "final_number":
            final_number(pdf, value)

    # End matter
    blank_page(pdf)
    colophon(pdf, YEAR)
    blank_page(pdf)
    back_cover(pdf, COVER)

    pdf.output(str(OUTPUT))
    print(f"Generated {OUTPUT}")


if __name__ == "__main__":
    main()
