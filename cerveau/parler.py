"""Ce que Torchon sait du parler d'aujourd'hui : argot, tournures, noms techniques, francais mele d'anglais. Listes dans savoir/parler/ ; rien n'est lu avant d'en avoir besoin.
corriger(t)  : dictee, remet les noms que le moteur a ecrits de travers (« mèche » -> « mesh » si l'on parle de Blender).
aider(t)     : l'aide-memoire donne a l'IA, seulement pour les mots presents dans le message.
bonne_casse(s) : « typescript » -> « TypeScript » dans le texte final."""
import vite, re, sqlite3, unicodedata
from ligature import lie
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path
from abri import a_l_abri
R = Path(__file__).resolve().parent.parent; D = R/"savoir"/"parler"; DICO = R/"dictionnaire"
@lru_cache(None)
def pli(c): return unicodedata.normalize("NFD", c)[0]
def cle1(x): return "".join(map(pli, x.replace("’", "'"))).lower()      # meme longueur ; chaque lettre n'est defaite qu'une fois
def lignes(n):
    """Un fichier et ses rallonges : argot_fr.tsv, puis argot_fr+jeux.tsv..."""
    return [l.split("\t") for f in [D/n]+sorted(D.glob(n[:-4]+"+*.tsv")) if f.exists() for l in f.read_text(encoding="utf8").splitlines() if "\t" in l]
MOT = re.compile(r"[a-z0-9]+(?:[.+#'-][a-z0-9]+)*[+#]*")
aplat = lambda x: re.sub(r"[^a-z0-9+#]+", " ", cle1(x)).strip()
@lru_cache(None)
def base(l): return sqlite3.connect((DICO/(l+'.db')).as_uri()+"?mode=ro", uri=True, check_same_thread=False) if (DICO/(l+".db")).exists() else None
@lru_cache(20000)
def connu(m, l):
    b = base(l); return bool(b and b.execute("select 1 from m where cle=? limit 1", (m,)).fetchone())
@lru_cache(None)
def noms():
    """nom aplati -> nom exact ; suites entendues -> nom exact."""
    N, E = {}, {}
    for x in lignes("noms_code.tsv")+lignes("noms_creation.tsv")+lignes("noms_vie.tsv"):
        n = x[0].strip(); N.setdefault(aplat(n), n)
        for e in (x[2].split("|") if len(x) > 2 else []):
            e = aplat(e)
            if e and len(e) > 3: E.setdefault(e, n)
    return N, {e: n for e, n in E.items() if e not in N}
@lru_cache(None)
def domaines(): return {x[0]: set(aplat(m) for m in x[1].split("|")) for x in lignes("domaines.tsv")}
@lru_cache(None)
def ambigus():
    L = [(re.compile(r"(?<![\w'-])"+"[ '.,-]{1,2}".join(map(re.escape, x[0].split()))+r"(?![\w'-])"), x[1], set(x[2].split(","))) for x in lignes("entendus.tsv") if len(x) == 3]      # appris en ecoutant 620 mots (outils_test/apprendre.py)
    for x in lignes("ambigus.tsv"):
        if len(x) >= 3:
            try: L.append((vite.motif(r"(?<![\w'-])(?:"+x[0]+r")(?![\w'-])"), x[1], set(x[2].replace(" ", "").split(","))))
            except re.error: pass
    return L
@lru_cache(None)
def domaines_vie(): return {x[0]: re.compile(r"(?<![\w-])(?:"+"|".join(map(re.escape, x[1].split("|")))+r")(?![\w-])") for x in lignes("domaines_vie.tsv")}
def sujets_vie(k): return {d for d, r in domaines_vie().items() if r.search(k)}      # la vie de tous les jours : ces sujets n'ouvrent que leurs propres regles
def parle_de(t): return sujets(t).keys()|sujets_vie(cle1(t))
@lru_cache(None)
def domaines_mots(): return {d: ({m for m in M if " " not in m}, [f" {m} " for m in M if " " in m]) for d, M in domaines().items()}
@lru_cache(64)
def sujets(t):
    """Les domaines dont la phrase contient deja des mots surs, avec leur nombre."""
    k = " "+aplat(t)+" "; W = set(k.split()); return {d: n for d, (U, L) in domaines_mots().items() if (n := len(U & W)+sum(m in k for m in L))}
def son(m):
    """Une cle de son grossiere, commune au francais et a l'anglais dit par un Francais."""
    m = cle1(m)
    for a, b in ((r"[^a-z]", ""), (r"^kn", "n"), (r"ph", "f"), (r"tch|ch|sh|sch", "S"), (r"dj|j|g(?=[eiy])", "J"), (r"th", "t"), (r"ck|qu|q|c(?![eiy])", "k"), (r"c", "s"), (r"x", "ks"), (r"w", "v"), (r"eau|au", "o"), (r"oo|ou", "u"), (r"ee|ea|ie|y", "i"), (r"ai|ei|ey", "e"), (r"eu|er$|eur$", "e"), (r"h", ""), (r"z", "s"), (r"(.)\1+", r"\1"), (r"e+$", ""), (r"(?<=[a-zSJ]{3})[std]$", "")): m = re.sub(a, b, m)
    return m
@lru_cache(None)
def sons():
    S = {}; V = de_la_vie()      # les marques et les mots de la vie n'attirent pas les mots inconnus : trop de noms propres leur ressemblent
    for k, n in list(noms()[0].items())+list(noms()[1].items()):
        if n not in V and " " not in k and len(k) > 4 and len(son(k)) > 3: S.setdefault(son(k), set()).add(n)
    return {k: next(iter(v)) for k, v in S.items() if len(v) == 1}
