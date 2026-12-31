"""Le tri des notes avant de les montrer. Une note ne vaut que si elle porte un fait : un nombre, un nom, un refus, un lien, un mot plein du dictionnaire.
classer(notes, source, texte) -> (sures, faibles). sures : montrees tout de suite. faibles : l'IA les relit d'abord (doutes.confirmer), une fois le texte affiche. Le reste, argot, interjection ou coquille, se tait."""
import re
from ligature import lie
from functools import lru_cache
from pathlib import Path
from revision import cle
import filet2
_P = Path(__file__).resolve().parent.parent/"savoir"/"parler"
_REVIENT = r"(?:non|nan|nn|nah|no|nope|not|pas|ok|okay|enfin|enft|en fait|oups|oops|jk|kidding|j ?deconne|je deconne|je rigole|hein|plutot|actually|rather|hold on|wait|attends?|i mean|i meant|je voulais dire|sorry|my bad|my mistake|je me suis trompe\w*|pardon|scratch|make that|make it|finalement|instead|correction)"
_REFUS = re.compile(r"\b(?:zero|pas d[e']|pas|sans|aucune?|jamais|rien|no|not|never|without|don'?t|do not|nothing|none|interdit|evite|avoid)\b")
_LIEN = re.compile(r"https?:|www\.|@\w|[\w-]+/[\w-]+|\w\.(?:py|js|ts|json|html?|css|lua|luau|md|txt|pdf|png|jpe?g|csv|com|fr|org|ch)\b")
CALME = .08      # mesure du 28/12 : messages simples 0, normaux 0,07 au plus, chaotiques 0,10 a 0,33
@lru_cache(1)
def _argot():
    A, E = set(), set()
    for f in [*_P.glob("argot*.tsv"), *_P.glob("expressions*.tsv"), *_P.glob("entendus*.tsv")]:
        for l in f.read_text(encoding="utf8").splitlines():
            x = cle(l.split("\t", 1)[0]).strip()
            if x and x[0] != "#": (A if " " not in x else E).add(x)
    return A, E
_NIE = re.compile(r"\b(?:pas|not|oublie|forget|plus)\s(?:the |de |du |le |la |a |les |en |on |at )?(?:(?:jan|feb|fev|mar|apr|avr|may|mai|jun|juin|jul|juil|aug|aou|sep|oct|nov|dec|lun|mer|jeu|ven|sam|dim|mon|tue|wed|thu|fri|sat|sun)[a-z]* )?\W{0,2}$")      # « pas 17 », « not december 23 », « oublie 102 »
_UNITE = re.compile(r"\s?([a-z€$%]+)")
def _compte(a, b):
    """Deux choses differentes sont comptees : « 10 adultes, 8 enfants ». « 78 Reserve » et « 18 zero librairies » n'en sont pas : une chose comptee est au pluriel."""
    P = lambda w: w and len(w) > 3 and w[-1] in "sx" and w not in _creux() and not re.fullmatch(_REVIENT, w) and "noun" in filet2.natures(w, "fr") | filet2.natures(w, "en")
    return bool(P(a) and P(b) and a[:4] != b[:4])
@lru_cache(1)
def _creux():
    """Les mots qui ne portent jamais un fait : argot, rires, mots-outils."""
    from doutes import VIDES, FR, EN, PETITS; from carte import FILL; import bavard
    return frozenset(_argot()[0] | VIDES | FR | EN | PETITS | bavard.AUXI | FILL-{"chat", "team"}) | {"inverse", "contraire", "opposite"}
_PART = re.compile(r"\s*(?:[a-z]+ )?(?:are|is|were|was|have|has|sont|est|ont|a|d'entre|of (?:them|us|em|which))\b")      # « 6 of us, sorry 2 are kids » : une partie du tout, pas un nouveau total
def _change(e, s):
    """Entre l'ancienne valeur et la nouvelle (e), la personne se reprend-elle vraiment ? Un mot de correction, et plus aucune chose nouvelle apres lui : « 8h non pas de siege 12 » parle d'autre chose.
    « ok » et une virgule n'annulent rien : « 1 nuit a rome ok 2 a naples », « red, black, gold » sont des listes. s : ce qui suit la nouvelle valeur."""
    from bavard import DIRE                                                                # « 140, wait my bro says 120 »
    D_ = r"\s?(?:s|sec\w*|min\w*|mn|h|hrs?|hours?|heures?|jours?|days?|weeks?|semaines?)\b"
    if re.match(D_, e) and re.match(D_, s): e = re.sub(r"\b(?:wait|attends?|attendez) (?:(?:for|another|encore) )?$", "", e)
    M = [m for m in re.finditer(rf"\b{_REVIENT}\b", e) if m[0] not in ("ok", "okay")]
    return bool(M) and not _PART.match(s) and not any(len(w) > 3 and w not in _creux() and w not in DIRE and w not in _CLASSE and filet2.connu(w) and not re.search(rf"\b{re.escape(w)}\b", e[:M[-1].start()]) for w in re.findall(r"[a-z]+", e[M[-1].end():]))
_DISAIT = re.compile(r"\b(?:dit|disais|said|told you)\W+(?:\w+\W+)?$")                          # « attends non j'ai dit 40 jours maiq c 36 jours »
def _bascule(e): return bool(re.fullmatch(r"\W*(?:(?:mais|mes|but|its|it's|c'est|c|ses|plutot|en fait|actually|finalement)\W*)+", e))
def lettre(n, k, T=""):
    """« a flag 4 my clan », « a msg 2 a recruiter » : 4 dit « for », 2 dit « to ». Un vrai nombre n'est jamais suivi d'un article ou d'un pronom ; « at 4 my mum arrives », « step 2 the dough », si."""
    L = [m for m in re.finditer(r"(?<![\w.,:/-])[24](?![\w.,:/-])", k) if m[0] == n]
    def dit(m):
        """« a packing list 4 iceland », et le texte dit « for Iceland » : le mot l'a remplace. Un pluriel (« 4 kids ») peut se compter : le doute reste."""
        w = re.match(r" ([a-z]{3,})", k[m.end():]); a = re.search(r"([a-z']+) $", k[:m.start()])
        return bool(T and w and a and a[1] not in _creux() and (w[1] in filet2.PRENOMS or w[1] in filet2.VILLES or w[1][-1] not in "sxn") and re.search(rf"\b{'for' if n == '4' else 'to'} (?:(?:the|my|a|an) )?{w[1]}\b", T))
    return bool(L) and all(dit(m) or re.match(r" (?:my|the|an?|your|ur|his|her|their|our|me|him|them|us|u|you|it|this|that|be|do|make|get|go)\b", k[m.end():]) and not re.search(r"(?:\b(?:at|by|till?|until|before|after|around|from|step|page|part|chapter|level|day|week|number|no|to|and|or|for|only|just|have|got|all|these|those|about|version|room|floor|grade|year|season|episode|question|phase|round|option)|[\d:,;.!?]|^)\s*$", k[:m.start()]) for m in L)
