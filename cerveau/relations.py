"""Le controle du SENS. filet2 compare des faits ; ici on compare ce qui les relie, la ou tous les mots sont restes et ou le sens a tourne :
qui fait quoi a qui, d'ou et vers ou, quoi a la place de quoi, quelle valeur va avec quoi, avant ou apres, au plus ou au moins, par jour ou par semaine,
seulement, sauf, pas, si, garder ou enlever, une question, un peut-etre. Deux lectures identiques (message, texte), puis des contradictions, jamais une simple absence.
  - une contradiction exige que l'idee soit DANS LES DEUX textes. Deux preuves : le contraire est ecrit (fleche retournee, « si » devenu « meme si »), ou la marque manque
    dans une phrase recopiee mot pour mot. Si la phrase a un mot neuf, ce mot dit peut-etre la marque (« vegetarien ») : la note est alors un simple doute, a relire ;
  - une marque dite autrement suffit au silence, sauf si elle porte sur autre chose ou si le message la portait deja ;
  - aucune IA, aucun changement du texte, quelques millisecondes. ecarts(L, T, K, TD) -> (P, Q) : [(extrait, sur)] du message, du texte."""
import re
from bisect import bisect_left
from functools import lru_cache
import filet2 as F
S = F.S; VIDES = F.VIDES
_rx = lru_cache(None)(re.compile)                                                            # la reserve de python oublie apres 512 expressions : chaque oubli coute une milliseconde
def _cherche(p, t): return _rx(p).search(t)
def _debute(p, t): return _rx(p).match(t)
def _entier(p, t): return _rx(p).fullmatch(t)
class Sens(str):
    """Une note de sens : tous ses mots sont dans le texte, le tri des notes (« est-ce deja dit ? ») ne sait donc pas la juger. doute : seulement a relire."""
    doute = False

# ---------- 1. les mots : meme famille, meme verbe ----------
@lru_cache(20000)
def lemmes(w): return F._fiche(w, "fr")[1] | F._fiche(w, "en")[1] | {w, F._racine(w)}
def nature(w): return F.natures(w, "fr") | F.natures(w, "en")
_FRERES = {}
for g in F._SYN+[S(x) for x in ("mail email courriel message", "telephone tel portable phone", "resto restaurant", "appart appartement", "ordi ordinateur pc computer", "taf boulot travail job work", "gars mec type homme guy man dude bloke", "meuf femme woman", "pote ami copain friend mate buddy", "prof professeur teacher", "toubib docteur medecin doctor", "bus car autocar", "frigo refrigerateur fridge", "rdv rendez-vous appointment", "photocopieuse copieur", "proprio proprietaire", "colloc coloc colocataire", "velo bike bicyclette", "ado adolescent teenager teen", "gamin gosse enfant mome kid child", "bouffe nourriture repas", "fric thune argent money cash")]:
    for w in g: _FRERES.setdefault(w, set()).update(g)
_connu = lru_cache(20000)(F.connu); _racine = lru_cache(20000)(F._racine)
@lru_cache(200000)
def meme(a, b):
    if a == b or b in _FRERES.get(a, ()) or lemmes(a) & lemmes(b): return True
    if min(len(a), len(b)) > 3 and (a.startswith(b) or b.startswith(a)) and (abs(len(a)-len(b)) < 2 and (a+b)[-1] in "es" or min(len(a), len(b)) > 4 and not (F.connu(a) and F.connu(b))): return True      # « professeur », « professeure » ; « antibio », « antibiotique »
    return (a[:5] == b[:5] or _racine(a) == _racine(b) or not (_connu(a) and _connu(b))) and F._proche(a, b)      # « monte » n'est pas « montrer »
@lru_cache(200000)
def memeverbe(a, b): return a == b or bool(lemmes(a) & lemmes(b))                               # « printer » n'est pas « print »
def pareil(x, y):
    """Le meme mot, ou la meme valeur."""
    if x[2] == "w" or y[2] == "w": return x[2] == y[2] and meme(x[3], y[3])
    return F.egal(x[3], y[3])

# ---------- 2. la vue : les mots pleins et les valeurs, dans l'ordre, et les coupes ----------
_COUPE = re.compile(r"[,.;!?\n()«»\"…]| - |\b(?:et|and|mais|but|puis|then|ou|or|tandis|alors que|while|whereas|donc|so)\b")
_PROP = re.compile(r"[,.;:!?\n()«»\"…]| - |\b(?:et|and|mais|but|puis|then|que|qu|qui|ke|ki|that|who|which|car(?= (?:je|tu|il|elle|on|nous|vous|ils|elles|le|la|les|un|une|mon|ma|mes|son|sa|ses|notre|nos|leur|ce|ca|y|cette)\b| [jcl]')|because|cause|cuz|parce|si|if|donc|so|quand|when|pendant|while|pour|afin)\b")
class Vue:
    mp = None; oral = False                                                                              # le message, pas le texte propre
    def __init__(s, L):
        s.L = L; s.t = L.t; c = list(L.m); V = [d for d in L.D if d.k != "nom" and d.force != "puce" and (d.force != "mou" or d.k == "j")]; pris = set()
        for d in L.D:
            if d.k != "nom":
                for q in range(d.i, d.j): c[q] = c[q] if L.t[d.i:d.j] == "first" else "\x02"; pris.add(q)      # « first » dit surtout un ordre
        W = L.W; s.W = [("weekend", w[1], W[k+1][2]) if w[0] == "week" and k+1 < len(W) and W[k+1][0] == "end" else w for k, w in enumerate(W) if not (w[0] == "end" and k and W[k-1][0] == "week")]
        s.c = "".join(c); s.dw = [w[1] for w in s.W]; s.mots = {w for w, *_ in s.W}
        s.I = sorted([(d.i, d.j, "v", d) for d in V]+[(i, j, "w", w) for w, i, j in s.W if i not in pris and (w not in VIDES or len(w) == 1 and L.x[i].isupper() or w == "right" and _cherche(r"\b(?:the|to|on|top|bottom|far) $", L.t[max(0, i-8):i])) and (len(w) > 2 or L.x[i].isupper() and i > 1 and (len(w) > 1 or w not in ('i', 'y', 'j') and L.x[i-1] == ' ' and L.x[i-2] not in '.!?:' and not _debute(r"['’]|\. ?\w", L.x[j:j+3])))], key=lambda x: x[:2]); s._c = {}; s.di = [x[0] for x in s.I]
        s.P = F._phrases(L); s.calme = sum(z.isupper() for z in L.x)*4 < len(L.x)
        s.noms = {w for w, i, j in s.W if i > 1 and j-i > 2 and L.x[i].isupper() and L.x[i+1].islower() and L.x[i-1] in " '’" and L.x[i-2] not in ".!?:\n"} if s.calme else set()      # une majuscule au milieu d'une phrase
    def phrase(s, i): return next(((a, b) for a, b in s.P if a <= i < b), (max(0, i-60), min(len(s.t), i+60)))
    def dans(s, a, b): return s.I[bisect_left(s.di, a):bisect_left(s.di, b)]
    def a_(s, x):
        """Les places de x dans cette vue."""
        if x[2] == "w":
            k = x[3]
            if k not in s._c:                                                                 # d'abord les memes lemmes, puis les mots de meme initiale : comparer tout a tout coutait la moitie du temps
                if s.mp is None:
                    s.mp, s.lem, s.ini = {}, {}, {}
                    for y in s.I:
                        if y[2] == "w": s.mp.setdefault(y[3], []).append(y)
                    for w in s.mp:
                        s.ini.setdefault(w[0], []).append(w); s.ini.setdefault(w[1:], []).append(w)
                        for l in lemmes(w): s.lem.setdefault(l, []).append(w)
                C = {w for l in lemmes(k) for w in s.lem.get(l, ())} | {w for w in _FRERES.get(k, ()) if w in s.mp}; C |= {w for g in (k[0], k[1:]) for w in s.ini.get(g, ()) if w not in C and meme(k, w)}
                s._c[k] = sorted((y for w in C for y in s.mp[w]), key=lambda y: y[0])
            return s._c[k]
        return [y for y in s.I if y[2] == "v" and F.egal(x[3], y[3])]
    def segments(s, r=_COUPE):
        k = r.pattern
        if k not in s._c:
            R = []; a = 0
            for m in r.finditer(s.c): R.append((a, m.start())); a = m.end()
            s._c[k] = [x for x in R+[(a, len(s.c))] if x[1] > x[0]]
        return s._c[k]
def vue(L):
    if not hasattr(L, "vue"): L.vue = Vue(L)
    return L.vue
def _autour(V, i, j, g=18, d=34):
    """L'extrait montre : la proposition autour de la marque, coupee entre deux mots."""
    a, b = V.phrase(i); a = max(a, i-g); b = max(j, min(b, j+d)); t = V.L.x
    while a > 0 and a < i and t[a-1] not in " \n": a += 1
    while j < len(t) and j > i and t[j-1].isalnum() and t[j].isalnum(): j += 1             # jamais un mot coupe
    b = max(b, j)
    while b > j and b < len(t) and t[b] not in " \n,.;!?:": b -= 1
    return a, b

def extrait(L, i, j): return re.sub(r"\s+", " ", L.x[slice(*_autour(vue(L), i, j, 14, 12 if j-i > 14 else 26))]).strip(" ,.;:")

def _nouveau(r, t, M):
    """Une marque dite autrement excuse ; pas un mot que le message portait deja pour autre chose (« supprime tout sauf les pdf » : « supprime » ne dit pas « sauf »)."""
    return any(m[0] not in M.mots or len(m[0]) < 3 for m in r.finditer(t))

_REDIGE = S("rediger ecrire proposer creer generer organiser suggerer indiquer realiser concevoir preparer fournir developper trouver aider write create make suggest plan provide generate include find help organize develop design give draft prepare build list add demande request texte text message reponse")
_CEUX = S("ceux celles celui celle those ones one the jour jours day days fichiers files choses")
_LIEN = S("en a au aux de du des d l dans sur avec chez pour to in on at with for from make it mets met put go plutot rather the par")
_HESITE = re.compile(r"\b(?:non(?! plus)|nan|pardon|sorry|oups|oops|no wait|wait no|no sorry|enfin|i mean|finalement|hold on|scratch that)\b")
_OUTIL = S("""except excepte sauf hormis only seulement uniquement exclusivement unless until never avoid evite eviter without compris compter including include inclus included definitely certainement surement exactement obligatoirement toujours always aussi egalement seul seule seuls seules instead plutot rather merely simplement simply longer why pourquoi comment how combien quel quelle quels quelles quelqu lieu""")
def _neutre(w): return w in _OUTIL or w.endswith(("ment", "ly")) and "verb" not in nature(w) and not nature(w) & {"noun", "adj"} or bool(lemmes(w) & _REDIGE)
def litteral(M, T, a, b, i=None, tol=0):
    """La phrase du texte est faite des mots du message : ce qui y manque a bien ete perdu. Un mot inconnu du message (argot, coquille) explique un mot neuf."""
    k = ("neufs", a, b)
    if k not in T._c: c = F._colle(M.L.x); T._c[k] = sum(x[2] == "w" and not M.a_(x) and not _neutre(x[3]) and not (len(x[3]) > 3 and x[3] in c) for x in T.dans(a, b))
    n = T._c[k]-tol
    if n < 1: return True
    return n <= min(2, sum(x[2] == "w" and not F.connu(x[3]) and not T.a_(x) for x in M.I if i is None or abs(x[0]-i) < 60))
def franche(M, T, Y, i, tol=0): return all(litteral(M, T, *T.phrase(y[0]), i, tol) for y in Y[:3])

