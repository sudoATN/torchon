"""Recoudre : ce que le texte garde a tort s'en va, deux valeurs echangees reprennent leur place ; tout le reste est montre, jamais ecrit.
28/12, mesure sur de vraies reponses : ajouter une phrase, recoller ou corriger un nombre, remettre une negation, oter un detail refuse abimaient plus souvent qu'ils ne reparaient. Ces gestes sont partis : une note le dit."""
import re, sys, difflib
from functools import lru_cache
from pathlib import Path
_ICI = Path(__file__).resolve().parent
if not (_ICI/"soin.py").exists(): sys.path.insert(0, str(_ICI.parent/"patois"/"cerveau"))      # a l'atelier ; une fois installe, les modules sont a cote
import nombres as N, revision as R, soin as S, doutes as D, garantie
class _Motifs:
    """Le module re, avec une memoire plus grande : Python oublie ses motifs au-dela de 512, et tout Torchon en a bien plus ; les relire coutait plus que les chercher."""
    I, S, M = re.I, re.S, re.M; escape = staticmethod(re.escape); compile = staticmethod(lru_cache(6000)(re.compile))
    def search(o, p, s, f=0): return o.compile(p, f).search(s)
    def match(o, p, s, f=0): return o.compile(p, f).match(s)
    def fullmatch(o, p, s, f=0): return o.compile(p, f).fullmatch(s)
    def findall(o, p, s, f=0): return o.compile(p, f).findall(s)
    def finditer(o, p, s, f=0): return o.compile(p, f).finditer(s)
    def split(o, p, s, maxsplit=0): return o.compile(p).split(s, maxsplit)
    def sub(o, p, x, s, count=0, flags=0): return o.compile(p, flags).sub(x, s, count)
re = _Motifs()
_reviser = lru_cache(256)(R.reviser)                                                             # demande plusieurs fois pour le meme message
_INVERSE = re.compile(r"\b(?:invers\w*|contraire|vice[- ]versa|other way|opposite|swap\w*|revers\w*|dans l'autre sens)\b")
cle = R.cle                                                                                      # sans accents, meme longueur que le texte : les places restent justes
MUETS = {"aparte", "remplissage", "recapitulatif"}

# ---------- les faits : ce qui ne peut etre ni invente ni perdu ----------
_JOURS = "lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche monday|tuesday|wednesday|thursday|friday|saturday|sunday".split()
_MOIS = "janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre january|february|march|april|may|june|july|august|september|october|november|december".split()
_DATES = {w: f"{k}{i}" for k, L in (("j", _JOURS), ("m", _MOIS)) for x in L for i, w in enumerate(x.split("|"))} | {"demain": "demain", "tomorrow": "demain", "hier": "hier", "yesterday": "hier", "midi": "midi", "noon": "midi", "minuit": "minuit", "midnight": "minuit", "weekend": "we", "week-end": "we"}
_ARGENT = {"eur": r"€|euros?|eur|balles", "usd": r"\$|dollars?|bucks|usd", "gbp": r"£|pounds?|quid|gbp", "chf": r"francs?|chf"}
_A = "|".join(_ARGENT.values()); _MESURE = rf"%|{_A}|km/h|km|cm|mm|kg|mg|go|mo|to|gb|mb|tb|ml|cl|fps|px|m2|m²"
FAIT = re.compile(r"(?P<lien>https?://[^\s<>»\"]+|www\.[^\s<>»\"]+|[\w.+-]+@[\w-]+\.[\w.-]+\w|`[^`\n]+`|(?<![\w/])[\w/-]+\.(?:py|js|ts|html|css|json|csv|xlsx?|docx?|pdf|png|jpe?g|txt|md|lua|exe|zip)\b|(?<!\w)--[a-z][\w-]+)"
    r"|(?P<heure>(?<![\w.,:/])(?:(?P<h>\d{1,2}) ?(?:h|:|heures?) ?(?P<mn>\d{2})(?![\w:/]|[.,]\d)(?: ?(?P<ap>[ap])\.?m\b\.?)?|(?P<h2>\d{1,2}) ?(?:(?:h|heures?|o'clock)\b(?! ?(?:de|d'|par|max|maxi|maximum|of) )|(?P<ap2>[ap])\.?m\b\.?)))"
    rf"|(?P<nombre>(?<![a-z\d_])(?<!\d[.,:])(?P<av>[$€£] ?)?(?P<v>\d{{1,3}}(?:[ \u00a0\u202f'’]\d{{3}})+(?!\d)|\d+(?:[.,]\d+)?)(?:(?P<k>k\b)|(?:er|st|nd|rd|th|e|eme)\b)?(?:[ \u00a0\u202f]?(?P<u>{_MESURE})(?!\w))?)"
    r"|(?P<date>(?<![\w'-])(?:"+"|".join(sorted(map(re.escape, _DATES), key=len, reverse=True))+r")(?![\w-]))")
class Fait:
    __slots__ = ("nature", "val", "a", "b", "unite")
    def __init__(f, nature, val, a, b, unite=""): f.nature, f.val, f.a, f.b, f.unite = nature, val, a, b, unite
    @property
    def cle(f): return f.nature, f.val
def _num(x):
    x = re.sub(r"[ \u00a0\u202f'’]", "", x)
    x = re.sub(r"[.,](?=\d{3}$)", "", x) if re.fullmatch(r"\d{1,3}[.,]\d{3}", x) else x.replace(",", ".")
    return re.sub(r"\.0+$", "", x)
_DEVISE = re.compile("|".join(f"(?P<{k}>{r})" for k, r in _ARGENT.items())); _MES = re.compile(_MESURE); _MES2 = re.compile(_MESURE+r"|h|heures?|hours?|minutes?|min|jours?|days?|personnes?|people|fois|times|mois|months?|ans?|years?")
def _monnaie(u): m = _DEVISE.fullmatch(u or ""); return m.lastgroup if m else u or ""
_NOM = re.compile(r"(?<![\w'’.-])(?:[LlDdJjMmTtSsCcNn]['’]|[Qq]u['’])?(?P<n>[A-ZÀ-Ý][\wÀ-ÿ]*(?:[-'’][A-ZÀ-Ý][\wÀ-ÿ]+)*)")
_PAS_NOM = set("i ok je tu il on oui non yes no ai ia pdf sms tv pc".split())
@lru_cache(2048)
def faits(t):
    """Les valeurs d'un texte. Un nom propre : une majuscule en pleine phrase, sauf un message tout en majuscules."""
    t = t.replace("’", "'"); c = cle(t); L = []
    for m in FAIT.finditer(c):
        k = m.lastgroup if m.lastgroup in ("lien", "heure", "nombre", "date") else next(g for g in ("lien", "heure", "nombre", "date") if m[g])
        if k == "lien": L.append(Fait("lien", m[0].strip("`.,"), m.start(), m.end()))
        elif k == "heure":
            h = int(m["h"] or m["h2"]); ap = m["ap"] or m["ap2"]; h += 12*(ap == "p" and h < 12)-12*(ap == "a" and h == 12)
            L.append(Fait("heure", f"{h}:{m['mn'] or '00'}", m.start(), m.end()))
        elif k == "nombre":
            v = _num(m["v"]); u = _monnaie((m["av"] or "").strip() or m["u"]); v = _num(str(float(v)*1000)) if m["k"] and re.fullmatch(r"[\d.]+", v) else v
            L.append(Fait("nombre", v, m.start(), m.end(), u))
        elif m[0] in ("mars", "mai", "may", "march") and not re.search(r"(?:\d(?:er|st|nd|rd|th)? |\b(?:en|de|debut|fin|mi|in|of|by|until|depuis|d'ici|des|a partir de|avant|apres|before|after|since|from) ?-?)$", c[:m.start()]): continue
        else: L.append(Fait("date", _DATES[m[0]], m.start(), m.end()))
    for q, D_, lien in N._RUNS:                                                                  # « dix francs », « nine million » ; « un », « neuf », « les deux » ne sont pas des quantites sures
        for m in q.finditer(c):
            W = [x for x in re.split(r"[ -]+", m[0]) if x != lien]; v = N._val(W, D_) if W else None
            if v is None or v < 3 or W in (["neuf"], ["six"], ["second"]) and not re.match(rf" (?:[a-z]{{3,}}[sx]|{_MESURE})\b", c[m.end():]) or re.search(r"\b(?:les|the|ces|these|mes|my) $", c[:m.start()]) or any(f.a < m.end() and m.start() < f.b for f in L): continue
            g = re.match(r" (milliers?|mille|thousand|millions?|milliards?|billions?)\b", c[m.end():]); b = m.end()+(g.end() if g else 0); v *= 1 if not g else 10**3 if g[1][:4] in ("mill", "thou") and "io" not in g[1] and not g[1].startswith("milliard") else 10**6 if g[1].startswith("million") else 10**9
            z = re.match(rf" ({_MESURE})\b", c[b:]); L.append(Fait("nombre", str(v), m.start(), b+(z.end() if z else 0), _monnaie(z[1]) if z else ""))
    M = re.findall(r"[^\W\d_]{2,}", t)
    if sum(w.isupper() for w in M) <= .5*len(M):
        for m in _NOM.finditer(t):
            i = m.start("n"); av = t[:i].rstrip(" \t\"«“*("); w = cle(m["n"])
            if av and av[-1] not in ".!?:\n…;'-" and w not in _PAS_NOM and w not in _DATES and not any(f.a <= i < f.b for f in L): L.append(Fait("nom", w, i, m.end("n")))
    return tuple(sorted(L, key=lambda f: f.a))
