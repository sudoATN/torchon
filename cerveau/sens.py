"""Le sens, vu des deux cotes (29/12). Deux gestes, jamais sur le texte : lever une note quand le texte dit la meme chose autrement ; en ajouter une quand il dit l'inverse.
lever(notes, source, texte, lang) : « 90 minutes » / « une heure et demie », « 14/03 » / « 14 mars », « ne mentionne pas » / « passe sous silence », « pas interdit » / « autorise », « A avant B » / « B apres A ».
opposes(source, texte, lang) : [extrait]. Une note seulement si l'on tient les deux bouts : le mot du message et le mot contraire du texte, sur la meme chose. Au doute, rien."""
import re
from ligature import lie
from functools import lru_cache
from revision import cle
AJOUT = re.compile(r"^(?:ajouté|added) ?: ")

# ---------- 1. les quantites : [(debut, fin, {(sorte, valeur)}, ecriture, faible)] ----------
_U = dict(zero=0, un=1, une=1, one=1, a=1, an=1, deux=2, two=2, trois=3, three=3, quatre=4, four=4, cinq=5, five=5, six=6, sept=7, seven=7, huit=8, eight=8, neuf=9, nine=9, dix=10, ten=10, onze=11, eleven=11, douze=12, twelve=12, treize=13, thirteen=13, quatorze=14, fourteen=14, quinze=15, fifteen=15, seize=16, sixteen=16, seventeen=17, eighteen=18, nineteen=19, vingt=20, twenty=20, trente=30, thirty=30, quarante=40, forty=40, cinquante=50, fifty=50, soixante=60, sixty=60, seventy=70, eighty=80, ninety=90, cent=100, cents=100, hundred=100, mille=1000, thousand=1000, quatrevingt=80, quatrevingts=80)
_M = "|".join(sorted((w for w in _U if w not in ("a", "an", "un", "une", "one")), key=len, reverse=True))
_MOTS = rf"(?:{_M}|(?:un|une|one)(?= ?-?(?:cent|mille|hundred|thousand)))(?:[ -](?:et |and )?(?:{_M}|une?|one)(?![\w']))*"
_N = rf"(?:\d{{1,3}}(?:[ ,.']\d{{3}}){{1,4}}(?!\d)(?![ ,.']\d{{3}}(?!\d))|\d+(?:[.,]\d+)?|(?<![\w'])(?:{_MOTS})(?![\w]))"
def _val(x):
    x = x.strip()
    if x[:1].isdigit():
        if re.fullmatch(r"[1-9]\d{0,2}(?:[ ,.']\d{3})+", x): return float(re.sub(r"\D", "", x))
        return float(x.replace(",", "."))
    n = s = 0
    for w in re.findall(r"[a-z]+", x.replace("quatre-vingt", "quatrevingt").replace("quatre vingt", "quatrevingt")):
        if w in ("et", "and"): continue
        v = _U.get(w, 0)
        if v == 1000: s += max(1, n)*1000; n = 0
        elif v == 100: n = max(1, n)*100
        else: n += v
    return float(s+n)
_DUR = [(1, r"s|secs?|secondes?|seconds?"), (60, r"mn|mins?|minutes?"), (3600, r"h|hrs?|heures?|hours?"), (86400, r"j|jrs?|jours?|days?"), (604800, r"sem|semaines?|weeks?|wks?")]
_MOIS = [(1, r"mois|months?|mths?"), (12, r"ans?|annees?|years?|yrs?"), (3, r"trimestres?|quarters?"), (6, r"semestres?")]
_LONG = [(1, r"mm|millimetres?"), (10, r"cm|centimetres?|centimeters?"), (1000, r"m|metres?|meters?"), (1e6, r"k|km|kms|kilometres?|kilometers?|bornes?"), (25.4, r"in|inch|inches|pouces?"), (304.8, r"ft|foot|feet|pieds?"), (914.4, r"yards?|yds?"), (1609344, r"miles?|mi")]
_POIDS = [(1, r"g|gr|grammes?|grams?"), (1000, r"kg|kgs|kilos?|kilogrammes?|kilograms?"), (1e6, r"tonnes?|tons?"), (453.592, r"lbs?|pounds?"), (28.3495, r"oz|ounces?|onces?")]
_VOL = [(1, r"ml|millilitres?|milliliters?"), (10, r"cl|centilitres?"), (100, r"dl|decilitres?"), (1000, r"l|litres?|liters?")]
_OCT = [(1, r"ko|kb"), (1000, r"mo|mb|megas?|megabytes?|megs"), (1e6, r"go|gb|gigas?|gigabytes?|gigs"), (1e9, r"to|tb|teras?")]
_ARG = [(1, r"€|euros?|eur|balles?"), (1, r"\$|dollars?|bucks?|usd"), (1, r"£|pounds|quid|gbp"), (1, r"francs?|chf")]
_FAM = [("dur", _DUR), ("mois", _MOIS), ("long", _LONG), ("poids", _POIDS), ("vol", _VOL), ("oct", _OCT)]
_UN = "|".join(f"(?:{r})" for _, G in _FAM for _, r in G)+"|"+"|".join(f"(?:{r})" for _, r in _ARG)+"|%|pour ?cents?|percent"
def _unite(u, v):
    R = {(n, round(v*k, 1)) for n, G in _FAM for k, r in G if re.fullmatch(r, u)}
    R |= {(f"arg{i}", round(v, 2)) for i, (_, r) in enumerate(_ARG) if re.fullmatch(r, u)}
    if re.fullmatch(r"%|pour ?cents?|percent", u): R.add(("pct", round(v, 1)))
    return R
_JANV = {w: i+1 for i, L in enumerate("janvier january jan|fevrier february feb fev|mars march|avril april apr|mai may|juin june|juillet july|aout august aug|septembre september sept sep|octobre october oct|novembre november nov|decembre december dec".split("|")) for w in L.split()}
_JM = "|".join(sorted(_JANV, key=len, reverse=True))
_JS = {w: i for i, L in enumerate("lundi lundis monday mondays mon|mardi mardis tuesday tuesdays tue|mercredi mercredis wednesday wednesdays wed|jeudi jeudis thursday thursdays thu|vendredi vendredis friday fridays fri|samedi samedis saturday saturdays sat|dimanche dimanches sunday sundays sun".split("|")) for w in L.split() if w not in ("mon", "wed", "sat", "sun")}
_JR = "|".join(sorted(_JS, key=len, reverse=True)); _TOUS = r"(?:tous les jours|chaque jour|toute la semaine|7 ?j(?:ours)? ?(?:sur|/) ?7|every ?day|all week|each day|daily|seven days a week)"
_SAUF = r"(?:sauf|a part|excepte|hormis|except(?: for| on)?|but not|apart from|but)"
_SOIR = re.compile(r"\b(?:soir\w*|apres[- ]midi|aprem|pm|p\.m|nuit|evening|tonight|afternoon|night|dinner|concert|show)\b")
_DEMI = r"(?: ?(?:et|and) (?:une? |a )?(?:demie?|half)|[- ]and[- ]a[- ]half)"
def _heures(h, m, suite, sur, contexte):
    """Les minutes du jour possibles. « huit heures » et « at 7 » peuvent etre du soir ; « 8 h » ecrit en chiffres, non."""
    v = h*60+m
    if h > 24 or m > 59: return set()
    if re.match(r" ?(?:p\.?m\b|du soir|de l'apres[- ]midi|de l'aprem|in the (?:afternoon|evening)|at night)", suite) and not (re.match(r" ?at night", suite) and (h < 6 or h == 12)): return {("h", v+720 if h < 12 else v)}
    if re.match(r" ?(?:a\.?m\b|du matin|in the morning)", suite): return {("h", v % 720 if h == 12 else v)}
    return {("h", v)} | ({("h", v+720)} if h < 12 and not sur and contexte else set())
_NUANCE = re.compile(r"\b(?:matin\w*|morning|a\.?m\b|aube|dawn|nuit|night|minuit|midnight|vol|avion|flight|reveil\w*|wake\w*|alarm)\b"); _APREM = re.compile(r"\b(?:soir\w*|apres[- ]midi|aprem|evening|tonight|afternoon|dinner|supper|diner)\b"); _RELIE = re.compile(r" ?h? ?(?:a|to|-|till?|until|et|and|jusqu'a) ?")
_DUREE = re.compile(r"\b(?:dur\w+|pendant|pdt|dans|en|for|in|lasts?|takes?|prend\w*|lever|reposer|environ|toutes les|every|on a|il a|elle a|y a|j'ai|jai|ai|as|ont|avons|reste|faut|have|has|got) $"); _BORNE_A = re.compile(r" ?h? ?(?:a|to|-|till?|until|jusqu'a) ?")
_APREM_COLLE = re.compile(r" ?(?:ce(?:t|tte)? |c't |de l'|du |this |in the )?(aprem\w*|apres[- ]midi|afternoon|evening|tonight|soir)\b"); _APREM_DEVANT = re.compile(r"\b(?:ce (soir)|cet(?:te)? (aprem|apres[- ]midi)|(tonight)|this (afternoon|evening))(?: (?:vers|a|at|around|about|des|by|from|de))* ?$")
def _touche(t, i, j):
    """Le mot de l'apres-midi est colle a l'heure : « 3h cet aprem », « ce soir vers 8h ». Rien entre les deux : « 3h de libre cet aprem », « 3h apres le diner », « la soiree finit a 5h » n'en sont pas (attaque du 29/12)."""
    m = _APREM_COLLE.match(t, j) or _APREM_DEVANT.search(t[:i])
    if not m or re.search(r"\b(?:matin\w*|morning)\b", t[max(0, i-20):j+20]): return False
    w = next(g for g in m.groups() if g); h = int(re.match(r"\d+", t[i:j])[0]) if t[i:i+1].isdigit() else 0
    return not h or h >= 5 if w in ("soir", "evening", "tonight") else not h or h <= 8
def _apresmidi(R, t):
    """« 3h cet aprem », « entre 10 et 2 », « de 2 a 4 cet aprem » : l'heure dite sur douze peut etre celle de l'apres-midi. Une possibilite de plus, jamais la seule. Une autre heure tardive dans le message ne prouve rien (« ouvre a 5h, ferme a 13h » n'est pas 17h), une duree non plus (attaque du 29/12)."""
    H = lambda q: [v for k, v in q[2] if k == "h"]; Z = list(R); bon = lambda n: (h := H(Z[n])) and max(h) < 720 and t[Z[n][0]] != "0" and not re.search(r"[ap]\.?m\b", t[Z[n][0]:Z[n][1]+4]) and not _DUREE.search(t[:Z[n][0]]); plus = lambda n: Z.__setitem__(n, (*Z[n][:2], Z[n][2] | {("h", v+720) for v in H(Z[n])}, *Z[n][3:]))
    for n, q in enumerate(R):
        if not bon(n): continue
        h = H(q); lien = t[R[n-1][1]:q[0]] if n else ""; av = H(Z[n-1]) if n and (_BORNE_A.fullmatch(lien) or _RELIE.fullmatch(lien) and re.search(r"\b(?:entre|between) ?$", t[:R[n-1][0]])) else []
        if _touche(t, *q[:2]) or any(min(h) < v <= 720 for v in av): plus(n)
    for n in range(len(Z)-2, -1, -1):
        if bon(n) and any(v >= 720 for v in H(Z[n+1])) and (p := [v for v in H(R[n+1]) if v < 720]) and min(H(Z[n])) < min(p) and (_BORNE_A.fullmatch(l := t[R[n][1]:R[n+1][0]]) or _RELIE.fullmatch(l) and re.search(r"\b(?:entre|between) ?$", t[:R[n][0]])): plus(n)
    return Z
