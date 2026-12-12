import html, http.cookiejar, os, re, ssl, time, unicodedata, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
try:
    from mcp.server.mcpserver import MCPServer as S
except ImportError:
    from mcp.server.fastmcp import FastMCP as S
mcp = S("normattiva-diretto")
UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"
OK = ("www.normattiva.it", "www.brocardi.it", "brocardi.it", "www.gazzettaufficiale.it", "leggi.alumbria.it")
REG = {"umbria": "https://leggi.alumbria.it"}  # altre regioni: aggiungere banca dati e host di rete
ATTI = {"cp": "regio.decreto:1930-10-19;1398:1", "cpp": "decreto.del.presidente.della.repubblica:1988-09-22;447",
  "cc": "regio.decreto:1942-03-16;262:2", "tulps": "regio.decreto:1931-06-18;773:1", "reg_tulps": "regio.decreto:1940-05-06;635:1",
  "l895_1967": "legge:1967-10-02;895", "l497_1974": "legge:1974-10-14;497", "l110_1975": "legge:1975-04-18;110",
  "l689_1981": "legge:1981-11-24;689", "l394_1991": "legge:1991-12-06;394", "l157_1992": "legge:1992-02-11;157",
  "dlgs527_1992": "decreto.legislativo:1992-12-30;527", "dlgs204_2010": "decreto.legislativo:2010-10-26;204",
  "dlgs8_2016": "decreto.legislativo:2016-01-15;8", "dlgs104_2018": "decreto.legislativo:2018-08-10;104",
  "dl123_2023": "decreto.legge:2023-09-15;123", "dl23_2026": "decreto.legge:2026-02-24;23", "tua": "decreto.legislativo:2006-04-03;152", "dlgs152_2006": "decreto.legislativo:2006-04-03;152",
  # edilizia, urbanistica, paesaggio (sigle alias: tue = T.U. edilizia, cbcp = Codice beni culturali e paesaggio)
  "dpr380_2001": "decreto.del.presidente.della.repubblica:2001-06-06;380", "tue": "decreto.del.presidente.della.repubblica:2001-06-06;380",
  "dlgs42_2004": "decreto.legislativo:2004-01-22;42", "cbcp": "decreto.legislativo:2004-01-22;42",
  "dpr31_2017": "decreto.del.presidente.della.repubblica:2017-02-13;31", "l1150_1942": "legge:1942-08-17;1150",
  "dm1444_1968": "decreto.ministeriale:1968-04-02;1444", "l47_1985": "legge:1985-02-28;47",
  "dl269_2003": "decreto.legge:2003-09-30;269", "dlgs222_2016": "decreto.legislativo:2016-11-25;222",
  "dl69_2024": "decreto.legge:2024-05-29;69", "l241_1990": "legge:1990-08-07;241"}
