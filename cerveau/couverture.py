"""C. La couverture : chaque morceau de sens du message est-il dans le texte rendu ? Aucune IA, tout en memoire apres le premier appel.

couvrir(unites, texte, lang) -> [{'id','etat','phrase','manque','sur'}], une reponse par unite, dans le meme ordre.
  dit       : le sens y est, meme avec d'autres mots, dans l'autre langue, dans un autre ordre
  partiel   : une valeur, une condition, une limite ou un bout entier manque ; « manque » dit lesquels
  absent    : rien ne s'y retrouve
  contredit : le texte dit le contraire (interdit inverse, valeur donnee a un autre objet, demande abandonnee qui revient, secret dit)
Pour une unite abandonnee ou secrete, « absent » est donc la BONNE reponse, et « contredit » la faute.
« phrase » : la phrase du texte ou l'unite se trouve, ou devrait se trouver ; '' si aucune. « sur » : False si l'alerte repose sur un seul mot ou une langue mal connue.
En cas de doute, on se tait : un message simple et bien rendu ne declenche rien."""
import re, sys, difflib, sqlite3, zlib
from functools import lru_cache
from pathlib import Path
_ICI = Path(__file__).resolve().parent
if not (_ICI/"doutes.py").exists(): sys.path.insert(0, str(_ICI.parent/"patois"/"cerveau"))                 # a l'atelier ; une fois installe, les modules sont a cote
import analyse as A, nombres as N, doutes as D
cle = A.cle

# ---------- les mots qui ne portent rien ----------
_ACTES = set("ajoute add corrige fix explique explain traduis traduit translate enleve remove repare refais montre keep build write ecris finish help aide".split())
VIDES = (set(A.FR) | set(A.EN) | D.VIDES | D.PETITS) - _ACTES - set("temps time autre petit petite trop zero seul seule argent personne gens monde people".split())
VIDES |= set("""ai as es et eu eut ait aie ont ete suis sera seront serait etait etaient avait avaient avais aura auront aurait soit soient sois ne ni se te me le la lui eux y a an in on at by of to is it he us we do go so if or no up my am be been being hi oh ah eh euh hm ok okay bah ben ouais oui nan non nope nah yep yeah yes yo hey wow lol mdr ptdr xd omg wtf bref voila hein quoi donc car
c d l j m n s t qu jusqu lorsqu puisqu cest ca ces ceux celle celui celles chacun chacune aucun aucune dont ou vers chez sous entre sans avec selon ainsi afin tel telle tels telles quel quelle quels quelles lequel laquelle duquel auquel leurs notre votre nos vos tien mien sien
im ive ill id its it's that's thats theres there's whats gonna wanna gotta lets let let's cant can't won't wont dont don't doesn't didn't isn't aren't wasn't yall em ur u r got getting gets went goes going having had has have may might shall ought these those which whose whom each every both either neither per via onto upon again too also very quite rather such than then thus hence until till unless while since because whenever once thing
faut faudrait falloir veux veut voulez voudrais voudrait aimerais souhaite souhaiterais souhaitez peux peut peuvent pouvez pourrais pourrait doit dois doivent devrait devrais merci stp svp please pls bro frere mec gars dude chat genre truc trucs machin chose choses thing things stuff bidule
va vas vont vais allez allons venir viens mettre mets met mettez mise fait faites font faire faisant etre avoir tout tous toute toutes bien tres plus moins peu assez beaucoup deja encore juste alors ensuite aussi sinon enfin surtout egalement notamment afin cela ceci celui-ci
veuillez veille besoin need needs needed would'd kind sort sorte facon maniere way ways cas case particulier specific specifically specifiquement necessaire concernant regarding about around really actually basically simply currently
ici here there la-bas quand when comme like as well tant tandis alors though although cependant however toutefois neanmoins moreover furthermore additionally ailleurs par-contre
fasse fassent fera feront faisait serait seraient avez avons ayez soyez etes sommes sont est-ce quelqu quelque quelques certain certains certaine certaines plusieurs several some any many much lot lots few""".split())
VIDES |= set("off out slt pe fr pr um umm uhm uh bjr bsr coucou salut hello pitie rn".split())
VIDES -= set("only seulement uniquement grave cote niveau style necessaire why pourquoi frere serieux chat type laisse laisser laissez leave left garde garder gardez keep dollar".split())
_COURTS_VIDES = VIDES
# un mot tres general pese peu : sa disparition ne prouve rien
_LEGERS = "creer donner dire aider vouloir savoir croire bon aller venir partir prendre utiliser important possible personne gens montrer demander chercher essayer commencer choisir changer voir attendre toujours aujourd'hui souvent pendant fois apres avant seul autre meme different tenir laisser rester simplement raison facile sujet idee exemple maximum minimum environ avis conseil marcher ensemble question raison nombre jour quantite"

# ---------- la table des idees ----------
class _Table:
    """mot -> idees. Les contraires : idee -> idees opposees."""
    def __init__(s):
        s.de, s.contre, s.legers, noms, phrases, L = {}, {}, set(), {}, [], []
        f = _ICI/"couverture_mots.txt"
        for l in f.read_text(encoding="utf8").splitlines() if f.exists() else []:
            l = l.split("#")[0].strip()
            if not l: continue
            if "<>" in l: L.append([x.strip() for x in l.split("<>")]); continue
            M = l.split(); n = len(noms); k = M[0]
            while k in noms: k += "'"                                                       # deux idees peuvent commencer par le meme mot
            noms[k] = n
            for m in M:
                if "_" in m or "'" in m or "-" in m:
                    p = re.sub(r"[_'-]", " ", m); phrases.append(p); m = p.replace(" ", "_")
                s.de.setdefault(m, set()).add(n)
        for a, b in L:
            if a in noms and b in noms: s.contre.setdefault(noms[a], set()).add(noms[b]); s.contre.setdefault(noms[b], set()).add(noms[a])
        s.legers = {noms[w] for w in _LEGERS.split() if w in noms}; s.noms = noms
        s.phrases = re.compile(r"\b(?:"+"|".join(re.escape(p).replace(r"\ ", "s?[ '-]")+"s?" for p in sorted(set(phrases), key=len, reverse=True))+r")\b") if phrases else re.compile(r"(?!)")
@lru_cache(1)
def table(): return _Table()
def idee(m): return table().noms.get(m, -1)
_PIEGES = ("trans", "inter", "contr", "compl", "comme", "conse", "const", "consi", "prese", "prepa", "propo", "perso", "parti", "quali", "autom", "super", "impor", "expli", "respo", "desig", "envir", "profe", "produ", "certa", "reser", "coura", "elect", "diffe", "prote", "repre", "refer", "appar", "appli", "surve", "princ", "infor", "sugge")
def racine(m):
    if len(m) <= 4: return m
    return m[:7] if m[:5] in _PIEGES else m[:5] if len(m) > 5 else m[:4]
# les gros dictionnaires (450 Mo) coutaient 2 ms par mot : couverture_construire.py en a tire deux petits fichiers
_TAILLE = 1 << 24
def _empreinte(m): x = m.encode("ascii", "ignore"); return zlib.crc32(x), zlib.adler32(x)*2654435761 % 4294967291 | 1
@lru_cache(1)
def _blooms(): return [f.read_bytes() for l in ("fr", "en") if (f := _ICI/f"couverture.{l}.bloom").exists()]
@lru_cache(1)
def _petite():
    f = _ICI/"couverture.db"; return sqlite3.connect(f.as_uri()+"?mode=ro", uri=True, check_same_thread=False) if f.exists() else None
@lru_cache(1)
def _formes():
    """35 000 formes vers leur mot de base, d'un bloc : cinquante millisecondes une fois, plus rien ensuite."""
    R = {}; b = _petite()
    for m, v in b.execute("select mot,v from f") if b else (): R[m] = R[m]+" "+v if m in R else v
    return R
@lru_cache(20000)
def _lemmes(m): v = _formes().get(m) if len(m) > 2 else None; return frozenset(v.split()) if v else frozenset()
_SYN = {}
def _synonymes(m):
    if m not in _SYN: _charge((m,))
    return _SYN[m]
def _charge(M):
    """Les synonymes de tous ces mots en une seule lecture du disque."""
    if len(_SYN) > 40000: _SYN.clear()
    M = [m for m in M if m not in _SYN]; b = _petite(); N = {m: frozenset() for m in M}      # rempli a part : un autre fil ne voit jamais un mot a moitie range
    for i in range(0, len(M) if b else 0, 400):
        for m, v in b.execute(f"select mot,v from s where mot in ({','.join('?'*len(M[i:i+400]))})", M[i:i+400]): N[m] |= frozenset(v.split())
    _SYN.update(N)
@lru_cache(20000)
def _inconnu(w):
    """Le mot n'existe ni en francais ni en anglais."""
    L = _blooms()
    if len(L) < 2 or w in table().de: return False
    a, d = _empreinte(w); Q = [(a+i*d) % _TAILLE for i in range(5)]; return not any(all(B[q >> 3] >> (q & 7) & 1 for q in Q) for B in L)
_FINS = re.compile(r"(?:iest|ier|ing|ed|est|er|ly|ement|ment|es|e)$")
def _bases(x):
    """« cropping » : crop, « cheapest » : cheap, « nicer » : nice, « easier » : easy."""
    m = _FINS.search(x)
    if not m or m.start() < 3: return ()
    b = x[:m.start()]; return (b+"y",) if m[0] in ("ier", "iest") else (b, b+"e")+((b[:-1],) if len(b) > 3 and b[-1] == b[-2] else ())
@lru_cache(20000)
def idees(m):
    """(formes, idees) : tout ce par quoi ce mot peut etre reconnu ailleurs."""
    T = table().de; F = {m} | _lemmes(m); F |= {x[:-1] for x in F if len(x) > 3 and x[-1] in "sx"}
    if A.ABR.get(m): F |= {w for w in re.findall(r"[a-z]{4,}", cle(A.ABR[m])) if w not in VIDES}      # « rdv », « maj », « pb »
    I = set()
    if not any(x in T for x in F): F |= {z for x in tuple(F) for z in _bases(x) if z in T or not _inconnu(z)}
    for x in F: I |= T.get(x, set())
    if "_" in m and m.split("_")[0] in _PARTICULE and m in T: return frozenset({m}), frozenset(I)      # « turn_off » n'est pas « turn »
    if "_" in m: I |= T.get("_".join(p[:-1] if p[-1:] == "s" else p for p in m.split("_")), set()); F |= {p for p in m.split("_") if p not in VIDES and len(p) > 3}
    return frozenset({racine(x) for x in F if len(x) > 1 or x in "€$£%"}), frozenset(I)

# ---------- les valeurs : nombres, heures, dates ----------
_J = ("lundi lun monday mon", "mardi mar tuesday tue tues", "mercredi mer wednesday wed", "jeudi jeu thursday thu thurs", "vendredi ven friday fri", "samedi sam saturday sat", "dimanche dim sunday sun")
_M = ("janvier january jan janv", "fevrier february feb fev", "mars march", "avril april apr avr", "mai may", "juin june", "juillet july juil jul", "aout august aug", "septembre september sept sep", "octobre october oct", "novembre november nov", "decembre december dec")
_DATES = {w: f"j{i}" for i, L in enumerate(_J) for w in L.split()} | {w: f"m{i}" for i, L in enumerate(_M, 1) for w in L.split()} | {"demain": "demain", "tomorrow": "demain", "hier": "hier", "yesterday": "hier"}
_FLOUS = set("sept mon mar mer sam dim sat sun wed ven jeu lun fri jan may march mars dec sep oct nov thu tue apr feb avr jul aug".split())
_DATES |= {w+"s": k for w, k in list(_DATES.items()) if w.endswith(("day", "di", "manche"))}
_RD = re.compile(r"(?<![\w'-])(?:"+"|".join(sorted(_DATES, key=len, reverse=True))+r")(?![\w-])")
_RH = re.compile(r"(?<![\w.,:/])(\d{1,2})(?: ?h ?| ?: ?| ?heures? )([0-5]\d)(?!\d|[:/]|(?![ap]\.?m\b)\w|[.,]\d)(?: ?([ap])\.?m\b)?|(?<![\w.,:])(\d{1,2}) ?([ap])\.?m\b|(?<![\w.,:])(\d{1,2})(?: ?h\b| heures?\b| ?o'?clock\b)")
_RN = re.compile(r"(?<![a-z\d_])(?<!\d[.,:])(\d{1,3}(?:[ \u00a0\u202f.,'’]\d{3})+(?![\d])|\d+(?:[.,]\d+)?)(?: ?(k)\b(?! ?/)| (milliers|mille|thousand|millions?|milliards?|billions?)\b)?")
_CHIFFRES = {w: i for L in ("zero un deux trois quatre cinq six sept huit neuf dix onze douze", "zero one two three four five six seven eight nine ten eleven twelve") for i, w in enumerate(L.split())} | {"une": 1, "midi": 12, "noon": 12, "minuit": 0, "midnight": 0}
_HM = "|".join(sorted((w for w in _CHIFFRES if w != "zero"), key=len, reverse=True))
# l'heure dite en mots : « half past seven », « sept heures et demie », « midi moins le quart », « half seven »
_RHM = re.compile(rf"\b(half|(?:a )?quarter|five|ten|twenty|twenty[- ]five) (past|to|after) ({_HM}|\d{{1,2}})\b(?! (?:minutes|people|times|days|weeks|months|years|euros|dollars|pages|words))|\b(?:at |by |around |until |till |from |before |after |starts )half ({_HM})\b|(?<![\w-])({_HM}|\d{{1,2}}) ?(?:h|heures?)? ?(et demie?|et quart|moins le quart|moins (?:dix|cinq|vingt))\b|(?<![\w-])(?<!apres )(midi|noon|minuit|midnight)\b(?! (?:et|moins)\b)")
_MIN = {"half": 30, "quarter": 15, "a quarter": 15, "five": 5, "ten": 10, "twenty": 20, "twenty-five": 25, "twenty five": 25, "et demi": 30, "et demie": 30, "et quart": 15, "moins le quart": -15, "moins dix": -10, "moins cinq": -5, "moins vingt": -20}
def _heure_dite(m):
    h = lambda x: int(x) if x.isdigit() else _CHIFFRES[x]
    if m[1]: return h(m[3])*60+(-1 if m[2] == "to" else 1)*_MIN[m[1]]
    if m[4]: return h(m[4])*60+30
    if m[5]: return h(m[5])*60+_MIN[m[6]]
    return _CHIFFRES[m[7]]*60