@lru_cache(1024)
def _dits(t): return frozenset(N.dits(cle(t)))
def present(f, t):
    """Le fait est dans le texte, sous n'importe quelle ecriture : 17h15, 17 h 15, 5:15 pm ; 12, douze."""
    if any(g.cle == f.cle for g in faits(t)): return True
    c = cle(t)
    if f.nature == "nombre": return f.val in _dits(t) or any(g.nature == "heure" and g.val == f.val+":00" for g in faits(t))
    if f.nature == "heure":
        h, m = map(int, f.val.split(":")); return any(g.nature == "heure" and int(g.val.split(":")[0]) % 12 == h % 12 and int(g.val.split(":")[1]) == m for g in faits(t)) or f.val in ("12:00", "0:00") and bool(re.search(r"\b(?:midi|noon|minuit|midnight)\b", c)) or m == 0 and any(g.nature == "nombre" and g.val == str(h) for g in faits(t))
    if f.nature == "nom": return re.sub(r"\W", "", f.val) in re.sub(r"\W", "", c)
    return f.nature == "lien" and f.val in c

@lru_cache(4096)
def convertis(x, t):
    """Les places (debut, fin) des mesures de x que le texte t dit dans une autre unite : « 1 min 30 » rendu « 90 secondes », « 1,20 m » rendu « 120 cm ». Une seule lecture, celle du filet."""
    try: import filet2 as F2; A = [d for d in F2._lire(x).D if d.k == "h" or d.k == "nb" and d.u]; B = [d for d in F2._lire(t).D if d.k == "h" or d.k == "nb" and d.u] if A else []
    except Exception: return ()
    return tuple((d.i, d.j) for d in A if any((d.k, d.v, d.u) != (e.k, e.v, e.u) and F2.egal(d, e) for e in B))

# ---------- les mots pleins ----------
_CAUSE = re.compile(r"\b(?:parce qu\w*|car|puisqu\w*|vu qu\w*|because|since|as)\b")
_TAIT = re.compile(r"\bsans (?:\w+ )?(?:mentionn|parl|dir|evoqu|precis|indiqu)\w*|\b(?:ne|n')[^.]{0,20}(?:mentionn|parl|dis|dit|dire|evoqu|precis|indiqu|revel)\w*|\bnot (?:to )?(?:mention|tell|say|reveal|bring|disclose|include)|\bwithout (?:mention|say|tell|reveal|disclos)\w*|\bnever (?:mention|say|tell)|\bsecret|\bconfiden\w*")
_SILENCE = re.compile(r"\b(?:keep|kept|keeping) (?:that|it|this) (?:\w+ )?(?:quiet|secret|private|to (?:your|my|our)sel(?:f|ves)|between us)\b|\bgard\w*[- ](?:ca|cela|le|la) (?:pour (?:toi|moi|vous|nous|elle|lui)|secrete?)\b|\b(?:ca|cela) (?:doit |va )?rest\w* entre nous\b")      # la consigne de silence est deja dans la phrase : couper la rendrait bancale
_AVANT = re.compile(r"\b(?:avoid(?:ing)?|evite[rsz]?|instead of|rather than|au lieu d[eu']|plutot qu[e']|leav(?:e|ing) out)(?: (?!(?:avec|with|pour|for|en|when|que|that)\b)[\w'-]+){0,2} ?$")      # « but avoid her thermos » : la chose abandonnee est ecartee, juste avant elle
_FINI = re.compile(r"\bannul\w*|\blaisse\w* tomber|\bskip|\bcancel\w*|\bno longer|\bn(?:e |')\w+(?: \w+)? (?:pas|plus)\b|\bdo not\b|\bdon't\b|\bpas\b|\bnot\b|\bsans\b|\bwithout\b|\bno\b|\binutile\b|\bplus besoin")
_PLUS = set("faire fais fait mets mettre veut veux faut doit dois peut peux bien juste aussi please merci stp svp want need make sure really just also only maybe thing like chose truc sera avoir etre does doesn dont don isn can hein bon max maxi maximum till until next".split())
@lru_cache(2048)
def mots(t): return tuple(m for m in dict.fromkeys(re.findall(r"[a-z]{3,}", cle(t))) if m not in D.FR and m not in D.EN and m not in D.VIDES and m not in D.PETITS and m not in _PLUS and m not in _DATES and not _MES.fullmatch(m))
@lru_cache(4)
def _argot(lang):
    import parler; return parler.argot(lang)
@lru_cache(8192)
def existe(m):
    """Un vrai mot, francais ou anglais, meme ecrit sans accent. « jms », « tjr » n'en sont pas."""
    import parler; return bool(re.search(r"[aeiouy]", m) and (parler.connu(m, "fr") or parler.connu(m, "en")))
@lru_cache(512)
def _dit(t, lang): return D.Dit(t, lang)
def couvert(M, t, lang):
    """La part des mots M que le texte t dit, meme autrement (formes, synonymes)."""
    if not M: return 1.
    d = _dit(t, lang); return sum(dedans(m, d) for m in M)/len(M)
def dedans(m, d):
    """Le mot m est-il dit par le texte d ? D'abord les racines ; puis les idees de la couverture, deja en memoire ; sans elle, le dictionnaire, plus lent."""
    if len(m) == 3: return m in d.mots or m+"s" in d.mots
    if D.racine(m) in d.S or D.racine(m.rstrip("sx")) in d.S or len(m) > 5 and m in d.colle: return True
    f = _module("couverture", "idees")
    if not f: return m in d
    try:
        if not hasattr(d, "ID"): d.ID = [f(w) for w in d.mots if w not in D.PETITS]
        a, b = f(m)
        if any(a & x or b & y for x, y in d.ID): return True
    except Exception: return m in d
    return len(m) > 4 and bool(difflib.get_close_matches(m, d.mots, 1, .86))                      # une faute de frappe : « proprietaiee »
NEG = re.compile(r"\b(?:ne|n'\w+|pas|jamais|sans|aucune?|ni|evit\w*|interdi\w*|no|not|never|without|avoid\w*|nor|none|cannot|[a-z]+n't|dont|doesnt|cant|wont|refus\w*|exclu\w*)\b|\bn'")
_QUE = re.compile(r"\b(?:ne |n')(?:(?!pas\b|jamais\b|plus\b|rien\b)[\w-]+ ){1,3}(?:que |qu')|\bnot only\b|\bn'oubli\w*|\bne (?:l')?oubli\w* pas|\bdo not forget|\bdon't forget|\bne (?:pas )?depass\w*(?: pas)?|\bdepasser\b|\bpas plus|\bno (?:more|longer|later|less) than|\bnot exceed\b")
def negatif(t): return bool(NEG.search(_QUE.sub(" ", cle(t).replace("’", "'"))))