CTX = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
OP = urllib.request.build_opener(urllib.request.ProxyHandler(), urllib.request.HTTPSHandler(context=CTX),
  urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
NOTA = ("\n---\nNOTA: su Normattiva le modifiche non incorporate stanno nelle note 'AGGIORNAMENTO (n)';"
  " le parti tra (( )) sono aggiunte in conversione. Ricostruire il testo vigente applicando le note.")
def get(url, data=None):
    if urllib.parse.urlparse(url).hostname not in OK:
        raise ValueError("dominio non ammesso")
    err = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": UA, "Accept-Language": "it-IT"})
            with OP.open(req, timeout=45) as r:
                return r.geturl(), r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")
        except Exception as e:
            err = e
    raise RuntimeError(f"download fallito {url}: {err}")
def testo(p):
    t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", p)
    t = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h\d>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\n\s*\n+", "\n", re.sub(r"[ \t\r\f\v]+", " ", t)).strip()
def ritaglia(t, art):
    n = re.sub(r"(?i)^art\.?\s*", "", art).strip()
    b = re.match(r"\d+", n)
    suf = n[b.end():].strip(" -") if b else ""
    lab = f"Art. {b.group(0) if b else n}" + (f"-{suf}" if suf else "")
    i = next((t.find(c) for c in (lab, lab.replace("-", " "), lab.replace("-", "")) if t.find(c) >= 0), -1)
    if i < 0: return None
    m = re.compile(r"\n\s*(?:articolo precedente\s*\n\s*)?(?:articolo successivo\s*\n\s*)?nascondi\s*\n\s*Approfondimenti").search(t, i)
    return t[i:m.start() if m else len(t)].strip()
@mcp.tool()
def atti_noti() -> dict:
    """Sigle di atto utilizzabili in normattiva_articolo, con URN Normattiva."""
    return ATTI
@mcp.tool()
def normattiva_articolo(atto: str, articolo: str, vigenza: str | None = None) -> str:
    """Testo ufficiale di un articolo da Normattiva con note di AGGIORNAMENTO.
    atto: sigla (vedi atti_noti: cp, tulps, reg_tulps, l110_1975...) o URN dopo 'urn:nir:stato:'.
    articolo: es. '4', '20-bis'. vigenza: AAAA-MM-GG facoltativa."""
    urn = ATTI.get(atto.strip().lower(), atto.strip())
    a = re.sub(r"(?i)^art\.?\s*", "", articolo).replace("-", "").replace(" ", "").lower()
    url = "https://www.normattiva.it/uri-res/N2Ls?urn:nir:stato:" + urn + "~art" + a + (f"!vig={vigenza}" if vigenza else "")
    pagina = get(url)[1]
    corpo = ritaglia(testo(pagina), articolo)
    if corpo is None:  # atti lunghi (es. D.Lgs. 42/2004): la pagina e' solo l'indice, l'articolo si carica a parte
        corpo = da_indice(pagina, articolo, vigenza)
    return f"FONTE: {url}\n\n" + corpo + NOTA
def nd(x): return re.sub(r"[\s\-]+", " ", x.lower()).replace("quattuor", "quater").strip()
def da_indice(pagina, articolo, vigenza):
    n = re.sub(r"(?i)^art\.?\s*", "", articolo).strip().lower()
    b = re.match(r"\d+", n)
    if not b: return f"Articolo {articolo} non trovato."
    voluto = nd(b.group(0) + " " + n[b.end():])  # es. "29 quaterdecies": come lo chiama Normattiva nella riga 'descrizione'
    versioni = {}  # sotto-articolo -> (versione piu' alta = testo vigente, link)
    for l in re.findall(r"atto/caricaArticolo\?[^\"' <]*", pagina):
        l = html.unescape(l)
        if f"art.idArticolo={b.group(0)}&" not in l: continue
        sub, ver = (int(re.search(rf"art\.{k}=(\d+)", l).group(1)) for k in ("idSottoArticolo", "versione"))
        if sub not in versioni or ver > versioni[sub][0]: versioni[sub] = (ver, l)
    for sub in sorted(versioni):  # si accetta solo l'articolo la cui descrizione coincide: mai un articolo diverso
        t = testo(get("https://www.normattiva.it/" + versioni[sub][1])[1])
        d = re.search(r"descrizione:\s*([^\n]*)", t)
        if not d or nd(d.group(1)) != voluto: continue
        vig = re.search(r"Testo in vigore dal:[^\n]*", t)
        m, k = re.search(r"\n\s*(?:Articolo|Art\.)\s+\d", t), re.search(r"aggiornamenti all'articolo[^\n]*\n", t)
        inizio = m.start() if m else (k.end() if k else 0)
        avviso = ("(Atto lungo: testo vigente caricato dall'indice; il parametro 'vigenza' non e' applicato. "
          "Per versioni storiche usare il link FONTE su Normattiva.)\n" if vigenza else "")
        return avviso + (vig.group(0) + "\n" if vig else "") + t[inizio:][:15000].strip()
    return f"Articolo {articolo} non trovato nell'atto."
@mcp.tool()
def brocardi_articolo(fonte: str, numero: str) -> str:
    """Testo vigente e massime da Brocardi. fonte: cp, cpp, cc, cpc, tulps, camb, strada, tuel, tued... numero: '697', '20 bis'."""
    d = urllib.parse.urlencode({"numero": numero.replace("-", " "), "codice": fonte}).encode()
    return brocardi_pagina(*get("https://www.brocardi.it/articolo.php", d))
def brocardi_pagina(url: str, pagina: str | None = None) -> str:
    p = pagina or get(url)[1]
    tit = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", p)
    k = p.find('class="corpoDelTesto')
    c = p[p.rfind("<div", 0, k):] if k > 0 else p
    j = c.find('id="footer"')
    c = c[:j] if j > 0 else c
    return f"FONTE: {url.split('?')[0]}\n\n" + (testo(tit.group(1)) + "\n\n" if tit else "") + testo(c)[:20000]
mcp.tool()(brocardi_pagina)
@mcp.tool()
def legge_regionale(regione: str, numero: str, anno: str, articolo: str | None = None) -> str:
    """Testo vigente di una legge regionale dalla banca dati dell'Assemblea legislativa (regioni: vedi REG, ora 'umbria').
    numero/anno: es. '14', '1994'. articolo facoltativo: es. '39', '8 bis'. Senza articolo: indice e testo (max 30000 car.)."""
    base = REG[regione.strip().lower()]
    p = get(base + "/leggi_02.php", urllib.parse.urlencode({"nLegge": numero, "anno": anno}).encode())[1]
    m = re.search(r"atto\.php\?id=(\d+)", p)
    if not m: return f"Legge regionale {regione} n. {numero}/{anno} non trovata"
    url = f"{base}/atto.php?id={m.group(1)}&v=FI,SA,TE,IS,VE,RA,MM&m=5"
    t = testo(get(url)[1])
    if articolo:
        a = re.escape(re.sub(r"(?i)^art(icolo)?\.?\s*", "", articolo).strip().upper()).replace("\\ ", "\\s*")
        i = re.search(rf"(?m)^\s*(?:ARTICOLO|Art\.) {a}\s*$", t)
        j = re.search(r"(?m)^\s*\[?\s*(?:ARTICOLO|Art\.) \d", t[i.end():]) if i else None
        t = t[i.start():i.end() + (j.start() if j else 20000)] if i else f"Articolo {articolo} non trovato.\n" + t[:3000]
    if not articolo and (k := t.find("LEGGE REGIONALE n.")) > 0: t = t[k:]  # toglie il menu del sito
    return f"FONTE: {url}\n(testo multivigente: i numeri tra [ ] sono note di modifica)\n\n" + t[:30000]
_ELENCO, _TESTI = {}, {}
def norm(x): return "".join(c for c in unicodedata.normalize("NFD", x.lower()) if unicodedata.category(c) != "Mn")
def elenco_regionale(base):
    c = _ELENCO.get(base)
    if c and time.time() - c[0] < 86400: return c[1]
    p = get(base + "/leggi_02.php")[1]
    righe = []
    for tr in re.findall(r"(?is)<tr>(.*?)</tr>", p):
        td = re.findall(r"(?is)<td[^>]*>(.*?)</td>", tr)
        if len(td) < 3: continue
        num, data = testo(td[0]), testo(td[1])
        a = re.search(r"/(\d{4})$", data)
        if not (a and num.isdigit()): continue
        l = re.search(r"href=['\"]?(atto\.php\?id=\d+[^ '\">]*|mostra_atto_stampabile\.php\?file=[^ '\">]+)", td[2])
        righe.append({"numero": num, "anno": int(a.group(1)), "data": data, "titolo": testo(re.sub(r"(?is)<a .*?</a>", "", td[2])),
          "url": base + "/" + html.unescape(l.group(1)) if l else None})
    _ELENCO[base] = (time.time(), righe)
    return righe
def testo_legge(url):
    if url not in _TESTI: _TESTI[url] = testo(get(url)[1])
    return _TESTI[url]
@mcp.tool()
def cerca_leggi_regionali(parole: str, regione: str = "umbria", anno_da: int | None = None, anno_a: int | None = None,
                          nel_testo: bool = False) -> str:
    """Ricerca per parola chiave tra le leggi regionali (la ricerca del sito e' guasta: qui si legge l'elenco ufficiale).
    parole: tutte devono comparire (senza accenti/maiuscole), es. 'paesaggio tutela'. anno_da/anno_a: filtro facoltativo.
    nel_testo=False: cerca nei TITOLI (veloce). nel_testo=True: cerca nel TESTO vigente delle leggi, con articolo e brano
    (lento: richiede un intervallo di al massimo 80 leggi, quindi indicare anno_da/anno_a). Poi usare legge_regionale per l'articolo."""
    base = REG[regione.strip().lower()]
    w = [norm(x) for x in parole.split() if x.strip()]
    if not w: return "Indicare almeno una parola."
    ok = [r for r in elenco_regionale(base) if (anno_da is None or r["anno"] >= anno_da) and (anno_a is None or r["anno"] <= anno_a)]
    if not nel_testo:
        tr = [r for r in ok if all(x in norm(r["titolo"]) for x in w)]
        righe = [f"L.R. {r['numero']}/{r['anno']} ({r['data']}) - {r['titolo'][:220]}" for r in tr[:100]]
        return f"{len(tr)} leggi con tutte le parole nel titolo" + (" (mostrate le prime 100)" if len(tr) > 100 else "") + ":\n" + "\n".join(righe)
    cand = [r for r in ok if r["url"]]
    if len(cand) > 80:
        return f"{len(cand)} leggi nell'intervallo: troppe per la ricerca nel testo (max 80). Restringere anno_da/anno_a."
    def vaglia(r):
        try: t = testo_legge(r["url"])
        except Exception as e: return r, None, str(e)[:80]
        n = norm(t)
        if not all(x in n for x in w): return r, None, None
        i = max(n.find(" ".join(w)), n.find(w[0]) if n.find(" ".join(w)) < 0 else -1)
        art = re.findall(r"\b(?:ARTICOLO|Art\.)\s+(\d+(?:\s*-?\s*(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies))?)", t[:i])
        return r, (art[-1] if art else "?", re.sub(r"\s+", " ", t[max(0, i - 120):i + 200])), None
    with ThreadPoolExecutor(8) as ex: esiti = list(ex.map(vaglia, cand))
    trov = [(r, h) for r, h, e in esiti if h]
    err = [r for r, h, e in esiti if e]
    out = [f"L.R. {r['numero']}/{r['anno']} - {r['titolo'][:140]}\n   art. {h[0]}: ...{h[1]}..." for r, h in trov]
    return (f"{len(trov)} leggi su {len(cand)} esaminate contengono tutte le parole:\n" + "\n".join(out)
      + (f"\n\n{len(err)} leggi non scaricate (riprovare)." if err else ""))[:30000]
if __name__ == "__main__":
    mcp.run()
