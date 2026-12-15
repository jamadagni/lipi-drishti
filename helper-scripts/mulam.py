#!/usr/bin/env python3
"""mulam -- the Devanagari mulam alone, clean, from a Gita Press PDF.

    python3 mulam.py BOOK.pdf > mulam.txt
    python3 mulam.py BOOK.pdf --pages 45-60 --page-marks
    python3 mulam.py BOOK.pdf --weight any --commentary    # keep everything

chanakya2unicode.py decodes every glyph in the file: verse, translation,
commentary, running heads, page numbers and ornaments alike.  This drops all but
the root text, using what the typesetting itself says rather than guessing from
the words:

  * the FONT FAMILY separates scripts.  The Sanskrit is in Chanakya, an English
    translation is in Nalanda, so keeping only Devanagari drops the translation.
    The filter runs per glyph, because one line holds a verse and its
    translation.
  * the WEIGHT separates text from apparatus.  In both books checked, the mulam
    and its headings are bold and the Hindi commentary is regular.  That is a
    house habit, not a rule, so --weight any turns it off.
  * the POSITION drops the furniture.  Running heads and page numbers sit in the
    top band of the page; the page number cannot be split off textually, since
    a page number followed by a heading reads as one number (page 46 before
    heading 15 is "4615-").
  * PageMaker fakes bold by drawing a heading several times, so runs that repeat
    at one position are collapsed.

Printed line structure is kept: one printed line per output line, one pada per
line as the book sets it.  Verse numbers are kept.  Nothing is normalised and
no editorial convention is applied -- this is the print, as printed.
"""
import argparse, importlib.util, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

def _decoder():
    spec = importlib.util.spec_from_file_location(
        "chanakya2unicode", HERE / "chanakya2unicode.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

# Tf, Tm, Td/TD and the text-showing operators, so each run carries a position.
TOK = re.compile(
    rb"/([A-Za-z0-9#_.+-]+)\s+[-\d.]+\s+Tf"
    rb"|([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+Tm"
    rb"|([-\d.]+)\s+([-\d.]+)\s+(?:TD|Td)"
    rb"|\((?:[^()\\]|\\.)*\)\s*Tj|\[(?:[^\[\]\\]|\\.)*\]\s*TJ|T\*|ET", re.S)


def placed_runs(c2u, pg):
    """[(x, y, [(basefont, glyphname), ...]), ...] in content-stream order."""
    enc = c2u.page_encodings(pg)
    try:
        data = pg.get_contents().get_data()
    except Exception:
        return []
    cur = None; x = y = 0.0; buf = []; out = []
    for mt in TOK.finditer(data):
        s = mt.group(0)
        if s.endswith(b"Tf"):
            cur = "/" + mt.group(1).decode()
        elif s.endswith(b"Tm"):
            if buf: out.append((x, y, buf)); buf = []
            x, y = float(mt.group(6)), float(mt.group(7))
        elif s.endswith((b"TD", b"Td")):
            if buf: out.append((x, y, buf)); buf = []
            x += float(mt.group(8)); y += float(mt.group(9))
        elif s in (b"T*", b"ET"):
            if buf: out.append((x, y, buf)); buf = []
        else:
            bf, em = enc.get(cur, ("", {}))
            for lit in re.findall(rb"\((?:[^()\\]|\\.)*\)", s):
                for byte in c2u.unescape(lit[1:-1]):
                    buf.append((bf, em.get(byte, f"?{byte:02X}")))
    if buf: out.append((x, y, buf))
    merged = []                      # a line broken mid-cluster (see c2u.merge_dangling)
    for x, y, run in out:
        if merged and (c2u._dangling([g for f, g in merged[-1][2]])
                       or c2u._continues([g for f, g in run])):
            merged[-1] = (merged[-1][0], merged[-1][1], merged[-1][2] + run)
        else:
            merged.append((x, y, run))
    return merged


def page_lines(c2u, pg, weight="bold", commentary=False):
    """Devanagari lines of one page as [(y, x, text)], top-first."""
    wanted = []
    for x, y, run in placed_runs(c2u, pg):
        keep = [(f, g) for f, g in run if c2u.family(f) == "chanakya"
                and (weight == "any" or ("Bold" in f) == (not commentary))]
        if not keep:
            continue
        text = c2u.decode_run(keep)
        if text.strip():
            wanted.append((round(y, 1), round(x, 1), text))
    seen = set(); uniq = []                      # collapse fake-bold overprints
    for y, x, t in wanted:
        if (y, x, t) in seen: continue
        seen.add((y, x, t)); uniq.append((y, x, t))
    uniq.sort(key=lambda r: (-r[0], r[1]))
    return uniq


DIGITS = "०१२३४५६७८९0123456789"


def is_furniture(text, y, top, heads):
    """A running head or a page number: in the page's top band, and either a
    line that recurs there at one position across pages, or digits alone."""
    if y < top - 1.0:
        return False
    s = text.strip()
    return bool(s) and (s in heads or all(ch in DIGITS for ch in s))


def main(argv=None):
    ap = argparse.ArgumentParser(description="the Devanagari mulam alone, clean")
    ap.add_argument("pdf")
    ap.add_argument("--pages", help="e.g. 45-60,100 (the whole file is still "
                    "scanned, so that running heads are recognised)")
    ap.add_argument("--weight", choices=("bold", "any"), default="bold",
                    help="bold: mulam only (default); any: all Devanagari")
    ap.add_argument("--commentary", action="store_true",
                    help="the regular-weight Devanagari instead (Hindi commentary)")
    ap.add_argument("--page-marks", action="store_true",
                    help="emit '=== page N ===' before each page")
    ap.add_argument("--keep-heads", action="store_true",
                    help="keep running heads and page numbers")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)

    want = None
    if a.pages:
        want = set()
        for part in a.pages.split(","):
            if "-" in part:
                lo, hi = part.split("-"); want |= set(range(int(lo), int(hi) + 1))
            else:
                want.add(int(part))

    c2u = _decoder()
    pages = c2u.PdfReader(a.pdf).pages

    # A running head is whatever short line recurs in the top band of many pages.
    tops = {}
    for pi, pg in enumerate(pages, 1):   # every page: the head set is learnt
        lines = page_lines(c2u, pg, a.weight, a.commentary)   # from the whole book,
                                                              # not from --pages
        if lines:
            tops[pi] = lines
    head_count = {}
    for lines in tops.values():          # the whole top band: the page number
        top = lines[0][0]                # sits beside the head, further left
        for y, x, t in lines:
            if y < top - 1.0: break
            k = (round(y), round(x), t.strip())   # a head recurs at one position
            head_count[k] = head_count.get(k, 0) + 1
    heads = {k[2] for k, c in head_count.items() if c >= 3}

    kept = dropped = 0
    for pi, lines in tops.items():
        if want and pi not in want: continue
        body = []
        for y, x, t in lines:
            if not a.keep_heads and is_furniture(t, y, lines[0][0], heads):
                dropped += 1; continue
            body.append(t); kept += 1
        if not body: continue
        if a.page_marks: print(f"\n=== page {pi} ===")
        for t in body: print(t)
    if a.report:
        print(f"\n--- {len(tops)} pages, {kept} lines kept, "
              f"{dropped} head/page-number lines dropped", file=sys.stderr)
        if heads: print(f"    running head(s): {sorted(heads)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