_APM = r"(?: ?[ap]\.?m\b\.?| du soir| du matin| de l'apres[- ]midi| in the (?:morning|afternoon|evening)| at night)?"
_RX = [(n, re.compile(r)) for n, r in (
    ("iso", r"(?<![\d/])(\d{4})-(\d{2})-(\d{2})(?!\d)"),
    ("date3", r"(?<![\d/.])(\d{1,2})[/.](\d{1,2})[/.](\d{4}|\d{2})(?![\d/])"),
    ("date2", r"(?<![\d/.,])(\d{1,2})/(\d{1,2})(?![\d/])"),
    ("jm", rf"(?<![\w])(\d{{1,2}}|premier)(?:er|st|nd|rd|th)? (?:of )?({_JM})\b(?!-)(?:,? (\d{{4}})(?!\d))?"),
    ("mj", rf"(?<![\w])({_JM})\.? (?:the )?(\d{{1,2}})(?:st|nd|rd|th)?(?![\d:h])(?:,? (\d{{4}})(?!\d))?"),
    ("tousauf", rf"\b{_TOUS}(?: de la semaine)?,? {_SAUF} (?:le |les |on )?({_JR})\b(?:(?:,| et| and)+ (?:le |on )?({_JR})\b)?"),
    ("sauf", rf"\b{_SAUF} (?:le |les |on )?({_JR})\b"),
    ("plage", rf"\b({_JR}) (?:au|to|through|thru|a|until|till|jusqu'au) ({_JR})\b"),
    ("ouvres", r"\b(?:weekdays?|en semaine|jours ouvres|jours de semaine)\b"),
    ("tous", rf"\b{_TOUS}\b"), ("jour", rf"\b({_JR})\b"),
    ("midi", r"(?<!apres-)(?<!apres )\b(?:(half|quarter|(?:\d+|ten|twenty|five)(?: minutes?)?) (past|to) )?(midi|noon|midnight|minuit)\b(?: et (demie?|quart))?"),
    ("moins", rf"(?<![\w])({_N}|une)(?: heures?| ?h) moins (?:(le |un )quart|({_N}))({_APM})"),
    ("to", rf"(?<![\w])(?:(half)(?: past)?|(a )?quarter (to|past)|({_N})(?: minutes?)? (to|past)) ({_N})(?: o'?clock)?({_APM})"),
    ("hmot", rf"(?<![\w])({_M}|une)[- ]heures?(?: (?:(et demie?)|(?:et (quart))|({_N})(?! ?(?:{_UN})\b)))?({_APM})(?! (?:de|par|d')\b)"),
    ("hm", rf"(?<![\d.,:])(\d{{1,2}}) ?(?:h|:|heures?|hours?(?= \d\d(?!\d| [a-z]+s\b| people| personnes))) ?(\d{{2}})(?![\d:])(?: ?mn| ?min)?({_APM})"), ("minsec", r"(?<![\d.,:])(\d{1,2}) ?(?:mn|min|minutes?) ?([0-5]\d)(?!\d| [a-z]+s\b| people| personnes)(?: ?s(?:ec)?\b)?"),
    ("hq", rf"(?<![\d.,:])(\d{{1,2}}) ?(?:h|heures?) et (quart|demie?)({_APM})"), ("hpt", rf"(?<![\d.,:/€$£+-])(\d{{1,2}})\.([0-5]\d)(?![\d.%]|(?!\.)[^\W\d]*\d)(?! ?(?!in\b|a\b)(?:{_UN})(?![\w]))({_APM})"),
    ("douz", rf"(?<![\w])(?:({_N}|une?|a|one|half a|half|demi) ?-?)?(?:douzaines?|dozens?)\b"), ("quinz", r"\b(fortnight|quinzaine)\b(?! de? )"), ("grand", rf"(?<![\w.,])({_N}) (?:grand|k)\b(?! (?:format|modele|sac|plat|lit|verre))"),
    ("pm", r"(?<![\d.,:])(\d{1,2})( ?[ap]\.?m\b\.?)"),
    ("etdemi", rf"(?<![\w])({_N}|une?|an?|one)[ -]?({_UN})?{_DEMI}(?:[ -]({_UN}))?(?![\w])"),
    ("demi", rf"\b(?:une? |a |an )?(demi|half)(?:e)?[ -]?(?:an? |of an? )?({_UN})(?![\w])"),
    ("quarts", rf"\b(?:(trois|three|3)[- ](?:quarts|quarters)|(?:un |a )?(quart|quarter))[ -](?:d'|de |of[- ]an?[- ])({_UN})(?![\w])"),
    ("fraction", r"\b(?:un |une |one[- ]|a )(tiers|third|cinquieme|fifth|dixieme|tenth|sixieme|sixth|huitieme|eighth)\b"),
    ("fois", rf"(?<![\w])({_N}|une|once|twice)(?: ?(?:fois|times?))? (?:par|a|per|each|every) (heure|hour|jour|day|semaine|week)\b"),
    ("argav", rf"([€$£]) ?({_N})"),
    ("mixte", rf"(?<![\w])({_N}) ?(m|metres?) ?(\d{{2}})(?!\d)"),
    ("unite", rf"(?<![\w.,])({_N}|une?|one)[ -]?({_UN})(?![\w²³])(?!-(?!olds?\b))"),
    ("an", r"(?<![\d.,/])((?:19|20)\d\d)(?![\d.,/]\d|\d)"),
    ("moitie", r"\b(?:la |de )?(moitie|half)\b(?! (?:an?|hour|past))"),
    ("quart", r"\b(?:un |a )?(?:quart|quarter)\b(?= (?:off|du|des|de la|of (?:the|my|all))\b)"),
    ("double", r"\b(double|doubler|doubled|doubles)\b"),
    ("par", r"\b(?:par|chaque|every|per|each|an|une fois par|once an?|toutes les|tous les) (heure|heures|hour|jour|jours|day|semaine|week|mois|month|an|ans|year)\b|\b(hourly|weekly|monthly|yearly)\b|\b(?:the past |the last |une? |a |full )(year|month|week|an|mois|semaine)\b"),
    ("nu", rf"(?<![\w.,/#-])({_N})(?![\w]|[.,/]\d)"))]
_ORDRE_EN = re.compile(r"\b(?:the|and|to|of|my|is|for)\b")
def _jeu(a, b): return frozenset((a+k) % 7 for k in range((b-a) % 7+1))
_FRANCAIS = re.compile(r"\b(?:de|du|des|le|la|les|un|une|et|pour|je|avec|sur)\b")
def _separe(m):
    """« 200 300 personnes », « les salles 101 102 103 » : des nombres dits a la suite, pas 200 300. Meme longueur."""
    L = [int(x) for x in m[0].split()]; Z = list(zip(L, L[1:]))
    return m[0].replace(" ", ";") if all(b == a+1 for a, b in Z) or len(L) == 2 and all(a < b <= 2*a for a, b in Z) and all(x % 10 == 0 for x in L) else m[0]
@lru_cache(256)
def quantites(t):
    """Chaque quantite de t (minuscules, sans accents), ses valeurs possibles dans une unite commune."""
    t = re.sub(r"(?<![\d.,/])[1-9]\d\d(?: [1-9]\d\d)+(?![\d.,]\d| \d)", _separe, t); pris = [False]*len(t); R = []; en = len(_ORDRE_EN.findall(t)) > 1; soir = bool(_SOIR.search(t))
    for n, r in _RX:
        for m in r.finditer(t):
            i, j = m.span()
            if any(pris[i:j]) or i == j: continue
            g = m.groups(); V = set(); faible = False; S = t[j:j+28]
            if n == "iso": V = {("d", (int(g[1]), int(g[2]), int(g[0])))}
            elif n in ("date3", "date2"):
                a, b = int(g[0]), int(g[1]); y = (int(g[2])+(2000 if len(g[2]) == 2 else 0)) if n == "date3" else 0
                V = {("d", (q, p, y)) for p, q in ((a, b), (b, a) if en else (a, b)) if 0 < p < 32 and 0 < q < 13}
            elif n == "jm": V = {("d", (_JANV[g[1]], 1 if g[0] == "premier" else int(g[0]), int(g[2] or 0)))}
            elif n == "mj":
                if g[0] in ("may", "mars", "sept") and int(g[1]) > 31: continue
                V = {("d", (_JANV[g[0]], int(g[1]), int(g[2] or 0)))}
            elif n == "tousauf": V = {("js", frozenset(range(7))-{_JS[x] for x in g if x})}
            elif n == "sauf": V = {("js", frozenset(range(7))-{_JS[g[0]]}), ("js", frozenset({_JS[g[0]]}))}
            elif n == "plage": V = {("js", _jeu(_JS[g[0]], _JS[g[1]]))}
            elif n == "ouvres": V = {("js", frozenset(range(5)))}
            elif n == "tous": V = {("js", frozenset(range(7)))}; faible = True
            elif n == "jour": V = {("js", frozenset({_JS[g[0]]}))}
            elif n == "midi":
                if g[0] and g[0].isdigit() and re.search(r"\b(?:from|between|de) $", t[max(0, i-9):i]): i += len(g[0])+4; g = (None, None, *g[2:])      # « from 22 to midnight » : deux heures
                q = g[0] or g[3] or ""; q = 0 if not q else 30 if q[:2] in ("de", "ha") else 15 if q[:4] == "quar" else int(_val(q.split()[0])); V = {("h", ((720 if g[2] in ("midi", "noon") else 0)+(-q if g[1] == "to" else q)) % 1440)}
            elif n == "minsec": V = {("dur", int(g[0])*60.+int(g[1]))}
            elif n == "moins": V = _heures(int(_val(g[0]) if g[0] != "une" else 1), 0, g[3] or S, False, soir); q = 15 if g[1] else int(_val(g[2])); V = {(k, v-q) for k, v in V}
            elif n == "to":
                h = _val(g[5]); q = 30 if g[0] else 15 if g[2] else _val(g[3]); s = 1 if g[0] or (g[2] or g[4]) == "past" else -1
                if g[0] and "past" not in m[0] and (not re.search(r"\b(?:at|till?|until|by|before|after|around|about|not|from) $", t[max(0, i-8):i]) or re.match(rf" (?!in\b)(?:{_UN})\b", S)): continue      # « at half 6 » : 6 h 30
                if not (h == int(h) and 0 < h < 13 and q < 60) or not g[0] and re.search(r"\bfrom $", t[max(0, i-6):i]) or not g[0] and not g[2] and not re.search(r"(?:\bat|\bat about|arrives|leaves|until|by) $", t[max(0, i-10):i]) and not (g[6] or "").strip(): continue
                V = {(k, v+s*int(q)) for k, v in _heures(int(h), 0, g[6] or S, False, soir)}
            elif n == "hmot":
                h = 1 if g[0] == "une" else _val(g[0])
                if h > 24: continue
                q = 30 if g[1] else 15 if g[2] else int(_val(g[3])) if g[3] else 0; V = _heures(int(h), q, g[4] or S, False, soir)
                if not (g[4] or "").strip(): V |= {("dur", (h*60+q)*60.)}
            elif n == "hm": V = _heures(int(g[0]), int(g[1]), g[2] or S, "h" in m[0] or int(g[0]) > 12 or t[i:i+1] == "0", soir); V |= {("dur", (int(g[0])*60+int(g[1]))*60.)} if "h" in m[0] and not (g[2] or "").strip() else set()
            elif n == "hq": V = _heures(int(g[0]), 15 if g[1] == "quart" else 30, g[2] or S, True, soir); V |= {("dur", int(g[0])*3600.+(900 if g[1] == "quart" else 1800))}
            elif n == "hpt":                                                                  # « 7.15 » : une heure, ou un simple nombre
                V = _heures(int(g[0]), int(g[1]), g[2] or S, int(g[0]) > 12, soir)
                if not (g[2] or "").strip(): V |= {("n", float(f"{g[0]}.{g[1]}"))}
            elif n == "douz": V = {("n", 12.*(.5 if g[0] in ("half a", "half", "demi") else 1 if g[0] in ("un", "une", "a", "one") else _val(g[0])))} if g[0] else set()
            elif n == "quinz": V = {("dur", 14*86400.), ("dur", 15*86400.)}
            elif n == "grand": V = {("n", _val(g[0])*1000), *((f"arg{k}", round(_val(g[0])*1000, 2)) for k in range(4))} if en or " k" in m[0] else set(); V |= _unite("km", _val(g[0])) if V and " k" in m[0] else set()
            elif n == "pm": V = _heures(int(g[0]), 0, g[1], True, False)
            elif n == "demi": V = _unite(g[1], .5)
            elif n == "quarts": V = _unite(g[2], .75 if g[0] else .25)
            elif n == "etdemi":
                u = g[1] or g[2]
                if not u: continue
                V = _unite(u, (1 if g[0] in ("un", "une", "a", "an", "one") else _val(g[0]))+.5)
            elif n == "fraction": V = {("pct", {"t": 33.3, "c": 20., "f": 20., "d": 10., "s": 16.7, "h": 12.5, "e": 12.5}[g[0][0]] if g[0] != "tenth" else 10.)}
            elif n == "fois":
                if "fois" not in m[0] and "time" not in m[0] and g[0] not in ("once", "twice"): continue
                a = {"une": 1, "once": 1, "twice": 2}.get(g[0]) or _val(g[0]); V = {("dur", round(v/a, 1)) for k, v in _unite(g[1], 1)} if a else set()
            elif n == "argav": V = _unite(g[0], _val(g[1]))
            elif n == "mixte": V = {("long", round((_val(g[0])+int(g[2])/100)*1000, 1))}
            elif n == "unite":
                a = 1 if g[0] in ("un", "une", "one") else _val(g[0]); V = _unite(g[1], a)
                if re.fullmatch(r"[1-9]\d{0,2}[.,]\d{3}", g[0]) and any(k in ("poids", "vol", "long") for k, _ in V): V = _unite(g[1], a/1000) if "," in g[0] and not en and _FRANCAIS.search(t) else V | _unite(g[1], a/1000)      # « 1,500 kg » : un kilo et demi
                if g[1] in ("a", "in", "to", "s", "j", "k") and " " in m[0]: continue
                if g[1] == "h" and a <= 24: V |= _heures(int(a), 0, S, True, soir)
                if ("dur", 15*86400.) in V: V.add(("dur", 14*86400.))
                faible = g[0] in ("un", "une", "one")
            elif n == "an": V = {("an", int(g[0]))}
            elif n == "moitie": V = {("pct", 50.)}
            elif n == "quart": V = {("pct", 25.)}
            elif n == "double": V = {("pct", 100.)}
            elif n == "par": u = (g[0] or g[2] or (g[1] or "").replace("hourly", "hour").replace("ly", "")); V = _unite(u, 1); faible = True
            elif n == "nu":
                a = _val(g[0]); V = {("n", a)}
                if (z := re.search(r"\b(?:at|a|from|to|till?|until|de|by|before|after|around|about|vers|avant|apres|between|entre|(?:between|entre) \d+(?:[.:h]\d\d)? (?:and|et)|instead of|au lieu de) $", t[max(0, i-20):i])) and a == int(a) and 0 < a < 25: V |= _heures(int(a), 0, S, a > 12, soir or bool(re.search(r"\bfrom \d", t)))
                q = next((q for q in reversed(sorted(R, key=lambda q: q[0])) if q[1] <= i and i-q[1] < 60 and any(k in ("mois", "dur") for k, _ in q[2])), None)
                if u := re.search(rf"\d ?({_UN}) (?:sur|par|x|by) $", t[max(0, i-22):i]) or re.match(rf" ?(?:sur|x|by) \d+(?:[.,]\d+)? ?({_UN})(?![\w])", t[j:j+22]): V |= {z for z in _unite(u[1], a) if z[0] == "long"}
                if q and (u := re.search(rf"({_UN})$", t[q[0]:q[1]])) and re.search(r"\b(?:for|sur|en|pour|of|to|a|under|over|than|sous|moins de|plus de) $", t[max(0, i-9):i]): V |= _unite(u[1], a)
            if not V: continue
            for q in range(i, j): pris[q] = True
            if n in ("unite", "argav") and any(k[:3] == "arg" for k, _ in V):                 # 600 par an : 50 par mois
                if p := re.match(r" ?(?:par|per|a|an|/|chaque|each|every) ?(mois|month|an|year|annee)\b", S): V |= {("parmois", round(v/(1 if p[1][0] == "m" else 12), 2)) for k, v in V if k[:3] == "arg"}
            elif n == "nu" and (p := re.match(r" ?(?:par|per|a|an|/|chaque|each|every) ?(mois|month|an|year|annee)\b", S)): V |= {("parmois", round(_val(g[0])/(1 if p[1][0] == "m" else 12), 2))}
            R.append((i, j, frozenset(V), n, faible))
    return _apresmidi(sorted(R, key=lambda q: q[0]), t)
def _egale(a, b):
    for k, v in a:
        for l, w in b:
            if k != l: continue
            if v == w: return True
            if k == "d" and v[:2] == w[:2] and not (v[2] and w[2]): return True
            if k in ("poids", "long") and abs(v-w) <= .005*max(v, w): return True
    return False
