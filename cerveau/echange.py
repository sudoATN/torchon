"""Valeurs echangees, ou ancienne valeur gardee apres une correction. ajouter(message, texte) -> [extrait du message]"""
import re, unicodedata, functools
E = lambda s: frozenset(s.split()); JETON = re.compile(r"(\d{1,2}) ?[hH:] ?([0-5]\d)(?![\d\w])|(\d{1,3}(?:[ \u00a0\u202f,.]\d{3})+|\d{1,9}(?:[.,]\d{1,2})?)(?:(?:h|H|th|st|nd|rd|er|e|am|pm|k|€|\$|%)(?!\w))?(?![\d\w])|([^\W\d_]+)|([,.;:!?\n()])|\w+")
V = dict(zip("zero deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize vingt trente quarante cinquante soixante cent cents mille vingts".split(), [0, *range(2, 17), 20, 30, 40, 50, 60, 100, 100, 1000, 20])); V.update(zip("two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fourty fifty sixty seventy eighty ninety hundred thousand midi noon".split(), [*range(2, 21), 30, 40, 40, 50, 60, 70, 80, 90, 100, 1000, 12, 12])); JOURS = {m: "j%d" % (i % 7) for i, m in enumerate("lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday".split())}; JOURS.update(zip("mon tue tues wed thu thur thurs fri".split(), "j0 j1 j1 j2 j3 j3 j3 j4".split())); MOIS = {m: "m%d" % (i % 12) for i, m in enumerate("janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre january february march april may june july august september october november december".split())}
VIDE = E("a an the le la les l un une de des du d en au aux et ou and or on at to in of for from pour par sur sous dans avec with by is it its c ce est ca cest that than par per que qu j i ai my mon ma mes h heure heures am pm o clock oclock cause because car pcq parce as si if but mais donc so puis then not pas non no max maxi maximum minimum mini plus more moins less environ about around each chacun chaque"); FORTS = E("wait scratch sorry pardon oups oops oop plutot rather actually enfin finalement correction desole"); PAS = E("pas not"); DEMI = re.compile(r"(?i)\b(?:half|quarter|quart|demie?|trente|thirty)\b")
LIEN = VIDE - E("et ou and or not pas but mais plus more moins less than par per each chaque si if") | FORTS | E("euh ah oh hmm uh um make mean fait veux dire dis je")
@functools.lru_cache(4096)
def mot(m): return "".join(c for c in unicodedata.normalize("NFD", m.lower()) if not unicodedata.combining(c))
def lire(t):  # [(genre, valeur, debut, fin)] ; genre n nombre, j jour, m mois, w mot, p ponctuation.
    r = []; d = ""                                                                          # d : le mot d'avant
    for x in JETON.finditer(t):
        a, b = x.span(); h, mn, n, w, p = x.groups()
        if h or n or p: d = ""
        if h: r.append(("n", h.lstrip("0") + (":" + mn if mn != "00" else "") or "0", a, b)); continue
        if n: n = re.sub(r"[ \u00a0\u202f,.](?=\d{3}(?!\d))", "", n).replace(",", "."); f = float(n) * (1000 if x[0][-1] == "k" else 1); r.append(("n", "%g" % f if f < 1e5 else str(f), a, b)); continue
        if p: r.append(("p", p, a, b)); continue
        m = mot(w or x[0]); v = V.get(m); av, d = d, m
        if m == "mon" and (s := re.match(r" ([^\W\d_]{3,})", t[b:])) and mot(s[1]) not in VIDE or m == "neuf" and av in ("un", "une", "des", "du", "le", "la", "les", "en", "de", "tout", "toute", "presque", "comme", "quasi"): r.append(("w", m, a, b)); continue      # « mardi, desole mon bus est en panne » : pas lundi (« Mon ») ; « un neuf et un occasion » : pas 9
        if v is not None:
            u = r[-1] if r and r[-1][0] == "n" and t[r[-1][3]:a].strip() in ("", "-") and ":" not in r[-1][1] else None; o = float(u[1]) if u else 0; k = None
            if o and v in (100, 1000) and o < v or o == 4 and m.startswith("vingt"): k = o * v
            elif o and not t[u[2]].isdigit() and (o % 100 in (20, 30, 40, 50, 60, 70, 80, 90) and 0 < v < 17 or o % 100 == 0 and 0 < v < 100): k = o + v
            r[len(r) - bool(k):] = [("n", "%g" % (k or v), u[2] if k else a, b)]
        else: s = m[:-1] if m[-1] == "s" and m[:-1] in JOURS else m; r.append(("j", JOURS[s], a, b) if s in JOURS else ("m", MOIS[m], a, b) if m in MOIS and m not in ("may", "march") else ("w", m, a, b))
    return r