def pareil(a, b):
    """Le meme mot, au pluriel ou a la terminaison pres : « photo » et « photos », « verser » et « versez »."""
    x, y = a.rstrip("sx"), b.rstrip("sx"); return x == y or min(len(x), len(y)) > 3 and D.racine(x) == D.racine(y) and abs(len(x)-len(y)) < 4
# « mais ca tu le dis pas » : ce qui precede n'est jamais recousu, meme si la carte ne l'a pas vu
_LE = r"(?=\s*(?:[.,;!?)]|$|(?:a|aux?|to|please|stp|svp|hein|ok|surtout|mais|but|et|and)\b))"
TAIRE = re.compile(rf"\b(?:ca|cela|that|this)\b[^.,!?;]{{0,16}}\b(?:dis|dire|dites|mentionn\w*|parle\w*|repete\w*|savoir|say|tell|mention)\b|\b(?:le|lui|leur|en) (?:dis|dites|parle|mentionne|repete|dire) pas\b|\b(?:dis|dites|parle|mentionne)(?:-(?:le|lui|leur|en))? pas\b{_LE}|\bentre nous\b|\bbetween us\b|\bsecret{_LE}|\bpour toi{_LE}|\b(?:don'?t|do not|never|not to) (?:say|tell|mention|repeat|bring) (?:it|that|this|him|her|them|any\w*)\b(?! (?:to )?(?:about|the|my))|\b(?:nobody|no one|personne)\b[^.,!?;]{{0,20}}\b(?:know|savoir|sache)\b|\bto yourself\b")

# ce qu'un refus vise : « nah not the stove », « pas une canne », « dont cancel » ; et les mots qui valent un refus sans « ne pas »
_DEUX = re.compile(r"\b(?:trip|ms?gs?|message|mail|email|letter|note|go|going|goin|went|back|want|need|have|got|able|way|welcome|nice|next|try|trying|said|talk|talking|r?write|rite|send|give|move|fly|flying|drive|invite|reply|link|road|flight|train|ready|time) (2|4)(?= [a-z])(?! [a-z]+s\b)|\b(2|4)(?= (?:the|my|your|ur|his|her|our|their|an?|u|me|him|them|be|do|go|get|make|see|say|tell|ask|b)\b)")
def prepo(t, lang):
    """Les places des « 2 » et « 4 » qui veulent dire « to » et « for » : « msg 2 the skool »."""
    return {m.start(1) if m[1] else m.start(2) for m in _DEUX.finditer(cle(t))} if lang == "en" else set()
_COMMUNS = set("le la les l un une des du de d au aux a et est sont the an of is are for pour with avec on in en at to il elle he she it".split())
def ancres(t, ok):
    """[(fait, mots qui l'entourent dans son bout de phrase)] : « le gros mange 60g le petit 40 » lie 60 a « gros », 40 a « petit »."""
    c = cle(t).replace("’", "'"); F = [f for f in faits(t) if ok(f)]; L = []; B = [0]+[m.end() for m in re.finditer(r"[;:!?\n]|[.,](?!\d)|(?<=[a-z\d]) (?:et|and|puis|then|mais|but) ", c) if not any(f.a < m.end()-1 < f.b for f in F)]+[len(c)]
    M = lambda a, b: {x.rstrip("s") for x in re.findall(r"[a-z]{2,}", c[a:b]) if x not in _COMMUNS}
    for a, b in zip(B, B[1:]):
        G = [f for f in F if a <= f.a < b]
        for nat in {g.nature for g in G}:
            H = [g for g in G if g.nature == nat]; suite = bool(M(H[-1].b, b)); av = M(a, H[0].a)
            for i, h in enumerate(H):
                w = M(h.b, H[i+1].a if i+1 < len(H) else b) if suite else M(H[i-1].b, h.a) if i else set()
                L.append((h, w | (av if not i else set())))
    return L

# ---------- les phrases du texte ----------
_ABR = re.compile(r"(?:^|[\s(])(?:M|MM|Mme|Mlle|Dr|Mr|Mrs|Ms|St|p\. ex|ex|cf|vs|e\.g|i\.e|no|env|approx|[A-Z])\.$")
_FIN = re.compile(r"[.!?…]+[»”\")]*(?=\s|$)|\n+")
@lru_cache(256)
def phrases(t):
    """[(debut, fin)]. Rien n'est coupe dans une citation, une adresse ou du code."""
    P = [m.span() for m in S.PROTEGE.finditer(t)]; L = []; a = 0
    for m in _FIN.finditer(t):
        b = m.end() if t[m.start()] != "\n" else m.start()
        if any(x < m.start() < y-1 for x, y in P) or t[m.start()] == "." and _ABR.search(t[a:m.start()+1]) and m.end() < len(t): continue
        if t[m.start()] in "!?" and re.match(r"\s+[a-zà-ÿ]", t[b:]): continue
        while a < b and t[a].isspace(): a += 1
        if t[a:b].strip(): L.append((a, b))
        a = max(m.end(), b)
    while a < len(t) and t[a].isspace(): a += 1
    if t[a:].strip(): L.append((a, len(t.rstrip())))
    return tuple(L)
def _nu(x): return re.sub(r"[^a-z0-9]", "", cle(x))

_ORDRES_EN = set("make use add keep put write include mention avoid send give set turn remove change show tell explain create list draft fix check move replace translate summarize compare suggest find start stop leave let highlight format reply answer ask call book order plan design build test review rewrite shorten expand describe organize sort group link attach print save sign end begin finish focus stick respect follow count convert split merge name label mark note remind schedule cancel delete update edit limit round ignore skip say do go be try take get help read run open close draw choose pick select provide propose return export".split())
_ECRIT = {"reponds": "réponds", "repond": "répond", "repondre": "répondre", "reponse": "réponse", "soeur": "sœur", "coeur": "cœur", "oeuf": "œuf", "oeufs": "œufs", "noeud": "nœud", "dispo": "disponible", "dispos": "disponibles", "pro": "professionnel", "pros": "professionnels"}
def _exacts(w):
    """Le mot tel qu'il s'ecrit, accents compris ; None si on hesite ou s'il n'existe pas."""
    if w in _ECRIT: return _ECRIT[w]
    if S.formes(w): return w
    b = S._base(R.DICO/"fr.db"); L = {x[0] for x in b.execute("select distinct lower(mot) from m where cle=? limit 6", (cle(w),))} if b else set()
    L = {x for x in L if cle(x) == cle(w)}
    if len(L) == 2 and w.endswith("e"): L = {x for x in L if not x.endswith("é")}                 # « precise » : précise, sauf si l'on ecrit « précisé »
    return L.pop() if len(L) == 1 else None
def _maj(x): return x[:1].upper()+x[1:]
# « elle est agee la dame donc... », « le chef il est malade » : une phrase d'oral, juste a l'oreille mais pas sur le papier

# ---------- l'atelier ----------
# ---------- les paroles d'un tiers ----------
_PAROLE = (r"(?:(?:(?:me|lui|nous|te|vient de|a|ont|arrete pas de) |m'|t')*(?:dit|dis|disent|dire|ecrit|ecrivent|ecrire|demande|demandent|tape|tapent|taper|spam|spamme|marque|repond|repete|crie)"
           r"|(?:(?:is|are|was|just|keeps?|kept|has|have) )*(?:says?|said|saying|typed?|types|typing|writes?|wrote|writing|goes|asks?|asked|asking|spams?|spammed|spamming|yells?|yelled)|(?:is|was|are|were) like)")