_FERME = re.compile(r"\b(?:ferme\w*|closed|closes|repos)\b")
def _tirees(A, t):
    """Ce qui se calcule : « a 15h, rdv 1h avant » : 14 h ; « de 9h a 11h » : deux heures ; « 2016 ... 2026 » : dix ans ; « le lendemain du 24 » ; « 5 metres sur 4 » : 20."""
    R = []; J = [(x, v) for x, q in enumerate(A) for k, v in q[2] if k == "js"]
    if len(re.findall(r"\b(?:half|moitie)\b", t)) > 1: R += [((), {("n", v/2)}) for q in A for k, v in q[2] if k == "n" and v > 3]      # « 36 bagels, half plain half sesame » : 18 et 18
    if J and _FERME.search(t): R.append((tuple(x for x, _ in J), {("js", frozenset(range(7))-frozenset().union(*(v for _, v in J)))}))      # ferme lundi et mardi : ouvert du mercredi au dimanche
    for x, (i, j, V, *_ ) in enumerate(A):
        if m := re.search(r"\b(lendemain|veille|day (after|before)) (?:du |de |d'|of |le )*$", t[max(0, i-18):i]):
            R += [((x,), {("d", (v[0], v[1]+(1 if m[1] == "lendemain" or m[2] == "after" else -1), v[2]))}) for k, v in V if k == "d"]
        if re.search(r"\bday before\b|\bla veille\b", t): R += [((), {("d", (v[0], v[1]-1, v[2]))}) for k, v in V if k == "d" and v[1] > 1]
        for y, (i2, j2, W, *_ ) in enumerate(A):
            if x == y: continue
            for k, v in V:
                for l, w in W:
                    if k == "h" and l == "dur" and (m := re.match(r" (?:plus )?(avant|before|earlier|tot|apres|after|later|tard)\b", t[j2:j2+16])): R.append(((x, y), {("h", v+(-1 if m[1] in ("avant", "before", "earlier", "tot") else 1)*w/60)}))
                    if k == l == "h" and y == x+1 and w > v and re.fullmatch(r" ?(?:a|to|-|jusqu'a|until|et|and) ?", t[j:i2]): R.append(((y,), {("dur", (w-v)*60.)}))
                    if k == l == "an" and w > v: R.append(((x, y), {("mois", (w-v)*12.)}))
                    if k in ("long", "n") and l in ("long", "n") and y == x+1 and re.fullmatch(r" ?(?:sur|par|x|by|\*) ?", t[j:i2]): R.append(((), {("n", v*w), ("n", v*w/1000), ("n", v*w/1e6)}))
    return R
_LIEUDE = re.compile(r"\b(?:instead of|au lieu d[eu']s?|rather than|plutot qu[e'])(?!\w)")
def accord(S, T):
    """(les quantites du message retrouvees dans le texte, celles du texte retrouvees dans le message, sortes echangees)."""
    A, B = quantites(S), quantites(T); a, b = {}, {}
    for faible in (False, True):
        for x, p in enumerate(A):
            if x in a: continue
            for y, q in enumerate(B):
                if (y not in b or faible or p[4] or q[4]) and _egale(p[2], q[2]): a[x] = y; b.setdefault(y, x); break
    for y, q in enumerate(B):                                                                 # la meme valeur redite
        if y not in b and (x := next((x for x, p in enumerate(A) if _egale(p[2], q[2])), None)) is not None: b[y] = x
    for u, V in _tirees(A, S):
        for y, q in enumerate(B):
            if y not in b and _egale(V, q[2]): b[y] = -1; a.update({x: -1 for x in u if x not in a})
    for u, V in _tirees(B, T):
        for x, p in enumerate(A):
            if x not in a and _egale(V, p[2]): a[x] = -1; b.update({y: -1 for y in u if y not in b})
    K = [(x, y) for x, y in sorted(a.items()) if y >= 0 and not A[x][4] and not B[y][4]]; mal = set()
    for n, (x, y) in enumerate(K):
        for x2, y2 in K[n+1:]:
            if y2 >= y: continue
            if len(I_ := [bool(_LIEUDE.search(t[p[1]:q[0]])) for t, p, q in ((S, A[x], A[x2]), (T, B[y2], B[y]))]) == 2 and I_[0] != I_[1]: continue      # « 5pm instead of 3 » : « from 3 to 5 pm »
            if y2 < y and (z := {k for k, _ in A[x][2]} & {k for k, _ in A[x2][2]}) and not _egale(A[x][2], A[x2][2]):
                f = lambda t, q: _mots(t[slice(*_clause(t, q[0], q[1]))][-70:]); u, u2, v, v2 = f(S, A[x]), f(S, A[x2]), f(T, B[y]), f(T, B[y2])
                if _commun(u, v)+_commun(u2, v2) <= _commun(u, v2)+_commun(u2, v): mal |= z      # deux phrases rangees autrement ne sont pas deux valeurs echangees : chacune garde ses voisins
    return A, B, a, b, mal

# ---------- 2. les idees qui ont un contraire : (nom, +, -) ----------
IDEES = [(n, re.compile(rf"(?<![\w-])(?:[jmtldn]'?(?=[aeiouh]))?(?:{a})(?![\w])"), re.compile(rf"(?<![\w-])(?:[jmtldn]'?(?=[aeiouh]))?(?:{b})(?![\w])")) for n, a, b in (z.split(" | ") for z in r"""dire | mentionn\w+|parl(?:e[rz]?|ons)|evoqu\w+|cite[rz]?|mention(?:ed|s|ing)?|talk(?:ing)? about|openly|ouvertement|states? | sous silence|omet\w*|omit\w*|leav(?:e|es|ing) out|out|laiss\w+ de cote|tai[st]|taire|hid(?:e|es|ing)|cache[rz]?|de cote|exclu\w+|skip\w*
permis | autoris\w+|permis\w*|permet\w*|allow\w*|permitted|legal|le droit | interdi\w+|defendu\w*|forbid\w*|forbidden|ban|banned|prohibit\w*|illegal
avis | (?<=suis )pour|(?<=im )for|(?<=i'm )for|(?<=am )for|(?<=are )for|en faveur|favorable\w*|in favou?r|support(?:s|ing)?|back|soutien\w*|soutenir|defend\w*|ouvert a|open to|convient|ok with|okay with|fine with | contre|against|oppos(?:e|es|ed|ing)|opposition|m'oppose|hostile
suite | continu\w+|keep(?: [\w-]+){0,4} running|maintenu\w*|maintien\w*|reprennent|keep running|keeps? going|go(?:es)? on|carry on|still on|resume\w* | suspend\w*|suspens\w*|interromp\w+|s'arretent|arrete\w*|stopp?(?:s|ed)?|cancel\w*|annul\w+|paused?|discontinued|shut\w* down
eau | sec|secs|seche|seches|dry | humides?|mouille\w*|wet|damp|trempe\w*|moist
voir | affich\w+|montr(?:e|er|ez|ent)|shown?|shows|display\w*|visible\w*|appears? | cach\w+|masqu\w+|hid(?:e|es|den|ing)|invisible\w*
ouvert | ouvert\w*|ouvre\w*|ouvrir|opens?|opened|opening | ferme|fermes|fermee|fermees|fermer|fermez|ferment|closed?|closes|closing|shut
accord | accept\w+|d'?accord|agree\w*|approuv\w+|approve\w* | refus\w+|declin\w+|reject\w*|contest\w+|disagree\w*
present | present\w*|dispo|dispos|disponibles?|available|at the office|at work|au bureau|au travail|la(?=$|[,.;!?])|sur place | absent\w*|away|not in|indispo|indisponible\w*|unavailable
rempli | rempli\w*|complet\w*|fill(?:ed)?(?: in| out)?|complete\w* | vides?|empty|blank|incomplet\w*|unfilled
gout | j?aim(?:e|es|ent|er|ait|ais)|ador\w+|accept(?:e|es)|likes?|love\w*|enjoys?|happy|want|wanna|envie | detest\w+|hai[st]|hate\w*|dislike\w*|horreur
paye | paye\w*|paie\w*|paid|regle\w*|pay|pays | impaye\w*|unpaid|outstanding
memoire | souvenu\w*|souvien\w*|souvenir|rappel\w*|pens(?:e|er|ez) a|remember\w*|be sure|make sure|n'omets|includes?|remind\w* | oubli\w*|forg[eo]t\w*
qualite | bien|bon|bonne|bons|bonnes|good|well|decent\w*|correct\w*|great|fine|right|satisfaisant\w* | mauvais\w*|bad|badly|poor\w*|mal|wrong|nul|nulle|moche
possible | possible\w*|peut[- ]etre|may|might|maybe|perhaps|could|probable\w*|eventuel\w* | impossible\w*
savoir | connai\w+|connaitre|sai[st]|savoir|knows?|knew|comprend\w*|understand\w* | ignor\w+|unaware|je pige rien|perdu|lost
confiance | trusts?|confiance|croi[st] | distrusts?|mistrusts?|mefi\w+
reussir | reuss\w+|succeed\w*|passed|success\w* | echou\w+|echec|fail\w*|rat(?:e|er|ee)
ponctuel | ponctuel\w*|a l'heure|on time|punctual | en retard|late
allume | allum\w+|turn(?:s|ed|ing)? on|switch(?:es|ed|ing)? on | etein\w+|turn(?:s|ed|ing)? off|switch(?:es|ed|ing)? off
borne | depass\w+|exced\w+|exce(?:e|ss)\w*|(?:plus|more|longer|over) (?:de|d'|than|que)|plus d'|au moins|at least|minimum|over | pas plus|no more|not more|moins (?:de|d')|less than|fewer than|max\w*|au plus|at most|limit\w*|under|tops|up to|no longer than|below|sous
depense | payant\w*|depens\w+|spend\w*(?: any| your| my| too much)*(?: money)?|costs? | gratuit\w*|free
pret | me pret\w+|m'a pret\w+|(?:lent|lends?) me|j'emprunt\w+|j'ai emprunt\w+|i borrow\w*|i'm borrowing | (?:je|j'ai) (?:(?:lui|leur|te) )?(?:ai )?pret\w+|i (?:lent|lend)|m'emprunt\w+|borrow(?:s|ed) (?:my|from me)
avec | avec|with|contient\w*|contenir|contains?|has|have|avoir|comport\w*|mets|mettre|inclu\w+|includ\w+|some | sans|without
capable | can|able|could|peu[xt]|pouv\w+|pourr\w+ | can't|cant|cannot|couldn't|couldnt|unable|incapables?|impossible|m'empeche
temps | le temps|time to|(?:have|had) (?:the |any |enough )?time|assez de temps | manqu\w+ de temps|le temps m'a manque|lack(?:s|ed)? (?:the |of )?time|no time|too busy|short on time|deborde\w*
connecte | logged in|connecte\w*|signed in|online|en ligne | logged out|deconnecte\w*|signed out|offline|hors ligne
part | chacune?|each|par personne|per person|par tete|apiece|l'unite|piece|per head | au total|in total|total|en tout|altogether|overall
simple | simples?|simply|plain|easy|facile\w* | compliqu\w+|complicated|complexe?s?|jargon|difficile\w*|hard
marche | fonctionn\w+|marche|marchent|works?|worked|working | en panne|broken|hors service|out of order|down
gagner | gagn\w+|w[io]n|wins | perd\w*|lose|loses|losing
monter | augment\w+|hausse|increas\w*|rais(?:e|ed|es)|went up|goes up|going up|gone up|risen|rise|rises | baiss\w+|diminu\w+|decreas\w*|reduc\w*|redui\w*|lower\w*|went down|goes down|dropped|fallen
poli | poli\w*|courtois\w*|gentiment|gentil\w*|aimable\w*|polite\w*|courteous\w*|kind|kindly|nice|nicely | impoli\w*|rude\w*|secs?|seche\w*
sobre | sobre\w*|humble|modest\w*|discret\w* | arrogant\w*|en faire trop|over the top|show[- ]off
garder | gard(?:e|er|ez)|conserv\w+|keep(?:s|ing)?|preserv\w*|tel quel|telle quelle|intact\w*|exactly as|identiques? | supprim\w+|efface\w*|enlev\w+|retir\w+|delet\w*|remov\w*|chang(?:e|er|ez|es|ing)|modifi\w+|touch(?:e|er|ez)?
plein | staffed|occupe\w*|tout le monde|everyone|everybody | personne|nobody|no one
vrai | honnet\w*|honest\w*|verite|truth\w* | mens|ment|mentir|mentez|mensonge\w*|lie|lying
peur | peur|effray\w+|scar(?:y|ed)|afraid | rassur\w+|reassur\w*""".splitlines())]
_COUPE = re.compile(r"[.;:!?\n,()«»\"]|\b(?:mais|but|car|because|donc|so|sinon|otherwise|puis|then|et|and|pcq|parce qu)\b")
_FILE = r"(?:(?!(?:et|and|mais|but|que|qui|that|who|si|if|quand|when|pour|for|im|i|i\'m|je|tu|il|elle|on|we|he|she|they|please|cause|stp)\b)[\w'-]+ ){0,3}"
_NAV = re.compile(rf"(?:\b(?:pas|jamais|sans|aucune?|ni|rien|evite[rz]?(?: de)?|evitant(?: de)?|arrete[rz]? de|not|never|no|without|avoid|cannot|nobody|none|dont(?! (?:la|le|les|l'|un|une|je|tu|il|elle|on|nous|vous|j'|mon|ma|mes|son|sa|ses|ce|cette|ces)\b)|doesnt|didnt|isnt|arent|wasnt|cant|wont|shouldnt|wouldnt|couldnt|hasnt|havent|mustnt|werent|hadnt|aint|neednt)|n't) {_FILE}$")
_QUE = re.compile(r"\b(?:pas|not|no|n't|isnt)(?: \w+){0,2} (?:que |qu'|that |qu')(?:[\w'-]+ ){0,3}$|\b(?:pas que|pas qu'|not that|not like)(?:[\w']* ){0,5}$"); _NAP = re.compile(r" (?:(?:lui|leur|y|en|du|tout|vraiment|encore) )?(?:pas|jamais|rien|aucune?|nothing|nobody|not)\b(?! (?:mal|que\b))")
_PERSONNE = re.compile(r"\b(?:personne|nobody|no one|aucune? \w+) (?:qui|ki|who|that) (?:[\w'-]+ ){0,3}$")      # « personne qui connait pas » : tout le monde connait
def _clause(t, i, j):
    a = max((m.end() for m in _COUPE.finditer(t, 0, i)), default=0); m = _COUPE.search(t, j); return a, m.start() if m else len(t)