# la date en chiffres : « 12/06 », « le 3/9 », « 14/07/2027 » ; pas « 1/2 », « 24/7 » ni « 8/10 »
_RJM = re.compile(r"(?<![\w/.,-])(\d{1,2})/(\d{1,2})(?:/(\d{4}|\d{2}))?(?![\w/]|[.,]\d)")
_RISO = re.compile(r"(?<![\w/-])((?:19|20)\d\d)-(\d\d)-(\d\d)(?![\w-])")
_ORD = dict(zip("fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split(), range(4, 21))) | {"thirtieth": 30, "twenty": 20, "thirty": 30}
_UNITE = dict(zip("first second third fourth fifth sixth seventh eighth ninth".split(), range(1, 10)))
_RORD = re.compile(r"\b(?:(twenty|thirty)[- ]("+"|".join(_UNITE)+r")|("+"|".join(w for w in _ORD if w not in ("twenty", "thirty"))+r"))\b")
_ANAPHORE = re.compile(r"\b(?:les|ces|mes|tes|nos|vos|leurs|ses|tous les|toutes les|the|these|those|my|your|our|their|of|both|entre) $")
def _plein(x): v = float(x); return str(int(v)) if v == int(v) else ("%f" % v).rstrip("0")
@lru_cache(4096)
def valeurs(t):
    """[(nature, forme, debut, fin)] dans un texte sans accents. « 17h15 », « 5:15 pm » : heure 1035 ; « 1 850 » : 1850 ; « vingt-cinq » : 25."""
    L = []; pris = lambda a, b: any(x < b and a < y for *_, x, y in L)
    for m in _RISO.finditer(t): L += [("nombre", m[1], m.start(1), m.end(1)), ("jm", f"{int(m[3])}/{int(m[2])}", m.start(2), m.end(3))]
    for m in _RJM.finditer(t):
        a, b = int(m[1]), int(m[2])
        if not (0 < a < 32 and 0 < b < 32 and min(a, b) < 13) or not (m[3] or "0" in (m[1][0], m[2][0]) or re.search(r"\b(?:le|du|au|on|by|until|from|before|after|since|depuis|avant|apres|des) $", t[:m.start()])) or (a, b) == (24, 7): continue
        L.append(("jm", f"{a}/{b}", m.start(), m.end(2)))
        if m[3]: L.append(("nombre", m[3] if len(m[3]) == 4 else "20"+m[3], m.start(3), m.end(3)))
    for m in _RHM.finditer(t):
        if not pris(*m.span()) and not (m[5] and not re.search(r"h|heure|midi|minuit", m[0]) and not re.search(r"\b(?:a|vers|avant|apres|des|jusqu'a|pour) $", t[:m.start()])): L.append(("heure", str(_heure_dite(m) % 1440), m.start()+(re.match(r"(?:at|by|around|until|till|from|before|after|starts) ", m[0]).end() if m[4] else 0), m.end()))
    for m in _RORD.finditer(t):                                                             # « the thirteenth », « June fifth »
        if re.search(r"\b(?:the|"+"|".join(w for M in _M for w in M.split() if len(w) > 3)+r") $", t[:m.start()]): L.append(("nombre", str(_ORD[m[1]]+_UNITE[m[2]] if m[1] else _ORD[m[3]]), m.start(), m.end()))
    for m in _RH.finditer(t):
        if pris(*m.span()): continue
        if m[1]: h, mi, ap = int(m[1]), int(m[2]), m[3]
        elif m[4]: h, mi, ap = int(m[4]), 0, m[5]
        else:
            h, mi, ap = int(m[6]), 0, None
            if not re.search(r"\b(?:a|vers|des|de|jusqu'a|avant|apres|at|by|until|from|before|after|around|et|and) $", t[:m.start()]) or re.search(r"\b(?:moins|plus|environ|duree|pres|reste|trajet|seance|bout) de $", t[:m.start()]): continue      # « 4 heures de rushes » : une duree, donc un nombre
            if re.match(r" (?:de|of|par|per|max|d'|/)", t[m.end():]): continue
        if h > 24: continue
        if ap == "p" and h < 12: h += 12
        L.append(("heure", f"{h % 24*60+mi}", m.start(), m.end()))
    for m in _RN.finditer(t):
        if pris(*m.span()): continue
        n = m[1]; x = m[2] or m[3]
        if n == "4" and re.match(r" (?:my|me|the|a|an|u|your|her|him|us|it|our|their|this|that|tomorrow|ever|real|free)\b", t[m.end():]) and re.search(r"[a-z] $", t[:m.start()]) and not re.search(r"\b(?:the|at|les|des|a|of|in|by) $", t[:m.start()]) or n == "2" and re.search(r"\b(?:u|you|me|him|them|going|able|trying|ready|used|gonna|wanna) $", t[:m.start()]) and re.match(r" (?!k\b)[a-z]+\b(?<!s)", t[m.end():]): continue      # « 4 my dad », « need u 2 write »
        try: v = re.sub(r"\D", "", n) if re.fullmatch(r"\d{1,3}(?:\D\d{3})+", n) and n[0] != "0" else _plein(n.replace(",", "."))
        except ValueError: continue
        if x: v = _plein(str(float(v)*(1e3 if x in ("k", "mille", "milliers", "thousand") else 1e6 if x[:5] == "milli" and not x.startswith("milliard") else 1e9)))
        L.append(("nombre", v, m.start(), m.end() if x else m.end(1)))
    for r, d, lien in N._RUNS:                                                              # les nombres en lettres, a partir de quatre ; « six » compte dans les deux langues
        for m in r.finditer(t):
            M = [x for x in re.findall(r"[a-z]+", m[0]) if x != lien]
            if not M or pris(*m.span()) or len(M) == 1 and (M[0] in ("cent", "cents", "mille", "hundred", "thousand", "a", "un", "une", "one", "neuf") or d.get(M[0], 0) < 2): continue
            v = N._val(M, d)
            if v is None or v < 4 and _ANAPHORE.search(t[:m.start()]) or v < 4 and re.match(r" (?:secondes?|sec|seconds?|mots|words|trucs?|things?|fois)\b", t[m.end():]): continue
            L.append(("nombre", str(v), m.start(), m.end()))
    for m in _RD.finditer(t):
        w = m[0]; k = _DATES[w]
        if any(n == "heure" and x <= m.start() < y for n, _, x, y in L): continue               # « sept heures » n'est pas septembre
        if w in _FLOUS:
            pres = re.search(r"\d(?:er|st|nd|rd|th)?(?: of)? $|\b(?:en|depuis|debut|fin|mi|since|until|by|late|early|next|last|des|a partir de|d'ici)[ -]$|\bin $", t[:m.start()]) or re.match(r" \d", t[m.end():])
            if not pres or w in ("mon", "sam", "mar", "mer", "sun", "sat") and k[0] == "j": continue
        L.append(("date", k, m.start(), m.end()))
    return tuple(sorted(L, key=lambda x: x[2]))
_AUTREMENT = {"2": r"\b(?:both|deux|two|couples?|paires?|pairs?|duo|doubl\w*|twice|second\w*|deuxieme\w*|bi\w+|jumeaux|twins?|moitie|half|encore|again)\b", "3": r"\b(?:trois|three|trio|tripl\w*|third|troisieme)\b", "1": r"\b(?:un|une|one|a|an|premier\w*|first|seule?|single|chaque|each|every|par|per|mono\w+)\b", "7": r"\b(?:semaines?|week\w*|tous les jours|every day|daily)\b", "24": r"\b(?:jour\w*|day|minuit)\b", "12": r"\b(?:douz\w+|dozen|midi|noon|an|year)\b", "0": r"\b(?:zero|aucune?|sans|no|pas)\b", "0.5": r"\b(?:demie?|half|moitie)\b", "50": r"\b(?:moitie|half)\b", "100": r"\b(?:cent|cents|hundred|centaine|entierement|fully|completely)\b", "14": r"\b(?:deux semaines|two weeks|fortnight|quinzaine)\b", "15": r"\b(?:quinz\w+|quart|quarter)\b", "30": r"\b(?:trent\w+|demi\w*|half|mois|month)\b", "60": r"\b(?:une minute|one minute|une heure|(?:one|an) hour|1 (?:min\w*|h\w*))\b"}

# ---------- la negation ----------
# ce qui nie sans interdire : « n'oublie pas », « pas plus de », « pas seulement » : on l'efface avant de lire
_FAUX_NON = re.compile(r"\b(?:(?:don'?t|do not|never|not) (?:leave out|omit|skip|leave (?:\S+ ){1,3}out)|n'omet\w* (?:surtout )?pas|nothing (?:over|above|more than|longer than)|rien (?:au[- ]dessus|de plus) d[e']|n'(?:oublie\w*|hesite\w*|omet\w*) (?:surtout )?pas|(?:oublie|hesite)\w* pas|ne (?:pas )?(?:manque|rate|tarde)\w*(?: pas)?(?= de)|(?:do not|don'?t|not|never) (?:forget|hesitate|fail)|(?:pas|non) (?:seulement|que)|not only|(?:n'|ne |not |never |n't |doesn't |don't )?(?:excede|exceed|depasse[rz]?|go over)(?: pas)?|(?:no|not) (?:longer|bigger|larger|shorter|fewer|less|higher|older|earlier) than|(?:pas|not) (?:plus|more)(?: (?:de|que|than)\b| d'|(?=\s*(?:[,.;!?]|$)))|no more than|pas (?:de )?(?:probleme|souci|grave|mal|besoin|sur|encore)|no (?:problem|worries|later than|matter|need|doubt|less than)|not sure|pas (?:tres|si)|not (?:very|so|that)|why (?:not|don'?t)|pourquoi pas|sans (?:doute|faute|cesse|arret)|si (?:possible|jamais)|if ever|ne \w+ qu(?:e|')|n'\w+ qu(?:e|')|est[- ]ce pas|or not|ou (?:pas|non)|whether or not)\b")
_NON = re.compile(r"\b(?:ne|n'|pas|jamais|sans|aucune?s?|ni|rien|non|nul(?:le)?|evite[rz]?|evitant|evitons|omettant|omets|omettre|bannissant|ecartant|s'abstenant|interdi\w*|exclu\w*|proscri\w*|banni\w*|hors de question|refus\w*|refrain|sauf|excepte|autres? que|hormis|other than|apart from|anything but|tout sauf|no|not|cannot|never|without|avoid\w*|none|nothing|neither|nor|forbid\w*|exclud\w*|prohibit\w*|banned|off[- ]limits|except|dont|doesnt|didnt|wont|cant|isnt|skip|instead of|rather than|au lieu de?|plutot que|abstiens|abstenir|refrain|zero|out of the question|stop)(?![\w])|n't\b|\bn'|\bnon-|(?<=\w)-free\b|\bplus (?:de|d')(?= ?\w+ (?:du tout|svp|stp))")
_SEUL = re.compile(r"\b(?:only|just|seulement|uniquement|exclusivement|exclusively|rien que|nothing but|nothing else|rien d'autre|seule?s?|strictement|strictly|ne \w+ que|n'\w+ que|simplement|limite\w*)\b")
_COUPE = re.compile(r"[.;:!?\n()]+(?=\s|$)|[;()\n]|\s-\s|(?:,\s*)?\b(?:mais|but|car|parce qu[e']|because|puisque|tandis que|whereas|while|alors que|donc|so that|afin que|cependant|however|(?:et|and) (?:un|une|des|les|mon|ma|a|one|some|my) (?:\w+ )?(?:qui|who|ne|n')|et (?:que|je|tu|il|elle|on|nous|vous|ils|elles|dis|mets|ajoute|garde|donne|fais|propose|precise|qu'il|ne|n'|pas|surtout)|\b(?:sans|without)\b|and (?:do|don't|dont|never|not|i|you|he|she|we|they|it|then|make|keep|add|tell|give|use|include|let)|puis|then)\b|,")
_SUITE = re.compile(r"\s*(?:ni|nor|or|ou|no|pas|et|and|sans|without|not|jamais|never)\b")
_ECARTE = re.compile(r"\b(?:leav\w+|keep\w*|left) out (?:[^\s,.;:!?]+ ?){1,5}|\b(?:leav\w+|keep\w*|left) (?:\S+ ){0,6}?(?:off|out)\b(?: of (?:it|this|the \w+))?|\b(?:laiss\w+|mets|mett\w+) (?:\S+ ){0,6}?(?:de cote|a l'ecart|hors de)\b|\b(?:laiss\w+|mets|mett\w+) de cote (?:[^\s,.;:!?]+ ?){1,5}|\b(?:omit\w*|omet\w*|omission|exempt\w*|passe\w* sous silence|hide|cache[rz]?|fais l'impasse sur|free of|depourvu\w*|devoid of) (?:[^\s,.;:!?]+ ?){1,5}")      # « leave my address off » : un refus sans « non »
# « sans me demander », « before I've checked » : il faut l'accord de la personne d'abord
_ACCORD_U = re.compile(r"\b(?:sans|without|avant|before|until|till|tant que|unless|sauf si)\b[^.;!?]{0,18}\b(?:voie|lise|regarde|demand\w*|parler|preven\w*|consult\w*|avert\w*|accord|permission|autorisation|validation|feu vert|dise|dis|ai (?:dit|valide|vu|verifie|relu)|valide|verifie|relise|relue?s?|vue?s?|ask\w*|tell\w*|check\w*|say|said|approv\w*|confirm\w*|ok|okay|read|seen|see|review\w*|go-?ahead)\b")
_ACCORD_T = re.compile(r"\b(?:accord|feu vert|validation|valide\w*|relecture|relire|relise|review|sign-?off|approbation|approuv\w*|autorisation|permission|approval|approv\w*|go[- ]ahead|green light|confirm\w*|ask me|check with me|consult\w*|(?:demande|previens|avertis|consulte)[rz]?-moi|me (?:demander|prevenir|consulter|avertir)|let me (?:check|review|see|read|know)|(?:montre|envoie|fais)[rz]?-(?:le-|la-|les-)?moi (?=[^.!?]*\bavant)|show me(?=[^.!?]*\bbefore)|que je (?:le |la |les )?(?:voie|lise|regarde)|(?:i|i've) (?:tell|told)|(?:i|i've|i have) (?:check|review|read|seen|say|said|give|okay|ok)\w*|my ok(?:ay)?|mon ok|j'aie? (?:verifi|valid|relu|vu|di)\w*|que je (?:verifie|valide|relise|dise|voie))\b")
_SANS_ACCORD = re.compile(r"\b(?:sans|without)\b[^.;,!?]{0,18}\b(?:demand\w*|accord|consult\w*|preven\w*|ask\w*|check\w*|approval|confirm\w*|permission|validation)\b")
def _accord(L, T, suite=""):
    """None si l'unite ne parle pas d'accord ; sinon « dit », « contredit » ou « absent »."""
    if not _ACCORD_U.search(L.t+suite): return None
    m = _SANS_ACCORD.search(T.t)
    if m:
        i = next(i for i, (a, b) in enumerate(T.phr) if m.start() < b); a, b = T.phr[i]; return "dit" if _NON.search(_SANS_ACCORD.sub(" ", T.t[a:m.start()])) else "contredit"
    for m in _ACCORD_T.finditer(T.t):
        a, b = next((p for p in T.phr if m.start() < p[1]), (0, len(T.t))); z = T.t[a:b]
        if not re.search(r"\b(?:until|till|before|avant|tant que|unless|sauf)\b", z) or _NON.search(z) or re.search(r"\b(?:wait\w*|hold|atten\w*|ask\w*|demand\w*|only|seulement|get|obt\w+|consult\w*|previen\w*|let me|check|accord|approval|valid\w*|soumet\w*|montre\w*|show|run|d'abord|first)\b", z): return "dit"
    return None                                                                             # « start until I say go » : le refus a disparu, la suite s'en occupe
_DOUBLE = re.compile(r"\b(?:don'?t|do not|never|not) (?:leave out|omit|leave (?:\S+ ){1,3}out)|\b(?:do not|don'?t|dont|never|ne|n'|pas|veux pas|veut pas) ?(?:want|veux|veut|voudrais|like|aimerais)?(?: pas)? (?:[a-z']+ ){0,4}?(?:to )?(?:not (?:have|include|get|be|show|see|use)|sans (?=[a-z]+\W*(?:$|mdr|lol)))")
def _clauses(t):
    """[(debut, fin, nie)] : une virgule ne coupe le « non » que si une nouvelle proposition commence apres elle."""
    u = _FAUX_NON.sub(lambda m: " "*len(m[0]), t); B = [0]; V = [False]
    for m in _COUPE.finditer(t): B.append(m.end() if m[0].strip() == "," or not re.search(r"[a-z]", m[0]) else m.start()); V.append(m[0].strip() == ",")
    B = sorted(range(len(B)), key=lambda i: B[i]), B; L = []; P = [B[1][i] for i in B[0]]+[len(t)]; W = [V[i] for i in B[0]]
    for i, (a, b) in enumerate(zip(P, P[1:])):
        if a >= b: continue
        z = u[a:b]; nie = bool(_NON.search(z)); n = len(re.findall(r"\w+", z))
        if not nie and W[i] and L and L[-1][2] and (n <= 3 or _SUITE.match(z) and n <= 6) and not re.match(r"\s*(?:mais|but|et (?:un|une|du|de la)|and (?:a|some|the))\b", z): nie = True      # « pas de rose, violet ou mauve »
        if nie and W[i] and L and not L[-1][2] and re.search(r"\b(?:en|y|l'|le|la|les|it|that|them|this|ca|cela)\b", z) and n <= 7: L[-1] = (L[-1][0], L[-1][1], True)      # « mon numero, tu le mets pas »
        L.append((a, b, nie))
    return L

# ---------- lire un texte ----------
_OE = {w.replace("oe", "e")+s_: w+s_ for w in "soeur coeur oeuf oeuvre voeu noeud boeuf manoeuvre oeil choeur oeillet moeur".split() for s_ in ("", "s", "x")}
@lru_cache(8192)
def _decolle(w):
    if w in _OE: return _OE[w]
    """« jveux », « jprenne », « masseoir » : le petit mot colle devant un verbe s'enleve, si le mot entier n'existe pas."""
    if re.match(r"j[bcdfghjklmnpqrstvxz][a-z]{2}|j(?:ai|avais|aimerais|aime|arrive|ecris|espere)$", w) and (w[1:] in VIDES or not _inconnu(w[1:])): return w[1:]
    if len(w) > 3 and w[0] in "jmtcdlsn" and _inconnu(w) and (w[1:] in VIDES or len(w) > 4 and not _inconnu(w[1:])): return w[1:]
    return w
_PARTICULE = set("turn switch shut take get cut put set push give come tone kick call".split())
_CONTRACTE = re.compile(r"\b[a-z]+n't\b|(?<=[a-z])'(?:s|re|ve|ll|d|m)\b|\b(?:don|doesn|didn|isn|won|can)(?='t)")
_MOT = re.compile(r"[a-z][a-z0-9_]*|\d+[a-z]+\d*|[€$£%]")
_AUTRE_IDEE = re.compile(r"\b(?:mais|but|car|because|(?:et|and) (?:un|une|des|les|mon|ma|a|one|some|my) (?:\w+ )?(?:qui|who))\b")
class Lu:
    """Un texte lu : ses phrases, ses mots avec leurs idees, ses valeurs, ce qui est nie."""
    def __init__(s, x):
        s.x = x; s.t = cle(x); s.syn = s._l = s.ec = None
        if len(s.t) != len(x): s.t = "".join("e" if c in "œŒæÆ" else (cle(c) or " ")[0] for c in x)      # les places doivent rester justes : « sœur » devient « seur », que _decolle remet
        s.u = table().phrases.sub(lambda m: re.sub(r"[ '-]", "_", m[0]), re.sub(r"[’`]", "'", s.t)); s.u = _CONTRACTE.sub(lambda m: " "*len(m[0]), s.u)
        s.phr = []; i = 0
        for m in re.finditer(r"[.!?…]+[\"»')]*(?=\s|$)|\n+|;(?=\s)", s.t):
            if re.search(r"(?<!\w)(?:m|mr|mrs|mme|mlle|dr|st|etc|ex|p|vs|no|n|e\.g|i\.e|(?<!\d )ms)$", s.t[i:m.start()]) and m[0] == ".": continue
            if s.t[i:m.end()].strip(): s.phr.append((i, m.end()))
            i = m.end()
        if s.t[i:].strip(): s.phr.append((i, len(s.t)))
        s.cl = _clauses(s.t); s.V = valeurs(s.t); s.M = []; ic = ip = 0
        for m in _MOT.finditer(s.u):
            w = m[0].strip("_"); a = m.start()
            while ip+1 < len(s.phr) and a >= s.phr[ip][1]: ip += 1
            while ic+1 < len(s.cl) and a >= s.cl[ic][1]: ic += 1
            w = _decolle(w)
            if w in _PARTICULE and (z := re.match(r" (?:[a-z']+ ){1,4}?(on|off|down|up|out|back)\b", s.u[m.end():])): w = w+"_"+z[1] if w+"_"+z[1] in table().de else w      # « turn the sound off »
            if w in VIDES and not (w == "son" and re.search(r"\b(?:le|du|ce|au) $", s.t[:a])) or len(w) < 2 and w not in "€$£%" or w in _DATES and any(p == a for _, _, p, _ in s.V): continue
            if re.fullmatch(r"\d+[a-z]+\d*", w) and any(p <= a < q for *_, p, q in s.V): continue
            if any(p <= a < q for n, _, p, q in s.V if n != "date"): continue               # « vingt » est une valeur, pas un mot
            s.M.append((w, a, m.end(), ip, ic))
    def __getattr__(s, nom):
        """Ce qui ne sert qu'au texte rendu (l'index des idees, toutes les formes de nombres) n'est calcule qu'a la premiere demande."""
        if nom not in ("nb", "h", "d", "colle", "rac", "ide", "tous"): raise AttributeError(nom)
        s.nb = {f for n, f, *_ in s.V if n == "nombre"} | N.dits(s.t) | {str(int(n)) for n in re.findall(r"\d+", s.t) if len(n) < 15}
        s.h = {int(f) for n, f, *_ in s.V if n == "heure"} | ({720} if re.search(r"\b(?:midi|noon)\b", s.t) else set()) | ({0} if re.search(r"\b(?:minuit|midnight)\b", s.t) else set()); s.d = {f for n, f, *_ in s.V if n == "date"} | {_DATES[w] for w in re.findall(r"[a-z]+", s.t) if w in _DATES and w not in _FLOUS}
        for n, f, *_ in s.V:
            if n == "jm": a, b = f.split("/"); s.nb |= {a, b}; s.d |= {"m"+x for x in (a, b) if int(x) < 13}
        s.d |= {f for f, w in (("m3", "mars|march"), ("m5", "mai|may")) if re.search(rf"\b(?:{w})\b", s.t)}
        s.colle = re.sub(r"[^a-z0-9]", "", s.t)
        s.rac, s.ide = {}, {}
        for k, (w, *_) in enumerate(s.M):
            F, I = idees(w)
            for f in F: s.rac.setdefault(f, []).append(k)
            for i in I: s.ide.setdefault(i, []).append(k)
        s.tous = {w for w in re.findall(r"[a-z]{2,}", s.t)}; return s.__dict__[nom]
    def nie(s, k):
        if s.cl[s.M[k][4]][2]: return True
        if s.ec is None: s.ec = [m.span() for m in _ECARTE.finditer(s.t) if not re.search(r"(?:\bnot|n't|\bnever|\bn') ?$", s.t[:m.start()])]
        return any(a <= s.M[k][1] < b for a, b in s.ec)
    def pres_non(s, k):
        """Un « non » assez pres de ce mot pour porter sur lui, dans la meme phrase."""
        _, a, b, i, _ = s.M[k]; p, q = s.phr[i]; ap = re.split(r"[,;:]|\b(?:et|and|mais|but)\b", s.t[b:min(q, b+32)])[0]
        return s.nie(k) and not s.cl[s.M[k][4]][1]-s.cl[s.M[k][4]][0] > 90 or s.ec and any(x <= a < y for x, y in s.ec) or bool(_NON.search(_AUTRE_IDEE.split(s.t[max(p, a-60):a])[-1])) or bool(_NON.search(ap))
    def phrase(s, i): return s.x[s.phr[i][0]:s.phr[i][1]].strip() if 0 <= i < len(s.phr) else ""
    def ou(s, w):
        """Les places ou l'idee de ce mot est dite."""
        F, I = idees(w); R = set()
        for f in F: R.update(s.rac.get(f, ()))
        for i in I: R.update(s.ide.get(i, ()))
        return R
    def langue(s):
        if not hasattr(s, "_l") or s._l is None: M = re.findall(r"[a-z']+", s.t); s._l = sum(x in A.FR for x in M), sum(x in A.EN for x in M)
        return s._l
    def net(s, w):
        """Le mot lui-meme s'il y est ; sinon seulement, les idees voisines."""
        return {k for f in idees(w)[0] for k in s.rac.get(f, ())} or s.ou(w)
    def flou(s, w):
        """Pour un mot introuvable : une faute de frappe, un mot colle, un synonyme donne par le dictionnaire. Plus lent : seulement quand il le faut."""
        if len(w) > 3 and re.search(r"\b"+r"-?".join(w.replace("_", ""))+r"s?\b", s.t): return {-1}      # « wifi », « Wi-Fi »
        if len(w) > 4 and w.replace("_", "") in s.colle or len(w) == 4 and w in s.colle and w not in s.tous and _inconnu(w): return {-1}
        V = [x for x, *_ in s.M]
        if 2 < len(w) < 6 and not idees(w)[1] and (z := w.rstrip("s")) and len(z) > 2 and (R := {k for k, x in enumerate(V) if x.startswith(z) and len(x) > len(z)+2}): return R      # « env », « vars », « config »
        if len(w) > 3 and _inconnu(w) and (c := difflib.get_close_matches(w, set(V) | {x for x in s.tous if len(x) > 3}, 1, .75 if len(w) > 5 else .8)): return {k for k, x in enumerate(V) if x == c[0]} or {-1}
        if len(w) > 3 and "_" not in w:
            G = {h for g in {w} | _lemmes(w) for h in _synonymes(g) if h not in VIDES}
            for h in G:
                if (R := set(s.rac.get(racine(h), ()))) and not (h in ("chose", "page")): return R      # un seul saut : le synonyme lui-meme, pas la famille du synonyme
            if s.syn is None:                                                               # synonyme -> places, calcule une fois par texte
                X = {x: {x} | _lemmes(x) for x in V if len(x) > 3 and "_" not in x}; _charge({g for G_ in X.values() for g in G_}); s.syn = {}
                for k, x in enumerate(V):
                    for h in {h for g in X.get(x, ()) for h in _synonymes(g)}: s.syn.setdefault(h, set()).add(k)
            R = {k for g in {w} | _lemmes(w) for k in s.syn.get(g, ())}
            if R: return R
        return set()
    def a(s, n, f):
        """La valeur f de nature n est-elle dans ce texte, sous une forme ou une autre ?"""
        if n == "date": return f in s.d or f in ("j5", "j6") and bool(re.search(r"\bweek-?ends?\b", s.t))
        if n == "jm": a, b = f.split("/"); return any(x in s.nb and "m"+y in s.d for x, y in ((a, b), (b, a)))
        if n == "heure":
            v = int(f); return bool({v, (v+720) % 1440} & s.h) or v % 60 == 0 and (str(v//60) in s.nb or str(v//60 % 12) in s.nb) or v % 60 == 30 and bool(re.search(r"\b(?:demie?|half)\b", s.t)) and (str(v//60) in s.nb or str(v//60 % 12) in s.nb)
        if f in s.nb or str(int(float(f)*60) if len(f) < 9 else -1) in {str(h) for h in s.h} or f in _AUTREMENT and re.search(_AUTREMENT[f], s.t): return True
        if "." in f: p, q = f.split("."); return p in s.nb and (q in s.nb or q == "5" and bool(re.search(r"\bdemie?|half\b", s.t))) or _plein(str(float(f)*1000)) in s.nb
        if len(f) > 6: return f in s.colle or f.rstrip("0") in s.nb
        v = int(f); return any(v and v % k == 0 and v//k > 1 and re.search(rf"(?<!\d){v//k} ?(?:{u})\b", s.t) for k, u in ((60, "h|heures?|hours?|min|minutes?"), (7, "semaines?|weeks?"), (12, "ans?|annees?|years?")))
@lru_cache(16)
def lire(x): return Lu(x)
@lru_cache(512)
def lire_unite(x): return Lu(x)

# ---------- ce que la personne a remplace en route ----------
_TOURNE = re.compile(r"\b(?:euh|uh|oups|oops|non|nan|nah|nope|no|wait|attends?|actually|finalement|en fait|plutot|enfin|pardon|sorry|scratch that|i mean|je voulais dire|rather|ou plutot|make it|disons|allez|nn|instead|maintenant)\b")
_HESITE = re.compile(_TOURNE.pattern+r"|\b(?:bon|bref|can stretch|du coup)\b")
def _remplaces(L):
    """{(debut, fin)} des valeurs suivies de pres d'un changement d'avis et d'une autre valeur de meme nature : leur disparition est normale."""
    Z = set()
    for m in _TOURNE.finditer(L.t):
        ap = next((v for v in L.V if m.end() <= v[2] < m.end()+60), None)
        for v in ([y for y in L.V if m.end() <= y[2] < m.end()+60]):
            av = [x for x in L.V if x[3] <= m.start()+1 and m.start()-x[3] < 60 and x[0] == v[0] and x[1] != v[1]]
            if av: Z.add(av[-1][2:4]); break
    for m in re.finditer(r"\b(?:pas|not|non pas|isn't|rather than|instead of|au lieu de|plutot que) (?:a |at |le |la |the |les |on |de )?", L.t):      # « 6 pas 5 »
        Z |= {v[2:4] for v in L.V if v[2] == m.end()}
    return Z
def _ecartees(L):
    """« le 20 pas le 12 » : la valeur ecartee n'a pas a etre redite. Il faut l'autre valeur, de meme nature, juste avant ; « pas le lundi » seul reste exige."""
    Z = set()
    for m in re.finditer(r"\b(?:pas|not|non pas|rather than|instead of|au lieu de|plutot que),? (?:a |at |le |la |the |les |on |de |au )?", L.t):
        for v in L.V:
            if v[2] == m.end() and any(x[0] == v[0] and x[1] != v[1] and 0 <= m.start()-x[3] < 14 for x in L.V): Z.add(v[2:4])
    return Z
def _laisses(L):
    """Les mots juste avant un changement d'avis (« place du marche non pardon ») : ils pesent peu."""
    Z = set()
    for m in _TOURNE.finditer(L.t):
        if m[0] in ("no", "non", "pas", "enfin", "actually", "finalement", "en fait", "maintenant", "instead", "allez", "disons", "make it", "rather", "plutot") and not re.search(r"[,.;…]\s*$|\b(?:ah|oh|euh|bah|well|mais) $", L.t[:m.start()]) and not re.match(r"\s*[,.]|\s+(?:pardon|wait|attends?|plutot|sorry)\b", L.t[m.end():]): continue
        d = max([x.end() for x in re.finditer(r"[,.;!?\n]\s", L.t[:max(0, m.start()-2)])] or [0]); Z |= {k for k, w in enumerate(L.M) if d <= w[1] < m.start()}
    return Z
_BOUGE = re.compile(r"\b(?:decal\w*|report\w*|repouss\w*|deplac\w*|avanc\w*|pass(?:e|er|ent) (?:a|au|de)|mov(?:e|ed|ing)|postpon\w*|reschedul\w*|push\w*|au lieu d|instead of)")      # « l'entrainement de mercredi est decale a jeudi » : les deux jours comptent
def _avis(msg, lang):
    """Les decisions sures du module voisin (avis.py), s'il est la : [(ancien, nouveau, debut, fin)]."""
    try: import avis
    except Exception: return None
    def place(d): o = d.get("ou_ancien"); return (o[0] if isinstance(o, (list, tuple)) and o else o if isinstance(o, int) else d.get("debut")) or 0
    try: return [(cle(str(d.get("ancien") or "")), cle(str(d.get("nouveau") or "")), int(place(d)), int(d.get("fin") or 0), bool(d.get("sur"))) for d in avis.decisions(msg, lang) if d.get("nature") not in ("reprise", "maintien", "demande")]      # ces trois-la parlent d'unites entieres : la carte les range deja
    except Exception: return []                                                             # un voisin qui trebuche ne doit pas nous arreter

# ---------- conditions et limites ----------
_SI = re.compile(r"\b(?:sauf si|a moins que|except if|unless|only if|seulement si|tant que|as long as|jusqu'a ce que|until|till|(?:a|sous) condition (?:que|de)|provided|in case|au cas ou|en cas de|if|si|s'(?=ils?\b)|whenever|des que|as soon as|once)\b")
_PAS_SI = re.compile(r"\b(?:ask\w*|told|tell|know|see|check|wonder\w*|sure|sais|savoir|demande\w*|dis|dire|dites|voir|verifi\w*|regarde|sure|as|comme|like|even|meme|et|what|and|pas|note|not|find out|look) (?:me |moi |lui |him |her |them |leur |nous )?$|\b(?:is|est) $")
_SI_DIT = re.compile(r"\b(?:si|s'ils?|s'(?=il)|if|whether|unless|sauf|except\w*|condition\w*|provided|providing|cas|case|lorsqu\w*|quand|when|whenever|des|tant que|as long as|until|till|jusqu\w*|before|avant|a moins|selon|depending|au cas|sinon|otherwise|assuming|suppos\w*|only|seulement|once|une fois|after|apres|pourv\w*|en l'absence|possible|possibl\w*|ideal\w*|since|vu que|de preference|eventuel\w*|malgre|should (?:the|he|she|it|they|you|we|i))\b")
_VOEU = re.compile(r"\bsi (?:c'est |tu |vous )?(?:possible|peux|pouvez|veux|voulez|besoin|ca te|t'as le temps|tu as le temps)|if (?:it's |that's |you )?(?:possible|can|could|want|need|like|don'?t mind|have time|that makes sense)|s'il (?:te|vous) plait|si bien|si (?:grand|gros|petit|beau|vite)\w*")
_MAXI = re.compile(r"\b(?:max\w*|tops|at most|(?:pas|no|not) (?:plus|more|longer)(?: (?:de|d'|than|que))?|up to|jusqu\w*|moins de|less than|under|below|within|d?epass\w*|exce\w*|limit\w*|plafon\w*|au plus|or less|ou moins|capped?|only|seulement|en|in|fewer|sous|courte?|short)\b"); _MINI = re.compile(r"\b(?:min(?:imum|i|imal\w*)?|at least|au moins|plus de|more than|over|pas moins|no less|minimum de|or more|ou plus|at minimum)\b(?! (?:possible|\d+ ?min))")
_COMP = re.compile(r"\b(?:(plus d(?:e |')|(?:more|longer|bigger|larger|higher|greater|later) than |over |above |au[- ]dela d(?:e |')|au[- ]dessus d(?:e |'))|(moins d(?:e |')|(?:less|fewer|shorter|smaller|lower) than |under |below |en[- ]dessous d(?:e |')))(?:about |around |environ |les |the )?[$€£]? ?$")
_NIE_COMP = re.compile(r"\b(?:ne|pas|jamais|sans|not|no|never|nothing|rien|without|cannot|cant|dont|doesnt|shouldnt|mustnt|wont)\b|n't\b|\bn'(?!t\b)")
_PAS_NIE = re.compile(r"\b(?:n')?(?:oubli\w*|hesit\w*) (?:surtout )?pas\b|\b(?:not|n't|never) (?:forget|hesitate|only|just|sure)\b|\bpas (?:seulement|que|mal|sur|grave)\b|\bno (?:problem|worries)\b")
def compare(t, a):
    """« ca doit pas faire plus de 200 » : max ; « not less than 200 » : min ; « plus de 200 » : min. None sans comparaison juste devant la valeur."""
    z = re.split(r"[,.;:!?()\n]|\b(?:mais|but|because|car|parce|puisque|since|et|and|donc|so)\b", t[max(0, a-60):a])[-1]; m = _COMP.search(z)
    if not m: return None
    nie = bool(_NIE_COMP.search(_PAS_NIE.sub(" ", z[:m.start()]))); return "max" if bool(m[1]) == nie else "min"
def _limite(L, a, b):
    """« max », « min » ou None, pour la valeur placee en a:b."""
    if c := compare(L.t, a): return c
    av, ap = L.t[max(0, a-22):a], L.t[b:b+26]; ap = re.split(r"[,.;!?]", ap)[0]; av = re.split(r"[,.;!?]", av)[-1]
    if re.search(r"(?:\bne |n'|\bpas |\bnot |n't |\bnever |\bsans )(?:pas |jamais |should |must )?(?:d?epass\w*|exced\w*|exceed\w*|go over)", av) or re.search(r"\b(?:(?:no|not|nothing) (?:longer|bigger|larger|higher|later) than|nothing (?:over|above|more than)|rien (?:au[- ]dessus|de plus) d[e'])", av): return "max"
    if re.search(r"\b(?:max\w*|tops|at most|(?:pas|no|not) (?:plus|more)|up to|moins de|less than|under|below|au plus|within)\b", av+" | "+ap) and not re.search(r"\b(?:au moins|at least)\b", av): return "max"
    if re.search(r"\b(?:au moins|at least|minimum|min(?=\W*$)|plus de|more than)\b", av) and not re.search(r"\b(?:pas|no|not) (?:plus|more)", av) or re.search(r"\b(?:minimum|mini|au moins|at least|or more|ou plus)\b", ap): return "min"

# ---------- la mesure d'une unite ----------
_MOTS_LIMITE = set("max maximum maxi min minimum mini longer longue long longs depasser depasse depasses depassent excede exceder exceed exceeds bigger larger limite limit limited limiter shorter plafond".split())
_ENV = set("avec with pour for dans in sur on sans without".split())
def poids(w):
    F, I = idees(w); leg = table().legers
    if w in ("ready", "chat", "frere", "type", "fine", "keeps", "keep", "garde", "only", "seulement", "uniquement") or w in _ACTES or I and I <= leg | {-1}: return .4
    return 1. if len(w) > 3 or I else .8
_ENUM = re.compile(r"(?:[^\s,.;:!?]+(?: [^\s,.;:!?]+){0,4}, ){2,}[^,.;:!?]+")                       # au moins trois termes courts entre virgules
_REACTION = re.compile(r"\s*(?:(?:that's|thats|it's|its|c'est|c|this is|ca) (?:trop |so |pas |not |really |vraiment |just )?[a-z]+|(?:love|j'adore) (?:it|ca|the \w+))\W*")
class Unite:
    """Une unite lue : ses mots avec leur poids, ses valeurs exigees, ce qu'elle nie."""
    suite = ""
    def __init__(s, u, L, hors, vieux, dites):
        s.u, s.L = u, L; s.id = u.get("id"); s.type = u.get("type") or "demande"; s.statut = u.get("statut") or "garde"; R = hors; Z = _laisses(L)
        s.exiges = []                                                                       # [(nature, forme, debut, fin, ecrit)]
        carte = {(getattr(f, "debut", None) or 0)-(u.get("debut") or 0) for f in u.get("faits") or () if hasattr(f, "debut")}; sait = u.get("faits") is not None and (bool(carte) or not u["faits"])
        for n, f, a, b in L.V:
            if (a, b) in R or n == "nombre" and f == "1": continue
            if sait and _HESITE.search(L.t) and not any(a-2 <= x < b for x in carte): continue      # la carte a lu « 60, bon 50 » et n'a garde que 50
            s.exiges.append((n, f, a, b, L.x[a:b]))
        s.noms = _noms(u, L)
        s.W = [(k, w, (.25 if k in Z or any(p <= a < q for p, q in vieux) else 1.)*poids(w)) for k, (w, a, *_) in enumerate(L.M)]
        if L.V: s.W = [(k, w, .15 if w in _MOTS_LIMITE and any(v[0] == "nombre" and L.M[k][1]-14 <= v[3] and v[2] <= L.M[k][2]+14 for v in L.V) else p) for k, w, p in s.W]      # « no longer than 2 pages » : la valeur porte le sens
        s.exiges = [e for e in s.exiges if not any(m.start() <= e[2] < m.end() for m in _CODE.finditer(L.t))]
        s.ecarte = [m.span() for m in _ECARTE.finditer(L.t)]; s.W = [(k, w, p) for k, w, p in s.W if not any(a <= L.M[k][1] < a+6 for a, _ in s.ecarte)]      # « leave my name out » : « leave » n'est qu'un refus
        s.double = bool(_DOUBLE.search(L.t)); s.nie = any(c[2] for c in L.cl) and not s.double; s.listes = [m.span() for m in _ENUM.finditer(L.t)]
def _valeur(f):
    if isinstance(f, dict): f = f.get("valeur") or f.get("texte") or f.get("forme") or ""
    elif isinstance(f, (list, tuple)): f = next((x for x in reversed(f) if isinstance(x, str) and x), "") if len(f) < 3 else str(f[1])
    return str(f)
def _nature(f):
    if isinstance(f, dict): return str(f.get("nature") or f.get("type") or "")
    return str(f[0]) if isinstance(f, (list, tuple)) and len(f) > 1 else ""
_CAP = re.compile(r"(?<![\w'’.-])(?:[LlDdJjMmTtSsCcNn]['’])?(?P<n>[A-ZÀ-Ý][\wÀ-ÿ]+(?:[-'’][A-ZÀ-Ý]?[\wÀ-ÿ]+)*)")
_CODE = re.compile(r"(?<![\w@/.])(?=[\w-]*\d[\w-]*)(?!\d+(?:x\d+|(?:h|e|k|m|min|am|pm|er|eme|st|nd|rd|th)\d{0,2})\b)(?:\d+[a-z]+\d[\w-]*|\d{2,}[a-z]{1,2}-?\d+[\w-]*|[a-z]{1,4}-?\d{3,}[\w-]*|[a-z]+\d+[a-z]+\d+[\w-]*|\d{3,}-[a-z\d]+)(?!\w)")      # 8R55120, 47B12, 1Z999AA10
_LIEN = re.compile(r"https?://[^\s,;)\"»]+|\bwww\.[^\s,;)\"»]+|[\w.+-]+@[\w-]+\.[\w.]+\w|(?<![\w@.])[a-z][\w-]*\.(?:com|org|net|fr|ch|io|app|dev|co\.uk|be|ca|eu|pdf|docx?|xlsx?|csv|txt|py|js|ts|html|css|json|png|jpe?g|mp[34]|zip)\b(?:/[^\s,;)\"»]*)?|(?<![\w@.])@[\w.]{3,}")
def _noms(u, L):
    """Les noms propres, liens et codes exiges : ceux que la carte donne, sinon les majuscules inconnues du dictionnaire."""
    R = []
    for f in u.get("faits") or ():
        v, n = _valeur(f).strip(), cle(_nature(f))
        if all(z in VIDES for z in re.split(r"[-' ]+", cle(v))): continue     # « Peux-tu » n'est pas un nom
        if v and not valeurs(cle(v)) and (n[:3] in ("nom", "lie", "cod", "adr", "che") or not n and (re.search(r"[A-ZÀ-Ý]|[/@_\\.]", v))) and cle(v) in L.t: R.append(v)
    M = re.findall(r"[^\W\d_]{2,}", L.x); titre = sum(m[0].isupper() for m in M) > max(3, .4*len(M))
    if not u.get("faits"):
        for m in _CAP.finditer(L.x):
            w = re.sub(r"['’]s$", "", m["n"]); c = cle(w)
            debut = not re.search(r"[\w,'’)] $|['’]$", L.x[:m.start("n")])                  # la majuscule d'un debut de phrase ne prouve rien
            if c not in VIDES and not all(z in VIDES for z in re.split(r"[-']", c)) and c not in _DATES and not w.isupper() and len(c) > 2 and (not titre if not debut else not all(z in VIDES or not _inconnu(z) for z in re.split(r"[-']", c))): R.append(w)
    if len(L.t) == len(L.x):
        for r in (_CODE, _LIEN):
            for m in r.finditer(L.t):
                x = L.x[m.start():m.end()].rstrip(".!?:")
                if not any(x in v for v in R): R = [v for v in R if v not in x]+[x]
    return list(dict.fromkeys(R))
_VILLES = {"londres": "london", "geneve": "geneva", "bale": "basel", "berne": "bern", "lisbonne": "lisbon", "barcelone": "barcelona", "bruxelles": "brussels", "vienne": "vienna", "venise": "venice", "rome": "roma", "espagne": "spain", "italie": "italy", "allemagne": "germany", "angleterre": "england", "suisse": "switzerland", "japon": "japan", "chine": "china", "insta": "instagram", "fb": "facebook", "yt": "youtube", "vscode": "vs code"}
_VILLES |= {v: k for k, v in _VILLES.items()}
def _nom_dit(v, T):
    c = cle(v)
    if _LIEN.fullmatch(c): return re.sub(r"^(?:https?://)?(?:www\.)?|/$", "", c) in T.t
    k = re.sub(r"[^a-z0-9]", "", c)
    if _CODE.fullmatch(c): return k in T.colle                                              # un code se rend tel quel ou pas du tout
    if not k or k in T.colle or _VILLES.get(c, "\0") in T.t or A.ABR.get(c) and any(w in T.tous for w in re.findall(r"[a-z]{4,}", cle(A.ABR[c]))): return True
    if re.fullmatch(r"[a-z' -]+", c): return bool(difflib.get_close_matches(c, T.tous, 1, .78 if len(c) > 4 else .85)) or bool(len(c) > 3 and T.ou(c))
    return len(k) > 11 and difflib.SequenceMatcher(None, k, T.colle, False).find_longest_match(0, len(k), 0, len(T.colle)).size > .7*len(k)
_DUREES = set("minute minutes min mn heure heures hour hours seconde secondes jour jours day days mois month months semaine semaines week weeks".split())
def _trouve(U, T, tout=False):
    """{place du mot dans l'unite: places dans le texte}. Le dictionnaire n'est ouvert que si les idees ne suffisent pas."""
    R = {k: T.ou(w) for k, w, _ in U.W}; tot = sum(p for *_, p in U.W); vu = sum(p for k, _, p in U.W if R[k])
    if tout or vu < .8*tot or _bouts_perdus(U, R):
        for k, w, _ in U.W:
            if not R[k]: R[k] = T.flou(w) or ({-1} if w in _DUREES and any(v[0] == "nombre" and v[1] in _AUTREMENT and v[1] not in T.nb and 0 <= U.L.M[k][1]-v[3] < 3 and T.a("nombre", v[1]) for v in U.L.V) else set())      # « 30 minutes » : « half an hour »
    return R
_BOUT = re.compile(r"\s*(?:[,;:.!?\n]\s*|\b(?:et|and|mais|but|avec|with|pour|for|parce que|because|car|sans|without|or|ou|ainsi que|puis|then|qui|who|which)\b)")
def _bouts(L):
    B = [0]+[m.end() for m in _BOUT.finditer(L.t)]+[len(L.t)]; return [(a, b) for a, b in zip(B, B[1:]) if b > a]
_DISCOURS = re.compile(r"\b(?:je (?:sais|crois|pense|veux dire|te jure)|j'avoue|tu (?:vois|sais)|you know|i (?:think|guess|mean|swear)|honestly|honnetement|c'est (?:tout|relou|chiant|mort|bon)|that's (?:it|all)|trust me|lol|mdr)\b")
def _bouts_perdus(U, R):
    """Les bouts de l'unite (entre virgules, « et », « avec »...) dont AUCUN mot ne se retrouve, et qui pesent au moins un vrai mot."""
    P = []; L = U.L
    for a, b in _bouts(L):
        liste = any(x <= a < y for x, y in U.listes)
        W = [(k, w, p) for k, w, p in U.W if a <= L.M[k][1] < b]; q = sum(p for *_, p in W)
        if W and not any(R[k] for k, *_ in W) and (q >= 1.7 or q >= .95 and len(W) < 3 and any(a <= v[2] < b for v in L.V if v[0] == "nombre") or liste and q >= .95 and len(W) <= 3) and not _DISCOURS.search(L.t[a:b]): P.append((a, b, q))
    return P
def _ancre(U, R, T, rang):
    """La phrase du texte ou l'unite se dit le mieux ; a egalite, celle qui tombe a la bonne place dans l'ordre du message."""
    S = [0.]*len(T.phr)
    for k, _, p in U.W:
        for i in {T.M[q][3] for q in R[k] if q >= 0}: S[i] += p/len({T.M[q][3] for q in R[k] if q >= 0})**.5
    for n, f, a, b, _ in U.exiges:
        for x in T.V:
            if x[:2] == (n, f):
                for i, (c, d) in enumerate(T.phr):
                    if c <= x[2] < d: S[i] += 1
    if not S or max(S) <= 0: return -1, S
    return max(range(len(S)), key=lambda i: S[i]-.3*abs(i/len(S)-rang)), S

# ---------- les objets et leurs valeurs ----------
_COUPE_PAIRE = re.compile(r"[;:!?\n()]|[.,](?!\d)|\b(?:et|and|mais|but|puis|then|while|tandis que)\b")
def _actes(L, a, b):
    """[(idee du verbe, ce sur quoi il porte)] dans ce morceau, pour les seuls verbes qui ont un contraire."""
    C = table().contre; m = [k for k, w in enumerate(L.M) if a <= w[1] < b]
    if not 2 <= len(m) <= 7: return []
    R = [(k, i) for k in m for i in idees(L.M[k][0])[1] if i in C]
    if not R or len({k for k, _ in R}) != 1 or any(L.cl[L.M[k][4]][2] for k in m): return []
    k0 = R[0][0]; S = set()
    for k in m:
        if k != k0: F, I = idees(L.M[k][0]); S |= {("r", f) for f in F} | {("i", i) for i in I}
    return [(i, S) for _, i in R] if S else []
def _paires(L, garder=lambda a, b: True, noms=()):
    """[(nature, valeur, {idees et racines a cote}, {mots})] pour les morceaux qui portent une seule valeur de cette nature."""
    P = []; B = [0]+[m.end() for m in _COUPE_PAIRE.finditer(L.t)]+[len(L.t)]
    for a, b in zip(B, B[1:]):
        V = [v for v in L.V if a <= v[2] < b and garder(v[2], v[3])]
        for i_, o in _actes(L, a, b): P.append(("acte", i_, o, a))
        if noms and len(q := {w for w in (L.M[k][0] for k in range(len(L.M)) if a <= L.M[k][1] < b) if w in noms}) == 1:
            w_ = next(iter(q)); S = set()
            for k, w in enumerate(L.M):
                if a <= w[1] < b and w[0] != w_ and poids(w[0]) > .5: F, I = idees(w[0]); S |= {("r", f) for f in F} | {("i", i) for i in I}
            if S: P.append(("nom", w_, S, a))
        for n in ("nombre", "heure"):
            if len(W := [v for v in V if v[0] == n]) != 1: continue
            m = [k for k, w in enumerate(L.M) if a <= w[1] < b]; S = set()
            for k in m: F, I = idees(L.M[k][0]); S |= {("r", f) for f in F} | {("i", i) for i in I}
            S |= {("d", v[1]) for v in V if v[0] == "date"}
            if S: P.append((n, W[0][1], S, a))
    return P
def _croises(LU, T):
    """Les valeurs donnees a un autre objet : {(nature, valeur)}. Il faut que les deux objets soient distincts, et que l'echange soit net."""
    noms = T.gens; C = table().contre; P = [p+(U,) for U in LU for p in _paires(U.L, lambda a, b, U=U: any(x[2] == a for x in U.exiges), noms)]; Q = _paires(T, noms=noms); R = {}
    for i, (n, v, S, _, U) in enumerate(P):
        for n2, v2, S2, _, U2 in P[i+1:]:
            if n != n2 or v == v2 or n == "acte" and v2 not in C.get(v, ()): continue
            x, y = S-S2, S2-S
            if not x or not y: continue
            q1 = [q for q in Q if q[0] == n and q[1] == v]; q2 = [q for q in Q if q[0] == n and q[1] == v2]
            if len(q1) > 1: q1 = [q for q in q1 if q[2] & (x | y)]                          # le meme nombre sert ailleurs : on ne garde que la phrase qui parle de ces deux objets
            if len(q2) > 1: q2 = [q for q in q2 if q[2] & (x | y)]
            if len(q1) > 1 or len(q2) > 1: continue
            a, b = (q1[0][2] if q1 else set()), (q2[0][2] if q2 else set()); a, b = a-b, b-a
            if q1 and q2 and y & a and x & b and (n in ("acte", "nom") or not x & a and not y & b): R[(id(U), n, v)] = R[(id(U2), n, v2)] = 1      # echange complet
            elif n in ("acte", "nom"): continue
            elif q1 and not q2 and y & a and not x & a and not T.a(n, v2): R[(id(U2), n, v2)] = 1       # la valeur du premier est passee au second, la sienne a disparu
            elif q2 and not q1 and x & b and not y & b and not T.a(n, v): R[(id(U), n, v)] = 1
    return R
def _personnes(LU, T):
    """Les noms propres dits des deux cotes. Le texte rendu a de bonnes majuscules ; le message, souvent aucune."""
    N_ = {cle(m["n"]) for L in [T]+[U.L for U in LU] for m in _CAP.finditer(L.x) if re.search(r"[\w,'’)] $|['’]$", L.x[max(0, m.start("n")-3):m.start("n")]) or _inconnu(cle(m["n"]))}
    dits = {w for U in LU for _, w, _ in U.W}; return {w for w in N_ if w in dits and w in T.tous and w not in VIDES and w not in _DATES and not table().de.get(w)}
_VERS = re.compile(r"\b(tell|ask|remind|inform|warn|notify|email|text|call|let|give|send|dis|dit|dire|demande[rsz]?|rappelle[rz]?|previens|prevenir|informe[rz]?|annonce[rz]?|explique[rz]?|ecris|ecrire|envoie|envoyer|appelle[rz]?|appeler|donne[rz]?|avertis|avertir|signale[rz]?|write)(?:[- ](?:moi|un|une|a|an|le|la|mail|message|sms|e-mail|text|note|mot))* (?:to |at |d')?([a-z][a-z-]{1,})\b")
def _dest(L, noms): return [(m[1], m[2]) for m in _VERS.finditer(re.sub(r"\b(appeler|appelle|prevenir|avertir) ", r"\1 ", L.t)) if m[2] in noms]
def _qui_a_qui(U, T, noms):
    """« dis a Lea que Tom ne vient pas » rendu par « dis a Tom que Lea ne vient pas » : le meme verbe s'adresse a l'autre personne de la phrase."""
    if len(ici := {w for _, w, _ in U.W} & noms) < 2: return None
    A_, B_ = _dest(U.L, ici), _dest(T, ici)
    for v, x in A_:
        J = [n for w, n in B_ if w == v or idees(w)[1] & idees(v)[1] or {v, w} <= set("tell inform notify warn let dis dire dit previens prevenir informe avertis avertir annonce signale".split())]
        if len(J) == 1 and J[0] != x and sum(w == v for w, _ in A_) == 1: k = T.t.find(J[0]); return next((i for i, (a, b) in enumerate(T.phr) if a <= k < b), 0), f"{x}, pas {J[0]}"
_REJET = re.compile(r"(?:\bet |\band |\bbut |\bmais )?\b(?:non pas|pas|not|instead of|rather than|au lieu de|plutot que)[ ,]+(?!(?:de|d'|un|une|a|an|any|que|si|tres|trop) )(?:(?:a|to|the|le|la|les|au|aux|at|on|for|pour|avec|with|by|par|in|en|my|mon|ma|celui de|celle de) |l')*([a-z0-9]+(?::\d\d)?)")
_PRONOMS = set("moi toi lui elle nous vous eux me him her us you them".split())
def _rejets(L):
    """{ce qui est ecarte : (debut, fin)} : « 18 pas 15 » -> n15, « mon pere, pas moi » -> moi."""
    R = {}; V = {v[2]: v for v in L.V}; M = {w[1]: w[0] for w in L.M}
    for m in _REJET.finditer(L.t):
        a = m.start(1)
        if re.search(r"\bn(?:e |')[^,.;]{0,25}$|\b(?:ai|as|a|avons|avez|ont|suis|es|est|sont|was|were|is|are|am|do|does|did|has|have|had|will|would|can|could|should|je [a-z]+|tu [a-z]+) $|[a-z]'(?:m|re) $", L.t[:m.start()]) and a not in V: continue      # « j'ai pas dit » : un verbe nie, pas un choix entre deux choses
        if a in V: R[V[a][:2]] = m.span()
        elif a in M: R[("mot", M[a])] = m.span()
        elif m[1] in _PRONOMS: R[("mot", m[1])] = m.span()
    return R
def _a_l_envers(U, T):
    """« 18 pas 15 » rendu « 15, pas 18 » : ce qui etait voulu est ecarte, et ce qui etait ecarte est affirme."""
    A_ = _rejets(U.L); B_ = _rejets(T) if A_ else {}
    for (n, x), (p, q) in A_.items():
        for (n2, y), (c, d) in B_.items():
            if (n == "mot") != (n2 == "mot") or (n, x) == (n2, y) or n != n2: continue
            if n == "mot":
                veut = y not in _PRONOMS and any(idees(w)[0] & idees(y)[0] or idees(w)[1] & idees(y)[1] for k, w, _ in U.W if not p <= U.L.M[k][1] < q) or y in _PRONOMS and re.search(rf"\b{y}\b", U.L.t[:p]+" "+U.L.t[q:])
                dit = any(m.start() < c or m.start() >= d for m in re.finditer(rf"\b{re.escape(x)}\b", T.t)) if x in _PRONOMS else any(k >= 0 and not c <= T.M[k][1] < d for k in T.net(x))
            else: veut = any(v[:2] == (n2, y) and not p <= v[2] < q for v in U.L.V); dit = any(v[:2] == (n, x) and not c <= v[2] < d for v in T.V)
            if veut and dit: return next((i for i, (a, b) in enumerate(T.phr) if a <= c < b), 0), U.L.x[max(0, p-20):q].strip()
_FINAL = re.compile(r"\b([a-z]{4,})\b.*\b(?:\1[a-z]* pas|(?:pas|don'?t|do not|not) \1)[ ,]+(?:mais |but |just |plutot |juste )?([a-z]{4,})")
_TIENT = re.compile(r"\bje (?:maintiens|persiste|reste (?:sur|a)|(?:la |le |les |l')?garde quand meme|ne change (?:rien|pas))|\bj'y tiens|\bi(?:'m| am)? (?:keep(?:ing)? it|stick(?:ing)?|stand(?:ing)? by|not changing|won't change)")
def _decision(U, T):
    """La derniere decision doit etre rendue : « annule, non annule pas, decale » ; « il trouve 40 trop cher mais je maintiens »."""
    L = U.L
    if (m := _FINAL.search(L.t)) and m[2] not in VIDES and T.ou(m[1]) and not (T.ou(m[2]) or T.flou(m[2])): return T.M[max(0, min(T.ou(m[1])))][3], m[2]
    if (m := _TIENT.search(L.t)):
        bouge = {table().noms.get(w) for w in ("changer", "baisser", "augmenter", "enlever", "remplacer", "annuler")}; soi = {i for _, w, _ in U.W for i in idees(w)[1]}
        q = [k for i in bouge-soi if i is not None for k in T.ide.get(i, ()) if not T.nie(k)]
        q = [k for k in q if any(T.phr[T.M[k][3]][0] <= v[2] < T.phr[T.M[k][3]][1] and v[:2] in {e[:2] for e in U.exiges} for v in T.V)]
        if q: return T.M[q[0]][3], L.x[m.start():m.end()]
_PAS_LUI = re.compile(r"\b(?:pas|not|non pas|instead of|rather than|au lieu de|plutot que|ni)[ ,]+(?:a |to |the |le |la |les |l'|avec |with |by |par |pour |for |de |du |chez )?([a-z]{3,})")
def _roles(L):
    """(noms ecartes, noms voulus) : « Karim conduit, pas Stephane »."""
    N_ = {m[1] for m in _PAS_LUI.finditer(L.t)}; C = {cle(m["n"]) for m in _CAP.finditer(L.x)}; return N_ & C, {c for c in C if c not in N_ and c not in VIDES and _inconnu(c)}

# ---------- les interdits ----------
_RAISON = re.compile(r"\b(?:car|because|cause|parce|sinon|otherwise|puisque|since|vu que|c'est|it's|il (?:est|a|aime)|elle (?:est|a|aime)|he (?:is|has)|she (?:is|has)|juste|just|mais|but|instead|plutot)\b")
_NU = set("mentionner mention mentionne mentionnes parler parle parles utiliser utilise use using dire dis say mettre include inclus ajouter ajoute add put want give donner donne faire proposer propose suggest suggere tell talk go start commence make".split())
_INTACT = re.compile(r"\b(?:leave|laisse[rz]?|keep|garde[rz]?) (.+?) (?:alone|as (?:it )?is|as they are|tranquilles?|tel\w* quel\w*|comme (?:ca|il est|elle est|c'est)|intacte?s?|untouched)\b")      # « leave the text alone » : un interdit sans « non »
def _vises(L, strict=False):
    """[[mots vises]] : un groupe par chose interdite. « sans sucre ni lait », « pas de violet, ni rose »."""
    G = []; u = _FAUX_NON.sub(lambda m: " "*len(m[0]), L.t)
    for m in _NON.finditer(u):
        if any("_" in w[0] and w[1] <= m.start() < w[2] for w in L.M): continue               # le « pas » fait partie d'une expression deja comprise (« pas cher », « not suck »)
        if strict and (m[0].strip() in ("non", "rien", "zero", "stop", "sauf", "except", "excepte", "skip", "rather than", "instead of", "plutot que") or m[0] == "no" and re.search(r"[,.;…]\s*$|\b(?:uh|oh|ah|wait)\s*$", u[:m.start()]) and re.match(r"\s*(?:the|it|a|an|my|\d)", u[m.end():])): continue
        if m[0].strip() in ("ne", "n'", "stop", "non", "no") and re.match(r"[ ,]*(?:\S+ ){0,2}(?:pas|jamais|rien|plus|not|aucune?|ni|wait|the|it|he|she|i)\b", u[m.end():]) and m[0].strip() != "no" or re.match(r"[ ,]*(?:wait|actually|en fait|attends?|sorry|pardon|finalement|plutot|rather)\b", u[m.end():]): continue
        if m[0].strip() in ("pas", "not") and re.match(r" (?:moi|toi|lui|elle|nous|vous|eux|me|him|her|us)\b", u[m.end():]): continue      # « pas moi qui paye » : on ecarte une personne, pas le verbe
        r = u[m.end():]; r = r[:next((x.start() for x in _RAISON.finditer(r)), len(r))]; r = r[:next((x.start() for x in re.finditer(r"[.;!?\n]|,(?!\s*(?:ni|nor|or|ou)\b)|\b(?:ni|nor|or|ou|et|and)\b", r)), len(r))]
        if re.match(r"(?:it's|c'est|he is|she is|il est|elle est)\b", u[m.end()+len(r):]) and re.search(r"\b(?:like|comme|que|that|think|croire)\s*$", r): continue      # « I don't want it looking like it's my opinion » : trop fin pour cette lecture
        g = [k for k, w in enumerate(L.M) if m.end() <= w[1] < m.end()+len(r)]
        if not g and re.search(r"\b(?:et|ni|mais|ou) $", u[:m.start()]): continue                   # « ... et pas » : la phrase est coupee, on ne sait pas quoi
        if not g and any(m.end() <= v[2] < m.end()+12 for v in L.V): continue                # « pas pour dimanche » : le refus porte sur une valeur
        if not g and re.match(r"\s*(?:[,.;!?]|$)", r) or not g and m[0].strip() in ("pas", "jamais"): g = [k for k, w in enumerate(L.M) if m.start()-22 <= w[1] < m.start()]      # « mon numero tu le mets pas », « fume pas »
        if len(g) > 1: g = [k for k in g if L.M[k][0] != "trop"]                                 # « pas trop long » : c'est « long » qui est vise
        if g: G.append(g)
    if not strict and (m := _INTACT.search(u)):
        g = [k for k, w in enumerate(L.M) if m.start(1) <= w[1] < m.end(1)]; G += [g] if g and not G else []
    if G:                                                                                   # la suite d'une liste : « pas de violet, rose ou mauve »
        for m in re.finditer(r"\b(?:ni|nor|or|ou)\b", u):
            g = [k for k, w in enumerate(L.M) if m.end() <= w[1] < m.end()+25 and not re.search(r"[,.;]|\b(?:ni|nor|or|ou)\b", L.t[m.end():w[1]])]
            if g and not any(set(g) & set(x) for x in G): G.append(g)
    return G
_MODIFIE = re.compile(r"\b(?:traduis\w*|traduir\w*|translat\w*|chang\w*|modifi\w*|touch\w*|resum\w*|raccourc\w*|shorten|summari\w*|arrondi\w*|round|corrig\w*|fix|edit|alter|supprim\w*|remov\w*|delet\w*|efface\w*|enlev\w*|retir\w*|vire[srz]?|coupe[srz]?|cut|reecri\w*|rewrite|reformul\w*|rephrase|remplac\w*|replace|deplac\w*|move|turn (?:off|on)|etein\w*|allum\w*|ferm\w*|ouvr\w*|close|shut|open)\b"); _CONSERVE = re.compile(r"\b(?:gard\w+|conserv\w+|laiss\w+|keep\w*|leav\w+|preserv\w*|inchange\w*|unchanged|intacte?s?|untouched)\b")
_ETAT = re.compile(r"\b(?:turn (off|on)|(etein)|(allum)|(ferm)|(ouv)|(clos)|(shut)|(open))"); _LANGUE = re.compile(r"\b(?:en|in|into|to) (francais|french|anglais|english|allemand|german|espagnol|spanish|italien|italian|portugais|portuguese|chinois|chinese|arabe|arabic)\b")
def _garde_tel(L, T, q):
    """« ne traduis pas les noms propres » : « garde les noms propres tels quels » (28/12). Le verbe qui conserve est dans le meme bout de phrase, et l'etat refuse n'y est pas (« leave the lights off »)."""
    a, b = T.phr[T.M[q][3]]; i, j = T.M[q][1:3]; c = r"[,;:]| (?:et|and|mais|but|puis|then) "; x = re.split(c, T.t[a:i])[-1]+" "+re.split(c, T.t[i:b])[0]
    return bool(_CONSERVE.search(x)) and not any(re.search(rf"\b{next(filter(None, m.groups()))}", x) for m in _ETAT.finditer(L.t))
def _interdit(U, T, autres):
    """(etat, manque, sur, places) d'un interdit."""
    L = U.L
    if U.double: return None
    if (z := _accord(L, T, U.suite)):
        places = {q for k, w, _ in U.W for q in T.net(w) if q >= 0}
        return z, [] if z == "dit" else [L.x.strip()], True, places
    if (m := _LANGUE.search(L.t)) and (V := {x[1][:4] for x in _LANGUE.finditer(T.t)}) and not {m[1][:4], {"fran": "fren", "fren": "fran", "angl": "engl", "engl": "angl"}.get(m[1][:4])} & V: return "dit", [], True, set()      # « n'ecris pas en anglais » : « Écris en français. »
    G = _vises(L); C = table().contre
    if not G:                                                                               # « dis pas a Julie que c'est cher » : tout y est, le refus a disparu
        if not U.nie or len(U.W) < 2 or U.ecarte: return None
        P = [{q for q in T.net(w) if q >= 0} for _, w, _ in U.W]; ph = {T.M[q][3] for x in P for q in x}
        if all(P) and len(ph) == 1 and not _NON.search(_FAUX_NON.sub(" ", T.t[slice(*T.phr[(i := min(ph))])])) and not _ECARTE.search(T.t) and not _SEUL.search(T.t): return "contredit", [L.x.strip()], True, set().union(*P)
        return None
    E, manque, places = [], [], set()
    for g in G:
        fort = [k for k in g if L.M[k][0] not in _NU and poids(L.M[k][0]) > .5] or [k for k in g if L.M[k][0] not in _NU] or g
        P = {k: T.net(L.M[k][0]) or T.flou(L.M[k][0]) for k in fort}; la = {q for x in P.values() for q in x}; mots = L.x[L.M[g[0]][1]:L.M[g[-1]][2]]
        nies = {q for k in fort for q in T.ou(L.M[k][0]) if T.nie(q)}; places |= la
        if nies or -1 in la or any(re.search(r"\b(?:allerg|intoler)\w* (?:(?:a|au|aux|to|la|le|les|l'|the) ?)*$", T.t[:T.M[q][1]]) for q in la if q >= 0): E.append("dit"); continue      # « sans gluten » : « ma fille est allergique au gluten »
        p0 = L.M[g[0]][1]; actes = [k for k, w in enumerate(L.M) if p0-25 <= w[1] <= L.M[g[-1]][1]]; opp = {o for k in actes for i in idees(L.M[k][0])[1] for o in C.get(i, ())}; autre = {q for o in opp for q in T.ide.get(o, ())}
        if la and any(T.M[p][3] == T.M[q][3] for p in la for q in autre) or autre and all(any(C.get(i) for i in idees(L.M[k][0])[1]) for k in g) and not la: E.append("dit"); places |= autre; continue      # « ne supprime pas les photos » : « garde les photos »
        if any(a.search(L.t) and b.search(T.t) for a, b in D.DIT): E.append("dit"); continue
        if la and _MODIFIE.search(L.t) and not _CONSERVE.search(L.t) and any(_garde_tel(L, T, q) for q in la if q >= 0): E.append("dit"); continue
        partage = any(L.M[k][0] in autres or idees(L.M[k][0])[0] & autres for k in fort); manque.append(mots)
        seul = bool(_SEUL.search(T.t)) and bool(re.search(r"\b(?:else|other|autre\w*|reste|rest|more|plus)\b", L.t))
        E.append("dit" if seul else "contredit" if la and all(T.net(L.M[k][0]) for k in fort) and not partage and all(P[k] for k in fort) else "absent")
        if E[-1] == "dit": manque.pop()
    if all(e == "dit" for e in E): return "dit", [], True, places
    if "contredit" in E: return "contredit", manque, True, places
    return ("absent" if "dit" not in E else "partiel"), manque, True, places

# ---------- les secrets et les demandes abandonnees ----------
_TAIRE = re.compile(r"\b(?:ne|n'|n’|sans|not|n't|never|without|no|aucune?|pas|eviter?|avoid|jamais)\b[^.!?]{0,40}\b(?:di[srt]\w*|mention\w*|parl\w*|precis\w*|revel\w*|evoqu\w*|indiqu\w*|allusion|say\w*|tell\w*|reveal\w*|disclos\w*|refer\w*|bring|explain\w*|expliqu\w*|detail\w*)\b|\b(?:secret|confiden\w*|private|prive|entre nous|between us|discret\w*|discreet\w*|silence|tais|taire|passe\w* sous)\b")
_ORDRE_TAIRE = re.compile(r"(?:\b(?:mais|but|et|and|par contre|surtout|except)\b[ ,]*)?(?:\b(?:ca|cela|ceci|that|this|it|celui-la)\b[ ,]*)?(?:tu (?:le |l'|en )?(?:dis|mentionnes?|precises?|parles?|gardes?) (?:pas|pour toi)|(?:ne )?(?:le |l'|en )?(?:dis|dites|mentionne|precise|parle) (?:le |lui |leur |en )?(?:pas|rien)(?: (?:ca|cela))?|(?:don'?t|do not|never) (?:say|mention|tell|include|bring up|write)(?: (?:him|her|them|it|that|this|anyone))*|personne (?:ne )?doit (?:le )?savoir|keep (?:it|that|this) (?:to yourself|quiet|secret|between us|private)|garde (?:ca|le) (?:pour toi|secret)|entre nous|between us|c'est (?:un )?secret|chut)[^,.;]*")
_ANNULE = re.compile(r"\b(?:annul\w*|cancel\w*|plus (?:besoin|necessaire|la peine|d'actualite)|no longer|not needed|ne \w+ plus|abandonn\w*|dropped|laisse tomber|skip|sans|without|instead|au lieu|remplac\w*|replac\w*|rather than|plutot que|finalement|retir\w*|remov\w*|enlev\w*)\b")
_LACHE = re.compile(r"\b(?:skip (?:it|that)|laisse(?:s|z)? tomber|forget (?:it|about|that)|never ?mind|nvm|annule|cancel|scrap (?:it|that)|drop (?:it|that)|oublie|on s'en fout|plus besoin|no need|pas la peine)\b")
def _revient(U, T, communs, retire=None):
    """Une chose a taire ou abandonnee est-elle dans le texte ? (oui, places). Seuls comptent les mots qu'aucune autre unite n'emploie."""
    vus, tot, pl = 0., 0., set(); net = 0
    for k, w, p in U.W:
        F, I = idees(w)
        if retire and any(a <= U.L.M[k][1] < b for a, b in retire) or F & communs[0] or I & communs[1]: continue
        p = poids(w); tot += p; R = T.ou(w) or (T.flou(w) if p >= .8 and _inconnu(w) else set())
        if R: vus += p; pl |= R; net += 1 if any(q >= 0 and idees(T.M[q][0])[0] & F for q in R) else .5      # le mot meme compte ; une idee voisine seule (« quiz », « controle ») ne suffit pas
    for v in U.noms:
        if cle(v) not in communs[2] and not any(cle(v) == w for _, w, _ in U.W): tot += 1; vus += _nom_dit(v, T)
    V = [(n, f) for n, f, *_ in U.exiges if (n, f) not in communs[3]]; W = [x for x in V if x in {v[:2] for v in T.V}]
    if tot == 0: return bool(W) and len(W) == len(V) and U.statut == "abandonne", pl
    return vus >= .8 and vus/tot > (.55 if U.statut == "abandonne" else .49) and net >= 1 or bool(W) and vus >= .4 and vus/tot >= .4, pl

def prechauffer():
    """Le premier message paie l'ouverture des tables (un quart de seconde). A appeler au demarrage, quand personne n'attend."""
    D.bavardage("lol", "", ""); _argot(); _synonymes("table")
    couvrir([{"id": 0, "type": "demande", "texte": "Écris un mail à Paul, euh non à Marie, pour mardi 8 h.", "debut": 0, "fin": 54, "faits": [], "statut": "garde", "lie": None}], "Write an email to Marie for Tuesday at 8 am.", "fr")
def _reconstruire(unites):
    """Le message, remis a ses places d'apres debut et fin. Sinon les unites bout a bout."""
    try:
        n = max(int(u["fin"]) for u in unites); X = ["\n"]*n
        for u in unites:
            if int(u["fin"])-int(u["debut"]) != len(u["texte"]): raise ValueError
            X[int(u["debut"]):int(u["fin"])] = u["texte"]
        return "".join(X), [int(u["debut"]) for u in unites]
    except (KeyError, ValueError, TypeError):
        P, x = [], ""
        for u in unites: P.append(len(x)); x += (u.get("texte") or "")+" \n"
        return x, P

def couvrir(unites, texte, lang="fr"):
    if not unites: return []
    T = lire(texte or ""); msg, D0 = _reconstruire(unites); n = len(unites)
    LM = lire(msg); AV = _avis(msg, lang) if _HESITE.search(LM.t) or re.search(r"\b(?:pas|not|inverse|oublie|forget|laisse)\b", LM.t) else []; hors = _remplaces(LM) if AV is None else _ecartees(LM); AV = AV or []
    vieux = []                                                                              # places, dans le message, des valeurs que la personne a remplacees
    for a, b, p, q, sur in AV:
        if a and (i := LM.t.find(a, max(0, p-2))) >= 0 and i <= max(q, p+len(a)+80) and not (b and (j := LM.t.find(b, i+len(a))) > 0 and _BOUGE.search(LM.t[i:j])): vieux.append((i, i+len(a), sur, a, b))
    LU = []
    for u, d in zip(unites, D0):
        L = lire_unite(u.get("texte") or ""); f = d+len(L.t)
        LU.append(Unite(u, L, {(v[2], v[3]) for v in L.V if (v[2]+d, v[3]+d) in hors or any(i <= v[2]+d < j for i, j, *_ in vieux)}, [(i-d, j-d) for i, j, *_ in vieux if i < f and j > d], None))
    vivantes = [U for U in LU if U.statut != "abandonne" and U.type not in ("secret", "remplissage", "aparte")]
    T.gens = _personnes(LU, T); X = _croises(vivantes, T)
    for U, V in zip(LU, LU[1:]): U.suite = " "+V.L.t if re.match(r"(?:sans|without|avant|before|until|till|tant que|unless|sauf si)\b", V.L.t) else ""      # la carte coupe parfois « n'envoie rien | sans que je le voie »
    compte = {}
    for U in vivantes:
        for k in {(e[0], e[1]) for e in U.exiges}: compte[k] = compte.get(k, 0)+1
    S = []
    for r, U in enumerate(LU):
        e = _une(U, T, LU, r/max(1, n), X, compte); S.append({"id": U.id, "etat": e[0], "phrase": e[1], "manque": e[2], "sur": e[3]})
    # une valeur surement remplacee qui revient seule dans le texte
    for i, j, sur, a, b in vieux:
        V = valeurs(a)
        if not sur or len(V) != 1 or not b or not T.V: continue
        n_, f = V[0][:2]; W = valeurs(b)
        if not W or W[0][:2] == (n_, f) or any((n_, f) == x[:2] for U in vivantes for x in U.exiges) or not any(x[:2] == (n_, f) for x in T.V) or T.a(*W[0][:2]): continue      # si les deux y sont (« 19h30 au lieu de 17h »), rien a dire
        for U, s, d in zip(LU, S, D0):
            if d <= i < d+len(U.L.t) and U in vivantes and s["etat"] in ("dit", "partiel"): s["etat"] = "contredit"; s["manque"] = [b]
    return S

def _une(U, T, LU, rang, X, compte):
    """(etat, phrase, manque, sur) d'une unite."""
    L = U.L
    if not T.phr: return ("absent" if U.type not in ("remplissage", "aparte") else "dit"), "", [], True
    if U.type in ("remplissage", "aparte"): return "dit", "", [], True                      # rien a rendre
    autres = [V for V in LU if V is not U and V.statut != "abandonne" and V.type not in ("secret", "remplissage", "aparte")]
    if U.statut == "abandonne" or U.type == "secret":
        communs = (set().union(*(idees(w)[0] for V in autres for _, w, _ in V.W)), set().union(*(idees(w)[1] for V in autres for _, w, _ in V.W)), {cle(v) for V in autres for v in V.noms}, {e[:2] for V in autres for e in V.exiges})
        retire = [m.span() for m in (_ORDRE_TAIRE.finditer(L.t) if U.type == "secret" else _TOURNE.finditer(L.t))]
        if U.statut == "abandonne" and (m := _LACHE.search(L.t)) and any(w[1] < m.start() and not (idees(w[0])[0] & communs[0]) for w in L.M): retire.append((m.start(), len(L.t)))      # « la pub du bureau, laisse tomber, Ollie s'en charge » : la suite n'est qu'une raison
        oui, pl = _revient(U, T, communs, retire); pl = {q for q in pl if q >= 0}; ph = {T.M[q][3] for q in pl}; i = min(ph) if ph else -1
        if not oui: return "absent", "", [], True
        ok = _TAIRE if U.type == "secret" else _ANNULE
        zone = lambda i: T.t[T.phr[i][0]:T.phr[min(i+1, len(T.phr)-1)][1]]
        if ph and all(ok.search(zone(i)) for i in ph) or ph and all(T.nie(q) for q in pl): return "dit", T.phrase(i), [], True
        return "contredit", T.phrase(i), [], len(pl) > 1
    if U.nie and U.type not in ("interdit", "raison") and (z := _accord(L, T)):
        if z == "contredit": return z, "", [L.x.strip()], True
        M = _valeurs_perdues(U, T, X, compte, -1); i = _ancre(U, _trouve(U, T), T, rang)[0]; return "partiel" if M[0] or M[1] else "dit", T.phrase(i), M[0]+M[1], True
    if U.type == "interdit" or U.type == "contrainte" and _INTERDIT_NET.match(L.t):
        mots = {f for V in autres if V.type != "interdit" for _, w, _ in V.W for f in idees(w)[0]}; q = _interdit(U, T, mots)
        if q:
            pl = sorted(k for k in q[3] if k >= 0)
            i = next((T.M[k][3] for k in pl if T.nie(k)), T.M[pl[0]][3] if pl else -1); M = _valeurs_perdues(U, T, X, compte, i)
            if q[0] == "dit" and M[0]: return "partiel", T.phrase(i), M[0], True
            return q[0], T.phrase(i), q[1]+M[0], q[2]
    R = _trouve(U, T); tot = sum(p for *_, p in U.W); vu = sum(p for k, _, p in U.W if R[k]); i, S = _ancre(U, R, T, rang); ph = T.phrase(i)
    perdues, croisees = _valeurs_perdues(U, T, X, compte, i)
    croisees += [L.x.strip()] if any(k[0] == id(U) and k[1] in ("acte", "nom") for k in X) and not croisees else []
    if croisees: return "contredit", ph, croisees, True
    if (c := _a_l_envers(U, T) or _decision(U, T) or _qui_a_qui(U, T, T.gens) or not U.double and _inverse(U, T, R, LU)): return "contredit", T.phrase(c[0]), [c[1]], True
    manque = list(perdues); leger_ = _autre_langue(L, T)
    # la chose demandee : le premier mot fort de la demande, introuvable meme par synonyme
    if U.type == "demande" and not leger_:
        t_ = next((k for k, w, p in U.W if p >= .95 and re.search(r"\b(?:une?|des|an?|the|le|la|les|mon|ma|mes|my|some|du|l'|d'|de)[ ']$", L.t[:L.M[k][1]])), None)
        if t_ is not None and not R[t_] and L.M[t_][0] not in _argot() and not _inconnu(L.M[t_][0]) and _dit_net(U, R, t_): manque.append(L.M[t_][0])
    # la condition
    for m in _SI.finditer(L.t):
        if _PAS_SI.search(L.t[:m.start()]) or _VOEU.match(L.t[m.start():]): continue
        z = T.t[slice(*T.phr[i])] if i >= 0 else T.t
        if not _SI_DIT.search(z): manque.append(re.split(r"[,.;!?]", L.x[m.start():])[0].strip()[:80]); break
    B = _bouts_perdus(U, R); q = vu/tot if tot else 1.
    leger = U.type in ("raison", "contexte", "recapitulatif"); etranger = _autre_langue(L, T)
    refus = []                                                                              # un refus glisse dans une autre phrase : « groupe chill, no screaming »
    if U.nie and not etranger and U.type != "interdit":
        for g in _vises(L, True):
            if 0 < len(g) < 4 and not any(R[k] for k in g) and max(poids(L.M[k][0]) for k in g) >= .95 and not any(L.M[k][0] in _argot() for k in g) and not any(T.ide.get(o) for k in g for i in idees(L.M[k][0])[1] for o in table().contre.get(i, ())) and not any(x.search(L.t) and y.search(T.t) for x, y in D.DIT):
                a = L.M[g[0]][1]; m = re.search(r"[\w']+(?: (?:de|d'|any|the|le|la|les|des|un|une))? ?$", L.x[:a]); z = L.x[m.start() if m else a:L.M[g[-1]][2]].strip()
                if _NET.search(L.t[max(0, a-22):a]) and z not in refus: refus.append(z)
    bavard = lambda x: D.bavardage(x, T.x, "") or not D.pleins(x)
    B = [(a, b, p) for a, b, p in B if not etranger and not bavard(L.x[a:b])]
    if leger and not U.exiges and _REACTION.fullmatch(L.t): return "dit", ph, [], True          # « that's scary » : une reaction, rien a rendre
    refus = [x for x in refus if not bavard(x)]; manque += refus
    if tot < .75 and U.type == "demande" and not U.exiges and _QUESTION.search(L.t) and not re.search(r"\?|\b(?:que|quoi|comment|quel\w*|pourquoi|combien|what|how|why|which|dis|explique|conseil\w*|tell|explain|advise|suggest|propose|donne|aide\w*|help)\b", T.t): return "absent", "", [L.x.strip()], True
    if tot < .75: return ("dit" if not manque else "absent" if not vu and len(perdues) == len(U.exiges)+len(U.noms) and perdues else "partiel"), ph, manque, True
    seuil = .34 if etranger else .45 if leger else .5
    if q < seuil and not (U.exiges and not perdues and q >= .3) and not bavard(L.x):
        presents = [e for e in U.exiges if T.a(e[0], e[1])]
        if presents and len(presents) == len(U.exiges) and tot <= 2.1 and any(len(e[1]) > 1 for e in presents) and not manque: return "dit", ph, [], False
        if q < .25 and not (presents and q > 0) or tot <= 1.2 and vu == 0: return "absent", ph if q else "", [L.x.strip()], tot > 1.5 and not etranger
        if leger and tot-vu < 2 and not manque: return "dit", ph, [], False
        return "partiel", ph, manque+[L.x[a:b].strip(" ,.;") for a, b, _ in B] or [w for k, w, p in U.W if not R[k]], tot > 2 and not etranger
    manque += [x for a, b, p in B if (x := L.x[a:b].strip(" ,.;:")) and (not leger or p > 2.4) and not any(cle(x) in cle(y) or cle(y) in cle(x) for y in manque)]
    return ("partiel" if manque else "dit"), ph, manque, bool(perdues) or bool(refus) or len(manque) > 1 or not manque
@lru_cache(1)
def _argot():
    import parler
    try: return {cle(x) for l in ("fr", "en") for x in parler.argot(l)}
    except Exception: return set()
def _dit_net(U, R, t):
    """Le mot perdu est bien un nom courant : ni une idee de la table (l'IA a pu la dire autrement), ni un verbe qui ouvre."""
    w = U.L.M[t][0]; return len(w) > 3 and not w.endswith(("er", "ir", "ing")) and not idees(w)[1] & table().legers
_NET = re.compile(r"\b(?:no|without|sans|aucune?|pas (?:de|d'|un|une)|(?:do not|don'?t|never)(?! (?:want|wanna|know|have|like|need|think|care|mind|get|see|feel)\b)) ?(?:any |the |a |que ca |que |ca )*$")
_QUESTION = re.compile(r"\b(?:quoi|comment|pourquoi|combien|what|how|why)\b|\?")
_INTERDIT_NET = re.compile(r"\s*(?:et |and |mais |but |surtout |please |stp )*(?:pas (?:de |d'|trop |tres |plus de )|not too |sans |no |without |don'?t |do not |never |jamais |ne |n'|evite |avoid )")
def _autre_langue(L, T):
    (a, b), (c, d) = L.langue(), T.langue(); return a > b and d > 2*c or b > a and c > 2*d
def _valeurs_perdues(U, T, X, compte, i):
    """([valeurs et noms perdus, avec leur petit mot], [valeurs donnees a un autre objet])."""
    P, C = [], []; L = U.L; pres = " ".join(T.t[a:b] for a, b in T.phr[max(0, i-1):i+2]) if i >= 0 else ""
    for n, f, a, b, x in U.exiges:
        if (id(U), n, f) in X: C.append(_autour(L, a, b)); continue
        if not T.a(n, f): P.append(_autour(L, a, b)); continue
        if compte.get((n, f), 0) > 1 and len(f) > 0 and pres and n == "nombre" and f not in _AUTREMENT and not lire_unite(pres).a(n, f): P.append(_autour(L, a, b)); continue      # le meme nombre sert a deux choses : il doit etre pres de la sienne
        if n == "nombre" and (l := _limite(L, a, b)):
            for v in T.V:
                if v[:2] == (n, f):
                    z = _limite(T, v[2], v[3])
                    if z and z != l and sum(w[:2] == (n, f) for w in T.V) == 1: C.append(_autour(L, a, b))
    return P+[v for v in U.noms if not _nom_dit(v, T)], C
def _autour(L, a, b):
    """« du 22 », « 8 lignes » : la valeur avec ce qu'il faut pour la remettre."""
    av = re.search(r"(?:\b(?:du|le|des|de|a|au|d'ici|avant|apres|vers|pour|in|on|at|by|the|from|until|before|after|for|en|depuis|fin|debut)\s|\bl')$", L.t[:a]); ap = re.match(r" ?(?:[a-z%€$£°]+)", L.t[b:]); fin = b
    if ap and (w := ap[0].strip()) not in VIDES and w not in ("et", "and"): fin = b+ap.end()
    return L.x[av.start() if av else a:fin].strip()
def _inverse(U, T, R, LU):
    """(phrase, ce qui est inverse) si le texte dit le contraire de l'unite. Tres prudent : une seule lecture possible, sinon rien."""
    L = U.L; C = table().contre; tout = {i for V in LU for _, w, _ in V.W for i in idees(w)[1]}
    # deux personnes echangees : « Karim conduit, pas Stephane »
    n, p = _roles(L)
    if n and p:
        n2, p2 = _roles(T)
        if (x := (n & p2)-n2) and (y := (p & n2)-p2): k = T.t.find(next(iter(x))); return next((i for i, (a, b) in enumerate(T.phr) if a <= k < b), 0), f"{next(iter(y))}, pas {next(iter(x))}"
    if U.nie:
        u = _FAUX_NON.sub(lambda m: " "*len(m[0]), L.t); G = [g for g in _vises(L, True) if len(g) < 4 and not any(L.M[k][0] in ("suck", "nul", "nulle", "pire", "worse", "bad", "mal", "rater", "rate") for k in g)]
        for m in re.finditer(r"\b(?:ne |n')?([a-z]{4,}) (?:pas|plus|jamais)\b(?! (?:de|d'|que|tard|vite|tot|souvent|grand|petit|loin|cher|trop|mal|qu'))|\b(?:[a-z]+n't|cannot|not|never|doesnt|dont|didnt|isnt|wont|cant) ([a-z]{4,})\b", u):
            if m[1] and L.x[m.end():].lstrip()[:1].isupper(): continue                       # « Karim conduit pas Stephane » : on ecarte Stephane, pas la conduite
            if m[1] and not re.match(r"n(?:e |')", m[0]) and re.search(r"\b(?:l[ae]s?|une?|du|des|[mts](?:on|a|es)|the|ce|cette) $|\bl'$", u[:m.start()]): continue      # « le minibus pas Stephane » : un nom, pas un verbe
            if not (m[0].endswith("plus") and "ne " not in m[0] and "n'" not in m[0]): G += [[k] for k, x in enumerate(L.M) if x[1] in (m.start(1), m.start(2))]
        for g in G:
            f = [k for k in g if L.M[k][0] not in _NU and poids(L.M[k][0]) > .5]; q0 = L.M[g[0]][1]; actes = [k for k, w in enumerate(L.M) if q0-25 <= w[1] <= L.M[g[-1]][1]]; P = [T.net(L.M[k][0]) for k in f]; q = {x for p in P for x in p}
            if not f or not all(P): continue
            ph = {T.M[x][3] for x in P[0]}
            if any(T.pres_non(x) for x in q) or any(_SEUL.search(T.t[slice(*T.phr[i])]) for i in ph): continue
            if any(T.ide.get(o) for k in actes for i in idees(L.M[k][0])[1] for o in C.get(i, ())) or any(x.search(L.t) and y.search(T.t) for x, y in D.DIT): continue
            if any(idees(v)[0] & idees(L.M[f[0]][0])[0] for V in LU for k, v, _ in V.W if not (V is U and k in g)): continue      # le mot sert aussi ailleurs dans le message
            if any(any(idees(T.M[x][0])[0] & idees(L.M[k][0])[0] for x in T.ou(L.M[k][0])) for k in f): return min(ph), L.x[L.M[g[0]][1]:L.M[g[-1]][2]]
        return None
    # un ordre devenu son contraire : « garde le bandeau » -> « supprime le bandeau »
    if U.type in ("demande", "contrainte"):
        for k, w, _ in U.W[:3]:
            I = idees(w)[1]; O = {o for i in I for o in C.get(i, ())}-I; obj = [j for j, _, p in U.W if j != k and p > .7]
            if not O or not obj or O & {i for j, v, _ in U.W if j != k for i in idees(v)[1]}: continue
            for x in {x for o in O for x in T.ide.get(o, ())}:
                c = T.M[x][4]; la = lambda j: any(y >= 0 and T.M[y][4] == c for y in R[j])
                if T.nie(x) or la(k) or not la(obj[0]) or sum(map(la, obj)) < min(2, len(obj)): continue
                if O & tout and any(sum(any(y >= 0 and T.M[y][4] == c for y in T.ou(v)) for _, v, p in V.W if p > .7) >= sum(map(la, obj)) for V in LU if V is not U): continue      # cet ordre-la repond a une autre demande
                return T.M[x][3], w
    # un ordre devenu un interdit : verbe et objet tous les deux dans une proposition niee, nulle part ailleurs
    if U.type in ("demande", "contrainte") and len(U.W) >= 2:
        f = [(k, p) for k, w, p in U.W]; q = {y for k, _ in f for y in R[k] if y >= 0}
        if q and len({k for k, _ in f if R[k]}) >= max(2, .7*len(f)) and all(T.nie(y) for y in q):
            ics = {T.M[y][4] for y in q}
            if len(ics) == 1:
                a, b, _ = T.cl[ics.pop()]; z = _FAUX_NON.sub(" ", T.t[a:b])
                if re.search(r"\b(?:ne|n')\s?[a-z-]+ (?:surtout |absolument )?(?:pas|jamais)\b|\b(?:do not|don't|never) [a-z]+", z) and not re.search(r"\b(?:sans|without|until|before|avant|sauf|except|que|only|if|si)\b", z): return T.M[min(q)][3], L.x.strip()[:60]
    return None