# ---------- 3. la negation : son mot, des deux cotes ----------
_AUX = S("""est sont suis es etait etaient sera seront serait etre ete ai as a ont avait avaient avons avez aura aurait avoir va vont vais peut peux peuvent pouvait pourra pourrai pourrait doit dois doivent devait devrait veut veux veulent voulait faut fallait fait c ca j jai jsuis chui chuis jpeux jveux jpeu jveu peu faudrait
is are was were be been being will would can could should has have had must do does did going gonna want wants need needs able get got really actually even ever yet any the to still also quite""")
_SANSTETE = S("""sais sait savoir savais know knew sure sur sure pense think thought crois believe oublie oublier oubliez forget hesite hesitez hesitate inquiete worry mind care remember rappelle comprends understand comprend grave mal possible normal vrai besoin question moyen probleme problem issue matter idea idee grand chose bad fair fun like want wanna trop only seulement just juste ouf cool top terrible foufou jure mens kidding joking lie lying say said dit dis dire tell parle attends wait bouge faire make made""")
_SUJETS = S("je j i tu il elle on ils elles nous vous you we they he she it qui who le la les l"); _NIFR = re.compile(r"\b(pas|jamais|plus)\b"); _NIEN = re.compile(r"\b(?:(?:do|does|did|is|are|was|were|will|would|can|could|should|has|have|had|must)(?: not|n'?t)|can'?t|cannot|won'?t|ain'?t|never|not|no longer(?! than))\b")
_COURANT = S("aime aiment aimes adore adores love loves like likes enjoy touche change modifie garde keep tell work bosser travailler utilise use help aide met mets put visit visiter")      # dans VIDES, mais ce sont des verbes : ils se nient
_NIOBJ = re.compile(r"\b(?:pas d(?:e |')|sans |aucune? |no |without )(?:(?:de|du|des|le|la|les|un|une|the|a|any|more) |[dl]')*([a-z]{3,})")
_FAUXPAS = re.compile(r" (?:que|qu'|seulement|only|mal|forcement|necessairement|besoin|si|d'accord|de souci|de probleme|grave|moins|plus|just|sure)\b|\W*(?:\?|$)")
_NIER = re.compile(r"\b(?:ne|non|n'|n|pas|sans|aucune?|jamais|ni|evit\w*|exclu\w*|interdi\w*|proscri\w*|hors|not|no|never|without|avoid\w*|cannot|nor|neither|refus\w*|enlev\w*|retir\w*|remov\w*|supprim\w*|except\w*|sauf|abst\w*|forbid\w*|prohibit\w*|zero|rather than|plutot que|instead|au lieu|omit\w*|omet\w*|skip\w*|inutile\w*|unless|dispens\w*|(?:do|does|did|is|are|was|were|has|have|had|would|could|should|wo|ca|ai)nt|impossib\w*|absen\w*|indispo\w*|unable|unavailable|rarement|rarely|hardly|personne|nobody|nothing|rien)\b|n't\b")
_MOLLE = re.compile(r"\b(?:echou\w*|fail\w*|cess\w*|stop\w*|arret\w*|manqu\w*|lack\w*|mal|perd\w*|lost|lose|panne|broken|cass\w*|annul\w*|cancel\w*|ferme\w*|closed?)\b")      # une negation molle ne porte que sur sa proposition
_NIERM = re.compile(F._NEG.pattern+"|"+_NIER.pattern+"|"+_MOLLE.pattern+r"|\b(?:nan|nn|nah|nope|naw|que|qu|juste|just|only|seul\w*|uniquement|trop|too|mort|niet|fini\w*|over|done|off|peur|afraid|scared|allerg\w*|stop|plus|basta|bloque\w*|stuck|crash\w*|bug\w*|broke|galere\w*|oubli\w*|forg[eo]t\w*|veto|ras|marre|sick|tired|pa|po|(?:do|does|did|is|are|was|were|has|have|had|would|could|should|wo|ca|ai)nt|zero|ds|sinon|autre\w*|other|(?<!what )else)\b")
_INUTILE = re.compile(r"\b(?:pas (?:la peine|besoin|envie|necessaire|question|oblige) d(?:e |')|inutile d(?:e |')|evite[rz]? d(?:e |')|no need to |needn'?t |sans (?=[a-z]+(?:er|ir|re)\b)|without (?=[a-z]+ing\b)|avoid (?=[a-z]+ing\b)|arrete[rz]? d(?:e |'))([a-z]{3,})\b")
_MANQUE = re.compile(r"\b(?:(?:ai|as|a|ont|avons|avez|avait|avais|ya|y'a|est|sont) (?:plus|pas) d(?:e |')|(?:has|have|had|got|with|there'?s|there is|there are) no )([a-z]{3,})\b")
def _tetes(V, oral):
    """[(mot nie, place de la negation, fin)]"""
    R = []; t = V.t; W = V.W
    for m in _NIFR.finditer(t):
        k = next((n for n, w in enumerate(W) if w[1] >= m.start()), len(W)); p = W[k-1] if k else None; ne = bool(_cherche(r"\b(?:ne |n')(?:[a-z']+ ?){0,5}$", t[max(0, m.start()-34):m.start()]))
        if p and p[0] in VIDES and p[0] not in _COURANT and p[0] not in _AUX: continue
        if not p or p[2] < m.start()-1 or _FAUXPAS.match(t, m.end()) and not (ne and not t[m.end():].strip(" .!,")): 
            if not (p and p[2] >= m.start()-1 and _debute(r"\W*$|[.,;\n]", t[m.end():])): continue
        if m[1] == "plus" and not ne and not (oral and "verb" in nature(p[0]) and p[0] not in _AUX and _debute(r" ?(?:$|[.,;\n]| (?:donc|du tout|alors|et|mais)\b)", t[m.end():])): continue
        if _debute(r" (?:moi|toi|lui|elle|eux|nous|vous) (?=[a-z]|$)", t[m.end():]) and not ne: continue      # « pas moi qui lui ai vendu » : c'est la personne qui est niee
        if _debute(r" (?:(?:de |a |le |les |the )?\x02|(?:je|j'|tu|il|elle|on|nous|vous|ils|i|you|we)(?: |(?<=')))", V.c[m.end():]): continue      # « pas 59 hein 66 » : une valeur corrigee ; « jamais je dirais non »
        if t[m.end():m.end()+3] in (" de", " d'"): 
            z = F.natures(p[0], "fr") or nature(p[0])                                         # « une piscine pas de musees » : rien n'est nie avant le pas ; « elle mange pas de viande » : si
            if p[0] not in _AUX and "verb" in z and (ne or not z & {"noun", "adj"} or k > 1 and (W[k-2][0] in _SUJETS and W[k-2][0] not in ("le", "la", "les", "l") or W[k-2][0] in F.PRENOMS)): R.append((p[0], p[1], m.end()))
            continue
        if p[0] not in _AUX and (len(p[0]) > 2) and "verb" in nature(p[0]) and not (k > 1 and W[k-2][0] in F._ART and W[k-2][0] not in _SUJETS and not ne) and not ("adj" in nature(p[0]) and not ne and not (k > 1 and W[k-2][0] in _SUJETS) and "verb" not in F.natures(p[0], "fr")): R.append((p[0], p[1], m.end())); continue
        for q in W[k+1:k+5]:                                                                  # « a pas paye », « est pas trop cher », « ne pas toucher » : le mot d'apres
            if _cherche(r"[,.;:!?\n]", t[m.end():q[1]]) or q[0] in ("que", "qui", "et", "and", "mais"): break
            if q[0] in _AUX or q[0] in VIDES or q[0].endswith("ment"): continue
            R.append((q[0], p[1], q[2])); break
    for m in _NIEN.finditer(t):
        if _debute(r" (?:the )?\x02", V.c[m.end():]): continue                                # « node 18 not 20 the server is old »
        if _debute(r" (?:only|just|sure|bad|too|every|all|the|a|an|this|that|my|in|on|at|for|to)\b", t[m.end():]) and m[0] == "not" or _debute(r" (?:only|just|sure|bad|too)\b", t[m.end():]): continue      # « not every time » : un tri, pas un verbe nie
        if m[0] == "dont" and not ((z := _debute(r" ([a-z]+)", t[m.end():])) and "verb" in F.natures(z[1], "en") and z[1] not in F._ART): continue      # « 3 dont un pour la nuit »
        for q in W:
            if q[1] < m.end(): continue
            if q[1] > m.end()+30 or _cherche(r"[,.;:!?\n\"»]", t[m.end():q[1]]) or q[0] in ("and", "but", "that", "what"): break
            if q[0] in _AUX or q[0] in VIDES and (q[0] not in _COURANT or q[0] in _SANSTETE): continue
            R.append((q[0], m.start(), q[2])); break
    for m in _INUTILE.finditer(t): R.append((m[1], m.start(), m.end()))
    if oral: R += [(m[1], m.start(), m.end()) for m in _MANQUE.finditer(t) if m[1] not in F._PASOBJ and m[1] not in VIDES]
    return [x for x in R if x[0] not in _SANSTETE and len(x[0]) > 2]
_NUL = re.compile(r"\b(?:nobody|no one)\b|(?<!une )(?<!la )(?<!cette )(?<!par )(?<!chaque )(?<!premiere )(?<!autre )\bpersonne (?:n'|ne |a |est |veut |peut |va |sait )"); _UN = re.compile(r"\b(?:quelqu'un|someone|somebody|tout le monde|everyone|everybody)\b")
_BUT = re.compile(r"\b(so(?: that)?|pour(?: que)?|afin (?:que|de)|in order to|to be able to|pouvoir|enable\w*|permet\w*)\b[^.;]{0,28}$")
def _proposition(V, x):
    """La proposition de x, etendue a gauche tant qu'elle n'a pas de verbe : « evite les noix, le lait et le gluten »."""
    G = V.segments(); k = next((n for n, z in enumerate(G) if z[0] <= x[0] <= z[1]), None)
    if k is None: return V.phrase(x[0])
    a, b = G[k]; verbe = lambda p, q: any(w in _AUX or w[-1] != "s" and nature(w) == {"verb"} or w in _SUJETS and w not in ("le", "la", "les", "l") for w, i, _ in V.W if p <= i < q)
    while k and not verbe(a, b) and _entier(r"\s*(?:,|et|and|ou|or)\s*", V.c[G[k-1][1]:a]): k -= 1; a = G[k][0]
    return a, b
def _ailleurs(M, T, p, q, i, j):
    """Les negations du texte hors de la proposition portent-elles toutes sur une autre idee que le message niait deja ? « je dors mal » explique « je ne dors pas », jamais l'aspirine."""
    a, b = T.phrase(p); t = M.t[:i]+" "*(j-i)+M.t[j:]
    for m in _NIER.finditer(T.t[a:b]):
        u = a+m.start()
        if p <= u < q: continue
        g = next((z for z in T.segments() if z[0] <= u <= z[1]), (a, b)); C = [x for x in T.dans(a+m.end(), g[1])[:3] or T.dans(g[0], u)[-2:]]
        if not any(_NIER.search(z := t[max(0, y[0]-30):y[1]+30]) or _MOLLE.search(z) for c in C for y in M.a_(c)): return False
    return True
def _sauf_soi(r, t, w):
    """Une autre negation que w lui-meme : « refuser », « panne », « perdre » n'excusent que s'ils remplacent un AUTRE mot nie."""
    return any(not memeverbe(m[0], w) for m in r.finditer(t))
def _negations(M, T):
    P, Q = [], []; tm = _tetes(M, True)
    for w, i, j in tm:                                                                        # la negation a saute
        a, b = M.phrase(i)
        if _cherche(r"\b(?:pourquoi (?:pas|ne pas|tu|vous|on)|why (?:not|do we not|don'?t (?:you|we|i)))\b", M.t[a:j]) or M.t[b:b+1] == "?" and not _cherche(r"\b(?:pourquoi|why|comment ca se fait|how come)\b", M.t[a:i]) or _debute(r" ?(?:ou|or) (?:pas|not|non)\b", M.t[j:]) or _cherche(r"\b(?:ou|or) $", M.t[a:i]): continue
        if any(memeverbe(w, x[0]) and not any(p <= x[1] < q for _, p, q in tm) for x in M.W): continue      # dit aussi sans negation : voir _reprises
        if len(_NIEN.findall(M.t[i:j])) > 1 or _cherche(r"(?:n't|\b(?:dont|doesnt|didnt|not|never)) want (?:[a-z]+ ){1,3}$|\b(?:veu[xt]|voudrais|voulais|voulait) pas qu(?:e |')(?:[a-z']+ ){0,3}$", M.t[a:i]): continue                                         # « dont want her to not come » : deux negations font une affirmation
        ici = [(p, q, "w", x) for x, p, q in T.W if memeverbe(w, x)]
        def excuse(x):
            p, q = _proposition(T, x); b = _BUT.search(T.t[T.phrase(x[0])[0]:x[0]])
            return bool(_sauf_soi(_NIER, T.t[p:q], w) or _sauf_soi(_MOLLE, T.t[p:q], w) or b and b[1] not in M.t[max(0, i-30):i] or not _ailleurs(M, T, p, q, i, j))      # « je n'entends pas » devenu « pour que j'entende » : le but, pas le fait
        if ici and not any(map(excuse, ici)): P.append((i, j, franche(M, T, ici, i)))
    for m in _NUL.finditer(M.t):
        if _UN.search(T.t) and not _NIER.search(T.t): P.append((*m.span(), litteral(M, T, *T.phrase(_UN.search(T.t).start()))))
    for w, i, j in _tetes(T, False)+[(m[1], m.start(), m.end()) for m in _NIOBJ.finditer(T.t) if m[1] not in VIDES and m[1] not in F._PASOBJ and m[1] not in _SANSTETE]:
        ici = [(p, q, "w", x) for x, p, q in M.W if memeverbe(w, x)]                          # une negation est apparue
        if not ici: continue
        seul = False; p, q = _proposition(T, (i, j)); O = ici+[y for x in T.dans(max(p, i), max(q, j))[:4] for y in M.a_(x)]      # l'interdit compte, pas son verbe : « vire pas la video » et « ne touche pas a la video »
        if not any(_sauf_soi(_NIERM, M.t[max(0, x[0]-45):x[1]+45], w) for x in O) or (seul := w not in _AUX and w not in VIDES and not any(memeverbe(w, x[0]) for x in tm+_tetes(M, False)) and not any(_sauf_soi(_NIERM, M.t[slice(*_proposition(M, x))], w) for x in ici)): Q.append((i, j, not seul and litteral(M, T, *T.phrase(i)) and not any(_HESITE.search(M.t[max(0, x[0]-45):x[1]+45]) for x in O)))
    return P, Q
_INSISTE = re.compile(r"\b(?:si si|mais si|wait|attends?|en fait|en realite|actually|finalement|au final|enfin|non mais|nan mais|i mean|je veux dire|scratch that|oups|oops)\b"); _DOIT = re.compile(r"\b(?:do|does|did) (?:(?:really|actually|still|very much) )?(?!not\b|i\b|you\b|we\b|they\b|he\b|she\b|it\b|the\b|this\b|that\b)([a-z]{3,})")
_VIRG = re.compile(r"[,;:.!?\n]"); _CRUNIE = r"(?:\b(?:not|never|cannot|(?:do|does|did)nt)|n'?t) (?:(?:really|actually|even|ever|still) )?$"
def _crie(V, i, j): return V.calme and j-i > 1 and V.L.x[i:j].isupper()
def _reprises(M, T):
    """Le meme verbe dit avec et sans negation : la personne se reprend, sa derniere parole compte. Le texte ne garde que l'autre sens : note franche si elle a insiste, doute sinon."""
    P = []; tm, tt = _tetes(M, True), None; vus = set()
    def signe(V, L, w):
        """[(place, fin, nie, ses mots)] ; un refus juste devant nie aussi : « je refuse de payer »."""
        R = []; bord = lambda i: max([V.phrase(i)[0], i-22]+[z.end() for r in (_HESITE, _INSISTE, _VIRG) for z in r.finditer(V.t, max(0, i-22), i)])      # le « no » de « no wait » ne nie pas ce qui suit
        for x, i, j in V.W:
            if memeverbe(w, x): R.append((i, j, any(p <= i < q for z, p, q in L if memeverbe(w, z)) or _sauf_soi(_NIER, V.t[bord(i):i], w), [y for y in V.dans(j, _coupee(V, j, 30))[:2]]))
        return R
    for w, *_ in tm:
        if w in vus: continue
        vus.add(w); A = signe(M, tm, w); d = A[-1] if A else None
        if not A or len({x[2] for x in A}) < 2 or M.t[M.phrase(d[0])[1]:][:1] == "?": continue
        if tt is None: tt = _tetes(T, False), _tetes(T, True)
        B = signe(T, tt[0], w)+signe(T, tt[1], w); o = [x for x in A if x[2] != d[2]][-1]
        if not B or any(x[2] == d[2] for x in B) or d[3] and o[3] and not any(pareil(x, y) for x in d[3] for y in o[3]): continue      # « mets pas les tomates, mets le fromage » : deux choses
        e = M.t[o[1]:d[0]]; a = M.phrase(d[0])[0]
        sur = bool(_INSISTE.search(e) or any(_crie(M, i, j) for _, i, j in M.W if a <= i < d[1] and i > o[1]))
        if d[0]-o[1] > 90 or not sur and _cherche(r"\b(?:si|if|quand|when|sauf|unless|ou|or|mais|but|que|because|car|parce)\b", re.sub(r"\bsi si\b|\bmais si\b|\bnon mais\b", " ", M.t[max(o[1], a):d[0]])): continue      # « je viens pas si tu viens » : deux faits
        P.append((min(o[0], d[0]), d[1], sur))
    for m in _DOIT.finditer(M.t):                                                             # « i DO want her there » : l'anglais insiste par « do »
        if not (_crie(M, m.start(), m.start()+2) or _INSISTE.search(M.t[max(0, m.start()-14):m.start()])) or "verb" not in F.natures(m[1], "en"): continue
        Y = [x for x in T.W if memeverbe(m[1], x[0])]
        if Y and all(_cherche(_CRUNIE, T.t[max(0, x[1]-24):x[1]]) for x in Y): P.append((m.start(), m.end()))
    return P
