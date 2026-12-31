"""Le filet final, version rivale. Une seule lecture, la meme pour les deux textes : chacun devient une suite de « dires » normalises
(nombre+unite, heure, date, jour, mois, nom, lien, code), puis on compare des ensembles.
  - ce qui est abandonne (« 15 euh non 18 ») est compte a part : absent, c'est bien ; present sans la valeur gardee, c'est une faute ;
  - trois forces : « sur » (exige), « doute » (il doit rester au moins une des valeurs en balance), « mou » (sert d'appui, jamais exige) ;
  - dans le doute, silence. Aucune IA, aucun effacement, quelques millisecondes.
faits(msg, lang)  examiner(msg, texte, lang) -> {'perdus','inventes'}  choisir(msg, versions, lang) -> indice  passer(msg, texte, doutes, lang) -> (texte, doutes)"""
import re, sqlite3, difflib, unicodedata
from collections import namedtuple
from functools import lru_cache
from pathlib import Path
from noms import PRENOMS, VILLES, DOUBLES, PIEGES, MEMES
_ICI = Path(__file__).resolve().parent
Fait = namedtuple("Fait", "nature valeur forme position abandonne")
class _Plie(dict):                                                                           # sans accents ni majuscules, meme longueur : les places restent justes
    def __missing__(s, c): d = unicodedata.normalize("NFD", chr(c).lower()); s[c] = r = d[0] if d else chr(c); return r
_T = _Plie({ord(a): b for a, b in zip("’‘`´œŒæ\u00a0\u202f\u2009–—", "''''ooa   --")})
def cle(x): return x.translate(_T)
S = lambda x: frozenset(x.split())

# ---------- le dictionnaire : seulement pour savoir si un mot existe ----------
@lru_cache(2)
def _base(l):
    for d in (_ICI.parent/"dictionnaire", _ICI.parent.parent/"dictionnaire"):
        if (d/f"{l}.db").exists(): return sqlite3.connect((d/f"{l}.db").resolve().as_uri()+"?mode=ro", uri=True, check_same_thread=False)
@lru_cache(20000)
def _fiche(w, l):
    """(natures, lemmes) : une seule lecture du disque par mot et par langue."""
    b = _base(l); R = b.execute("select distinct nature, lemme from m where cle=?", (w,)).fetchall() if b else [("noun", "")]; return frozenset(n for n, _ in R), frozenset(cle(x) for _, x in R if x)
def natures(w, l): return _fiche(w, l)[0]
def connu(w): return bool(natures(w, "fr") or natures(w, "en"))
VIDES = S("""priori a ai aie ait as au aux avec avait avaient avais avoir avons avez ont ayant ce ces cet cette ca c d l j m n s t qu y dans de des du donc dont elle elles en entre es est et eu eux fait faire fais faut font il ils j'ai je la le les leur leurs lui ma mais me mes meme moi mon ne ni nos notre nous on ou par pas plus pour pr qd que qui quoi sa sans se sera serai seront serait ses si soit son sont sous sur ta te tes toi ton tous tout toute toutes tres tu un une va vais vas vers veux veut voudrais vos votre vous vont etre ete etait suis es sommes etes c'est cest y'a ya chez comme comment aussi alors bon bref euh ben bah hein genre voila voir quand ou oui non puis apres avant deja encore enfin fin juste ici tel tels chaque chacun peu trop bien peux peut doit dois jveux veuille merci stp svp salut tiens
a an and are as at be been but by can can't could did do does doing don't dont down for from get gets give go goes going gonna gotta got had has have having he he's her here hers him his how i i'm im i've i'd i'll if in into is it it's its just like me more most my need needs no nor not of off oh ok okay on one or our out over please pls she she's should so some still than that that's the their them then there there's these they they're this those to too um up us uh very wait want wanna wants was we we're were what when where which who whom will with without would yeah yes you your yours u ur n also thing things stuff anyway well right way know
parce because cause cuz car puisque about see talk visit visiter bosser travailler love loves adore adores aime aiment aimes like likes enjoy enjoys never everybody everyone everything someone nobody touche change modifie leave surtout veux please maybe peut-etre really actually finally keep garde tell dis moi donne explique plan planifie prepare organise aide help add ajoute mets met mettre put use utilise faut il est sera make fais write ecris""")
_ART = S("le la les l un une des du de d the a an my mon ma mes ton ta tes son sa ses his her our notre nos votre vos your their leur leurs cette ce cet ces this that these those i you we they he she it je tu il elle on ils elles nous vous au aux chaque every each j'ai who qui to")

