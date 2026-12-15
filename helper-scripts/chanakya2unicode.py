#!/usr/bin/env python3
"""chanakya2unicode -- decode the legacy 8-bit Chanakya Devanagari font layer of
Gita Press PDFs (PageMaker 6.5 / Distiller) into Unicode Devanagari.

    python3 chanakya2unicode.py BOOK.pdf > book.txt
    python3 chanakya2unicode.py BOOK.pdf --pages 45,104 --report

Why a table of glyph NAMES and not of byte codes: each Chanakya subset in the
file carries its own /Differences map, so the same byte means different glyphs
in different subsets.  The content stream is walked font by font, every byte is
resolved to its glyph name through the /Differences of the font active at that
point, and the table below maps glyph names to Devanagari.

Font model (reverse engineered, see REPORT.md):
  * STEM  glyphs are drawn without the vertical bar.  Bare they are the HALF
    form (consonant + U+094D); followed by the bar glyph they are the full
    consonant; a further bar is the vowel sign AA.
  * CONS  glyphs carry their own stem, so a following bar is AA.
  * BARV  (Ugrave, dotlessi) are bar+hook composites: after a bare STEM the bar
    completes the letter and only the hook remains (-e / -ai), otherwise they
    read as -o / -au.
  * PRE   signs (short i, short i + anusvara) are written before their cluster
    and are emitted after it; a rakar binds to the cluster ahead of them.
  * REPH  is detached and is inserted before the consonant it belongs to.
"""
import re, sys, json
from pypdf import PdfReader



def page_encodings(pg):
    res=pg.get("/Resources") or {}
    try: res=res.get_object()
    except Exception: pass
    res=res.get("/Font") if hasattr(res,"get") else None
    if res is None: return {}          # a page with no text (image only)
    try: res=res.get_object()
    except Exception: pass
    enc={}
    for key,fo in res.items():
        fo=fo.get_object(); bf=str(fo.get("/BaseFont",""))
        e=fo.get("/Encoding")
        try: e=e.get_object()
        except Exception: e=None
        m={}
        if hasattr(e,"get"):
            d=e.get("/Differences")
            if d is not None:
                try: d=d.get_object()
                except Exception: pass
                cur=0
                for it in d:
                    if isinstance(it,(int,float)): cur=int(it)
                    else: m[cur]=str(it).lstrip("/"); cur+=1
        enc["/"+str(key).lstrip("/")]=(bf,m)
    return enc

ESC={b'n':b'\n',b'r':b'\r',b't':b'\t',b'b':b'\b',b'f':b'\f'}
def unescape(b):
    b=re.sub(rb"\\([0-7]{1,3})", lambda m:bytes([int(m.group(1),8)&0xFF]), b)
    b=re.sub(rb"\\(.)", lambda m:ESC.get(m.group(1),m.group(1)), b)
    return b

TOK=re.compile(rb"/([A-Za-z0-9#_.+-]+)\s+[-\d.]+\s+Tf|\((?:[^()\\]|\\.)*\)\s*Tj|\[(?:[^\[\]\\]|\\.)*\]\s*TJ|TD|Td|T\*|ET", re.S)

def page_runs(pg):
    enc=page_encodings(pg)
    data=pg.get_contents().get_data()
    cur=None; runs=[]; buf=[]
    for m in TOK.finditer(data):
        s=m.group(0)
        if s.endswith(b"Tf"): cur="/"+m.group(1).decode()
        elif s in (b"TD",b"Td",b"T*",b"ET"):
            if buf: runs.append(buf); buf=[]
        else:
            bf,enc_m = enc.get(cur,("",{}))
            for lit in re.findall(rb"\((?:[^()\\]|\\.)*\)", s):
                body=unescape(lit[1:-1])
                for byte in body:
                    buf.append((bf, enc_m.get(byte, f"?{byte:02X}")))
    if buf: runs.append(buf)
    return runs