_ENVIE = re.compile(r"\b(?:(?:je |j'|on |nous |ils? |elle )?(?:veux|veut|voulons|voudrais|voudrait|voudrions|aimerais|souhaite|exige|demande|reclame|jveux|jvoudrais)|(?:i |we |i'd |we'd |i would |we would )(?:want|need|like|demand|expect)) (?:juste |just |absolument |vraiment |really )?(?:to |un |une |mon |ma |mes |des |le |la |a |an |my |the |full )*(?=[a-z])")
_SANSENVIE = re.compile(r"\b(?:ne |n')(?:veu\w*|voul\w*|voudr\w*|souhait\w*|desir\w*|aimerai\w*) pas\b|\b(?:(?:do|does|did|would)(?: not|n't)|dont) (?:want|need|like|wish)\b")
def _souhaits(M, T):
    """« je veux un remboursement » devenu « sans remboursement », meme si le message nie autre chose a cote."""
    Q = []; N = None
    for m in _ENVIE.finditer(M.t):
        x = next(iter(M.dans(m.end(), m.end()+24)), None)
        if not x or x[2] != "w" or x[0] > m.end()+1 or _cherche(r"(?:\b(?:ne|n|pas|plus|not|never|jamais|si|if)|n'?t|n') ?$", M.t[max(0, m.start()-7):m.start()]) or _debute(r" (?:pas|plus|jamais|que)\b", M.t[m.end()-1:]) or M.t[M.phrase(m.start())[1]:][:1] == "?": continue      # « sans remboursement, je porte plainte » redit « sinon »
        if any(_ZERO.search(M.t[max(0, y[0]-12):y[0]]) for y in M.a_(x)): continue
        if N is None: N = [(z.start(), z.end()+20) for z in _SANSENVIE.finditer(T.t)]+([] if _cherche(r"\b(?:sinon|otherwise|or else|ou alors|si|if|unless)\b", M.t) else [(p, q) for w, p, q in _tetes(T, False)]+[z.span() for z in _NIOBJ.finditer(T.t)])
        Y = T.a_(x); Z = [next(((p, q) for p, q in N if p <= y[0] < q and not _VIRG.search(T.t[p:y[0]])), None) for y in Y]
        if Y and all(Z) and not any(_debute(r"[^,.;]{0,12},| (?:je|i|on|we|nous)\b", T.t[y[1]:]) and _cherche(r"\b(?:sans|without)\b", T.t[p:q]) for (p, q), y in zip(Z, Y)): Q.append((Z[0][0], Y[0][1], litteral(M, T, *T.phrase(Z[0][0]))))
    return Q

# ---------- 4. les contraires ----------
OPP = [(k, a.split(), b.split(), n) for k, a, b, n in (x.split("|") for x in """suiv|avant before|apres after|
suiv|plus more|moins less fewer|
voisin|grand big large|petit small little tiny|
voisin|long|court short|
voisin|clair light|fonce sombre dark|
voisin|haut high tall|bas low|
voisin|chaud hot warm|froid cold|
voisin|premier first|dernier last|
voisin|rapide fast quick|lent slow|
voisin|vieux old ancien|nouveau new|
voisin|facile easy simple|difficile hard complique complicated complexe complex|
mot|enfant kid child mineur gosse|adulte adult majeur|
mot|agressif aggressive|courtois poli calme polite calm|
mot|familier casual|formel formal professionnel professional|
voisin|bon good|mauvais bad|
suiv|up|down|
voisin|epais thick|fin mince thin|
libre|gauche left|droite right|
libre|matin matinee morning|soir soiree evening tonight|
libre|hier yesterday|demain tomorrow|
miroir|vendre sell|acheter buy|achat vente sale
libre|ajouter add rajouter|supprimer enlever retirer remove delete|remplacer replace place instead swap mettre mets met put
libre|augmenter increase raise hausse augmentation|baisser baisse reduction diminution diminuer reduire decrease reduce lower|
libre|ouvrir open rouvrir reopen|fermer close|
libre|allumer|eteindre|
libre|accepter accept|refuser refuse decline reject|
libre|gagner win|perdre lose|
miroir|preter lend|emprunter borrow|
miroir|envoyer send|recevoir receive|
miroir|louer|rendre|
miroir|teach enseigner|learn|
libre|monter|descendre baisser|
libre|bigger larger|smaller|
libre|longer|shorter|
libre|faster quicker|slower|
libre|louder|quieter|
libre|higher|lower|
libre|darker|lighter brighter|
libre|warmer hotter|cooler colder|
libre|thicker|thinner|
libre|raccourcir shorten abreger ecourter|rallonger allonger extend lengthen prolonger|
libre|double doubler|halve|half moitie
libre|ralentir slow|accelerer accelerate speed|
libre|agrandir enlarge expand elargir|reduire retrecir shrink|
libre|simplifier simplify|compliquer complicate complexify|
libre|serrer tighten|desserrer loosen|
libre|charger|decharger|
libre|brancher|debrancher unplug|
libre|installer install|desinstaller uninstall|
libre|verrouiller lock|deverrouiller unlock|
libre|bloquer block|debloquer unblock|
libre|plier fold|deplier unfold|
libre|zip compresser compress|unzip decompresser decompress|
libre|embaucher recruter hire recruit|licencier virer fire|
libre|construire build|demolir detruire demolish destroy|
libre|remplir fill|vider empty|
libre|entrer enter|sortir exit leave|
libre|maximiser maximize|minimiser minimize|
libre|renforcer strengthen|affaiblir weaken|
libre|eclaircir lighten brighten|assombrir darken|
libre|rechauffer heat|refroidir cool|
libre|abonner subscribe|desabonner unsubscribe|
libre|merge fusionner|separer split|
libre|epaissir thicken|affiner amincir thin|
libre|vrai true|faux false|
libre|arriver arrive|partir depart|
libre|activer enable activate|desactiver disable deactivate|
libre|autoriser allow permettre|interdire forbid ban|
libre|afficher show montrer|masquer cacher hide|
libre|aimer adorer love|detester hate|
libre|public|prive private|
libre|nord north|sud south|
libre|east|west|
libre|gratuit free|payant paid|
libre|obligatoire required mandatory|facultatif optionnel optional|
libre|interieur inside indoor indoors dedans|exterieur outside outdoor outdoors dehors|
libre|debut beginning|fin end|
libre|top|bottom|
libre|croissant ascending|decroissant descending|
libre|horizontal|vertical|
libre|majuscule uppercase|minuscule lowercase|
libre|pere papa dad father daron|mere maman mom mum mother daronne|parent parents
libre|frere brother|soeur sister|
libre|fils|fille daughter|
libre|mari husband|femme wife|
libre|toujours always|jamais never|
libre|importer import|exporter export|
libre|upload|download|
libre|commencer start begin|finir terminer finish|""".splitlines()) for n in [S(n)]]
_COTE = {}
for n, (_, a, b, _n) in enumerate(OPP):
    for c, g in enumerate((a, b)):
        for w in g: _COTE.setdefault(w, []).append((n, c))
_TROP = re.compile(r"\b(?:trop|too|pas|not|no|ne|plus|moins|less|more|assez|jamais|never|sans|arrete|stop|enough|n't|non|si) (?:(?:a|to|the|le|la|de|d'|du|on|en|tres|very|so|far|loin|much|bien|un peu|a bit) ?)*$"); _APRESNIE = re.compile(r" (?:pas|plus|jamais|trop)\b")
def _cotes(V):
    """{(paire, cote): [(debut, fin, voisins)]} ; ce qui est nie ou « trop » ne dit pas ce que la personne veut."""
    R = {}; W = V.W
    for k, (w, i, j) in enumerate(W):
        C = _COTE.get(w, ()) if w in VIDES else [c for l in lemmes(w) for c in _COTE.get(l, ())]
        for n, c in set(C):
            g = OPP[n][0]; z = _TROP.search(V.t[max(0, i-24):i]); libre = "plus" if z and _entier(r"(?:plus|more) ", z[0]) and not _APRESNIE.match(V.t, j) else not (z or _APRESNIE.match(V.t, j)); av = next((x[0] for x in reversed(W[max(0, k-2):k]) if x[0] not in VIDES), None) if g == "voisin" else None; ap = None
            for x in W[k+1:k+(3 if g == "voisin" else 5)]:
                if _cherche(r"[,.;:!?\n\x02]", V.c[j:x[1]]): break
                if x[0] not in VIDES: ap = x[0]; break
            if w[-2:] == "er" and V.t[j:j+5] == " than" or w in ("plus", "moins", "more", "less") and _debute(r" (?:[a-z]+ ){0,2}(?:que|qu|than)\b", V.t[j:j+40]): continue                             # « A is bigger than B » et « B is smaller than A » : voir _comparaisons
            R.setdefault((n, c), []).append((i, j, {x for x in (av, ap) if x}, libre))
    return R
_EXCES = re.compile(r"\b(?:trop|too) ([a-z]{3,})"); _MANQUER = re.compile(r"\b(?:pas|not|plus) (?:assez |suffisamment )([a-z]{3,})|\b(?:not|n't) ([a-z]{3,}) enough")
def _personne(V, x): return x[3] in F.PRENOMS or x[3] in V.noms or V.L.x[x[0]].isupper() and x[0] > 0 and x[3] not in F._LANGUES
def _oppose(w, T):
    """Le texte dit-il le contraire de w ? « sans mots compliques » : « des mots simples »."""
    return any(_COTE.get(x) and (n, 1-c) in _COTE.get(x) for l in lemmes(w) for n, c in _COTE.get(l, ()) for z in T.mots for x in lemmes(z))
def _agent(V, i):
    """Qui agit : le mot juste avant le verbe, en sautant auxiliaires et envies ; a defaut le lien (« pour », « a »)."""
    for w, a, b in reversed([w for w in V.W if max(V.phrase(i)[0], i-40) <= w[1] < i]):
        if _cherche(r"[,.;:!?\n]", V.c[b:i]): return None
        if w in _SAUTE or w in _AUX and w not in _SUJETS or w in ("to", "a", "me", "te", "m", "voudrais", "aimerais", "like", "want", "envie", "de", "d", "essayer", "try", "trying", "please"): continue
        return "" if w in ("la", "le", "les", "l", "un", "une", "the") else _qui(w)
def _contraires(M, T):
    P = []; f = lambda V: ([(m[1], m.span()) for m in _EXCES.finditer(V.t)], [(m[1] or m[2], m.span()) for m in _MANQUER.finditer(V.t)]); u, v = f(M), f(T)      # « trop cher » / « pas assez cher »
    for k in (0, 1): P += [z for w, z in u[k] if any(meme(w, x) for x, _ in v[1-k]) and not any(meme(w, x) for x, _ in [*v[k], *u[1-k]])]
    A = _cotes(M); B = _cotes(T)
    for (n, c), X in A.items():
        Y = B.get((n, 1-c))
        if not Y or OPP[n][0] == "mot": continue
        g, neutre = OPP[n][0], OPP[n][3]
        if g in ("libre", "miroir"):
            if (n, 1-c) in A or (n, c) in B or len({x[3] for x in X} | {y[3] for y in Y}) > 1 or not X[0][3] or neutre & (M.mots | T.mots): continue
            i, k = X[0][0], Y[0][0]; a, b = M.phrase(i), T.phrase(k)
            if bool(_ZERO.search(M.t[a[0]:a[1]]) or _SAUF.search(M.t[a[0]:a[1]])) != bool(_ZERO.search(T.t[b[0]:b[1]]) or _SAUF.search(T.t[b[0]:b[1]])): continue      # « sauf si c'est ferme » : « s'il est ouvert »
            U = [x for x in M.dans(*a) if x[2] == "w" and _personne(M, x)]; V = lambda x: [y for y in T.dans(*b) if y[2] == "w" and meme(x[3], y[3])]
            if any(x[0] < i < y[0] and any(p[0] > k for p in V(x)) and any(p[0] < k for p in V(y)) for x in U for y in U): continue      # « Emma bat Jules » : « Jules perd contre Emma »
            if g == "miroir":                                                                 # « prete-moi » et « j'emprunte » disent la meme chose : il faut que la meme personne agisse
                u, v = _agent(M, X[0][0]), _agent(T, Y[0][0])
                if u and v and u != v: continue
                P.append((*X[0][:2], bool(u) and u == v and franche(M, T, Y, X[0][0], 1))); continue
            P.append((*X[0][:2], any(meme(a, b) for x in X for a in x[2] for y in Y for b in y[2]) or franche(M, T, Y, X[0][0], 1))); continue
        for i, j, V, l in X:
            if not l and g == "voisin" or g == "voisin" and bool(_ZERO.search(M.t[max(0, i-24):i])) != all(_ZERO.search(T.t[max(0, y[0]-24):y[0]]) for y in Y): continue
            f = lambda Z: any(meme(a, b) for z in Z for a in V for b in z[2])
            if V and f([y for y in Y if y[3] == l or g == "suiv"]) and not f(B.get((n, c), ())) and not f(A.get((n, 1-c), ())): P.append((i, j, not ((n, c) in B and (n, 1-c) in A))); break      # « the new mug » face a « the old one » : les deux sont des deux cotes, simple doute
    return P
_GARDER = re.compile(r"\b(?:(?:gard|conserv)(?:e[rz]?|ons)|laiss(?:e[rz]?|ons)|keep|keeping|retain|preserve|leave|leaving)\b(?! (?:tomber|out\b|off\b|aside|moi\b|nous\b|me\b|us\b|aller|faire|away|up\b))")
_OTER = re.compile(r"\b(?:(?:supprim|enlev|retir|effac|vir)(?:e[rz]?|ons)|jet(?:te|er|ez)|remove|removing|delete|deleting|erase|erasing|discard|get rid of|laisse[rz]? tomber|leave out)\b")
_PASGESTE = re.compile(r"(?:\b(?:pas|not|never|jamais|sans|without|avoid|dont|evite[rz]? de)|n't) (?:to |le |la |les |l')?$"); _FLOU = re.compile(r"\b(?:sauf|except\w*|but|hormis|part|que|reste|rest|if|si|besoin|need|ou|or|just|only|seul\w*)\b")
def _gestes(M, T):
    """« garde le titre » devenu « enleve le titre » : le meme objet, le geste contraire. « ne supprime pas X » garde X."""
    def lire(V):
        R = []
        for s, r in ((1, _GARDER), (-1, _OTER)):
            for m in r.finditer(V.t):
                n = _APRESNIE.match(V.t, m.end()); f = _coupee(V, m.end(), 40); a = m.start()
                if (g := _COUPE.search(V.c, n.end() if n else m.end())): f = min(f, g.start()) if g.start() > m.end() else f
                X = V.dans(m.end(), f)[:3]; a, b = V.phrase(a)
                if X and X[0][2] == "w": R.append((-s if n or _PASGESTE.search(V.t[max(0, m.start()-16):m.start()]) else s, X, m.span(), bool(_FLOU.search(V.t[m.end():X[0][0]]) or _cherche(r"\b(?:besoin de|need to|si|if|ou|or|sauf|except) (?:[a-z]+ ){0,2}$", V.t[max(0, m.start()-22):m.start()]) or V.t[b:b+1] == "?")))
        return R
    P = []; A = lire(M); B = lire(T) if A else []; tiret = lambda V, x: _cherche(r"([a-z]+)-$|$", V.t[max(0, x[0]-14):x[0]])[1]; mm = lambda V, x, W, y: pareil(x, y) and tiret(V, x) == tiret(W, y)      # « sous-titre » n'est pas « titre »
    for s, X, (i, j), flou in A:
        x = X[0]
        if flou or any(z != s and any(mm(M, x, M, y) for y in Y) for z, Y, *_ in A): continue
        C = [(z, u, f) for z, Y, u, f in B if any(mm(M, x, T, y) for y in Y[:1 if z != s else 3])]
        if C and all(z != s and not f for z, _, f in C): P.append((i, x[1], franche(M, T, [C[0][1]], i, 1)))
    return P