OREILLE = [(re.compile(a), b) for a, b in ((r"tch|sch|ch|sh", "S"), (r"[ts]ions?$|cheune?$", "Sen"), (r"dj|j|g(?=[eiy])", "J"), (r"gu(?=[eiy])", "g"), (r"ph", "f"), (r"th", "t"), (r"ck|qu|q|c(?![eiy])", "k"), (r"c", "s"), (r"x", "ks"), (r"aoune?$|own$|aune$", "on"), (r"aou", "u"), (r"ou(?=[aei])|w", "v"), (r"eau|au|ow", "o"), (r"oo|ou", "u"), (r"fy$|aille$", lambda m: "fe" if m[0][0] == "f" else "e"), (r"ee|ea|ie|y", "i"), (r"ai|ei|igh", "e"), (r"(?<=[bdfgkpt])le$", "el"), (r"[ia](?=[bdfgklmnpstvz]e$)", "e"), (r"eu|oe", "e"), (r"h", ""), (r"z", "s"), (r"(.)\1+", r"\1"), (r"e+$", ""))]
@lru_cache(20000)
def oreille(w):
    """La cle de son d'un mot, plus large que son() : « laine », « laïne » et « line » se valent, « daune » et « down » aussi. Ne sert que s'il y a un mot qui n'existe pas."""
    for a, b in OREILLE: w = a.sub(b, w)
    return w
def suite(M): return re.sub(r"(.)\1+", r"\1", "".join(map(oreille, M)))
@lru_cache(None)
def suites():
    K = {}
    for k, n in list(noms()[0].items())+list(noms()[1].items()):
        if len(k) > 4 and len(x := suite(k.split())) > 4: K.setdefault(x, {}).setdefault(aplat(n), (n, k.replace(" ", "")))
    return {x: list(v.values()) for x, v in K.items() if len({k[:4] for k in v}) == 1}      # « logarithme » et « logarithm » : la meme famille, le plus proche a l'oeil gagne
PETITS = set("the a an of to in on my is le la les un une de du des mon ma mes et en au".split())      # « the earlist » n'est pas « tier list » : avec un petit mot au bord, il faut que ce soit presque la meme ecriture
def a_l_oreille(t):
    """« dead laïne », « docto libe » : un a quatre mots, dont un que personne n'ecrit, et qui ensemble sonnent exactement comme un nom connu."""
    k = cle1(t); X = {a for a, b in etrangers(t, k)} if len(k) == len(t) else ()
    if not X or len(X) > 12 and len(X)*4 > len(k.split()): return t
    M = [(m.start(), m.end()) for m in re.finditer(r"[^\W_]+", k)]; R_ = []; i = 0
    while i < len(M):
        for n in range(min(4, len(M)-i), 0, -1):
            L = M[i:i+n]
            if not any(a in X for a, b in L) or n == 1 and participe(t[L[0][0]:L[0][1]]) or any(t[L[j][1]:L[j+1][0]] not in (" ", "-") for j in range(n-1)): continue
            w = "".join(k[a:b] for a, b in L); r, v = max(((SequenceMatcher(None, w, v[1]).ratio(), v) for v in suites().get(suite([k[a:b] for a, b in L]), ())), default=(0, None))
            if r > (.9 if n > 1 and {k[L[0][0]:L[0][1]], k[L[-1][0]:L[-1][1]]} & PETITS else .6) and not fige(t, L[0][0], L[-1][1]) and not (n == 1 and (len(suite([w])) < 6 or any(connu(re.sub(r"(.)\1+", r"\1", w), z) for z in ("fr", "en")))): R_.append((L[0][0], L[-1][1], v[0])); i += n; break
        else: i += 1
    for a, b, v in reversed(R_): t = t[:a]+dans_langue(v, k)+t[b:]
    return t
@lru_cache(None)
def vrais(): return {(x[0], x[2]): set(x[1].split(",")) for x in lignes("vrais.tsv") if len(x) > 2}      # « in painting », « play right » : une vraie phrase. Le nom n'est remis que si le sujet est la
@lru_cache(None)
def parle_neuf(): return {m for K in (argot("fr"), argot("en"), noms()[0]) for k in K for m in k.split()}
@lru_cache(20000)
def familier(w):
    """Un mot que quelqu'un ecrit vraiment : dictionnaire, argot, nom connu, verbe tire de l'anglais."""
    return connu(w, "fr") or connu(w, "en") or w in parle_neuf() or re.sub(r"s$", "", w) in parle_neuf() or any(w[:-n] in verbes() for n in range(6) if n < len(w) and (not n or re.search(r"(?:e|es|er|ez|ent|ons|ais|ait|aient|ions|iez|ing|ed|s)$", w)))
@lru_cache(20000)
def mal_accentue(m):
    """« laïne », « brène » : le mot existe, mais jamais avec ces accents-la."""
    k = cle1(m); return k != m and not any(b and b.execute("select 1 from m where cle=? and mot=? limit 1", (k, m)).fetchone() for b in (base("fr"), base("en")))
INTOUCHABLE = re.compile(r"`[^`\n]+`|https?://\S+|www\.\S+|\S+@\S+\.\w+|(?<!\w)[A-Za-z]:[\\/]\S*|(?<!\S)[.~]{0,2}[\\/][\w.-]+[\\/]\S*|(?<!\S)[\w.-]+(?:[\\/][\w.-]+)+\.\w+")
@lru_cache(16)
def intouchables(t): return [(m.start(), m.end()) for m in INTOUCHABLE.finditer(t)] if re.search(r"[`/\\@]|www", t) else []
def fige(t, a, b):
    """Une adresse, un chemin de fichier, du code entre accents graves : rien n'y est « mal entendu »."""
    return any(x < b and a < y for x, y in intouchables(t))
