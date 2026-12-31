"""La vie des notes (28/12) : de l'alerte du controle a la ligne sous le texte. Un seul chemin, le meme pendant le travail, a l'arret et a la fin.
Garanties : une note certaine reste jusqu'au bout ou disparait parce que le texte est repare ; trois notes au plus ; une perte et un ajout jamais dans la meme note ; la derniere de chaque sorte reunit les suivantes, et compte celles qui ne tiennent pas ;
une note ne s'efface que si une autre la dit mot pour mot, dans l'ordre, ou vient du meme endroit du message ; jamais un mot coupe. Une note est une perte, sauf si elle commence par « ajouté : »."""
import re
from ligature import lie
from functools import lru_cache
from revision import cle
AJOUT = re.compile(r"^(?:ajouté|added) ?: ")
_NEG = set("pas sans jamais aucun aucune ni no not without never dont cannot nor rien nothing none n sauf hors excepte except interdit evite evitez avoid ne t".split())
_RIEN = set("le la les l un une des du de d a au aux et ou ce c est ca ne n je j tu il elle on me m te t se s the an of to and or is are be it i you".split())
def tete(lang): return "added: " if lang == "en" else "ajouté : "
def perte(x): return re.sub(r"^(ajouté|added) ?: ", r"\1 ", str(x))                           # un message qui commence par « ajouté : » ne devient pas une note d'ajout
@lru_cache(4096)
def plat(x):
    """La note ramenee a ses mots, dans l'ordre, un espace entre deux : « 15 h 30 » et « 15h30 » y sont pareils, « 1 200 » et « 1200 » aussi ; « 2.5 » et « 5.2 », « C » et « C++ », « porc » et « porc-epic » restent differents."""
    t = re.sub(r"[\u00a0\u202f]", " ", cle(AJOUT.sub("", str(x)))).replace("’", "'")
    t = re.sub(r"(?<=\d)[ '](?=\d{3}(?!\d))", "", t); t = re.sub(r"(?<!\d)(\d{1,2}) ?h ?(\d{2})(?!\d)", r"\1:\2", t); t = re.sub(r"(?<=\d),(?=\d)", ".", t); t = re.sub(r"(?<=\d)(?=[^\W\d_])|(?<=\d)(?=[%€$£])|(?<=[€$£])(?=\d)", " ", t)
    return " ".join(re.sub(r"[^\w€$£%+#@/.:=&?~-]|(?<!\w)[.:?/&=]+(?!\w)|(?<![\w+#])[.:?&=](?=\w)|(?<=\w)[.:?&=]+(?!\w)|(?<!\w)-(?!\d)", " ", t).split())
def _nie(t): return any(w in _NEG for w in t.split())
def dit(a, b):
    """La note a est dite mot pour mot, dans l'ordre, par b. « porc » n'est pas dit par « pas de porc » : l'un est un souhait, l'autre un refus."""
    A, B = f" {plat(a)} ", f" {plat(b)} "; i = B.find(A) if A.strip() else -1
    while i >= 0:
        if _nie(A) or not _nie(" ".join(B[:i].split()[-4:])): return True
        i = B.find(A, i+1)
    return False
def pareil(a, b): return bool(AJOUT.match(str(a))) == bool(AJOUT.match(str(b)))               # une perte n'est jamais cachee par un ajout, ni l'inverse
def couvert(x, L): return any(pareil(x, y) and dit(x, y) for y in L)
def mots(x):
    """Les mots d'une note, sans ordre. Ne sert jamais a effacer une note, seulement a savoir ce qu'elle contient."""
    t = re.sub(r"(?<=\d)[ \u00a0\u202f.,'](?=\d{3}(?!\d))", "", re.sub(r"n['’]t\b", " not", cle(AJOUT.sub("", str(x)))))
    return {"pas" if w in _NEG else w for w in re.findall(r"\d+|[^\W\d_]+", t) if w not in _RIEN}