# ---------- 5. le rythme : par jour, par semaine ----------
_DITPER = [re.compile(rf"\b(?:{x})\b") for x in ("jours?|days?|daily|quotidien\\w*|journalier\\w*|everyday", "semaines?|sem|weeks?|wks?|weekly|hebdo\\w*", "mois|months?|mth|monthly|mensu\\w*", "ans?|annees?|years?|yrs?|yearly|annu\\w*", "h|hrs?|heures?|hours?|hourly|horaires?", "personnes?|persons?|people|tetes?|heads?|guests?|convives?|pers|pp|each|chacune?|chaque|par|apiece|individu\\w*", "total\\w*|tout|all|altogether|ensemble", "nuits?|nuitees?|nights?|nightly")]
_CHAQUE = re.compile(r"\b(?:par|per|chaque|each|every|tous les|toutes les|a|/) ?(?:\d+ )?("+"|".join(w for g in F._PERS[:4] for w in g)+r")\b|\b(daily|quotidien\w*|weekly|hebdo\w*|monthly|mensu\w*|yearly|annuel\w*)\b|\b(?:par|chaque|each|every|per|a) (?:(trimestre|quarter)|(semestre))\b|\b(?:de l'|par |chaque |toutes les |every |each |per )(heure|heures|hour)\b|\b(?:par|chaque|toutes les|tous les|every|each|per) (nuits?|soirs?|nights?|evenings?)\b")
_RY = [re.compile(r"\b(?:trimest\w*|quarter(?:ly|s)?|(?:trois|3) mois|(?:three|3) months)\b"), re.compile(r"\b(?:semest\w*|(?:six|6) mois|(?:six|6) months)\b")]
def _rythme(M, T, K, TD):
    P = []; f = lambda V: {k for m in _CHAQUE.finditer(V.t) for k in range(4) if m[1] and m[1] in F._PERS[k] or m[2] and _DITPER[k].fullmatch(m[2])} | {8+k for m in _CHAQUE.finditer(V.t) for k in (0, 1) if m[3+k]} | {4 for m in _CHAQUE.finditer(V.t) if m[5]} | {7 for m in _CHAQUE.finditer(V.t) if m[6]}; a, b = f(M), f(T); dit = [re.compile(_DITPER[0].pattern+r"|\b(?:nuits?|soirs?|nights?|evenings?|matins?|mornings?)\b"), *_DITPER[1:7], re.compile(r"\b(?:nuits?|nights?|soirs?|evenings?|nightly|jours?|days?|daily|quotidien\w*|journali\w*)\b"), *_RY]
    if a and b and not a & b and not any(dit[k].search(M.t) for k in b) and not any(dit[k].search(T.t) for k in a): m = next(m for m in _CHAQUE.finditer(M.t)); P.append(m.span())
    for d in K:                                                                               # « 200 euros par mois » : le rythme est tombe
        if d.k == "nb" and d.force == "sur" and (k := F._per(M.L, d)) is not None and k != 6 and any(F.egal(d, e) for e in TD) and not _DITPER[k].search(T.t): P.append((d.i, min(len(M.t), d.j+14)))
    return P
_BORNEDIT = re.compile(r"\b(?:avant|before|apres|after|d'ici|tard|later|by|until|till|jusqu\w*|limit\w*|deadline|delai|echeance|due|depass\w*|exce\w*|max\w*|min\w*|moins|plus|least|most|under|over|up to|within|above|below|more|less|budget|plafon\w*|entre|between|from|partir|des|depuis|since|start\w*|inferieur\w*|superieur\w*|prior|peine|court\w*|short\w*|sous|top|than|ou|or)\b|[<>≤≥+]")
def _bornes(M, T, K, TD):
    """« avant jeudi » devenu « jeudi », « au moins 3 » devenu « 3 »."""
    P = []
    for d in K:
        if d.k not in ("nb", "h", "d", "j") or d.force != "sur" or (b := F._borne(M.L, d)) is None or b == 3 and _cherche(r"\bover $", M.t[:d.i]) and d.u and d.u[0] in ("duree", "age"): continue
        ici = [e for e in TD if F.egal(d, e)]
        if ici and len([k for k in K if F.egal(d, k)]) == 1 and not any(_BORNEDIT.search(re.sub(r"(?<=\d) ?min\b", " ", T.t[max(T.phrase(e.i)[0], e.i-45):min(len(T.t), e.j+30)]) if d.u and d.u[0] == "duree" else T.t[max(T.phrase(e.i)[0], e.i-45):min(len(T.t), e.j+30)]) for e in ici): P.append((max(0, d.i-14), d.j, franche(M, T, [(e.i,) for e in ici], d.i)))
    return P

# ---------- 6. seulement, sauf ----------
_SEUL = re.compile(r"\b(?:seulement|uniquement|exclusivement|only|solely|exclusively|rien que|(?<=mais )(?:que|ke)|(?<=ya )(?:que|ke)|(?<=y'a )(?:que|ke)|(?<=\bai )(?:que|ke))\b"); _SEULDIT = re.compile(r"\b(?:seule?s?|seulement|unique\w*|exclusi\w*|only|solely|juste|just|limit\w*|restrict\w*|alone|merely|rien|aucune?|pas|not|no|sans|without|except\w*|sauf|hors|hormis|single|ne|simple\w*|nothing|nobody|personne|max\w*|don't|dont|never|jamais|strict\w*|reserv\w*)\b|(?:\bne |n')[^.;,]{2,40} qu(?:e |')")
_PASSEUL = re.compile(r"\b(?:pas|non|not|the|if|les?|la|read|my|mon|ma|an) ?-?$|\b(?:si|if)\b"); _SAUF = re.compile(r"\b(?:sauf|a part|mis a part|excepte|hormis|hors(?! (?:d[eu']|des|ligne|taxes?|sujet|service|jeu|normes?|serie|saison|ht|commun|budget|prix|la loi|champ|piste|bord)\b)|except(?: for)?|apart from|other than|en dehors de|a l'exception d[eu])\b")
_SAUFDIT = re.compile(F._NEG.pattern+r"|\b(?:a part|excepte\w*|exception|hormis|apart|other|besides|en dehors|hors|excluding|exclud\w*|seule?s?|seulement|uniquement|only|ne|but)\b|\bn'")
_RESTE = re.compile(r"\b([a-z]{3,}) (?:que|ke) (?=(?:le|la|les|l'|un|une|des|du|de|mon|ma|mes|au|aux|en|pour|a|sur|dans|avec|chez|\w+$)\b)"); _PASQUE = S("plus moins aussi autant autre autres meme memes tel telle tels telles mieux pire parce alors afin pour avant apres sans lorsque ainsi tandis pendant depuis sauf dis dit dites dire est sont ete crois pense sais vois veux veut faut sur sure bien encore tant des puis pas ne")
def _ajoute(M, T, y):
    """« que l'orthographe » devenu « l'orthographe, la ponctuation et le style » : la liste s'est allongee."""
    m = _debute(r" ?(?:,|et|and|&) (?:(?:le|la|les|l'|du|de la|des|the|a|an|un|une|aussi|also) ?)*(?=[a-z])", T.t[y[1]:]); X = m and T.dans(y[1]+m.end(), y[1]+m.end()+3)
    return bool(X) and X[0][2] == "w" and nature(X[0][3]) and "noun" in nature(X[0][3]) and not M.a_(X[0])
def _seuls(M, T):
    P, Q = [], []
    for m in _SEUL.finditer(M.t):
        a, b = M.phrase(m.start())
        if _PASSEUL.search(M.t[max(a, m.start()-8):m.start()]) or _debute(r" (?:thing|one|problem|time|reason|way|if|si|when|quand|pas|not|because)\b", M.t[m.end():]): continue
        fin = next((x.start() for x in re.finditer(r"[,.;:\n]", M.c[m.end():b])), b-m.end())+m.end(); X = M.dans(m.end(), fin)[:2] or M.dans(max(a, m.start()-30), m.start())[-2:]
        if _debute(r" (?:(?:tout )?a la fin|at the (?:very )?end|then|after|once|ensuite|apres)\b", M.t[m.end():]): continue      # « et seulement a la fin » : un ordre, juge par les fleches
        if not X or X[0][2] == "v" and X[0][3].k == "nb": continue                            # « seulement 3 images » : 3 images, le compte y est
        Y = [T.a_(x) for x in X]
        if all(Y) and not any(_SEULDIT.search(T.t[slice(*T.phrase(y[0]))]) for y in Y[0]): P.append((*((m.start(), max(X[-1][1], m.end())) if X[0][0] > m.start() else (X[0][0], m.end())), franche(M, T, Y[0], m.start())))
    for m in _RESTE.finditer(M.t):                                                            # « traduis que les titres », « ouvert que le mercredi » : un que sans phrase derriere
        a, b = M.phrase(m.start()); fin = next((x.start() for x in re.finditer(r"[,.;:\n]|\b(?:et|mais|car|donc|si|quand)\b", M.c[m.end():b])), b-m.end())+m.end(); W = [w for w, i, _ in M.W if m.end() <= i < fin]; X = M.dans(m.end(), fin)[:1]
        if not X or X[0][2] == "v" and X[0][3].k == "nb" or m[1] in _PASQUE or not nature(m[1]) & {"verb", "adj"} or _cherche(r"\b(?:plus|moins|aussi|autant|si|tellement|mieux|meme|autre|tel\w*|pas|ne|n') ?(?:[a-z]+ )?$", M.t[max(a, m.start()-22):m.start()]): continue
        if any(w in _AUX and w not in ("a", "c", "ca") or w in _SUJETS and w not in ("le", "la", "les", "l") or "verb" in nature(w) and not nature(w) & {"noun", "adj", "name"} for w in W): continue
        if (Y := T.a_(X[0])) and not any(_nouveau(_SEULDIT, (z := T.t[slice(*T.phrase(y[0]))]), M) or _cherche(r"\bqu(?:e |')(?:[a-z']+ ){0,2}$", T.t[max(0, y[0]-22):y[0]]) for y in Y): P.append((m.start(1), X[0][1], franche(M, T, Y, m.start()) or any(_ajoute(M, T, y) for y in Y)))
    if not _SEULDIT.search(M.t) and not _TOUTSAUF.search(M.t) and not _cherche(r"\b(?:pa|que|qu|ke|k)\b", M.t):
        for m in _SEUL.finditer(T.t):
            if not _debute(r" (?:once|after|when|if|before|until|then|apres|une fois|quand|si|avant)\b", T.t[m.end():]) and (X := T.dans(m.end(), m.end()+30)[:1]) and M.a_(X[0]): Q.append((m.start(), X[0][1], litteral(M, T, *T.phrase(m.start()))))
    for m in _SAUF.finditer(M.t):
        if _debute(r" (?:si|if|quand|when|que|ca|that|this|entiere|erreur)\b", M.t[m.end():]) or _cherche(r"\b(?:un|une|to|a|texte|message|petit) $", M.t[:m.start()]): continue
        fin = next((x.start() for x in re.finditer(r"[,.;:\n]", M.c[m.end():])), len(M.c))+m.end(); X = [x for x in M.dans(m.end(), min(fin, m.end()+32)) if x[2] == "v" or "noun" in nature(x[3]) or not nature(x[3]) or x[3] in F.PRENOMS or x[3] in M.noms][:1]
        if not X: continue
        Y = T.a_(X[0])
        if Y and _signe(M.t[M.phrase(m.start())[0]:m.start()]) < 0 and all(_GARDER.search(T.t[T.phrase(y[0])[0]:y[0]]) and not _ZERO.search(T.t[T.phrase(y[0])[0]:y[0]]) for y in Y): continue      # « supprime tout sauf X » : « garde seulement X »
        if Y and not _ZERO.search(M.t[M.phrase(m.start())[0]:m.start()]) and all(_cherche(r"\b(?:seule?s?|seulement|uniquement|only) (?:(?:le|la|les|the|on|moins|under|de|d') ?){0,3}$", T.t[max(0, y[0]-30):y[0]]) or _debute(r" (?:only|seulement|uniquement)\b", T.t[y[1]:]) for y in Y): P.append((m.start(), X[0][1], True)); continue      # « tous sauf X » devenu « seulement X » ; « rien sauf X » le disait deja
        if Y and not any(_nouveau(_SAUFDIT, T.t[slice(*T.phrase(y[0]))], M) or _SAUF.search(T.t[slice(*T.phrase(y[0]))]) for y in Y) or not Y and X[0][2] == "w" and not _SAUFDIT.search(T.t): P.append((m.start(), X[0][1], (franche(M, T, Y, m.start()) or any(_cherche(r"\b(?:seule?s?|seulement|uniquement|only|just)(?: [a-z]+){0,3} $", T.t[max(0, y[0]-30):y[0]]) or _debute(r" (?:only|seulement|uniquement)\b", T.t[y[1]:]) or _cherche(r"\b(?:y compris|compris|including|included?|even|meme|aussi|also)\b", T.t[slice(*T.phrase(y[0]))]) for y in Y)) if Y else litteral(M, T, 0, len(T.t), m.start())))
    return P, Q
_MOINS = re.compile(r"\b(?:suppr\w*|delet\w*|remov\w*|enlev\w*|retir\w*|vir(?:e|er|ez)|effac\w*|eras\w*|jet(?:te|er|ez)|jette\w*|drop\w*|plant\w*|crash\w*|bug\w*|bloqu\w*|block\w*|interdi\w*|ban\w*|ignor\w*|occup\w*|busy|deteste\w*|hate\w*|clos\w*|cach\w*|masqu\w*|hid\w*)\b"); _PLUS = re.compile(r"\b(?:dispo\w*|libre\w*|ouvert\w*|available|free|open\w*|can|peu[xt]|possible|fonctionn\w*|march\w*|works?|working|viens|vient|come|coming)\b")
_ZERO = re.compile(r"\b(?:ne|pas|aucune?|rien|jamais|sans|no|not|never|nothing|without|nobody|personne|evit\w*|avoid\w*)\b|\bn'|n't\b"); _MAISPAS = re.compile(r"(?:,|\b(?:mais|but|et|and)) ?(?:pas|not) (?=(?:le|la|les|l'|on|the|en|au|aux|a|in|at|for|pour|avec|with|chez)\b)"); _TOUTSAUF = re.compile(r"\b(?:all|every\w*|any\w*|tous?|toute?s?)\b[^.;,]{0,24}\bbut(?= )")
def _signe(t):
    """Le sens d'une consigne : supprimer, planter, etre ferme, ou ne pas : moins ; deux moins font un plus."""
    return (-1 if _MOINS.search(t) or _MOLLE.search(t) else 1)*(-1 if _ZERO.search(t) else 1)
def _inversions(M, T):
    """« supprime tout sauf X » devenu « supprime uniquement X », et l'inverse : le meme geste, sur l'autre moitie."""
    P = []
    def paires(V, R): return [(m, x) for r in R for m in r.finditer(V.t) if (x := [y for y in V.dans(m.end(), m.end()+36) if y[3] not in _CEUX and not _cherche(r"[,.;:!?\n]", V.c[m.end():y[0]])][:2])]
    def seuls(V): return [(m, x) for m, x in paires(V, (_SEUL,)) if not _PASSEUL.search(V.t[max(0, m.start()-8):m.start()])]+[(m, x[-1:]) for m in _SEUL.finditer(V.t) if m[0] not in ("que", "ke") and _debute(r" ?(?:$|[.,;:!\n]|\b(?:car|because|et|and|since)\b)", V.t[m.end():]) and (x := V.dans(max(V.phrase(m.start())[0], m.start()-26), m.start()))]
    hors = (_SAUF, _MAISPAS, _TOUTSAUF)
    for f, g in ((lambda V: paires(V, hors), seuls), (seuls, lambda V: paires(V, hors))):
        A = f(M); B = g(T) if A else []
        for m, x in A:
            dit = lambda Z: any(pareil(p, q) for _, y in Z for p in x for q in y)
            if dit(g(M)) or dit(f(T)): continue
            for n, y in B:
                y = next((q for q in y if any(pareil(p, q) for p in x)), None)
                if not y: continue
                a, b = M.phrase(m.start())[0], T.phrase(n.start())[0]; u, v = M.t[max(a, m.start()-90):m.start()], T.t[max(b, n.start()-90):n.start()]
                if _signe(u) != _signe(v) or _ZERO.search(v) and not _ZERO.search(u): continue
                P.append((min(m.start(), x[0][0]), max(x[-1][1], m.end()), litteral(M, T, *T.phrase(y[0]), m.start()) or bool(_PLUS.search(v) and _PLUS.search(u) or _PLUS.search(v) and _signe(u) > 0))); break
    return P