def _niee(t, i, j, a):
    """Combien de refus portent sur ce mot. « ne ... pas » n'en fait qu'un ; « pas que j'aime pas » en fait deux."""
    av = t[a:i]; n = 0
    if m := _NAV.search(av):
        n += 1; z = av[m.start():].split()[0]; av = re.sub(r"\bne $", "", av[:m.start()]); m = _NAV.search(av)
        q = _QUE.search(av); n += bool(q and not re.search(r"impossible|exclu", q[0]) or not q and _PERSONNE.search(av) or not q and m and not (z in ("aucun", "aucune", "rien", "jamais", "ni", "nobody", "none") and len(av[m.start():].split()) < 3))      # « sans jamais », « pas ... aucun » : un seul refus
    elif q := _QUE.search(av): n += 1+bool(re.search(r"impossible|exclu", q[0]))             # « pas impossible que je sois en retard » : ni l'un ni l'autre
    return n+bool(_NAP.match(t[j:j+26]))
@lru_cache(256)
def idees(t):
    """[(idee, signe, debut, fin, proposition, signe du mot seul)] : le signe tient compte des refus."""
    R = _idees(t); return [z for z in R if not any(y[0] == z[0] and y[2] <= z[2] and z[3] <= y[3] and y[3]-y[2] > z[3]-z[2] for y in R)]      # « le temps m'a manque » n'est pas « le temps »
def _idees(t):
    R = []
    for n, p, q in IDEES:
        P = [(m.start(), m.end(), 1) for m in p.finditer(t)]+[(m.start(), m.end(), -1) for m in q.finditer(t)]
        for i, j, s in P:
            a, b = _clause(t, i, j)
            R.append((n, s if n == 'part' else s*(-1)**_niee(t, i, j, a), i, j, (a, b), s))
    return R
@lru_cache(4096)
def _mots(x):
    from doutes import FR, EN, PETITS
    return tuple(w for w in re.findall(r"[a-z]{3,}", x) if w not in FR and w not in EN and w not in PETITS and w not in _CREUX)
_CREUX = set("les des une the and you qui que est sont dans pour avec sur par mon mes son ses nos vos aux pas plus are was for his her its our can has had not but moi toi lui faire fais fait dis dit dire tell write ecris ecrire redige message texte mail say get make give donne donner tout tous toute toutes all any jamais never quand when lorsque only seulement uniquement etre avoir will would should peut dois doit faut guy guys dude gars mec".split())
def _meme(a, b):
    from relations import meme
    try: return a == b or meme(a, b)
    except Exception: return False
def _commun(A, B): return sum(any(_meme(a, b) for b in B) for a in A)

# ---------- 3. qui vient d'abord ----------
_AVANT = re.compile(r"\b(avant (?:que |qu'|de |d')?|before |until |till |jusqu'a ce qu(?:e |')|jusqu'a |apres (?:que |qu'|avoir |etre )?|after |une fois (?:que |qu')?|once |des que |des qu'|as soon as )")
_PUIS = re.compile(r"\b(?:et (?:ensuite|apres(?: seulement)?|seulement apres)|and (?:then|only then)|puis|then) ")
@lru_cache(256)
def ordres(t):
    """[(ce qui vient d'abord, ce qui vient ensuite, debut, fin)]. « pas A avant B », « not A until B » : B d'abord."""
    R = []
    for m in _AVANT.finditer(t):
        if re.match(r"\W*$|\W", t[m.end():m.end()+1] or " "): continue
        a = max((x.end() for x in re.finditer(r"[.;:!?\n]", t[:m.start()])), default=0); f = re.search(r"[.;:!?\n]", t[m.end():]); z = m.end()+f.start() if f else len(t); w = m[1].strip()
        c = t.find(",", m.end(), z); B = t[m.end():c if c > 0 else z]; tete = not _mots(t[a:m.start()])
        if tete and c < 0: continue
        A = t[c+1:z] if tete else re.split(r",|\b(?:et|and|mais|but|car|because)\b", t[a:m.start()])[-1]
        nie = len(re.findall(r"\b(?:pas|jamais|not|never|cannot|cant|dont|wont|shouldnt)\b|n't\b", A)) % 2; X, Y = _mots(A), _mots(B)[:4]
        if not X or not Y: continue
        d = w[:5] in ("avant", "befor"); u = w[:3] in ("unt", "til", "jus")
        if u and not nie: continue                                                             # « jusqu'a lundi » : une duree, pas un ordre
        R.append((X, Y, m.start(), z) if d and not nie else (Y, X, m.start(), z) if not nie or d or u else None)
    for m in _PUIS.finditer(t):
        a = max((x.end() for x in re.finditer(r"[.;!?\n]", t[:m.start()])), default=0); f = re.search(r"[.;!?\n]", t[m.end():]); X, Y = _mots(t[a:m.start()]), _mots(t[m.end():m.end()+f.start() if f else len(t)])[:4]
        if X and Y: R.append((X, Y, m.start(), m.end()))
    return [r for r in R if r]
def _suit(A, B):
    """1 : le meme ordre ; -1 : l'ordre inverse ; 0 : on ne sait pas."""
    d = min(_commun(A[0], B[0]), _commun(A[1], B[1])); i = min(_commun(A[0], B[1]), _commun(A[1], B[0]))
    return 1 if d > i else -1 if i > d else 0

# ---------- 4. lever une note ----------
_NIE = re.compile(r"\b(?:pas|jamais|sans|aucune?|ni|rien|not|never|no|without|cannot|nobody|dont(?! (?:la|le|les|l'|un|une|je|tu|il|elle|on|nous|vous|j'|mon|ma|mes|son|sa|ses|ce|cette|ces)\b)|doesnt|didnt|isnt|arent|wasnt|cant|wont|shouldnt|wouldnt|couldnt|hasnt|havent|werent|hadnt|aint|mustnt)\b|n't\b")
_RESTRICTION = re.compile(r"\b(?:sauf|except\w*|hormis|a part|seule?s?|seulement|uniquement|only|unless|(?<!demande )(?<!demander )(?<!savoir )si|(?<!ask )(?<!know )(?<!see )if|sinon|otherwise)\b")      # « demande si on peut » : une question, pas une condition
_PLUSOU = re.compile(r"\b(?:(apres|after|a partir de|des|from|since|depuis|plus de|plus d'|over|more than|au moins|at least|min(?:imum)?|later than)|(avant|before|until|till|jusqu'a|by|moins de|moins d'|under|less than|fewer than|max(?:imum)?|au plus|at most|up to))(?: [a-z']+){0,2} ?$")
def _borne(t, q):
    """+1 : « apres 17 h », « au moins 4 » ; -1 : « avant 17 h », « 4 au plus » ; 0 : rien. Un refus retourne le sens."""
    a = _clause(t, q[0], q[1])[0]; m = _PLUSOU.search(t[a:q[0]])
    if m and re.match(r"\S+ (?:least|most|moins|plus|than) .*\b(?:at|a) $", m[0]): m = None                  # « can i at least leave at 5 » : au moins partir, a 5 h
    if m: return (1 if m[1] else -1)*(-1)**(len(_NIE.findall(t[a:q[0]])) % 2)
    m = re.match(r" ?(?:[a-z]+ )?(?:(au moins|at least|min(?:imum)?|or more|ou plus)|(au plus|max(?:imum)?|at most|tops|or less|ou moins|only))\b", t[q[1]:q[1]+24]); return 0 if not m else 1 if m[1] else -1
_SEULSI = re.compile(r"\b(?:(?:only|just) (?:if|when|once|after)|(?:seulement|uniquement|juste) (?:si|s'|quand|lorsque|apres|une fois)|que (?:si|s'(?=il)|quand))(?!\w)|\b(?:only|seulement|uniquement)\b(?=[^.;,]{0,40} (?:if|when|once|after|si|quand|apres|lorsque|une fois)\b)")
_SANSSI = re.compile(r"\b(?:unless|until|till|jusqu'a ce qu(?:e|')|sauf (?:si|s'|quand)|a moins qu(?:e|')|except (?:if|when))")
def _conditionnel(t):
    """« A sauf si B » : sans B, A ; « A seulement si B » : sans B, pas A. (signe de A sans B, idee, mots de B, debut, fin)."""
    m = _SANSSI.search(t); k = 1
    if not m: m = _SEULSI.search(t); k = -1
    if not m: return None
    a, b = _phrase(t, m.start()); I = [z for z in idees(t) if a <= z[2] < m.start() and z[0] in ("garder", "voir", "ouvert", "suite", "allume", "permis")]; A = t[a:m.start()]
    return k*(I[-1][1] if I else (-1)**(len(re.findall(r"\b(?:pas|jamais|not|never|dont|doesnt|cannot|cant|wont|aucune?)\b|n't\b", A)) % 2)), I[-1][0] if I else "", _mots(t[m.end():b]), a, b
def _memecondition(S, T):
    A, B = _conditionnel(S), _conditionnel(T); return A[3:] if A and B and A[:2] == B[:2] and _commun(A[2], B[2]) and _commun(_mots(S[A[3]:A[4]]), _mots(T[B[3]:B[4]])) > 1 else None
def _jamaissans(S, T):
    """« never deploy without running the tests » : « always run the tests before deploying »."""
    for m in re.finditer(r"\b(?:never|jamais|pas|dont|do not|cannot|cant) ([^.;,]{3,50}?) (?:without|sans) ([^.;,]{3,50})", S):
        if re.search(r"\b(?:always|toujours|before|avant|only after|apres|must|obligatoire\w*|condition|doit|autorise\w*)\b", T) and not _NIE.search(T) and _commun(_mots(m[1]), _mots(T)) and _commun(_mots(m[2]), _mots(T)): return m.span()
def _jours(L): return frozenset().union(*(v for q in L for k, v in q[2] if k == "js"))
def _places(y, t):
    """Tous les endroits de t ou la note est ecrite, quatre au plus. « 1000 » y est aussi « 1 000 » ; « isn't » y est aussi « isnt »."""
    k = cle(re.sub(r"^… |…$", "", y)).replace("’", "'").strip(); r = "[ ,.'\u202f\u00a0]?".join(k) if re.fullmatch(r"\d{4,}", k) else re.sub(r"(?<=n)'?(?=t\b)|(?<=[a-z])'(?=[a-z])", "'?", re.escape(k).replace("\\'", "'"))
    M = [m.span() for m, _ in zip(re.finditer((r"(?<!\d)" if k[:1].isdigit() else r"(?<!\w)" if k[:1].isalnum() else "")+r+(r"(?!\d)" if k[-1:].isdigit() else r"\w*" if len(k) > 40 else r"(?!\w)" if k[-1:].isalnum() else ""), t), range(5))] if k else []; return M if len(M) < 5 else []
_POLI = re.compile(r" (?:for|about|to|i|im|if|that|pour|de|du|d'|je|j'|si|it)\b")
def _laissee(S, A, x):
    """La personne a-t-elle laisse cette valeur pour une autre, juste apres ? « 14 h, ah non 16 h », « oublie les 8 ». « le 7.45, so half an hour late, sorry » n'en laisse aucune."""
    i, j, V = A[x][:3]; K = {k for k, _ in V}; meme = lambda q: bool(K & {k for k, _ in q[2]}) or q[3] == "nu" and not K & {"js", "an"}      # « 90 days, no make it 60 », « le 6 décembre, non le 5 »
    if re.search(r"\b(?:oublie[rz]?|forget|scratch|cancel|annule[rz]?|laisse tomber|drop)\b[^.;,]{0,18}$", S[max(0, i-30):i]): return True
    if (q := next((q for q in A[x+1:] if q[0] >= j and meme(q)), None)) and q[0]-j < 30 and re.search(r"\b(?:euh+|uh+|umm?|erm|hmm+|oups|oops)\b[^.;!?]{0,10}$", S[j:q[0]]): return not _egale(V, q[2])      # « 140 bpm euh 142 »
    for m in _REVIRE.finditer(S, j, j+60):
        if m[0] in ("sorry", "pardon") and (not re.match(r"\W*\w", S[m.end():]) or _POLI.match(S, m.end())): continue
        q = next((q for q in A[x+1:] if q[0] >= j and not (q[4] and q[0] < m.start()) and meme(q)), None)
        if q and q[0] >= m.end() and q[0]-m.end() < 40 and not _egale(V, q[2]) or not q and m.start()-j < 26 and not re.search(r"[.!?;\n]", S[j:m.start()].rstrip(" .")): return True
    return False
_REFUSEE = re.compile(r"\b(?:(?<!depasse )(?<!depasser )(?<!depassez )pas|non|not|no|(?<!pas )(?<!non )plus(?! d)|n't|instead of|au lieu d[eu']s?|plutot que|rather than)(?!\w)(?!,? (?:plus|moins|more|less|fewer|later|earlier|avant|apres|before|after|until|sorry|sry|wait|pardon|attends?|en fait|actually|plutot|finalement|euh|i mean|make))(?:(?!\b(?:avant|before|apres|after|until|moins|plus|more|less|over|above|under|exceed)\b)[^.;,\d]){0,16}$")      # « pas la avant 19 h » : 19 h n'est pas refuse
def _refusee(t, q): return bool(_REFUSEE.search(t[max(0, q[0]-30):q[0]]))
def _suiv(t, q):
    """Le mot plein qui suit la valeur : la chose comptee. « 14 of them are for the balcony » : balcony."""
    m = re.search(r"[.,;:!?\n()]|\b(?:et|and|mais|but|ou|or|pas|not|puis|then)\b|\d", t[q[1]:q[1]+34]); W = _mots(t[q[1]:q[1]+(m.start() if m else 34)]) if not m or m.start() or 1 else (); return W[0] if W and not (q[1]+34 < len(t) and not m and t[q[1]:q[1]+34].endswith(W[0]) and t[q[1]+34:q[1]+35].isalpha() and len(W) < 2) else ""
def _chose(S, A, x):
    """La chose comptee ; celle de la valeur laissee si la personne ne la redit pas : « 6 bags, actually make it 8 »."""
    return _suiv(S, A[x]) or next((w for y in range(x-1, -1, -1) if A[x][0]-A[y][1] < 60 and _laissee(S, A, y) and (w := _suiv(S, A[y]))), "")