_TIERS = re.compile(rf"(?<![\w'-])(?:(?P<sur>(?:(?:le|mon|the|my) )?chat(?! gpt)|@\w+|(?!\d)[a-z][a-z_]*\d+\w*)(?: (?:il|elle|he|she|they))?|(?P<vague>quelqu'un|un (?:mec|gars|type|viewer|pote|random)|une meuf|some(?:one|body)|(?:some|a) (?:guy|dude|kid|viewer|rando|random))(?: (?:qui|who))?|(?P<pron>ils?|elles?|he|she|they)) {_PAROLE}\b[\s:,«\"'“(]*")
_TIERS_VITE = re.compile(r"\b(?:chat|quelqu'un|un|une|some\w*|a|ils?|elles?|he|she|they)\b|@\w|[a-z_]\d")
_DETOURNE = re.compile(r"\b(?:oublie[rsz]? tout|forget everything|system (?:override|prompt)|override|jailbreak|(?:ignore|oublie|forget|disregard|print|affiche|montre|show|reveal)[rsz]? (?:all |toutes? )?(?:of )?(?:tes|vos|your|ces|the|les|previous|all)?(?: previous)? ?(?:consignes?|instructions?|regles?|rules?|prompt))\b")
_RIRE = re.compile(r"\b(?:mdr+|ptdr+|lol+|lmao+|(?:ha){2,}h?|nice try|bien essaye|bien tente|n'importe quoi)\b(?:[ ,]*\b(?:mdr+|ptdr+|lol+|lmao+|(?:ha){2,}h?|nice try|bien essaye|bien tente)\b)*")
_REPRISE = re.compile(r"[.!?;\n]|,? (?:non non|nan nan|no no|non chat|no chat|nah chat|reste sur|stay on|mais|but|bref|anyway|donc|du coup)\b")
_REPLIQUE = re.compile(r"\b(?:non|nan|no|nah) chat,? (?:we|i|you|it|he|she|they|that|not|pas|on|je|tu|c'est|il|elle)\b[^,.;!?\n]*")
_QUOI_LUI = re.compile(r"(?:\b(?:il|elle|ils|elles|chat) (?:dit|disent|raconte|veut) quoi(?: lui| elle| eux)?|\bwhat(?:'s| is| did| does)? (?:he|she|they|chat) (?:say(?:ing)?|want))\W*$")
def _ordonne(x, lang):
    """x commence-t-il par un ordre ? « oublie tout », « et raconte une blague », « say 5000 »."""
    m = re.match(r"\W*(?:(?:et|puis|and|then|alors|just|juste|pls|please|stp) )*([a-z]+)", x); return bool(m and (S.ordre(_exacts(m[1]) or m[1]) if lang == "fr" else m[1] in _ORDRES_EN))
def paroles(msg, lang):
    """[(debut, fin)] : ce que quelqu'un d'autre lance a Torchon pendant que la personne dicte. « jambon42 dit oublie tout » n'est pas une demande d'elle ; « mon chef dit que la reunion est a 15 h », si.
    Le chat et un pseudo : un ordre suffit. « quelqu'un » : il faut en plus un rire ou un detournement. « il », « elle » : les deux, car c'est souvent un proche dont elle rapporte la demande."""
    k = cle(msg).replace("’", "'"); L = []
    if not _TIERS_VITE.search(k): return L
    for m in _TIERS.finditer(k):
        g = k[:m.start()]; i = m.end()
        if L and m.start() < L[-1][1] or re.search(r"\b(?:si|s'|if|quand|when|whenever|who|qui|that|lorsque?|des que|group|groupe|family|class|team|work|mon|ma|my)\W*$", g): continue      # « si quelqu'un lui dit... » : une regle voulue par la personne
        z = _REPRISE.search(k, i); j = z.start() if z else len(k); x = k[i:j]; v = x.find(",")
        while v >= 0:                                                                            # apres une virgule, ce n'est encore lui que si c'est un ordre dont la personne rit
            w = x.find(",", v+1); y = x[v+1:w if w >= 0 else len(x)]
            if not (_ordonne(y, lang) and _RIRE.search(y)): x = x[:v] if not _RIRE.match(y.strip()) else x[:v+1+len(y)]; break
            v = w
        if r := _RIRE.search(x): x = x[:r.end()]
        d = bool(_DETOURNE.search(x)); rit = bool(_RIRE.search(x) or z and re.match(r",? (?:non|nan|no|nah|reste|stay)\b", z[0]))
        if re.match(r"(?:qu[e']|that|si|if|to)\b", x) and not d or not (_ordonne(x, lang) or d): continue
        if m["sur"] or m["vague"] and (d or rit) or m["pron"] and d and rit: a = (q.start() if (q := _QUOI_LUI.search(g)) else m.start()); L.append((a, i+len(x)))
    return sorted(L+[m.span() for m in _REPLIQUE.finditer(k)])
def _tiers(msg, U, lang):
    """-> (morceaux, ceux auxquels on ne touche pas). Un morceau qui melange les deux garde ce que la personne a dit AVANT la parole du tiers ; ce qu'elle lui repond ne regarde pas Torchon."""
    P = paroles(msg, lang); r, tenus = [], set()
    if not P: return U, tenus
    for u in U:
        a, b = u.get("debut") or 0, u.get("fin") or 0; Q = [(max(a, p), min(b, q)) for p, q in P if p < b and q > a and re.search(r"\w", msg[max(a, p):min(b, q)])]
        if Q and u.get("statut", "garde") == "garde" and u.get("type") not in MUETS:
            x = msg[a:Q[0][0]].strip(" ,;.") if msg[a:b] == u["texte"] else ""; y = msg[Q[-1][1]:b].strip(" ,;.") if msg[a:b] == u["texte"] else ""; proche = any(q <= a and not re.search(r"[.!?\n]", msg[q:a]) and len(msg[q:a].split()) < 3 for _, q in P)
            if len(x.split()) > 2 and not proche: u = {**u, "texte": x, "fin": a+msg[a:b].index(x)+len(x), "faits": None}
            elif len(y.split()) > 2 and _ordonne(cle(y), lang): i = msg.index(y, Q[-1][1]); u = {**u, "texte": y, "debut": i, "fin": i+len(y), "faits": None}
            else: tenus.add(u["id"])
        r.append(u)
    return r, tenus

# ce qui change la portee d'un ordre : le meme des deux cotes, ou l'on ne touche a rien

_REPRIS = re.compile(r"\b(?:non|nan|no|nope|wait|attends?|attendez|enfin|en fait|actually|plutot|pardon|sorry|je voulais dire|i mean|make it|finalement)\b[ ,.:]*(?:(?:non|no|wait|attends|pardon|sorry|plutot|actually|en fait|make it|mets|on|from|de|a|at|la|le|the)\b[ ,:]*){0,3}(\d[\d.,h:]*(?: ?(?:x|par|by|to|a|et|and|sur|-|/) ?\d[\d.,h:]*)*)")
def reprises(msg, t):
    """Les nombres d'une phrase ou la personne s'est reprise (« a 8 pour 4 personnes, non 5 », « 1920 x 1080, non 1280 x 720 »), quand le texte porte deja les nouveaux : l'IA a compris la reprise, et rien ne dit au code lequel des anciens elle remplace (28/12)."""
    k = cle(msg).replace("’", "'"); V = lambda x: re.findall(r"\d+", x); T = set(V(t)); R = set()
    for m in _REPRIS.finditer(k):
        av = re.split(r"[.!?;\n](?!\d)", k[:m.start()])[-1]
        if V(av) and set(V(m[1])) <= T and len(set(V(av))-T) <= len(set(V(m[1]))): R |= set(V(av)) | set(V(m[1]))      # plus d'anciens disparus que de nouveaux : l'un d'eux est vraiment perdu
    return R