# ---------- 7. si, peut-etre, une question ----------
_SUJ = r"(?:j'|c'|l'|(?:je|tu|il|elle|on|nous|vous|ils|elles|ca|ce|le|la|les|un|une|mon|ma|mes|ton|ta|tes|son|sa|ses|notre|nos|leur|leurs|quelqu'un|y|ya|y'a|jamais|i|you|he|she|it|we|they|the|a|an|my|your|his|her|our|their|there|that|this|someone|anyone|somebody|nobody|no) )"
_SI = re.compile(rf"(?<!\w)(?:(?:if (?!possible|not\b|so\b|needed|necessary|any\b|only\b|anything|applicable|ever\b)(?=[a-z]+ [a-z]))|(?:si|if) (?={_SUJ}|[a-z]+ (?:est|a|va|vient|veut|peut|dit|is|has|says?|comes?|can|does|n'))|s'(?=ils? )|unless |sauf si |a moins qu[e'] ?|au cas ou |in case |a condition qu[e'] ?|provided |tant qu[e'] ?|as long as )")
_SAVOIR = re.compile(r"\b(?:sais|sait|savoir|demand\w*|vois|voir|vu|regard\w*|verifi\w*|dis|dit|dire|ask\w*|know\w*|see|check\w*|wonder\w*|tell|sure|sur|comme|meme|even|as|what|et|and|pas|plus|not|idea|idee|comprend\w*|expliqu\w*|precis\w*|marre|important|tester?|find out|say|matter|confirm\w*|enfin|non|nan|ah|oh|bah|ben)(?:[ -](?:pas|moi|lui|leur|me|him|her|them))? $")
_POLISI = re.compile(r"(?:tu (?:peux|veux|as|sais)|vous (?:pouvez|voulez|avez)|ca (?:va|te)|c'est (?:possible|bon|ok)|you (?:can|could|want|like|don'?t mind|have|know|need)|it'?s (?:ok|possible|not too)|that'?s (?:ok|fine|possible)|je me trompe|i'm not|il (?:te|vous) plai\w*|il faut|besoin)\b")
_SIDIT = re.compile(r"\b(?:si|if|unless|sauf|cas|case|lorsqu\w*|quand|when\w*|should|condition\w*|pourvu|des que|once|tant que|as long as|selon|depend\w*|whether|sinon|otherwise|provided|suppos\w*|eventuel\w*|event|a moins|until|jusqu\w*|en l'absence|only|chaque fois|every time)\b|(?<!\w)s'(?=ils?\b)|\?")
_MEMESI = re.compile(r"\b(?:meme (?:si|s'|quand|sans)|even (?:if|when|though|without)|whether or not|regardless|no matter|dans tous les cas|quoi qu'il|peu importe)(?!\w)|\b(?:que|qu') ?[^.;,]{2,40}\b(?:ou (?:non|pas)|or not)\b")
def _coupee(V, i, maxi=60): m = _cherche(r"[,.;:!?\n]|\b(?:alors|then|donc|sinon|otherwise|or else)\b", V.c[i:i+maxi]); return i+(m.start() if m else maxi)
def _conditions(M, T):
    P, Q = [], []
    for m in _SI.finditer(M.t):
        i = m.end()
        if _debute(r"si (?=si )", m[0]+M.t[i:i+3]) or _cherche(r"\bsi $", M.t[:m.start()]) or _POLISI.match(M.t, i) or _SAVOIR.search(M.t[max(0, m.start()-24):m.start()]) and not _debute(r"sauf|a moins|unless|au cas|in case", m[0]): continue
        X = M.dans(i, _coupee(M, i))[:4]; Y = [y for y in map(T.a_, X) if y]
        if not X or M.t[M.phrase(i)[1]:][:1] == "?": continue
        F_ = {T.phrase(y[0]) for Z in Y for y in Z}; assez = len(Y) >= max(1, len(X)/2)
        if assez and not _MEMESI.search(M.t) and any(_MEMESI.search(T.t[a:b]) for a, b in F_): P.append((m.start(), X[-1][1])); continue      # « si » devenu « meme si » : la condition ne compte plus
        if assez and not any(_SIDIT.search(T.t[a:b]) or T.t[b:b+1] == "?" for a, b in F_):
            if not _NIER.search(M.t[m.end():X[-1][1]]) and all(_NIER.search(T.t[slice(*_proposition(T, y))]) for y in Y[0]): continue        # « si tu les effaces... » : le texte l'interdit deja
            P.append((m.start(), X[-1][1], all(litteral(M, T, a, b, m.start()) for a, b in F_)))
        elif len(X) > 1 and not Y and not _SIDIT.search(T.t): P.append((m.start(), X[-1][1], litteral(M, T, 0, len(T.t), m.start())))
    if not _SIDIT.search(M.t) and not _DOUTEDIT.search(M.t) and not _cherche(r"(?<!c')(?<!c )\best[- ]ce\b|\b(?:dois|puis|peux)[- ]je\b|\b(?:should|can|do|does|is|are|will) (?:i|we|it|this|that|they|he|she)\b", M.t):      # « est-ce que je dois » se redit « dis-moi si je dois »
        for m in _SI.finditer(T.t):
            if _SAVOIR.search(T.t[max(0, m.start()-24):m.start()]) or _POLISI.match(T.t, m.end()): continue
            X = T.dans(m.end(), _coupee(T, m.end()))[:3]
            if X and all(M.a_(x) for x in X): Q.append((m.start(), X[-1][1], litteral(M, T, *T.phrase(m.start()))))
    return P, Q
_DOUTE = re.compile(r"\b(?:peut[- ]?etre|ptet(?:re)?|probablement|sans doute|il parait|apparemment|maybe|perhaps|probably|possibly|apparently|might|pas sur(?! (?:le|la|les|l'|un|une|des|mon|ma|mes|ton|ta|son|sa|ce|cette|ces|[a-z]+er)\b)|not sure|il me semble|surement|certainement|likely|(je pense|jpense|je crois|jcrois|je suppose|i think|i guess|i suppose|i believe))\b")
_FAITCRU = re.compile(r" (?:que |qu'|ke |that )?(?!(?:je|j'|tu|on|i|we|you|c'est|ce serait|it'?s|the best)\b)(?!.{0,60}\b(?:should|devr\w*|faud\w*|faut|serai\w*|would|mieux|better|pourr\w*|could|need\w*|meilleur\w*|best|doi\w*|must|trop|too)\b)[a-z' ]{2,40}?(?: (?:a|ont|est|sont|has|have|is|are|was|were|did|vient|va|will|won't) |m'a |t'a |l'a |[a-z]{3,}ed\b)")
_CRUQUE = re.compile(r" (?:que |qu'|ke )(?!(?:je|j'|tu|on|c'est|ce serait|ca|le (?:mieux|plus|meilleur))\b)(?!.{0,60}\b(?:devr\w*|faud\w*|faut|serai\w*|mieux|pourr\w*|meilleur\w*|doi\w*|trop)\b)(?:[a-z]+|l'[a-z]+) [a-z]")
_CRUSUJ = re.compile(r" (?:that )?(?!(?:i|we|you|it|it's|the best)\b)(?!.{0,60}\b(?:should|would|could|better|need\w*|best|must|too)\b)")
def _faitcru(V, i):
    if _debute(r" (?:que |qu'|ke )?c'?est [^.,;]{2,24} (?:qui|ki|que) ", V.t[i:i+50]): return True      # « je crois que c'est Amandine qui l'apporte »
    if _FAITCRU.match(V.t, i) or _CRUQUE.match(V.t, i): return True
    return bool(_CRUSUJ.match(V.t, i)) and any(F.natures(w, "en") == {"verb"} and not w.endswith(("ing", "s")) and any(x != w and x != F._racine(w) for x in F._fiche(w, "en")[1]) for w, a, b in V.W if i+3 < a < i+36)
_DOUTEDIT = re.compile(r"\b(?:a priori|peut[- ]?etre|ptet(?:re)?|proba\w*|sans doute|parait|apparemment|apparently|maybe|perhaps|possib\w*|might|may|could|pourr\w*|devr\w*|should|sembl\w*|seems?|environ|about|around|approxim\w*|soupconn\w*|suspect\w*|suppos\w*|pens\w*|think|believe|crois|croit|imagin\w*|eventuel\w*|potenti\w*|certain\w*|sure?|surement|unsure|dout\w*|doubt|ou|or|si|if|whether|ideal\w*|prefer\w*|likely|vraisembl\w*|verifi\w*|check|confirm\w*|estim\w*|guess|say|dit|suggest\w*|envisag\w*|consider\w*|option\w*|hesit\w*|idea|idees?|par exemple|such as|comme|like|genre)\b|\?")
def _doutes(M, T):
    P, Q = [], []
    for m in _DOUTE.finditer(M.t):
        a, b = M.phrase(m.start()); f = _coupee(M, m.end(), 50); X = [x for x in M.dans(m.end(), min(b, f)) if x[3] not in _SANSTETE][:3]; ap = bool(X)
        if not X: X = [x for x in M.dans(max(a, m.start()-28), m.start())][-2:]
        if not X or M.t[b:b+1] == "?" or _debute(r" (?:[a-z]+ )?(?:we|i|ont?|je|tu|you) ?(?:\w*(?:rait|rais|rions|ould|oudl)|might)\b", M.t[m.end():]) or m[1] and ap and not any(x[2] == "v" for x in X) and not _faitcru(M, m.end()): continue      # « je pense faire un gateau » : une envie, pas un doute ; « je crois 6 », « il part mardi, je crois » : un doute
        if any(len(M.a_(x)) > 1 for x in X): continue
        Y = [T.a_(x) for x in X]
        u, v = min(m.start(), X[0][0])-14, max(X[-1][1], m.end())+14; loin = {z[0] for z in _DOUTEDIT.finditer(M.t)}-{z[0] for z in _DOUTEDIT.finditer(M.t[max(0, u):v])}      # « ou au syndic » : un « ou » dit pour autre chose n'excuse rien
        dit = lambda a, b: T.t[b:b+1] == "?" or any(z[0] not in loin for z in _DOUTEDIT.finditer(T.t[a:b]))
        if sum(map(bool, Y)) >= max(1, len(X)-1) and not any(dit(*T.phrase(y[0])) for Z in Y for y in Z): P.append((*((m.start(), max(X[-1][1], m.end())) if ap else (X[0][0], m.end())), all(franche(M, T, Z, m.start()) for Z in Y) and not any(z[0] not in M.mots and len(z[0]) > 2 for z in _DOUTEDIT.finditer(T.t))))
    if not _DOUTEDIT.search(M.t):
        for m in _DOUTE.finditer(T.t):
            if not m[1] and (X := T.dans(m.end(), m.end()+40)[:2]) and all(M.a_(x) for x in X): Q.append((m.start(), X[-1][1], litteral(M, T, *T.phrase(m.start()))))
    return P, Q
_POLI = re.compile(r"\b(?:(?:tu|vous|t'as|tu as) (?:peu[xt]|pouvez|pourrais|pourriez|sais|veux|aurais|as)|(?:peux|pourrais|pouvez|pourriez|veux|voulez|saurais|aurais)[- ](?:tu|vous)|(?:can|could|would|will) (?:you|u|we|i (?:get|have))|ca te dit|jpeux avoir|je peux avoir|on peut avoir|d'accord|ok)\b")
_DEMANDE = re.compile(r"\b(?:(?<!c')(?<!c )est[- ]ce|esk|dois[- ]je|puis[- ]je|faut[- ]il|[a-z]+-(?:je|il|elle|on|ils|elles)|should|do i|do we|does|did|is|are|was|were|will|can|could|may|comment|pourquoi|combien|quand|quel\w*|quoi|qui|how|why|what|when|where|who|which|(?:je|on|il|elle|ils|elles|ca|faut) (?!fau)[a-z]+|j[a-z]{3,}|c'?est)\b")
_INTERROGE = re.compile(r"\b(?:si|if|whether|(?<!c')(?<!c )est[- ]ce|comment|how|pourquoi|why|quel\w*|what|which|when|ou|where|combien|qui|who|expli\w*|expla\w*|dis|dites|tell|indiqu\w*|precis\w*|conseil\w*|advi[sc]e\w*|recommand\w*|recommend\w*|propos\w*|suggest\w*|sugger\w*|aide\w*|help\w*|demand\w*|ask\w*|savoir|know|question\w*|verifi\w*|check|evalu\w*|assess|compar\w*|donne\w*|give|list\w*|trouv\w*|find|calcul\w*|estim\w*|confirm\w*|decid\w*|chois\w*|choose|analy\w*|besoin|need|cherch\w*|look\w*|montr\w*|show|appren\w*|teach|learn|aimerais|voudrais|souhait\w*|would like|want|describe|decri\w*|determin\w*|identif\w*|define|defini\w*|cause|solution\w*|reason\w*|raison\w*|fix|corrig\w*|resou\w*|regl\w*|solve)\b|\?")
_OUINON = re.compile(r"\b(?:(?<!c')(?<!c )est[- ]ce (?:que (?:je dois|c'est|il faut|on doit|ca|c(?= (?:ok|bon|grave|dangereux|sur|safe|normal|legal|vrai)\b))|qu'il faut)|dois[- ]je|faut[- ]il|c'est (?:ok|bon|grave|dangereux|sur|safe) (?:de|si)|should (?:i|we|he|she|they)|(?:is|are) (?:it|this|that|they) (?:ok|okay|safe|bad|worth|legal|fine|dangerous|good|smart|normal|risky|healthy))\b")
_TRANCHE = re.compile(r"\b(?:si|if|whether|(?<!c')(?<!c )est[- ]ce|sure?|safe\w*|dang\w*|ris[kq]\w*|conseil\w*|advi[sc]e\w*|recomm\w*|sugg\w*|opinion|avis|verif\w*|check\w*|evalu\w*|assess\w*|compar\w*|confirm\w*|determin\w*|decid\w*|chois\w*|choos\w*|ok|okay|possib\w*|should|dois|doit|devr\w*|faut|necess\w*|legal\w*|permi\w*|pros|avantages?|better|mieux|best|worth|vaut|ou|or|pourquoi|why)\b|\?")
_MOTQ = re.compile(r"si|if|whether|(?<!c')(?<!c )est[- ]ce|comment|how|pourquoi|why|quel\w*|what|which|when|ou|where|combien|qui|who|\?")
_COMMENT = re.compile(r"\b(?:comment|how|steps?|etapes?|instructions?|procedure|guide|tuto\w*|methode|method|recette|recipe)\b")
def _questions(M, T):
    """Une question devenue un ordre ou une affirmation : « je dois vendre ma voiture ? » -> « Vends ma voiture »."""
    if not _COMMENT.search(M.t) and _COMMENT.search(T.t) and not any(m[0] not in M.mots and m[0] != "est ce" for m in _TRANCHE.finditer(T.t)):      # « est-ce sans danger de... ? » devenu « explique comment... » : la reponse est tenue pour acquise
        for m in _OUINON.finditer(M.t):
            a, b = M.phrase(m.start()); X = M.dans(m.end(), b); n = sum(bool(T.a_(x)) for x in X)
            if n and n >= .6*len(X): return [(m.start(), min(b, X[0][0]+55))]
    if any(_MOTQ.fullmatch(m[0]) or not any(meme(m[0], x) for x in M.mots) for m in _INTERROGE.finditer(T.t)): return []      # « need », « look » deja dans la question n'excusent rien
    for a, b in M.P:
        q = M.t[a:b]
        if M.t[b:b+1] != "?" and not _cherche(r"\b(?:(?<!c')(?<!c )est[- ]ce qu|dois[- ]je|puis[- ]je|should i|faut[- ]il)|^\W*(?:(?:so|and|hey|btw|ok) )?(?:(?:should|can|could|may) (?:i|we|my|the|he|she|they|it|this)|(?:do|does|did|is|are|was|were|will) (?:i|we|my|he|she|they|it|there|this))\b", q) or _POLI.search(q) or not _DEMANDE.search(q): continue
        X = M.dans(a, b); n = sum(bool(T.a_(x)) for x in X)
        if n and n >= .6*len(X): return [(X[0][0], min(b, X[0][0]+55))]
    return []

