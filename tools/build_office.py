"""Build the extended PowerPoint starter deck from the current v2 rules.

    python3 tools/build_office.py [outdir]

The six-slide template and the four Word templates come from
tools/build_templates.py. This script adds the longer deck that shows every
slide pattern, and copies of the Word templates, all from the same tokens,
master, and components, so nothing here can drift from the rules.

Earlier versions (Archivo, teal accent, square bullets, light cover) are kept
in design-system/archive/pre-v2.1/build_office.py.
"""
import os
import sys
from pathlib import Path

OUTDIR = Path(sys.argv[1] if len(sys.argv) > 1 else "office").resolve()
OUTDIR.mkdir(parents=True, exist_ok=True)
os.environ["HBRLRG_TEMPLATE_OUT"] = str(OUTDIR)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_templates as T
from build_templates import C

SRC = "Source: replace with author, journal (year)"
SAMPLE = "Replace this text"


def slot(sl, x, y, w, h, label):
    """A figure well: replace it with a plot, micrograph, or schematic."""
    C.card(sl, x, y, w, h)
    T.middle(sl, label, x, y, w, h, 12, C.MUTED, align="c")


def build_layout_deck(path):
    prs, blank = T.new_deck()
    body = lambda *a, **k: T.body_slide(prs, *a, **k)
    T.cover_slide(prs, blank, "INVITED RESEARCH SEMINAR", "Presentation title goes here\non one or two lines",
                  "One line that unpacks the title", ["TOPIC 1", "TOPIC 2", "TOPIC 3", "TOPIC 4"], "Han-Bo-Ram Lee")

    sl = body("OUTLINE", "Outline", "The path of the talk in one line")
    for i, item in enumerate(["Background", "ALD fundamentals", "Process optimization", "Results", "Outlook"]):
        y = 156 + i * 58
        C.card(sl, 60, y, 840, 50)
        T.middle(sl, f"{i + 1:02d}", 78, y, 40, 50, 16, C.BLUE, bold=True)
        T.middle(sl, item, 130, y, 750, 50, 16, C.INK, bold=True)

    T.section_slide(prs, blank, "PART 01", "Section title", "One line on what this part answers")

    sl = body("02  ·  ALD FUNDAMENTALS", "Self-limiting cycle", "Four steps repeat, and the cycle count sets the thickness", SRC,
              [(0, "Precursor pulse"), (1, "Adsorption stops when the surface sites are used"), (0, "First purge"),
               (1, "Removes unreacted precursor and byproducts"), (0, "Reactant pulse"), (1, "Completes the ligand exchange"),
               (0, "Second purge"), (1, "Returns the surface for the next cycle")], (60, 150, 404, 270))
    slot(sl, 496, 150, 404, 270, "Schematic or chart")
    C.takeaway(sl, 434, "TAKEAWAY", "Thickness follows the number of cycles.")

    sl = body("03  ·  PROCESS OPTIMIZATION", "Full-width figure", "Say what to look for in the figure", SRC)
    slot(sl, 60, 150, 840, 316, "Plot, micrograph, or schematic")

    sl = body("03  ·  PROCESS OPTIMIZATION", "Two figures", "Say what differs between the two", SRC)
    for x, label in ((60, "Left figure"), (488, "Right figure")):
        slot(sl, x, 150, 412, 290, label)
        T.middle(sl, "Caption for the " + label.lower(), x, 446, 412, 18, 10.5, C.MUTED)

    sl = body("03  ·  PROCESS OPTIMIZATION", "Process flow", "Three to five steps, left to right", SRC)
    C.flow(sl, [("flask-conical", "Precursor", SAMPLE), ("layers", "Growth", SAMPLE), ("scan-search", "Analysis", SAMPLE), ("cpu", "Device", SAMPLE)], y=150)
    slot(sl, 60, 298, 840, 122, "Schematic or chart behind the flow")
    C.takeaway(sl, 434, "TAKEAWAY", "One sentence on what the flow achieves.")

    sl = body("03  ·  PROCESS OPTIMIZATION", "Comparison table", "The light fill marks our column only", SRC)
    T.add_table(sl, 60, 156, [220, 310, 310], ["Item", "Conventional", "Our approach"],
                [[x, SAMPLE, SAMPLE] for x in ("Question", "Method", "Evidence", "Outcome", "Limit", "Next step")], 36, ours=2)
    C.takeaway(sl, 434, "TAKEAWAY", "Say what the comparison means in one sentence.")

    sl = body("04  ·  RESULTS", "Key numbers", "Up to four numbers, each with its unit and source", SRC)
    C.kpi_row(sl, 156, [("00", "unit", "Replace with the measured value")] * 3)
    slot(sl, 60, 266, 840, 154, "Chart behind the numbers")
    C.takeaway(sl, 434, "TAKEAWAY", "Say what the numbers mean together.")

    T.summary_slide(prs, [(x + " point", "Replace with one short sentence") for x in ("First", "Second", "Third", "Fourth")],
                    ("Main message", "The one line to remember"))
    T.closing_slide(prs, blank)
    prs.core_properties.title = f"HBRLRG Slide Layouts v{T.VERSION}"
    prs.save(path)
    T.embed_slide_fonts(path)
    T.normalize_office_archive(path)
    return len(prs.slides)


def main():
    deck = OUTDIR / f"hbrlrg-slide-layouts-v{T.VERSION}.pptx"
    print(f"  {deck.name}  {build_layout_deck(deck)} slides")
    for lang in ("ko", "en"):
        for letterhead in (True, False):
            path = T.build_doc(lang, letterhead)
            T.normalize_office_archive(path)
            print(f"  {path.name}")


if __name__ == "__main__":
    main()
