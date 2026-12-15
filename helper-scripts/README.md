# helper-scripts

Standalone utilities that are *not* part of the OCR pipeline. They take an input
file and print a result; they never touch `books/<id>/`, `decisions.json` or the
shared store, and nothing in `lipi/` imports them.

## chanakya2unicode.py

```
python3 helper-scripts/chanakya2unicode.py BOOK.pdf --report > book.txt
python3 helper-scripts/chanakya2unicode.py BOOK.pdf --pages 45,104
```

Recovers Unicode Devanāgarī from the legacy 8-bit **Chanakya** font layer of
Gita Press PDFs, so such a book needs no OCR at all — the text is already in the
file, just not in Unicode. Needs only `pypdf`.

**Book tested:** `0052 Stotraratnawali.pdf` (Stotraratnāvalī), 287 pages, PDF 1.4,
PageMaker 6.5 → Acrobat Distiller 5.0.5, sha256 `ec700a5c…0ae6163f`.

**Result:** 345,534 glyphs decoded, **0 unresolved**, 280,679 Devanāgarī characters.
No `[?]`, no guesses left in the output.

## Why the text layer looks like garbage

The book was typeset before Unicode, in **Chanakya**, a legacy 8-bit Devanāgarī
Type 1 font (plus ChanakyaBold / Italic / BoldItalic, Balram, DingbitsThree). The
PDF stores the *keystrokes*, not the characters. Three apparent shortcuts all fail:

| Shortcut | Why it fails |
|---|---|
| A global byte→character table | Each subset carries its **own** `/Differences`; one byte means different glyphs in different subsets (350 cross-subset conflicts). |
| The `/ToUnicode` CMaps | They map back to the Latin/symbol code points (`0x01→◊`, `0x05→∆`, `0x08→π`) — i.e. they *produce* the garbage. |
| The glyph names | They are stock Latin/symbol names (`/apple`, `/lozenge`, `/summation`, `/Delta`, `/pi`): the font parks Devanāgarī shapes in Latin slots, so the names carry no meaning. |

So the content stream must be walked **font by font**, each byte resolved through
the `/Differences` of the font active at that point, and glyph *names* mapped to
Devanāgarī. That is what `chanakya2unicode.py` does.

## The font model (the part worth keeping)

Chanakya is **glyph-level, not syllable-level**. Reconstructing Unicode needs five rules:

1. **Stemless consonants + a shared vertical bar.** A `STEM` glyph is drawn without
   its vertical stroke. *Bare* it is the **half form** (consonant + `U+094D`);
   followed by the bar glyph (`Ecircumflex`) it is the **full consonant**; a further
   bar is `ा`. This single rule separates e.g. `श्` from `श` from `शा`.
   Self-stemmed glyphs (`CONS`) instead read a following bar as `ा`.
   *Diagnostic:* the bar-following rate is sharply bimodal — true stems 79–100%,
   self-stemmed 0–41%.
2. **Bar+hook composites.** `Ugrave` and `dotlessi` are a bar *with* a vowel hook.
   After a bare stem the bar completes the letter and only the hook remains
   (`े` / `ै`); otherwise they read `ो` / `ौ`. This is why `daggerdbl+Ecircumflex+Ugrave`
   is शो (शोभा) but `daggerdbl+Ugrave` is शे (शेखर).
3. **Pre-posed signs.** `ि` (and `िं`) are written *before* their cluster and must be
   emitted *after* it — after the whole conjunct, not after a half form
   (मल्लिका, not मलिलका), and after a rakār (तुषाराद्रि, not तुषारादि्र).
4. **Detached reph.** The reph glyph is inserted before the consonant it belongs to.
   The same hook after इ spells ई (कोई, ईश्वर), not a reph.
5. **Zero-width spacers and CR line wraps** (`U`, `section`, `Ocircumflex`, byte `0x0D`)
   occupy a slot but contribute nothing — and the bar look-ahead must see *past* them,
   or `शरण` comes out as `शरण्ा`.

`ो` is also composed as `ा`+`े` in places, so the output is normalised
(`ाे→ो`, `ाै→ौ`, `अा→आ`, `इी→ई`, runs of `्` collapsed).

Two traps worth recording: codes absent from `/Differences` are plain ASCII (page
numbers, the book code `1629`), and the `Tf` resource-name pattern **must allow
underscores** — `/T1_0`-style names cost 12 pages (4.3% of the book) before that was fixed.

## Validation

* **22 verses from well-known stotras**, whose Devanāgarī came from sources
  independent of this PDF: **20 found verbatim**; the other 2 are present and
  character-correct, differing only in line layout (a heading run into the verse,
  and justified cover spacing).
* Independently checked passages: Rudrāṣṭakam (p45), Jayadeva's Daśāvatāra (p104),
  Govinda-Dāmodara stotra (p200), Śaṅkara's Ṣaṭpadī (p11), Śiva Tāṇḍava (p40,
  including `डमड्डमड्डमड्डमन्निनाद`), Mṛtyuñjaya verses (p287).
* **Structural audit over the whole text: zero** malformed clusters —
  no `्`+vowel, no `ं्`, no doubled `्`, no line beginning with a matrā.
  (This audit is cheap and is the right gate for the other books.)

## Known limits

* Validated on **one** book. The glyph table is keyed by glyph name, so it should
  carry over to other Chanakya-set Gita Press titles, but each new book needs the
  `--report` unresolved count and the structural audit before its text is trusted.
* **Layout, not characters:** headings run into the following verse on one line, and
  verse-internal line breaks follow the printed column, because the PDF marks no
  structure. Any import needs a splitting pass.
* The decoded text follows the **print**, including its own spellings. It has had no
  proof-reading pass and none of the house conventions (avagraha, consonant-final
  splitting, ṇatva) applied.

## Files

* `chanakya2unicode.py` — self-contained decoder: `python3 chanakya2unicode.py BOOK.pdf --report`
* `stotraratnavali.txt` — the decoded book, one `=== page N ===` marker per page
* `table.py` / `walk.py` / `decode.py` — the same logic as separate modules