_LIMITE = re.compile(r"\b(?:au moins|at least|min(?:imum|imale?)?|max(?:imum|imale?)?|au plus|at most|(?:plus|moins) (?:de|d')|(?:more|less|fewer) than|over|under|up to|jusqu'a|within|tops|depass\w*|exce[ed]\w*|limit\w*|plafon\w*|cap(?:ped)?|ou (?:plus|moins)|or (?:more|less)|partir de|sous|below|no more|no longer|no bigger|pas plus|maxi|mini)(?!\w)")
_PERIODES = [("h", r"heures?|hours?|hourly|horaires?|h"), ("j", r"jours?|days?|daily|journalier\w*|quotidien\w*|j"), ("s", r"semaines?|weeks?|weekly|hebdo\w*"), ("m", r"mois|months?|monthly|mensuel\w*|mensualites?"), ("a", r"ans?|annees?|years?|yearly|annual\w*|annuel\w*")]
_RYTHME = re.compile(r" ?(?:par|per|a|an|/|chaque|each|every|de l'|l'|la|the) ?(heure|hour|h|jour|day|j|semaine|week|mois|month|an|annee|year)\b")
def _valeurs(Q, S, T, ajout, C):
    """Pourquoi ces valeurs de S ne sont pas surement dans T, ou "". S est le message, sauf pour un ajout."""
    A, B, a, b, mal = C; sortes = {k for x in Q for k, v in A[x][2] if a.get(x, -1) < 0 or any(k == l and _egale({(k, v)}, {(l, w)}) for l, w in B[a[x]][2])}
    if any(x not in a and not A[x][4] for x in Q) or any(k in mal for k in sortes): return f"quantite {[S[A[x][0]:A[x][1]] for x in Q if x not in a]} {mal}"
    if any(a.get(x, -1) >= 0 and _borne(S, A[x]) == -_borne(T, B[a[x]]) != 0 for x in Q): return "borne"
    for x in Q:
        if (y := a.get(x, -1)) < 0: continue
        f = T[slice(*_phrase(T, B[y][0]))]
        if not {k for k, _ in A[x][2]} & {"h", "d", "js", "an"} and _borne(S, A[x]) and not _borne(T, B[y]) and not _LIMITE.search(f): return "borne perdue"
        if (m := _RYTHME.match(S, A[x][1])) and (P := {k for k, w in _PERIODES if re.fullmatch(w, m[1])}) and not any(re.search(rf"\b(?:{w})\b", f) for k, w in _PERIODES if k in P) and not {z for z in A[x][2] if z[0] == "parmois"} & B[y][2]: return "rythme"
    for x in Q:
        y = a.get(x, -1); (M, P, p), (N, R, r) = ((T, B, y), (S, A, x)) if ajout else ((S, A, x), (T, B, y))      # M : le message, N : le texte
        if p < 0 and any(_laissee(M, P, n) for n, q in enumerate(P) if sortes & {k for k, _ in q[2]}) if r < 0 or p < 0 else (_laissee(M, P, p) or _refusee(M, P[p])) and not _refusee(N, R[r]) and not (_LIEUDE.search(M) and re.search(r"\b(?:from|de|du) $", N[:R[r][0]])): return "ancienne valeur"
    if any(yy not in b and not q[4] and sortes & {k for k, _ in q[2]} and not (ajout and _laissee(T, B, yy)) for yy, q in enumerate(B)): return "valeur en trop"      # une autre valeur du meme genre est en trop
    return ""
def rendu(p, source, texte):
    """« chiffre perdu : 2500 » quand le texte dit 2,5 km ; « chiffre inventé : 13 » quand le message dit « 1h » : la meme valeur, ecrite autrement. L'alerte tombe, l'IA n'ecrit pas deux fois."""
    n, _, v = p.partition(" : ")
    if n not in ("chiffre perdu", "chiffre à vérifier", "chiffre inventé") or not v.isdigit(): return False
    try:
        S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'"); ajout = n == "chiffre inventé"; S, T = (T, S) if ajout else (S, T); C = accord(S, T)
        M = [m.span() for m in re.finditer(r"(?<!\d)"+("[ ,.'\u202f\u00a0]?".join(v) if len(v) > 3 else v)+r"(?!\d)", S)]; Q = [[x for x, q in enumerate(C[0]) if q[0] <= i and j <= q[1]] for i, j in M]
        return bool(Q) and all(Q) and not _valeurs([x for z in Q for x in z], S, T, ajout, C)
    except Exception: return False
_CALCUL = re.compile(r"\b(?:moitie|half|double\w*|triple\w*|remise|discount|off|chacune?|each|per person|par personne|par tete|total\w*|restent?|left|remaining|en moins|de moins|en plus|de plus|fewer|extra|ajoute\w*|add|enleve\w*|remove\w*|split|partage\w*|divise\w*)\b|%"); _ENVIRON = re.compile(r"\b(?:environ|about|around|roughly|nearly|almost|presque|approx\w*|une? (?:diz|vingt|trent|quinz|centa)aine|genre|or so)\b")
@lie
def echanges(source, texte):
    """[extrait] : une valeur du message a disparu, une autre a pris sa place. « 3 comprimés » rendu « cinq comprimés », « 7h45 » rendu « 8 h 45 », « every 6 hours » rendu « every four hours ». Les deux bouts sont tenus : meme nature, meme chose comptee ; ni un calcul, ni un arrondi, ni une valeur laissee. Au doute, rien."""
    S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'")
    if len(S) != len(source) or len(S) > 6000: return []
    A, B, a, b, _ = accord(S, T); X = [x for x, q in enumerate(A) if x not in a and not q[4] and not _laissee(S, A, x) and not _refusee(S, q)]; Y = [y for y, q in enumerate(B) if y not in b and not q[4] and not _refusee(T, q)]; R = []
    if not X or not Y: return []
    H = {v for q in A for k, v in q[2] if k == "h"}; DU = {v/60 for q in A for k, v in q[2] if k == "dur"}
    nb = lambda q: next((v for k, v in q[2] if k == "n"), None); dits = lambda t: set(re.findall(r"\d+", t)); K = lambda q: {k for k, _ in q[2]}
    for x in X:
        i, j = A[x][:2]
        if re.match(r" ?(?:ou|or|/) ?(?:\d|"+_M+r")", S[j:j+14]) or re.search(r"(?:\d|\b(?:"+_M+r")) ?(?:ou|or|/) ?$", S[max(0, i-14):i]): continue
        for y in Y:
            k = K(A[x]) & K(B[y])
            if not k or _ENVIRON.search(T[max(0, B[y][0]-16):B[y][0]]): continue
            if dits(T[B[y][0]:B[y][1]]) & {n for q in A[x+1:] if q[3] == "nu" for n in dits(S[q[0]:q[1]])}: continue      # « 6 ans, enfin (...) donc mets 5 » : la nouvelle valeur est dite plus loin
            U, V = _mots(S[slice(*_phrase(S, i))]), _mots(T[slice(*_phrase(T, B[y][0]))])
            if "n" in k:
                u, v = _chose(S, A, x), _suiv(T, B[y]); p, q = nb(A[x]), nb(B[y]); L = [n for z in X if z != x and (n := nb(A[z])) is not None]
                if not u or not v or not _meme(u, v) or _CALCUL.search(S) or q in (p*2, p/2) or any(q in (p+n, p*n, abs(p-n), n and p/n) for n in L) or S[i:j] in dits(T): continue
            else:
                s = "h" if "h" in k else sorted(k)[0]; f = lambda L, Z: [z for z in Z if s in K(L[z])]
                if len(f(A, X)) != 1 or len(f(B, Y)) != 1 or not _commun(U, V) or s in ("pct", "an", "parmois") or s[:3] == "arg" and _CALCUL.search(S): continue
                p, q = (next(v for k_, v in z[2] if k_ == s) for z in (A[x], B[y]))
                if s not in ("h", "d", "js") and q in (p*2, p/2) or s == "h" and any(l == "h" and w in (h+d, h-d) for l, w in B[y][2] for h in H for d in DU): continue      # un aller-retour, « 9h, dans 45 min » : un calcul
                if s == "h" and any((v-w) % 720 == 0 for k_, v in A[x][2] for l_, w in B[y][2] if k_ == l_ == "h") or dits(S[i:j]) & dits(T)-dits(T[B[y][0]:B[y][1]]) and s not in ("h", "d") or s == "js" and (len(p) > 1) != (len(q) > 1): continue
                if s == "dur" and "h" in K(A[x]) | K(B[y]): continue
            R.append(_extrait(source, i, j, 18, 20)); break
    return list(dict.fromkeys(R))
def lever(N, source, texte, lang="fr"):
    """Les notes sans celles dont le texte dit deja le contenu, autrement. Si quelque chose est dit a l'envers, aucune n'est levee."""
    try:
        if not N or opposes(source, texte, lang): return N
        from relations import tournes; Z = tournes(source, texte); S = cle(source).replace("’", "'")      # « the vet called the breeder » rendu a l'envers : tous les mots sont la, la note reste
        return [y for y in N if any(i < q and p < j for i, j in Z for p, q in ([] if AJOUT.match(str(y)) else _places(str(y), S))) or not _tenu(str(y), source, texte, lang)]
    except Exception: return N
_POSEE = re.compile(r"\?|\best[- ]ce\b|(?:^|[.,;:!?] ?|\b(?:et|and|hi|hello|bonjour|salut) )(?:are|is|do|does|did|can|could|will|would|have|has|how|what|when|where|why|who|which|comment|combien|pourquoi|quand|quels?|quelles?) (?:you|u|i|we|they|he|she|it|the|there|much|many|long|est|es|sont|on|je|tu|vous)\b")
def _tenu(y, source, texte, lang):
    def dis(x): return TRACE and print("   garde :", x)
    S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'"); ajout = bool(AJOUT.match(y)); y = AJOUT.sub("", y)
    if ajout: S, T = T, S
    if len(y) > 160 or not (P := _places(y, S)): return dis("introuvable")
    return all(_tenue(y, p, S, T, ajout, lang) for p in P)
def _tourne_refus(S, T, c, N):
    """« le gros mange pas les croquettes du petit » rendu « le petit ne mange pas les croquettes du gros » : le refus est la, mais ce qui le precedait le suit, et l'inverse."""
    for m in _NIE.finditer(S, *c):
        A, B = [w for w in _mots(S[c[0]:m.start()]) if not _meme(w, "faire")][-3:], _mots(S[m.end():c[1]])[:4]
        for n in N:
            d, f = _clause(T, n.start(), n.end()); X, Y = _mots(T[d:n.start()]), _mots(T[n.end():f]); dans = lambda w, L: any(_meme(w, x) for x in L)
            if any(dans(w, Y) and not dans(w, X) and not dans(w, B) for w in A) and any(dans(w, X) and not dans(w, Y) and not dans(w, A) for w in B): return True
    return False
_AVM = re.compile(r"\b(?:morning|breakfast|before (?:work|school|the first train|dawn|sunrise)|dawn|sunrise|wake up|get up|matin)\b"); _PM = re.compile(r"\b(?:tonight|evening|dinner|supper|after (?:work|school)|bedtime|before bed|bed by|sunset|afternoon|night|nights|gig|concert|party|eve|pm|soir|aprem)\b")
_MIDI = re.compile(_AVM.pattern+"|"+_PM.pattern+r"|\b(?:lunch|noon|midnight|late|early)\b|\d ?[ap]\.?m\b")
_DITE = re.compile(r"(?<![\d.,:$£€])(\d{1,2})(?: ?h ?(\d\d)?|[:.](\d\d))?(?: ?o'?clock)? ?(?:(a\.?m\b|(?:du|le|demain) mat(?:in)?\b|(?:in the|tomorrow|this) morning\b)|(p\.?m\b|(?:du|le|ce|demain) soir\b|(?:de l'|cet |l')apres[- ]?midi\b|(?:de l'|cet )aprem\b|(?:in the|tomorrow|this) (?:afternoon|evening)\b|at night\b|tonight\b))")
_DEGRE = re.compile(r"(?:(?<![^\s(:])(?P<m>[-−–])|(?<!\bau )(?<!\bat )\b(?P<n>moins|minus|negative) )?(?<![\d.,])(?P<v>\d+(?:[.,]\d+)?) ?(?:°|degres?\b|degrees?\b)(?P<z>[^.;\n]{0,14}?\b(?:sous zero|(?:below|under) (?:zero|freezing))\b)?")
_SIGNE = re.compile(r"(?:\b(?:fait|fera|faire|faisait|its|it's|is|be|at|hit|was|reste[rz]?|descend\w*|drops? to|goes to|monte|a|sous|est(?= -)) )(?:[-−–]|moins |minus |negative )(\d{1,2})(?![\d%]|[.,:]\d| ?(?:%|€|\$|£|h\b|min\w*|heures?|hours?|jours?|days?|sem\w*|weeks?|mois|months?|ans?\b|years?|euros?|francs?|chf|balles|bucks|dollars?|pounds?|m\b|cm|km|kg|g\b|points?|pts?|personnes?|people|fois|times|pourcent|percent))")
_MILLIEME = re.compile(r"(?<![\d.,])(\d{1,3})\.(\d{3}) ?(ml|mg|cl|kg|l|lit(?:re|er)s?)\b")
@lie
def precis(source, texte):
    """Ce que la personne a ecrit en toutes lettres et qui ne peut pas changer : le matin devenu le soir, le signe d'une temperature, « 1.250 kg » devenu « 1250 kg »."""
    S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'")
    if len(S) != len(source): return []
    L = lambda t: [(int(m[1]) % 12, int(m[2] or m[3] or 0), "p" if m[5] else "a", m.start(), m.end()) for m in _DITE.finditer(t) if int(m[1]) <= 12]
    nuit = lambda t: [(h, n, "a" if (h == 0 or h < 6) and re.search(r"at night$", t[i:j]) else d, i, j) for h, n, d, i, j in L(t)]      # « 2 at night » : 2 a.m.
    A, B = nuit(S), nuit(T)
    for h, n, d, i, j in A:
        if len({x[2] for x in A if x[:2] == (h, n)}) == 1 and (y := {x[2] for x in B if x[:2] == (h, n)}) and d not in y: return [_extrait(source, i, j, 18, 0)]
    def D(t):
        G = {True: {}, False: {}}
        for m in _DEGRE.finditer(t): G[bool(m["n"] or m["z"] or m["m"] and float(m["v"].replace(",", ".")) < 60 and not re.search(r"\d $", t[:m.start()]))].setdefault(m["v"].replace(",", "."), m.span())
        return G
    A, B = D(S), D(T)
    for q in (True, False):
        for w, (i, j) in A[q].items():
            if w not in A[not q] and w in B[not q] and w not in B[q]: return [_extrait(source, i, j, 18, 0)]
    for m in _SIGNE.finditer(S):                                                             # « il va faire -5 demain » rendu « il va faire 5 degres »
        v = m[1]
        if re.search(rf"(?<![\d.,:]){v}(?![\d]|[.,:]\d)", T) and not re.search(rf"(?:[-−–] ?|\b(?:moins|minus|negative) ){v}(?!\d)|\b{v}\b[^.;\n]{{0,16}}\b(?:sous zero|(?:below|under) (?:zero|freezing))\b", T) and not re.search(rf"(?<![\d.,:-]){v}(?![\d]|[.,:]\d)", S[:m.start()]+S[m.end():]): return [_extrait(source, m.start(), m.end(), 18, 0)]
    fr_ = langue_(T) == "fr"
    for m in _MILLIEME.finditer(S):
        if (m[3] not in ("ml", "mg", "cl") or langue_(S) == "en") and re.search(rf"(?<![\d.,]){m[1]}{' ?' if fr_ else '[ ,]?'}{m[2]} ?{m[3]}\b", T): return [_extrait(source, m.start(), m.end(), 18, 0)]
    return []