# un chiffre qui s'entend dans un mot (« 2nite », « b4 », « 2main ») n'est pas un nombre. Ce qu'il dit n'est cru que si le texte rendu l'ecrit
_SON = [(re.compile(r"(?i)(?<![\w./@#-])(?:"+a+r")(?![\w./@-])"), re.compile(r"\b(?:"+b+r")\b"), c) for a, b, c in (
    ("2nite|2night|2nyt|2nt", "tonight|this evening", "tonight"), ("2mor+ow|2moro|2mrw|2mrow|2moz", "tomorrow", "tomorrow"), ("2day", "today", "today"), ("2gether|2getha", "together", "together"), ("b4", "before|by", "before"), ("4ever|4eva|4evr", "forever|ages|always|so long", "forever"), ("4got", "forgot", "forgot"), ("4give", "forgive", "forgive"),
    ("(?:(?<=my )|(?<=ur )|(?<=yo )|(?<=hey )|(?<=thx )|(?<=thanks )|(?<=cheers )|(?<=, ))m8", "mate|friend|buddy|pal", "mate"), ("m8s", "mates|friends|buddies|pals", "mates"), ("gr8", "great", "great"), ("l8r", "later", "later"), ("l8", "late", "late"), ("w8", "wait|waiting", "wait"), ("w8ing|w8in", "wait|waiting", "waiting"), ("h8", "hate|hates|dislike", "hate"), ("str8", "straight", "straight"), ("sk8", "skate", "skate"),
    ("2main|2m1|dem1|de?m1", "demain", "demain"), ("a2main|a2m1|a 2m1", "demain", "a demain"), ("bi1", "bien", "bien"), ("ri1", "rien", "rien"), ("qq1|kelk1|qqu1", "quelqu'un", "quelqu'un"), ("(?:koi|quoi) 2 9", "neuf|nouveau|nouvelles", "quoi de neuf"))]
_DEUX = {"2": r"\b(?:two|both|pair|couple|2)\b", "4": r"\b(?:four|4)\b"}
@lie
@lru_cache(8)
def _sons(source, texte):
    """[(debut, fin, le mot dit)] : « call me 2moro » dit tomorrow, « i want 2 learn » dit to, seulement si le texte rendu le dit ainsi et n'a pas ce nombre. Une chose qui se compte (« 4 rice cookers », « 2 kids ») garde son nombre."""
    k = cle(source); R = []
    if len(k) != len(source) or not re.search(r"[1-9]", k): return R
    T = cle(texte).replace("’", "'"); chiffre = lambda x: any(re.search(rf"(?<!\d){n}(?!\d)", T) for n in re.findall(r"\d", x))
    for a, b, c in _SON:
        if b.search(T): R += [(m.start(), m.end(), c) for m in a.finditer(k) if not chiffre(m[0]) and not any(x < m.end() and m.start() < y for x, y, _ in R)]
    for m in re.finditer(r"(?<![\w.,:/-])([24])(?= ([a-z]{2,})(?![a-z]))", k):
        n, w = m[1], m[2]; mot = "for" if n == "4" else "to"; av = re.search(r"([a-z']+) $", k[:m.start()]); ap = re.match(r"('s)?(?: ([a-z]+))?", k[m.end(2):])
        if re.search(_DEUX[n], T) or not av or av[1] in _AVANTNB: continue
        verbe = "noun" not in filet2.natures(w, "en"); compte = not ap[1] and (w[-1] in "sx" and w not in filet2.VILLES or bool(ap[2]) and ap[2][-1] == "s" and not verbe)
        if not compte and (re.search(rf"\b{mot} (?:(?:the|my|a|an|your|his|her|our|their) )?{re.escape(w)}\b", T) or n == "4" and ap[1] and re.search(r"\bfor\b", T)): R.append((m.start(), m.end(), mot))
    if re.search(r"\b(?:too|as well|also)\b", T) and not re.search(_DEUX["2"], T): R += [(m.end()-1, m.end(), "too") for m in re.finditer(r"\b(?:luv|love|miss|h8|hate) (?:u|you) 2\b(?! [a-z]+s\b)", k)]
    return sorted(R)
def sonner(source, texte, i=0, j=None):
    """Le message, ou son morceau i:j, avec ces mots-la ecrits en lettres."""
    j = len(source) if j is None else j; r = ""
    for a, b, c in _sons(source, texte):
        if a < j and b > i: r += source[i:a]+c; i = b
    return r+source[i:j]