def dans_langue(v, k):
    """« paracetamol » dans une phrase anglaise : le nom francais y perd ses accents quand l'anglais l'ecrit sans."""
    return cle1(v) if v.islower() and re.search("[éèêàôîûç]", v) and anglais(k) and connu(cle1(v), "en") else v
def participe(m):
    """« bugué », « crashé » : le verbe d'aujourd'hui bien ecrit. Sans l'accent, il ressemblait a « bugue », mal entendu pour « bug »."""
    r = re.fullmatch(r"(\w+?)(?:é|ée|és|ées)", m.lower()); return bool(r and any(x in verbes() for x in (r[1], r[1][:-1], cle1(r[1]))))
def anglais(k):
    """Vrai si la phrase est en anglais. Sans aucun petit mot francais, elle l'est aussi."""
    f = len(re.findall(r"\b(?:je|le|la|les|un|une|des|et|que|qui|pour|est|pas|avec|mon|ma|dans|tu|il|elle|du|de|sur|au|ce|en|fais|mets|sans|ca|ton|son|c'est|j'ai)\b", k)); return not f or len(re.findall(r"\b(?:the|and|of|to|is|it|that|this|you|my|we|with|have|for|was|are|can|want|i|in|at)\b", k)) > f
NOMME = re.compile(r"(?:\b(?:appel\w+|nomm\w+|baptis\w+|surnom\w*|prenom\w*|pseudo|called|named|nickname\w*|name is|nom est|nom c'est|monsieur|madame|mme|mlle|mr|mrs|ms|miss|docteur|dr)\b\.?[ :«\"]*(?:\w+ )?)$")
VILLE = re.compile(r"\b(?:town|city|village|ville|commune|quartier|hameau|rue|avenue|gare) (?:of |de |du |d')?$")      # apres « la ville de », une majuscule est une ville
AGIT = re.compile(r"[\w'’-]+"+r" (?:(?:m'|t'|nous |vous |lui |leur )?a (?:dit|ecrit|écrit|fait|demandé|envoyé|appelé|voulu)|veut|dit|pense|vient|viendra|habite|arrive|aime|on|nous|et moi|said|wrote|told|asked|wants|thinks|says|comes|lives|likes|and i|files (?:his|her|a|the)|est (?:une (?:ville|commune)|un village|mon|ma|notre)|is (?:a (?:town|city|village|friend)|my|our))\b")      # « Jayson a dit », « Peyton wrote »
ARTICLE = re.compile(r"(?<![\w'-])(?:l[ea]|les|une?|des?|du|[mtsc]es|[mts]on|[mts]a|cet?|cette|the|my|this|your|plus) $")
def lieu(t, a, v):
    """« je pars a Auvers » : une majuscule en pleine phrase, ce n'est pas un mot courant (« hover »). Sauf « le Spone », ecrit ainsi par la dictee : un article, un mot qui n'existe nulle part, et un sujet deja dit."""
    if not (v.islower() and t[a].isupper() and a > 1 and re.search(r"[\w,] $", t[a-2:a])): return False
    m = re.match(r"[^\W\d_]+", t[a:]); return not (m and ARTICLE.search(cle1(t[max(0, a-9):a])) and not t[m.end()+a:m.end()+a+2].strip().isupper() and not familier(cle1(m[0])) and sujets(t))
def debut(t, i):
    """Une phrase commence ici : la majuscule n'y dit rien. On ne relit que les derniers signes, pas tout le message."""
    return not t[:i].strip() if i < 4 else bool(re.search(r"[.!?…]\s*$", t[i-4:i]))
def personne(t, a):
    """« Mathilde Versel » : un mot en majuscule juste apres un prenom, ou apres « s'appelle », est le nom de quelqu'un ou de quelque chose."""
    if NOMME.search(cle1(t[max(0, a-40):a])): return True
    if not t[a:a+1].isupper(): return False
    if VILLE.search(cle1(t[max(0, a-20):a])): return True
    m = re.search(r"(?<![\w'’-])([^\W\d_][\w'’-]*) $", t[max(0, a-40):a])
    return bool(AGIT.match(t[a:a+80]) or m and m[1][0].isupper() and aplat(m[1]) not in noms()[0] and not (debut(t, max(0, a-40)+m.start()) and (connu(cle1(m[1]), "fr") or connu(cle1(m[1]), "en"))))
@lru_cache(8)
def etrangers(t, k):
    """Les mots que personne n'ecrit : ni dictionnaire, ni argot, ni nom. Un mot en majuscule au milieu d'une phrase, ou qui suit « s'appelle », est un nom propre : on n'y touche pas."""
    return [(m.start(), m.end()) for m in re.finditer(r"(?<![\w@/.])(?:[^\W\d_]{4,}|eup)(?![\w@/]|\.\w)", k) if (not familier(m[0]) or t[m.start()].islower() and mal_accentue(t[m.start():m.end()].lower())) and (t[m.start()].islower() or debut(t, m.start())) and not personne(t, m.start())]
