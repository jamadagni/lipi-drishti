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
    res=pg["/Resources"]["/Font"]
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
CONS={"percent":"त्न","o":"श","at":"ञ्च","g":"द्द","W":"ङ्ख","T":"ञ्ज","Y":"ङ्घ","q":"ह्न","a":"ड्ड","i":"द्ब","underscore":"ट्ठ","e":"द्ग","circumflex":"ह्ण","b":"ड्ढ","h":"द्ध","X":"ङ्ग","m":"द्व","l":"द्य","guillemotright":"फ","ellipsis":"ढ","u":"ह्व","j":"द्भ","Q":"क्त","ae":"ङ","k":"द्म","d":"स्र","s":"ह्य","t":"ह्ल","asciicircum":"ट्ट","O":"ह्र","lozenge":"म","Ydieresis":"न","Atilde":"त","fl":"व","logicalnot":"प","quotesinglbase":"स","ydieresis":"य","OE":"द","ordmasculine":"द","guilsinglleft":"ल","exclamdown":"ज","ordfeminine":"ग","divide":"भ","oslash":"च","summation":"क","fraction":"र","pi":"ख","Otilde":"थ","oe":"ध","quoteright":"ब","periodcentered":"ष","guillemotleft":"ड","approxequal":"ट","copyright":"उ","germandbls":"इ","infinity":"ए","bullet":"अ","Delta":"ठ","M":"रू","L":"रु","trademark":"ऊ","acute":"ऋ","dotaccent":"ॐ","K":"्य","questiondown":"छ","N":"हृ","oacute":"—","breve":"ऽ","V":"ङ्क"}
STEM={"Ucircumflex":"न्न","atilde":"न","ecircumflex":"म","aring":"प","edieresis":"च","Udieresis":"ञ","Odieresis":"ज","acircumflex":"थ","eacute":"ब","Aring":"ख","egrave":"भ","plusminus":"ह","florin":"य","c":"ष","Adieresis":"क","agrave":"त","S":"स","Agrave":"ल","Ccedilla":"ग","radical":"व","daggerdbl":"श","aacute":"ण","ograve":"त्र","udieresis":"श्र","r":"ह्म","caron":"क्ष","adieresis":"ध","Eacute":"घ","ucircumflex":"त्त","currency":"झ","ocircumflex":"ज्ञ"}
HPAIR=None
HCONS="quotedblbase"   # -> ह ; Ocircumflex is its detached visual piece
BAR="Ecircumflex"
PRE={"Aacute":"ि","registered":"िं"}
POST={"perthousand":"ु","Edieresis":"ी","Egrave":"ु","Ugrave":"ो","apple":"े","cent":"ं",
      "emdash":"ः","dotlessi":"ौ","degree":"ँ","Icircumflex":"ृ","Iacute":"ू","yen":"ं","tilde":"्","hungarumlaut":"्र","Ograve":"ै","product":"़","quoteleft":"े","ogonek":"्र"}
PUNCT={"H":"॥","endash":"।","period":".","hyphen":"-","parenleft":"(",
       "parenright":")","bracketleft":"[","bracketright":"]","asterisk":"*","exclam":"!","comma":",","space":" ","semicolon":";","question":"?","quotedblleft":"“","quotedblright":"”","Igrave":"र्",
       "zero":"०","one":"१","two":"२","three":"३","four":"४","five":"५",
       "six":"६","seven":"७","eight":"८","nine":"९"}
SKIP={"U","section","Ocircumflex"}
REPH="cedilla"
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
        if pend_pre and not cons.endswith("\u094d"):
            out.append(pend_pre); pend_pre=None
    s="".join(out)
    s=re.sub("\u094d{2,}","\u094d",s)
    s=s.replace("ाे","ो").replace("ाै","ौ").replace("ाॅ","ॉ")
    s=s.replace("अा","आ").replace("अे","ए").replace("अै","ऐ").replace("अो","ओ").replace("अौ","औ")
    s=s.replace("इी","ई").replace("उू","ऊ")
    return s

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
            r=[g[1] if isinstance(g,(tuple,list)) else g for g in r]
            s=decode(r); seen+=len(r)
            for g in re.findall(r"⟨(\w+)⟩",s): unknown[g]=unknown.get(g,0)+1
            print(s)
    if report:
        print(f"\n--- {seen} glyphs, {sum(unknown.values())} unresolved "
              f"({len(unknown)} distinct)", file=sys.stderr)
        if unknown: print("    "+json.dumps(unknown,ensure_ascii=False), file=sys.stderr)
    return 0

if __name__=="__main__": sys.exit(main(sys.argv[1:]))