_AVANTNB = frozenset("at by till til until before after around from step page part chapter level day week number no only just have got all these those about version room floor grade year season episode question phase round option and or plus or".split())
def abandonne(n, k, T):
    """« 15 euh non 18 », « pas 17 hein 18 », « 40 ... attends j'ai dit 40 mais c'est 45 » : 15, 17 et 40 sont abandonnes si l'autre est dans le texte. Deux choses differentes (« 10 adultes, non 8 enfants ») ne s'annulent pas.
    La derniere fois que la personne dit le nombre l'emporte ; ses autres places comptent pareil si elles parlent de la meme chose."""
    O = list(re.finditer(rf"(?<![\d.,:/=-]){re.escape(n)}(?!\d)", k)) or list(re.finditer(rf"(?<!\d){re.escape(n)}(?!\d)", k)); la = lambda v: re.search(rf"(?<!\d){v}(?!\d)", T); u = lambda i: (m := _UNITE.match(k[i:])) and m[1] or ""
    def lache(m):
        nie = not filet2._PLUS.search(k[max(0, m.start()-32):m.start()]) and _NIE.search(k[max(0, m.start()-22):m.start()]); s = k[m.end():m.end()+70]
        for z in re.finditer(r"(?<![\w.,:])(\d+)(?!\d)", s):                                   # le 2 de « m2 » n'est pas un nombre
            e = s[:z.start()]
            if z[1] == n or not la(z[1]) or re.search(r"(?<!non )(?<!nan )(?<!no )\b(?:pas|not)\W{0,2}(?:the |a |le )?$", e): continue      # « 15, pas 18 » : c'est 18 qui est refuse
            if not (nie or _change(e, s[z.end():]) or len(O) > 1 and (_bascule(e.replace(u(m.end()), "", 1)) or z.start() < 26 and u(m.end())[:3] == u(m.end()+z.end())[:3] != "" and _DISAIT.search(k[max(0, m.start()-16):m.start()])) or not e.strip()): continue
            if not _compte(u(m.end()), u(m.end()+z.end())): return True
        return bool(nie) and any(z[1] != n and la(z[1]) for z in re.finditer(r"(?<![\d.,:])(\d+)(?!\d)", k[max(0, m.start()-45):m.start()]))      # « 9 h et pas 15 h »
    if not O or not lache(O[-1]): return False
    a = u(O[-1].end()); return all(lache(m) or not _compte(a, u(m.end())) for m in O[:-1])
_COUL = "rouge bleu vert jaune orange violet rose noir blanc gris marron beige turquoise mauve bordeaux dore argente kaki indigo red blue green yellow purple pink black white grey gray brown gold silver navy teal"
_CLASSE = {w: i for i, L in enumerate(("lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday", "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre january february march april may june july august september october november december", _COUL)) for w in L.split()}
def remplace(w, k, mots):
    """Le meme, pour un jour, un mois, une couleur, ou deux mots de part et d'autre d'un « non » : « mardi... oublie mardi c'est jeudi » lache mardi si jeudi est dans le texte."""
    c = _CLASSE.get(w); O = list(re.finditer(rf"\b{re.escape(w)}\b", k))
    if not O: return False
    m = O[-1]; s = k[m.end():m.end()+60]
    if c is None and re.match(r"\W*(?:and |et )?(?:no|not|pas|ni|nor|sans|without)\b(?! (?:wait|actually|sorry|attends?|en fait|plutot))", s) and re.search(r"\b(?:no|not|pas(?: de| d'| du| des)?|ni|nor|sans|without)\W+(?:[a-z]+ ){0,2}$", k[max(0, m.start()-30):m.start()]): return False      # « no sesame, no eggs » : le second « no » refuse a son tour, il ne corrige rien
    nie = not filet2._PLUS.search(k[max(0, m.start()-32):m.start()]) and _NIE.search(k[max(0, m.start()-22):m.start()])
    if c is not None:
        for z in re.finditer(r"[a-z]{3,}", s):
            e = s[:z.start()]
            if z[0] == w or _CLASSE.get(z[0]) != c or z[0] not in mots or re.search(r"(?<!non )(?<!no )\b(?:pas|not)\W{0,2}$", e): continue
            if nie or _change(e, s[z.end():]) or len(O) > 1 and _bascule(e): return True
        return bool(nie) and any(z != w and _CLASSE.get(z) == c and z in mots for z in re.findall(r"[a-z]{3,}", k[max(0, m.start()-45):m.start()]))
    z = re.match(rf"\W*(?:{_REVIENT}\W+)+(?:(?:a|an|the|un|une|le|la|les|du|de la|des) )?([a-z]{{4,}})", s); return bool(z and z[1] != w and z[1] in mots and "noun" in filet2.natures(z[1], "fr") | filet2.natures(z[1], "en"))
_TIENT = re.compile(r"(?:au nom de|nomme\w*|s'appelle|appelle\w*|appelez|avec|pour|chez|de|a|par|et|mon \w+|ma \w+|my \w+|le \w+|la \w+|named|called|call|with|for|under|by|from|to|and|contact\w*|monsieur|madame|mr|mrs|ms|dr|jeu|game|boutique|shop|boss|cheffe?)$")
class Lu:
    """Ce que le texte rendu dit deja, coquilles du message comprises."""
    def __init__(s, source, texte, large=False):
        s.large = large                                                                        # message chaotique : « le fons », « no tales » sont des coquilles meme si le mot existe
        s.k, s.T = (cle(x).replace("’", "'") for x in (source, texte)); s.source, s.texte = source, texte; s.mots = set(re.findall(r"[a-z]{3,}", s.T)); s.src = set(re.findall(r"[a-z]{3,}", s.k)); s.neufs = {w for w in s.mots if w not in s.src and len(w) > 2}; s.vu = {}; s.brut = {cle(w): w for w in re.findall(r"[^\W\d_]+", source)}
    def corrige(s, w):
        """Le mot du texte dont w est la faute de frappe : un mot connu que la personne n'a jamais ecrit tel quel. Un vrai mot, ou un vrai nom ecrit comme un nom, n'est pas une faute."""
        import bavard
        nom = w in filet2.PRENOMS or w in filet2.VILLES
        if nom and re.search(rf"\b{w[0].upper()}(?i:{w[1:]})\b", s.source): return None
        for t in s.neufs:
            if (filet2.connu(t) or t in filet2.PRENOMS or t in filet2.VILLES) and bavard.proche(w, t) and (w[0] == t[0] or w[-1] == t[-1]) and (not filet2.connu(w) or nom and t not in filet2.PRENOMS or (s.large or re.search(rf"\b[a-z]+[A-Z][a-z]*\b", s.brut.get(w, ""))) and (w[0] == t[0] or sorted(w) == sorted(t)) and abs(len(w)-len(t)) < 2 and w not in _CLASSE and t not in filet2.PRENOMS) and (len(w) > 3 or len(t) > 3): return t
        return None
    def __call__(s, w):
        if w not in s.vu: s.vu[w] = w in s.mots or len(w) > 3 and any(w[:max(4, len(w)-3)] == z[:max(4, len(w)-3)] for z in s.mots) or bool(s.corrige(w)) or remplace(w, s.k, s.mots)
        return s.vu[w]