@lie
def regles(t):
    """Une passe des mots ambigus. Une regle joue si le sujet est la, ou si ce qu'elle remplace contient un mot qui n'existe nulle part : « gueime play » n'a pas besoin qu'on parle de jeu."""
    k = cle1(t); P = []
    if len(k) != len(t): return t
    S = sujets(t); T = S.keys()|sujets_vie(k); SAUF = {"-"+x for x in T}; X = etrangers(t, k)
    if len(X) > 12 and len(X)*4 > len(k.split()): X = []      # trop de mots inconnus : une autre langue, pas une dictee mal entendue
    def voisins(U, p):
        """Les mots inconnus avec leurs voisins, mis bout a bout : chaque regle ne lit que ca, une seule fois. Avec p = « s », le pluriel est ote pour que la regle du singulier marche."""
        w = ""; O = []; fin = -1
        for a, b in U:
            x = max(fin, k.rfind(" ", 0, max(0, a-30))+1); y = k.find(" ", min(len(k), b+30)) if not p else b; y = len(k) if y < 0 else y; b -= len(p)
            if x <= a < y: w += k[x:b]+(k[b:y] if not p else "")+"\n"; O.append((len(w)-1-(y-len(p)-x), x, a, b)); fin = y
            elif O and not p: O.append((O[-1][0], O[-1][1], a, b))
        return w, O
    F = [(p, *voisins(U, p)) for p, U in (("", X), ("s", [(a, b) for a, b in X if k[b-1] == "s" and b-a > 4])) if U]      # « upgreides » : la regle du singulier, et le pluriel est rendu
    for r, v, d in ambigus():
        if not d.isdisjoint(SAUF): continue      # « -jeu » : « dark mod » et « vs CoD » sont vrais quand on parle de jeu
        if "*" in d or "+" in d and S or not d.isdisjoint(T): P += [(m.start(), m.end(), v, 1) for m in r.finditer(k)]      # le sujet d'abord : la plupart des regles ne lisent meme pas le texte
        if "=" not in d:
            for p, w, O in F:
                for m in r.finditer(w):
                    for o, x, a, b in O:
                        c, e = m.start()-o+x, m.end()-o+x
                        if c <= a and (e >= b if not p else e == b and v[-1] not in "sxz") and x <= c and e <= len(k): P.append((c, e+len(p), v+p, 0)); break
    Z = intouchables(t); flou = {(a, b) for a, b, v, s in P if not s and any(c < b and e > a and w != v for c, e, w, _ in P)}; fin = len(t)+1
    for a, b, v, s in sorted(set(P), key=lambda x: (-x[1], x[0])):
        if b <= fin and not (not s and (a, b) in flou) and not (" " not in k[a:b] and (personne(t, a) or participe(t[a:b]) or lieu(t, a, v)) or k[a:b].count(" ") == 1 and k[a:b].split()[0] in PETITS and lieu(t, k.index(" ", a)+1, v)) and not any(x < b and a < y for x, y in Z):
            if t[a].isupper() and v[:1].islower() and debut(t, a): v = v[0].upper()+v[1:]
            t = t[:a]+v+t[b:]; fin = a
    return t
@lie
def surs(t):
    """Les suites de sons qui ne sont jamais une vraie phrase : « gite hub », « clou de flare »."""
    E = noms()[1]; k = cle1(t)
    if len(k) != len(t): return t
    M = [(m.start(), m.end(), aplat(m[0])) for m in re.finditer(r"(?:(?<=\b[ldjmnstc]')|(?<=\bqu')|(?<![\w']))(?!(?:[ldjmnstc]|qu)'\w)[\w+#]+(?:['.-](?=\w)[\w+#]+)*", k)]; W = [x[2] for x in M]; R_ = []; i = 0; l = "en" if anglais(k) else "fr"
    while i < len(M):
        for n in range(min(5, len(M)-i), 0, -1):
            g = " ".join(W[i:i+n]); v = E.get(g)
            if v and n > 1 and any(re.search(r"[.!?;:,\n]", t[M[j][1]:M[j+1][0]]) for j in range(i, i+n-1)): continue
            if v and (g, l) in vrais() and vrais()[g, l].isdisjoint(parle_de(t[:M[i][0]]+t[M[i+n-1][1]:])): continue      # le sujet doit venir du reste de la phrase
            if v and not fige(t, M[i][0], M[i+n-1][1]) and not (n == 1 and (personne(t, M[i][0]) or participe(t[M[i][0]:M[i][1]]) or lieu(t, M[i][0], v))): R_.append((M[i][0], M[i+n-1][1], v)); i += n; break
        else: i += 1
    for a, b, v in reversed(R_): t = t[:a]+dans_langue(v, k)+t[b:]
    return t
def corriger(t):
    """La dictee. Quatre passes : suites jamais vraies ailleurs, mots ambigus si le domaine est la, suites qui sonnent comme un nom, puis mots inconnus qui sonnent comme un nom technique."""
    if not D.exists() or not t: return t
    N = noms()[0]; avant = t
    if len(cle1(t)) != len(t): return t
    t = surs(t); x = a_l_oreille(regles(t)); t = x if x == t else regles(surs(x))      # un nom remis d'aplomb donne le sujet aux autres : « gueime play » dit qu'on parle de jeu
    if t != avant or sujets(t):
        def f(m):
            w = cle1(m[0])
            if len(w) < 5 or w in N or w.rstrip("s") in N or connu(w, "fr") or connu(w, "en") or participe(m[0]): return m[0]
            v = sons().get(son(w)); return m[0] if not v or re.search(r"([aeiouy])\1", w) and connu(re.sub(r"([aeiouy])\1", r"\1", w), "en") or personne(t, m.start()) or lieu(t, m.start(), v) or fige(t, m.start(), m.end()) else v[0].upper()+v[1:] if v.islower() and m[0][0].isupper() else v      # un nom de famille n'est pas un logiciel
        t = re.sub(r"(?<![\w'’-])[^\W\d_]+(?![\w'’-])", f, t)
    return t
@lru_cache(None)
def argot(l): return {aplat(x[0]): x[1].strip() for x in lignes(f"argot_{l}.tsv")+[y for y in lignes("argot_plus.tsv") if y[2:3] == [l]] if x[1].strip()}
@lru_cache(None)
def argot_si(l):
    """L'argot qui ne vaut que si le message parle de ce domaine : « la meta », « un run », « drop rate »."""
    return {aplat(x[0]): (x[1].strip(), set(x[2].split(","))) for x in lignes(f"argot_si_{l}.tsv") if len(x) > 2}