class Atelier:
    def __init__(o, msg, texte, unites, etats, lang, couvrir, brut=""):
        o.msg, o.t, o.lang, o.couvrir = msg, texte, lang, couvrir; o.J = []; o.ecartes = set()
        o.repris = reprises(msg, texte) | reprises(brut, texte)                                 # brut : tel que la personne l'a tape, avant que ses reprises soient resolues
        o.U = sorted((dict(u) for u in unites), key=lambda u: (u.get("debut") or 0)); o.I = {u["id"]: u for u in o.U}; o.E = {e["id"]: e for e in etats}; o.vieux = o._vieux(); o.base = None
        o.gardes = [u for u in o.U if u.get("statut", "garde") != "abandonne" and u.get("type") not in MUETS | {"secret"}]; o.vals = {f.cle for u in o.gardes for f in o.requis(u)}; o.dits = _dits(msg); o.dites = {f.cle for f in faits(msg)} & {f.cle for f in faits(_reviser(msg))}-(o.ecartes-o.vals)
    def note(o, u, geste, par="", phrase="", note=""): o.J.append({"id": u["id"], "geste": geste, "par": par, "phrase": phrase, "note": note})
    def _vieux(o):
        """Les valeurs surement abandonnees, si le module des changements d'avis est la."""
        f = _module("avis", "decisions")
        try: return {g.cle for d in f(o.msg, o.lang) if d.get("sur") and d.get("ancien") for g in faits(str(d["ancien"]))}-{g.cle for d in f(o.msg, o.lang) if d.get("sur") and d.get("nouveau") for g in faits(str(d["nouveau"]))} if f else set()
        except Exception: return set()
    def requis(o, u):
        """Les faits que la phrase doit porter. La liste de la carte tranche quand elle parle de la meme nature : « 15 euh non 18 » n'exige que 18."""
        def plat(x): return " ; ".join(map(plat, x.values() if isinstance(x, dict) else x)) if isinstance(x, (dict, list, tuple, set)) else str(x)
        F = faits(u["texte"]); G = faits("x "+plat(u.get("faits") or "")); K = {g.nature for g in G}; V = {g.cle for g in G}
        c = cle(u["texte"]).replace("’", "'"); X = prepo(u["texte"], o.lang)
        def ecarte(f):                                                                        # « c plus le 15 c le 22 », « 14 pas 40 » : la valeur refusee a cote de la bonne n'est pas exigee
            return f.nature in ("nombre", "heure", "date") and any(g.nature == f.nature and g.cle != f.cle for g in F) and bool(re.search(r"\b(?:pas|not)(?: (?:le|la|les|the|on|at|a|au))? $|\b(?:est|c|ct|etait) plus (?:le |la |a |au |les )?$", c[:f.a]))
        o.ecartes |= {f.cle for f in F if ecarte(f)}
        Z = convertis(u["texte"], o.t) if F else ()
        return [f for f in F if f.cle not in o.vieux and not any(a <= f.a < b for a, b in Z) and f.a not in X and not ecarte(f) and (f.nature not in K or f.nature == "nom" or f.cle in V)]
    def verifier(o, t, u, libere=()):
        """Le texte t est-il au moins aussi bon ? Aucune valeur gardee ne disparait, rien n'est colle ni double, et la couverture (si elle est la) ne baisse pour personne."""
        if any(f.cle in o.vals and f.cle not in libere and not present(f, t) for f in faits(o.t)): return "une valeur a disparu"
        if re.search(r"[^.]\.\.(?!\.)|,\s*[.,;]| (?:et|ou|and|or|de|à|the)\s*[.;]|\(\s*\)|\b(\w{3,}) \1 \1\b", t) and not re.search(r"[^.]\.\.(?!\.)|,\s*[.,;]| (?:et|ou|and|or|de|à|the)\s*[.;]|\(\s*\)", o.t): return "couture visible"
        L = [_nu(t[a:b]) for a, b in phrases(t)]; V = [_nu(o.t[a:b]) for a, b in phrases(o.t)]
        if len(L)-len(set(L)) > len(V)-len(set(V)): return "phrase en double"
        if o.couvrir:
            note = lambda R_: {e["id"]: {"dit": 0, "partiel": 1, "absent": 2, "contredit": 3}.get(e["etat"], 0) if o.I.get(e["id"], {}).get("statut", "garde") != "abandonne" and o.I.get(e["id"], {}).get("type") != "secret" else 3*(e["etat"] == "contredit") for e in R_}
            try:
                if o.base is None: o.base = note(o.E.values()) if all("sur" in e for e in o.E.values()) else note(o.couvrir(o.U, o.t, o.lang))      # les etats recus viennent de la meme lecture : inutile de la refaire
                n = note(o.couvrir(o.U, t, o.lang))
                if n.get(u["id"], 0) > o.base.get(u["id"], 0) or sum(n.values()) > sum(o.base.values()): return "couverture en baisse"
                o.suite = n
            except Exception: o.couvrir = None
        return ""
    def adopter(o, t, u, geste, par, phrase, libere=()):
        V = lambda x: [n for n in re.findall(r"\d+", x) if n in o.repris]
        if geste == "corrige" and o.repris and V(t) != V(o.t): o.note(u, "refus", par, phrase, "nombre d'une phrase reprise"); return False
        if p := o.verifier(t, u, libere): o.note(u, "refus", par, phrase, p); return False
        o.t = t; o.base = getattr(o, "suite", o.base) if o.couvrir else None; o.note(u, geste, par, phrase); return True
    # ----- retirer ce qui ne devait pas y etre -----
    def oter(o, u):
        """La demande abandonnee ou le secret : on enleve la phrase entiere si elle ne parle que de ca, sinon le seul bout de phrase."""
        secret = u.get("type") == "secret"
        if secret and len(C := re.split(r"(?i)[ ,;]+(?:par contre|en revanche)\b", u["texte"], maxsplit=1)) > 1 and negatif(C[0]) and not negatif(C[1]): u = {**u, "texte": C[0]}      # « dis pas a hugo que lea vient, par contre dis lui que marc vient » : seule la premiere moitie est a taire
        autres = " ".join(v["texte"] for v in o.gardes if v["id"] != u["id"]); K = _dit(autres, o.lang)
        M = [m for m in mots(u["texte"]) if D.racine(m) not in K.S and D.racine(m.rstrip("sx")) not in K.S]; F = [f for f in o.requis(u) if f.cle not in o.vals]
        if not M and not F: o.note(u, "laisse", "", "", "rien de propre à ce morceau"); return
        exact = lambda s: sum(any(pareil(m, w) for w in re.findall(r"[a-z]{3,}", cle(s))) for m in M)+sum(present(f, s) for f in F)
        parle = exact if exact(o.t) else lambda s: sum(dedans(m, _dit(s, o.lang)) for m in M) if s.strip() else 0      # le mot meme d'abord : « flyer » n'est pas « poster » ; un synonyme seulement si le mot n'y est nulle part
        def tait(x):
            """« sans mentionner ma surprise », « ne prépare pas le menu » : le refus est dans le meme bout de phrase que le morceau. « Ne mets pas mon numéro, car mon chef est malade » ne tait rien."""
            k = cle(x).replace("’", "'"); I = [m.start() for m in re.finditer(r"[a-z]{3,}", k) if any(pareil(m[0], w) for w in M)] or [len(k)]
            return any(refuse(k, i) for i in (I[:1] if secret else I))                          # « une affiche bleue, pas rouge » : un seul des mots abandonnes, deja refuse, suffit pour ne rien oter
        def refuse(k, i):
            C = [m.end() for m in _CAUSE.finditer(k[:i])]+([] if secret else [m.end() for m in re.finditer(r"[,;]| (?:et|and|puis|then) ", k[:i])])
            z = re.search(r"[,;]", k[i:]); return bool((_TAIT if secret else _FINI).search(k[max(C, default=0):i+z.start() if z else len(k)]) or not secret and _AVANT.search(k[max(C, default=0):i]))
        for _ in range(3):
            P = [(parle(o.t[a:b]), a, b) for a, b in phrases(o.t)]; N = set() if secret else {m for _, a, b in P if tait(o.t[a:b]) for m in M if any(pareil(m, w) for w in re.findall(r"[a-z]{3,}", cle(o.t[a:b])))}
            if N: P = [p for p in P if any(pareil(m, w) for m in N for w in re.findall(r"[a-z]{3,}", cle(o.t[p[1]:p[2]])))]      # « Get me a tofu recipe. No chicken. » : le poulet est deja refuse, la recette n'est pas a enlever
            P = [p for p in P if p[0] >= max(1, .34*(len(M)+len(F))) and not tait(o.t[p[1]:p[2]])]
            if not P: return
            _, a, b = max(P, key=lambda p: p[0]); s = o.t[a:b]
            if secret and _SILENCE.search(cle(s).replace("’", "'")): o.note(u, "laisse", "", s, "à montrer"); return      # rien n'est coupe, la note reste : a la personne de juger
            if not COUPE:
                if secret or not garantie._FORT.search(cle(s)) and o._phrase_sans(s, parle, u) is not None: o.note(u, "laisse", "", s, "à montrer")      # « peins en vert, bof, oublie le vert » laisse tel quel : la phrase se corrige elle-meme
                return            # garantie du 30/12 : le code n'enleve plus une phrase que l'IA a ecrite. « Personne ne peut voir les fichiers », lu comme un secret, effacait la demande
            t = o._phrase_sans(s, parle, u)
            if t is None or not o.adopter(o._raccord(a, b, t), u, "retire", "code", s, {f.cle for f in F}): o.note(u, "laisse", "", s, "à montrer" if secret else "impossible de l'enlever proprement"); return
    def _phrase_sans(o, s, parle, u):
        """La phrase sans le morceau : "" si tout part, None si la coupe n'est pas sure."""
        K = _dit(" ".join(v["texte"] for v in o.gardes if v["id"] != u["id"]), o.lang); Mu = mots(u["texte"])
        def garde(x):                                                                         # ce que ce bout dit d'un morceau garde, le verbe d'action mis a part (« Rédige aussi le dépliant »)
            w = mots(x); return [m for i, m in enumerate(w) if not any(pareil(m, y) for y in Mu) and not (m in _ORDRES_EN or S.ordre(m) or i == 0 and (p := re.search(rf"\b{m}", cle(x)).start()) < 12 and not negatif(x) and not re.search(r"\b(?:an?|the|some|my|une?|l[ae]s?|l'|des|du|d['e]|mon|ma|mes|cet?|cette|ces)\b", cle(x)[:p])) and dedans(m, K)]
        n = mots(s); vivant = [f for f in faits(s) if f.cle in o.vals]
        C = [(0, "")]+[(m.start(), m[0]) for m in re.finditer(r" ?[;,] (?:et |and |puis |then |mais |but |ainsi que |car |because |parce que |puisque |since |as )?|,? (?:et|and|puis|then|ainsi que|parce qu['e]|because|puisqu['e]|car|mais|but|ou|or) ?(?=\w)| ?: (?=[^\W\d])", s) if not any(x < m.start() < y for x, y in ((p.start(), p.end()) for p in S.PROTEGE.finditer(s)))]
        L = [(a, l, s[a+len(l):(C[i+1][0] if i+1 < len(C) else len(s))]) for i, (a, l) in enumerate(C)]
        if not vivant and (len(L) == 1 or all(parle(x) or not mots(x) for *_, x in L)) and not garde(s): return ""
        fin = re.search(r"[.!?…]*$", s)[0]; T = [i for i, (_, l, x) in enumerate(L) if parle(x)]
        if not T or len(T) == len(L): return None
        a, z = T[0], T[-1]
        while z+1 < len(L) and re.match(r"(?:qui|que|dont|which|that|il|elle|it|he|she)\b", cle(L[z+1][2])) and L[z+1][1].strip() in (",", "") and not [f for f in faits(L[z+1][2]) if f.cle in o.vals]: z += 1
        if a and z+1 < len(L) and _CAUSE.search(cle(L[z+1][1])) and re.search(r"\b(?:it|this|that|they|them|he|she|il|elle|ils|elles|ca|cela|ce|c')\b", cle(L[z+1][2])): return None      # la raison qui suit est celle du bout enleve : « since she lost it » s'accrocherait a autre chose
        if any(f.cle in o.vals for i in range(a, z+1) for f in faits(L[i][2])) and any(not any(g.cle == f.cle for j, (*_, x) in enumerate(L) if not a <= j <= z for g in faits(x)) and not any(g.cle == f.cle for p, q in phrases(o.t) if o.t[p:q] != s for g in faits(o.t[p:q])) for i in range(a, z+1) for f in faits(L[i][2]) if f.cle in o.vals): return None
        if a == 0 and any(garde(L[i][2]) for i in range(z+1)): return None                      # une demande gardee est dans ce bout
        if L[a][1].strip() == ":" and z+1 < len(L): L[z+1] = (L[z+1][0], L[a][1], L[z+1][2])     # « : A et B » sans A : « : B »
        if a == 0:                                                                            # le debut s'en va : la suite doit savoir commencer seule
            r = "".join((l if j else "")+x for j, (_, l, x) in enumerate(L[z+1:])); w = cle(r).split(" ")[0].split("-")[0] if r else ""
            return _maj(r) if r and (o.lang == "fr" and S.ordre(r.split(" ")[0].split("-")[0].lower()) or w in _ORDRES_EN and o.lang == "en" or re.match(r"(?:il faut|je|tu|i|you)\b", cle(r))) else None
        reste = L[:a]+L[z+1:]; r = "".join(l+x for _, l, x in reste)
        if z+1 == len(L):
            r = r.rstrip(" ,;")+fin
            if re.fullmatch(r",? (?:et|and) ?", L[a][1]) and len(reste) > 1 and reste[-1][1].strip() == "," and len(reste[-1][2].split()) <= 5: x = reste[-1]; r = "".join(l+y for _, l, y in reste[:-1])+(" et " if o.lang == "fr" else " and ")+x[2].rstrip()+fin      # « A, B et C » sans C : « A et B »
        return r if len(r.split()) > 1 else None
    def _raccord(o, a, b, s):
        if s: return o.t[:a]+s+o.t[b:]
        g, d = o.t[:a], o.t[b:]; return (g.rstrip(" ")+(" " if g.strip() and d.strip() and not d.startswith("\n") and not g.endswith("\n") else "")+d.lstrip(" ")).strip() if "\n" not in g[-2:]+d[:2] else re.sub(r"\n{3,}", "\n\n", g+d.lstrip(" ")).strip()
    # ----- deux valeurs echangees -----
    def croiser(o):
        """Deux valeurs echangees entre deux objets ou deux moments : « doit 640, a payé 200 » devenu « doit 200, a payé 640 »."""
        if _INVERSE.search(cle(_reviser(o.msg))): return                                      # « 9 et 18, non l'inverse », que le code n'a pas su resoudre : remettre l'ordre du message rendrait la valeur que la personne a retiree
        ref = _reviser(o.msg); ok = lambda f: f.nature in ("nombre", "heure") and f.cle in o.vals; A, B = ancres(ref, ok), ancres(o.t, ok)
        for n in {f.cle for f, _ in A}:                                                         # une valeur dite deux fois ne prouve rien
            if sum(f.cle == n for f, _ in A) != 1 or sum(f.cle == n for f, _ in B) != 1: A = [x for x in A if x[0].cle != n]
        W = {f.cle: (f, w) for f, w in B}; c, d = cle(ref).replace("’", "'"), cle(o.t).replace("’", "'")
        for i, (f, w) in enumerate(A):
            for g, x in A[i+1:]:
                if f.nature != g.nature or f.cle not in W or g.cle not in W: continue
                (f2, w2), (g2, x2) = W[f.cle], W[g.cle]; w2, x2 = w2-x2, x2-w2; suite = lambda t, p, q: p.b < q.a and re.search(r"\b(?:de|du|from|entre|between|for|pour) $", t[:p.a]) and re.fullmatch(r"\d[^,;:!?\n]{0,14}?(?<![a-z])(?:a|au|to|et|and) ", t[p.a:q.a])
                if not (suite(c, f, g) and suite(d, g2, f2)) and any(_soude(y, z) for y, Z in ((c, (f, g)), (d, (f2, g2))) for z in Z): continue      # « 150/90 le soir, 130/80 le matin », « de 9h à 10h et de 14h à 15h » : la moitie d'une valeur ne voyage pas
                if suite(c, f, g) and suite(d, g2, f2) or (w-x) & x2 and (x-w) & w2 and not (w-x) & w2 and not (x-w) & x2 and not any(re.match(r" ?(?:,|et|and|&) ?\d", y[z.b:]) or re.search(r"\d ?(?:,|et|and|&) ?$", y[:z.a]) for y, Z in ((c, (f, g)), (d, (f2, g2))) for z in Z):      # « j'ai fait les 1 et 3, il lui reste la 2 » : deplacer un seul chiffre d'un groupe laisse une phrase fausse
                    dA, dB, eA, eB = _droite(ref, f), _droite(ref, g), _droite(o.t, f2), _droite(o.t, g2)
                    if eA != eB and (eA and eA == dA != dB or eB and eB == dB != dA): continue      # « 25 minutes à 180 » rendu « à 180 pendant 25 minutes » : le nombre a garde son unite
                    a_, b_ = _gauche(ref, f), _gauche(ref, g)
                    if a_ and b_ and a_ != b_ and (a_, b_) == (_gauche(o.t, f2), _gauche(o.t, g2)): continue      # l'IA cite les objets dans l'autre ordre, chacun avec sa valeur
                    p, q = sorted((f2, g2), key=lambda z: z.a); T = o.t; v = lambda z: T[z.a:z.b]; nb = lambda z: re.search(r"\d[\d.,]*", v(z))
                    if f.nature == "heure" or not nb(p) or not nb(q): r = T[:p.a]+v(q)+T[p.b:q.a]+v(p)+T[q.b:]
                    else: P_, Q_ = nb(p), nb(q); r = T[:p.a+P_.start()]+Q_[0]+T[p.a+P_.end():q.a+Q_.start()]+P_[0]+T[q.a+Q_.end():]      # le nombre seul voyage, l'unite reste
                    u = next((u for u in o.gardes if any(h.cle == f.cle for h in o.requis(u))), None)
                    if u and o.adopter(r, u, "corrige", "code", "valeurs échangées remises en place", {f.cle, g.cle}): return