def _noms(x, source, dit, large):
    """Un vrai nom : connu, ou ecrit avec une seule majuscule au milieu d'une phrase alors que le message ne crie pas. Rend (surs, possibles)."""
    from carte import SMS; A = _creux(); R, Q = [], []; calme = sum(bool(re.search(r"[a-z][A-Z]", w)) for w in source.split()) < 2; k = cle(source)
    for w in re.findall(r"[^\W\d_]{3,}", x):
        c = cle(w)
        if c in A or dit(c) or SMS.match(c): continue
        grand = re.fullmatch(r"[A-ZÀ-Ý][a-zà-ÿ]{2,}", w); tient = any(_TIENT.search(k[max(0, m.start()-24):m.start()].rstrip()) for m in re.finditer(rf"\b{re.escape(c)}\b", k))
        if c in filet2.PRENOMS or c in filet2.VILLES:
            if not large or grand or tient: R.append(c)
            else: Q.append(c)
        elif calme and grand and not filet2.connu(c) and re.search(r"[\w,'’] "+re.escape(w)+r"\b", source): (R if not large or tient else Q).append(c)
    return R, Q
def chaos(source):
    """La part des mots qui ne sont ni du dictionnaire ni un nom : argot, coquilles, mots etrangers, majuscules au milieu."""
    A, _ = _argot(); M = re.findall(r"[^\W\d_]{3,}", re.sub(r"\S*[/@.]\S*\w", " ", source))
    return sum(bool(re.search(r"[a-zà-ÿ][A-ZÀ-Ý]", w)) or (c := cle(w)) in A or not filet2.connu(c) and not re.fullmatch(r"[A-ZÀ-Ý][a-zà-ÿ]+|[A-Z]+", w) for w in M)/max(1, len(M))
_CONSIGNE = re.compile(r"\b(?:(?:dis|dites|parle\w*|mentionne\w*|touche\w*|modifie\w*|precise\w*)(?:[- ](?:lui|leur|moi|en|y|a|le|la))? (?:surtout )?(?:pas|rien|jamais)|(?:don'?t|do not|dont|never) (?:ever )?(?:tell|say|mention|touch|reveal))\b")
_CONSIGNE_DITE = re.compile(r"\b(?:di[srt]\w*|parl\w+|mention\w*|precis\w*|evoqu\w*|say|tell|reveal\w*|touch\w*|chang\w*|modif\w*|secret|mot|word)\b")
_REPREND = re.compile(r"\b(?:(?:actually|well|oh|wait|en fait|ou plutot|finalement|enfin|no|non)[ ,]+)+(?:yes|si|keep|garde|remets|put)\b|\b(?:opposite|au contraire|never say no|jamais je dirais non)\b")      # « non laisse tomber le quiz, ou plutot si garde le quiz »
def _refus(y, dit, k):
    """Les objets refuses dans y que le texte ne refuse pas. « zero fromage » est dit par « pas de fromage » ; « no forget a cake or actually yes » ne refuse rien."""
    from doutes import NIER
    if _REPREND.search(y): return [], 1
    if (m := _CONSIGNE.search(y)): return ([] if any(NIER.search(z) and _CONSIGNE_DITE.search(z) for z in re.split(r"[.!?;\n]", dit.T)) else [m[0]]), 0      # « dis pas que j'etais au concert », « touche a rien »
    A = _creux(); R = []; vus = 0; Z = [z for z in re.split(r"[.!?;\n]", dit.T) if NIER.search(z) or re.search(r"\bzero\b", z)]
    for m in _REFUS.finditer(y):
        if re.match(r"\W*(?:(?:the|a|le|la|du|de|en|au) )?(?:\d|(?:c'est|it'?s|its|i|je|j'|wait|attends?|on|il|elle|we|they|sorry|pardon|en fait|actually)\b)", y[m.end():]) and m[0] in ("no", "pas", "not", "non"): continue      # « not 20 points ok 17 », « no its yellow » : une correction, pas un refus
        O = [w for w in re.findall(r"[a-z]{3,}", y[m.end():])[:5] if w not in A and w != "zero" and filet2.connu(w)][:1]
        for w in O:
            vus += 1
            if remplace(w, k, dit.mots) or (t := dit.corrige(w)) and any(t in z for z in Z) or any(re.search(r"\b"+re.escape(w[:max(4, len(w)-2)]), z) for z in Z): continue
            if not (w in dit.mots and (q := k.find(w)) >= 0 and _REPREND.search(k[q:q+90])): R.append(w)
    return R, vus
@lru_cache(4)
def _lu(source, texte): return Lu(source, texte, chaos(source) >= CALME)
def redit(x, source, texte):
    """Ce morceau n'est pas un oubli : une fois ses coquilles lues, chaque mot plein est dans le texte rendu. « waht do i chekc frist » est dit par « What do I check first ». Un mot inconnu que rien n'explique, un nombre absent, un refus perdu : non, le doute reste."""
    from carte import SMS; import bavard
    x, source = _son(x, source, texte), sonner(source, texte); dit = _lu(source, texte); y = cle(x).replace("’", "'"); k, T = dit.k, dit.T; A = _creux()
    if any(not re.search(rf"(?<!\d){n}(?!\d)", T) and not lettre(n, k, T) and not abandonne(n, k, T) for n in re.findall(r"\d+", y)): return False
    if any(w in filet2.PRENOMS and w not in dit.mots and not (filet2.connu(w) and dit(w)) for w in re.findall(r"[a-z]{3,}", y)): return False      # Karim n'est pas Karine
    W = [w for w in re.findall(r"[a-z]{3,}", y) if w not in A and not SMS.match(w) and bavard.droit(w) not in A]
    if aidee(x, source, texte): return True
    if _REFUS.search(y) and _refus(y, dit, k)[0] or _CONSIGNE.search(y): return False
    vu = lambda w: dit(w) or w in _LONG and bool(re.search(rf"\b(?:{_LONG[w]})", T)) or not filet2.connu(w) and w not in filet2.PRENOMS and any(len(t) > 2 and w[0] == t[0] and bavard.proche(w, t) for t in dit.mots)
    return bool(W or re.search(r"\d", y)) and all(vu(w) for w in W)