@lru_cache(None)
def verbes(): return {x[1].strip(): (x[0].strip(), x[2].strip()) for x in lignes("verbes_code.tsv")+lignes("verbes_creation.tsv") if len(x) > 2 and len(x[1].strip()) > 2}
@lru_cache(None)
def tous():
    """Tous les mots seuls des listes : a ne jamais decouper ni « corriger » en francais (« dead » -> « d'ead »)."""
    return {m for m in {m for K in (argot("fr"), argot("en"), noms()[0], verbes()) for k in K for m in k.split() if len(m) > 3} if not re.match(r"(?:j[bcdfgklmnpqrstv]|jt)", m)}
@lru_cache(None)
def tournures(l):
    L = []
    for x in lignes(f"expressions_{l}.tsv"):
        try: L.append((vite.motif(r"(?<![\w'-])(?:"+x[0]+r")(?![\w'-])"), x[1]))
        except re.error: pass
    return L
@lru_cache(None)
def propres(): return [tuple(re.compile(d+x+f, re.S) if x else None for d, x, f in zip((r"", r"(?:", r"\s+(?:", r""), y, (r"", r")\Z", r")", r""))) for y in lignes("sens_propre.tsv") if len(y) == 4]
# le meme geste se dit au propre et au figure : « ship it » part par la poste ou en ligne, « nuke it » vise un plat ou un dossier. Ce qui est autour le montre
_LIEU = r"(?: (?:back|out|off|over|straight|directly))?(?: (?:to|in|into|inside|from|via|by|with|through|on (?:a|the))\b| (?:overseas|abroad|express|insured)\b)"
_COLIS = r"(?:box(?:es)?|parcels?|packages?|packag\w*|envelopes?|crates?|pallets?|padded|bubble wrap|labels?|stamps?|post office|postage|courier|fedex|ups|usps|dhl|customs|warehouse|address|zip code|postcode|fragile|wrapp?\w*|tracking number|colis|carton|enveloppe|adresse|poste|chronopost|colissimo|transporteur)"
_LOGICIEL = r"(?:code|coded|builds?|tests?|deploy\w*|prod|production|staging|features?|branch|pr|prs|merge\w*|bugs?|version|v\d+|websites?|site|apps?|update|patch|commits?|beta|launch|release|repo|ui|api|users|demo|games?|mvp|feedback|app store)"
_DOUBLES = [(re.compile(r"ship(?:ped|ping|s)? (?:it|them|this|that)"), re.compile(_LIEU), re.compile(rf"\b{_COLIS}\b"), re.compile(rf"\b{_LOGICIEL}\b")),
            (re.compile(r"nuked?(?: (?:it|them|this|that))?"), None, re.compile(r"\b(?:microwaves?|oven|leftovers|plate|bowl|soup|pizza|food|coffee|tea|seconds|minutes?)\b"), re.compile(rf"\b(?:{_LOGICIEL}|folders?|files?|database|db|cache|server|account)\b"))]
# les images dont le mot est aussi une chose qu'on touche : « une grosse tuile du toit », « un gateau a la noix ». Le domaine de la chose, tout pres, montre le sens propre
_DOMAINES = [(re.compile(a), re.compile(rf"\b(?:{b})\b")) for a, b in (
    (r"grosses? boulettes?|gros pepins?|casser les noix|a la noix|casser la croute|mettre en boite|dip out", r"viandes?|bouillon|sauces?|soupe?|gateaux?|tartes?|pains?|biscuits?|fromages?|miel|huile|glace|recettes?|fruits?|pasteques?|pommes?|raisins?|citrons?|melons?|oranges?|coquilles?|cerneaux|amandes|noisettes|legumes|sardines|conserves?|creme|ladle|spoon|bowl|sugar|chips"),
    (r"grosses? tuiles?|gros paves?", r"toits?|toiture|couvreur|charpente|gouttiere|portes?|cour|allees?|terrasse|garage|jardin|rue|sol|pierres?|beton|saumon|boeuf"),
    (r"a la gomme", r"effac\w*|crayons?|traits?|dessins?"), (r"heures? de colle", r"bois|sech\w*|tube|papier"), (r"de la bombe", r"peintures?|tags?|laque|explos\w*|desamorc\w*|guerre"),
    (r"throwing shade|glow up", r"lawns?|gardens?|trees?|plants?|umbrellas?|patio|roof|walls?|lamps?|lights?|leds?|candles?|stars?"), (r"touch grass", r"bab(?:y|ies)|toddlers?|dogs?|pupp(?:y|ies)|barefoot|feet|paws?|allerg\w*|skin"),
    (r"let it rip", r"fabrics?|papers?|cloth|shirts?|dress|jeans|pants|posters?|seams?|bags?"), (r"smoke tests?", r"alarms?|detectors?|chimney|fireplace|stove|smoker"), (r"wind me up", r"clocks?|toys?|watch|music box"))]
_SUITES = [(re.compile(a), re.compile(b), re.compile(c)) for a, b, c in (("bang on", "", r" (?:the|a|my|your|his|her|our|their) (?!money|time|nail)"), ("spot on", r"\b(?:an?|the|this|that|my|your|our|his|her|another|[a-z]+ing|red|black|dark|white|small|good|first|free)$", r" (?:the|a|my|your|his|her|our|their|this|page)\b"),
    ("roger that", r"\b(?:call|tell|told|ask|with|and|to|from|for|mr|uncle|is|give|meet|see)$", ""), ("dead code", "", r" (?:words?|names?|numbers?|locks?)\b"), ("crash out", "", r" of (?:bed|the|a)\b"))]