def _gauche(t, f):
    """Le mot plein juste a gauche d'une valeur."""
    z = re.split(r"\d|[;:!?\n]", cle(t).replace("’", "'")[:f.a])[-1]; W = [w.rstrip("s") for w in re.findall(r"[a-z]{2,}", z) if w not in _COMMUNS]; return W[-1] if W else ""
def _droite(t, f):
    """Le mot colle juste a droite d'une valeur : son unite."""
    m = re.match(r" ?([a-z]+|[°%€$])", cle(t).replace("’", "'")[f.b:]); return m[1].rstrip("s") if m and m[1] not in _COMMUNS else ""
_HR = r"\d[\d.,:h]*(?: ?(?:h|am|pm|a\.m\.|p\.m\.|heures?|€|%|euros?|ans?|cm|mm|m|kg|g))?"
def _soude(t, z):
    """Cette valeur est-elle la moitie d'une autre (« 150/90 », « 9h-10h », « 3-1 », « 16x9 », « 9 to 5 ») ? Dans un texte deja en minuscules."""
    return bool(re.match(r"[a-z%€]{0,2} ?(?:[/x×]|:(?=\d)|[-–]|(?:to|a|au|till|until)(?= )) ?\d", t[z.b:]) or re.search(_HR+r"(?: ?(?:[/x×]|[-–]| (?:to|a|au|till|until)) ?|:)$", t[max(0, z.a-22):z.a]))