# « j'arrive pas a parler en public, des exercices » : une difficulte, pas un interdit. « Donne-moi des exercices pour parler en public » la dit en entier.
# « je peux pas venir », « i can't eat gluten » sont des faits, jamais des difficultes : « can't » et « peux pas » ne comptent que devant un verbe comme dormir ou se concentrer
_PEINE = re.compile(r"\b(?:(?:n'|j'?)?arriv(?:e|es|ent|ons|ait|ais) (?:toujours |vraiment )?(?:pas|plus|jamais) (?:trop |vraiment |bien )?(?:a |d')|(?:n'|j'?)?os(?:e|es|ent) (?:pas|plus) (?:trop )?|(?:sai[st]|savent|savons|jsai[st]) (?:vraiment |toujours )?(?:pas|plus) (?:trop |vraiment |bien )?(?:comment |comm |(?:par )?ou |quoi )?(?!si\b|que\b|qui\b|pourquoi\b|ce\b)|(?:n')?(?:comprend\w*|capte\w*|pige\w*) (?:vraiment )?(?:pas|plus|rien) (?:trop |vraiment |bien )?(?:a |aux? |les? |la |l')?|peu[tx] (?:pas|plus) (?:m'|me |s'|se )?(?=(?:concentrer|dormir|endormir|empecher|arreter|decider|motiver|detendre)\b)"
    r"|(?:can'?t|cannot|can not|couldn'?t) (?:seem to |really )?(?=(?:focus|concentrate|sleep|fall asleep|stop|figure|decide|relax|understand|motivate|memori[sz]e|get (?:my|him|her|them|the) \w+(?: \w+)? to|get (?:him|her|them|it) to)\b)|(?:don'?t|do not|doesn'?t|does not|didn'?t|idk|never) (?:really |even )?(?:know )?(?:how|what|where|when) to |(?:don'?t|do not|doesn'?t|does not) (?:really |even )?(?:understand|get) (?=(?:my |the |any )?\w{4,}))")
_CESSE = re.compile(r"\b(?:(?:won'?t|will not|doesn'?t|does not|can'?t|cannot|never) (?:ever )?stops? |(?:n'|j'?)?arret(?:e|es|ent) (?:vraiment )?pas (?:de |d'))")
_SANSFIN = re.compile(r"\b(?:keeps?|continu\w*|constant\w*|non-?stop|always|all the time|sans (?:arret|cesse|s'arreter)|arret\w*|toujours|tout le temps|stop\w*)\b")
_AIDER = re.compile(r"\b(?:aid(?:e|es|ez|er|ent)|appren\w*|exercices?|astuces?|conseils?|techniques?|methodes?|comment|explique\w*|montre\w*|idees?|help(?:s|ing)?|learn(?:ing)?|teach|tips?|advice|exercises?|how|ways?|explain|show|ideas?|techniques|strategies)\b")
_ENTRE = frozenset("moi me m my mon ma mes nous us our him her them lui leur son sa ses his their the a an le la les l un une des du de d en y to for on with and et pour que qu il elle puisse puissent can i he she they aider help apprendre learn arriver reussir parvenir get start commencer mieux better bien vraiment facilement simplement clairement s se".split())
def aidee(x, source, texte):
    """La note vient-elle d'une difficulte que le texte transforme en demande d'aide sur la meme chose ? Tous ses mots y sont, et l'aide porte droit sur elle : rien d'autre entre « aide-moi a » et le verbe. Au moindre doute, non."""
    dit = _lu(source, texte); k, T = dit.k, dit.T; y = cle(str(x)).replace("’", "'").strip(" .,;:!?"); i = k.find(y)
    if len(y) < 4 or i < 0 or any(not re.search(rf"(?<!\d){n}(?!\d)", T) for n in re.findall(r"\d+", y)) or _LIEN.search(str(x)): return False
    a = max([m.end() for m in re.finditer(r"[.!?;,:\n]", k[:i])], default=0); b = min([m.start() for m in re.finditer(r"[.!?;:\n]|,(?!\d)", k) if m.start() >= i+len(y)], default=len(k)); z = k[a:b]
    for p, cesse in ((_PEINE, False), (_CESSE, True)):
        M = [m for m in p.finditer(z) if m.start() < i+len(y)-a]
        if len(M) != 1: continue
        m = M[0]; suite = z[m.end():]
        if _REFUS.search(re.sub(r"\b(?:never )?stop\w*", " ", z[:m.start()]+" "+suite)): return False                    # un autre refus dans la meme phrase : a lui d'etre juge
        W = [w for w in re.findall(r"[a-z]{3,}", suite) if w not in _creux()]; Y = [w for w in re.findall(r"[a-z]{3,}", y) if w not in _creux() and not p.search(w+" a ") and w not in ("arrive", "arrives", "know", "sais", "sait", "ose", "comprends", "comprend", "understand", "arrete", "stop")]
        if not W or not all(dit(w) for w in Y): return False
        v = W[0]; v = v[:max(4, len(v)-3)] if len(v) > 4 else v
        for f in re.split(r"[.!?;\n]", T):
            for q in re.finditer(r"\b"+re.escape(v), f):
                if cesse:
                    if _SANSFIN.search(f): return True
                    continue
                D = [d for d in _AIDER.finditer(f) if d.end() <= q.start()]
                if D and all(w in _ENTRE or w in z.split() or _AIDER.fullmatch(w) or len(w) < 2 for w in re.findall(r"[a-z]+", f[D[-1].end():q.start()])): return True
        return False
    return False