def _au_propre(g, d, apres):
    """Vrai si la tournure a double sens g est prise au pied de la lettre : un lieu ou un objet autour, et rien qui parle de logiciel."""
    return (any(r.fullmatch(g) and (l and l.match(apres) or o.search(d+" "+apres)) and not n.search(d+" "+apres) for r, l, o, n in _DOUBLES)
            or any(r.fullmatch(g) and o.search(d[-50:]+" . "+apres[:50]) for r, o in _DOMAINES) or any(r.fullmatch(g) and a.search(d) and b.match(apres) for r, a, b in _SUITES))
def propre(g, avant, apres):
    """La tournure g est-elle prise ici au pied de la lettre ? « ca envoie deux mails », « la dalle de la terrasse », « du chinois, traduis » : on garde alors les mots de la personne, l'IA les lira dans la phrase. Textes sans accents, en minuscules."""
    d = avant.rstrip()
    return _au_propre(g, d, apres) or any(r.fullmatch(g) and (a and a.search(d) or b and b.match(apres) or m and m.search(d+" "+g+apres)) for r, a, b, m in propres())
SURS = {"daron": "père", "daronne": "mère", "darons": "parents", "reuf": "frère", "reufs": "frères", "reum": "mère", "reup": "père", "reus": "sœur", "reuss": "sœur", "clebs": "chien", "clébard": "chien", "taf": "travail", "thune": "argent", "thunes": "argent", "toubib": "médecin", "keuf": "policier", "keufs": "policiers", "gosse": "enfant", "gosses": "enfants", "mioche": "enfant", "mioches": "enfants", "frangin": "frère", "frangine": "sœur", "frérot": "ami proche"}
# la personne demande le sens d'un mot (« what does let him cook mean », « comment on dit j'ai la dalle en anglais ») : ce mot ne se remplace pas
CITE_AV = re.compile(r"(?:\b(?:mots?|expressions?|dire(?: quoi)?|veut dire|signifient?|c.est quoi|traduis|traduire|words?|does|means?|translate|phrases?|define|definition of|meaning of|(?:synonymes?|antonymes?|contraires?) de|(?:synonyms?|antonyms?|opposite) (?:of|for))[\s:«\"“'(]*|[«\"“]\s*)$")
CITE_AP = re.compile(r"[\s»\"”'),]*(?:(?:ca |cela )?(?:veut|veulent) dire|signifient?|means?|c.est quoi)\b")
CITE_DIT = re.compile(r"\b(?:comment (?:on |tu |ca se )?(?:dit|dis|dire)|traduis|traduire|translate|how (?:do|would) (?:you|i) say)\b[^.!?;,\n]{0,40}$")
def cite(k, a, b): return bool(CITE_AV.search(k[max(0, a-24):a]) or CITE_AP.match(k[b:b+24]) or CITE_DIT.search(k[max(0, a-60):a]) and re.match(r"[\s»\"”)]*(?:en|in) (?:francais|anglais|english|french)\b", k[b:b+24]))
MOT_AV = re.compile(r"\b(?:(?:l[ea]s?|du|au|des|ce|the|this) (?:mots?|termes?|verbes?|words?|terms?)|(?:l'|the )expression|(?:synonymes?|antonymes?|contraires?) de|(?:synonyms?|antonyms?|opposite) (?:of|for)|que (?:veut dire|signifie))[\s:«\"“'(]*$")
def mot_montre(k, a, b):
    """k[a:b] est-il un mot dont la personne parle (« que veut dire le mot relou ? », « is gimme a real word ») ? Plus strict que cite() : sert a ne pas deplier une abreviation. « ecris le mot stp » reste une politesse."""
    if k[a:b] in ("stp", "svp", "pls", "plz"): return False
    return bool(MOT_AV.search(k[max(0, a-40):a]) and re.match(r"[\s»\"”')]*(?:$|[?.!,;:]|(?:est|is|en|in|dans|sur|veut|means?|a|to|for|au|pour)\b)", k[b:b+24]) or re.match(r"[\s»\"”')]*(?:est[- ]il |est[- ]ce |is )?(?:an?|un) (?:[a-z]+ )?(?:word|mot|verbe?|expression)\b", k[b:b+40]) and re.search(r"\b(?:is|est|que|if|si)[\s«\"“']*$", k[max(0, a-12):a]))
_NOMME = re.compile(r"\b(?:s'appell\w+|appelee?s?|(?:re|sur)?nomm(?:e[rsz]?|ees?|ent)|(?:re)?named?|called|(?:l[ea]|une?|the|a|rename|renomme) (?:variable|colonne|column|champ|field|fonction|function|branche|branch|pseudo|username))[\s:«\"“'(]*$")
_PASNOM = set("stp svp pls plz thx mtn mnt auj rn bc cuz pcq psk pck pk pq qd ds dc btw tjs tjrs asap u ur im ya ct cest jsuis jveux jai dont doesnt cant wont isnt thats vrmt bcp qqch nn".split())
def nomme(k, a, b):
    """k[a:b] est-il un nom donne par la personne (« mon chien s'appelle Relou », « rename column idk ») ? Un nom ne se traduit pas."""
    return k[a:b] not in _PASNOM and bool(_NOMME.search(k[max(0, a-40):a]))