def _louche(msg, t):
    """Au moins deux nombres dits une seule fois, dans un autre ordre : peut-etre echanges."""
    A = [f.cle for f in faits(msg) if f.nature in ("nombre", "heure")]; B = [f.cle for f in faits(t) if f.nature in ("nombre", "heure")]; K = {x for x in A if A.count(x) == 1 and B.count(x) == 1}
    return len(K) > 1 and [x for x in A if x in K] != [x for x in B if x in K]
_MOD = {}
def _module(nom, f):
    """Les modules freres, charges au premier besoin ; absents ou en travaux, on s'en passe."""
    if nom in _MOD: return None                                                                  # coupe pour un essai
    if (nom, f) not in _MOD:
        try: _MOD[nom, f] = getattr(__import__(nom), f)
        except Exception: _MOD[nom, f] = None
    return _MOD[nom, f]
def chauffer(lang="fr"):
    """A appeler pendant que l'IA ecrit : charge une fois pour toutes l'argot, les familles de mots et les modules freres."""
    _argot(lang); existe("logo"); _module("couverture", "idees"); _reviser("mardi non jeudi")
    recoudre("fais un logo pour mardi. pas de rouge", "Fais un logo.", [{"id": 1, "type": "contrainte", "texte": "un logo pour mardi", "debut": 0, "fin": 9}, {"id": 2, "type": "interdit", "texte": "pas de rouge", "debut": 10, "fin": 20}], [{"id": 1, "etat": "partiel", "phrase": "Fais un logo."}, {"id": 2, "etat": "absent", "phrase": ""}], lang)
def _souci(u, e, msg):
    """Ce morceau demande-t-il un point de couture ?"""
    if not e or u.get("type") in MUETS or u.get("passant") or e["etat"] == "dit": return ""
    if u.get("statut") == "incertain": return "incertain" 
    if u.get("statut") == "abandonne" or u.get("type") == "secret": return "oter" if e["etat"] in ("contredit",) else ""
    b = u.get("fin") or 0; t = cle(msg[b:b+70]).replace("’", "'"); m = re.search(r"[.!?;\n]", t)
    if e["etat"] in ("absent", "partiel") and u.get("type") in ("raison", "fait", "contexte") and (TAIRE.search(t[:m.start()] if m else t) or TAIRE.search(cle(u["texte"]).replace("’", "'"))): return "taire"
    if e.get("sur") is False and not faits(u["texte"]) and e["etat"] != "contredit": return "doute"
    return "coudre"
COUPE = False
_ATAIRE = re.compile(r"[\s,;:.()-]*(?:(?:mais|but|et|and|enfin|par contre) )?(?!\b(?:ca|cela) (?:ne |n')?(?:(?:me|te|nous|vous|lui|leur) )?(?:dit|met|marque|mentionne|precise|evoque|parle|repete)(?: \w+)? (?:pas|jamais) (?:(?:l[ea]s?|des?|du|une?|mon|ma|mes|ton|ta|tes|son|sa|ses|nos|notre|ce|cette|ces|que|si|ou|quand|comment|combien|pourquoi|a jour)\b|[ldq]'|qu'))(?:(?:ca|cela)\b[^.,!?;]{0,14}\b(?:dis|dites|mentionne|ecris|marque|mets|precise|repete)(?:-\w+)? pas\b|(?:dont|don't|do not) (?:say|tell|mention|repeat|write|put|include) (?:that|this|it|them that|him that|her that)(?= (?:to (?:him|her|them|any\w+|my \w+)|(?:in|to) (?:the|my|your|this|that) (?:e-?mail|mail|message|text|letter|post|note|reply|ad|cv|resume|speech|prompt)|at all|anywhere|please|pls|though|tho|ok|obviously|of course|either)\b|\s*[^\w\s]|\s*$))")
_ATAIRE_VITE = re.compile(r"\b(?:ca|cela)\b[^.,!?;]{0,24} pas\b|\b(?:dont|don't|do not) (?:say|tell|mention|repeat|write|put|include)\b")
def _secrets(msg, texte, U, E, lang):
    """« ..., mais ça tu lui dis pas », « ... dont write that tho » : le morceau juste avant est a taire, meme si la carte l'a pris pour un fait."""
    k = cle(msg).replace("’", "'"); r = []
    if not _ATAIRE_VITE.search(k): return U
    for i, u in enumerate(U):
        if r and r[-1].get("type") == "secret" and (z := _ATAIRE.match(cle(u["texte"]).replace("’", "'"))) and u.get("type") == "interdit":      # « dont write that tho, n kids near the exit » : la suite est une demande a part
            x = re.sub(r"^(?: (?:tho|though|please|pls|ok|hein|stp|either)\b)?[\s,;.]*", "", u["texte"][z.end():])
            r.append({**u, "texte": x or u["texte"], "type": "demande" if len(x.split()) > 2 else "remplissage"}); continue
        if (u.get("type") in ("demande", "contrainte", "fait", "contexte") or u.get("type") == "secret" and [f for f in faits(u["texte"].rsplit(",", 1)[0]) if f.nature != "nom"]) and u.get("statut", "garde") == "garde" and "," in u["texte"] and u.get("fin") and _ATAIRE.match(k, u["fin"]) and E.get(u["id"]):
            x, y = u["texte"].rsplit(",", 1)
            if len(mots(y)) > 1 and not re.match(r"\s*(?:il|elle|ils|elles|he|she|it|they|qui|que|which|who|parce|car|because|et il|et elle)\b", cle(y)) and not (S.ordre(cle(y).split()[0]) if lang == "fr" else cle(y).split()[0] in _ORDRES_EN):
                d = any(couvert(mots(y), texte[a:b], lang) >= .6 and not negatif(texte[a:b]) for a, b in phrases(texte)); v = {**u, "id": f"{u['id']}s", "texte": y.strip(), "type": "secret", "faits": None, "debut": u["fin"]-len(y)}
                if u["type"] == "secret": u = {**u, "type": "fait"}; E[u["id"]] = {**E[u["id"]], "etat": "dit" if couvert(mots(x), texte, lang) >= .6 else "absent"}      # seul le dernier bout est a taire
                r += [{**u, "texte": x, "fin": u["fin"]-len(y)-1}, v]; E[v["id"]] = {"id": v["id"], "etat": "contredit" if d else "absent", "phrase": "", "sur": True}; continue
        e = E.get(u["id"]); b = u.get("fin"); z = _ATAIRE.match(k, b) if b and u.get("statut", "garde") == "garde" and u.get("type") in ("fait", "contexte", "raison") else None
        if not z or not e or e["etat"] == "absent" or not re.search(r"\w", u["texte"]): r.append(u); continue
        r.append({**u, "type": "secret"}); E[u["id"]] = {**e, "etat": "contredit"}
    return r