# ---------- 8. quoi a la place de quoi, d'ou et vers ou ----------
_FIN = r"[.;:!?\n()]"
_VCHANGE = r"(?:renam\w*|renomm\w*|remplac\w*|replac\w*|chang\w*|convert\w*|translat\w*|tradui\w*|swap\w*|switch\w*|transform\w*|deplac\w*|mov(?:e[ds]?|ing)|pass(?:e|er|ez)|troqu\w*|echang\w*|exchang\w*|trad(?:e|ed|ing)|migr\w*|transfer\w*|upgrad\w*|substitu\w*|cop(?:y|ie\w*))"
_CADRES = [re.compile(p) for p in (
    rf"\b(?:from|out of|de|du|des|d'|depuis) ?(?P<a>[^.,;:!?\n]{{1,40}}?) (?:and )?(?:to|into|onto|sur|a(?! la place| part| cote| cause)|au(?! lieu)|aux|vers|jusqu'a|jusqu'au|en|till|until) (?P<b>[^.;:!?,\n]{{1,40}})", rf"\b{_VCHANGE} (?P<a>[^.,;:!?\n]{{1,40}}?) (?:to|into|en|par|with|by|for|vers|contre) (?P<b>[^.;:!?,\n]{{1,40}})",
    r"\b(?:to|a|au|vers) (?P<b>[^.;:!?,\n]{1,30}?) (?:from|depuis) (?P<a>[^.;:!?,\n]{1,30})", r"(?P<b>[^.;:!?,\n]{2,40}),? ?(?:instead of|rather than|plutot que|plutot qu(?=')|au lieu d(?:es?|u|(?='))|a la place d(?:es?|u|(?='))|not|(?:et |mais )?(?:pas|non(?: pas)?))[ '](?P<a>[^.;:!?,\n]{2,40})",
    r"\b(?:pas|not|non pas) (?P<a>[^.;:!?\n]{2,30}?),? (?:mais|but) (?P<b>[^.;:!?,\n]{2,40})", r"\b(?:was|were|etait|used to be|avant c'etait) (?P<a>[^.;:!?\n]{1,30}?),? (?:make it|now|maintenant|mets|change (?:it )?to|on passe a|and now|et la) (?P<b>[^.;:!?,\n]{1,40})",
    r"(?P<b>[^.;:!?,\n]{2,30}) (?<!est )(?<!sont )(?<!sera )(?<!seront )(?<!soit )(?<!etre )(?<!ete )(?:remplace\w*|replaces?) (?!par\b|by\b)(?P<a>[^.;:!?,\n]{2,30})",
    r"(?P<a>[^.;:!?,\n]{2,40}?),? (?:(?:est|sont|sera|seront|soit|etre|is|are|be|been|was|were|gets?|getting) )?(?:(?:remplace|echange|change)e?s?|replaced|swapped|changed) (?:(?:a|au|aux|dans|sur|pour|at|on|in|for) [^.;:!?,\n]{2,24}? (?=par |by ))?(?:par|by|with|contre|en|to|for) (?P<b>[^.;:!?,\n]{2,40})")]      # le passif : « B est remplace par A »
_CORRIGE = re.compile(r""",? ?\b(?:(?:euh|ah|oh|uh|um|hmm|wait|attends|ben|enfin) ?,? ?)*(?:non(?! plus| pas)|nan|nope|no(?= (?:wait|sorry|actually|make|i mean|not|"""+"|".join(F._COUL)+r""")\b)|wait(?=,? no\b)|sorry|pardon|oups+|oops+|enfin|i mean|actually|finalement|en fait|scratch that)(?:[ ,]+(?:wait|attends|pardon|sorry|euh|uh|actually|plutot|en fait|non|no|i mean|make it|mets|enfin|finalement|c'est|hold on))*\b[ ,]*""")
def _corrections(V):
    """[(ce qui est abandonne, ce qui le remplace, debut, fin)] : « en vert non attends en bleu ». Un choix lui-meme abandonne plus loin ne compte pas."""
    if ("_", "corr") in V._c: return V._c["_", "corr"]
    R = []
    for m in _CORRIGE.finditer(V.c):
        if (z := F._INV.search(V.t, m.start())) and z.start() < m.end()+4: continue             # « 12 grands et 7 petits, i mean the other way round » : un echange, juge ailleurs
        a = [x for x in V.dans(max(0, m.start()-30), m.start()) if not _cherche(r"[.;:!?\n]", V.c[x[1]:m.start()])][-3:]; b = [x for x in V.dans(m.end(), m.end()+34) if not _cherche(r"[.;:!?,\n]", V.c[m.end():x[0]])][:3]
        cale = {y[3] for y in b if y[2] == "w" and any(pareil(x, y) for x in a)}; a, b = [x for x in a if not any(pareil(x, y) for y in b)][-1:], [y for y in b if not any(pareil(x, y) for x in a)][:1]
        if b and any(w not in cale and w not in _LIEN and w not in F._ART for w, *_ in V.W[bisect_left(V.dw, m.end()):bisect_left(V.dw, b[0][0])]) or b and _cherche(r"\b(?:je|j|tu|il|elle|on|i|you|he|she|it|we|they|qui|que|who) ", V.t[m.end():b[0][0]]): continue      # « une appli de recettes nan une appli de courses » : recettes, courses
        nom = lambda x: x[2] == "w" and x[3] not in _CEUX and not F._INV.search(x[3]) and x[3] not in ("way", "round", "around", "contraire", "inverse", "opposite") and "preposition" not in nature(x[3]) and "prep" not in nature(x[3]) and ("noun" in nature(x[3]) and x[3] not in _SANSTETE or x[3] in F._COUL)
        if a and b and "\x02" not in V.c[a[0][1]:b[0][0]] and m.start()-a[0][1] < 14 and nom(a[0]) and nom(b[0]) and not pareil(a[0], b[0]) and (a[0][3] in F._COUL) == (b[0][3] in F._COUL): R.append((a, b, a[0][0], b[0][1]))
    R = [z for z in R if not any(pareil(z[1][0], y[0][0]) for y in R)]; V._c["_", "corr"] = R; return R
_ORDRES = [re.compile(p) for p in (r"(?P<a>[^.;:!?,\n]{2,40}) (?:d'abord|first|en premier),? (?:and |et |puis |then )?(?P<b>[^.;:!?,\n]{2,40}?) (?:apres|after|ensuite|afterwards|last|en dernier)(?= ?(?:$|[.,;:!?\n]))", r"(?P<a>[^.;:!?,\n]{2,40}) (?:d'abord|first|en premier),? (?:and |et )?(?:then|puis|ensuite|apres) (?P<b>[^.;:!?,\n]{2,40})", r"\b(?:d'?abord|first|en premier|commence\w* par) (?P<a>[^.;:!?\n]{2,50}?)[, ]+(?:et |and )?(?:puis|ensuite|apres|then|after that|afterwards) (?P<b>[^.;:!?,\n]{2,40})", r"(?P<a>[^.;:!?,\n]{2,40}) (?:avant|before) (?P<b>[^.;:!?,\n]{2,40})",
    r"(?:^|[.;:!?\n] ?)(?:avant|before) (?P<b>[^.;:!?,\n]{2,40}), ?(?P<a>[^.;:!?,\n]{2,40})", r"(?:^|[.;:!?\n] ?)(?:apres|after|une fois|once) (?P<a>[^.;:!?,\n]{2,40}), ?(?P<b>[^.;:!?,\n]{2,40})", r"(?:^|[.;:!?\n])(?!(?:.{0,40}\b(?:si|if|d'abord|first)\b)) ?(?P<a>[^.;:!?\n]{2,60}?),? (?:et |and )?(?:puis|ensuite|then) (?P<b>[^.;:!?,\n]{2,50})")]
_LGS = {w for g in F._LANGS for w in g}
def _cadres(V):
    """[(ce qu'on quitte, ce qu'on prend, debut, fin)] : « de A a B », « remplace A par B », « B au lieu de A », « B, pas A » disent la meme fleche."""
    if ("_", "cadres") in V._c: return V._c["_", "cadres"]
    R = []
    for n, r in enumerate(_CADRES):
        p = 0
        while (m := r.search(V.c, p)):
            p = m.start()+1 if n in (0, 1) else max(m.start()+1, m.start("a") if n == 3 else m.end())
            b = V.dans(*m.span("b")); a = V.dans(*m.span("a")); a = a[-3:] if n in (0, 1, 5, 7) else a[:3]; b = b[-3:] if n in (3, 6) else b[:3]
            if n < 2 and (z := _cherche(r"\b(?:from|depuis|out of)\b", V.c[m.start("b"):m.end("b")])): b = [y for y in b if y[0] < m.start("b")+z.start()]      # « copies the photos to the drive from my phone »
            if n == 0: b = b[:2]
            if n in (6, 7):                                                                   # « dire que Malik remplace Sonia jeudi » : les deux noms, rien de la phrase autour
                k, g = ("b", "a") if n == 6 else ("a", "b"); d = max((z.end() for z in _PROP.finditer(V.c, *m.span(k))), default=m.start(k)); av, ap = [x for x in V.dans(*m.span(k)) if x[0] >= d][-2:], V.dans(m.start(g), min((z.start() for z in _PROP.finditer(V.c, *m.span(g))), default=m.end(g)))[:2]; a, b = (ap, av) if n == 6 else (av, ap)
            if n == 3 and (w := _cherche(r"([a-z]+) ?,? ?(?:pas|not)$", V.t[:m.start("a")].rstrip())) and (w[1] in _AUX or "verb" in nature(w[1]) and "noun" not in nature(w[1])): continue      # « ils ont pas les colonnes » : une negation, pas un choix
            a, b = [x for x in a if not any(pareil(x, y) for y in b)], [y for y in b if not any(pareil(x, y) for x in a)]
            if n == 3 and V.oral and a and _entier(r"\W*(?:non|nan)\W*", V.t[m.end("b"):m.start("a")]): continue      # « place du marche non pardon sur le parking » : un changement d'avis, pas « B et non A »
            if n == 7: n_ = 1
            else: n_ = n
            if a and b: R.append((a, b, m.start(), m.end(), n_))
            if len(R) > 60: break
    for x, l, y in zip(V.W, V.W[1:], V.W[2:]):                                            # « i want english to spanish »
        if x[0] in _LGS and y[0] in _LGS and l[0] in ("to", "into", "vers", "en"): R.append(([(x[1], x[2], "w", x[0])], [(y[1], y[2], "w", y[0])], x[1], y[2], 7))
    if V.oral: R += [(a, b, i, j, 3) for a, b, i, j in _corrections(V)]
    for x, y in zip(V.W, V.W[1:]):                                                        # « lyon paris le 12 » : le depart d'abord
        if x[0] in F.VILLES and y[0] in F.VILLES and _entier(r" ?(?:-|>|->|→| ) ?", V.t[x[2]:y[1]]): R.append(([(x[1], x[2], "w", x[0])], [(y[1], y[2], "w", y[0])], x[1], y[2], 7))
    for n, r in enumerate(_ORDRES):
        for m in r.finditer(V.c):
            a, b = V.dans(*m.span("a")), V.dans(*m.span("b")); a = a[:2] if n in (2, 5) else a[-4:] if n == 6 else a[-2:]; b = b[:3 if n == 6 else 2] if n else b[-2:]; a, b = [x for x in a if not any(pareil(x, y) for y in b)], [y for y in b if not any(pareil(x, y) for x in a)]
            if a and b: R.append((a, b, m.start(), m.end(), 8))
    V._c["_", "cadres"] = R; return R
def _fleches(M, T):
    P = []; A = _cadres(M); tout = _cadres(T) if A else []; dit = lambda x, L: any(pareil(x, y) for y in L)
    for a, b, i, j, n in A:
        B = [z for z in tout if not (n in (0, 2, 7) and z[4] in (3, 4) or n in (3, 4) and z[4] in (0, 2, 7) or (n == 8) != (z[4] == 8))]      # un trajet ne se compare pas a un choix
        for x in a:
            for y in b:
                if pareil(x, y): continue
                if any(dit(x, d) and dit(y, c) and not dit(x, c) and not dit(y, d) for c, d, *_ in B) and not any(dit(x, c) and dit(y, d) for c, d, *_ in B) and not any(dit(x, d) and dit(y, c) for c, d, *_ in A): P.append((min(x[0], y[0], i if n < 3 else 9**9), max(x[1], y[1]))); break
            else: continue
            break
    return P

_QUAND = (re.compile(r"\b(?:avant (?:que |qu'|de |d')?|before )"), re.compile(r"\b(?:apres (?:que |qu'|avoir |etre )?|after |une fois |once |des que |des qu'|as soon as )"), re.compile(r"\b(?:quand |when |lorsqu(?:e |')|whenever )"), re.compile(r"\b(?:pendant |durant |during |while )"))
_OPPOSE = {0: {1, 2, 3}, 1: {0, 3}, 2: {0}, 3: {0, 1}}
def _temps(M, T):
    """« avant que je parte » devenu « quand je serai parti » : la meme idee, de l'autre cote du temps."""
    def places(V): return [(k, m.start(), X) for k, r in enumerate(_QUAND) for m in r.finditer(V.t) if (X := [x for x in V.dans(m.end(), _coupee(V, m.end(), 44)) if x[2] == "w" and x[3] not in _AUX][:3])]
    A = places(M); B = places(T) if A else []; P = []
    for k, i, X in A:
        dit = lambda Z: {q for q, _, Y in Z if sum(any(pareil(x, y) for y in Y) for x in X) >= max(1, len(X)-1)}
        a, b = dit(A), dit(B)
        if a == {k} and b and b <= _OPPOSE[k]:
            z = next(z for z in B if z[0] in b and any(pareil(x, y) for x in X for y in z[2]))
            P.append((i, X[-1][1], bool(_ZERO.search(T.t[slice(*T.phrase(z[1]))])) == bool(_ZERO.search(re.sub(r"\b(?:pas|not) (?=avant|apres|before|after|pendant|during)", "", M.t[slice(*M.phrase(i))])))))
    return P

