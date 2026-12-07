# தெய்வத்தின் குரல்: spelling normalisation

Not an OCR book. The text of the edition lives in
[StotraSamhita/deivattin-kural](https://github.com/StotraSamhita/deivattin-kural); this folder holds the
decisions made on it together, so collaborators can review them on the shared site with a GitHub sign-in:
https://stotrasamhita.github.io/lipi-drishti/spelling.html?book=deivattin-kural

| file | made by | |
|---|---|---|
| `manifest.json` | by hand | `"kind": "spelling"` |
| `rounds/<ROUND>.json` | `tools/spelling_rows.py` in deivattin-kural | one review round, about 100 word families |
| `rounds/index.json` | by hand (`lipi publish` rewrites the shared copy) | the rounds, in order |
| `decisions.json` | `lipi pull` | the verdicts: **the work** |

Each row is one word as the book spells it, in all its forms (ஈச்வரன், ஈச்வரனுக்கு…), and the spelling
proposed under the edition's rules: ஶ for श, ஸ only in Sanskrit words, Sanskrit clusters (ப்ர, not பிர),
Tamil words in Tamil spelling. A row's key is its spelling family (stable across rebuilds of a round).

A decision (`lipi-drishti/decisions@1`, keyed by the row's key):

```json
{"kind": "spelling", "round": "N1", "from": ["சக்தி"], "old": "சக்தி", "new": "ஶக்தி",
 "suggested": "ஶக்தி", "status": "fix", "note": "", "at": "ISO"}
```

`fix` = change every listed spelling to `new` (the reviewer may have edited it); `keep` = the book's
spelling stays, for that word only, and nothing else changes (`new` is then the proposal declined); `doubt` = needs discussion (`note`).
deivattin-kural's apply step reads `decisions.json` and logs every change in its `changelog/`.

```bash
lipi publish books/deivattin-kural     # after adding a round (needs the service key)
```

```bash
lipi pull books/deivattin-kural        # the decisions, into decisions.json
```
