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


def test_no_unresolved_marker_for_known_glyphs(c2u):
    """An unmapped glyph is reported, never silently dropped."""
    assert c2u.decode(["definitely_not_a_glyph"]) == "⟨definitely_not_a_glyph⟩"


def test_codes_absent_from_differences(c2u):
    """Printable ASCII falls through; CR line wraps are dropped."""
    assert c2u.decode(["?31", "?36", "?32", "?39"]) == "1629"
    assert c2u.decode(["?0D"]) == ""