# ---------- 9. qui fait quoi a qui ----------
_JE = S("je j i"); _MOI = S("me m moi"); _TU = S("tu t you u"); _TOI = S("te toi you"); _LUI3 = S("il elle he she lui him her ils elles they them leur"); _BE = S("est sont etait etaient sera seront ete is are was were been be being fut suis"); _SAUTE = S("ne n pas plus jamais ont avons avez aviez avions a as ai avait va vont will would has have had can could should peut peux peuvent pouvons pouvez pourra veut doit dois doivent devrait must also just aussi deja toujours really actually vraiment encore did does do y en se s")
_CLITIQUE = S("me m te t lui leur"); _MUTUEL = S("rencontrer meet epouser marier marry ressembler jouer play parler talk partager share affronter embrasser kiss hug correspondre equivaloir etre avoir faire pouvoir aller be have do"); _SEULS = S("changer change augmenter baisser increase decrease ouvrir fermer open close commencer start finir end casser break tourner turn bouger move grow cuire cook demarrer couter cost aligner match")
_NOUS = S("nous on we us")
def _qui(w): return "4" if w in _NOUS else "2" if w == "vous" else "1" if w in _JE or w in _MOI else "2" if w in _TU or w in _TOI else "3" if w in _LUI3 else w
def _nomme(w): return w in F.PRENOMS or w in F.VILLES or "noun" in nature(w) or not nature(w)
_PLUSQUE = re.compile(r"\b(?:(plus|moins|more|less)(?: ([a-z]+)(?: [a-z]+)?)? (?:que|qu|than)|([a-z]{2,}er) than)\b")
def _comparaisons(V):
    """« A est moins cher que B » et « B est plus cher que A » : la meme fleche. Le compare est le nom qui suit le dernier determinant ; a defaut le mot le plus proche."""
    R = []
    for m in _PLUSQUE.finditer(V.t):
        a, b = V.phrase(m.start()); G = max((g.end() for g in re.finditer(r"[,;]|\b(?:mais|but|et|and|que|that|because|car)\b", V.t[a:m.start()])), default=0)+a
        nom = lambda w: w[0] not in VIDES and _nomme(w[0]); X = [(k, w) for k, w in enumerate(V.W) if G <= w[1] < m.start() and nom(w)]; Y = [w for w in V.W if m.end() <= w[1] < min(b, m.end()+26) and nom(w)][:1]
        if not X or not Y: continue
        x = next((w for k, w in reversed(X) if w[0] in F.PRENOMS or w[0] in V.noms or k and V.W[k-1][0] in F._ART and V.W[k-1][0] not in ("je", "j", "tu", "il", "elle", "on", "i", "you", "he", "she", "it", "we", "they", "a", "to")), X[-1][1]); q = m[2] or m[3] or ""; sens = m[1] in ("moins", "less")
        for l in sorted(lemmes(q)) if q else (): 
            if (c := next(((n, c) for n, c in _COTE.get(l, ()) if OPP[n][0] == "voisin"), None)): q = "%d" % c[0]; sens ^= bool(c[1]); break
        R.append(("<"+q, *((Y[0][0], {x[0]}) if sens else (x[0], {Y[0][0]})), x[1]+22, max(Y[0][2], m.end())))
    return R
def _roles(V):
    """[(verbe, sujet, {objets}, debut, fin)], proposition par proposition. Au passif (« est paye par »), on remet dans l'ordre."""
    if ("_", "roles") in V._c: return V._c["_", "roles"]
    R = []; nom = V.noms; Z_ = V._c["_", "sujets"] = []
    for a, b in V.segments(_PROP):
        W = V.W[bisect_left(V.dw, a):bisect_left(V.dw, b)]; qui = bool(_cherche(r"\b(?:qui|ki|who) ?$", V.t[max(0, a-5):a+1])); z = bisect_left(V.dw, a)
        que = V.W[z-2][0] if z > 1 and V.W[z-1][0] in ("que", "qu", "whom") and V.W[z-2][0] not in VIDES and (V.W[z-2][0] in F.PRENOMS or V.W[z-2][0] in nom or z > 2 and V.W[z-3][0] in F._ART and "noun" in nature(V.W[z-2][0])) else None      # « Karim, que mon chef a licencie » : l'objet est avant le que
        for k, (w, i, j) in enumerate(W):
            if not k and not qui or w in nom or w == "par" or w in _SAUTE or w in _BE or w in _LUI3 or w in _MOI or len(w) < 3 or "verb" not in nature(w) or lemmes(w) & _MUTUEL: continue
            seul = lemmes(w) & _SEULS and (not k or W[k-1][0]) not in ("a", "ont", "has", "have", "avait", "had")      # « ouvrir », « cook » : sans objet, seul son sujet compte
            if w in ("doit", "dois", "doivent", "devait") and k+1 < len(W) and _cherche(r"(?:er|ir|re|oir)$", W[k+1][0]): continue
            O = set(); q = k-1; etre = False
            while q >= 0 and (V.oral and q == k-1 and W[q][0] in ("ma", "ta") and (q == 0 or W[q-1][0] in _LUI3 or _nomme(W[q-1][0])) or W[q][0] in _SAUTE or W[q][0] in _CLITIQUE or W[q][0] in _BE or W[q][0] in ("le", "la", "les", "l") and q and W[q-1][0] not in _SAUTE or W[q][0] in ("nous", "vous") and q and W[q-1][0] not in _SAUTE and (W[q-1][0] in _LUI3 or W[q-1][0] in _TU or W[q-1][0] not in VIDES and _nomme(W[q-1][0]))):
                if W[q][0] in _CLITIQUE or W[q][0] in ("nous", "vous"): O.add(_qui(W[q][0]))
                elif V.oral and W[q][0] in ("ma", "ta"): O.add("1" if W[q][0] == "ma" else "2")      # « l'autre ki ma grille » : m'a
                elif W[q][0] == "l" and W[q+1][0] in ("a", "ont", "avait", "avaient", "aurait"): O.add("lui")      # « mon fils l'a grondee »
                etre = etre or W[q][0] in _BE; q -= 1
            if q < 0:                                                                         # « c'est Malik qui a casse la vitre » : le sujet est avant le qui
                z = next((n for n, x in enumerate(V.W) if x[1] == W[0][1]), 0)
                if z < 2 or V.W[z-1][0] not in ("qui", "ki", "who") or not _cherche(r"(?:^|\W)(?:c'?est|c|it'?s|it is|is|est[- ]ce)(?: [a-z]+(?:ment|ly))? (?:(?:le|la|les|the|my|mon|ma) |l')?$", V.t[max(0, V.W[z-2][1]-28):V.W[z-2][1]]): continue
                s = V.W[z-2][0]
            else:
                while q > 1 and (W[q-1][0] in ("de", "du", "d", "des", "of") or q > 2 and W[q-1][0] in F._ART and W[q-2][0] in ("de", "d", "of")) and W[z := q-(2 if W[q-1][0] in ("de", "du", "d", "des", "of") else 3)][0] not in VIDES and "noun" in nature(W[z][0]): q = z      # « le voisin du dessus a inonde » : le voisin
                s = W[q][0]
                if s in ("il", "elle", "ils", "elles", "he", "she") and q and W[q-1][0] not in VIDES and _nomme(W[q-1][0]): s = W[q-1][0]      # « mon ex il m'a pique » : le sujet dit deux fois
            if s in _JE or s in _TU or s in _LUI3 or s in _NOUS or s == "vous": s = _qui(s)
            elif s in F._ART or s in VIDES or not (s in nom or _nomme(s)) or q and s not in nom and (any(OPP[n][0] == "voisin" for n, _ in _COTE.get(s, ())) or s in F._COUL) and "noun" in nature(w) and W[q-1][0] in F._ART: continue      # « the new plan » : un nom, pas un verbe
            ap = W[k+1:k+9]; par = next((n for n, x in enumerate(ap[:6] if etre else ap[:1]) if x[0] in ("par", "by")), None); actif = etre and w[-3:] == "ing"; etre = etre and not actif or par == 0 and w[-2:] == "ed"      # « est remplace a la caisse par Nadia », « covered by the warranty » ; « Ben is cooking » : c'est Ben qui agit
            if not etre: Z_.append((w, s, next((_POSS[x[0]] for x in ap[:3] if x[0] in _POSS), ""), i, j))
            if seul: continue
            if etre:
                if par is None: continue
                x = next((x[0] for x in ap[par+1:] if x[0] not in VIDES and _nomme(x[0])), None)
                if x: R.append((w, x, {s}, i, j))
                continue
            for n, x in enumerate(ap):
                if x[0] in ("avec", "with", "comme", "like", "chez", "dans", "in", "sur", "on"): break
                if x[0] in _MOI or x[0] in ("him", "her", "them", "you", "toi", "lui", "elle", "nous", "vous", "us") : O.add(_qui(x[0]))
                elif x[0] in ("mon", "ma", "mes", "my"): O.add("1")                            # « il a inonde ma cuisine » : c'est moi qui subis
                elif x[0] not in VIDES and (x[0] in nom or _nomme(x[0])): O.add(x[0])
            if que and que != s: O.add(que)
            if O: R.append((w, s, O, i, max([j]+[x[2] for x in ap if x[0] in O])))
    R += _comparaisons(V)
    V._c["_", "roles"] = R; return R
_POSS = {w: n for n, L in (("1", "mon ma mes my notre nos our"), ("3", "son sa ses leur leurs his her their")) for w in L.split()}
def _sujets_echanges(M, T):
    """« Ben is cooking and Zoe is setting the table » rendu « Zoe is cooking and Ben... » : deux sujets, deux verbes, chacun a pris le verbe de l'autre. « si elle peut arroser nos plantes » rendu « si nous pouvons arroser ses plantes » : le sujet et le possessif ont tourne ensemble."""
    _roles(M), _roles(T); A, B = M._c["_", "sujets"], T._c["_", "sujets"]; P = []; eg = lambda x, y: x == y or len(x) > 1 and len(y) > 1 and meme(x, y); la = lambda L, v, s: any(eg(s, z[1]) and meme(v, z[0]) for z in L)
    for n, (v, s, p, i, j) in enumerate(A):
        for u, z, _, _, g in A[n+1:]:
            if {s, z} & {"2", "3", "4", "lui"} or eg(s, z) or meme(u, v): continue
            if la(B, v, z) and la(B, u, s) and not la(B, v, s) and not la(B, u, z) and not la(A, v, z) and not la(A, u, s): P.append((i, g))
        S_ = "3" if s == "3" or len(s) > 1 and (s in F.PRENOMS or s in M.noms) else "1" if s in "14" else ""
        if p and S_ and p != S_ and sum(meme(v, z[0]) for z in A) == 1 and len(C := [z for z in B if meme(v, z[0])]) == 1 and C[0][2] == S_ and ("1" if C[0][1] in ("1", "4") else "3" if C[0][1] == "3" or len(C[0][1]) > 1 else "") == p: P.append((i, j+12))
    return [(max(0, i-22), min(j, len(M.t))) for i, j in P[:1]]
def _porteurs(M, T):
    """« Lina est allergique aux arachides, Sam ne mange pas de porc » dont les deux noms ont tourne ; « Nino est allergique » donne a Alma. Un mot dit une seule fois des deux cotes garde le nom qui le precede de pres."""
    N = {w for V in (M, T) for w in V.mots if w in F.PRENOMS or w in V.noms} | {w for w, i, j in T.W if T.L.x[i].isupper() and j-i > 2 and not F.connu(w)}
    def lire(V):
        D = {}; C = {}
        for a, b in V.P:
            nom = None
            for w, i, j in V.W:
                if not a <= i < b: continue
                if w in N: nom = (w, i)
                elif w not in VIDES and len(w) > 2:
                    C[w] = C.get(w, 0)+1; D[w] = (nom[0] if nom and i-nom[1] <= 60 else None, i, j, (a, b))
        return {w: v for w, v in D.items() if C[w] == 1}
    A, B = lire(M), lire(T); G = {}
    for w, (p, i, j, _) in A.items():
        q = B.get(w)
        if p and q and q[0] and q[0] != p and not any(x == p and max(q[3][0], q[1]-60) <= u < q[1] for x, u, _ in T.W if not _cherche(r"[,;:]| (?:et|and) ", T.t[u:q[1]])): G.setdefault((p, q[0]), []).append((i, j))
    return [(max(0, min(x[0] for x in L)-22), max(x[1] for x in L)) for L in G.values() if len(L) > 1 and any(_SANTE.match(M.t[i:j]) for i, j in L)][:1]      # la sante seulement : ailleurs, une phrase tournee au passif ferait une fausse note
_SANTE = re.compile(r"(?:allerg|intoleran|diabet|cardiaq|asthm|epilep|enceinte|pregnan|celiac|coeliaq|vegeta|vegan|vaccin|insulin|arachid|cacahu|peanut|noix|nuts?$|oeuf|eggs?$|lactose|gluten|crevette|shellfish|penicill|medic|cachet|comprim|pilule|pills?$|tablet|dose|sirop|syrup|gouttes?$|drops?$|antibio|inject|piqure|warfarin|metformin|ibuprof|doliprane|paracet|aspirin)")
def _roles_inverses(M, T):
    P = []; M.noms = T.noms = M.noms | T.noms; A = _roles(M); B = _roles(T) if A else []
    pers = lambda x: x in F.PRENOMS or not nature(x) or x in M.noms
    eg = lambda x, y: x == y or "lui" in (x, y) and len(x) > 1 < len(y) or x == "3" and pers(y) or y == "3" and pers(x) or len(x) > 1 and len(y) > 1 and meme(x, y)
    for v, s, O, i, j in A:
        C = [(z, Z) for u, z, Z, *_ in B if (v == u if "<" in (v[0], u[0]) else meme(v, u))]
        if not C or any(eg(s, z) for z, _ in C): continue
        for z, Z in C:
            if any(eg(z, o) for o in O) and any(eg(s, o) for o in Z) and not any(meme(v, u) and eg(z, q) for u, q, *_ in A): P.append((i, j, s)); break
    return [(max(0, i-22), j) for i, j, _ in P]

# ---------- 10. quelle valeur va avec quoi ----------
def _contextes(V, k):
    """[(ancre, [ce qui l'accompagne])] pour une nature : jour, heure, nombre, nom... Un mot coince entre deux ancres sans ponctuation ne compte que s'il est colle a la premiere."""
    if ("x", k) in V._c: return V._c["x", k]
    noms = [(d.i, d.j, "n", d) for d in V.L.D if d.k == "nom"] if k == "nom" else [(i, j, "n", F.Dire("coul", F._COUL[w], i, j)) for w, i, j in V.W if w in F._COUL] if k == "coul" else []; R = []; pris = {(x[0]) for x in noms}
    for a, b in V.segments():
        I = V.dans(a, b); A = [x for x in noms if a <= x[0] < b] if k in ("nom", "coul") else [x for x in I if x[2] == "v" and x[3].k == k and x[3].force != "mou"]
        if not A: continue
        X = [x for x in I if x not in A and x[0] not in pris]; tete = not X or A[0][0] < X[0][0]
        for n, y in enumerate(A):
            av = A[n-1][1] if n else a; ap = A[n+1][0] if n+1 < len(A) else b; G = [x for x in X if av <= x[0] < y[0]]; D = [x for x in X if y[1] <= x[0] < ap]
            if n and G: G = G if not tete and len(G) == 1 and False else []
            if n+1 < len(A) and D: D = D[:2] if tete else D[:1] if len(D) > 1 and D[0][0]-y[1] < 2 else []
            R.append((y, G+D))
    V._c["x", k] = R; return R