def paires(L):
    d = {}
    for (g, v, _, _), (g2, w, _, _) in zip(L, L[1:]):
        if g == "n" and g2 == "w" and len(w) > 2 and w not in VIDE: d.setdefault(w.rstrip("s")[:6], set()).add(v)
    return {w: next(iter(s)) for w, s in d.items() if len(s) == 1}
def opposes(L):  # (A, B, debut, fin) pour chaque « A, pas B » entre deux valeurs du meme genre.
    for i, (g, v, a, _) in enumerate(L):
        if g not in "nj" or any(x[1] in ("pas", "not", "ni", "nor", "no", "sauf", "except") for x in L[max(0, i - 4):i]): continue
        q = i + 1; vu = False
        while q < len(L) and q < i + 6 and (L[q][1] in PAS or L[q][1] == "," or L[q][0] == "w" and L[q][1] in VIDE): vu |= L[q][1] in PAS; q += 1
        if vu and q < len(L) and L[q][0] == g and L[q][1] != v: yield v, L[q][1], a, L[q][3]
def ajouter(message, texte):
    M = lire(message); r = []; dit = [x[1] for x in M if x[0] in "njm"]; T = lire(texte) if len(set(dit)) > 1 else []; ecrit = {x[1] for x in T if x[0] in "njm"}; large = ecrit | {x.split(":")[0] for x in ecrit}
    def noter(a, b):
        e = " ".join(message[a:b].split())
        if 4 <= len(e) <= 70 and e not in r: r.append(e)
    for i, (g, v, a, b) in enumerate(M):  # A, non B : B est perdu et A est reste
        if g not in "njm" or v not in ecrit or dit.count(v) != 1: continue
        q = i + 1; saut = 0
        while q < len(M) and saut < 3 and M[q][0] in "wm" and M[q][1] not in FORTS and M[q][1] not in ("no", "non", "euh", "ah", "oh", "i", "en", "je"): q += 1; saut += 1
        while q < len(M) and q < i + saut + 10 and (M[q][0] == "w" and M[q][1] in LIEN or M[q][1] in (",", ".", "?")): q += 1
        if q >= len(M) or M[q][0] != g: continue
        s = [x[1] for x in M[i + 1 + saut:q]]; B = M[q][1]; fort = any(x in FORTS for x in s) or "i mean" in " ".join(s); nu = len(s) > 1 and s[0] == "," and s[1] in ("non", "no")
        if not (fort or nu or "ah non" in " ".join(s) or "euh non" in " ".join(s)) or "plutot que" in " ".join(s) or B == v or dit.count(B) != 1 or B in large: continue
        if g == "n":
            h = re.split("[:.]", B); h2 = {":".join([str(int(float(h[0])) + k)] + h[1:]) for k in (12, -12)}; suite, unite = (M[k + 1] if k + 1 < len(M) else ("p", "") for k in (q, i))
            if len(h) > 1 and (h[0] in large and v.split(":")[0] != h[0] or DEMI.search(texte)) or h2 & ecrit or suite[0] == "w" and suite[1] not in VIDE and unite[1][:3] != suite[1][:3]: continue
        noter(a, M[q][3])
    P, Q = paires(M), paires(T); C = [w for w in P if w in Q and P[w] != Q[w]][:12]
    D = {(w, P[w]) for w in C for z in C if P[w] == Q[z] and P[z] == Q[w]}  # 3 x et 5 y devenus 5 x et 3 y
    for x, y in zip(M, M[1:]):
        if x[0] == "n" and (y[1].rstrip("s")[:6], x[1]) in D: noter(x[2], y[3])
    O = {x[:2] for x in opposes(T)}  # A pas B devenu B pas A
    for x, y, a, b in opposes(M):
        if (y, x) in O and (x, y) not in O: noter(a, b)
    return r[:3]