def leve(p, source, texte):
    """Un « chiffre perdu » que la personne a elle-meme remplace (« 950 no sry 980 »), ou un « interdit perdu » qui n'etait que cette correction (« no sry 980 »)."""
    source = sonner(source, texte); k, T = cle(source), cle(texte); g, _, x = p.partition(" : "); y = cle(x).strip()
    if g == "chiffre perdu" and y.isdigit() and not re.search(rf"(?<!\d){y}(?!\d)", k): return True      # « 2moro » : le seul 2 du message disait « tomorrow »
    if g in ("interdit perdu", "sens inversé") and aidee(x.split("\x1f")[0], source, texte): return True
    if g == "chiffre perdu": return y in _creux() or y in _CLASSE and remplace(y, k, set(re.findall(r"[a-z]{3,}", T))) or y.isdigit() and (lettre(y, k, T) or abandonne(y, k, T))      # « BREF » crie n'est pas un sigle
    m = re.fullmatch(r"(?:no|not|non|nan|nah|pas)\W+(?:(?:sry|sorry|wait|pardon|i mean|attends?|plutot|en fait|actually)\W+)*(\d+)(?: \w+)?", y) if g == "interdit perdu" else None
    return bool(m and (re.search(rf"(?<!\d){m[1]}(?!\d)", T) or abandonne(m[1], k, T)))
def _nie_dit(y, k, dit):
    from doutes import NIER
    i = k.find(y.strip()); O = [w for w in re.findall(r"[a-z]{4,}", y) if w in dit.mots][:1]
    return i > 0 and bool(O) and bool(re.search(r"\b(?:don'?t|do not|not|no|pas|sans|without|never|jamais)\W*$", k[max(0, i-10):i]) or re.search(r"\b(?:don'?t|do not|not|no|pas)$", k[max(0, i-10):i].strip())) and any(NIER.search(z) and all(w in z for w in O) for z in re.split(r"[.!?;\n]", dit.T))
def _son(x, source, texte):
    """Ce morceau du message, lu de la meme facon."""
    i = cle(source).find(cle(str(x))) if len(cle(source)) == len(source) and len(cle(str(x))) == len(str(x)) else -1
    return sonner(source, texte, i, i+len(str(x))) if i >= 0 else str(x)
def classer(notes, source, texte):
    """Les notes sont jugees une fois leurs « 2nite » et « b4 » lus, et rendues comme la personne les a ecrites. Quand il n'y manquait que cela, elles se taisent."""
    son = sonner(source, texte)
    if son == source: return _classer(notes, source, texte)
    Z = filet2.relations.Sens; D = {}; L = []
    for n in notes:
        x = n if isinstance(n, Z) else _son(n, source, texte)
        if x != n and redit(n, source, texte): continue
        D.setdefault(str(x), str(n)); L.append(x)
    S, F = _classer(L, son, texte); return [D.get(x, x) for x in S], [D.get(x, x) for x in F]