def _croises(M, T):
    """« lundi 14 h, mardi 16 h » devenu « lundi 16 h, mardi 14 h » ; « Paul le pain, Lea le vin » echanges. Rien ne tient a sa place, et tout tient a la place de l'autre."""
    P = []
    for k in ("j", "h", "d", "nb", "nom", "coul"):
        A = _contextes(M, k)
        if len(A) < 2: continue
        B = _contextes(T, k)
        if len(B) < 2: continue
        eg = lambda x, y: F.egal(x[3], y[3]); G = []
        for y, c in A:
            if y[3].force in ("abandonne", "doute"): continue
            g = next((g for g in G if eg(g[0], y)), None)
            if g: g[1].extend(c)
            else: G.append([y, list(c), [x for z, q in B if eg(y, z) for x in q]])
        for n, (y, cy, ty) in enumerate(G[:12]):
            for z, cz, tz in G[n+1:12]:
                if k == "nom" and not _COUPE.search(M.c, y[1], z[0]) or k == "coul" and _cherche(rf"\b{F._R}\b", M.t[min(y[1], z[1]):max(y[0], z[0])]) or not (any(eg(y, q) for q, _ in B) and any(eg(z, q) for q, _ in B)) or k == "nb" and not F._unites_ok(y[3].u, z[3].u): continue
                y1 = [x for x in cy if not any(pareil(x, q) for q in cz)]; z1 = [x for x in cz if not any(pareil(x, q) for q in cy)]; y2 = [x for x in ty if not any(pareil(x, q) for q in tz)]; z2 = [x for x in tz if not any(pareil(x, q) for q in ty)]
                nb = lambda X, Y: sum(any(pareil(x, q) for q in Y) for x in X); u, w = nb(y1, z2), nb(z1, y2)
                if u+w > 1 and not nb(y1, y2) and not nb(z1, z2): P.append((y[0], z[1]))
    return P

def _echange(M, T):
    """« passe sur mac mais echoue sur windows » : deux propositions voisines, chacune a garde un morceau et donne l'autre."""
    f = lambda V: [X for a, b in V.segments() if (X := V.dans(a, b))]
    A, B = f(M), f(T); ou = {}
    for n, X in enumerate(B):
        for x in X: ou.setdefault((x[0], x[1]), n)
    P = []
    for X, Y in zip(A, A[1:]):
        if len(X) < 2 or len(Y) < 2 or Y[0][0]-X[-1][1] > 12: continue
        g = lambda Z: [(ou[(t[0][0], t[0][1])], x) for x in Z if len(M.a_(x)) == 1 and len(t := T.a_(x)) == 1]
        u, v = g(X), g(Y); U, V = {n for n, _ in u}, {n for n, _ in v}
        if len(U) != 2 or U != V or max(U)-min(U) != 1: continue
        for t in U:                                                                           # un seul morceau passe de chaque cote, et de meme nature : sinon la phrase est seulement rangee autrement
            x, y = [z for n, z in u if n != t], [z for n, z in v if n == t]
            if len(x) == len(y) == 1 and x[0][2] == y[0][2] and (x[0][3].k == y[0][3].k if x[0][2] == "v" else ("noun" in nature(x[0][3])) == ("noun" in nature(y[0][3]))): P.append((X[0][0], Y[-1][1], litteral(M, T, B[t] [0][0], B[t][-1][1], X[0][0]))); break
    return P

# ---------- 11. le second terme d'une paire ----------
_ET = re.compile(r"\b(?:et|and|ainsi que|as well as)\b|,(?= (?:un|une|le|la|les|des|du|de la|l'|a|an|the|my|mon|ma|mes) ?)"); _BORD = re.compile(r"[,.;:!?\n()]|\b(?:et|and|mais|but|pour|for|qui|that|que|si|if|dans|in|car(?= (?:je|tu|il|elle|on|nous|vous|ils|elles|le|la|les|un|une|mon|ma|mes|son|sa|ses|notre|nos|leur|ce|ca|y|cette)\b| [jcl]')|because|avec|with|donc|so|sur|on|ou|or|to|je|j|i|il|elle|on|he|she|it|we|they|est|is|are|sont|a|quand|when)\b")
def _paires(M, T):
    """« le jardinage et les romans » devenu « le jardinage » : le voisin est la, l'autre a disparu, et aucun mot nouveau n'a pris sa place dans la phrase."""
    P = []
    for m in _ET.finditer(M.c):
        i = m.end(); b = _BORD.search(M.c, i+1)
        if b and b[0] in ("a", "est", "is", "are", "sont", "il", "elle", "he", "she", "on", "i", "je", "j", "qui", "we", "they", "it"): continue      # « , la prof a dit » : une phrase, pas un terme
        b = b.start() if b else len(M.c); Y = M.dans(i, b)
        if not Y or len(Y) > 3 or any(y[2] == "v" for y in Y) or not all(F.connu(y[3]) for y in Y) or "noun" not in nature(Y[0][3]) or M.t[b:b+1] == "?" or Y[0][3] in _SANSTETE or Y[0][3] in F._PASOBJ or not _debute(r" ?(?:(?:un|une|le|la|les|des|du|de|a|an|the|my|mon|ma|mes) |l'|d')", M.t[i:]): continue
        if M.L.x[i:i+3] == " là": continue
        X = [x for x in M.dans(max(0, m.start()-26), m.start()) if not _cherche(r"[.;:!?\n]", M.c[x[1]:m.start()]) and M.c[x[1]:m.start()].count(",") == 0][-2:]; V = [y for x in X if x[2] == "w" and _nomme(x[3]) for y in T.a_(x)]
        if not V or any(T.a_(y) or len(M.a_(y)) > 1 for y in Y) or M.c[max(0, m.start()-60):b].count("\x01") or _cherche(r"\b(?:pas|not|no|non|nan|sans|oublie|laisse|forget|drop)\b", M.t[max(0, m.start()-30):b+16]): continue
        a, e = T.phrase(V[0][0]); etr = [x for x in T.dans(a, e)+([] if len(Y) > 1 else T.I) if x[2] == "w" and not lemmes(x[3]) & _REDIGE and not M.a_(x) and "noun" in nature(x[3]) | nature(F._racine(x[3]))]
        if not etr: P.append((Y[0][0], Y[-1][1], litteral(M, T, a, e, m.start())))
    return P

# ---------- 12. ce que la personne a laisse tomber, et sa derniere couleur ----------
_TOMBE = re.compile(r"(?<!n')(?<!not )(?<!n't )(?<!dont )(?<!pas )(?<!never )(?<!jamais )\b(laisse tomber|oublie|abandonne|forget(?: about)?|drop|scrap|ditch|annule|cancel|vire|enleve|supprime|retire|efface|remove|delete|get rid of|erase|take out) (?:(?:le|la|les|the|this|that|cette|ce|cet|ces|my|mon|ma|mes|all the|tous les|toutes les) |l')")
_ENLEVE = re.compile(_NIER.pattern+r"|\b(?:corrig\w*|fix\w*|repar\w*) (?:[a-z]+ ){0,2}(?:fautes?|erreurs?|coquilles?|typos?|mistakes?|errors?|bugs?)\b|\b(?:plutot|rather|a la place|vir\w*|effac\w*|delet\w*|eras\w*|rid|drop\w*|scrap\w*|cut\w*|coup\w*|elimin\w*|remplac\w*|replac\w*|nettoy\w*|clean\w*|clear\w*|strip\w*|abandon\w*|out|debarrass\w*|jet\w*|oubli\w*|forget|tomber)\b")
def _revenus(M, T):
    P = []
    for m in _TOMBE.finditer(M.t):
        f = _BORD.search(M.c, m.end()); X = M.dans(m.end(), min(f.start() if f else 9**9, m.end()+28))[:2]
        if not X or any(x[2] == "v" for x in X) or not all(Y := [T.a_(x) for x in X]) or any(meme(m[1].split()[0], x) for x in T.mots) or any(y[0] > X[-1][1] for y in M.a_(X[-1])): continue
        if not any(_ENLEVE.search(T.t[slice(*T.phrase(y[0]))]) for y in Y[-1]): P.append((m.start(), X[-1][1], franche(M, T, Y[-1], m.start())))
    for a, b, i, j in _corrections(M):                                                        # la derniere decision manque et l'ancienne est revenue
        if not T.a_(b[0]) and (Y := T.a_(a[0])) and M.a_(b[0])[0][0] >= b[0][0] and M.a_(a[0])[-1][0] <= a[0][0] and not any(_ENLEVE.search(T.t[slice(*T.phrase(y[0]))]) for y in Y): P.append((i, j, a[0][3] in F._COUL or franche(M, T, Y, i)))
    C = [(F._COUL[w], i, j, (re.findall(r"\b(pas|not|no|non|nan|plus|ni) (?:(?:de|du|en|le|the|a) )?$", M.t[max(0, i-10):i])+[""])[0]) for w, i, j in M.W if w in F._COUL]; D = {F._COUL[w] for w in T.mots if w in F._COUL}
    if D and (g := next((c for c in reversed(C) if c[3] not in ("pas", "not", "ni", "plus")), None)) and g[0] not in D and any(c[3] and c[0] in D and c[0] != g[0] for c in C): P.append(g[1:3])
    elif D and not D & {c[0] for c in C}: P += [c[1:3] for c in C if not c[3]][-1:]             # « en bleu » devenu « en vert »
    return P

# ---------- 13. tout ensemble ----------
_SENS2 = re.compile(r"\b(?:(plus|more|davantage)|moins|less|fewer) (?:de |d'|of )?([a-z]{3,})(?! (?:que|qu|than)\b)")
_AVISNOUV = re.compile(r"[ ,.]+(?:(?:non|nan|no|nope|wait|attends|enfin|finalement|en fait|actually|plutot|sorry|pardon|je veux dire|i mean)[ ,.]+)+(?:(?:plus|more|un|une|a|le|la|les|the) )?([a-z]{3,})")
_AIME = r"(?:aim\w+|ador\w+|love\w*|likes?|enjoy\w*|passionn\w+|raffol\w+|fans?)"; _CRAINT = r"(?:peur|crain\w*|detest\w+|hai[nst]\w*|phobi\w+|terrifi\w+|afraid|scared|terrified|hate\w*|allergi\w+|horreur)"
_VERS = r"\b (?:(?:de|des|du|d'|of|au|aux|a|to|la|le|les|l'|the|my|mes|ses|his|her) ?){0,3}([a-z]{4,})"; _GOUT, _DEGOUT = re.compile(r"\b"+_AIME+_VERS), re.compile(r"\b"+_CRAINT+_VERS)
def _detournes(M, T):
    """Trois retournements que rien d'autre ne voit : « moins de photos, plus de texte » echanges ; « plus long, enfin non plus court » reste long ; « a peur des chiens » devenu « aime les chiens » (28/12)."""
    nie = lambda V, i: _cherche(_ZERO, V.t[max(V.phrase(i)[0], i-22):i]); P = []
    f = lambda V: [(m[2], bool(m[1]), m.span()) for m in _SENS2.finditer(V.t) if not nie(V, m.start())]; A, B = f(M), f(T)
    X = [z for w, s, z in A if any(meme(w, x) and s != y for x, y, _ in B) and not any(meme(w, x) and s == y for x, y, _ in B) and not any(meme(w, x) and s != y for x, y, _ in A)]
    if len(X) > 1: P.append((X[0][0], X[-1][1]))
    C = lambda w: [(n, c) for l in lemmes(w) for n, c in _COTE.get(l, ()) if OPP[n][0] in ("voisin", "libre")]
    for m in _AVISNOUV.finditer(M.t):
        for w, i, j in [x for x in M.W if max(M.phrase(m.start())[0], m.start()-45) <= x[1] < m.start()][::-1]:
            if (K := {(n, 1-c) for n, c in C(w)} & set(C(m[1]))) and not nie(M, i):
                if any(meme(w, x[0]) for x in T.W) and not any(K & set(C(x[0])) for x in T.W) and not any(_cherche(_ZERO, T.t[max(0, x[1]-22):x[1]]) for x in T.W if meme(w, x[0])): P.append((i, m.end()))
                break
    for a, b in ((_GOUT, _DEGOUT), (_DEGOUT, _GOUT)):
        for m in a.finditer(M.t):
            z = [x for x in b.finditer(T.t) if meme(x[1], m[1])]
            if z and not nie(M, m.start()) and not any(nie(T, x.start()) for x in z) and not any(meme(x[1], m[1]) for x in a.finditer(T.t)) and not any(meme(x[1], m[1]) for x in b.finditer(M.t)): P.append(m.span())
    return [(i, j, True) for i, j in P]
def tournes(source, texte):
    """Les endroits du message ou l'on tient les deux memes noms autour du meme verbe, dans l'ordre inverse : cette note ne se leve pas."""
    M, t = vue(F.message(source)), vue(F._lire(texte)); return _roles_inverses(M, t) or _sujets_echanges(M, t)
def ecarts(L, T, K, TD):
    """(P, Q) : [(extrait, sur)] du message dont le sens a tourne, du texte qui ajoute un sens. sur=False : un simple doute, a relire."""
    M, t = vue(L), vue(T); M.oral = True; P, Q = [], []
    if not M.I or not t.I: return [(extrait(L, i, j), all(z)) for i, j, *z in _reprises(M, t)[:1]], Q      # « i do like it » : que des mots vides, mais un sens
    tourne = not any(not _cherche(r"\b(?:pas|not|non pas) $|\b(?:dont|don't|do not|never|not|jamais) (?:[a-z]+ ){1,3}$", L.m[:m.start(1)] if m.lastindex else L.m[:m.end()-9]) for m in F._INV.finditer(L.m))                                                           # « 3 pommes et 5 poires, non l'inverse » : l'echange est voulu
    for f in (_negations, _seuls, _conditions, _doutes): p, q = f(M, t); P += p; Q += q
    if tourne: P += _fleches(M, t)+(_roles_inverses(M, t) or _sujets_echanges(M, t) or _porteurs(M, t))+_croises(M, t)+_echange(M, t)+_contraires(M, t)+_gestes(M, t)+_temps(M, t)+_inversions(M, t)
    Q += _souhaits(M, t)
    P = [(i, j, all(z) and not _HESITE.search(M.t[i:j])) for i, j, *z in P]                      # la note enjambe un changement d'avis : le texte a peut-etre choisi, on relit
    P += _reprises(M, t)+_rythme(M, t, K, TD)+_bornes(M, t, K, TD)+_questions(M, t)+_paires(M, t)+_revenus(M, t)+_detournes(M, t)
    def net(R, V):
        Z = []
        for i, j, *z in sorted(R, key=lambda x: (not all(x[2:]), x[:2])):                       # les notes sures d'abord, une seule par endroit, un seul doute par texte
            if any(a < j and i < b for a, b, _ in Z) or not all(z) and any(not y for *_, y in Z): continue
            Z.append((i, j, all(z)))
        return [(extrait(V.L, i, j), z) for i, j, z in sorted(Z)]
    return net(P, M), net(Q, t)