# Chanakya glyph-name -> Devanagari.  Classes:
#  CONS  = consonant carrying its own stem
#  STEM  = stemless consonant: needs one following bar (Ecircumflex) to complete
#  BAR   = the vertical bar: completes a STEM, else is aa-matra
#  PRE   = pre-posed matra (written before consonant, logically after)
#  POST  = matra/sign placed after
#  SKIP  = zero-outline spacer
CONS={"p":"श्च","D":"ष्ठ","C":"ष्ट","E":"श्व","numbersign":"प्त","F":"स्न","paragraph":"ष्ट्व","Ntilde":"ल्ल","percent":"त्न","o":"श","at":"ञ्च","g":"द्द","W":"ङ्ख","T":"ञ्ज","Y":"ङ्घ","q":"ह्न","a":"ड्ड","i":"द्ब","underscore":"ट्ठ","e":"द्ग","circumflex":"ह्ण","b":"ड्ढ","h":"द्ध","X":"ङ्ग","m":"द्व","l":"द्य","guillemotright":"फ","ellipsis":"ढ","u":"ह्व","j":"द्भ","Q":"क्त","ae":"ङ","k":"द्म","d":"स्र","s":"ह्य","t":"ह्ल","asciicircum":"ट्ट","O":"ह्र","lozenge":"म","Ydieresis":"न","Atilde":"त","fl":"व","logicalnot":"प","quotesinglbase":"स","ydieresis":"य","OE":"द","ordmasculine":"द","guilsinglleft":"ल","exclamdown":"ज","ordfeminine":"ग","divide":"भ","oslash":"च","summation":"क","fraction":"र","pi":"ख","Otilde":"थ","oe":"ध","quoteright":"ब","periodcentered":"ष","guillemotleft":"ड","approxequal":"ट","copyright":"उ","germandbls":"इ","infinity":"ए","bullet":"अ","Delta":"ठ","M":"रू","L":"रु","trademark":"ऊ","acute":"ऋ","dotaccent":"ॐ","K":"्य","questiondown":"छ","N":"हृ","oacute":"—","breve":"ऽ","V":"ङ्क"}
STEM={"igrave":"च्च","icircumflex":"ज्ज","Ucircumflex":"न्न","atilde":"न","ecircumflex":"म","aring":"प","edieresis":"च","Udieresis":"ञ","Odieresis":"ज","acircumflex":"थ","eacute":"ब","Aring":"ख","egrave":"भ","plusminus":"ह","florin":"य","c":"ष","Adieresis":"क","agrave":"त","S":"स","Agrave":"ल","Ccedilla":"ग","radical":"व","daggerdbl":"श","aacute":"ण","ograve":"त्र","udieresis":"श्र","r":"ह्म","caron":"क्ष","adieresis":"ध","Eacute":"घ","ucircumflex":"त्त","currency":"झ","ocircumflex":"ज्ञ"}
HPAIR=None
HCONS="quotedblbase"   # -> ह ; Ocircumflex is its detached visual piece
BAR="Ecircumflex"
PRE={"Aacute":"ि","registered":"िं"}
POST={"Acircumflex":"ू","perthousand":"ु","Edieresis":"ी","Egrave":"ु","Ugrave":"ो","apple":"े","cent":"ं",
      "emdash":"ः","dotlessi":"ौ","degree":"ँ","Icircumflex":"ृ","Iacute":"ू","yen":"ं","tilde":"्","hungarumlaut":"्र","Ograve":"ै","product":"़","quoteleft":"े","ogonek":"्र"}
PUNCT={"H":"॥","endash":"।","period":".","hyphen":"-","parenleft":"(",
       "parenright":")","bracketleft":"[","bracketright":"]","exclamdown":"\u1e5b","asterisk":"*","exclam":"!","comma":",","space":" ","semicolon":";","question":"?","quotedblleft":"“","quotedblright":"”","Igrave":"र्",
       "zero":"०","one":"१","two":"२","three":"३","four":"४","five":"५",
       "six":"६","seven":"७","eight":"८","nine":"९"}
SKIP={"U","section","Ocircumflex"}
REPH="cedilla"
POSTBASE={"A":"्न"}   # a consonant drawn under the cluster
BARV={"Ugrave":"े","dotlessi":"ै"}  # bar+hook: after a BARE stem only the hook
REPH_I="Idieresis"   # reph + pre-posed i
REPH_ANUSVARA="Z"


def _dropped(g):
    """glyphs that occupy a slot but contribute nothing (spacers, CR line wraps)"""
    if g in SKIP: return True
    return g.startswith("?") and len(g)==3 and not 0x20<=int(g[1:],16)<0x7f

