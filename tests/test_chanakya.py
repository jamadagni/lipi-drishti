"""The Chanakya font model in helper-scripts/chanakya2unicode.py.

Glyph-name sequences only: no PDF fixture, no Vision API, no credentials. Every
sequence below was taken from a real Gita Press PDF and its reading verified
against an independently sourced text of the verse.
"""
import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "helper-scripts" / "chanakya2unicode.py"


def _load():
    spec = importlib.util.spec_from_file_location("chanakya2unicode", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def c2u():
    pytest.importorskip("pypdf")
    return _load()


# (what the case pins down, glyph names, expected Devanagari)
CASES = [
    # the bar rule: one stemless glyph is three different readings
    ("bare stem is the half form",   ["daggerdbl"],                               "श्"),
    ("stem + bar is the consonant",  ["daggerdbl", "Ecircumflex"],                "श"),
    ("stem + bar + bar is -aa",      ["daggerdbl", "Ecircumflex", "Ecircumflex"], "शा"),
    # bar+hook composites: identical glyphs, the bar decides the vowel
    ("bar+hook after a full letter is -o",
     ["daggerdbl", "Ecircumflex", "Ugrave", "divide", "Ecircumflex"], "शोभा"),
    ("bar+hook after a bare stem is -e",
     ["daggerdbl", "Ugrave", "pi"], "शेख"),
    # pre-posed i: belongs after the whole cluster, not after the half form
    ("pre-posed i follows the cluster",
     ["lozenge", "Aacute", "Agrave", "guilsinglleft",
      "summation", "section", "Ecircumflex"], "मल्लिका"),
    ("a rakar binds ahead of the pre-posed i",
     ["Atilde", "Egrave", "periodcentered", "Ecircumflex", "fraction", "U",
      "Ecircumflex", "Aacute", "ordmasculine", "hungarumlaut"], "तुषाराद्रि"),
    # the reph is detached and precedes the consonant it belongs to
    ("detached reph is moved before its consonant",
     ["Aacute", "Ydieresis", "fl", "Ecircumflex", "cedilla", "aacute",
      "Ecircumflex", "M", "section", "logicalnot", "cent"], "निर्वाणरूपं"),
    ("the same hook after I spells II", ["germandbls", "cedilla"], "ई"),
    # spacers and CR line wraps occupy a slot but must not break the bar lookahead
    ("the bar is found past a dropped code",
     ["aacute", "?0D", "Ecircumflex", "lozenge"], "णम"),
    # an explicit virama on a full stem, not a bare half form
    ("explicit virama after stem + bar",
     ["guillemotleft", "Egrave", "summation", "section", "Icircumflex",
      "Udieresis", "Ecircumflex", "tilde"], "डुकृञ्"),
    ("candrabindu, not vocalic r",
     ["quotedblbase", "Iacute", "Ocircumflex", "degree"], "हूँ"),
]


@pytest.mark.parametrize("why,names,expected", CASES, ids=[c[0] for c in CASES])
def test_font_model(c2u, why, names, expected):
    assert c2u.decode(names) == expected


# Nalandatim / Nalandahel: a Roman transliteration face, not Devanagari.
ROMAN_CASES = [
    ("plain Latin names are themselves",
     ["t", "h", "e"], "the"),
    ("a-macron and i-macron",
     ["V", "aring", "l", "m", "partialdiff", "k", "i"], "V\u0101lm\u012bki"),
    ("dotted and accented letters",
     ["K", "ae", "paragraph", "florin", "a"], "K\u1e5b\u1e63\u1e47a"),
    ("a pre-posed dot goes under the NEXT letter",
     ["R", "Aring", "M", "Aring", "Y", "A", "degree", "N", "A"],
     "R\u0100M\u0100YA\u1e46A"),
    ("a pre-posed macron likewise",
     ["P", "mu", "u", "j", "aring"], "P\u016bj\u0101"),
    ("a mark whose letter is in the next run falls back to combining",
     ["degree", "degree"], "\u0323\u0323"),
    ("digits and punctuation by name",
     ["one", "nine", "three", "one", "period"], "1931."),
]


@pytest.mark.parametrize("why,names,expected", ROMAN_CASES,
                         ids=[c[0] for c in ROMAN_CASES])
def test_roman_font(c2u, why, names, expected):
    assert c2u.decode_roman(names) == expected


def test_families_are_explicit(c2u):
    """The one error that is not loud: the wrong table for a font."""
    assert c2u.family("/ABCDEF+Chanakya") == "chanakya"
    assert c2u.family("/ABCDEF+ChanakyaBold") == "chanakya"
    assert c2u.family("/ABCDEF+Balram") == "chanakya"
    assert c2u.family("/ABCDEF+Nalandatim") == "nalanda"
    assert c2u.family("/ABCDEF+Nalandahel") == "nalanda"
    assert c2u.family("/ABCDEF+DingbitsThree") == "ornament"
    assert c2u.family("/Whatever") == "other"


def test_one_run_switching_families(c2u):
    """A verse and its translation share a line; OE is 'da' in one font and
    'd-dot-under' in the other, so the split must be per glyph."""
    run = [("/A+Chanakya", "OE"), ("/A+Chanakya", "Ecircumflex"),
           ("/B+Nalandatim", "space"), ("/B+Nalandatim", "OE"),
           ("/C+DingbitsThree", "U")]
    assert c2u.decode_run(run) == "\u0926\u093e \u1e0d"


# ---- mulam.py: dropping everything but the root text ----

MULAM = Path(__file__).resolve().parent.parent / "helper-scripts" / "mulam.py"


@pytest.fixture(scope="module")
def mulam():
    pytest.importorskip("pypdf")
    spec = importlib.util.spec_from_file_location("mulam", MULAM)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_running_head_dropped_only_in_the_top_band(mulam):
    heads = {"स्तोत्ररत्नावली"}
    # in the top band: furniture
    assert mulam.is_furniture("स्तोत्ररत्नावली", 491.6, 491.6, heads)
    # the same words lower down are text, not a head
    assert not mulam.is_furniture("स्तोत्ररत्नावली", 454.2, 491.6, heads)


def test_page_numbers_dropped_in_either_script(mulam):
    assert mulam.is_furniture("४६", 491.6, 491.6, set())
    assert mulam.is_furniture("121", 659.7, 659.7, set())


def test_verse_and_heading_are_kept(mulam):
    heads = {"स्तोत्ररत्नावली"}
    # a heading carrying its number is not a page number
    assert not mulam.is_furniture("१५—श्रीरुद्राष्टकम्", 491.6, 491.6, heads)
    assert not mulam.is_furniture("चिदाकाशमाकाशवासं भजेऽहं॥१॥", 423.6, 491.6, heads)
    assert not mulam.is_furniture("", 491.6, 491.6, heads)


def test_no_unresolved_marker_for_known_glyphs(c2u):
    """An unmapped glyph is reported, never silently dropped."""
    assert c2u.decode(["definitely_not_a_glyph"]) == "⟨definitely_not_a_glyph⟩"


def test_codes_absent_from_differences(c2u):
    """Printable ASCII falls through; CR line wraps are dropped."""
    assert c2u.decode(["?31", "?36", "?32", "?39"]) == "1629"
    assert c2u.decode(["?0D"]) == ""