_REFUS_T = re.compile(r"\b(?:no|not|never|without|dont|cant|wont|aint|doesnt|didnt|pas|jamais|rien|sans|aucune?)\b|n't\b"); _PREP = r"(?:to|of|the|my|your|his|her|him|them|us|me|an?|on|during|for|in|at|with|les?|des?|du|la|au|aux|mon|ma|mes|une?|a|sur|dans|pendant|that|this|again)"
_MOTAMOT = re.compile(r"(?:want|need|wanna|write|read)\w* (?:a |an |me a )?(?:book|novel|essay)|take (?:it|this) any ?more|quote me on (?:that|this)|(?:dont|don't|do not|never) sleep on|(?:dont|don't|do not) hold back")
def _litteral(dit, suite, sens, motif):
    """« i dont want a book » pour un cadeau, « i cant lie to my mum », « no questions asked during the exam » : un refus suivi de ce qu'il refuse se prend au pied de la lettre. Remplacer la tournure effacerait un interdit."""
    dit = dit.strip()
    if m := _MOTAMOT.search(dit): return not (re.match(r"(?:want|need)", m[0]) and re.match(r"\s*(?:here|bro|lol|just|,? ?(?:keep it|short|be brief|tl))", suite))
    if re.search(r"dis pas non(?: a)?$", dit) and re.match(r" (?:a )?(?:mes|mon|ma|ses|son|sa|leurs?|mes|les|aux?|assez|souvent|quand|jamais)\b", suite): return True
    if not _REFUS_T.search(dit) or "(?=" in motif: return False
    if re.search(r"(?:^| )no [a-z]+$", dit): return bool(re.match(r" (?!(?:what|how|why|if|where|who|when|whether|and|but|so|pls|please|lol|bro|tbh|at all|on (?:how|what|why)|about|with|yet|fr|man|dude|because|cause|or|then|now|just|i|we|he|she|they|you|it|its|to me)\b)[a-z]", suite))
    return bool(re.match(rf" {_PREP}\b| l'", suite)) and not re.search(rf"\b{_PREP}$", dit) and not re.search(rf"\b(?:to|of|on|with|for|de|à|a|que|sur|pour)$", sens.strip())
@lie
@a_l_abri()
def simplifier(t, l):
    """Les tournures familieres qu'une petite IA lit de travers, en langue simple. L'accentuation du reste ne change pas."""
    k0 = cle1(t)
    if l == "fr": t = re.sub(r"(?i)(?<![\w'’-])(?<!beau )(?<!beaux )(?<!belle )(?:"+"|".join(SURS)+r")(?![\w'’-])", lambda m: m[0] if cite(k0, *(z := (m.start()+len(k0)-len(m.string), m.end()+len(k0)-len(m.string)))) or nomme(k0, *z) else SURS[m[0].lower()], re.sub(r"(?i)(?<=\d )piges\b", "ans", t))      # « mon daron » devenait « ma mere », meme avec le sens donne a cote
    if l == "fr": t = re.sub(r"(?i)\b(je|tu|il|elle|on) enfants? apr[eè]s\b", r"\1 bricole sur", t)      # Quebec : « je gosse après mon site »
    if l == "fr": t = re.sub(r"(?i)\b(je|tu|il|elle) travail\b", lambda m: m[0]+("les" if m[1].lower() == "tu" else "le"), t)      # « jtaf demain » : le verbe, pas le nom
    if l == "fr": t = re.sub(r"(?i)\b(quoi|que|quels? \w+) profile\b", r"\1 mesurer (profiler)", t)      # lu « quel profil »
    if l == "fr": t = re.sub(r"(?i)\b((?:le|la|les|ce|cette|ces|ton|ta|tes|leurs?|son|sa) (?!s[oœ]e?ur|m[eè]re|p[eè]re|fr[eè]re|fille|femme|gars?|mec|gens|pote|enfant|b[ée]b[ée])[\w-]+ (?:est|sont|était)|c'est) claqu[ée](e?)(s?)(?: au sol| de ouf)*(?!\w)", lambda m: m[1]+" vraiment nul"+("le" if m[2] else "")+m[3], t)      # « le tarif est claqué » devenait « exorbitant »
    k = cle1(t)
    for r, v in tournures(l):
        if len(k) != len(t): return t
        for m in reversed(list(r.finditer(k))):
            if propre(m[0], k[:m.start()], k[m.end():]) or cite(k, m.start(), m.end()) or nomme(k, m.start(), m.end()): continue
            if _litteral(m[0], k[m.end():], v, r.pattern): continue
            if m[0].strip() == "fr" and re.search(r"\b(?:translat\w*|languages?|versions?|english|french|en|locale|subtitles?|captions?|keyboard|website|site|speak|spoken)\b", k): continue      # « give me the subtitles fr » : la langue, pas « for real »
            w = v[0].upper()+v[1:] if v and t[m.start()].isupper() and not t[m.start():m.end()].isupper() else v
            t = t[:m.start()]+w+t[m.end():]; k = cle1(t)
    return t