def decode(names):
    out=[]; i=0; n=len(names)
    pend_pre=None; lastc=None
    while i<n:
        g=names[i]
        vow=None
        if g in POSTBASE:                        # drawn under the cluster
            out.append(POSTBASE[g]); i+=1
            if pend_pre: out.append(pend_pre); pend_pre=None
            continue
        if g.startswith("?") and len(g)==3:      # code absent from /Differences
            b=int(g[1:],16)
            if 0x20<=b<0x7f: out.append(chr(b))      # plain ASCII digit/punctuation
            i+=1; continue                            # CR/LF: PageMaker line wrap, drop
        if g in SKIP: i+=1; continue
        if g==REPH_ANUSVARA:
            if lastc is not None: out.insert(lastc,"र्"); lastc=None
            out.append("ं"); i+=1; continue
        if g==REPH_I:
            if lastc is not None: out.insert(lastc,"र्"); lastc+=1
            else: out.append("र्")
            pend_pre="ि"; i+=1; continue
        if g==REPH and out and out[-1]=="इ":   # the same hook spells II after I
            out[-1]="ई"; i+=1; continue
        if g==REPH:
            if lastc is not None: out.insert(lastc,"र्"); lastc=None
            else: out.append("र्")
            i+=1; continue
        if g==HCONS: cons="ह"; i+=1
        elif g in CONS: cons=CONS[g]; i+=1
        elif g in STEM:
            cons=STEM[g]; i+=1; vow=None
            j=i                                   # zero-width spacers may intervene
            while j<n and _dropped(names[j]): j+=1
            if j<n and names[j]==BAR: i=j+1       # bar completes it -> full consonant
            elif j<n and names[j] in BARV:        # bar+hook: bar completes it, hook stays
                vow=BARV[names[j]]; i=j+1
            elif j<n and names[j] in POST and names[j]!="hungarumlaut" \
                 and POST[names[j]]!="\u094d": pass      # vowel sign -> full consonant
            else: cons=cons+"\u094d"             # bare -> half form (virama)
        elif g in PRE:
            pend_pre=PRE[g]; i+=1
            while i<n and names[i]=="hungarumlaut": out.append("्र"); i+=1
            continue
        elif g==BAR: out.append("ा"); i+=1; continue
        elif g in POST: out.append(POST[g]); i+=1; continue
        elif g in PUNCT: out.append(PUNCT[g]); i+=1; continue
        else: out.append(f"⟨{g}⟩"); i+=1; continue
        lastc=len(out); out.append(cons)
        while i<n and names[i]=="hungarumlaut":      # rakar binds before the i-matra
            out.append("्र"); i+=1
        if pend_pre:          # a rakar may arrive after the vowel signs; it still binds first
            j=i; held=[]
            while j<n and names[j] in POST and names[j]!="hungarumlaut": held.append(POST[names[j]]); j+=1
            if j<n and names[j]=="hungarumlaut" and held:
                out.append("्र"); out.append(pend_pre); out.extend(held)
                pend_pre=None; i=j+1
        if vow: out.append(vow); vow=None
        if pend_pre and not cons.endswith("\u094d") \
           and not (i<n and names[i] in POSTBASE):
            out.append(pend_pre); pend_pre=None
    s="".join(out)
    s=re.sub("\u094d{2,}","\u094d",s)
    s=s.replace("ाे","ो").replace("ाै","ौ").replace("ाॅ","ॉ")
    s=s.replace("अा","आ").replace("अे","ए").replace("अै","ऐ").replace("अो","ओ").replace("अौ","औ")
    s=s.replace("इी","ई").replace("उू","ऊ")
    return s

# ---------------------------------------------------------------- Nalanda ---
# Nalandatim / Nalandahel are NOT Devanagari: they are Roman transliteration
# faces (Times / Helvetica clones) carrying IAST diacritics in symbol slots.
# Most glyph names are the Latin letter itself; only the diacritics are parked.
# The same name means different things in the two families -- OE is "da" in
# Chanakya and "d-dot-under" here -- so a run must be split by font before it
# is decoded.
ROMAN = {
    "aring":"\u0101","Aring":"\u0100",            # a-macron
    "partialdiff":"\u012b","integral":"\u012a",   # i-macron
    "florin":"\u1e47",         # n-dot-under
    "paragraph":"\u1e63","registered":"\u1e62",   # s-dot-under
    "guilsinglleft":"\u015b","guilsinglright":"\u015a",   # s-acute
    "ae":"\u1e5b","OE":"\u1e0d","oe":"\u1e0c",   # r-dot-under, d-dot-under
    "cent":"\u1e6d","currency":"\u00f1","Delta":"\u1e45",
    "approxequal":"\u1e43","Agrave":"\u1e43","dieresis":"\u1e25",
    "igrave":"\u201c","icircumflex":"\u201d","edieresis":"\u2018",
    "iacute":"\u2019","oacute":"\u2014",
    "bracketleft":"[","bracketright":"]","exclamdown":"\u1e5b",
}
ROMAN_DIGITS = {"zero":"0","one":"1","two":"2","three":"3","four":"4",
                "five":"5","six":"6","seven":"7","eight":"8","nine":"9"}