@lie
def unir(L, source, maxi=200):
    """Deux extraits qui se chevauchent dans le message (« a party, music » et « music, people ») n'en font qu'un : « a party, music, people ». Un extrait ecrit a deux endroits du message n'est range nulle part."""
    t = cle(source); R = []
    if len(t) != len(source): return list(L)
    def place(y):
        if AJOUT.match(str(y)) or not (z := cle(str(y)).split()): return None, None
        M = [m.span() for m, _ in zip(re.finditer(r"(?<![\w-])(?<!\d[.,:])"+r"\s+".join(map(re.escape, z))+r"(?![\w-]|[.,:]\d)", t), "ab")]; return M[0] if len(M) == 1 else (None, None)
    for y in L:
        a, b = place(y); k = [n for n, (c, d, _) in enumerate(R) if None not in (a, c) and a < d and c < b and max(b, d)-min(a, c) <= maxi][:2]
        if not k: R.append((a, b, y)); continue
        e, g = min([a]+[R[n][0] for n in k]), max([b]+[R[n][1] for n in k])
        if g-e > maxi: k = k[:1]; e, g = min(a, R[k[0]][0]), max(b, R[k[0]][1])
        R[k[0]] = (e, g, y if (e, g) == (a, b) else R[k[0]][2] if (e, g) == R[k[0]][:2] else re.sub(r"\s+", " ", source[e:g]))
        for n in reversed(k[1:]): del R[n]
    return [y for _, _, y in R]
def fondre(L, source=""):
    """Les notes sans doublon : meme endroit du message, puis meme suite de mots. Au moindre doute les deux restent."""
    L = list(dict.fromkeys(re.sub(r"\s+", " ", str(x)).strip() for x in L if str(x).strip()))
    if source:
        try: L = unir(L, source)
        except Exception: pass                                                             # mal rangees, mais toutes la
    try: return [x for i, x in enumerate(L) if not any(j != i and pareil(x, y) and dit(x, y) and (j < i or not dit(y, x)) for j, y in enumerate(L))]
    except Exception: return L
def couper(x, n):
    """Coupe entre deux mots. Un lien sans espace est coupe apres un de ses signes, sinon il reste entier."""
    x = str(x).strip()
    if len(x) <= n: return x
    y = x[:n+1]; y = y.rsplit(" ", 1)[0] if " " in y else m[0] if (m := re.match(r".{8,}[/?&=#_.-]", x[:n])) else x
    return y if y == x else y.rstrip(" ,;:(")+"…"
def bref(x, n):
    """Une note plus courte qui garde ses nombres, ses refus, ses liens. S'ils ne tiennent pas dans la place, la note reste entiere."""
    if len(x) <= n: return x
    a = AJOUT.match(x); a = a[0] if a else ""; W = x[len(a):].split(); F = [i for i, w in enumerate(W) if re.search(r"\d|[/@_]", w) or mots(w) & {"pas"} or i and w[:1].isupper()]; y = couper(x[len(a):], n)
    if not F or F[-1] < len(y.split()): return a+y                                            # « couper » ne garde que des mots entiers
    i, j = F[0], F[-1]+1
    if len(" ".join(W[i:j])) > n: return x
    while True:                                                                               # la fenetre grandit autour du fait, un mot apres, un mot avant
        if j < len(W) and len(" ".join(W[i:j+1])) <= n: j += 1
        elif i and len(" ".join(W[i-1:j])) <= n: i -= 1
        else: return a+("… " if i else "")+" ".join(W[i:j]).rstrip(",;:")+("…" if j < len(W) else "")
def certaines(P, lang="fr", texte=""):
    """Ce que le controle a vu de sur et qui n'est pas repare. Une perte se montre telle quelle ; une valeur fausse ecrite dans le texte est annoncee comme ajoutee."""
    R = []
    for p in P:
        n, s, x = p.partition(" : ")
        if s and n in ("interdit perdu", "chiffre perdu", "nombre échangé", "sens inversé", "chiffre à vérifier"): R.append(perte(x.split("\x1f")[0]))
        elif s and n in ("unité inventée", "chiffre inventé", "abandon revenu"): R.append(tete(lang)+x)
        elif n == "tutoiement ajouté": R.append(tete(lang)+"« tu », le message dit « vous »")
        elif n == "monnaie inventée" and (m := re.search(r"(?i)[€$£] ?\d[\d.,]*|(?:\d[\d ., \u202f]*)?(?:€|\$|£|\beuros?\b|\bdollars?\b)", texte)): R.append(tete(lang)+m[0].strip(" .,"))
    return list(dict.fromkeys(R))
def une_chose(v, source):
    """Cette valeur ne designe qu'une chose dans le message : ecrite une fois, ou toujours devant le meme mot. « 3 entrées, 3 plats » : deux choses."""
    V, W = plat(v).split(), [*plat(source).split(), ""]; n = len(V); return bool(V) and (any(len(w) > 2 and w.isalpha() for w in V) or len({W[i+n] for i in range(len(W)-n) if W[i:i+n] == V}) < 2)