def _classer(notes, source, texte):
    if notes: notes = [n for n in notes if not aidee(n, source, texte)]
    Z = filet2.relations.Sens; sens = [n for n in notes if isinstance(n, Z)]
    if sens:                                                                                    # le sens a tourne : tous les mots sont la, le tri ne peut pas en juger
        autres = [n for n in notes if not isinstance(n, Z)]; S, F = _classer(autres, source, texte); surs = list(dict.fromkeys(str(n) for n in sens if not n.doute)); flou = [str(n) for n in sens if n.doute]
        if chaos(source) >= CALME: F = surs+F; surs = []                                       # message chaotique : deux fausses notes sur trente ; l'IA relit d'abord celles-la, rien n'est affirme
        rang = {str(n): i for i, n in reversed(list(enumerate(notes)))}; S = sorted(dict.fromkeys([*surs, *S]), key=lambda x: rang.get(x, 99))
        return S, [x for x in dict.fromkeys([*F, *flou]) if x not in S]
    from doutes import bavardage; from carte import SMS; from revision import LETTRES; import bavard
    if not notes: return [], _inconnus(source, texte)
    I = _inconnus(source, texte); P_ = []                                                      # P_ : sans doute dit en passant ; relu, mais apres le reste
    calme = chaos(source) < CALME                                                              # un message bien ecrit : le filet se trompe tres peu. Seul ce qui est surement dit, abandonne ou bavarde se tait, rien n'est mis en doute
    A, E = _creux(), _argot()[1]; dit = Lu(source, texte, not calme); k, T = dit.k, dit.T; S, F = [], []; M, X = _argot_multiple(k, E)
    vide_ = lambda w: w in A or w.rstrip("sx") in A or w in M or re.fullmatch(r"(?:l+m+f?a+o+|l+o+l+|m+d+r+|p+t+d+r+|(?:ha|he|hi)+h?)", w)
    for x in dict.fromkeys(str(n) for n in notes):
        if m := re.match(r"(?:ajouté|added)\W+", x):                                          # « ajoute : Appelez Karim » : la personne avait tape « Kaarim »
            N = [w for w in re.findall(r"[^\W\d_]{3,}", x[m.end():]) if cle(w) not in dit.src]
            o = r"\b(\d+) ?(?:e|eme|ieme|er|ere|nde?|st|rd|th)\b"; Z = cle(x[m.end():])
            if not calme and N and all(re.search(rf"(?<!\d){n}(?!\d)", k) for n in re.findall(r"\d+", Z)) and re.search(r"\d", Z) and not any(cle(z) in _CLASSE or cle(z) in LETTRES or cle(z) in filet2.PRENOMS or cle(z) in filet2.VILLES for z in N) and all(any(w[0] == cle(z)[0] and (cle(z).startswith(w) or bavard.proche(w, cle(z))) for w in re.findall(r"[a-z]{2,}", k)) for z in N): continue      # « dated for 7 months » pour « dated 7 mnths » : le nombre vient d'elle, les mots aussi
            if not N and (B := re.findall(o, Z)) and len(B) == len(re.findall(r"\d+", Z)) and set(B) <= set(re.findall(o, k)): continue      # « 5e » pour « 5eme »
            if calme and not all(any(bavard.proche(w, cle(z)) and not filet2.connu(w) and w not in filet2.PRENOMS for w in dit.src) for z in N) or re.search(r"\d", x) or not N or any(cle(z) in _CLASSE or cle(z) in LETTRES for z in N) or not all(any(bavard.proche(w, cle(z)) and not filet2.connu(w) and w not in dit.mots and w not in filet2.PRENOMS for w in dit.src) or filet2.connu(cle(z)) and cle(z) not in filet2.PRENOMS and cle(z) not in filet2.VILLES for z in N): S.append(x)
            continue
        if _LIEN.search(x) and any(z not in texte for z in re.findall(r"\S*[/@.]\S*\w", x)): S.append(x); continue
        y = cle(x).replace("’", "'"); y = X.sub(" ", y) if X else y; nb = [n for n in re.findall(r"\d+", y) if not re.search(rf"(?<!\d){n}(?!\d)", T)]
        if len(y.split()) == 1 and not dit(y.strip()) and not vide_(y.strip()) and _propre(y.strip(), source) and not remplace(y.strip(), k, dit.mots): (S if calme else F).append(x); continue      # « naveen » : le filet l'a mis en minuscules, le message l'ecrit « Naveen »
        if _VEUT.search(y) and any(w in _ABR and not re.search(rf"\b{_ABR[w]}", T) for w in y.split()): F.append(x); continue      # « tu peu me fzire un msg » : c'est la demande elle-meme, et le texte n'a pas de message
        if (m := _SENS.fullmatch(y.strip())) and all(re.search(rf"(?<!\w){re.escape(w)}(?!\w)", T) for w in m.groups()) and not re.search(rf"(?<!\w){re.escape(m[1])}(?!\w).{{0,40}}(?<!\w){re.escape(m[2])}(?!\w)", T) and not re.search(r"\binvers|\bcontraire|\bother way|\bopposite|\bswap|\brevers", k): S.append(x); continue      # « getUser to fetchUser » rendu a l'envers : chaque mot est la, le sens non
        g = max(bavard.degre(x, source, None if calme else dit, not calme), bavard.degre(z, source) if (z := _phrase(x, source)) else 0)
        if g and not re.search(r"\d", x): g < 2 and P_.append(x); continue
        nb = [n for n in nb if not lettre(n, k, T)]
        if any(not abandonne(n, k, T) for n in nb): S.append(x); continue
        t = []; z = re.sub(r"\d+", " ", y)                                                    # les nombres sont dits ou abandonnes : que reste-t-il ?
        if (g := bavard.degre(z, source, dit, True, t, lambda w: _tenu(w, k, dit))) and (not calme or t and (t[-1][1] > 3 or t[-1][2])): g < 2 and P_.append(x); continue
        y0 = y; y = filet2._INV.sub(" ", bavard.TOURNURE.sub(" ", bavard._droit_sms(y)))
        if re.fullmatch(r"\W*[a-z']+\W*", y0) and (SMS.match(y0.strip()) or vide_(y0.strip())): continue      # « Jveux », « wesh » : un mot-outil seul
        if (m := re.match(r"([a-z]+) [a-z]+$", y.strip())) and LETTRES.get(m[1], "0") != "0" and not re.search(rf"\b(?:{m[1]}|{LETTRES[m[1]]})\b", T) and dit(y.split()[1]) and m[1] not in ("un", "une"): S.append(x); continue      # « one emoji » devenu « two emojis »
        P = [w for w in re.findall(r"[a-z]{3,}", y) if not vide_(w) and filet2.connu(w) and not dit(w)]; R, vus = _refus(y, dit, k)
        if calme and not (re.fullmatch(r"\W*[a-z]+\W*", y0) and not re.fullmatch(r"\W*[A-ZÀ-Ý][a-zà-ÿ]+\W*", x) and not (filet2.connu(y0.strip()) and _tenu(y0.strip(), k, dit))):
            if not P and not R and y0.split() != cle(x).replace("’", "'").split(): continue      # il ne restait qu'une expression d'argot
            if not P and not R and _nie_dit(y, k, dit): continue                               # « [i dont] want popups » : l'extrait a perdu son refus, le texte non
            if P or R or not (nb or any(dit.corrige(w) or remplace(w, k, dit.mots) for w in re.findall(r"[a-z]{3,}", y) if w not in dit.mots) or vus) or re.search(r"[A-ZÀ-Ý][a-zà-ÿ]{2,}", x) and _noms(x, source, dit, False)[0]: S.append(x)
            continue
        N, Q = _noms(x, source, dit, True)
        if N or R: S.append(x)
        elif not P and not Q or bavardage(x, texte, source): continue
        elif sum(1 if len(w) > 3 else .5 for w in P+Q) >= 1 and (len(P)+len(Q) > 1 or _tenu((P+Q)[0], k, dit) or _propre((P+Q)[0], source)): F.append(x)
        elif any(len(w) > 5 and w not in bavard.JUGE and w not in bavard.DIRE and "noun" in filet2.natures(w, "fr") | filet2.natures(w, "en") for w in P+Q): P_.append(x)                                                                    # un seul mot, tenu a rien : « jsui sou pression » a l'air d'un tic a cause de « sou ». Il se relit, en dernier, jamais il ne disparait
    F = [*F, *[x for x in I if not any(cle(x) in cle(y) or cle(y) in cle(x) for y in S+F)]]
    return S, F+[x for x in P_ if x not in F]
def uniques(L):
    """Le meme morceau, tel que tape et une fois nettoye (« puree jai faim », « puree j'ai faim. »), ou un bout et sa phrase : une seule question a l'IA, la plus complete. Chaque question coute 5 a 17 s."""
    from difflib import SequenceMatcher as D
    n = lambda x: re.sub(r"[^a-z0-9]", "", cle(str(x))); R = []
    for x in L:
        a = n(x); i = next((i for i, y in enumerate(R) if len(a) > 3 and len(n(y)) > 3 and re.findall(r"\d+", x) == re.findall(r"\d+", y) and (a in n(y) or n(y) in a or len(a) > 11 and D(None, a, n(y), False).ratio() > .8)), None)
        if i is None: R.append(x)
        elif len(a) > len(n(R[i])): R[i] = x
    return R