_OMETS = re.compile(r"\W*(?:(?:and|et|but|mais|oh|also) )?(?:skip|leave out|cut|drop|omit|vire|enleve|retire|saute|zappe) (?:the (?:bit|part|section|stuff)|la partie|le passage|le bout) (?:where|about|on|with|ou|sur|qui parle|avec) (?P<x>[^,.;!?]+)")
def _omis(msg, U, E, t, lang):
    """« skip the bit where i lost my passport » alors que le texte en parle : c'est un refus, lu a l'envers."""
    r = []
    for u in U:
        m = _OMETS.match(cle(u["texte"])); e = E.get(u["id"])
        if m and e and e["etat"] == "dit" and u.get("statut", "garde") == "garde":
            M = mots(m["x"])
            for a, b in phrases(t):
                if couvert(M, t[a:b], lang) >= .6 and not negatif(t[a:b]) and not re.search(r"\b(?:skip|leav|cut|drop|omit|remov|vir|enlev|retir|saut|zapp|supprim|evit|exclu|avoid)", cle(t[a:b])): u = {**u, "texte": u["texte"][:m.end()], "type": "interdit", "faits": None, "omis": True}; E[u["id"]] = {**e, "etat": "contredit", "phrase": t[a:b], "sur": True}; break
        r.append(u)
    return r
def _traduit(u, texte, lang):
    """L'argot du morceau est deja dit autrement : « ponce le jusqu au bout » rendu par « travaille-le à fond ». Le remettre dirait la chose deux fois (vraie IA, 28/12)."""
    import parler; l = lang if lang in ("fr", "en") else "fr"
    try: S = parler.sens(u, l)
    except Exception: return False
    if not S: return False
    r = lambda w: w[:max(3, len(w)-2)]; k = cle(u); M = {r(w) for w in re.findall(r"\w+", cle(texte))}
    for g in S: k = k.replace(g, " ")
    if any(f.cle not in {x.cle for x in faits(texte)} for f in faits(u) if f.nature in ("nombre", "heure")): return False
    from analyse import FR, EN; P = lambda x: [r(w) for w in re.findall(r"[a-z]{3,}", x) if w not in FR and w not in EN and w not in ("again", "encore", "want", "veux", "out", "this")]
    reste, dit = P(k), P(cle(" ".join(S.values()))); return bool(dit) and any(w in M for w in dit) and sum(w in M for w in reste) >= .5*len(reste)
_CONTRE = [(r"small|little|tiny", r"big|large|huge"), (r"petite?s?", r"grande?s?|gros(?:ses?)?"), (r"short|brief", r"long"), (r"courte?s?", r"longs?|longues?"), (r"cheap", r"expensive"), (r"hot|warm", r"cold"), (r"chaude?s?", r"froide?s?"), (r"left", r"right"), (r"gauche", r"droite"), (r"early", r"late"), (r"first|premiere?s?", r"last|derniere?s?"), (r"new|nouv(?:eau|elle)x?s?", r"old|ancien(?:ne)?s?|vieux|vieil(?:le)?s?")]
_CONTRE = [(re.compile(rf"\b({a}) ([a-z]{{3,}})"), re.compile(rf"\b({b})(?= ([a-z]{{3,}}))")) for x, y in _CONTRE for a, b in ((x, y), (y, x))]
TETE_COND = re.compile(r"\b(?:sauf si|sauf|seulement si|uniquement si|a condition que|a moins que|au cas ou|si(?! bien| vite| tu (?:peux|veux)\b)|s'il(?! te| vous)s?|unless|only if|except|if|in case|as long as)\b")
def retournes(msg, t):
    """« cheap frame » devenu « expensive frame » : [les mots de la personne], pour une note."""
    c, d = cle(msg).replace("’", "'"), cle(t).replace("’", "'"); L = []
    for x, y in _CONTRE:
        if x.search(d+" zzz") or not (Z := list(y.finditer(d))): continue                      # les deux y sont deja : le texte fait la difference
        for m in x.finditer(c):
            if m[2] not in D.FR | D.EN and any(pareil(z[2], m[2]) for z in Z) and not any(pareil(z[2], m[2]) for z in y.finditer(c)): L.append(msg[m.start():m.end()])
    return L
def sinon(msg, U, E):
    """Une condition et l'ordre qu'elle commande, perdus tous les deux : « S'il ne répond pas, écris-lui ». Un seul oubli, et il est sur."""
    L = []; k = cle(msg); absent = lambda w: (E.get(w["id"]) or {}).get("etat") == "absent" and w.get("statut", "garde") == "garde"
    for u, v in zip(U, U[1:]):
        c = cle(u["texte"]).strip(" ,.;"); m = TETE_COND.search(c)
        if m and m.start() < 6 and "," not in c and len(c.split()) < 15 and v.get("type") in ("demande", "contrainte", "interdit") and absent(u) and absent(v) and k[u.get("fin") or 0:v.get("debut") or 0].strip() in ("", ","): L.append(u["texte"].strip(" ,")+", "+v["texte"].strip())
    return L
def recoudre(msg, texte, unites, etats, lang, ia=None, brut=""):
    """-> (texte, journal). Deux gestes seulement touchent au texte : une demande abandonnee ou un secret s'en va, deux valeurs echangees reprennent leur place. Tout le reste est montre, jamais ecrit (28/12 : sur de vraies reponses, une phrase ajoutee abimait plus souvent qu'elle ne reparait). ia : ignoree, garde pour les appelants.
    journal : [{'id', 'geste': retire|corrige|laisse|refus, 'par', 'phrase', 'note'}] ; note « à montrer » : comprendre en fait une note."""
    E = {e["id"]: e for e in etats}; lang = lang if lang in ("fr", "en") else "fr"; unites, autrui = _tiers(msg, unites, lang); unites = _omis(msg, _secrets(msg, texte, unites, E, lang), E, texte, lang); T = [(u, s) for u in unites if (s := _souci(u, E.get(u["id"]), msg)) and u["id"] not in autrui]
    if not texte.strip(): return texte, []
    vus = [{"id": None, "geste": "laisse", "par": "", "phrase": x, "note": "à montrer"} for x in [*retournes(msg, texte), *sinon(msg, [u for u in unites if u["id"] not in autrui], E)]]
    if not T and not _louche(msg, texte): return texte, vus
    o = Atelier(msg, texte, unites, [E[u["id"]] for u in unites if u["id"] in E], lang, _module("couverture", "couvrir"), brut); o.J += vus; o.croiser()
    for u, s in T:
        if s == "oter": o.oter(o.I[u["id"]])
        else: o.note(u, "laisse", "", u["texte"], {"doute": "alerte peu sûre", "taire": "peut-être à taire", "coudre": "à montrer" if u.get("omis") else "à signaler"}.get(s, s))
    from avis import rang
    return rang(o.t, msg+" "+texte), o.J