def recopie(x, source, texte):
    """« 20 francs, enfin 15 pour les etudiants », « Lea non, Marc 3 » rendus tels quels : le passage et les deux mots qui le suivent sont dans le message et dans le texte, dans le meme ordre. Rien n'est ajoute, sauf si le changement d'avis est certain."""
    from analyse import finales; A, S, T = f" {plat(x)} ", f" {plat(source)} ", f" {plat(texte)} "; i = S.find(A)
    if not A.strip() or i < 0 or S.count(A) > 1: return False
    W = S[i+len(A):].split()[:2]; F = [plat(a) for a, _ in finales(source)]
    return bool(W) and A+" ".join(W)+" " in T and not any(f" {a} " in A or A in f" {a} " for a in F if a)
def du_filet(P, Q, deja, source, lang="fr", texte=""):
    """Ce que le filet ajoute aux notes deja la, le plus grave d'abord. Une perte ne se tait que si sa valeur est dans une autre perte et ne designe qu'une chose dans le message : « 3 plats » ne dit pas que « 3 entrées » est perdu."""
    from filet2 import POIDS, relations
    def marque(n, y):
        """Une note de sens garde son etiquette jusqu'au tri : tous ses mots sont dans le texte, il la tairait."""
        if n not in ("sens", "doute"): return y
        y = relations.Sens(y); y.doute = n == "doute"; return y
    if texte: Q = [q for q in Q if not recopie(q[2], source, texte)]
    N = [x for x in deja if not AJOUT.match(x)]; rang = lambda p: -POIDS.get(p[0], 2); n = len(N)
    for g, v, x in sorted(P, key=rang):
        if not (v and any(f" {plat(v)} " in f" {plat(y)} " for y in N) and une_chose(v, source)): N.append(marque(g, perte(x)))
    return list(dict.fromkeys(N[n:]+[marque(g, tete(lang)+x) for g, _, x in sorted(Q, key=rang)]))
def revenu(y, avant, apres):
    """Le code a remis ce que la note disait perdu (une liste, un terme) : la suite de mots qui manquait au premier texte est telle quelle dans le dernier."""
    if avant == apres or AJOUT.match(y): return False
    A = set(plat(avant).split()); W = plat(y).split(); K = [i for i, w in enumerate(W) if w not in A]
    return bool(K) and dit(" ".join(W[K[0]:K[-1]+1]), apres)