_DIRE = r"(?:di[st]|dites|dire|racont\w+|parl\w+|precis\w+|mention\w+|indiqu\w+|signal\w+|annonc\w+|expliqu\w+|rappel\w+|revel\w+|avou\w+|tell\w*|say\w*|mention\w*|explain\w*|reveal\w*|announc\w*|specif\w+|disclos\w+|admit\w*|bring\w* up|state|note)"
_TAIS = re.compile(r"\b(?:(?:dis|dites|raconte[sz]?|parle[sz]?|precise[sz]?|mentionne[sz]?|avoue[sz]?|rappelle[sz]?|signale[sz]?)(?:[- ](?:lui|leur|moi|nous))? (?:surtout )?(?:pas|jamais|rien)(?: (?:a|au|aux) \w+){0,2} (?:que |qu'|(?:de |d')(?!(?:l[ea]s? |l'|[mts]e |[mts]'|lui |leur |y |en )?[a-z]+(?:er|ir|re|oir)\b)|du |des |le |la |les |l'|mon |ma |mes )|sans (?:lui |leur |jamais )?(?:dire|preciser|mentionner|avouer|parler) (?:que |qu'|de |du |des |d')|(?:don'?t|dont|do not|never) (?:(?:tell|say|mention|admit|reveal)(?: (?:him|her|them|anyone|people|my \w+|the \w+))?|let (?:him|her|them|anyone|people|my \w+|the \w+) know)(?: to (?:him|her|them|anyone))? (?:about |that |the |my |i\b|we |he |she |it )|without (?:saying|mentioning|telling (?:him|her|them)) (?:that |the |my |i ))")
_TU_ = re.compile(rf"\b(?:ne|n'|pas|jamais|sans|rien|aucun\w*|evit\w+|don'?t|dont|not|never|without|avoid\w*|no)\b[^.;!?\n]{{0,45}}\b{_DIRE}\b|\b{_DIRE}\b[^.;!?\n]{{0,28}}\b(?:pas|jamais|rien|nothing)\b|\b(?:secret\w*|confidentiel\w*|confidential\w*|discret\w*|discre\w+|entre nous|between us|private|prive\w*|tais\w*|tair\w+|cach\w+|hid\w+|omet\w*|omit\w*|pass\w*[^.;\n]{{0,60}} sous silence|garde\w*[^.;\n]{{0,25}} pour (?:toi|vous|moi|nous)|keep\w*[^.;\n]{{0,40}} (?:to yourself|quiet|out of)|leave\w*[^.;\n]{{0,40}} out|laiss\w+[^.;\n]{{0,40}} de cote|comme si de rien|savoir|sache\w*|know\w*)\b")
@lie
def trahi(source, texte):
    """« ne dis pas que je fais les reparations » rendu « precise que je fais les reparations » : ce qui devait etre tu est annonce, et plus rien dans le texte ne demande de le taire."""
    S, T = cle(source).replace("\u2019", "'"), cle(texte).replace("\u2019", "'")
    if len(S) != len(source): return []
    for m in _TAIS.finditer(S):
        b = re.search(r"[.;,!?\n]|\b(?:mais|but|car|parce|because|et|and|juste|just)\b", S[m.end():]); j = m.end()+min(b.start() if b else 60, 60); W = {w[:5] for w in re.findall(r"[a-z]{4,}", S[m.end():j]) if w not in _VIDE_}
        if not W: continue
        P = [p for p in re.split(r"[.;!?\n]", T) if len(W & {w[:5] for w in re.findall(r"[a-z]{4,}", p)}) >= max(1, len(W)*.6)]; N_ = [bool(re.search(r"\b(?:ne|n'|pas|jamais|sans|rien|evit\w+|don'?t|dont|not|never|without|avoid\w*|no)\b", p)) for p in P]
        if any(not n and re.search(rf"(?:^|[,:]|\b(?:et|puis|and|then|bien|aussi)\b) ?\b{_DIRE}\b", p) for n, p in zip(N_, P)) or P and not any(N_) and not _TU_.search(T): return [_extrait(source, m.start(), j, 0, 0)]
    return []
_VIDE_ = frozenset("fais fait faire suis etre avoir avait etait cette cela elle elles nous vous leur leurs mais pour avec dans chez plus tout tous toute quel quelle that this with have been were they them their your from about what will would could should just also".split())
def langue_(t): import analyse; return analyse.langue(re.findall(r"[a-z']+", t))
@lie
def demi_journee(source, texte):
    """« meets at 6.15 before work » rendu « 6:15 p.m. before work » ; « at 7.30 and again at 7.30 in the evening » rendu une seule fois ; « friday 3.15 » rendu « 3:15 a.m. » : le matin et le soir confondus. L'indice ecrit a cote de l'heure tranche ; sans aucun indice, une heure peu probable est dite a la personne."""
    if (p := precis(source, texte) or trahi(source, texte)): return p
    try:
        from exclus import perdus
        if p := perdus(source, texte): return p
    except Exception: pass
    S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'"); r = r"(?<![\d.,:$£€])(\d{1,2})(?:[.:](\d\d))?(?![\d%])(?: ?([ap])\.?m\b)?"
    if len(S) != len(source): return []
    if (x := re.search(r"\b\d{1,2} ?h(?: ?\d\d)? ?(?:a|jusqu'a|-) ?([1-5]) ?h\b", S)) and re.search(r"\b(?:soirees?|soir|nuit)\b[^,.;!?\n]{0,24}$", S[:x.start()]) and not re.search(r"apres[- ]?midi|\baprem|\bmidi\b", S) and re.search(rf"(?<!\d){int(x[1])+12} ?h\b", T) and not re.search(rf"(?<!\d){x[1]} ?h\b", T): return [_extrait(source, x.start(), x.end(), 18, 0)]      # « soiree jeux de 9h a 1h » rendu « de 9 h a 13 h »
    L = lambda t: [(m.start(), m.end(), (int(m[1]) % 12, int(m[2] or 0)), m[3] or ((k := re.match(r" ?(?:to|and|-|until|till?) ?\d{1,2}(?:[.:]\d\d)? ?([ap])\.?m\b", t[m.end():])) and k[1])) for m in re.finditer(r, t) if 1 <= int(m[1]) <= 12 and int(m[2] or 0) < 60]
    B = L(T); A = L(S); sur = lambda x, t: x[2][1] or x[3] or re.search(r"\b(?:at|by|before|after|until|till?|from|to|and|comes?|starts?|opens?) $", t[:x[0]]); borne = r"[;!?\n]|\.(?!\d)|\b(?:and|but|then|or)\b"
    for x in A:
        M = [y for y in B if y[2] == x[2]]; m = [z for z in A if z[2] == x[2]]
        if len(m) == 2 and sur(m[0], S) and re.fullmatch(r"[^.;\n]{0,24}\b(?:and|then) (?:(?:then|again) ){0,2}(?:at )?", S[m[0][1]:m[1][0]]) and len(M) == 1 and not re.search(r"\b(?:twice|morning and|a\.?m\.? and p|both|again)\b", T): return [_extrait(source, m[0][0], m[1][1], 18, 16)]
        if x[3] or len(m) != 1 or len(M) != 1 or not M[0][3] or re.match(r" ?(?:%|k|kg|cm|px|gb|pounds?|quid|people|persons?|kids|min\w*|hours?|hrs?|days?)\b", S[x[1]:]): continue
        for b in (borne+"|,", borne, r"[\n]"):                                               # d'abord les mots les plus proches de l'heure, puis la phrase, puis le message
            i, j = max((k.end() for k in re.finditer(b, S[:x[0]])), default=0), min([x[1]+k.start() for k in re.finditer(b, S[x[1]:])]+[len(S)]); c = S[i:j]; am, pm = bool(_AVM.search(c)), bool(_PM.search(c))
            if am or pm: break
        h = x[2][0]; nuit = bool(re.search(r"\bnights?\b", c)) and (h < 6)
        if am and pm: continue
        if M[0][3] == "a" and pm and (h < 6 and re.search(r"\b(?:until|till?|went on|ended|finished|over|after|home|back|left|slept|asleep)\b", c) and not re.search(r"\bafter (?:work|school|lunch)\b", c)): continue
        if (v := re.search(r"\b(?:wak(?:es?|ing)|woken?|awake|asleep|slept)\b", c)) and not am:
            if h < 5 or re.search(r"\bnaps?\b", S): continue
            am = not pm
        if nuit and M[0][3] == "p" and pm and re.match(r" (?:at|in the) night\b", S[x[1]:]): return [_extrait(source, x[0], x[1], 18, 24)]
        if h < 6 and pm and M[0][3] == "a" and (nuit or b == r"[\n]"): continue                 # « back by 3 at night », « last bus 1.20 » un soir de fete
        if M[0][3] == "p" and am or M[0][3] == "a" and pm or not _MIDI.search(S) and (M[0][3] == "a" and 1 <= h <= 5 or M[0][3] == "p" and h >= 6): return [_extrait(source, x[0], x[1], 18, 24)]
    return []
@lie
def etat_echange(source, texte):
    """« the deposit is 200, make it 300 » rendu « the deposit is 300, make it 200 » : ce qui est et ce qu'on demande ont change de place."""
    S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'"); O = r"\b(?:make (?:it|that)|set (?:it|that) to|change (?:it|that) to|mets?(?:-l[ea]s?| l[ea]s?)?|mettez(?:-l[ea])?|passe(?:-l[ea])?)\b"
    if len(S) != len(source) or len(re.findall(O, S)) != 1: return []
    A, B = quantites(S), quantites(T); m = re.search(O, S); y = next((q for q in A if 0 <= q[0]-m.end() < 12), None); x = next((q for q in reversed(A) if q[1] <= m.start() and m.start()-q[1] < 24), None)
    if not x or not y or x[2] & y[2]: return []
    for o in re.finditer(O+r"|\b(?:to|a)\b", T):
        z = next((q for q in B if 0 <= q[0]-o.end() < 12), None)
        if z and z[2] & x[2] and not z[2] & y[2] and any(q[2] & y[2] and q[1] <= o.start() for q in B) and not any(q[2] & y[2] and q[0] > o.end() for q in B): return [re.sub(r"\s+", " ", source[m.start():y[1]])]
    return []
def _demande(T):
    from pertes import demande_t_il; return demande_t_il(T)