ROMAN_PUNCT = {"space":" ","period":".","comma":",","hyphen":"-","colon":":",
    "semicolon":";","parenleft":"(","parenright":")","exclam":"!","question":"?",
    "quoteright":"\u2019","quoteleft":"\u2018","quotedblleft":"\u201c",
    "quotedblright":"\u201d","emdash":"\u2014","endash":"\u2013","slash":"/",
    "asterisk":"*","numbersign":"#","percent":"%","fi":"fi","fl":"fl","equal":"=",
}
# diacritics drawn BEFORE the letter they sit under
ROMAN_PRE = {("section","R"):"\u1e5a", ("degree","N"):"\u1e46",
             ("mu","u"):"\u016b",     ("ordfeminine","U"):"\u016a"}

ROMAN_MARK={"section":"\u0323","degree":"\u0323","mu":"\u0304","ordfeminine":"\u0304"}

def decode_roman(names):
    """A Nalanda (or plain Latin) run -> Unicode, IAST diacritics included."""
    out=[]; i=0; n=len(names)
    while i<n:
        g=names[i]
        if i+1<n and (g,names[i+1]) in ROMAN_PRE:
            out.append(ROMAN_PRE[(g,names[i+1])]); i+=2; continue
        if g in ROMAN_MARK:            # its letter is in the next run, or repeated
            out.append(ROMAN_MARK[g]); i+=1; continue
        if len(g)==1: out.append(g); i+=1; continue
        c=ROMAN.get(g) or ROMAN_DIGITS.get(g) or ROMAN_PUNCT.get(g)
        if c is not None: out.append(c); i+=1; continue
        if g.startswith("?") and len(g)==3:
            b=int(g[1:],16)
            if 0x20<=b<0x7f: out.append(chr(b))
            i+=1; continue
        out.append(f"\u27e8{g}\u27e9"); i+=1
    return "".join(out)

# Legacy Devanagari faces that share the Chanakya layout, and the Roman faces.
# Getting this wrong is the one error that is NOT loud: the wrong table yields
# confident nonsense rather than an unresolved marker, so the families are
# listed explicitly instead of guessed.
DEVANAGARI_FONTS = ("Chanakya", "Balram")
ROMAN_FONTS = ("Nalanda", "Helvetica", "Times", "Arial", "Courier")
# purely decorative faces: their glyphs carry no text and are dropped
ORNAMENT_FONTS = ("Dingbits", "Dingbats")

def family(basefont):
    if any(k in basefont for k in DEVANAGARI_FONTS): return "chanakya"
    if any(k in basefont for k in ROMAN_FONTS): return "nalanda"
    if any(k in basefont for k in ORNAMENT_FONTS): return "ornament"
    return "other"          # dingbats and ornaments: Latin names pass through,
                            # anything else surfaces as an unresolved marker

def decode_run(run):
    """run: [(basefont, glyphname), ...] -- split by font family, decode each
    with its own table.  A single line often switches between the two."""
    segs=[]
    for item in run:
        if isinstance(item,(tuple,list)): f,g=item
        else: f,g="/Chanakya",item      # a bare name list: Chanakya, as before
        fam=family(f)
        if segs and segs[-1][0]==fam: segs[-1][1].append(g)
        else: segs.append((fam,[g]))
    return "".join("" if fam=="ornament" else
                   decode(names) if fam=="chanakya" else decode_roman(names)
                   for fam,names in segs)


def main(argv):
    if not argv or argv[0] in ("-h","--help"): print(__doc__); return 0
    path=argv[0]; want=None; report="--report" in argv
    if "--pages" in argv: want={int(x) for x in argv[argv.index("--pages")+1].split(",")}
    pages=PdfReader(path).pages
    seen=0; unknown={}
    for pi,pg in enumerate(pages,1):
        if want and pi not in want: continue
        print(f"\n=== page {pi} ===")
        for r in page_runs(pg):
            s=decode_run(r); seen+=len(r)
            for g in re.findall(r"⟨(\w+)⟩",s): unknown[g]=unknown.get(g,0)+1
            print(s)
    if report:
        print(f"\n--- {seen} glyphs, {sum(unknown.values())} unresolved "
              f"({len(unknown)} distinct)", file=sys.stderr)
        if unknown: print("    "+json.dumps(unknown,ensure_ascii=False), file=sys.stderr)
    return 0

if __name__=="__main__": sys.exit(main(sys.argv[1:]))