def _groupe(L, n, lang):
    """n lignes au plus pour une sorte de notes. La derniere reunit la suite ; elle a une longueur limite, et dit combien de points n'y tiennent pas : les refus et les nombres y passent d'abord."""
    L = [bref(x, 200) if len(x) < 900 else couper(bref(x, 200), 400) for x in L]
    if len(L) <= n: return L
    R = L[n-1:]; a = AJOUT.match(R[0]); a = a[0] if a else ""; R = [x[len(a):] if a else x for x in R]; c = max(45, 240//len(R))
    if sum(len(bref(x, c))+3 for x in R) > 320: R.sort(key=lambda x: 0 if "pas" in mots(x) else 1 if re.search(r"\d", x) else 2)
    F = [bref(R[0], c)]
    for x in R[1:]:
        if len(" ; ".join(F))+len(y := bref(x, c)) > 290: break
        F.append(y)
    if k := len(R)-len(F): F.append((f"and {k} more point"+"s"*(k > 1)) if lang == "en" else f"et {k} autre{'s'*(k > 1)} point{'s'*(k > 1)}")
    return L[:n-1]+[a+" ; ".join(F)]
_COUPE = re.compile(r"[.;:!?\n]+(?=\s|$)|,(?=\s)|\n")
@lie
def parlante(x, source):
    """« worked » ou « moins_de » ne disent rien a personne : une note d'un seul mot plein est montree dans la phrase de la personne, avec ses mots a elle. Affichage seulement ; sans le mot dans le message, rien ne change."""
    x = str(x); y = x.replace("_", " ") if re.fullmatch(r"[^\W\d]+(?:_[^\W\d]+)+", x) else x; c = cle(source)
    if not source or AJOUT.match(x) or len(c) != len(source): return y
    k = " ".join(cle(y).split()); m = re.search(rf"(?<!\w){re.escape(k)}(?!\w)", c); W = [w for w in re.findall(r"[^\W\d_]{3,}", k) if w not in ("pas", "not", "sans", "une", "les", "des", "the", "without", "aucun", "aucune")]
    if len(W) != 1 or re.search(r"\d", y) or m and len(k.split()) > 1: return y
    m = m or next(iter(re.finditer(rf"(?<!\w){W[0]}(?!\w)", c)), None)
    if not m: return y
    a = max([z.end() for z in _COUPE.finditer(c, 0, m.start())] or [0]); b = _COUPE.search(c, m.end()); b = b.start() if b else len(c)
    M = [(z.start(), z.end()) for z in re.finditer(r"\S+", c) if a <= z.start() < b]; i = next((n for n, z in enumerate(M) if z[0] <= m.start() < z[1]), None); j = next((n for n, z in enumerate(M) if z[0] < m.end() <= z[1]), i)
    if i is None or len(M) < 2: return y
    p, q = max(0, i-5), min(len(M), (j or i)+5); return source[M[p][0]:M[q-1][1]].strip(" ,;:")
_MOT = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
def _egaux(a, b): return a == b or len(min(a, b, key=len)) > 2 and (a[1:] == b and a[0] in "ldjmtsnc" or b[1:] == a and b[0] in "ldjmtsnc") or len(a) > 4 and len(b) > 4 and a[:4] == b[:4] and abs(len(a)-len(b)) < 3
@lru_cache(4)
def _jetons(t):
    """(mot nu, debut, fin). « quatre cents » est un seul jeton, 400 : la note dit 400, la personne l'a ecrit en lettres."""
    from sens import _MOTS, _val
    J = [(cle(m[0]).replace("'", "").replace("’", ""), *m.span()) for m in _MOT.finditer(t)]; k = cle(t)
    for m in re.finditer(r"(?<![\w'])"+_MOTS+r"(?![\w'])", k) if len(k) == len(t) else ():
        Z = [x for x in J if m.start() <= x[1] and x[2] <= m.end()]
        try: v = _val(m[0])
        except Exception: continue
        if Z and v and v == int(v): n = J.index(Z[0]); J[n:n+len(Z)] = [(str(int(v)), Z[0][1], Z[-1][2])]
    return J
def _serre(y, N, B, brut):
    """« 45 chaises », quand elle a ecrit « 40 chaises, non pardon 45 » : le plus petit bout du message, huit mots au plus, qui porte tous les mots pleins de la note. Sinon la note reste."""
    P = {w for w in N if w not in _RIEN}; F = [(j-i, i, j) for i in range(len(B)) if B[i][0] in P for j in range(i, min(i+8, len(B))) if P <= {w for w, *_ in B[i:j+1]}] if P else ()
    return re.sub(r"\s+", " ", brut[B[min(F)[1]][1]:B[min(F)[2]][2]]) if F else y
def citer(y, brut):
    """Une perte ne cite que des mots ecrits a la suite par la personne. Une note batie sur le message nettoye (« le samedi 12 13 plutot ») rend le morceau du vrai message qu'elle recouvre le mieux (« le samedi 13 plutot ») ; un mot coupe redevient entier."""
    x = str(y)
    if AJOUT.match(x) or not brut or not (N := [w for w, *_ in _jetons(x)]) or len(N) > 60: return y
    B = _jetons(brut); mieux = (0, 0, 0); poids = lambda w: 3 if w[:1].isdigit() else 0 if w in _RIEN else 2 if w in _NEG or len(w) > 3 else 1
    for a in range(len(B)-len(N)+1):                                                         # telle quelle
        if all(B[a+k][0] == w for k, w in enumerate(N)): return re.sub(r"\s+", " ", brut[B[a][1]:B[a+len(N)-1][2]]) if len(_jetons(x)) and not re.search(r"[/@_#+]|\w\.\w", x) else y
    for a in range(len(B)):
        for b in range(len(N)):
            if not _egaux(B[a][0], N[b]): continue
            i, j, p = a, b, poids(B[a][0])+.1
            while (z := next(((u, v) for u, v in ((1, 1), (1, 2), (2, 1), (2, 2)) if i+u < len(B) and j+v < len(N) and _egaux(B[i+u][0], N[j+v])), None)): i += z[0]; j += z[1]; p += poids(B[i][0])+.1      # au plus un mot saute de chaque cote
            if j+1 < len(N) and j+2 == len(N) and i+1 < len(B) and B[i+1][0].startswith(N[-1]): i += 1      # « because o » : « because of »
            if p > mieux[0]: mieux = (p, a, i)
    p, a, i = mieux
    if (n := next((w for w in N if w[:1].isdigit() and all(B[k][0] != w for k in range(a, i+1))), "")) and i > a:      # « j'en ai genre 200 » : la personne a ecrit « deux cents », ou « 15 euh non 18 » ; la citation va jusqu'a son nombre
        i = next((k for k in range(i+1, min(i+12, len(B))) if B[k][0] == n), i)
    return re.sub(r"\s+", " ", brut[B[a][1]:B[i][2]]) if p >= .45*sum(poids(w)+.1 for w in N) and i > a else _serre(y, N, B, brut)
def presenter(L, lang="fr", maxi=3, source=""):
    """Ce qui est montre, a partir de toutes les notes. Une perte et un ajout ne partagent jamais une ligne : la page les annonce par deux phrases contraires."""
    L = [re.sub(r"[^\s/?&=.]{120,}", lambda m: m[0][:60]+"…", str(x)) for x in L]            # un « mot » de mille lettres n'est pas un mot
    if source: L = list(dict.fromkeys(parlante(x, source) for x in L))
    if len(L) <= maxi: return _groupe(L, maxi, lang)
    P, A = [x for x in L if not AJOUT.match(x)], [x for x in L if AJOUT.match(x)]; a = min(len(A), max(1, maxi-len(P))) if A else 0
    return (_groupe(P, maxi-a, lang) if P else [])+(_groupe(A, a, lang) if A else [])
def reunir(C, P=(), source="", lang="fr", maxi=3): return presenter(fondre([*C, *P], source), lang, maxi)      # les certaines d'abord, puis les probables
def redite(x, long):
    """« ajouté : pas payer avril », quand le texte long dit « je ne veux pas payer le mois d'avril » : un refus dont les mots sont deja, dans l'ordre, dans une seule proposition refusee n'est pas un ajout. Pour « plus court » seulement : son texte long ne contient plus de refus abandonne."""
    W = plat(x).split(); W = [w for w in W if w not in _NEG and w not in _RIEN]
    def suit(p): w = iter(plat(p).split()); return _nie(plat(p)) and all(m in w for m in W)
    return bool(AJOUT.match(x) and W and _nie(plat(x)) and not re.search(r"\d", x)) and any(suit(p) for p in re.split(r"[.!?;:,\n]| (?:et|and|mais|but) ", long))
def resserre(long, court, lang, J, coudre=True):
    """« Plus court » passe le meme controle que Propre : chaque idee du texte long est cherchee dans le court. Un refus perdu est recousu ; le reste est annonce.
    La couture n'a le droit que d'ajouter, et seulement ce qui manque. (texte, notes). coudre=False : le texte ne bouge pas, tout est annonce."""
    from carte import decouper; from couverture import couvrir; from recoudre import recoudre
    A, B = ([p for p in x.split("\n\n") if p.strip()] for x in (long, court)); R, N = [], []
    if len(A) != len(B): A, B = [long], [court]
    nie = lambda u: u["type"] == "interdit" or re.search(r"n['’]t\b", u["texte"]) or any(w in _NEG-{"n", "t"} for w in re.findall(r"[a-z]+", cle(u["texte"])))
    for a, b in zip(A, B):
        if a == b or "```" in a or len(a) > 6000: R.append(b); continue
        try:
            U = decouper(a, lang, []); T = {u["id"]: u for u in U}
            manque = lambda E: {e["id"] for e in E if e["id"] in T and e.get("sur") and e["etat"] in ("absent", "contredit", "partiel") and T[e["id"]]["type"] not in ("remplissage", "aparte") and T[e["id"]]["statut"] == "garde" and (e["etat"] != "partiel" or e.get("manque"))}
            E = couvrir(U, b, lang); M = manque(E); V = {i for i in M if coudre and nie(T[i])}
            if V:
                s = recoudre(a, b, U, [e if e["id"] in V or e["id"] not in M else {**e, "etat": "dit", "manque": []} for e in E], lang, None)[0]; w = iter(plat(s).split())
                if s != b and len(s) < len(a) and all(x in w for x in plat(b).split()) and not (M2 := manque(couvrir(U, s, lang)))-M: J.append(f"plus court : {len(M-M2)} refus remis"); b, M = s, M2      # chaque mot du texte court est encore la, dans l'ordre
            N += [perte(T[i]["texte"].strip(" ,;.!?")) for i in sorted(M, key=lambda i: not nie(T[i]))]
        except Exception as e: J.append(f"plus court : controle en panne ({type(e).__name__}: {str(e)[:80]})")
        R.append(b)
    return "\n\n".join(R), N