# ---------- 1. les nombres en lettres : la grammaire est dans l'expression, le calcul est simple ----------
_V = {w: i for i, w in enumerate("zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split())} | {"une": 1, "vingt": 20, "vingts": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "septante": 70, "huitante": 80, "octante": 80, "nonante": 90}
_V |= {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {w: 10*i for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)} | {"fourty": 40}
_x = r"[ -]"; _u = "un|une|deux|trois|quatre|cinq|six|sept|huit|neuf"; _t = "dix[ -](?:sept|huit|neuf)|dix|onze|douze|treize|quatorze|quinze|seize"
_d = rf"(?:quatre[ -]vingts?(?:{_x}(?:{_t}|{_u}))?|soixante{_x}(?:et{_x})?(?:{_t})|(?:vingt|trente|quarante|cinquante|soixante|septante|huitante|octante|nonante)(?:{_x}et{_x}une?|{_x}(?:{_u}))?|{_t}|zero|{_u})"
_c = rf"(?:(?:(?:deux|trois|quatre|cinq|six|sept|huit|neuf)[ -])?cents?(?:{_x}{_d})?|{_d})"
_FR = rf"(?:(?:{_c}{_x})?mille(?:{_x}{_c})?|{_c})"
_u = "one|two|three|four|five|six|seven|eight|nine"; _d = rf"(?:(?:twenty|thirty|fou?rty|fifty|sixty|seventy|eighty|ninety)(?:{_x}(?:{_u}))?|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|zero|{_u})"
_c = rf"(?:(?:{_u}|a|an|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen)[ -]hundred(?:(?: and| n)?{_x}{_d})?|{_d})"
_EN = rf"(?:(?:{_c}|a){_x}thousand(?:,? ?(?:and )?{_c})?|{_c})"
_LETS = [re.compile(rf"(?<![\w'-])(?:{_G})(?![\w])(?!-(?:on|to|of|by|la|vous|moi|en)\b)") for _G in (_FR, _EN)]
def _lettres(t):
    """Les nombres en lettres ; « six thousand one hundred » se lit en anglais, « six mille » en francais : la plus longue lecture gagne."""
    M = sorted((m for r in _LETS for m in r.finditer(t)), key=lambda m: (m.start(), -m.end())); fin = -1
    for m in M:
        if m.start() >= fin: fin = m.end(); yield m
#(?!-(?!vous|je|moi|nous|ce|la|day|hour|minute|week|page|year|month|person|minut|inch|part|step|point|star|player|man|word|second|mile|foot|bed|room|people|storey|story)[a-z])", re.I)
_W = "|".join(w for w in _V if len(w) > 2)
def _calcul(x):
    tot = cur = 0
    for w in re.findall(r"[a-z]+", x):
        if w in ("cent", "cents", "hundred"): cur = max(cur, 1)*100
        elif w in ("mille", "thousand"): tot += max(cur, 1)*1000; cur = 0
        elif w == "vingts" or w == "vingt" and cur % 100 == 4: cur += 76 if cur % 100 == 4 else 20
        elif w in _V: cur += _V[w]
    return tot+cur
_CHI = re.compile(r"(?:(?<![a-z\d_])|(?<=\dh)|(?<=\dx)|(?<=\d×))(?<!\d[.,])(?:[1-9]\d{0,2}(?:[ .,']\d{3}){1,4}(?![\d])(?![ .,']\d{3}(?!\d))|\d+(?:[.,]\d+)?)")
_TEL = re.compile(r"(?<![\w.])(?:\+\d{1,3}[ .-]?|\(?0)\d{1,3}\)?(?:[ .-]?\d{2,4}){2,5}(?![\w])|(?<![\w.])\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?!\w)")

# ---------- 2. les unites : famille, facteur vers l'unite de base ----------
UNI = {}
for ligne in """argent € 1|€ euro euros eur e
argent $ 1|$ dollar dollars buck bucks usd
argent £ 1|£ quid pound pounds gbp livre livres
argent chf 1|chf franc francs balles_ch
argent ? 1|balles balle boules
duree s 1|s sec secs seconde secondes second seconds
duree min 60|min mins minute minutes mn minuts
duree h 3600|h hr hrs hour hours heure heures
duree j 86400|j jour jours day days
duree sem 604800|semaine semaines week weeks wk wks sem
age mois 1|mois month months
age an 12|an ans annee annees year years yr yrs piges
poids g 1|g gr gramme grammes gram grams
poids kg 1000|kg kgs kilo kilos kilogramme kilogrammes kilogram kilograms
poids lb 453.6|lb lbs
poids t 1000000|tonne tonnes ton tons
long mm 1|mm
long cm 10|cm centimetre centimetres centimeter centimeters
long m 1000|m metre metres meter meters
long km 1000000|km kms kilometre kilometres kilometer kilometers borne bornes
long mi 1609344|mile miles
long in 25.4|inch inches pouce pouces
part % 1|% pourcent percent
oct mo 1|mo mb mega megas
oct go 1000|go gb gig gigs giga gigas
oct to 1000000|to tb tera teras
vol cl 1|cl
vol l 100|l litre litres liter liters
vol ml 0.1|ml
vol gal 378.5|gallon gallons
surf m2 1|m2 m²
surf ha 10000|hectare hectares
surf ft2 0.0929|sqft
pt pt 1|point points pts""".splitlines():
    a, b = ligne.split("|"); f, u, k = a.split(); UNI.update({w: (f, u, float(k)) for w in b.split()})
_UNIT = re.compile(r"[ -]?(pour ?cents?\b|per ?cent\b|metres? carres?|square (?:met(?:er|re)s?|feet)|[a-z]+²?2?|[€$£%])(?!['\w])")
_COURT = S("e s h j g l m to go an mo")
def _unite(t, j):
    """(unite, fin) juste apres un nombre."""
    if (m := re.match(r"\.[-]|\.-", t[j:j+2])): return UNI["chf"], j+2
    m = _UNIT.match(t, j)
    if not m: return None, j
    w = m[1]; colle = t[j:j+1] == w[0]
    if re.match(r"pour ?c|per ?c", w): return UNI["%"], m.end()
    if w.startswith(("metre carre", "metres carre", "square m")): return UNI["m2"], m.end()
    if w == "square feet": return UNI["sqft"], m.end()
    if w not in UNI or w in ("e", "to", "j", "s", "an", "mo") and not colle and not (w in ("an", "to", "mo", "s", "j") and re.match(r" (?:de|d'|of)\b|[.,;)\n]|$", t[m.end():]) and w != "to") and w != "s" : return None, j
    if w == "go" and re.match(r" (?:to|and|in|back|for|on|up|out|home)\b", t[m.end():]): return None, j
    return UNI[w], m.end()

# ---------- 3. les dates ----------
JOURS = {w: i for i, L in enumerate(("lundi lundis monday mondays mon", "mardi mardis tuesday tuesdays tue tues", "mercredi mercredis wednesday wednesdays wed", "jeudi jeudis thursday thursdays thu thurs thur", "vendredi vendredis friday fridays fri", "samedi samedis saturday saturdays sat", "dimanche dimanches sunday sundays sun")) for w in L.split()}
JFLOU = S("mon tue wed thu fri sat sun tues thur thurs")
JFR = {w: i for i, w in enumerate("lun mar mer jeu ven sam dim".split())}                     # abreges ambigus : seulement dans une plage, pres d'une heure ou a plusieurs
MOIS = {w: i for i, L in enumerate(("janvier january jan janv", "fevrier february feb fev fevr", "mars march mar", "avril april apr avr", "mai may", "juin june jun", "juillet july jul juil", "aout august aug", "septembre september sept sep", "octobre october oct", "novembre november nov", "decembre december dec"), 1) for w in L.split()}
MFLOU = S("jan feb fev mars march mar avr apr may jun jul dec sep oct nov sept aug mai")
_JM = "|".join(sorted(JOURS, key=len, reverse=True)); _MM = "|".join(sorted(MOIS, key=len, reverse=True))
_MOIS = re.compile(rf"(?<![\w'-])(?:{_MM})(?![\w-])"); _JOUR = re.compile(rf"(?<![\w-])(?:{_JM})(?![\w-])")
_JA = "|".join(JFR)+"|"+_JM; _PLAGE = re.compile(rf"(?<![\w-])({_JA})\.? ?(?:-|a|au|to|thru|through|until|till|/|jusqu'a|jusqu'au|ou|et|or|and) ?({_JA})(?![\w-])"); _JAB = re.compile(rf"(?<![\w'-])({'|'.join(JFR)})(?![\w'-])")
_JJMM = re.compile(r"(?<![\w/.,-])(\d{1,2})[/](\d{1,2})(?:/(?:19|20)?\d{2})?(?![\w/])")
_LONGS = [w for w in list(JOURS)+list(MOIS) if len(w) > 4 and not w.endswith(("is", "ys", "es"))]
@lru_cache(4096)
def _coquille(w):
    """« samdi », « dimanch », « setpembre » : un jour ou un mois mal ecrit. Appui seulement."""
    if len(w) < 5 or w in MOIS or w in JOURS: return None
    m = difflib.get_close_matches(w, _LONGS, 1, .8); return m[0] if m and m[0][0] == w[0] and not connu(w) else None

# ---------- 4. ce qui se recopie tel quel ----------
_EXT = "py|pyw|js|ts|tsx|jsx|json|html|css|md|txt|csv|tsv|xlsx?|docx?|pptx?|pdf|png|jpe?g|gif|svg|webp|mp[34]|wav|mov|zip|exe|bat|sh|ps1|lua|cs|cpp|java|php|rb|rs|sql|db|ya?ml|toml|ini|env|log|lock|blend|fbx|psd|rbxl"
_BRUT = re.compile(r"(?P<lien>https?://[^\s<>»\"`]+|www\.[^\s<>»\"`]+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?<![\w@./\\])[a-z][\w-]*(?:\.[\w-]+)*\.(?:com|fr|ch|org|net|io|gg|app|dev|be|uk|de|eu|co|tv)\b(?!\()(?:/[^\s<>»\"`]*)?)"
    rf"|(?P<chemin>\b[a-z]:[\\/][^\s,;»\"`]+|(?<![\w/<])(?:~|\.{{1,2}})?/[\w.-]+(?:/[\w.-]*)+|\b[\w-]+/[\w-]+/[\w./-]*\w|(?<![\w/])[\w/-]+(?:\.[\w-]+)*\.(?:{_EXT})\b(?!\())"
    r"|(?P<code>\b[a-z_]\w*(?:\.\w+)*\(\)|\b[a-z]+(?:_\w+)+\b|(?<![\w-])--[a-z][\w-]+|(?<![\w&])#(?:[a-z]\w+|[0-9a-f]{6}\b))", re.I)
_CHAMEAU = re.compile(r"\b[a-z]+(?:[A-Z][a-z0-9]+)+\b|\b(?:[A-Z][a-z0-9]+){1,4}(?:Error|Exception)\b")
_CMD = re.compile(r"(?<!\w)(?:(?:npm|yarn|pnpm|npx) (?:run |install |i )?[\w@/.-]+|git (?:push|pull|commit|clone|checkout|merge|rebase|reset|add|status|stash)(?: (?:origin|--?[\w-]+))*(?: [\w./-]+)?|python3? [\w./-]+\.py(?: --?[\w-]+)*|pytest(?: -\w+ \w+)?|pip install [\w.-]+|cargo (?:build|run|test|check|install|add|new)|docker(?:-compose| compose)? (?:run|build|up|down|ps|pull|push|stop|start|logs|exec)|kubectl (?:get|apply|delete|logs|describe)(?: [\w-]+)?)")
_colle = lambda x: re.sub(r"[^a-z0-9]", "", re.sub(r"https?://|\bwww\.", "", cle(x)))
_REF = re.compile(r"(?<![\w.,-])[a-z]{1,6}-?\d+[a-z]{0,3}(?!\w)")                             # B12, v2, mp3, H264 : pas des nombres

# ---------- 5. la lecture : la meme pour le message et pour le texte ----------
class Dire:
    __slots__ = "k v u i j force lettres suite g".split()
    def __init__(s, k, v, i, j, u=None, force="sur", lettres=False): s.k, s.v, s.i, s.j, s.u, s.force, s.lettres = k, v, i, j, u, force, lettres; s.suite = ""; s.g = None
    def __repr__(s): return f"{s.k}:{s.v}{'/'+str(s.u[1] if isinstance(s.u, tuple) else s.u) if s.u else ''}{'' if s.force == 'sur' else '~'+s.force}"
_NOMSUITE = re.compile(r"(?:(?: (?:petits?|petites?|grands?|grandes?|big|small|new|points de|de)(?= ))? ?-?| d')([a-z]{3,})")
_IDEM = S("un une one a an")
_TITRE = re.compile(r"\b(?:MM?|[Mm]rs?|Ms|[Mm]me|[Mm]lle|[Dd]r)\.(?= \w)")                  # « Could you tell Mrs. Abernathy that... » : ce point ne finit pas une phrase
class Lu:
    def __init__(s, x):
        x = _TITRE.sub(lambda m: m[0][:-1]+" ", x)                                          # meme longueur : les places restent justes
        s.x = x; s.t = t = cle(x); s.D = D = []; masque = list(t); s.colle = None; pris = []
        def cacher(i, j):
            for q in range(i, j): masque[q] = "\x01"
            pris.append((i, j))
        for r, k0 in ((_BRUT, None), (_CMD, "code"), (_CHAMEAU, "code")):
            cible = "".join(masque) if pris else t
            for m in r.finditer(x if r is not _CMD else cible):
                if "\x01" in cible[m.start():m.end()]: continue
                i, j = m.span(); k = k0 or m.lastgroup
                while x[j-1] in ".,;:!?)'" and not x[i:j].endswith("()"): j -= 1
                if r is _CHAMEAU and cle(m[0]) in ("iphone", "ipad", "ios", "youtube", "tiktok", "ebay", "macbook"): continue
                if k == "chemin" and re.fullmatch(r"[\w]+(?:/[\w]+)+", x[i:j]) and x[i:j].count("/") < 2: continue
                D.append(Dire(k, _colle(x[i:j]), i, j)); cacher(i, j)
        for m in _TEL.finditer("".join(masque)):
            c = re.sub(r"\D", "", m[0])
            if 9 <= len(c) <= 14: D.append(Dire("tel", c, *m.span())); cacher(*m.span())
        t = s.m = "".join(masque); H = []
        for m in _JJMM.finditer(t):
            a, b = int(m[1]), int(m[2])
            if 1 <= a <= 31 and 1 <= b <= 12 or 1 <= a <= 12 and 1 <= b <= 31:
                if re.search(r"\b(?:note|sur|score|ratio) $", t[:m.start()]) or m[0] == "24/7": continue
                D.append(Dire("d", (a, b), m.start(), m.end())); H.append(m.span())
        libre = lambda i, j: not any(a < j and i < b for a, b in H)
        s.refs = {q for m in _REF.finditer(t) for q in re.findall(r"\d+", m[0])}
        N = [(m.start(), m.end(), m[0], False) for m in _CHI.finditer(t) if libre(*m.span())]
        N += [(m.start(), m.end(), m[0], True) for m in _lettres(t) if (m[0] not in _IDEM or m[0] in ('one', 'une', 'un') and re.match(r" (?:heures?(?! de)|o'?clock|(?:[a-z]+teen|[a-z]+ty|ten)(?:[ -][a-z]+)? ?[ap]\.? ?m)\b| ?[ap]\.? ?m\b", t[m.end():])) and libre(*m.span())]
        N = [q for q in N if not (q[2] == "sept" and (re.match(r" (?:the )?\d{1,2}(?:st|nd|rd|th)?(?![\d\w:]| ?h\b)", t[q[1]:]) or re.search(r"\b(?:on|by|in|until|since|late|early|mid|before|after) $", t[:q[0]])))]     # « on sept 6 » : septembre
        N.sort(); s._nombres(t, N); s._echelle(t); s._jours(t); s._noms(x, t); D.sort(key=lambda d: (d.i, d.j))
        for d in D:
            if d.k in ("nb", "h") and (m := _NOMSUITE.match(t, d.j)) and m[1] not in VIDES: d.suite = m[1] if "œ" not in (z := x[m.start(1):m.end(1)].lower()) else cle(z.replace("œ", "oe"))
    def _nombres(s, t, N):
        D = s.D; k = 0; pris = set()
        while k < len(N):
            i, j, w, let = N[k]; k += 1
            if i in pris: continue
            nx = N[k] if k < len(N) else None; force = "sur"
            if let: v = float(_calcul(w))
            else:
                c = w
                if re.fullmatch(r"[1-9]\d{0,2}(?:[ .,']\d{3})+", c): v = float(re.sub(r"\D", "", c))
                elif re.fullmatch(r"\d{1,2}\.\d{2}", c) and re.match(r" ?[ap]\.? ?m\b", t[j:]): v = float(c.split(".")[0]); nx = (j-2, j, c[-2:], False); j = j-3
                else: v = float(c.replace(",", "."))
            # --- une heure ?
            entier = v == int(v) and v <= 24; z = t[j:nx[0]] if nx else None; mn = None; ap = None; fin = j; h = False
            if entier:
                vn = (_calcul(nx[2]) if nx[3] else float(nx[2]) if re.fullmatch(r"\d+", nx[2]) else 99) if nx else 99
                deux = nx and (nx[3] or len(nx[2]) == 2) and vn < 60
                if deux and re.fullmatch(r" ?(?:heures?|h|:|\.) ?(?:et )?", z) and not (z.rstrip().endswith("et") and re.match(r" ?(?:h|heures?|:)(?![a-z'])", t[nx[1]:])) and not (z.strip() == "." and not re.match(r" ?[ap]\.? ?m\b", t[nx[1]:])): h, mn, fin = True, int(vn), nx[1]
                elif deux and z in (" ", "-") and (let or nx[3]) and re.match(r" ?[ap]\.? ?m\b", t[nx[1]:]): h, mn, fin = True, int(vn), nx[1]
                if h: pris.add(nx[0]); m = re.match(r" ?(?:min(?:utes?)?|mn)\b", t[fin:]); fin += m.end() if m and ":" not in z else 0
                elif (m := re.match(r" ?(?:heures?|h|o'?clock)(?![\w'])", t[j:])): h, mn, fin = True, 0, j+m.end(); q = re.match(r" et (?:demie?|quart)\b| moins le quart\b", t[fin:]); v, mn, fin = (v-(q[0][1] == "m"), 30 if "dem" in q[0] else 45 if "moins" in q[0] else 15, fin+q.end()) if q else (v, 0, fin)
                if (m := re.match(r" ?([ap])(?:\. ?m\b\.?|m\b)", t[fin:])) and (v <= 12 or h): h, mn, ap, fin = True, mn or 0, m[1], fin+m.end()
                if (m := re.search(r"\b(half past|quarter past|quarter to) $", t[max(0, i-15):i])): h = True; mn = {"half past": 30, "quarter past": 15}.get(m[1], 45); v -= m[1] == "quarter to"; i -= len(m[0])
            if h:
                v = int(v)+12 if ap == "p" and v < 12 else 0 if ap == "a" and v == 12 else int(v); D.append(Dire("h", (v, mn), i, fin, "p" if v > 12 or ap == "p" else ap)); continue
            # --- une date ?
            if v == int(v) and 1 <= v <= 31:
                m = re.match(rf" ?(?:er|e|st|nd|rd|th|eme|ieme)?(?: of)? ?-?({_MM}|[a-z]{{5,10}})\b", t[j:])
                mo = m and (MOIS.get(m[1]) or MOIS.get(_coquille(m[1]) or "")) if m and not (m[1] == "mar") else None
                if mo: D.append(Dire("d", (int(v), mo), i, j+m.end())); continue
                m = re.search(rf"\b({_MM}) (?:the )?$", t[max(0, i-16):i])
                if m and not (m[1] in ("mars", "mai", "avril", "juin") and not re.match(r"[ ,.;\n]|$", t[j:])) and v == int(v): D.append(Dire("d", (int(v), MOIS[m[1]]), i-len(m[0]), j+(2 if re.match(r"(?:st|nd|rd|th)\b", t[j:]) else 0))); continue
            if not let and v == int(v) and v < 30 and (m := re.match(r" ?m ?(\d\d)(?!\d)", t[j:])):                                                       # « 1m78 », « 1 m 78 » : 1,78 metre
                D.append(Dire("nb", v+int(m[1])/100, i, j+m.end(), UNI["m"])); pris |= {n[0] for n in N if j < n[0] < j+m.end()}; continue
            # --- un nombre et son unite
            if (m := re.match(r" ?(\(k\)|k|mille|thousand|grand|millions?|mils?|mio|milliards?|billions?)(?!\w)", t[j:])) and not (m[1] == "grand" and not re.match(r"[ .,;]*(?:$|\n|[.,;])", t[j+m.end():])): v *= 1e3 if m[1] in ("(k)", "k", "mille", "thousand", "grand") else 1e6 if m[1] in ("mil", "mils", "mio") or m[1][:7] == "million" else 1e9; j += m.end(); let = False
            u, fin = _unite(t, j)
            if not u and i and (m := re.search(r"([€$£]) ?$", t[max(0, i-2):i])): u = UNI[m[1]]; i -= len(m[0])
            if u and u[1] == "m" and re.match(r" (?:de|d') ?(?:vues|abonnes)", t[fin:]): u = None
            if u and u[1] in ("min", "h") and v == int(v) and nx and not nx[3] and re.fullmatch(r"\d\d", nx[2]) and int(nx[2]) < 60 and re.fullmatch(r" (?:et |and )?", t[fin:nx[0]]) and not _unite(t, nx[1])[0]: v += int(nx[2])/60; fin = nx[1]; pris.add(nx[0])      # « 1 min 30 », « 1 hour 30 » : une seule duree (28/12)
            elif u and u[1] in ("min", "h") and v == int(v) and nx and nx[3] is False and re.fullmatch(r" (?:et |and )?", t[fin:nx[0]]) and (y := _unite(t, nx[1]))[0] and y[0][1] == {"min": "s", "h": "min"}[u[1]]: v += float(nx[2].replace(",", "."))/60; fin = y[1]; pris.add(nx[0])      # « 2 min 15 s »
            if let and not u:
                ap_ = t[j:j+14]; av = t[max(0, i-9):i]
                if w in ("neuf", "a hundred", "cent", "mille", "hundred", "thousand", "cents") and not re.match(r" [a-z]{3,}s\b| (?:au lieu|pas|plutot|instead|not|au total)\b", ap_) and not re.search(r"\b(?:finalement|sera|sommes|plutot) $", t[max(0, i-12):i]) or v <= 3 and (re.search(r"\b(?:les|the|both|ces|these|of|des|mes|my|tous|nos|our|ses|entre) $", av) or re.match(r" (?:secs?|secondes?|seconds?|mots?|words?|trucs?|things?|bouts?|doigts?|pas(?! (?:\d|"+_W+r")))\b", ap_)) or w == "zero" or w == "second": force = "mou"
            if re.match(r" ?[x*] ?\d", t[j:]) or not let and re.match(r"(?:e|eme|ieme|st|nd|rd|th|er)\b", t[j:]) and not u: pass
            if u and u[1] == "€" and t[j:j+1] == "e" and (t[j+1:j+2].isalpha() is False) and v <= 12 and not re.match(r"e(?:\W*$|[,.;\n]| (?:pour|par|max|chacun|le|la|de|et|each|per)\b)", t[j:]): u = None      # « 4e etage »
            if u and u[1] in ("s", "min") and v <= 10 and re.search(r"\b(?:arrive|attends?|wait|hold on|hang on|spam|maman|papa|mom|dad|brb)\b[^.,;\n]{0,12}$", t[max(0, i-24):i]) or u and u[1] in ("s", "min") and v <= 10 and bool(re.match(r"[ ,]*(?:j'arrive|jarrive|attends|wait|i'm coming|im coming|stp maman)\b", t[fin:])): force = "mou"
            if not let and re.match(r"[.)] ", t[j:]) and re.search(r"(?:^|\n) *$", t[:i]): force = "puce"
            D.append(Dire("nb", v, i, max(j, fin), u, force, let))
        for m in re.finditer(r"\b(?:une? )?demi[- ]heure|\bhalf an? hour|\bhalf-hour", t): D.append(Dire("nb", 30., m.start(), m.end(), UNI["min"]))
        for r, v, w in ((r"\bhalf a year\b|\b(?:une )?demi[- ]annee\b", 6., "mois"), (r"\b(?:une?|1) an(?:nee)? et demie?\b|\ba year and a half\b", 18., "mois"), (r"\ban hour and a half\b", 90., "min"), (r"\b(?:une|1) minute et demie\b|\ba minute and a half\b", 90., "s"), (r"\b(?:une|1) (?:minute|mn|min) trente\b", 90., "s")):
            for m in re.finditer(r, t): D[:] = [d for d in D if not (m.start() <= d.i and d.j <= m.end())]; D.append(Dire("nb", v, m.start(), m.end(), UNI[w]))
        for m in re.finditer(r"\b(?:midi|noon)\b(?! trente)", t): D.append(Dire("h", (12, 0), m.start(), m.end(), "p", "sur" if re.search(r"\b(?:a|at|vers|by|de|to|from) $", t[:m.start()]) else "mou"))
        for m in re.finditer(r"\b(?:minuit|midnight)\b", t): D.append(Dire("h", (0, 0), m.start(), m.end(), "a", "mou"))
        for m in re.finditer(r"\b(dizaine|douzaine|quinzaine|vingtaine|trentaine|quarantaine|cinquantaine|centaine|dozen|fortnight|couple|paire|pair|both|twice|double|duo|trio|deuxieme|troisieme|(?:quatr|cinqu|six|sept|huit|neuv|dix)ieme|fourth|fifth|sixth|seventh|eighth|ninth|tenth|premiere?|first|second|third|seule?|single|once|demie?|half|moitie|quart|quarter)s?\b", t):
            v = {"dizaine": 10, "douzaine": 12, "quinzaine": 15, "vingtaine": 20, "trentaine": 30, "quarantaine": 40, "cinquantaine": 50, "centaine": 100, "dozen": 12, "fortnight": 14, "trio": 3, "quatrieme": 4, "cinquieme": 5, "sixieme": 6, "septieme": 7, "huitieme": 8, "neuvieme": 9, "dixieme": 10, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "troisieme": 3, "third": 3, "premier": 1, "premiere": 1, "first": 1, "seul": 1, "seule": 1, "single": 1, "once": 1, "demi": .5, "demie": .5, "half": .5, "moitie": .5, "quart": .25, "quarter": .25}.get(m[1], 2); D.append(Dire("nb", float(v), m.start(), m.end(), None, "mou"))
        for m in re.finditer(r"\b(?:une?|one|a|an) (?:seconde|minute|heure|jour|semaine|mois|an|second|hour|day|week|month|year)\b", t): D.append(Dire("nb", 1., m.start(), m.end(), UNI[m[0].split()[-1]], "mou"))
    def _echelle(s, t):
        """« from 2.1 to 2.6 million », « 2.1 mil to 2.6 » : l'echelle vaut pour les deux."""
        N = [d for d in s.D if d.k == "nb"]
        for a, b in zip(N, N[1:]):
            if b.i-a.j < 9 and re.fullmatch(r" ?(?:to|a|and|et|,? then|puis|-) ?[$€£]?", t[a.j:b.i]):
                for g, p in ((a, b), (b, a)):
                    if g.v >= 1e6 > 1e3 > p.v and not p.suite and re.search(r"m", t[g.i:g.j]) and not (p.u and p.u[0] != "argent"): p.v = round(p.v*1e6, 2)
    def _jours(s, t):
        D = s.D; O = [(d.i, d.j) for d in D if d.k == "d"]; libre = lambda m: not any(a < m.end() and m.start() < b for a, b in O)
        for m in _JOUR.finditer(t):
            if m[0] not in JFLOU or re.match(r"[ ,.]*\d", t[m.end():]) and m[0] != "mon": D.append(Dire("j", JOURS[m[0]], m.start(), m.end()))
            elif m[0] in ("thurs", "thur", "tues", "wed", "fri"): D.append(Dire("j", JOURS[m[0]], m.start(), m.end(), None, "mou"))
        deja = {d.i for d in D if d.k == "j"}
        for m in _PLAGE.finditer(t):
            for g in (1, 2):
                if m.start(g) not in deja and m[1] != m[2]: deja.add(m.start(g)); D.append(Dire("j", JFR.get(m[g], JOURS.get(m[g])), m.start(g), m.end(g)))
        A = [m for m in _JAB.finditer(t) if m.start() not in deja]; net = [m for m in A if re.match(r"\.? ?(?:a )?\d", t[m.end():])]
        if net or len(deja) > 1:
            for m in A: D.append(Dire("j", JFR[m[1]], m.start(), m.end(), None, "sur" if m in net and m[1] not in ("jeu", "sam") or len(net) > 1 and m in net else "mou"))
        plus = any(d.k == "j" for d in D)
        for m in A if not (net or len(deja) > 1) else []:
            if plus or m[1] in ("lun", "mar", "ven", "dim"): D.append(Dire("j", JFR[m[1]], m.start(), m.end(), None, "mou"))
        for m in _JOUR.finditer(t):                                                          # « 7 am tue », « sunday or mon » : ambigu, donc simple appui
            if m[0] in JFLOU and not any(d.k == "j" and d.i == m.start() for d in D) and (m[0] != "mon" or plus and re.search(r"\b(?:or|and|to|on|by|next|until|,) ?$", t[:m.start()])): D.append(Dire("j", JOURS[m[0]], m.start(), m.end(), None, "mou"))
        for m in _MOIS.finditer(t):
            if libre(m) and m[0] not in ("mar",): D.append(Dire("mo", MOIS[m[0]], m.start(), m.end(), None, "sur" if m[0] not in MFLOU or m[0] in ("mars", "mai") and re.search(r"\b(?:en|fin|debut|mi|mois de|depuis|avant) ?-?$", t[:m.start()]) or m[0] in ("march", "may") and re.search(r"\b(?:in|by|since|until|late|early|mid|end of) $", t[:m.start()]) else "mou"))
        for m in re.finditer(r"(?<![\w'-])[a-z]{5,10}(?![\w'-])", t):
            if m[0][0] in "ljmvdstfwaon" and (q := _coquille(m[0])): D.append(Dire("j" if q in JOURS else "mo", JOURS.get(q, MOIS.get(q)), m.start(), m.end(), None, "mou"))
        s.weekend = bool(re.search(r"\bweek-?ends?|\bwe\b", t))
    def _noms(s, x, t):
        """Un nom : prenom ou lieu connu, ou majuscule en milieu de phrase. Un message tout en majuscules ne prouve rien."""
        cris = sum(c.isupper() for c in x) > .4*sum(c.isalpha() for c in x); D = s.D; vu = set()
        W = [(m[0] if "œ" not in (z := x[m.start():m.end()]).lower() else cle(z.lower().replace("œ", "oe")), m.start(), m.end()) for m in re.finditer(r"[a-z\u00df-\u024f]+", s.m)]; s.W = W; occupe = {q for d in D if d.k in ("j", "mo", "d") for q in range(d.i, d.j)}
        for k, (w, i, j) in enumerate(W):
            if i in vu or i in occupe or i and s.m[i-1] == "\x01": continue
            deux = w+" "+W[k+1][0] if k+1 < len(W) and t[j:W[k+1][1]] in (" ", "-") else ""; maj = x[i].isupper() and not cris
            if deux in DOUBLES: D.append(Dire("nom", deux, i, W[k+1][2])); vu.add(W[k+1][1]); continue
            debut = not i or not re.search(r"\b(?:m|mr|mrs|ms|mme|dr|st|ste|prof)\. $", t[max(0, i-6):i]) and bool(re.search(r"(?:^|[.!?:\n»«\"(*•]|- ) *[\"«'(-]* *$", s.m[max(0, i-6):i])); g = w in PRENOMS or w in VILLES
            if g and w not in PIEGES and (len(w) > 3 or maj or re.search(r"\b(?:avec|with|chez|pour|for|et|and|a|to|appelle|called) $", t[max(0, i-24):i])): D.append(Dire("nom", w, i, j, None, "sur", not maj))
            elif g and maj and not debut: D.append(Dire("nom", w, i, j))
            elif maj and not debut and len(w) > 2 and w not in VIDES: D.append(Dire("nom", w, i, j, None, "mou"))      # nom inconnu : on verra au moment de comparer
            elif len(w) > 3 and w not in VIDES and re.search(r"\b(?:avec|with|chez|appelle|called|named|appele) $", t[max(0, i-24):i]) and not re.match(r"['-]", t[j:]) and not connu(w): D.append(Dire("nom", w, i, j, None, "mou", True))
def _g(w): return MEMES.get(w, {w})
_lire = lru_cache(64)(Lu)

# ---------- 6. memes valeurs ? ----------
def _nb(v): return str(int(v)) if v == int(v) else str(v)
def _unites_ok(a, b):
    return a is None or b is None or a[:2] == b[:2] or a[0] == b[0] == "argent" and "?" in (a[1], b[1]) and not {a[1], b[1]} & {"$", "£"}
def egal(a, b, serre=False):
    """a et b disent-ils la meme chose ? serre : une unite presente d'un seul cote ne passe pas."""
    if a.k == b.k:
        if a.k == "nb":
            if a.v == b.v: return _unites_ok(a.u, b.u) and not (serre and (a.u is None) != (b.u is None))
            return bool(a.u and b.u and a.u[0] == b.u[0] != "argent" and abs(a.v*a.u[2]-b.v*b.u[2]) <= .001*a.v*a.u[2])
        if a.k == "h": return a.v[1] == b.v[1] and a.v[0] % 12 == b.v[0] % 12 and not (a.u and b.u and a.u != b.u)
        if a.k == "d": return a.v == b.v or a.v == b.v[::-1]
        if a.k == "nom": return a.v == b.v or a.v in _g(b.v) or a.v.replace("-", " ") == b.v
        if a.k in ("lien", "chemin", "code"): return a.v in b.v or b.v in a.v
        return a.v == b.v
    if a.k == "nb": a, b = b, a
    if b.k == "nb":
        if a.k == "h":
            if b.u is None: return a.v[1] == 0 and (b.v == a.v[0] or b.v <= 12 and a.v[0] % 12 == b.v % 12) and (not b.suite or b.suite in _ADV)
            return b.u[0] == "duree" and a.v[0]*3600+a.v[1]*60 == b.v*b.u[2]
        if a.k == "d": return b.v == a.v[0] and b.u is None
        return False
    if a.k == "mo": a, b = b, a
    return a.k == "d" and b.k == "mo" and b.v in a.v

# ---------- 7. les changements d'avis : ce qui se lit entre deux valeurs de meme nature ----------
_F = r"(?:euh+|heu|ah|oh|uh|um|hmm+|hum|mais|but|bon|ok|bah|ben|hein|hey|c'est|cest|ce sera|c'etait|it's|its|it is|it was|that's|en|a|le|la|les|l'|the|on|at|by|for|to|de|des|d'|du|pour|par|vers|avec|avc|with|from|chez|mets|mettez|met|put|make|do|say|dis|disons|ou|or|et|and|je|j'|i|im|i'm|moi|autant|que|ce|lundi prochain|genre|like|enfin|deja|fin|donc|so|the one|one|celui|voire|du coup|stp|please|mieux|better|dire|vaut|veux|want|need|faut|il|y a|aura|will be|be|then|alors|puis|is|est|n|sont|are|fait|m'?|me)"
_R = r"(?:non|nan+|nn|nope|nah|naw|no|enfin|pardon|sorry|oups+|oops+|plutot|rather|finalement|finally|actually|actualy|acctually|en faite?|wait|attends?|attendez|hold up|hol up|hold on|scratch that|scratch|strike that|make that|correction|rectification|erratum|i mean|i meant|meant|je voulais dire|je veux dire|voulais dire|my bad|my mistake|(?:je )?(?:me|m) suis tromp\w+|jme suis tromp\w+|je me trompe|i was wrong|got that wrong|je dis (?:des betises|n'importe quoi|de la merde)|n'importe quoi|erreur|instead|change to|changed to|changer? (?:en|pour)|laisse tomber|never ?mind|nvm|oublie|forget (?:that|it)|qu'est[ -]ce que je dis|what am i saying|allez|swap for|corrige)"
_C = r"(?:(?:et |mais |and |but |surtout )?(?:pas|not)|et non|et pas|and not|plutot que|rather than|au lieu de?|instead of|a la place de?|et plus|no longer)"
_Z = re.compile(rf"(?:{_F} )*{_R}(?: (?:{_F}|{_R}))*"); _ZC = re.compile(rf"(?:{_F} )*?{_C}(?: {_F})*"); _ZF = re.compile(rf"(?:{_F})?(?: {_F})*")
_LEAD = re.compile(rf"((?:[a-z'-]+ ){{1,3}}?)((?:{_F} )*{_R}(?: (?:{_F}|{_R}))*)")
_NIE = re.compile(rf"(?:\b(?:pas|not|j'ai dit|jai dit|i said|je disais|j'avais dit|oublie|forget|laisse tomber|drop|plus|no longer|surtout pas)(?: {_F})* ?)$")
_ATT = re.compile(r"\W*(?:wait|attends?|attendez)(?: (?:for|another|encore))?\W*")
_PLUS = re.compile(r"(?:\d[\d.,]*\W?(?:[a-z€$%]+)?|\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|(?:mon|tues|wednes|thurs|fri|satur|sun)day))\W+plus (?:(?:le|la|les|the|a|on|de|un|une) )?$")
_SUITE = re.compile(r"(?: (?:soir|matin|midi|aprem|apres-midi|morning|evening|night|afternoon))?[ ,]*(?:plutot|instead|en vrai|en fait|en realite|actually|finalement|a la place)\b(?! que| of)")
_APRES = re.compile(rf"(?: [a-z]+){{0,3}}[ ,.…-]*(?:(?:euh|ah|oh|uh|um|hmm|actually|actualy|en fait|well) )*(?:(?:non|nan|nn|naw|nah|nope|no|hold up|hol up|oups|oops|attends|wait|scratch that)(?:[,.…]| (?:oublie|forget|laisse|en fait|chaque|make it|mets|j'ai|jai|je|on|c'est|i|let|each|actually|attends|wait|plutot|trop|too|that'?s|it'?s)\b))")
_EVOQUE = re.compile(r"\b(?:(?:on|j'|j|je|tu|il|elle|i|we|you|he|she) ?(?:avait|avais|ai|had) (?:dit|mis|pense|said)|(?:he|she|they|il|elle|voisin\w*|boss|chef\w*|mari|femme|mere|pere|mom|dad|wife|husband) (?:said|says|a dit|dit|disait|disent)|j'?hesit\w+|je pensais|jpensais|je pense|i (?:thought|was thinking|was gonna)|au (?:debut|depart)|at first|before it was|avant c'etait|c'etait|it was|used to be)\b[^.;\n\d]{0,24}$")
_net = lambda z: re.sub(r"\s+", " ", re.sub(r"[,.;:!?()…\n\"«»-]+", " ", z)).strip()
def _compat(a, b):
    if a.k == b.k == "nb": return not (a.u and b.u and a.u[0] != b.u[0] and {a.u[0], b.u[0]} != {"duree", "age"})
    return a.k == b.k or {a.k, b.k} <= {"h", "nb"} and _nu(a) and _nu(b) or {a.k, b.k} <= {"d", "nb"} and _nu(a) and _nu(b) or {a.k, b.k} <= {"d", "mo"} or {a.k, b.k} == {"d", "j"}
def _nu(a): return a.k != "nb" or a.u is None and a.v <= 31
@lru_cache(20000)
def _racine(w):
    if len(w) > 3 and w[-1] in "sx": w = w[:-1]
    return w[:-1] if len(w) > 4 and w[-1] == "e" else w
_ADV = S('maintenant now max maxi maximum minimum mini environ plutot instead total chacun each today demain tomorrow tout everyone lol stp')
def _memechose(a, b): return b.suite in _ADV or a.suite in _ADV or not a.suite or not b.suite or _racine(a.suite) == _racine(b.suite)
@lru_cache(64)
def message(x):
    """Le message lu, et pour chaque dire : garde (sur), abandonne, ou en balance (doute). g : le dire qui le remplace."""
    L = Lu(x); t = L.m; D = [d for d in L.D if d.force != "puce"]
    V = [d for d in D if d.force == "sur" or d.k == "nom"]
    V.sort(key=lambda d: d.i)
    gagne = set()
    for passe, n, a in [(p, n, a) for p in (1, 2) for n, a in enumerate(V)]:
        suivants = [b for b in V[n+1:n+4] if _compat(a, b) and b.i >= a.j and b.i-a.j < 70 and b.force != 'abandonne'][:1]
        nie = not _PLUS.search(t[max(0, a.i-32):a.i]) and not re.search(r"\b(?:mais|but) (?:pas|not) (?:avec|with)\b[^,.]*$", t[max(0, a.i-32):a.i]) and bool(_NIE.search(t[max(0, a.i-32):a.i])) and not re.search(r"\b(?:donc|alors|so|du coup)\b[^,.]{0,12}$", t[max(0, a.i-24):a.i]) and not re.search(r"\b(?:pas|not) (?:plus|moins|more|less|avant|before)\b[^,.]*$", t[max(0, a.i-32):a.i])
        if passe == 2 and a.force == "sur" and a.k in ("nb", "h", "d", "j") and (_APRES.match(t[a.j:a.j+50]) and not re.search(r"invers|other way|swap|opposite|contraire|vice", t[a.j:a.j+50]) and not re.match(r"[^,.;]*\b(?:non|no) (?:negociable|remboursable|joke|rush|serieux)", t[a.j:a.j+50]) and not (suivants and _Z.fullmatch(_net(t[a.j:suivants[0].i]))) or _EVOQUE.search(t[max(0, a.i-45):a.i])):
            a.force = "doute"; a.g = suivants[0] if suivants and _APRES.match(t[a.j:a.j+50]) else None
            if not suivants or _compat(a, suivants[0]) and suivants[0].k == a.k: continue
        if not suivants:
            if a.k == "j" and re.search(r"(?:,|\b(?:mais|but|et|and)) (?:pas|not) (?:le|les|on) $", t[:a.i]) and not any(d.k == "j" for d in V[:n]): continue      # « pas le dimanche » : une exclusion, pas une correction
            if passe == 2 and nie and a.force == "sur" and a.k != "nom" and not re.search(r"\b(?:touche|oublie|forget|change|modifie|don't|dont|do not) ", t[max(0, a.i-40):a.i]): a.force = "doute"
            continue
        b = suivants[0]; brut = t[a.j:b.i]
        dedans = [d for d in V if d.k not in (a.k, b.k) and a.j <= d.i and d.j <= b.i]
        for d in dedans: brut = brut.replace(t[d.i:d.j], ' ', 1)
        if egal(a, b): continue
        z = _net(brut); ap = t[b.j:b.j+26]
        if a.force in ("abandonne", "doute") and a.g: continue
        if a.k == b.k == "nom" and "\n" in brut and len(z) > 30: continue
        if "\x01" in z: continue
        abandon = None; fort = _Z.fullmatch(z) and not (_ATT.fullmatch(z) and re.search(r'(?:wait|attend\w*) (?:(?:for|another|encore) )?$', brut) and a.k == b.k == 'nb' and a.u and b.u and a.u[0] == b.u[0] == 'duree'); contraste = _ZC.fullmatch(z)
        if nie and (re.search(r"\b(?:mais|but|c'est|it's|its)\b", brut) or re.fullmatch(r" ?, ?(?:(?:the|le|la|les|l'|a|on|at|en) ?)?", brut) or re.search(r"\b(?:oublie|forget|laisse tomber|drop)\b", t[max(0, a.i-32):a.i])) and (_ZF.fullmatch(z) or fort): abandon = a, b
        elif contraste and not (z.startswith("non ") and fort): abandon = b, a
        elif passe == 1 or id(b) in gagne: continue
        elif any(egal(b, d) and d.k == b.k for d in V[:n]) and (re.search(r"\b(?:pour|for|oublie|forget|laisse tomber|drop|j'ai dit|i said)\b", z) or re.match(rf"[ ,.]*(?:{_F} )*{_R}\b", t[b.j:b.j+40])): continue                          # « 7 personnes... 5 jours, ah non pour 7 c'est 3 » : 7 est rappele, il ne corrige pas 5
        elif re.match(r"[ ,]*(?:ca me va|ca suffi\w*|ca ira|c'est bon|c'est ok|is fine|is ok|works|will do|is enough)\b", ap) and _ZF.fullmatch(z): a.force = "doute"; a.g = b; continue
        elif fort:
            if re.search(r"\b(?:enfin|et|and)\b", z) and any(egal(b, d) and d.k == b.k for d in V[:n]): a.force = "doute"; continue      # « lundi mercredi vendredi, enfin mercredi j'ai dentiste » : on revient sur mercredi
            if re.search(r"\benfin\b|\bfinally\b", z) and re.match(r" (?:pour|for|si|if|chez|quand|when) ", ap): a.force = "doute"; continue
            if z in ("no", "no the", "no a") and L.t and re.match(r" ?[a-z]", ap) and a.suite: continue
            abandon = a, b
        elif not dedans and (m := _LEAD.fullmatch(z)) and (a.k in ("nb", "h", "nom", "j", "d")) and _memechose(a, b) and not set(m[1].split()) & {"negociable", "remboursable", "non"} and not re.search(r"\b(?:pas|not|et|and)\b", m[1]) and (len(m[1].split()) == 1 or a.k != "nb" or not b.suite or a.suite): abandon = a, b
        elif a.k == b.k and re.search(rf"[,.;…\n] *(?:{_F} )*{_R}(?: (?:{_F}|{_R}))* $", brut) and (a.k != "nb" or a.u and b.u and a.u[:2] == b.u[:2]): a.force = "doute"; a.g = b; continue
        elif _SUITE.match(ap) and len(z.split()) < 9 and not any(b.j <= d.i < b.j+28 and _compat(b, d) for d in V if d is not b): a.force = "doute"; a.g = b; continue
        elif (_ZF.fullmatch(z) and re.search(r"\b(?:euh|heu|uh|um|hmm|ah|oh)\b|^$", z) or z == "") and re.match(r"[ ,]*(?:plutot|instead|a la place|du coup non|en fait|rather)\b(?! que| than)", ap) and brut.strip(" ,.-\n…") != "et": abandon = a, b
        elif (m := re.fullmatch(rf"((?:[a-z']+ ){{1,2}}){_C}(?: {_F})*", z)) and a.k == b.k and (_memechose(a, b) and b.suite and a.suite) and "avec" not in z and "with" not in z: abandon = b, a
        if not abandon: continue
        o, g = abandon
        if passe == 1: gagne.add(id(g))
        if o.force == "mou" and o.k != "nom": continue
        o.force = "abandonne"; o.g = g
        if g.force == "abandonne": g.force = "sur"
        if o.k == g.k == "nb":                                                                # « 15 non 18 euros », « 15 euros non 18 » : l'unite ne se dit qu'une fois
            if o.u and not g.u: g.u = o.u
            elif g.u and not o.u: o.u = g.u
    _explique(V, t)
    # la valeur abandonnee redite plus loin (« oublie 15, mets 18 ») emporte la premiere fois ou elle a ete dite
    for a in [d for d in V if d.force == "abandonne"]:
        M = [d for d in V if d is not a and d.force == "sur" and d.i < a.i and d is not a.g and egal(d, a) and a.k == d.k]
        if len(M) == 1 or M and all(_memechose(M[0], q) for q in M): 
            for d in M: d.force = "abandonne"; d.g = a.g; (a.g and a.g.k == "nb" and a.g.u is None and setattr(a.g, "u", d.u) if d.k == "nb" else None)
        elif M:
            for d in M: d.force = "doute"
    for a in [d for d in V if d.force == "abandonne" and d.k != "nom"]:                       # « lundi, non mardi, lundi c'est ferie » : la valeur ecartee peut etre expliquee ensuite
        for d in V:
            if d.i > a.i and d.force == "sur" and d is not a.g and d.k == a.k and egal(d, a) and (d.k != "nb" or not d.suite or not a.suite or _memechose(a, d)): d.force = "doute"
    for a in [d for d in V if d.force == "doute" and d.k == "j"]:                             # « ce dimanche, attends dimanche c'est ferme, samedi » : les deux dimanches tombent ensemble
        for d in V:
            if d.k == "j" and d.v == a.v and d.force == "sur" and not any(x.g is d for x in V): d.force = "doute"
    # « 45 a 60 minutes », « 8 ou 10 jours » : la premiere valeur prend l'unite de la seconde
    N = [d for d in V if d.k == "nb"]
    for a, b in zip(N, N[1:]):
        if a.u is None and b.u and re.fullmatch(r" ?(?:a|to|ou|or|et|and|-|voire|maybe|jusqu'a|max|par|x|,|/) ?", t[a.j:b.i]): a.u = b.u
    L.V = V; L.termes = _termes(L); L.interdits = _interdits(L); L.inverse = _inverse(L); return L

_OBST = re.compile(r"\b(?:(?:peu[tx]|peuvent|pouvai[st]|va|marche|ira|vient|viennent|viendront|dispo\w*|libre) (?:pas|plus)|can'?t|cannot|won'?t|doesn'?t|not (?:free|available|possible|working)|j'?ai|j'?suis|je suis|je (?:bosse|travaille)|j'?bosse|i(?:'ve| have)? got|i have|i'?m|i work|ferie|ferme\w*|closed|holiday|busy|pris\w*|occupe\w*|complet|full|booked|impossible|trop [a-z]+|too [a-z]+)\b")
_RX = re.compile(rf"\b{_R}\b"); _TOUR = re.compile(rf"\b(?:{_R}|alors|du coup|donc|so|ah|bon|bah|plutot|on dit|let'?s)\b"); _DEVANT = re.compile(rf"[ ,.;…-]*(?:{_F} )*{_R}\b"); _BIEN = re.compile(r"[ ,.;…-]*(?:well|enfin|bah|en fait|actually|finalement|in the end|au final)\b")
def _explique(V, t):
    """La correction arrive apres une explication : « 17h, non 17h je bosse, 19h », « 12, ah non Lucas vient pas donc 11 ». L'ancienne valeur n'est plus exigee ; il doit rester l'une des deux."""
    for n, a in enumerate(V):
        if a.force != "sur" or a.k not in ("nb", "h", "d", "j"): continue
        S_ = [b for b in V[n+1:n+7] if b.k == a.k and b.i-a.j < 90]
        if not S_: continue
        redit = egal(a, S_[0]) and _memechose(a, S_[0]); suite = S_[1:] if redit else S_
        c = next((b for b in suite if not egal(a, b)), None)
        if not c or a.k == "nb" and (not _compat(a, c) or a.u and c.u and a.u[:2] != c.u[:2] or a.suite and c.suite and not _memechose(a, c)): continue
        z = t[a.j:c.i]
        if redit and _RX.search(t[a.j:S_[0].i]) and (a.k != "nb" or c.j-a.j < 70) or a.k in ("j", "h", "d") and _OBST.search(z) and _TOUR.search(z) and "\n" not in z and not re.search(r"\b(?:et|and)\b[^,.]*$", z) or a.k == "nb" and _DEVANT.match(z) and re.search(r"\b(?:donc|so|du coup|alors|makes? it|ca fait|on (?:est|sera))(?: [a-z']+){0,2} $", z) or a.k == "nb" and re.search(r"\b(?:mais|but|ah|oh|bon)\b", z) and re.search(r"\b(?:viennent|vient|viendra|viendront|coming|come|annul\w*|cancel\w*|dropped|bailed)\b[^\n]*\b(?:donc|so|du coup|alors) (?:[a-z']+ )?$", z) or a.k == "nb" and _BIEN.match(z) and len(z) < 45 or a.k == "nb" and re.match(r"[ ,]*(?:mais|but)\b", z) and re.search(r"\b(?:dit|disait|says?|said|thought|pensai[st]|croyai[st]) $", t[max(0, a.i-12):a.i]):
            a.force = "doute"; a.g = c
            if redit and S_[0].force == "sur": S_[0].force = "doute"; S_[0].g = c
    for a in V:                                                                               # « Lucas vient pas donc 11 », « bon Karim peut pas alors vendredi » : le nom n'est qu'une raison
        if a.k == "nom" and re.match(r"(?: (?:et|and) [a-z]+)? (?:ne |n')?(?:viennent|peuvent|seront|sont|are|aren't|vient|peut|viendra|sera|veut|est|can'?t|isn'?t|won'?t|is not)\b(?: (?:pas|plus|la|there|come|coming|make it))?", t[a.j:]) and re.match(r"[^.;\n]{0,24}?\b(?:donc|alors|du coup|so)\b", t[a.j:]) and _TOUR.search(t[max(0, a.i-22):a.i]): a.force = "doute"
    for n, a in enumerate(V):
        if a.k == "nb" and a.force == "doute" and not a.g: a.g = next((b for b in V[n+1:n+4] if b.k == "nb" and b.i-a.j < 60 and not egal(a, b) and _compat(a, b) and b.force == "sur"), None) if re.match(r"[ ,]*(?:mais|but)\b", t[a.j:]) else None
    for a in [d for d in V if d.force == "doute" and d.g and d.k == "nb"]:
        for d in V:
            if d.i < a.i and d.force == "sur" and egal(d, a) and _memechose(a, d) and not egal(d, a.g) and _compat(d, a.g): d.force = "doute"; d.g = a.g

# ---------- 8. les listes ----------
_RET = re.compile(r"\b(?:non|no|not|nan|nah|wait|euh) (?:pas|not|plus)(?: (?:de|les|la|le|the|des)(?= )| d')? ?([a-z]{3,})")
def _nom(w): n = natures(w, "fr") | natures(w, "en"); return not n or "noun" in n
_COURTE = re.compile(r"[ \t]*(?:[-*•]|\d+[.)])?[ \t]*[a-z'-]+(?: [a-z'-]+)?[ \t]*(?=\n|$)")
def _termes(L):
    """Les listes du message : [(mots, solidite)]. Trois mots pleins de suite, separes par virgules, « et » ou rien."""
    t = L.m; occ = {q for d in L.D for q in range(d.i, d.j)}; R = []; run = []; retires = {m[1] for m in _RET.finditer(t)}; pont = False; saute = [(m.start(), m.end()) for m in re.finditer(r"(?:(?:ah|euh|oh|uh|um) )*"+_RET.pattern, t)]; W = L.W
    def ferme():
        if run and run[-1][0] == "&": run.pop()
        n = sum(q in (",", "e") for _, q, _ in run[1:])
        E = [k for k, (_, q, _) in enumerate(run) if q == "e"]
        if E and n == 1: del run[E[0]+1:]                                                     # « a b c et d le reste » : la liste s'arrete au mot qui suit « et »
        if n and run and (E or n > 1) and (re.match(r"(?: [a-z]+)?(?: (?:is|are|was|were|est|sont|has|have|a|ont|au|at|se|you)\b| c'est\b)", t[run[-1][2]+len(run[-1][0]):]) or "verb" in natures(run[-1][0], "en") | natures(run[-1][0], "fr") and re.match(r" (?:with|avec|in|dans|for|pour|on|sur|to|from|every|the|le|la|les|a|an|un|une)\b", t[run[-1][2]+len(run[-1][0]):]) or "noun" not in natures(run[-1][0], "fr") | natures(run[-1][0], "en")): 
            while run and run[-1][1] not in ",e": run.pop()
            run and run.pop(); n -= 1
        if len(run) < 2: run.clear(); return
        if n > 1:                                                                             # « on veut voir tomates, courgettes et basilic donc » : le dernier mot du premier terme, le premier du dernier
            B = [k for k, (_, q, _) in enumerate(run) if not k or q in (",", "e")]+[len(run)]; I = [run[a:b] for a, b in zip(B, B[1:])]; I[0] = I[0][-1:]; I[-1] = I[-1][:1]
            if all(len(x) < 4 for x in I): R.append((True, I))
        elif len(run) > 2 and all(_nom(w) for w, *_ in run): R.append((False, [[x] for x in run]))
        run.clear()
    for k, (w, i, j) in enumerate(W):
        z = t[W[k-1][2]:i] if k else "\n"; sep = "," if re.fullmatch(r"\s*[,/;+&]\s*|\s*\n\s*(?:[-*•]|\d+[.)])?\s*", z) else " " if z in (" ", "-") else "x"
        if i in occ or "\x01" in z: ferme(); continue
        if any(a <= i < b for a, b in saute): pont = True; continue                           # « moules, frites ah non pas frites, salade » : la liste continue apres
        if pont: pont = False; sep = "," if sep in ", " or z.strip() in ("", ",") else sep
        if w in ("et", "and", "n", "ou", "or", "puis"): 
            if run and any(q == "e" for _, q, _ in run): ferme(); continue
            if run and sep in " ,": run.append(("&", sep, i))
            continue
        if w in VIDES or len(w) < 3 or t[j:j+1] == "'": ferme(); continue
        if run and run[-1][0] == "&": run.pop(); sep = "e"
        elif run and sep == "x": ferme()
        if not run: sep = "0" if k and (W[k-1][0] in _ART and W[k-1][0] not in ("de", "des", "d") and z in (" ", "'")) else "1" if not (k and any(W[k-1][1] >= a and W[k-1][1] < b for a, b in saute)) else ","
        run.append((w, sep, i))
        if t[j:j+1] in ".!?;:" or t[j:j+1] == "\n" and not (_COURTE.match(t, j+1) and _COURTE.match(t, t.rfind("\n", 0, i)+1) and not re.search(r"\b(?:lists?|listes?|courses|allergies|ingredients?|shopping|packing)\b", t[t.rfind("\n", 0, i)+1:j])): ferme()      # un element par ligne : la liste continue tant que les lignes sont courtes
    ferme(); deja = {x[2] for _, I in R for it in I for x in it}
    for m in _LISTE.finditer(t):
        M = [q for q in re.finditer(rf"{_DET}?([a-z-]{{3,}})(?: ([a-z-]{{3,}}))?", m[0])]; I = [[(q[1], ",", m.start()+q.start(1))]+([(q[2], " ", m.start()+q.start(2))] if q[2] and q[2] not in ("and",) else []) for q in M]
        if len(I) > 2 and not any(x[2] in occ or x[0] in UNI for it in I for x in it) and all(w not in VIDES and w not in _V and _nom(w) for it in I for w, *_ in it[:1]) and not any(w in VIDES for it in I for w, *_ in it) and not any(x[2] in deja for it in I[1:-1] for x in it): R.append((True, I))
    return [(sur, I, retires) for sur, I in R]
_DET = r"(?:(?:de la|de l'|le|la|les|l'|un|une|des|du|the|a|an|some|my|mon|ma|mes|our|nos) ?\b)"
_LISTE = re.compile(rf"(?<![\w'-]){_DET}?[a-z-]{{3,}}(?:, {_DET}?[a-z-]{{3,}}(?: (?!et\b|and\b)[a-z-]{{3,}})?)+,? (?:et|and) {_DET}?[a-z-]{{3,}}(?![\w'-])")
@lru_cache(20000)
def _proche(a, b):
    """Le meme mot, a l'accord, a la famille ou a la coquille pres."""
    if "oe" in a or "oe" in b: a, b = a.replace("oe", "o"), b.replace("oe", "o")              # « œufs » et « oeufs »
    if a == b or _racine(a) == _racine(b): return True
    n = min(len(a), len(b)); p = 0
    while p < n and a[p] == b[p]: p += 1
    if n >= 5 and p >= max(4, .6*n, max(len(a), len(b))-5) and (p >= n-3): return True
    if min(len(a), len(b)) < 4 or a[0] != b[0] and a[1:] != b[1:]: return False
    r = difflib.SequenceMatcher(None, a, b).ratio(); return r >= .72 and not connu(a) and connu(b)
def _y_est(w, M): return w in M or any(_proche(w, m) for m in M if abs(len(m)-len(w)) < 8 and (m[0] == w[0] or m[1:2] == w[1:2]))
_SEP = re.compile(r"\s*(?:[,/;+&]|\bet\b|\band\b|\bainsi que\b|\bpuis\b|\bou\b|\bor\b|\n\s*(?:[-*•]|\d+[.)]))[\s,]*(?:(?:et|and|ainsi que|as well as|de|des|du|la|le|les|un|une|the|a|some) |[dl]')*\s*")
_FINL = re.compile(r"\b(?:mais|but|que|sauf|except|pour|for|vers|qui|that|who|which|afin|chez|dans|sur|on|at|if|si|car|because|puis|then|so|donc)\b")
def _perdus_liste(L, T):
    """Un terme est surement perdu si ses voisins sont dans la meme liste du texte, et qu'aucun mot etranger n'y a pris sa place."""
    P = []; M = {w for w, *_ in T.W}; mm = {w for w, *_ in L.W}
    for sur, items, retires in L.termes:
        la = [any(_y_est(w, M) for w, *_ in I) for I in items]; n = sum(la)
        if all(la) or not n: continue
        mots = [x[0] for I, o in zip(items, la) if o for x in I]; ici = [(i, j) for w, i, j in T.W if any(_proche(x, w) for x in mots)]
        if n > 1:                                                                             # la liste du texte : la plus longue suite de voisins colles par des virgules
            G = [[ici[0]]]
            for q in ici[1:]: G[-1].append(q) if _SEP.fullmatch(T.t[G[-1][-1][1]:q[0]]) or T.t[G[-1][-1][1]:q[0]].count(" ") < 4 and not re.search(r"[.!?:]\s", T.t[G[-1][-1][1]:q[0]]) else G.append([q])
            g = max(G, key=len); 
            if len(g) < 2 or len(g) < .5*n or not any(_SEP.fullmatch(T.t[x[1]:y[0]]) for x, y in zip(g, g[1:])): continue
        else:
            if len(items) > 3 and len(ici) != 1 or not sur: continue
            g = ici[:1]
        a, b = g[0][0], g[-1][1]; gd = max((m.end() for m in re.finditer(r"[:.!?](?=\s)|\n(?!\s*[-*•])", T.t[:a])), default=0); q = re.search(r"[.!?;:](?=\s|$)|\n(?!\s*[-*•])", T.t[b:]); dr = b+q.start() if q else len(T.t)
        if (c := _FINL.search(T.t, b, dr)): dr = c.start()                                    # la liste s'arrete a « pour », « avec », « qui »... : les mots d'apres n'ont pas pris une place
        if sur and T.t[max(0, gd-1):gd] != ":" and not re.search(r"(?:,|\bet|\band|&) *(?:(?:de|du|des|la|le|les|un|une|the|a|an|some) |[dl]')*$", T.t[:a]) and la[0]: gd = a
        etr = lambda x, y: sum(1 for w, i, j in T.W if x <= i < y and w not in VIDES and w not in mm and not any(_proche(z, w) for z in mots) and connu(w))      # un mot qui n'existe pas n'est pas un synonyme
        prise = etr(a, dr)+(etr(gd, a) if gd < a and (T.t[max(0, gd-1):gd] == ":" or not gd) else 0)
        manque = [k for k, o in enumerate(la) if not o and not any(_proche(x[0], z) for x in items[k] for z in retires)]
        for k in manque:
            if not sur and (k == 0 and items[0][0][1] != ',' and (items[0][0][1] == "0" or not re.search(r"\b(?:c'est|are|is|de|des|with|avec|on|about|loves?|adore|aime|likes?|have|got|ai) $", L.m[:items[0][0][2]]) and "verb" in natures(items[0][0][0], "fr") | natures(items[0][0][0], "en")) or k == 0 and items[0][0][1] != ',' and not re.search(r"\b(?:veux|want|see|voir|do|fais|avec|with|c'est|are|is|have|got|like|likes|loves?|adore|aime|need|bosser|jveux|wanna|use|cover|de|of|on|about|add|ajouter|faut) $", L.m[:items[0][0][2]]) or k == len(la)-1 and items[k][0][1] == " " and not re.match(r"[.,;:!?\n]|$| (?:et|and|bon|euh|donc|c'est|je|on|il|elle|i|the|we|he|she|it|ok|um|so|avec|with|sans|pas|le|la|les|mon|ma|my)\b", L.m[items[k][0][2]+len(items[k][0][0]):])): continue
            if prise < len(manque): w, _, i = items[k][0]; z = items[k][-1]; P.append(("terme", w, i, next((e for _, d, e in L.W if d <= z[2] < e), z[2]+len(z[0]))))
    return P
_MOTINV = re.compile(r"[a-z]{5,}")
def _deformes(L, T):
    """Un mot du texte qui n'existe dans aucun dictionnaire et ressemble a un mot du message qui, lui, a disparu."""
    mm = {w for w, *_ in L.W}; M = {w for w, *_ in T.W}; pris = {q for d in T.D for q in (d.i,)}; R = []
    abs_ = [w for w in mm if len(w) > 2 and w not in M and w not in VIDES and _racine(w) not in {_racine(x) for x in M}]
    for w, i, j in T.W:
        if len(w) < 3 or w in mm or i in pris or T.t[j:j+2] == "'t" or T.x[i].isupper() and i and T.x[i-1] not in "\n" and not re.search(r"[.!?:] $", T.x[:i]): continue
        if any(w.startswith(a) for a in abs_): continue
        c = [a for a in abs_ if a[0] == w[0] and abs(len(a)-len(w)) < 3 and difflib.SequenceMatcher(None, a, w).ratio() >= .5]
        if c and w not in VIDES and not connu(w) and not connu(_racine(w)) and any(connu(a) or connu(_racine(a)) for a in c): R.append(("mot", T.x[i:j], i, j))
    return R

# ---------- 9. les interdits, avec leur objet ----------
_OBJ = r"((?:(?:de|du|des|la|le|les|a|au|aux|the|any|my|a|an|un|une|sa|son|ses|mon|ma|mes|ton|ta|tes|leur|its|his|her|more) |[dl]')*)([a-z][a-z-]*(?:'[a-z]+)?(?: (?:de |of )?(?!(?:no|not|ni|nor|et|and|ou|or|pas|sans|but|mais)\b)[a-z][a-z-]+)?)"
_VI = r"(?:touch\w*|chang\w*|modifi\w*|mets|met|mettre|utilis\w*|ajout\w*|enlev\w*|supprim\w*|parl\w*|mentionn\w*|inclu\w*|cite\w*|bouge\w*|toucher|efface\w*|casse\w*|retir\w*)"
_VE = r"(?:touch|change|add|use|include|mention|put|remove|delete|modify|edit|move|alter|break|mess with|say|make|want|need)"
_INT = [re.compile(p) for p in (
    rf"\b(?P<fixe>{_VI}) (?:surtout |plus |jamais )?(?:pas|jamais|rien)(?: (?:a|au|aux|dans))? {_OBJ}", rf"\b(?P<fixe>ne (?:surtout )?pas (?:toucher|changer|modifier|supprimer|enlever))(?: (?:a|au|aux))? {_OBJ}",
    rf"(?P<fixe>)\b(?:(?:surtout |veux |veut |mets |met |mettre |utilise |ajoute )(?:surtout )?pas (?:de |d')|(?<!\ba )(?<!\bai )(?<!est )(?<!ont )(?<!y'a )(?<!\bya )(?<!\bjai )(?<!\bc )(?<!avons )(?<!non )(?<!ah )(?<!euh )pas (?:de |d')|sans |aucune? |zero |evite\w* )(?:les |le |la |l'|des |de |d')?{_OBJ}",
    rf"\b(?P<fixe>(?:sans|without) (?:changer|modifier|toucher|casser|supprimer|enlever|abimer|bouger|changing|touching|altering|modifying|editing|removing|breaking|deleting|using|adding|mentioning|saying|including|utiliser|ajouter|mettre|mentionner|citer|parler))(?: (?:a|au|aux))? {_OBJ}",
    rf"(?P<fixe>\b(?:don't|dont|do not|never|please don't) (?:ever )?{_VE}) {_OBJ}", rf"(?P<fixe>\bleave) {_OBJ}(?= alone| as is| untouched| unchanged)", rf"(?P<fixe>)\b(?:absolutely no|without|avoid|zero|no) {_OBJ}",
    rf"(?P<fixe>)\b(?:pas|sans|aucune?|ne|jamais)\b[^.;:\n]{{2,40}}? ni (?:de |d')?{_OBJ}", rf"(?P<fixe>)\b(?:mais|but|surtout|except) (?:pas|not) (?:(?:in|on|at|during|dans|sur|pendant) )?(?:le|la|les|l'|au|aux|the|his|her|my|mes|ses) ?{_OBJ}", rf"(?P<fixe>)\bet pas (?:le|la|les|au|aux) {_OBJ}(?= (?:je|j'|il|ils|elle|elles|on|c'est)\b)",
    r"(?:^|[,.;\n] ?)(?:and |but )?(?P<fixe>not) ()([a-z]{4,}ing)\b(?! about| to\b)", rf"(?P<fixe>allerg)\w* (?:a|au|aux|to) {_OBJ}", rf"\b(?:he|she|i|we|they|il|elle|ils|elles|on|je|j'|kids|wife|husband) ?(?P<fixe>hate|detest)\w* {_OBJ}")]
_TAIRE = re.compile(r"\b(?:(?:dis|dites|dire|raconte\w*|parle\w*|precise\w*) (?:lui |leur |surtout )?pas (?:que |qu'|a |de )|(?:don'?t|do not|never) (?:tell|say|mention|let)(?: (?:him|her|them|anyone|to))? (?:about|that|know|i)\b)")
_RIEN = re.compile(r"\b(?:touch\w*|chang\w*|modifi\w*|boug\w*|move)(?: (?:pas|surtout))?(?: a)? (?:rien|nothing)\b|\b(?:don'?t|do not) (?:touch|change|move|edit|modify) (?:anything|any of)\b")
_PASOBJ = S("""using adding mentioning saying including changing touching altering modifying editing removing breaking deleting utiliser ajouter mettre mentionner citer supprimer enlever casser joke jokes rush worries worry problem problems idea matter way need more less longer sorry wait not no one thing big clue doubt offense kidding pressure hurry i it actually rather later luck point reason sense cap probleme soucis souci besoin envie temps peine moyen doute chose choses plus moins faire etre que avoir rien tout trop mal grave cher chere possible negociable remboursable hang hold way parler toucher changer probleme idee stress chichi galere raison fin seul seule faute question quoi nothing truc trucs don chat signal the ma sa celui ca cela that this these those what mind money time swap other tomorrow today demain mieux enfin attends oublier sinon savoir aucun nouvelle nouvelles blague oh um""") | {w for w in _V} | set(JOURS)
_NEG1 = re.compile(r"\b(?:ne|n'|pas|sans|aucune?|jamais|zero|not|no|never|without|avoid\w*|evit\w*)\b"); _ORD = S('premier premiere deuxieme dernier derniere first second third last main petit petite grand grande nouveau nouvelle new old autre other')
_NEG = re.compile(r"\b(?:ne|non|n'|pas|sans|aucune?|jamais|ni|evit\w*|exclu\w*|interdi\w*|proscri\w*|hors|banni\w*|not|no|never|without|avoid\w*|don't|dont|doesn't|isn't|won't|can't|cannot|shouldn't|nor|unchanged|inchang\w*|alone|intact\w*|untouched|telle?s? quel\w*|as is|as they are|gard(?:e|ez|er|es)|conserv\w*|preserv\w*|keep\w*|refus\w*|enlev\w*|retir\w*|remov\w*|supprim\w*|free|leave|laiss\w*|except|sauf|refrain\w*|abst\w*|s'opposer|forbid\w*|prohibit\w*|zero|rather than|plutot que|instead|au lieu|dispens\w*|omit\w*|omet\w*|other than|moins|less|exempt|libre de|skip|pass\w* sous silence|ignor\w*|hate\w*|detest\w*|n)\b")
def _interdits(L):
    t = L.m; R = []; vus = set(); rac = {}
    for w, i, _ in L.W: rac.setdefault(_racine(w), []).append(i)
    occ = {q for d in L.D if d.k in ("nb", "h", "d", "j") and d.force != "mou" for q in range(d.i, d.j)}
    for r in _INT:
        for m in r.finditer(t):
            if m.start(3) in vus: continue
            O = re.split(r"[ '-]", m[3].strip()); a = m.start(3)
            tete = O[0]; nu = not (natures(tete, "fr") | natures(tete, "en")); propre = nu and L.x[a+m[3].find(tete)].isupper()
            if len(O) > 1 and not propre and tete not in _PASOBJ and (tete in _ORD or O[1] not in VIDES and "noun" not in natures(tete, "fr") | natures(tete, "en")): tete = O[1]; O = O[1:]
            if tete in _PASOBJ or tete in VIDES and tete != 'font' or len(tete) < 3 and tete not in ('ex', 'os', 'tv', 'pc', 'ia', 'ai') or a in occ or "\x01" in m[0]: continue
            if re.search(r"\b(?:oh|ah|euh|wait|uh|um|non|no|n'oublie|oublie|why|pourquoi|i|y a|there's|there is|c'est|has|have|had|got|a|ai|j'ai) $", t[max(0, m.start()-12):m.start()]) and not m["fixe"]: faible = True
            else: faible = False
            if m["fixe"] and re.match(r"(?:parl|need)", m["fixe"].split()[-1]) and not re.search(r"\b(?:de|d'|des|du|any|the)\b", m[0]): faible = True
            if not propre and not (natures(tete, "fr") | natures(tete, "en")) & {"noun", "name"}: faible = True
            if t[m.start():m.start()+3] == "no " and (re.match(r"[ .,…]*(?:actually|wait|hmm|you know what|no\b|hold on)", t[m.end():]) or tete in _COUL and re.search(r"\. $", t[:m.start()]) and any(c in _COUL and _COUL[c] != _COUL[tete] for c, *_ in L.W)): faible = True      # « blue. no green. actually » : un changement d'avis
            suite = O[1] if len(O) > 1 and O[1] not in VIDES and len(O[1]) > 3 else O[2] if len(O) > 2 and O[1] in ("de", "of") and O[2] not in VIDES else ""
            autres = any(not m.start(3) <= i < m.end(3) for i in rac.get(_racine(tete), ()))
            vus.add(a); R.append((tete, suite, m.start(), m.start(3)+m[3].find(tete)+len(tete) if not suite else m.end(3), faible, bool(autres)))
    return R
_LANGS = [S(x) for x in ("francais francaise french", "anglais anglaise english", "allemand allemande german", "espagnol espagnole spanish", "italien italienne italian", "chinois chinoise chinese mandarin", "japonais japonaise japanese", "arabe arabic", "russe russian", "portugais portugaise portuguese", "neerlandais hollandais dutch", "coreen korean", "turc turkish", "polonais polish", "grec greek", "latin")]
_FAIRE = S("mets mettre utilise utiliser ajoute ajouter mentionne mentionner parle parler inclus inclure mention include adding using use modifie modifier change changer touche toucher")
def _phrases(T):
    if not hasattr(T, "P"): T.P = [(m.start(), m.end()) for m in re.finditer(r"(?:[^.!?;\n]|[.!?](?=\S))+", T.t)]
    return T.P
_CARNE = S("viande viandes poulet porc boeuf jambon steak meat pork chicken beef ham bacon")
def _juge_interdits(L, T):
    P = []; mm = {w for w, *_ in L.W}; objets = {w for x in L.interdits for w in x[:2] if w}
    for tete, suite, i, j, faible, ailleurs in L.interdits:
        ou = [(a, w) for w, a, b in T.W if _proche(tete, w) or len(tete) > 3 and w.startswith(tete) or suite and len(suite) > 3 and _proche(suite, w)]
        if suite and relations._oppose(suite, relations.vue(T)): continue                      # « sans mots compliques » : « des mots simples »
        if not ou:
            autre = False
            for a, b in _phrases(T):
                if any(a <= q < b and w in objets for w, q, _ in T.W): continue
                for g in _NEG1.finditer(T.t, a, b):
                    X = [w for w, q, _ in T.W if g.end() <= q < b and w not in VIDES and len(w) > 3 and not _NEG.fullmatch(w)][:3]; autre = autre or bool(X) and X[0] not in mm or len(X) > 1 and X[0] in _FAIRE and any(w not in mm for w in X[1:])      # une defense du texte dont l'objet ne vient pas du message : le meme interdit, dit autrement
            if tete in _CARNE and re.search(r"\bveg[ea]\w*", T.t) or relations._oppose(tete, relations.vue(T)): continue      # « pas de viande » : « vegetarien » ; « no kids » : « adults only »
            if not faible and not autre and tete not in _syn(T, tete): P.append(("interdit", L.x[i:j], i, j))
            continue
        if re.search(r"\b(?:chang|modif|alter|touch)", L.t[i:j]) and re.search(r"\b(?:gard\w*|conserv\w*|preserv\w*|keep\w*|same|identi\w*|inchang\w*|respect\w*)\b", T.t): continue      # « sans changer le sens » : « en gardant le meme sens »
        if ailleurs or faible or "allerg" in L.t[i:i+7] or re.search(r"\bhate|\bdetest", L.t[i:j]): continue
        propre = [q for q in ou if _proche(tete, q[1])] or ou
        if not any(_NEG.search(T.t[a:b]) for a, b in _phrases(T) for q, _ in propre if a <= q < b): P.append(("interdit", L.x[i:j], i, j))
    return P
_COUL = {w: i for i, L in enumerate(("bleu bleue bleus bleues blue", "rouge rouges red", "vert verte verts vertes green", "jaune jaunes yellow", "noir noire noirs noires black", "blanc blanche blancs blanches white", "gris grise gray grey", "violet violette purple", "rose roses pink", "marron brown", "beige beiges")) for w in L.split()}
_SYN = [S(x) for x in ("musique music son sound audio", "photo photos image images picture pictures", "blague blagues humour joke jokes", "emoji emojis smiley smileys", "alcool alcohol vin biere", "piment piquant epice epicee spicy chili", "porc cochon jambon pork", "noix cacahuete cacahuetes nuts nut peanut", "pub pubs publicite publicites ads ad advertising", "gore sang blood violence", "video videos film", "prix tarif tarifs price prices cost", "maths math mathematiques", "medoc medocs medicaments medicament medication drugs", "argot slang familier familiere", "mail mails courriel courriels email emails e-mail", "code programmation", "voiture voitures auto bagnole car cars", "appli application app applications", "boss chef patron manager", "darons parents parent", "gosses enfants kids children", "scream screaming cris crier hurler shouting")]
def _syn(T, w):
    """{w} si un mot frere de w est dans le texte."""
    M = {x for x, *_ in T.W}; return {w} if any(w in g and g & M for g in _SYN) else set()

# ---------- 10. « 3 pommes et 5 poires, non l'inverse » et les nombres echanges ----------
_INV = re.compile(r"(?:(?:non|no|ah|oh|euh|uh|wait|enfin|sorry|pardon|c'est|en fait|actually|the|swap|that|l')[ ,]*)*\b(?:l'inverse|inverse(?:ment|r)?|the other way(?: a?round)?|other way (?:a?round)|swap (?:that|them|those)|vice[ -]versa|le contraire|the opposite|reversed?)\b")
def _inverse(L):
    for m in _INV.finditer(L.m):
        if re.match(r" (?:de|of)\b", L.m[m.end():]): continue
        A = [d for d in L.D if d.k == "nb" and d.force == "sur" and d.j <= m.start()][-2:]
        if len(A) == 2 and A[0].suite and A[1].suite and m.start()-A[1].j < 40 and A[0].suite != A[1].suite and A[0].v != A[1].v and not re.match(r"[ ,:]*(?:donc |so |c'est )?\d", L.m[m.end():]): return A
def _echanges(L, T):
    """Le nombre est passe a la chose d'a cote : n1 X, n2 Y dans le message, n2 X, n1 Y dans le texte. Attendu dans l'autre sens apres « non l'inverse »."""
    N = [d for d in T.D if d.k == "nb" and d.suite]; par = {}; R = []
    for d in N: par.setdefault(d.v, set()).add(d.suite)
    dit = lambda v, w: any(_proche(x, w) for x in par.get(v, ()))
    if L.inverse:
        a, b = L.inverse
        if dit(a.v, a.suite) and dit(b.v, b.suite): R.append(("nombre", "", a.i, b.j))
        return R
    A = list({(d.v, d.suite): d for d in L.D if d.k == "nb" and d.force == "sur" and d.suite and not d.u}.values())
    for n, a in enumerate(A):
        for b in A[n+1:]:
            if a.v != b.v and not _proche(a.suite, b.suite) and dit(a.v, b.suite) and dit(b.v, a.suite) and not dit(a.v, a.suite) and not dit(b.v, b.suite): R.append(("nombre", "", a.i, b.j))
    return R

# ---------- 11. le bilan ----------
_AUTRE = re.compile(r"\b(?:pas|not|instead of|au lieu d[eu']?|plutot que|rather than|non|no longer|previously|initialement|anciennement|ni|nor|except|sauf|remplac\w+|replac\w+)\b[^.;\n]{0,14}$")
NATURE = {"nb": "nombre", "h": "heure", "d": "date", "j": "jour", "mo": "date", "nom": "nom", "lien": "lien", "chemin": "chemin", "code": "code", "tel": "telephone"}
def _bout(x, i, j):
    """L'extrait a montrer : la valeur et un ou deux mots autour, sans sauter de ponctuation."""
    a = re.search(r"(?<!\w[.,:/'’-])(?<!\w)(?:[\w'’-]+ ){0,2}$|$", x[:i]); b = re.match(r"(?: [\w'’%€$£-]+(?!\w|[.,:/]\w)){0,2}", x[j:]); return re.sub(r"\s+", " ", x[_nombre(x, a.start() if a else i):j+(b.end() if b else 0)]).strip(" ,.;")
def _nombre(x, i):
    """« h chez Ludivine » : l'extrait commence avec le nombre dont il montre l'unite."""
    m = re.search(r"(?<![\w.,:/-])\d[\d.,:]* ?$", x[max(0, i-12):i]) if x[i:i+1].isalpha() else None; return i-len(m[0]) if m else i
def _entier(x, i, j):
    """L'extrait commence et finit entre deux mots, deux nombres : « quatorze lettres plus loin » tombait au milieu de l'un d'eux."""
    la = lambda n: 0 <= n < len(x) and x[n].isalnum(); dans = lambda n: la(n-1) and la(n) or la(n-2) and x[n-1] in ".,:/'’-" and la(n) or la(n-1) and n < len(x) and x[n] in ".,:/'’-" and la(n+1)
    j = min(j, len(x))
    while dans(i): i -= 1
    while dans(j): j += 1
    return x[_nombre(x, i):j].strip(" ,;")
_PERS = S("jour jours day days daily"), S("semaine semaines week weeks wk weekly"), S("mois month months monthly mth"), S("an ans annee annees year years yr yearly"), S("heure heures hour hours h hr"), S("personne personnes person people head tete guest convive pers pp"), S("total tout all"), S("nuit nuits night nights")
_PER = re.compile(r"(?: (?!par\b|per\b|et\b|and\b)[a-z']+){0,2}? ?(?:/ ?|(?<![a-z'])(?:par|per|a|an|each|every|chaque|tous les|toutes les|in|au|en) )("+"|".join(w for g in _PERS for w in g)+r")\b")
def _per(L, d):
    m = _PER.match(L.t, d.j); 
    if not m or d.k not in ("nb", "h") or re.match(r" ?(?:in|en|au) (?!total)", m[0]): return None
    return next(k for k, g in enumerate(_PERS) if m[1] in g)
_BORNES = [re.compile(p) for p in (r"(?<!pas )(?<!not )\b(?:avant|before)(?: (?:le|la|the|midnight|les))? ?$|\b(?:au plus tard|pas plus tard qu[e']|no later than|at the latest by)(?: (?:a|le|the))? ?$|\b(?:pas|not) (?:apres|after)(?: (?:le|the))? $", r"(?<!pas )(?<!not )\b(?:apres|after)(?: (?:le|la|the|les))? ?$|\b(?:au plus tot|pas plus tot qu[e']|no (?:earlier|sooner) than)(?: (?:a|le|the))? ?$|\b(?:pas|not) (?:avant|before)(?: (?:le|the))? $",
    r"\b(?:pas plus d[e']|no(?:t|t any)? (?:more|longer|bigger|larger|higher|greater|older|taller|heavier|wider) than|pas plus [a-z]+ qu[e']|at most|maximum|max|(?<!pas )moins d[e']|(?<!not )(?<!no )less than|fewer than|(?<!not )under|sous|(?<!not )below|en[- ]dessous d[eu']|(?<!pas )inferieure?s? a|up to|au plus|(?:pas|jamais|not|never|n't) (?:[a-z']+ ){0,3}?(?:depasse\w*|exceed|go (?:over|above))) ?$",
    r"\b(?:pas moins d[e']|no(?:t|t any)? (?:less|fewer|shorter|smaller|younger|lower|lighter) than|at least|minimum|min|au moins|(?<!pas )plus d[e']|(?<!not )(?<!no )more than|(?<!go )over|(?<!not )(?<!go )above|au[- ]dessus d[eu']|(?<!pas )superieure?s? a|(?<!pas )(?<!jamais )depasse\w*|(?<!not )(?<!n't )(?<!never )exceed\w*|au[- ]dela d[eu']) ?$")]
_BAPRES = (re.compile(r"(?: [a-z']+){0,2} (?:max|maxi|maximum|au plus|tops?|at most)\b"), re.compile(r"(?: [a-z']+){0,2} (?:min|mini|minimum|au moins|at least)\b"))
def _borne(L, d):
    av = re.sub(r"(?:(?<!\bau )(?<!\ba )(?<!\bdu )(?<!\ble )(?<!\bde )\b(?:moins|minus|negative) |[-−–] ?)$", "", L.t[max(0, d.i-40):d.i]) if d.k == "nb" else L.t[max(0, d.i-40):d.i]; b = next((k for k, r in enumerate(_BORNES) if r.search(av)), None)
    if d.k == "nb" and b in (None, 2, 3):
        from couverture import compare
        if c := compare(L.t, d.i): return 2 if c == "max" else 3
    if b is None and d.k == "nb": b = next((k+2 for k, r in enumerate(_BAPRES) if r.match(L.t, d.j)), None)
    if b is None and d.k in ("h", "d", "j"): b = next((k for k, r in enumerate(_BTARD) if r.match(L.t, d.j)), None)      # « le 14 avril au plus tard »
    return b
_BTARD = (re.compile(r"[ ,]*(?:au plus tard|maximum|max|at the (?:very )?latest|dernier delai)\b"), re.compile(r"[ ,]*(?:au plus tot|at the (?:very )?earliest|minimum)\b"))
_A = r"(?:(?:the|a|an|le|la|les|l'|un|une|du|de|des|in|en|on|dans|au|to|pour|for|with|avec|mot|word|mots|words) ?\b){0,3}[\"«»']? ?"
_COUPLE = re.compile(rf"([\w.#-]{{2,}}),? (?:(?:and |et |but |mais )?(?:not|pas|non(?: pas)?)|instead of|rather than|plutot qu[e']|au lieu d[e']) ?{_A} ?([\w.#-]{{2,}})")
_DIRIGE = re.compile(rf"\b(?:renam\w*|renomm\w*|remplac\w*|replac\w*|chang\w*|convert\w*|translat\w*|tradui\w*|swap\w*|switch\w*|transform\w*|pass\w*|from|de|du) {_A} ?([\w.#-]{{2,}})[ \"»']{{1,3}}(?:to|into|en|par|with|by|for|vers|au|a) {_A} ?([\w.#-]{{2,}})")
def _couples(L): return [(m[1].strip(".-"), m[2].strip(".-"), m.start(1), m.end(2), n) for n, r in enumerate((_COUPLE, _DIRIGE)) for m in r.finditer(L.t) if m[1] not in VIDES and m[2] not in VIDES]
_CLASSE = re.compile(r"\b(salle|room|niveau|level|groupe|group|quai|bloc|batiment|building|gate|porte|option|plan|type|classe|class|vitamine|vitamin|ligne|line|section) ([a-z])(?![\w'])")
_ORDI = re.compile(r"\b(second|deuxieme|third|troisieme|fourth|quatrieme|fifth|cinquieme) ([a-z]{4,})"); _MOMENT = [S(x) for x in ("matin matinee morning am", "soir soiree evening tonight pm night", "aprem apres-midi afternoon pm")]
_VENIR = re.compile(r"\b(?:is|are|'s|'re|isn't|aren't|won't|be) ?(?:not |n't )?(coming|available|included|attending|invited)\b|\b(vient|viendra|viennent|compris|inclus|invite|disponible|dispo)\b"); _NONV = re.compile(r"\b(?:not|n't|isn't|aren't|won't|pas|plus|absen\w*|unavailable|indispo\w*|un[a-z]+ed|no longer|cannot|can't|sans|excluded|exclu\w*|not|ne|n)\b|n't\b")
def _attaches(L, T, TD, K, Tw, Mw):
    """Ce qui est attache a une valeur : periode, borne, sens d'un couple, lettre d'une salle, moitie d'un nom. Seulement quand les deux textes se CONTREDISENT."""
    P = []; N = [d for d in K if d.k in ("nb", "h", "d", "j")]
    for quoi, F_ in ((0, _per), (1, _borne)):
        ici = [(d, x) for d in N if (x := F_(L, d)) is not None]
        la = [(d, x) for d in TD if (x := F_(T, d)) is not None] if ici else []
        for d, x in ici:
            Y = {y for e, y in la if egal(d, e)}; Z = {z for e, z in ici if egal(d, e)}
            if Y and not Y & Z and (quoi == 0 or any({y, x} in ({0, 1}, {2, 3}) for y in Y)): P.append(("sens", "", d.i, min(len(L.t), d.j+14) if quoi == 0 else d.j))
    CL = _couples(L); CT = _couples(T) if CL else []
    for a, b, i, j, n in CL:
        if any(m == n and _proche(a, y) and _proche(b, x) for x, y, _, _, m in CT) and not any(m == n and _proche(a, x) and _proche(b, y) for x, y, _, _, m in CT) and not any(_proche(a, y) and _proche(b, x) for x, y, *_ in CL): P.append(("mot", "", i, j))
    C = {(m[1], m[2]) for m in _CLASSE.finditer(T.t)}
    for m in _CLASSE.finditer(L.t):
        if (m[2] != "a" or L.x[m.start(2)].isupper()) and any(c == m[1] and l != m[2] for c, l in C) and (m[1], m[2]) not in C: P.append(("mot", "", m.start(), m.end()))
    for m in re.finditer(r"(?<![\w.,#-])(\d{1,4})([a-z])(?!\w)", L.t):                              # « 12B » ne devient pas « 12D »
        if L.x[m.start(2)].isupper() and m[0] not in T.t and any(q[1] == m[1] and q[0] != m[0] for q in re.finditer(r"(?<![\w.,#-])(\d{1,4})([a-z])(?!\w)", T.t)): P.append(("mot", "", m.start(), m.end()))
    G = [g for g in _LANGS if g & Mw]
    if len(G) == 1 and not G[0] & Tw and any(g & Tw for g in _LANGS): P += [("mot", "", i, j) for w, i, j in L.W if w in G[0]][:1]
    RT = [m[0] for m in _REF.finditer(T.t)]; RL = {m[0] for m in _REF.finditer(L.t)}
    for m in _REF.finditer(L.t):
        a, n = re.match(r"([a-z]+)-?(\d+)", m[0]).groups()
        if m[0] not in RT and _colle(m[0]) not in _colle(T.t) and any(r not in RL and (re.match(r"[a-z]+", r)[0] == a) != (re.search(r"\d+", r)[0] == n) for r in RT): P.append(("mot", "", m.start(), m.end()))
    if sum(c.isupper() for c in L.x) < .4*sum(c.isalpha() for c in L.x):                         # deux mots a majuscule cote a cote : « Elm Park » ne devient pas « Oak Park » ; un sigle ne change pas de lettre
        suite = {(a[0], b[0]) for a, b in zip(T.W, T.W[1:]) if T.x[a[1]].isupper() and T.x[b[1]].isupper() and T.t[a[2]:b[1]] == " "}
        for a, b in zip(L.W, L.W[1:]):
            if L.x[a[1]].isupper() and L.x[b[1]].isupper() and L.t[a[2]:b[1]] == " " and (a[0] in Tw) != (b[0] in Tw) and any((x == a[0] and y not in Mw) or (y == b[0] and x not in Mw) for x, y in suite): P.append(("nom", "", a[1], b[2]))
        sig = [w for w, i, j in T.W if j-i > 2 and T.x[i:j].isupper() and w not in Mw]
        for w, i, j in L.W:
            if sig and j-i > 2 and L.x[i:j].isupper() and w not in Tw and any(len(x) == len(w) and sum(p != q for p, q in zip(x, w)) == 1 for x in sig): P.append(("mot", "", i, j))
    if T.D is not None:
        un = {m[1]: m for m in re.finditer(r"\b(?:une?|one|single|1) ([a-z]{3,})", L.t)}
        for d in TD:
            if d.k == "nb" and d.v == 2 and d.lettres and d.suite and un and not any(k.v == 2 for k in K if k.k == "nb" and k.force != "mou"):
                m = next((m for w, m in un.items() if _racine(w) == _racine(d.suite)), None)
                if m: P.append(("sens", "", m.start(), m.end()))
    for m in _ORDI.finditer(L.t):
        v = {"s": 2, "d": 2, "t": 3, "f": 4, "q": 4, "c": 5}[m[1][0]]+(m[1] == "fifth")
        if m[2] not in VIDES and m[2] not in ("time", "times", "fois", "main", "hand", "chance", "thought", "thoughts", "option", "degre", "partie", "part") and _y_est(m[2], Tw) and not any(d.k == "nb" and d.v == v for d in T.D) and not re.search(rf"\b(?:{v}(?:nd|rd|th|e|eme)?|relance|follow-?up|again|encore|autre|another|dernier|last)\b", T.t): P.append(("nombre", "", m.start(), m.end()))
    for d in N:                                                                                 # « lundi matin » devenu « lundi » : une heure plus loin dans la phrase parle d'autre chose
        if not any(e.k == "h" and d.k == "j" and any(q.k == "j" and egal(d, q) and -26 < e.i-q.j < 26 for q in TD) for e in TD):
            if d.k == "j" and (m := re.match(r" (matin|soir|aprem|apres-midi|morning|evening|afternoon|night)\b", L.t[d.j:])) and any(egal(d, e) for e in TD) and not any(m[1] in g and any(re.search(rf"\b{w}\b", T.t) for w in g) for g in _MOMENT): P.append(("heure", "", d.i, d.j+m.end()))
    V1 = {}
    for m in _VENIR.finditer(L.t): a, b = next(((a, b) for a, b in _phrases(L) if a <= m.start() < b)); V1.setdefault(m[1] or m[2], []).append((bool(_NONV.search(L.t[max(a, m.start()-12):min(b, m.end()+5)])), m))
    for w, X in V1.items():
        if all(n for n, _ in X):
            Y = [m for m in _VENIR.finditer(T.t) if (m[1] or m[2]) == w]
            if Y and not any(_NONV.search(T.t[max(0, m.start()-25):m.end()+6]) for m in Y): P.append(("interdit", "", X[0][1].start()-min(12, X[0][1].start()), X[0][1].end()))
    for m in _TAIRE.finditer(L.t):                                                              # « dis pas que j'etais au concert »
        O = [(w, i, j) for w, i, j in L.W if m.end()-1 <= i < m.end()+45 and len(w) > 3 and w not in VIDES and "noun" in natures(w, "fr") | natures(w, "en")][:3]
        if O and not re.search(r"[.!?;\n]", L.t[m.end():O[0][1]]) and not any(_y_est(w, Tw) for w, *_ in O): P.append(("interdit", "", m.start(), O[0][2]))
    for m in _RIEN.finditer(L.t):
        if not re.search(_NEG1.pattern+r"|\b(?:inchang\w*|unchanged|untouched|intact\w*|as is|tel\w* quel\w*|alone|uniquement|seulement|only|just|juste|sauf|except)\b", T.t): P.append(("interdit", "", max(0, m.start()-14), m.end()))
    return P
_LANGUES = S('''french francais francaise english anglais anglaise german allemand allemande spanish espagnol espagnole italian italien italienne chinese chinois chinoise japanese japonais japonaise arabic arabe russian russe portuguese portugais dutch neerlandais korean coreen turkish turc hindi latin greek grec swiss suisse american americain european europeen british britannique internet fahrenheit celsius dieu god noel christmas easter paques halloween thanksgiving bonjour hello merci thanks''')
def _apostrophe(L, f, Tw):
    """La personne parle a quelqu'un a cote d'elle : rien de cette phrase n'est dans le texte."""
    a = max((m.end() for m in re.finditer(r"[.!?;,\n]", L.m[:f.i])), default=0); m = re.search(r"[.!?;,\n]", L.m[f.j:]); b = f.j+m.start() if m else len(L.m)
    if not re.fullmatch(r"\W*(?:(?:et |and )?(?:non|oui|no|yes|hey|he|oh|ah|eh|wesh|salut|attends|wait|ok|merci|thanks|thx|coucou|bon|putain)[ ,]*|(?:merci|thanks|thx)\b.*)?", L.m[a:f.i]): return False
    A = [w for w, i, _ in L.W if a <= i < b and i != f.i and w not in VIDES]; return bool(A) and not any(_y_est(w, Tw) for w in A)
_BLOC = re.compile(r"[!-~]{300,}")
@lru_cache(256)
def bilan(msg, texte):
    """(perdus, inventes) : [(nature, valeur, extrait)]. Ce qui est certain ; la nature « doute » est seulement a relire."""
    if _BLOC.search(msg) or _BLOC.search(texte):                                                # une suite geante sans espace n'est pas un mot : trente secondes de calcul, ou un nombre infini
        court = lambda x: _BLOC.sub(lambda m: m[0][:60], x); P, Q = bilan(court(msg), court(texte)); return P+tuple(("code", m[0][:40], m[0][:40]) for m in _BLOC.finditer(msg) if m[0] not in texte), Q
    L = message(msg); T = _lire(texte); P, Q = [], []; TD = [d for d in T.D if d.force != "puce"]; A = [d for d in L.D if d.force == "abandonne"]; K = [d for d in L.D if d.force not in ("abandonne", "puce")]
    if not texte.strip(): return (("tout", "", _bout(msg, 0, min(40, len(msg)))),), ()
    Tc = _colle(texte); Mc = _colle(msg); Tw = {w for w, *_ in T.W}; Mw = {w for w, *_ in L.W}
    def present(f):
        if f.k in ("lien", "chemin", "code"): return f.v in Tc or any(d.k == f.k and len(d.v) > 8 and f.v.startswith(d.v) for d in TD)
        if f.k == "tel": return f.v.lstrip("0") in Tc or f.v[-8:] in Tc
        if f.k == "nom": return any(w in Tw or len(w) > 4 and w in T.t for w in _g(f.v)) or len(f.v) > 4 and f.v in Tc or " " in f.v and f.v in T.t or f.force == "mou" and f.lettres and _y_est(f.v, Tw)
        if any(egal(f, d) for d in TD): return True
        if f.k == "nb" and f.v == 1 and re.search(r"\b(?:une?|one|an?|single|seule?|unique)\b", T.t): return True
        if f.k == "nb": return _nb(f.v) in T.refs 
        if f.k == "d": return any(d.k == "nb" and d.v == f.v[0] and d.u is None for d in TD) and any(d.k in ("mo", "d") and f.v[1] == (d.v if d.k == "mo" else d.v[1]) for d in TD)
        return f.k == "j" and f.v > 4 and T.weekend
    perdus = []
    for f in K:
        if f.k == "nom" and f.force in ("sur", "mou") and not present(f) and _apostrophe(L, f, Tw): continue
        if f.force == "sur" and not (f.k == "nom" and len(f.v) < 3) and not present(f): perdus.append(f); P.append((NATURE[f.k], msg[f.i:f.j], _bout(msg, f.i, f.j)))
        elif f.force == "mou" and f.k == "nom" and not f.lettres and not present(f) and not any(w[0] == f.v[0] and (_racine(w) == _racine(f.v) or len(f.v) > 3 and (w.startswith(f.v) or f.v.startswith(w) and len(w) > 3) or difflib.SequenceMatcher(None, w, f.v).ratio() >= .84) for w in Tw) and (not connu(f.v) or msg[f.i+1:f.j].islower() and f.j-f.i > 3 and f.v not in _LANGUES and not re.match(r"['’ -]?[A-Z]", msg[f.j:f.j+2])): P.append(("nom", msg[f.i:f.j], _bout(msg, f.i, f.j)))
        elif f.force == "mou" and f.k == "nom" and f.lettres and not _y_est(f.v, Tw) and f.v not in Tc: P.append(("nom", msg[f.i:f.j], _bout(msg, f.i, f.j)))
        elif f.force == "doute" and f.k == "nb" and f.g and not present(f) and not present(f.g) and not (f.g.g and present(f.g.g)): P.append((NATURE[f.k], msg[f.i:f.j], _bout(msg, f.i, f.j)))
    # multiplicite : le meme nombre dit pour deux choses, les deux choses sont la, un des nombres a disparu
    N = [d for d in K if d.k == "nb" and d.force == "sur" and d.suite]
    for n, a in enumerate(N):
        a_ = a
        for b in N[n+1:]:
            if a.v == b.v and not a.u and not b.u and not _proche(a.suite, b.suite) and sum(d.k == "nb" and d.v == a.v for d in TD) == 1 and _y_est(a.suite, Tw) and _y_est(b.suite, Tw) and not re.search(rf"\b(?:{_R[3:-1]}|l'inverse)\b", L.m[a.j:b.i]) and not re.search(r"\b(?:chacun\w*|chaque|each|every|egalement|autant|as many|same|meme)\b", next((T.t[a:b] for q in TD if q.k == "nb" and q.v == a_.v for a, b in _phrases(T) if a <= q.i < b), "")):
                d = next(d for d in TD if d.k == "nb" and d.v == a.v); q = b if d.suite and _proche(a.suite, d.suite) else a
                if not re.match(r"[^.,;\n]{0,30} (?:et|and) (?:de |d')?"+re.escape(q.suite[:4]), T.t[d.j:]): P.append(("nombre", msg[q.i:q.j], _bout(msg, q.i, q.j)))
    for d in TD:
        if d.k in ("lien", "chemin", "code"):
            if d.v not in Mc and not (d.k == "code" and len(d.v) < 4): Q.append((NATURE[d.k], texte[d.i:d.j], _bout(texte, d.i, d.j)))
            continue
        if d.k == "tel": 
            if d.v[-8:] not in Mc: Q.append(("telephone", texte[d.i:d.j], _bout(texte, d.i, d.j)))
            continue
        if d.k == "nom":
            if d.force == "mou" or not texte[d.i].isupper() or any(w in Mw or len(w) > 4 and w in L.t for w in _g(d.v)) and not any(egal(d, a) for a in A) or d.v in Mc and not any(egal(d, a) for a in A): continue
            if any(egal(d, a) for a in A):
                if any(egal(d, k) for k in K if k.k == "nom") or _AUTRE.search(T.t[:d.i]): continue
            elif _y_est(d.v, {w for w in Mw if len(w) > 3 and not connu(w)}): continue
            Q.append(("nom", texte[d.i:d.j], _bout(texte, d.i, d.j))); continue
        if d.force == "mou": continue
        ok = [k for k in K if egal(k, d)]
        if ok:
            # meme nombre, mais une unite que le message ne dit nulle part
            if d.k == "nb" and d.u and d.u[1] != "an" and all(k.k == "nb" and k.u is None for k in ok) and not (d.u[1] == "pt" and re.search(r"\b(?:font|police|taille|size|texte?|title|titre)\b", L.t)) and not _unite_dite(d.u, L) and d.u[0] in ("argent", "poids", "pt", "long", "oct", "vol", "surf", "part", "duree", "age"): Q.append(("unite", texte[d.i:d.j], _bout(texte, d.i, d.j)))
            continue
        ab = [a for a in A if egal(a, d)]
        if ab and _AUTRE.search(T.t[:d.i]): continue
        if not ab and d.k == "nb" and _nb(d.v) in L.refs: continue
        if d.k == "nb" and d.v <= 3 and d.lettres and not d.u and not ab and d.v < 3: continue
        if d.k == "nb" and d.v < 2 and not ab and d.lettres: continue
        if d.k == "nb" and d.v == 2 and re.search(r"\bevery other\b|\bbiweekly\b", L.t): continue
        if d.k == "mo" and any(k.k in ("d", "mo") and d.v in (k.v if k.k == "d" else (k.v,)) for k in K): continue
        if d.k == "d" and any(k.k == "nb" and k.v == d.v[0] and k.u is None for k in K) and any(k.k in ("mo", "d") and d.v[1] in (k.v if k.k == "d" else (k.v,)) for k in K): continue
        if d.k == "nb" and d.u and any(k.k == "nb" and k.v == d.v and k.u for k in K): Q.append(("unite", texte[d.i:d.j], _bout(texte, d.i, d.j))); continue
        if d.k == "nb" and not ab and _calcule(d, K): continue
        Q.append((NATURE[d.k], texte[d.i:d.j], _bout(texte, d.i, d.j)))
    P += [(n, v if v else msg[i:j], _bout(msg, i, j) if n == "terme" else _entier(msg, i, j)) for n, v, i, j in _perdus_liste(L, T)+_juge_interdits(L, T)]
    for n, v, i, j in _echanges(L, T)+_attaches(L, T, TD, K, Tw, Mw):                         # la valeur est la, ce qui la relie a tourne : une note de sens, avec sa phrase
        tous = n == "sens" or all(w in Tw or a >= j or b <= i or len(w) < 3 or w in VIDES for w, a, b in L.W); x = relations.extrait(L, i, j) if tous else _entier(msg, i, j); P.append(("sens" if tous else n, x, x))
    Q += [(n, v, _bout(texte, i, j)) for n, v, i, j in _deformes(L, T)]
    import garde
    P += [("sens", x, x) for i, j in garde.conditions(msg, texte) for x in [_bout(msg, i, j)]]      # « si tu l'aimes pas, change-le » rendu « si tu l'aimes » : montre
    for R, Z in zip((P, Q), relations.ecarts(L, T, K, TD)):                                   # le sens : jamais deux notes pour le meme endroit
        for x, sur in Z:                                                                      # un fait et son sens ont tourne ensemble : c'est la note de sens qui reste, le tri ne la tait pas
            m = next((n for n, y in enumerate(R) if cle(x) in cle(y[2]) or cle(y[2]) in cle(x)), None)
            if m is None: R.append(("sens" if sur else "doute", x, x))
            elif sur and R[m][0] != "sens": R[m] = ("sens", R[m][2], max(R[m][2], x, key=len))
    if (J := {d.v for d in K if d.k == "j" and d.v < 7 and _SAUFJ.search(L.t[:d.i])}) and (m := _JOURS.search(T.t)):      # « tous les jours sauf dimanche » : « du lundi au samedi »
        a, b = ([d.v for d in TD if d.k == "j" and d.i == m.start(z)] for z in (1, 2))
        if a and b and J == set(range(7))-{(a[0]+n) % 7 for n in range((b[0]-a[0]) % 7+1)}: P, Q = [x for x in P if x[0] != "jour"], [x for x in Q if x[0] != "jour"]
    return tuple(P), tuple(Q)
_SAUFJ = re.compile(r"\b(?:sauf|except|but|hormis|excepte|a part)(?: (?:le|les|on|for|the))? ?[a-z]*$"); _JOURS = re.compile(r"\b([a-z]{3,}) ?(?:au|to|through|a|-) ?([a-z]{3,})\b")
def _unite_dite(u, L): return any(UNI.get(w, (0, 0))[1] == u[1] for w, *_ in L.W) or any(d.u and d.k == "nb" and d.u[:2] == u[:2] and False for d in L.D) or u[1] in L.t and len(u[1]) == 1 and not u[1].isalpha()
def _calcule(d, K):
    """Une somme ou un produit de deux nombres du message : « 2 paquets de 6 » -> 12."""
    N = [k.v for k in K if k.k == "nb"]; return any(d.v in (a+b, a*b) for n, a in enumerate(N) for b in N[n+1:]) and d.v > 3 and not d.u

# ---------- 12. l'interface ----------
def faits(msg, lang="fr"):
    L = message(msg); R = [Fait(NATURE[d.k], msg[d.i:d.j], repr(d), d.i, d.force == "abandonne") for d in L.D if d.force not in ("mou", "puce")]
    return sorted(R+[Fait("interdit", msg[i:j], a, i, False) for a, _, i, j, *_ in L.interdits]+[Fait("terme", w, w, i, any(_proche(w, z) for z in r)) for _, I, r in L.termes for run in I for w, _, i in run], key=lambda f: f.position)
def _ex(L): return list(dict.fromkeys(x for *_, x in L))
def examiner(msg, texte, lang="fr"): P, Q = bilan(msg, texte); return {"perdus": _ex(P), "inventes": _ex(Q)}
POIDS = {"doute": 0, "tout": 99, "interdit": 3, "sens": 3, "lien": 3, "chemin": 3, "telephone": 3, "code": 2, "nombre": 2, "heure": 2, "date": 2, "jour": 2, "unite": 2, "nom": 2, "terme": 1, "mot": 2}
def choisir(msg, versions, lang="fr"):
    """La version avec le moins de fautes ; a egalite, la premiere."""
    C = [sum(POIDS[n] for X in bilan(msg, s) for n, *_ in X) for s in versions]; return C.index(min(C)) if C else 0
MONTRES = 3                                                                                  # l'appli n'affiche que trois doutes (composer : D[:3])
def notes(P, Q, L, lang="fr"):
    """Ce que le filet ajoute aux notes deja la (L), le plus grave d'abord."""
    neuf = []; dit = lambda v, K: any(re.search(r"(?<!\w)"+re.escape(cle(v))+r"(?!\w)", cle(str(y))) for y in K)
    for tete, X in (("", sorted(P, key=lambda p: -POIDS[p[0]])), ("added: " if lang == "en" else "ajouté : ", Q)):
        for n, v, x in X:
            if (tete or not dit(v, L)) and not any(tete+x == y or v and tete == y[:len(tete)] and dit(v, [y]) for y in neuf): neuf.append(relations.Sens(tete+x) if n in ("sens", "doute") else tete+x); neuf[-1].__dict__.update(doute=True) if n == "doute" else None
    return neuf
def passer(msg, texte, doutes, lang="fr"):
    """Le texte ne bouge jamais. Les doutes deja la restent ; ceux du filet s'ajoutent, MONTRES au plus : le dernier reunit le reste, rien ne se perd en silence."""
    P, Q = bilan(msg, texte); L = list(doutes or []); neuf = notes(P, Q, L, lang)
    place = max(0, MONTRES-len(L))
    if len(neuf) <= place: return texte, L+neuf
    if place: return texte, L+neuf[:place-1]+[" ; ".join(neuf[place-1:])]
    return texte, L[:-1]+[" ; ".join([str(L[-1])]+neuf)]
import relations                                                                             # a la fin : relations lit les tables d'ici