_SENS = re.compile(r"(\S{3,}) (?:to|into|en|vers|par|by|->|=>) (\S{3,})")
def _phrase(x, source):
    """La phrase entiere d'ou vient ce bout : « hier tas » se juge avec « hier tas gere de ouf »."""
    k, y = cle(source), cle(x).strip(); i = k.find(y)
    if i < 0 or len(y) < 3: return ""
    a = max([m.end() for m in re.finditer(r"[.!?;,\n]", k[:i])], default=0); b = re.search(r"[.!?;,\n]", k[i+len(y):]); z = source[a:i+len(y)+b.start() if b else len(source)].strip()
    return z if cle(z) != y and len(z) < 120 else ""
_PORTE = re.compile(r"(?<![\w'])(?:on|in|with|using|used|use|via|take|taking|took|sous|avec|dans|sur|prends?|prenais|jprend\w*|utilise\w*|utilisais|jutilise)(?: (?:du|de la|des|de l'|my|the|mon|ma|mes|le|la|les|a|an|un|une))? ([a-z][a-z-]{4,})(?![\w'])")
def _inconnus(source, texte):
    """Un mot que personne ne connait, tenu par « on », « avec », « prends » : un medicament, un logiciel, une marque. Le fait le plus precieux, et le seul qu'aucun dictionnaire ne protege.
    S'il n'est ni dans le texte rendu, ni corrige par lui, l'IA relit. « im on nights », « i did it in figma », « jprend le train »."""
    from carte import SMS; import bavard
    k = cle(source).replace("’", "'"); R = []
    for m in _PORTE.finditer(k):
        w = m[1]
        if w in _creux() or filet2.connu(w) or SMS.match(w) or w in R: continue
        dit = _lu(source, texte)
        if dit(w) or w in dit.T or any(bavard.proche(w, t) for t in dit.mots) or any(len(z) > 3 and z in dit.T for z in w.split("-")): continue
        a = k.rfind(" ", 0, max(0, m.start()-1))+1; R.append(source[a:m.end()] if len(cle(source)) == len(source) else k[a:m.end()])
    return R[:2]
_VEUT = re.compile(r"\b(?:(?:tu|vous) (?:peu[xt]?|pourrai[st]|pe|pouvez) (?:me |nous )?|peux[- ]tu|(?:can|could|cn|cud) (?:you|u|ya)|i (?:need|want)|(?:besoin|envie) d|j'?(?:e )?(?:veu[xt]?|voudrais)|(?:il )?(?:me |m'en )?fau[t]?|fais|fait|ecris|write|make|send)")
_ABR = {"msg": "messag", "mess": "messag", "mesage": "messag", "txt": "text", "rdv": "rendez", "exo": "exerc", "exos": "exerc", "reu": "reunion", "pic": "p(?:ic|ho)", "pics": "p(?:ic|ho)", "exam": "exam", "appt": "appoint", "doc": "docu", "diss": "disser", "expo": "expos", "recap": "recap"}
_LONG = {**_ABR, "luv": "lov", "gf": "girlfriend|partner", "bf": "boyfriend|partner", "bday": "birthday", "smth": "something", "sth": "something", "ppl": "people|person", "tmrw": "tomorrow", "bff": "best friend", "anniv": "anniversaire", "apt": "apart|appoint", "min": "minute", "mins": "minute"}      # le mot court est dit par le long
def _propre(w, source):
    """« namee is Wick & Co » : une majuscule seule au milieu d'une phrase, dans un message qui n'en seme pas au hasard. C'est un nom, meme si le mot existe."""
    M = re.findall(r"[^\W\d_]{2,}", source); G = [m for m in re.finditer(r"(?<=[\w,'’&] )[A-ZÀ-Ý][a-zà-ÿ]{2,}\b", source)]
    return not any(re.search(r"[a-zà-ÿ][A-ZÀ-Ý]", x) for x in M) and len({m[0] for m in G}) <= max(3, len(M)//8) and any(cle(m[0]) == w for m in G)
def _tenu(w, k, dit):
    """Un seul mot manque : il ne merite une relecture que s'il nomme ou decrit, et s'il tient a quelque chose que le texte dit (« gateau vegan », « sans noix »). Seme au milieu de rien, c'est un tic ou une coquille."""
    N = filet2.natures(w, "fr") | filet2.natures(w, "en")
    if N and not N & {"noun", "adj", "name"} or "intj" in N: return False
    for m in re.finditer(rf"\b{re.escape(w)}\b", k):
        a, b = re.search(r"([a-z']+) $", k[:m.start()]), re.match(r" ([a-z]{4,})", k[m.end():])
        if a and (a[1] in _DEVANT or len(a[1]) > 3 and a[1] in dit.mots) or b and b[1] in dit.mots: return True
    return False
_DEVANT = frozenset("un une des du le la les mon ma mes ton ta tes son sa ses ce cet cette de en au aux avec sans pour par sur dans chez a an the my your his her our their some any with without for in on of by from to very tres trop plus moins more".split())
@lru_cache(1)
def _par_tete():
    D = {}
    for e in _argot()[1]: D.setdefault(e.split()[0], []).append(e)
    return D
def _argot_multiple(k, E):
    """Les mots du message qui n'y servent que dans une expression toute faite : « say less », « ya feel me »."""
    from collections import Counter
    P = [e for d in set(re.findall(r"[^\s,;:!?]+", k)) for e in _par_tete().get(d, ()) if e in k and re.search(r"(?<![a-z])"+re.escape(e)+r"(?![a-z])", k)]; n = Counter(re.findall(r"[a-z]{3,}", k)); C = Counter(w for e in P for z in [len(re.findall(r"(?<![a-z])"+re.escape(e)+r"(?![a-z])", k))] for w in set(re.findall(r"[a-z]{3,}", e)) for _ in range(z))
    return {w for w, c in C.items() if c >= n[w]}, P and re.compile("|".join(r"(?<![a-z])"+re.escape(e)+r"(?![a-z])" for e in sorted(P, key=len, reverse=True)))