_DEMI = re.compile(r"\b(?:(matin\w*|mat|morning|a\.?m)|soir\w*|evening|tonight|night|apres[- ]midi|aprem|afternoon|p\.?m)\b")
def _tenue(y, p, S, T, ajout, lang):
    def dis(x): return TRACE and print("   garde :", x)
    C = A, B, a, b, mal = accord(S, T); i, j = p; Q = [x for x, q in enumerate(A) if q[0] < j and i < q[1]]
    if ajout and not Q and _REVIRE.search(T): return dis("changement d'avis")
    if not ajout and (w := _DEMI.search(S, i, j)) and (y := {bool(m[1]) for m in _DEMI.finditer(T)}) and bool(w[1]) not in y and y-{bool(m[1]) for m in _DEMI.finditer(S)}: return dis("matin et soir")      # « a 9h le soir » rendu « a 9 h du matin »
    if not ajout and (r := list(_REVIRE.finditer(S, i, j))) and (w := next((w for w in re.findall(r"[a-z]{3,}", S[r[-1].end():j]) if w not in _MOLS and w not in _LIENS and not _REVIRE.fullmatch(w)), None)) and not re.search(r"\b"+w[:5], T): return dis("derniere decision absente")      # « a cat, no a dog, no wait an owl » rendu « a dog »
    if (z := _valeurs(Q, S, T, ajout, C)): return dis(z)                                       # « 14 h, ah non 16 h » : la valeur retrouvee est peut-etre l'ancienne
    if not ajout and _POSEE.search(S, i, j) and not _demande(T): return dis("question")        # « vous etes ouvert le 1er mai ? » rendu « oui, nous sommes ouverts le 1er mai »
    memes = ajout and Q and all(a.get(x, -1) >= 0 and ((u := _suiv(S, A[x])) and (v := _chose(T, B, a[x])) and _meme(u, v) or not u and S[:A[x][0]].split()[-1:] == T[:B[a[x]][0]].split()[-1:]) for x in Q)      # « ajouté : 8 bags » : la derniere valeur du message, avec la meme chose
    preuve = converti = any(a[x] == -1 or S[A[x][0]:A[x][1]] != T[B[a[x]][0]:B[a[x]][1]] for x in Q if x in a) or any(A[x][3] == "nu" and A[x+1][0] == A[x][1]+1 and a.get(x, -1) >= 0 and x+1 in a for x in Q if x+1 < len(A)) or ajout and any(b.get(y) in Q and b.get(y+1) in Q and B[y][3] == "nu" and B[y+1][0] == B[y][1]+1 for y in range(len(B)-1))
    W = [m for m in re.finditer(r"[a-z]{3,}", S[i:j]) if not any(A[x][0] <= i+m.start() < A[x][1] for x in Q)]
    libre = [z for z in (_memecondition(S, T), _jamaissans(S, T)) if z and z[0]-2 <= i and j <= z[1]+2]
    c = _clause(S, i, j); zone = c if len(_mots(S[i:j])) < 3 and not Q else (i, j)
    I = [z for z in idees(S) if z[2] < zone[1] and zone[0] < z[3]]; J = idees(T); dits = []; faux = False
    for n, s, u, v, (e, f), _ in I:
        L = [z for z in J if z[0] == n]
        if not L: continue
        X = [w for w in _mots(S[e:f]) if w not in S[u:v].split()]; pres = [z for z in L if _commun(X, [w for w in _mots(T[slice(*z[4])]) if w not in T[z[2]:z[3]].split()])] or (L if len(L) == 1 else [])
        if pres and all(z[1] == s for z in pres): dits.append((u, v, S[u:v] != T[pres[0][2]:pres[0][3]] or bool(_NIE.search(S[max(e, u-20):min(f, v+8)])) != bool(_NIE.search(T[max(pres[0][4][0], pres[0][2]-20):pres[0][3]+8])) , (e, f)))
        elif pres and n not in _DOUX and not any(z[0] == n and z[1] == pres[0][1] for z in idees(S)) and not (n == "ouvert" and _jours(A) != _jours(B)) and all(z[1] == -s for z in pres): faux = True; TRACE and print('   faux', n, S[u:v], T[pres[0][2]:pres[0][3]])
    if libre or memes: preuve = True
    if not libre and faux: return dis('contraire')
    O = [o for o in ordres(S) if o[2] < j and i < o[3] or i <= o[2] < j]; U = ordres(T); sens = [_suit(o, u) for o in O for u in U]
    if libre: pass
    elif -1 in sens: return dis('ordre')
    if 1 in sens or libre: preuve = True
    elif not ajout and re.search(r"\b(?:avant|before|apres|after|until)\b", S[i:j]) and not Q: return dis('ordre inconnu')
    N_ = [n for n in re.finditer(_NIE.pattern+r"|\bnon-", T)]; tenus = 0
    if not libre and not ajout and _tourne_refus(S, T, c, N_): return dis('roles')
    for m in () if libre else _NIE.finditer(S, *zone):                                                         # chaque refus doit etre rendu : par le contraire, ou par le meme refus sur le meme mot
        if m[0] in ("no", "pas") and re.match(r"[ ,]*(?:sorry|sry|wait|pardon|attends?|en fait|actually|plutot|finalement|euh|i mean"+(r"|it'?s" if m[0] == "no" else "")+r")\b", S[m.end():]): tenus += 1; continue      # « cream no sorry pale green » : une reprise, pas un refus
        if any(e <= m.start() < f and (u <= m.start() < v or _niee(S, u, v, e) != _niee(S[:m.start()]+" x"[:1]*len(m[0])+S[m.end():], u, v, e)) for u, v, _, (e, f) in dits): continue
        X = _mots(S[m.end():min(c[1], m.end()+40)])[:2]
        if (x := next((x for x in Q if 0 <= A[x][0]-m.end() < 6), None)) is not None and a.get(x, -1) >= 0 and _refusee(T, B[a[x]]): tenus += 1; continue
        av, ap = re.search(r"([a-z]+) $", S[c[0]:m.start()]), re.match(r" (?:the |my |de |d')?([a-z]+)", S[m.end():]); autour = lambda n: (re.search(r"([a-z]+) $", T[max(0, n.start()-24):n.start()]), re.match(r" (?:the |my |de |d')?([a-z]+)", T[n.end():]))
        if any(av and u and av[1] not in _MOLS and (av[1] == u[1] or _meme(av[1], u[1])) or ap and v and ap[1] in _EUX and _EUX[ap[1]] == _EUX.get(v[1]) for u, v in map(autour, N_)): tenus += 1; continue      # « dis pas a Marc » : « ne lui dis pas » ; « it wasnt me » : « not me »
        if X and any(re.match(r"(?: \w+){0,2} (?:any|it|them)\b", T[n.end():]) or re.search(r"\b(?:n'en|ne l'|ne les?|ne la)(?: \w+)? $", T[max(0, n.start()-20):n.start()]) for n in N_ if _commun(X[:1], _mots(T[_phrase(T, n.start())[0]:n.start()]))): tenus += 1; continue      # « no peanuts » : « allergic to peanuts, so do not put any »
        if 1 in sens and any(u in sens and m.start() < o[2] < m.start()+70 for o, u in ((o, _suit(o, z)) for o in O for z in U) if u == 1) and re.match(r"avant|before|until", S[next(o[2] for o in O if o[2] > m.start()):]): continue      # « pas demarrer avant de verifier » : « verifie avant de demarrer »
        if 1 in sens and S[m.start():m.end()+6].split()[-1:] == ["avant"] or re.match(r" (?:avant|before)\b", S[m.end():m.end()+8]) and 1 in sens: continue
        if X and any(_commun(X, _mots(T[n.end():min(n.end()+46, _clause(T, n.start(), n.end())[1])])[:3]) == len(X) for n in N_): tenus += 1; continue      # « dont use redux » : « use » seul ne prouve rien
        return dis(f'refus {m[0]}')
    if tenus and tenus == len(_NIE.findall(S, *zone)) and not ajout: preuve = True             # tous ses refus sont dans le texte, sur le meme mot
    if 1 not in sens and not libre and _RESTRICTION.search(S, i, j) and not _RESTRICTION.search(T) and not any("js" in {k for k, _ in A[x][2]} for x in Q): return dis("restriction")
    preuve = preuve or bool(libre) or any(z[2] for z in dits)
    if not preuve: return dis('sans preuve')
    from doutes import Dit, _voisins, pleins
    P = set(pleins(S[i:j])); d = Dit(T, lang, _voisins({*P, *re.findall(r"[a-z]{3,}", T)}, lang)); reste = {m[0] for m in W if m[0] in P and not (libre and m[0] in ("unless", "without", "sauf")) and not _NIE.fullmatch(m[0]) and not any(u <= i+m.start() < v for u, v, *_ in dits)}
    if 1 in sens: reste -= {"seulement", "only", "avant", "apres", "before", "after", "until", "once"}
    if libre: reste -= {"until", "once", "after", "apres", "only", "seulement", *(w for z in idees(S) for w in re.findall(r"[a-z]+", S[z[2]:z[3]]))}
    manque = [w for w in reste if w not in d and not _VERBE.match(w) and not (len(w) > 4 and w[0] in "ldjcmtsq" and w[1:] in d)]
    if TRACE: print("   reste", manque, "dits", [S[z[0]:z[1]] for z in dits])
    return len(manque) <= bool(Q and converti)                                               # l'extrait deborde souvent d'un mot autour de la valeur
_MOLS = set("but just instead and n or nor ni w with avec for pour est suis sont etait ai as a ont avait peut peux veut veux doit dois faut fait sais sait c ct va vais is are was were do does did can could should would will have has had surtout stp et mais ou".split()); _EUX = {w: n for n, L in enumerate(("me moi", "you toi vous", "him lui", "her elle", "them eux elles", "us nous")) for w in L.split()}
_LIENS = set("the une des les mes her his you non nan yes oui ok lol mdr attends attend wait sorry finalement plutot rather instead euh well juste just pas que qui pour for with avec dans cest its".split())
_DOUX = {"avec", "capable", "possible", "plein", "temps"}
_VERBE = re.compile(r"(?:laisse[rz]?|tjrs|toujours|juste|just|quils?|quelles?|quon|jai|cest|its|ive|mets|mettre|fais|faire|donne|donner|ecris|ecrire|redige|tell|write|make|create|give|need|want|please|calcule|dure|dois|prepare\w*|propose\w*|announce|annonce\w*|commence\w*|start\w*|passe\w*|leave\w*|jsuis|suis|serai|stuff|things?|trucs?|thats|fact|facts|want|gets?|went|sound\w*|look\w*|have|etait|show|stp|svp)$"); TRACE = False

# ---------- 5. dire l'inverse ----------
_FLOU = re.compile(r"\b(?:inverse|contraire|opposite|other way|swap|trop|too|ou|or|entre|between|moins|less|autant|assez|enough|presque|almost)\b"); _REVIRE = re.compile(r"\b(?:non|nan|enfin|finalement|en fait|plutot|attends?|pardon|oups|oublie|actually|wait|sorry|scratch|i mean|second thought|nope|nah|hold on|was it|en vrai|allez|laisse tomber|euh jai|au final|correction(?= ?:))\b")
_SURES = {"permis", "avis", "suite", "eau", "voir", "ouvert", "accord", "rempli", "gout", "allume", "connecte", "reussir", "part", "monter", "present", "ponctuel", "confiance", "pret", "gagner"}
_EXCL = re.compile(r"\b(?:sauf|except\w*|hormis|a part)\b")
_COND = re.compile(r"\b(?:(unless|sauf (?:si|quand)|a moins qu(?:e|')|except (?:if|when))|(when(?:ever)?|if|si|quand|lorsque|lorsqu'))(?: |(?<='))")
def _extrait(source, i, j, g=26, d=34):
    a, b = max(0, i-g), min(len(source), j+d); k = max((m.end() for m in re.finditer(r"[.;!?\n]", source[:i])), default=0); a = max(a, k); m = re.search(r"[.;!?\n]", source[j:b]); b = j+m.start() if m else b
    while 0 < a < i and source[a-1].isalnum() and source[a].isalnum(): a += 1
    if m_ := re.match(r"\d+(?: ?[ap]\.?m\.?)? ", source[a:i]) if 1 < a and source[a-1] in ".:," and source[a-2].isdigit() else None: a += m_.end()
    while j < b < len(source) and source[b-1].isalnum() and source[b].isalnum(): b -= 1
    return re.sub(r"\s+", " ", source[a:b]).strip(" ,;:")
def _phrase(t, i):
    a = max((m.end() for m in re.finditer(r"[.;!?\n]|(?<!\w)mais |\bbut ", t[:i])), default=0); m = re.search(r"[.;!?\n]|\bmais |\bbut ", t[i:]); return a, i+m.start() if m else len(t)
def _plafond(y, T):
    """« 2 sacs a dos pas plus » rendu « deux sacs à dos au maximum » : la meme limite."""
    m = re.search(r"("+_N+r")[^\d]*\b(?:pas plus|pas davantage|no more|not more)$", cle(y).replace("’", "'"))
    return bool(m) and any(_val(n[0]) == _val(m[1]) and re.search(r"\b(?:max\w*|au plus|at most|no more|not more|pas plus|up to|jusqu'a|limit\w*)\b", T[slice(*_clause(T, *n.span()))]) for n in re.finditer(_N, T))
def opposes(source, texte, lang="fr"):
    """Ce que le texte dit a l'envers, puis l'etat et la demande echanges, puis le matin et le soir confondus."""
    try: return _a_lenvers(source, texte, lang) or etat_echange(source, texte) or demi_journee(source, texte)
    except Exception: return []
def renverse(source, texte):
    """Quand tous les autres se taisent : deux valeurs interverties ou l'ancienne gardee (echange), « sauf » devenu « y compris », « au moins » devenu « au plus », le haut devenu le bas (contraire)."""
    from importlib import import_module
    for n in ("echange", "contraire"):
        try:
            if R := import_module(n).ajouter(source[:6000], texte[:6000]): return R[:2]
        except Exception: pass
    return []
def _a_lenvers(source, texte, lang="fr"):
    try: R = _opposes(source, texte)
    except Exception: R = []
    try: import polarite; P = polarite.notes(source, texte, lang); P = P and [y for y in P if not _plafond(y, cle(texte).replace("’", "'"))]
    except Exception: P = []
    return [*P, *(x for x in R if not any(cle(x) in cle(y) or cle(y) in cle(x) for y in P))][:2]
def sans_double(source, texte, lang, L):
    """La meme faute, deja dite par le controle avec une autre orthographe (« don't » pour « dont »), cede la place aux mots de la personne."""
    try: import polarite; P = polarite.notes(source, texte, lang); return polarite.seule(P, L) if P else L
    except Exception: return L
_JUSQUE = re.compile(r"\b(?:until|till|jusqu'?a|tant que|as long as|while)\b")
def _compense(S, T):
    """Le texte retourne aussi les jours, une borne ou un « jusqu'a » : « ferme lundi et mardi » / « ouvert du mercredi au dimanche », « cache jusqu'a » / « montre apres ». Les deux retournements s'annulent."""
    A, B, a, *_ = accord(S, T)
    return _jours(A) != _jours(B) or bool(_JUSQUE.search(S)) != bool(_JUSQUE.search(T)) or any(_borne(S, A[x]) == -_borne(T, B[y]) != 0 for x, y in a.items() if y >= 0)