# un mot qui a un sens ordinaire (« a ghost story », « a nuke ») n'est explique que s'il est employe comme son argot : quand l'explication est un verbe, il faut que la phrase s'en serve comme d'un verbe
_SUJET = {"en": set("i you we they he she who that not to will would can could should might may must don't dont doesn't didn't won't can't gonna wanna gotta lemme let's lets just always never then and or please they'll you'll we'll i'll he'll she'll people guys girls men women everyone everybody nobody someone".split()), "fr": set("je j tu il elle on qui me te se nous vous ils elles ne pas de d pour a va vais vas vont veux veut peux peut faut m t s l".split())}
_COD = {"en": set("me you him her us them it someone somebody people everyone everybody anyone the my your his our their this that these those all every each".split()), "fr": set("moi toi le la les un une des mon ma mes ton ta tes son sa ses tout tous ce cette ces".split())}
_ARTICLE = {"en": set("a an the my your his her its our their this that these those some any every each no old of".split()), "fr": set("un une des le la les l mon ma mes ton ta tes son sa ses ce cet cette ces du au aux chaque aucun quel".split())}
@lru_cache(4096)
def _formes(m, l): b = base(l); return tuple(x[0] or "" for x in b.execute("select nature from m where cle=? limit 12", (m,))) if b else ()
def employe(M, i, v, l):
    """M[i], argot d'un seul mot qui veut dire v, est-il bien employe dans ce sens ?"""
    if l != "en": return True                                                        # en francais, l'infinitif et la forme conjuguee disent deja que c'est un verbe
    w = re.match(r"[a-z]+", cle1(v)); N = _formes(M[i], l)
    if not w or not N or "verb" not in _formes(w[0], l)[:1] or not any(n in ("noun", "adj") for n in N) or re.search(r"(?:ed|ing)$", M[i]) or re.search(r"(?:ed|ing)$", w[0]): return True
    a, b = M[i-1] if i else "", M[i+1] if i+1 < len(M) else ""
    if re.fullmatch(r"[a-z]{3,}[^s]s", a) and "noun" in _formes(a, l) and not any(n in ("noun", "adj") for n in _formes(b, l)[:1]) and a not in _SUJET[l]: return True      # « clients ghost after the quote » : un pluriel fait l'action
    if a in _ARTICLE[l] or a in ("of", "with", "like", "about", "by") or "adj" in _formes(a, l)[:1] and a not in _SUJET[l]: return False
    return b in _COD[l] or a in _SUJET[l]
def sens(t, l, maxi=6):
    """{mot d'argot present : son sens}. Le plus long d'abord ; jamais un mot qui est aussi un nom technique du message."""
    T = {d for d, n in sujets(t).items() if n > 1 or not re.search(r"\bboss\b", cle1(t))}
    A = {**argot(l), **{k: v for k, (v, d) in argot_si(l).items() if d & T}}; M = aplat(t).split(); S = {}; pris = set(); N = noms()[0]
    for n in range(5, 0, -1):
        for i in range(len(M)-n+1):
            g = " ".join(M[i:i+n])
            if n == 1 and g in A and not (employe(M, i, A[g], l) if l == "en" or g != "ghost" else i and M[i-1] in _SUJET["fr"]): continue      # un vrai fantome
            if g in A and not propre(g, " ".join(M[:i]), " "+" ".join(M[i+n:])) and not pris & set(range(i, i+n)) and not (n == 1 and (g in N or len(g) < 3)) and not (n == 1 and g not in argot(l) and connu(g, "fr")): S[g] = (i, A[g]); pris |= set(range(i, i+n))
    if l == "fr":
        for i, m in enumerate(M):
            if i in pris or m in N or not (i and re.fullmatch(r"j|je|tu|il|elle|on|ca|ils|elles|a|ai|as|ont|faut|pas|de|d|me|te|se|le|la|les|l|qui|peut|peux|veux|va|vais|fait|est|sont|etait|j'ai|t'as|s'est|c'est", M[i-1]) or re.search(r"(?:e|er|ent|ait|aient|ez|ons)$", m)) or connu(m, "fr"): continue
            for r in (m, re.sub(r"(?:es|er|e|ait|aient|ais|ons|ez|ent)$", "", m)):
                if r in verbes(): S[m] = (i, verbes()[r][1]); break
    z = aplat(t); S = {a: v for a, v in S.items() if not cite(z, z.find(a), z.find(a)+len(a))}
    if re.search("[«\"“]", t): z = cle1(t); S = {a: v for a, v in S.items() if not ((i := z.find(a)) > 0 and re.search("[«\"“] ?$", z[:i]) and re.match(" ?[»\"”]", z[i+len(a):]))}      # « daron » entre guillemets : montre, pas dit
    return dict(sorted(((k, v[1]) for k, v in S.items()), key=lambda x: S[x[0]][0])[:maxi])
def techniques(t, maxi=12):
    """Les noms techniques du message, avec leur bonne casse."""
    N = noms()[0]; M = aplat(t).split(); L = []; i = 0
    while i < len(M):
        for n in range(min(4, len(M)-i), 0, -1):
            g = " ".join(M[i:i+n])
            if g in N and (n > 1 or len(g) > 2): L.append(N[g]); i += n; break
        else: i += 1
    return list(dict.fromkeys(L))[:maxi]
@lru_cache(None)
def de_la_vie(): return {x[0].strip() for x in lignes("noms_vie.tsv")}
def bonne_casse(s, texte, l):
    """Un nom technique garde sa casse exacte. Un mot qui existe dans la langue (« notion », « figure ») n'est touche que si la personne parle clairement du logiciel."""
    S = sujets(texte)
    for n in techniques(s, 40):
        if n == n.lower(): continue
        k = aplat(n)
        if " " in k and n in de_la_vie() and all(connu(m, "fr") or connu(m, "en") for m in k.split()): continue      # « my new balance », « I just eat » : des mots ordinaires avant d'etre des marques
        if " " not in k and (connu(k, l) and not S and not re.search(r"[a-z.][A-Z0-9]", n) or k in ("notion", "cursor", "word", "excel", "teams", "make", "canvas", "drive", "zoom", "go", "swift", "ruby", "rust", "edge", "pages", "numbers", "keynote", "react", "express", "spring", "flask", "bolt", "replicate", "together", "claude")) and k not in ("blender", "discord", "roblox", "claude"): continue
        s = re.sub(r"(?i)(?<![\w/.@-])"+r"[ .-]?".join(map(re.escape, re.split(r"[ .-]", n)))+r"(?![\w/@-])", n, s)
    return s
