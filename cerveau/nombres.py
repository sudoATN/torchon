"""« quatre cents » -> 400, « three hundred fifty » -> 350 : les grands nombres dits en lettres deviennent des chiffres avant l'IA, qui les confondait. Les petits (deux, trois) ne bougent pas."""
import vite, re, unicodedata
from functools import lru_cache, wraps
FR = {w: i for i, w in enumerate("zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split())} | {"une": 1, "vingt": 20, "vingts": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "septante": 70, "huitante": 80, "octante": 80, "nonante": 90, "cent": 100, "cents": 100, "mille": 1000}
EN = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {"a": 1, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000}
def _val(M, D):
    """La valeur d'une suite de mots, ou None si ce n'est pas un seul nombre (« deux trois »)."""
    total = part = 0; avant = 10**9; cent = mil = False
    for m in M:
        v = D[m]
        if v == 1000:
            if mil: return None                                                       # « entre mille et deux mille » : deux nombres
            mil = True; total += (part or 1)*1000; part = 0; avant = 1000; cent = False
        elif v == 100:
            if cent or part > 9 and not 10 < part < 20: return None                   # « dix-neuf cent », « twelve hundred »
            part = (part or 1)*100; avant = 100; cent = True
        elif D is FR and v == 20 and part % 100 == 4 and avant == 4: part += 76; avant = 80
        elif avant >= 20 and v < (20 if avant in (60, 80) and D is FR else 10) or avant in (100, 1000, 10**9): part += v; avant = v
        elif avant == 10 and D is FR and v in (7, 8, 9): part += v; avant = v
        else: return None
    return total+part
def _re(D, lien): W = "|".join(sorted(D, key=len, reverse=True)); return re.compile(rf"(?<![\w'’-])(?:{W})(?:(?:[ -]| {lien} )(?:{W}))+(?![\w'’-])", re.I)
R = ((_re(FR, "et"), FR, "et"), (_re({k: v for k, v in EN.items()}, "and"), EN, "and"))
_P = "|".join(sorted((w for w, v in (FR | EN).items() if v < 100 and w not in ("une",)), key=len, reverse=True))
MILLION = re.compile(rf"(?<![\w.,'’-])(?<!\d )(\d{{1,3}}|{_P}) (millions?|milliards?|billions?) ((?!(?:19|20)\d\d\b)\d{{4,6}})(?![\w.,]*\d)", re.I)      # « deux millions cinq cent mille »
_F = "|".join(sorted((w for w, v in FR.items() if v < 100), key=len, reverse=True)); _FD = "|".join(w for w in _F.split("|") if w not in ("un", "une"))
VIRGULE = re.compile(rf"(?<![\w,'’-])(?<!virgule )(?<!\ble )(?!(?:19|20)\d\d )(\d+|{_F}) virgule (zero )?(\d+|{_FD})(?![\w'’-]|,\d| virgule)", re.I)      # « douze virgule cinq » : un seul nombre, pas une liste
def _mot(x): x = x.lower(); return x if x.isdigit() else str(FR.get(x, EN.get(x)))
# « trois cent cinquante grand maximum » devenait « 350 grand », donc 350 000 dans une phrase en anglais. « five grand max », « 5 grand max », « six grand max » restent des milliers
GRAND = re.compile(r"((?<![\w'’-])(?:"+"|".join(sorted((w for w in FR if w not in ("un", "une", "zero", "six")), key=len, reverse=True))+r")|\d ?(?:€|euros?|francs?|chf|balles|personnes?|minutes?|heures?|jours?|semaines?|pages?|mots?|lignes?|secondes?)) (?:au )?grand (?=max(?:i|imum)?(?!\w))", re.I)
# ---------- « mon four », « un vélo neuf », « seize the day », « Sept 12 » : ces mots s'ecrivent comme un nombre de l'autre langue, ou de la meme. Ils ne comptent que la ou la phrase s'en sert pour compter ----------
_UN1 = set("le la un du au ce cet cette mon ma notre votre leur chaque quel aucun petit gros grand vieux nouveau bon mini".split()); _PLURIEL = re.compile(r"(?!(?:plus|dans|sans|sous|vers|tres|pas|mais|puis|depuis|alors|les|des|mes|tes|ses|nos|vos|ces|suis|fais|vais|sais|dois|peux|veux|is|was|this|his|its|as|us|has)\b)[a-z]{2,}[sx]\b|(?:people|men|women|children|hundred|thousand|million|percent|or|to|of|am|pm|min|km|kg|cm|euros?)\b|[%€$£]")
_UNITE = re.compile(r"(?:heures?|minutes?|secondes?|jours?|semaines?|mois|ans?|mille|cents?|millions?|janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|euros?|francs?|personnes?|fois|sur|virgule|km|kg|cm|h)\b|[%€$£\d]")
_FAUX = re.compile(r"(?<![\w'’-])(?:two|three|four|five|seven|eight|nine|ten|eleven|twelve|sept|seize|neuf|onze|mille)(?![\w'’-])")
_MASQUE = {w: w[:-1]+"q" for w in "two three four five seven eight nine ten eleven twelve sept seize neuf onze mille plutot rather".split()}
_RENDRE = re.compile(r"(?i)(?<![a-z])(?:"+"|".join(_MASQUE.values()).replace("plutoq", "plut[oô]q")+r")(?![a-z])"); _VRAI = {v: w for w, v in _MASQUE.items()}
def _anglaise(t, i, j):
    """La phrase autour de t[i:j] est-elle en anglais ? Les mots douteux n'y votent pas ; a egalite, tout le message tranche."""
    from analyse import langue, FR as F_, EN as E_
    a = max(t.rfind(c, 0, i) for c in ".!?;\n")+1; b = min([k for c in ".!?;\n" if (k := t.find(c, j)) >= 0] or [len(t)])
    for z in (t[a:i]+" "+t[j:b], t[:i]+" "+t[j:]):
        M = [m for m in re.findall(r"[a-z']+", z) if m not in _MASQUE]; d = sum(m in E_ and m not in ("a", "on") for m in M)-sum(m in F_ and m not in ("on", "a") for m in M)
        if d: return d > 0
    return langue(M) == "en"
_NUMS = "|".join(sorted(((FR.keys() | EN.keys())-{"un", "une", "one", "a"}), key=len, reverse=True))
_REPRIS = r"(?:(?:(?:euh|uh|non|nan|no|nope|enfin|pardon|sorry|plutot|ou|or|rather|wait|attends?|actually|make that|i mean)[ ,]+)+(?:[al]u?x? |les? |the |for )?(?:%s)\b)"
_CORRIGE = re.compile(_REPRIS % _NUMS); _CORRIGE_N = re.compile(_REPRIS % (_NUMS+r"|\d+"))
def _compte(t, m):
    """Ce mot sert-il ici a compter ?"""
    w = m[0]; d = re.search(r"([a-z']+) $", t[max(0, m.start()-20):m.start()]); d = d[1].split("'")[-1] if d else ""; q = t[m.end()+1:m.end()+40] if t[m.end():m.end()+1] == " " else ""; pl = _PLURIEL.match(q)
    if _CORRIGE.match(q) and d not in _UN1: return True                                # « four non five potes », « sept non huit croissants » : corrige par un autre nombre, c'en est un
    if w == "mille": return not re.match(r"(?:mercis?|excuses|pardons?|bisous|baisers|feuilles?|pattes)\b", q)
    if w == "onze": return not re.match(r"(?:de (?:depart|france)|titulaire|type|tricolore|mondial|national)\b", q)
    if w == "neuf":                                                                    # le chiffre, ou « pas encore servi »
        av = t[max(0, m.start()-24):m.start()]
        if re.search(r"\b(?:quoi de|tout|flambant|comme|quasi(?:ment)?|presque|etat|(?:remis\w*|remettre|remets?|refai\w*|repein\w*) a|vraiment|achete\w*|encore|du) $", av) and not re.match(r"(?:janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)\b", q): return False
        from analyse import _NUMERO
        if _UNITE.match(q) or pl or _NUMERO.search(av) or re.search(r"\b(?:tomes?|notes?|scores?|actes?|scenes?|parties?|lecons?|groupes?|voies?|portes?|figures?|cases?|places?|equipes?|vagues?|mondes?) $", av): return True
        if _CORRIGE_N.match(q) and not re.search(r"\b(?:un|mon|ton|son|notre|votre|leur|ce|cet|du) [\w-]+ $", av): return True      # « il reste neuf non huit places » ; « un sac neuf non 2 ans » reste un sac
        if re.match(r"(?:ou|et) (?:d'occasion|occasion|reconditionne|usage)", q): return False
        if d in ("est", "etait", "soit", "parait", "semble"): return bool(re.search(r"\bon (?:est|etait|soit) $", av))
        from revision import natures, VIDES
        return not (len(d) > 2 and d not in VIDES and d not in FR and d not in ("page", "numero", "chapitre", "niveau", "vers", "environ", "attends", "plutot", "enfin", "fait", "sera", "serait", "etait", "finalement", "pardon", "sommes", "serons", "seront", "etions") and any(l == "fr" and n in ("noun", "adj") for l, n, _ in natures(d)))
    en = _anglaise(t, *m.span())
    if w in ("sept", "seize"):                                                         # « Sept 12 », « seize the day » ; « i need seize affiches » compte
        from parler import connu
        n = re.match(r"[a-z]{4,}[sx]\b", q); return not en or bool(n and connu(n[0], "fr") and re.fullmatch(r"need|needs|want|wants|have|has|with|for|of|got|get|make|add|buy|are|order|print|les|des|mes|nos", d))
    if d == "high" and w == "five": return False
    if re.search(r"\b(?:on (?:est|sera|etait)|sommes|serons|sont) $", t[max(0, m.start()-12):m.start()]): return True
    if en: return not (d in _UN1 and d not in ("a", "bon", "grand", "mini", "la", "ma") and not pl)
    return bool(pl) and d not in _UN1 if w in ("four", "ten") else not (d in _UN1 and not pl)
# « tu preferes le bois ou plutot le metal ? » : un choix pose en question, pas un changement d'avis
_CHOIX = re.compile(r"\b(?:prefer\w*|vaut(?:-il)? mieux|choisi\w*|conseill\w*|recommand\w*|dois-je|faut-il|better|should i|recommend\w*|choose|pick)\b[^.!?;\n]*?\b(?P<m>ou plutot|or rather)\b(?=[^.!;\n?]*\?)")
@lru_cache(512)
def masquer(texte):
    """Le meme texte, meme longueur, ou un mot qui ne compte pas n'est plus lisible comme un nombre (« four » -> « fouq ») ; il reste un mot ordinaire pour les autres regles. rendre() le remet."""
    t = "".join(unicodedata.normalize("NFD", c)[0] for c in texte.replace("’", "'")).lower() if len(texte) < 20000 else ""
    if len(t) != len(texte) or not (_FAUX.search(t) or _CHOIX.search(t)) or _RENDRE.search(t): return texte
    for m in _CHOIX.finditer(t): j = m.end("m")-1; texte = texte[:j]+("Q" if texte[j].isupper() else "q")+texte[j+1:]
    for m in _FAUX.finditer(t):
        if not _compte(t, m): j = m.end()-1; texte = texte[:j]+("Q" if texte[j].isupper() else "q")+texte[j+1:]
    return texte
def rendre(t): return _RENDRE.sub(lambda m: m[0][:-1]+(x.upper() if (x := _VRAI[m[0].lower().replace("ô", "o")][-1]) and m[0][-1] == "Q" else x), t)
def abrite(f):
    """Pour une fonction qui lit les nombres d'un texte (premier argument) : elle recoit le texte masque, et tout ce qu'elle rend est remis en clair, sa trace aussi."""
    def clair(x): return rendre(x) if isinstance(x, str) else type(x)(map(clair, x)) if type(x) in (list, tuple) else x
    @wraps(f)
    def g(texte, *a, **k):
        x = masquer(texte)
        if x == texte: return f(texte, *a, **k)
        T = [y for y in (*a, *k.values()) if isinstance(y, list)]; N = [len(y) for y in T]; r = clair(f(x, *a, **k))
        for y, n in zip(T, N): y[n:] = clair(y[n:])
        return r
    return g
_PETITS = {"FR": {w: v for w, v in FR.items() if 1 < v < 100}, "EN": {w: v for w, v in EN.items() if 1 < v < 100}}
_PLAGE = [(re.compile(rf"(?<![\w'’-])(?P<e>(?:{e}) )?(?P<a>{'|'.join(sorted(D, key=len, reverse=True))}|\d{{1,2}}) (?P<l>{l}) (?P<b>{'|'.join(sorted(D, key=len, reverse=True))}|\d{{1,2}}) (?P<m>{m})(?![\w'’-])(?! (?:{'|'.join(sorted(D, key=len, reverse=True))})(?!\w))", re.I), D) for D, l, e, m in ((_PETITS["FR"], "à|a|ou|et", "entre|de", "cents?|mille"), (_PETITS["EN"], "to|or|and", "between|from", "hundred|thousand|grand"))]
def _plage(t):
    """« deux à trois cents » : cent porte sur les deux bornes, 200 à 300. Le code lisait « deux à 300 »."""
    for r, D in _PLAGE:
        def f(m):
            a, b = (int(x) if x.isdigit() else D[x.lower()] for x in (m["a"], m["b"])); k = 100 if m["m"].lower()[:3] in ("cen", "hun") else 1000
            if re.search(r"(?i)\b(?:pages?|chapitres?|chapters?|num[eé]ros?|articles?|pass\w* de|mont\w* de|(?:went|go|gone|grew|grow|jumped|from) from|went from|grew from)$", t[:m.start()].rstrip()+(" from" if (m["e"] or "").strip().lower() == "from" else "")): return m[0].replace(m["m"], m["m"][:2]+"\u200b"+m["m"][2:])      # « de deux à trois cents en un mois » : de 2 ou de 200 ? Les mots de la personne restent
            if a >= b or k == 100 and b > 19 or m["l"].lower() in ("et", "and") and (m["e"] or "").strip().lower() not in ("entre", "between") or m["m"].lower() == "grand" and b < 2 or re.search(r"\d$|\d[ .,]$", t[:m.start()]): return m[0]
            return (m["e"] or "")+f"{a*k} {m['l']} {b*k}"
        t = r.sub(f, t)
    return t
_MILLE_N = re.compile(r"(?<![\w'’-])((?:(?:%s) )?mille) (deux|trois|quatre|cinq|six|sept|huit|neuf)(?![\w'’-])(?! (?:cent|mille|virgule|million))" % "|".join(sorted((w for w, v in FR.items() if 1 < v < 100), key=len, reverse=True)), re.I)
@abrite
def en_chiffres(t):
    t = GRAND.sub(r"\1 ", _plage(t))
    t = _MILLE_N.sub(lambda m: m[0] if re.search(r"(?i)\b(?:en|an|annee|année|depuis|avant|apres|après|janvier|fevrier|février|mars|avril|mai|juin|juillet|aout|août|septembre|octobre|novembre|decembre|décembre|hiver|ete|été|automne|printemps) (?:l'an )?$", t[:m.start()]) else m[1].replace("mille", "mill\u200be").replace("Mille", "Mill\u200be")+" "+m[2], t)      # « trois mille cinq » : 3 500 a l'oral, 3 005 a l'ecole. Le code ne tranche pas : les mots de la personne restent
    for r, D, lien in R:
        def lu(s):
            """La valeur, ou None si ce n'est pas un seul nombre."""
            T = re.split(r"[ -]+", s.lower()); M = [x for x in T if x != lien]
            if "a" in M[1:] or M[0] in ("zero",) or M in (["un", "cent"], ["un", "mille"], ["une", "cent"]): return None
            if lien in T and not any(D[x] >= 20 for x in M): return None              # « un et deux »
            if D is FR and any(a == "et" and b not in ("un", "une", "onze") for a, b in zip(T, T[1:])): return None      # « cinq mille et dix mille » : « et » ne colle que un et onze
            return _val(M, D)
        def m_(s, i):
            av, ap = t[max(0, i-40):i], t[i+len(s):i+len(s)+40]
            if D is FR and re.match(r"cent ", s, re.I) and re.search(rf"(?:\d|(?<![\w'’-])[\w-]*(?:{_F}|cents?|mille)) pour $", av, re.I): return s[:5]+r.sub(lambda m: f(m[0], 0), s[5:])
            q = ap[1:] if ap[:1] == " " else ""
            if D is EN:
                for m in re.finditer(r" and ", s, re.I):
                    a, b = s[:m.start()], s[m.end():]; u = lu(a) if " " in a else D.get(a.lower()); v = lu(b) if " " in b else D.get(b.lower())
                    if u and v and v > u and re.search(r"\bbetween (?:about |around |roughly )?$", av, re.I) and not re.match(rf"(?:[\w-]+ ){{0,2}}and (?:\d|(?:{_NUMS}|one|a)\b)", q, re.I): return a_(a)+m[0]+a_(b)
                    if v and lu(s) and re.match(r"(?:.*\bhundred\b|(?:a|one|two|three|four|five|six|seven|eight|nine) thousand\b)", b, re.I): return s
            if q and re.search(r" (?:un|une)$" if D is FR else r" and (?:one|two|three|four|five|six|seven|eight|nine)$", s, re.I) and re.match(r"[a-z]", x := "".join(unicodedata.normalize("NFD", c)[0] for c in q).lower()) and not (_PLURIEL.match(x) or _UNITE.match(x)): return s
        def a_(x): return str(lu(x)) if " " in x and lu(x) else x
        def f(s, i):
            z = m_(s, i)
            if z is not None: return z
            v = None if D is FR and re.fullmatch(r"(?:six|zero) cents?", s, re.I) and _anglaise(t.lower(), i, i+len(s)) else lu(s)      # « six cents » en anglais : de la monnaie
            if v: return str(v) if v > 16 else s
            for m in re.finditer(rf" {lien} ", s, re.I):                              # deux nombres relies : chacun de son cote
                a, b = s[:m.start()], s[m.end():]
                if all(lu(x) or len(x.split()) == 1 for x in (a, b)): return " ".join(str(lu(x)) if " " in x or "-" in x else x for x in (a, b)).replace(" ", m[0], 1)
            return s
        t = r.sub(lambda m: f(m[0], m.start()), t)
    t = MILLION.sub(lambda m: str(int(_mot(m[1]))*(10**6 if m[2].lower().startswith("million") else 10**9)+int(m[3])), t)
    return VIRGULE.sub(lambda m: _mot(m[1])+","+("0" if m[2] else "")+_mot(m[3]), t).replace("\u200b", "")
GROS = {"dizaine": 10, "douzaine": 12, "dozen": 12, "quinzaine": 15, "vingtaine": 20, "trentaine": 30, "quarantaine": 40, "cinquantaine": 50, "soixantaine": 60, "centaine": 100, "millier": 1000}
RANGS = {w: i for i, L in enumerate(("premiere?|first|une fois|once", "deuxieme|second[e]?|double[rsz]?|twice|a couple", "troisieme|third|triple[rs]?|thrice", "quatrieme|fourth|quadruple", "cinquieme|fifth", "sixieme|sixth", "septieme|seventh", "huitieme|eighth", "neuvieme|ninth", "dixieme|tenth", "onzieme|eleventh", "douzieme|twelfth"), 1) for w in (L,)}
_RUNS = [(re.compile(rf"(?<![\w'’])(?:{W})(?:(?:[ -]| {lien} |-{lien}-)(?:{W}))*(?![\w'’])"), D, lien) for D, lien in ((FR, "et"), (EN, "and")) for W in ("|".join(sorted(D, key=len, reverse=True)),)]
_GROS = re.compile(r"(?<!\w)(?:(?P<n>\d+|"+"|".join(sorted((w for w, v in (FR | EN).items() if 1 < v < 100), key=len, reverse=True))+r")[ -])?(?P<d>demi-|half an? )?(?P<g>"+"|".join(GROS)+r")s?(?!\w)")
@vite.retenir(256)
def dits(t):
    """Les nombres dits en toutes lettres, en chiffres : « one hundred twenty-eight » -> 128, « une vingtaine » -> 20, « two dozen » -> 24, « seize » -> 16. t : sans accents, en minuscules. Sert au controle : un nombre ecrit autrement n'est ni perdu ni invente."""
    S = set(); t = masquer(t)
    for r, D, lien in _RUNS:
        for m in r.finditer(t):
            M = [x for x in re.split(r"[ -]+", m[0]) if x != lien]; v = _val(M, D) if M != ["a"] else None
            S |= {v} if v is not None else {_val([x], D) for x in M if x != "a"}
    for r, D in _PLAGE:
        for m in r.finditer(t): S.add((int(m["a"]) if m["a"].isdigit() else D[m["a"]])*(100 if m["m"][:3] in ("cen", "hun") else 1000))
    for m in _MILLE_N.finditer(t): S.add(_val(m[1].lower().split(), FR)+100*FR[m[2].lower()])      # « trois mille cinq » : 3 500 est permis aussi
    for m in _GROS.finditer(t): S.add(int((int(_mot(m["n"])) if m["n"] else 1)*GROS[m["g"]]/(2 if m["d"] else 1)))
    S |= {i for w, i in RANGS.items() if re.search(rf"(?<!\w)(?:{w})(?!\w)", t)}
    for m in re.finditer(r"(?<!\w)(\d{1,3}|"+_P+r") (millions?|milliards?|billions?|thousand|mille)(?!\w)", t): S |= {int(_mot(m[1])), int(_mot(m[1]))*(10**3 if m[2] in ("thousand", "mille") else 10**6 if m[2].startswith("million") else 10**9)}
    for m in re.finditer(r"(?<![\w.,])(\d{1,3}) ?m(?= (?:de |d')?(?:vues?|views?|followers?|abonnes?|euros?|dollars?|francs?|users?|people|personnes|habitants|downloads?)\b)", t): S.add(int(m[1])*10**6)      # « 5m views »
    if re.search(r"(?:et|heures?) demie?\b|demi-heure|half (?:past|an hour|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|1[0-2]|[1-9])\b|\bhalf hour|and a half", t): S |= {5, 30}
    S |= {n for r_, n in ((r"\bfivers?\b", 5), (r"\btenners?\b", 10), (r"\bbaker'?s dozen\b", 13), (r"\bfortnight", 14), (r"\b(?:a|half a) stone\b", 14)) if re.search(r_, t)}
    if re.search(r"\b(?:moitie|half|en deux|demi[- ]?\w*)\b", t): S.add(2)
    return {str(x) for x in S if x is not None}
if __name__ == "__main__":
    for a, b in (("quatre cents francs", "400 francs"), ("trois cent cinquante grand maximum", "350 grand maximum"), ("three hundred", "300"), ("deux trois pommes", "deux trois pommes"), ("vingt-cinq personnes", "25 personnes"), ("quatre-vingt-dix-sept", "97"), ("soixante et onze", "71"), ("deux mille vingt six", "2026"), ("one hundred and twenty", "120"), ("a thousand times", "1000 times"), ("un et deux", "un et deux"), ("dix sept ans", "17 ans"), ("cent balles", "cent balles"), ("j'ai un cent", "j'ai un cent"), ("twenty five", "25"), ("two three days", "two three days"), ("mille cinq cents", "1500"), ("genre deux cents photos", "genre 200 photos"), ("trois quatre cents", "trois quatre cents"), ("nonante-cinq", "95"), ("une vingt", "une vingt")):
        r = en_chiffres(a); print("ok  " if r == b else "RATE", a, "->", r)