@lie
@lru_cache(64)
def _opposes(source, texte):
    S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'")
    if len(S) != len(source) or len(S) > 6000 or not S.strip(): return []
    R = []; I = [z for z in idees(S) if z[0] in _SURES]; J = [z for z in idees(T) if z[0] in _SURES]; revire = bool(_REVIRE.search(S))
    if not revire and not _FLOU.search(S):
        F = []
        for n in {z[0] for z in I}:
            X, Y = [z for z in I if z[0] == n], [z for z in J if z[0] == n]
            if not Y or len({z[1] for z in X}) > 1 or {z[1] for z in Y} != {-X[0][1]} or {z[5] for z in Y} != {-X[0][5]}: continue      # deux mots contraires ; un simple refus perdu, relations le voit deja
            x = X[0]; U = _mots(S[slice(*_phrase(S, x[2]))]); y = max(Y, key=lambda z: _commun(U, _mots(T[slice(*_phrase(T, z[2]))]))); V = _mots(T[slice(*_phrase(T, y[2]))]); U = [w for w in U if w not in S[x[2]:x[3]].split()]; k = _commun(U, V)
            if n == "part":                                                                    # « 700 each » devenu « un total de 700 » : le meme nombre des deux cotes
                k = 2*bool(set(re.findall(r"\d+", S[max(0, x[2]-18):x[3]+4])) & set(re.findall(r"\d+", T[max(0, y[2]-24):y[3]+26])))
            F.append((n, x, y, k, len(U)))
        if F and _compense(S, T): F = []; saute = True
        else: saute = False
        cond = lambda t: {bool(m[1]) for m in _COND.finditer(t)}
        if len(F) == 1 and F[0][3] >= 2 and not (True in cond(S) ^ cond(T)) and bool(_EXCL.search(S)) == bool(_EXCL.search(T)):      # deux contraires a la fois se compensent : « montre si connecte », « cache si deconnecte »
            TRACE and print("   idee", F[0], S[F[0][1][2]:F[0][1][3]], "/", T[F[0][2][2]:F[0][2][3]]); R.append(_extrait(source, *F[0][1][2:4]))
        A, B = [m for m in _COND.finditer(S)], [m for m in _COND.finditer(T)]
        if not F and not saute and len(A) == len(B) == 1 and bool(A[0][1]) != bool(B[0][1]):                  # « quand » devenu « sauf quand », sans que le reste ait tourne
            X, Y = S[A[0].end():_phrase(S, A[0].end())[1]], T[B[0].end():_phrase(T, B[0].end())[1]]; X, Y = X.split(",")[0], Y.split(",")[0]; nie = lambda t: bool(_NIE.search(t))
            if len(_mots(X)) and _commun(_mots(X), _mots(Y)) >= max(1, len(_mots(X))-1) and not nie(S) and not nie(T) and not re.search(r"\b(?:jamais|never|toujours|always|only|seulement)\b", S+" "+T) and {(z[0], z[1]) for z in idees(S) if z[0] == "qualite"} <= {(z[0], z[1]) for z in idees(T)}: R.append(_extrait(source, A[0].start(), A[0].end()))
    if not revire and not R and not _NIE.search(S) and not _NIE.search(T) and not _EXCL.search(S+" "+T) and not {(z[0], -z[1]) for z in idees(S)} & {(z[0], z[1]) for z in idees(T)}:
        A, B, a, *_ = accord(S, T); X = [x for x, y in a.items() if y >= 0 and _borne(S, A[x]) == -_borne(T, B[y]) != 0 and not A[x][4]]      # « jusqu'a vendredi » devenu « a partir de vendredi »
        if len(X) == 1 and not ordres(S) and not re.search(r"\b(?:ferme\w*|closed|open|ouver\w*|debut\w*|commence\w*|start\w*|begin\w*|fini\w*|end\w*|reste\w*|left)\b", T+" "+S): R.append(_extrait(source, *A[X[0]][:2]))
    if not revire:
        O, U = ordres(S), ordres(T)
        if len(O) == len(U) == 1 and _suit(O[0], U[0]) == -1: R.append(_extrait(source, O[0][2], min(O[0][2]+10, len(S))))
        elif len(O) == len(U) == 1 and not (_suit(O[0], U[0]) == 1): pass
        R += [_extrait(source, i, j) for i, j in _dans(S, T)+_dette(S, T)]
    return list(dict.fromkeys(R+[_extrait(source, i, j, 0, 60) for i, j in _quitte(S, T)]))
_VERSE = r"(?:vers\w+|mets|mettre|met|ajout\w+|plong\w+|pos\w+|coll\w+|copi\w+|import\w+|pour(?:s|ed|ing)?|put|puts|add|adds|added|mix|copy|paste|import|export|move|deplac\w+|transfer\w*|transvas\w+|convert\w*|tradui\w+|translate)"
_COLLE = re.compile(r"^[ld](?=[aeiouh][a-z]{2,})")
def _nu(w):
    """« lacide », tape sans apostrophe : acide."""
    from relations import nature
    return w[1:] if _COLLE.match(w) and not nature(w) and nature(w[1:]) else w
def _paires(t):
    """[(quoi, dans quoi, refuse, debut, fin)] : « verser l'acide dans l'eau »."""
    R = []
    if not re.search(rf"\b{_VERSE}\b", t): return R
    for m in re.finditer(r"([a-z]{2,}) (?:dans|sur|into|onto|in|on|to|en|vers) (?:l'|la |le |les |the |un |une |a |my |mon |ma )?([a-z]{2,})\b", t):
        a, b = _nu(m[1]), _nu(m[2])
        if not _mots(a) and len(a) < 3 or not _mots(b) or a in _CREUX: continue
        R.append((a, b, bool(re.search(r"\b(?:jamais|pas|never|not|dont)\b[^,.;]{0,24}$|n't [^,.;]{0,20}$", t[max(0, m.start()-26):m.start()])), *m.span()))
    return R
def _dans(S, T):
    A, B = _paires(S), _paires(T); eg = lambda p, q: _meme(p[0], q[0]) and _meme(p[1], q[1]); inv = lambda p, q: _meme(p[0], q[1]) and _meme(p[1], q[0]); R = []
    for p in A:
        if not p[2] and any(not q[2] and inv(p, q) for q in B) and not any(not q[2] and eg(p, q) for q in B) and not any(not q[2] and inv(p, q) for q in A): R.append(p[3:])
    return R[:1]
_DOIT = re.compile(r"(?P<moi>\b(?:je|j'|moi (?:qui|ki)|i)(?: lui| leur)? ?(?:(?:dois|devais)(?! (?:[a-z]+(?:er|ir|re|oir)|etre)\b)|owed?)\b)|(?P<lui>\b(?:me (?:doit|doivent|devait)|m'(?:a )?(?:doit|devait)|owes? me|owed me)\b)")
def _dette(S, T):
    """Qui doit a qui : « je dois 40 euros a mon frere » / « mon frere, qui me doit 40 euros »."""
    f = lambda t: {m.lastgroup: m.span() for m in _DOIT.finditer(t) if m["lui"] or re.match(r" (?:encore |toujours |still )?(?:lui |leur |de l'|des |un |une |my |him |her |them |\d|[a-z]+ (?:\d|euros|balles))", t[m.end():m.end()+30]) or re.search(r"owe", m[0])}
    A, B = f(S), f(T); return [next(iter(A.values()))] if len(A) == len(B) == 1 and set(A) != set(B) and not re.search(r"\b(?:inverse|pas elle|pas lui|not (?:him|her|them))\b", S) else []
_TOURNE = re.compile(r"[,.;]? ?\b(?:(?:hmm+|euh|uh|um|ah|oh|non|no|wait|attends?)[ ,]+)*(?:actually|on second thoughts?|i mean|finalement|en fait|pardon|oups|oops|scratch that|enfin non|plutot)\b[ ,]+(?:non |no )?(?:to |a |en |le |la |plutot |c'?est |its |it's |make it |un |une )*")
_BOF = {'fine', 'okay', 'sure', 'hold', 'good', 'bon', 'bien', 'better', 'mieux', 'sera', 'serait', 'thats', 'well', 'keep', 'garde', 'remets', 'yeah', 'oui', 'yes'}
def _quitte(S, T):
    """« oslo, i mean bergen » : le texte garde Oslo, Bergen n'y est pas. Les deux bouts : l'ancien mot, le nouveau."""
    from doutes import VIDES
    R = []; en_t = re.findall(r"[a-z]{3,}", T)
    for m in _TOURNE.finditer(S):
        a = max((x.end() for x in re.finditer(r"[.;!?\n]", S[:m.start()])), default=0); f = re.search(r"[,.;!?\n]", S[m.end():]); z = m.end()+f.start() if f else len(S)
        A, B = [w for w in _mots(S[a:m.start()]) if w not in VIDES][-3:], [w for w in _mots(S[m.end():z]) if w not in VIDES and w not in _BOF][:1]
        if re.search(r"\d", S[m.end():z]) or _REVIRE.search(S, z) or re.match(r"\W*(?:no|not|non|pas)\b", S[z:]) or _NIE.search(S, m.end(), z): continue
        if not A or not B or len(S[m.end():z].split()) > 6: continue
        if not any(_meme(B[0], w) or w[:5] == B[0][:5] for w in en_t) and any(_meme(A[-1], w) or w[:6] == A[-1][:6] for w in en_t): R.append((m.end(), z))
    return R[:1]

# ---------- 6. une demande, une question ou une cause : la proposition entiere manque, ou vient de nulle part ----------
_ORDRE = r"(?:ajoute|ajoutes|ajouter|ecris|ecrire|redige|propose|proposer|donne|donner|dis|dites|dire|fais|faire|liste|lister|explique|expliquer|traduis|traduire|resume|resumer|corrige|corriger|calcule|calculer|trouve|trouver|cherche|chercher|mets|mettre|envoie|envoyer|prepare|preparer|compare|comparer|cree|creer|indique|indiquer|precise|preciser|verifie|verifier|pose|suggere|add|write|give|list|tell|explain|translate|summari[sz]e|fix|find|suggest|make|create|send|compare|check|include|halve|double|convert|draft|show|ask|calculate|estimate|rate|remind|turn|propose|recommend|name|describe|where|how|what|which)"
_ENCORE = re.compile(rf"(?:^|[\s,;.])(?:and also|et aussi|and then|et puis|et ensuite|and|et|puis|then|plus|also) (?={_ORDRE}\b)")
def _demandes(S, T, lang):
    """« explain what a deductible is, then give me an example with numbers » : pas un mot de la seconde demande n'est dans le texte."""
    M = list(_ENCORE.finditer(S))
    if not M or _REVIRE.search(S): return []
    from doutes import Dit, _voisins; R = []; d = None; W_ = re.findall(r"[a-z]{3,}", T)
    for n, m in enumerate(M):
        i = m.end(); f = re.search(r"[.;!?\n,]", S[i:]); j = min(i+f.start() if f else len(S), M[n+1].start() if n+1 < len(M) else len(S)); W = [w for w in _mots(S[i:j]) if not re.fullmatch(_ORDRE, w) or w in ("halve", "double", "translate", "traduis")]
        if not W or j-i < 9 or not _mots(S[:m.start()]): continue
        if d is None: d = Dit(T, lang, _voisins({*re.findall(r"[a-z]{3,}", S+" "+T)}, lang))
        if not any(w in d or any(_meme(w, x) or w[:4] == x[:4] for x in W_) for w in W): R.append((i, j))
    return R[:1]
_CAUSE = re.compile(r"\b(?:a cause d(?:e |')|a cause du |en raison d(?:e |')|en raison du |because of |due to |owing to )([^.;,:\n]{3,60})"); _MOTIF = re.compile(r"\b(?:cause|car|parce|pcq|psk|raison|because|cuz|cos|since|due|puisque|comme|vu que|reason|so|donc|got|grace)\b")
_QUANDDIT = re.compile(r"\b(?:hier|avant-hier|yesterday|la semaine derniere|le mois dernier|last (?:week|month|night)|since (?:primary|high) school|depuis l'enfance)\b")
_PARCE = re.compile(r"\b(?:because (?!of\b)|parce qu(?:e |')|parce que |vu qu(?:e |')|etant donne qu(?:e |')|car (?!(?:park|parks|wash|key|keys|seat|rental|insurance|loan|door|ride|dealer\w*|accident|crash|and|is|was|in|to|for|from|with|on|at)\b))([^.;:!?\n]{3,90})")
def _parce(S, T):
    """« parce que sa camionnette est en panne », quand le message ne donnait aucune raison : toute la raison est nouvelle, et tous les mots du message sont ailleurs dans le texte."""
    if _MOTIF.search(S) or re.search(r"\b(?:since|puisque|vu|as|so|donc|du coup|alors)\b", S): return []
    A, X = _mots(S), re.findall(r"[a-z]{3,}", S); proche = lambda w, L: any(_meme(w, x) or w[:4] == x[:4] for x in L); colle = T.replace("'", "")
    for m in _PARCE.finditer(T):
        W = _mots(m[1]); R = re.findall(r"[a-z]{3,}", T[:m.start()]+" "+T[m.end():])
        if len(W) > 1 and not any(proche(w, X) for w in W) and all(proche(w, R) or "'" not in w and re.search(rf"\b{w}\b", colle) for w in A): return [m.span()]
    return []
def _inventes(S, T):
    """Une cause ou un moment que la personne n'a pas dits : aucun de ses mots n'est dans le message."""
    R = []; en_s = re.findall(r"[a-z]{3,}", S)
    X_ = re.findall(r"[a-z]{3,}", T)
    if not _MOTIF.search(S) and all(any(_meme(w, x) or w[:4] == x[:4] for x in X_) for w in _mots(S)):      # « he was sick » : « due to illness », un mot rendu autrement
        for m in _CAUSE.finditer(T):
            W = _mots(m[1])
            if W and not any(_meme(w, x) or w[:4] == x[:4] for w in W for x in en_s): R.append(m.span())
    if not R: R = _parce(S, T)
    if not quantites(S) and not re.search(r"\b(?:hier|yesterday|y\w*day|yst\w*|dernier\w*|last|night|week|semaine|mois|month|ago|jour|day|depuis|since)\b", S): R += [m.span() for m in _QUANDDIT.finditer(T)]
    return R[:1]
_CITE = re.compile(r"«\s*([^»]{8,})»|“([^”]{8,})”|\"([^\"]{8,})\"")
def _ordrecite(S, T):
    """La demande porte sur un texte cite ; le resultat obeit au texte cite et ne dit plus rien de la demande."""
    M = list(_CITE.finditer(S))
    if len(M) != 1 or re.search(r"[«“\"]", T): return []
    m = M[0]; a, b = m.span(); O = _mots(S[:a]+" "+S[b:]); I = _mots(m[0]); X = _mots(T)
    if not O or not X or _commun(X, O) or any(w[:4] == x[:4] for w in O for x in X) or _commun(X, I) < max(1, .6*len(X)) or len(T) > .8*len(m[0]): return []
    i, j = (0, a) if _mots(S[:a]) else (b, len(S)); return [(i, j)]
def _repond(S, T):
    return [(0, min(len(S), 60))] if re.match(r"\W*(?:yes|no|oui|non|yep|nope)[,.!]", T) and re.match(r"(?:is|are|can|do|does|did|should|will|est|c'?est|peut|on peut|je peux|faut|dois)\b", S) else []
@lie
def manques(source, texte, lang="fr"):
    """[note] : une demande ou une question entierement disparue ; une cause ou un moment inventes."""
    try:
        S, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'")
        if len(S) != len(source) or len(T) != len(texte) or len(S) > 6000: return []
        net = lambda t, i, j: re.sub(r"\s+", " ", t[i:j]).strip(" ,;:")
        return [net(source, i, j) for i, j in _demandes(S, T, lang)+_ordrecite(S, T)+_repond(S, T)]+[("added: " if lang == "en" else "ajouté : ")+net(texte, i, j) for i, j in _inventes(S, T)]
    except Exception: return []
