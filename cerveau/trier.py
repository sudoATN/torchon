"""Le tri : l'IA ecrit plusieurs versions d'un coup, le code garde la plus fidele.
Trois idees : ce qui manque ou s'inverse coute cher (graves), ce qui n'etait pas dans le message coute un peu, et une version proche des autres a plus de chances d'etre juste."""
import re
from ligature import lie
from analyse import cle, FR, EN, ORDRE, finales, _V, sans_heures
POIDS = (("chiffre à", 1), ("unité inventée", 1.5), ("refus", 9), ("travail", 8), ("langue", 8), ("sens", 7), ("ordre devenu", 6), ("tu et je", 5), ("abandon", 5), ("interdit", 5), ("chiffre", 4), ("mots importants", 4), ("monnaie", 3), ("oubli", 2), ("mot perdu", 1.6), ("bavardage", 2), ("vouvoiement", 2), ("aparte", 2), ("mots encore", 1))
VIDES = set("faire etre avoir mettre donner utiliser vouloir pouvoir besoin chose maniere facon simplement uniquement seulement assure assurer veille souhaite souhaiterais voudrais aimerais permettre afin ainsi egalement concernant lorsque pendant plutot vraiment tres bien ecris ecrire redige rediger cree creer propose explique ajoute garde remplace corrige please create write make sure need want would like should could must only also just help provide ensure include using while them they their there these those with without about into from have keep".split())
rac = lambda m: m[:5] if len(m) > 5 else m[:4]
def pleins(t): return {rac(m) for m in re.findall(r"[a-z]{4,}|\d+", cle(t)) if m not in FR and m not in EN and m not in VIDES}
TOURNE = re.compile(r"\b(?:nah|nope|wait|scratch that|never ?mind|instead|i mean|non|nan|enfin|attends?|finalement|en fait|plut[oô]t|au d[eé]but|at first|i thought|no)\b[ ,.]", re.I)
DOUTE, PERDU, NEUF = .3, .2, .05          # regles sur les notes de juges a l'aveugle (outils_test/etalon.py)
def tombes(t):
    """Les mots dits juste avant un « non, attends » et jamais repris ensuite : probablement abandonnes."""
    S = set()
    for m in TOURNE.finditer(t):
        av = re.split(r"[.!?;:]\s", t[:m.start()].rstrip(" ,.!?;:"))[-1].split()[-6:]; S |= pleins(" ".join(av))-pleins(t[m.end():])
    return S
ORAL = re.compile(r"\b(?:wait|attends?|euh|oh my god|hold on|scratch that|here'?s the thing|bref|du coup)\b|\bbon,|[,.] (?:no|non|nan|nah), \w+|\bdy [a-z]+er\b", re.I)      # traces d'hesitation : la version n'a pas tranche
DEVOIR = re.compile(r"\b(?:doi(?:t|vent) etre|(?:must|should|needs? to) be)\b"); VOULU = re.compile(r"\b(?:doi\w*|faut|faudrai\w*|veux|must|should|need\w*|want\w*|gotta|has to|have to|reste\w*|soi[ts]|make)\b")
def brut(s, src): return 1.8*len(ORAL.findall(s))+(1.5 if len(DEVOIR.findall(cle(s))) > len(VOULU.findall(cle(src))) else 0)
MONNAIE = re.compile(r"[€$£¥]|\b(?:euros?|eur|francs?|frs?|chf|dollars?|bucks?|usd|gbp|hkd|rmb|yuans?|yens?|balles?|boules|pounds?|quid|livres sterling|cents|centimes?)\b|\d ?(?:e|frs?|eur|euros?|chf|balles)\b")      # le mot entier : « franchement », « moyenne », « au centre » ne parlent pas d'argent
def monnaie_dite(texte, floue=False):
    """« 20 livres », « 50 dolars », « 30 uros » : la personne a dit une monnaie, meme mal ecrite. floue : seulement une monnaie mal ecrite."""
    from difflib import SequenceMatcher as Q; c = cle(texte)
    if not floue and MONNAIE.search(c) or re.search(r"\d ?(?:livres?|bux|bukcs|frcs|eurs|frans?|farncs?|franc?ks)\b", c): return True
    for w in re.findall(r"\d ?([a-z]{4,8})\b", c):
        for m in ("euros", "dollars", "pounds"):
            if (m == "euros" or w[0] == m[0]) and abs(len(w)-len(m)) < 2 and (sorted(w.rstrip("s")) == sorted(m[:-1]) or w not in ("heures", "heure", "zeros", "dolls", "points", "point", "pouces", "poules", "poulets") and (w in (m[:i]+m[i+1:] for i in range(len(m))) or m in (w[:i]+w[i+1:] for i in range(len(w))) or len(w) == len(m) and sum(x != y for x, y in zip(w, m)) == 1)): return True
    return False
def sans_monnaie(s, texte):
    """« 39.90 each » devenu « $39.90 » : le signe que la personne n'a pas dit s'en va, sans recommencer."""
    return s if monnaie_dite(texte) else re.sub(r"[$€£] ?(?=\d)|(?<=\d) ?[€£](?!\w)", "", s)
def cout(s, P): return sum(next((p for d, p in POIDS if x.startswith(d) or d in x[:14]), 1.5) for x in P)
FOIS = re.compile(r"\b(?:twice|once|\w+ (?:times|fois)|\d+)\b")
def mieux(s2, p2, s, p, texte):
    """La seconde ecriture remplace-t-elle la premiere ? Seulement si elle repare plus qu'elle ne perd : un fait du message (mot plein, nombre, « twice ») que la premiere disait et que la seconde a oublie compte contre elle.
    Trois mots dits autrement ne pesent pas un interdit inverse ; une phrase entiere, si."""
    if not s2.strip(): return False
    if not s.strip(): return True
    from nombres import en_chiffres; from analyse import langue; import doutes as D; t = cle(en_chiffres(texte)); a, b = cle(en_chiffres(s)), cle(en_chiffres(s2)); src = pleins(t); lg = langue(re.findall(r"[a-z']+", b))
    def perd(x, y):
        M = [m for m in D.pleins(x) if rac(m) in src and not FOIS.fullmatch(m)]; d = D.Dit(y, lg, D._voisins(set(M)|set(re.findall(r"[a-z]{3,}", y)), lg)); n = sum(m not in d for m in M)      # « enfants » pour « gosses » : rien n'est perdu
        return 1.2*min(n, 3)+.6*max(0, n-6)+3*len({f for f in FOIS.findall(x) if f in t and not re.search(rf"(?<!\w){re.escape(f)}(?!\w)", y)})
    lourd = lambda P: [x for x in P if not x.startswith("mot perdu")]                       # deja comptes par perd
    return cout(s2, lourd(p2))+perd(a, b) < cout(s, lourd(p))+perd(b, a)
def trier(L, texte, juger, source=""):
    """L : versions. Rend (la meilleure, ses problemes, [couts])."""
    src = pleins(source or texte); faux = tombes(source or texte); V = [pleins(s) for s in L]; N = []
    for i, s in enumerate(L):
        if not s.strip(): N.append((99, ["refus : texte vide"])); continue      # sans probleme annonce, un texte vide etait rendu quand toutes les versions l'etaient
        P = juger(s); neuf = V[i]-src; perdu = src-V[i]-faux; seul = neuf-set().union(*(V[j] for j in range(len(L)) if j != i)) if len(L) > 1 else set()
        autres = [len(V[i] & V[j])/max(1, len(V[i] | V[j])) for j in range(len(L)) if j != i]
        n, m = len(s.split()), len(texte.split())
        c = cout(s, P)+brut(s, source or texte)+PERDU*len(perdu)+NEUF*len(neuf)+DOUTE*len(faux & V[i])+.35*len(seul)-2.5*(sum(autres)/len(autres) if autres else 0)+max(0, n/max(m, 8)-1.35)*3
        N.append((c, P))
    k = min(range(len(L)), key=lambda i: N[i][0]); return L[k], N[k][1], [round(c, 1) for c, _ in N]

# ---------- 27/12 : les alertes du code, avant de recommencer. Une seconde ecriture prend jusqu'a 40 s, et la moitie des alertes etaient fausses (brouillon/essai_paires.py) ----------
# les reperes poses par le code (LISTE-1, code_2) : leur chiffre n'est pas un chiffre de la personne ; un telephone est un seul nombre, quels que soient ses espaces
REPERE = re.compile(r"(?i)\bLISTE?-\d+\b|\b(?:code|extrait|bloc|zq|page|adresse|url|mail|courriel|contact|message|alerte|journal)_\d+\b"); TEL = re.compile(r"(?<![\d.,])0\d{1,2}(?:[ .-]\d{2,3}){3,4}(?![\d.,]?\d)")
def nu(x): return TEL.sub(lambda m: re.sub(r"\D", "", m[0]), REPERE.sub(" ", x))
def genre(p): return p if p.startswith(("chiffre", "unité", "valeurs")) else p.split(" : ")[0]      # « pas de video » et « pas de vidéo » : la meme alerte
RETOUR = re.compile(r"\b(?:nah|nope|wait|actually|scratch that|never ?mind|i mean|nan|enfin|attends?|finalement|en fait|pardon|sorry|or was it|plutot|au debut|at first|i thought|oublie|forget|or rather|make that|disons)\b|(?<=, )well\b|\b(?:no|non)\b(?=\s*[,.;!]|\s+(?:wait|attends?|actually|en fait|pardon|pas|la|le|les|the|at|en|in|"+_V+"))")
TETE = re.compile(r"(?:^|[.,;:!?…(\n-]|\b(?:et|mais|ou|donc|puis|alors|surtout|stp|svp|please|pls|and|but|or|also|so|then|just|juste|sinon|aussi|attention|merci|ok|okay|bon|you|tu|vous|should|must|can|may|will|to|qu'on|de|d'))\s*$"); PRON = re.compile(r"\b(?:i|we|they|it|he|she|these|those|this|that|who|which|je|j'|j|il|elle|ils|elles|on|ca|cela|qui|nous)\s*$")
IDIOME = re.compile(r"(?:sans|without) (?:(?:aucun |any |a )?(?:doute|soucis?|problemes?|blague|deconner|rire|mentir|pitie|faute|arret|cesse|exception|doubt|fail|warning)\b|(?:me|te|se|nous) ruiner|(?:plus )?attendre|exploser|breaking the bank|going broke|spending a fortune)|(?:pas|no|aucune?) (?:de |d')?(?:idees?|soucis?|problemes?|panique|inquietude|stress|pression|rush|worries|doubt|pressure|offen[cs]e|cap|way|clue|joke|luck|chance|kidding)\b|(?:don'?t|do not|never|jamais) (?:worry|forget|hesitate|mind|bother|give up)\b|(?:n'|ne t')?(?:oublie|hesite|inquiete)\w* (?:surtout )?(?:pas|jamais)\b")
VEUT = re.compile(r"\b(?:want|wanna|like|veu[xt]|voudrais|voulons|veulent|dois|doit|doivent|devrai[st]|faut|faudrait|aime\w*|should|must)(?:n't|nt)?\b"); AGIR = r"(?:touch|change|use|add|put|make|remove|delete|mention|tell|say|write|include|break|move|modify|give|send|invent|rewrite|edit|replace|answer|post|show|"+ORDRE[3:-1]+r"|supprime|modifie|previens|repond|reponds|traduis|cite|montre|mentionne|signe)"
RELATIF = re.compile(r"dont (?:une?|deux|trois|quatre|cinq|\d+|les?|la|l'|je|j'|tu|il|elle|on|nous|vous|ils|elles|ce|cette|mon|ma|mes|ton|ta|tes|son|sa|ses|leurs?|certaine?s|plusieurs|la plupart|au moins|environ|chaque)(?=\W|$)")
def defendu(x, texte):
    """« don't touch the footer » interdit ; « the app doesn't work », « jamais compris », « don't know » racontent. Le mot juste avant fait la difference."""
    x, t = cle(x).strip(), cle(texte); i = t.find(x[:24]); av = re.sub(r"\b(?:ne |n')$", "", t[:max(i, 0)][-30:])      # le code a pu ajouter le « ne »
    if RELATIF.match(x): return False                                                       # « 40 paliers, dont un sur quatre gratuit » : le « dont » français n'est pas « don't »
    if IDIOME.match(x) or re.match(r"never (?:seen|had|got|knew|did|was|been|heard|tried|\w+ed)\b|jamais (?:ete|eu|su|vu|lu|pu|fait|compris|(?!de |une |le |que )\w+e)\b(?! (?:de|d'|le|la|les) )", x) and not re.search(r"\b(?:should|must|to|doit|doivent) $", av): return False
    if re.match(r"(?:don'?t|do not) (?:have (?:much|enough|time|money|a (?:lot|clue|car))|know|think|care|understand|remember)\b", x): return False      # « dont have much money » : le « i » est tombe
    if re.match(r"never\b", x) and re.search(r"\byou $", av): return False                  # « you never get it right » : un reproche
    if re.match(r"(?:surtout pas|sans|without|no more|stop|arrete\w* de|aucune?)\b", x): return True
    if (m := re.match(r"no (?:\w+ )?([a-z]{4,})\b", x)) and re.search(r"\b"+m[1]+r"\W+$", av): return False      # « on the left side, no right side » : une correction
    if re.match(r"(?:pas d|no )", x): return not re.search(r"\b(?:there'?s|there is|there are|have|has|had|got|gets?|is|are|was|were|ai|as|a|avons|ont|avait|avais|y a|est|fait|jai|ya)\s*$", av)
    if VEUT.search(x[:22]): return True                                                     # « I don't want music », « ca ne doit pas clignoter »
    return not PRON.search(av) and (bool(TETE.search(av)) or bool(re.match(r"(?:don'?t|do not|never|ne |n'|jamais )? ?(?:"+AGIR+r")e?s?\b", x)) and not re.match(r"(?:change|met|fait)\b", x))
def plat(x): return re.sub(r"\bcannot\b", "can not", cle(nu(x)))                            # « I cannot use any » nie autant que « I can not »
def objets(y):
    """Ce que l'interdit vise : « pas de musique ni de voix et refais le titre » : musique, voix."""
    return [m for m in re.findall(r"[a-z]{4,}|(?:(?<=\bde )|(?<=\bno )|(?<=\bsans )|(?<=\bany )|(?<=\bwithout )|(?<=\buse ))[a-z]{3}\b", re.split(r"\b(?:et|and|mais|but|puis|then|car|because|parce|sinon|otherwise)\b", cle(y))[0]) if m not in FR and m not in EN and m not in VIDES and m not in ("sans", "without", "jamais", "never", "surtout", "arrete", "arreter", "stop", "more", "aucun", "aucune", "plus", "pouvoir", "able", "aime", "jaime", "aimes", "want", "doit", "doivent", "should", "shouldn", "mustn", "veux", "veut")]
OTER = re.compile(r"\b(?:non|retir\w+|enlev\w+|supprim\w+|coup(?:e|er|ez|es)|remov\w+|delet\w+|drop\w*|mut(?:e|ed|ing)|skip\w*|hid(?:e|den|ing)|cach\w+|masqu\w+|absen\w+|refus\w*|detest\w*|hate\w*|dislike\w*|silen\w+|avoid\w*|zero|rid|out|off|plutot|rather|moins|less|bann?\w*|interdit\w*|nobody|personne|rempla\w+|repla\w+|autres?|another|other|else|sauf|except|disabl\w+|desactiv\w+|bloqu\w+|block\w*|empech\w+|prevent\w*|lock\w*)\b")
# ---------- 28/12 : le sens d'une omission. « n'omets pas les noix » et « omets les noix » portent le meme mot de refus : sa presence ne prouve rien. On compte les refus qui portent sur la chose, dans le message et dans le texte rendu : pair, elle y est ; impair, elle n'y est pas. Le signe ne doit pas changer ----------
_TAIRE = r"(?:omit\w*|omett\w*|omet[sz]?|omis\w*|exclu(?!siv)\w*|skip\w*|forg[eo]t\w*|overlook\w*|neglect\w*|neglig\w*|(?:leav\w+|left|miss\w*) (?:out|off)\b(?! (?:at|for|on|in|all|over|to)\b)|oubli(?:e\w*|ons|ant)|zapp\w*|laiss\w+ (?:(?:surtout|pas|jamais) ){0,2}(?:tomber|de cote)|hid(?:e|es|den|ing)|cach(?:e\w*|ant)|masqu\w+|mask(?:s|ed|ing)?)"      # dire ou montrer : nommer la chose suffit a tenir « n'omets pas »
_PERDRE = re.compile(r"\b(?<!\bthe )(?<!\bmy )(?<!\byour )(?<!\bour )(?<!\bun )(?<!\bdu )(?<!\bdes )(?:"+_TAIRE+r"|remov\w*|delet\w*|eras\w*|drop\w*|scrap\w*|ditch\w*|cut(?:s|ting)?|cancel\w*|strip\w*|block\w*|mut(?:e|ed|ing)|miss(?:es|ed|ing)?|lack\w*|absen\w*|withh[eo]ld\w*|ignor\w*|retir\w+|enlev\w+|supprim\w+|effac\w+|annul\w+|abandonn\w+|manqu\w+|coup(?:e[rsz]?|ees?|ant))\b")
_NON = re.compile(r"\b(?:not|never|cannot|no|nor|ni|ne|pas|jamais|avoid\w*|evit\w+|stop\w*|arret\w+|refus\w*|prevent\w*|empech\w+|aucune?)\b|n't\b|\bn'"); _SANS = re.compile(r"\b(?:sans|without)\b"); _FLOU = re.compile(r"\b(?:instead|lieu|plutot|rather|except|sauf|unless|if|when|whether|si|quand|risk\w*|risque\w*)\b")
_LIEN = re.compile(r"[,:()]|\b(?:and|et|but|mais|or|ou|nor|ni|then|puis|donc|so)\b"); _DET = r"(?:the|my|our|your|his|her|its|their|any|all|this|that|these|those|le|la|les|l'|mon|ma|mes|notre|nos|ton|ta|tes|votre|vos|son|sa|ses|leurs?|ce|cet|cette|ces|tout|toute|toutes|tous|aucune?|de|d'|du|des|an?|une?|\d+|also|even|aussi|meme|surtout|non|please|stp|absolument|about)"
_VAGUE = re.compile(r"(?:parts?|parties?|section|bit|details?|mentions?|passage|truc|thing|chose|idee|idea|cote|whole|entire)$"); _ARRET = set("to que qu' that how why what who where when if si i you he she it we they me him them us je j' tu il elle on nous vous ils elles qui quoi comment pourquoi ca cela c' is are est sont not pas ne n' because parce car since from in at with for pour dans avec chez en au aux by par and et or ou but mais then puis of on sur s' m' t' se y before after until avant apres jusqu' without sans yet again encore near sous under over like comme than ok oh go do as up la le or ou ni nor am has have".split())
_PREDICAT = re.compile(r"(?: (?!(?:if|when|that|who|which|because|so|since|as|where|you|i|we|they|it|he|she|si|quand|qui|que|car|parce|je|tu|il|elle|on|ils|elles)\b)[a-z0-9'-]+){0,3}? (?=(?:is|are|be|was|were|must|should|can|cannot|could|may|might|will|shall|need\w*|has|have|doit|doivent|peut|peuvent|est|sont|sera|seront|soit|soient|ne|n')(?:n't)?(?:\b|(?<=')))")
def tenue(x, s):
    """« sans oublier les regles » : l'idee x defend d'omettre une chose, et le texte rendu la nomme sans la refuser. Vrai : elle est tenue, quoi qu'en disent les mots de refus."""
    C_ = [L for _, _, L, g in commandes(cle(x)) if g]; k = cle(s) if C_ else ""; return bool(C_) and not re.search(r"\d", x) and all(set(signes(L, k)) == {1} for L in C_)
def _tige(o): return r"\b"+(re.escape(o[:max(4, len(o)-2)])+r"\w*" if len(o) > 4 else re.escape(o.rstrip("s"))+r"(?:s|x|e|es)?\b")
def _cible(z):
    """La chose visee par un verbe d'omission, juste derriere lui : ([ses mots, deux au plus], fin), ou None si ce n'est pas une chose (« n'oublie pas de m'appeler », « forget what i said »)."""
    L, fin, vague = [], 0, False
    for m in re.finditer(r"\s*([a-z]{1,2}'(?=[a-z])|[a-z]+(?:'s|')?|\d+|\S)", z):
        w = re.sub(r"'s?$", "", m[1]) if len(m[1]) > 2 else m[1]
        if not L and re.fullmatch(_DET, w): continue
        if not L and _VAGUE.match(w): vague = True; continue
        if vague and not L and w in ("on", "sur", "with", "avec", "of", "where", "ou"): continue
        if not re.match(r"[a-z]{2}", w) or w in FR or w in EN or w in _ARRET or w in _MARQUE or len(L) > 1: break
        L.append(w); fin = m.end()
    return (L, fin) if L else None
def _liste(z, c):
    """Les choses suivantes de la meme liste, si elle s'arrete la : « the tax, the tip or the fees »."""
    R, i = [], c[1]
    while (y := re.match(r" ?,? ?(?:and |et |or |ou |ni |nor )?(?="+_DET+r"(?![a-z]))", z[i:])) and y[0].strip() and (d := _cible(z[i+y.end():])): i += y.end()+d[1]; R.append((d[0], i))
    return R if not re.sub(r"^ (?:either|too|please|stp|pls|non plus|aussi)$", "", z[i:].rstrip()).strip() else []
_MARQUE = set("out off tomber please pls stp svp too also aussi entirely completely altogether anymore merci thanks".split())
def _refus(av, ap, pred):
    """0 : la chose est la ; 1 : elle est refusee ; None : on ne sait pas. av, ap : la proposition avant et apres la chose ; pred : ap est son verbe (« the nut warning must not be omitted »)."""
    if pred: return (bool(_NON.search(ap))+bool(_PERDRE.search(ap)) or bool(re.search(r"\b(?:is|are|est|sont) (?:off|out)\b", ap))) % 2
    if _FLOU.search(av): return None
    W = av.split(); pres, large = " ".join(W[-4:]), " ".join(W[-8:]); p = _PERDRE.search(" ".join(W[-6:])) or re.search(r"\b(?:leav\w+|left|keep\w*|kept)\b", large) and re.match(r"(?: [\w'-]+){0,3} (?:out|off)\b(?! (?:at|for|on|in|all|over|to)\b)", ap) or re.search(r"\blaiss\w+\b", large) and re.match(r"(?: [\w'-]+){0,2} (?:tomber|de cote)\b", ap)
    x = large if p else pres; s = _SANS.search(x); x = re.sub(r"\b(sans|without)((?: \w+)?) (?:jamais|aucune?|pas|any|ever)\b", r"\1\2", x) if s else x
    return (bool(p)+bool(s)+bool(_NON.search(x))) % 2
def signes(L, k, tous=False, prudent=False):
    """Le signe de la chose L a chaque fois que le texte k la nomme : 1 elle y est, -1 elle est refusee, 0 on ne sait pas. tous : il faut les deux mots (« phone number », pas « number »). prudent : un autre mot de refus dans la meme proposition (« the phone number stays hidden ») suffit a douter."""
    R = []; T = [_tige(o) for o in L]; r = re.compile(r"(?:\W+\w+){0,2}?\W+".join(T) if tous else "|".join(T))
    for z in re.split(r"[.!?;\n]", k):
        for m in r.finditer(z):
            j = m.end(); F = _LIEN.search(z, j); ap = z[j:F.start() if F else len(z)]; q = _PREDICAT.match(ap); C = [(0, 0), *((x.start(), x.end()) for x in _LIEN.finditer(z, 0, m.start()))]; av = z[C[-1][1]:m.start()]; n = len(C)-1
            while not q and n > 0 and re.fullmatch(r"(?:\s*"+_DET+r"(?![a-z]))*\s*", av):                  # « omit the tax and the nut warning » : la chose est dans une liste, le verbe est plus haut
                lien = z[C[n][0]:C[n][1]]; av = z[C[n-1][1]:C[n][0]]; n -= 1
                if _NON.search(av) or _PERDRE.search(av) or _SANS.search(av):
                    if not _PERDRE.search(av) and lien not in ("or", "ou", "ni", "nor"): av = ""                 # « no onions, the nut warning » : la chose n'est pas refusee
                    break
                if len(av.split()) > 4: break
            v = _refus(av, ap[q.end():] if q else ap, bool(q)); v = None if prudent and v == 0 and (OTER.search(av+ap) or NIER.search(av+ap)) and not (_NON.search(av+ap) and _PERDRE.search(av+ap)) else v; R.append(0 if v is None else -1 if v else 1)
    return R
_ORDRE_OTER = re.compile(r"\b(?:omit|exclude|skip|scrap|drop|forget|leave (?:out|off)|leave(?= (?:[\w'-]+ ){1,4}out\b(?! (?:at|for|on|in|all|over|to)\b))|omet(?:s|tez|tre)|exclu(?:s|ez|re)|oublie[sz]?|zappe[sz]?|laisse[sz]? (?:tomber|de cote))\b")
_ON_OTE = re.compile(r"\b(?:on|nous) (?:a |avons )?(?:oubli\w+|laiss\w+ tomber|zapp\w+|abandonn\w+|annul\w+|enlev\w+|retir\w+)\b|\b(?:we|i)(?:'re|'m| are| am) (?:skipping|dropping|scrapping|leaving out|ditching)\b|\b(?:we|i)(?:'ve| have)? (?:skipped|dropped|scrapped|ditched|cancelled|canceled)\b")
def commandes(t, recit=False):
    """[(debut, fin, [mots de la chose], a garder)] : ce que la personne demande d'omettre, ou defend d'omettre. recit : aussi « on oublie les tonnelles », qui raconte un abandon."""
    R = []
    if not recit and not _PERDRE.search(t) and "leave" not in t: return R
    for m in _PERDRE.finditer(t):                                                          # « n'omets pas », « don't leave out », « sans oublier »
        av = re.split(r"[.!?;:,\n]", re.sub(r"^\S*", "", t[m.start()-60:m.start()]) if m.start() > 60 else t[:m.start()])[-1]; av = _LIEN.split(av)[-1]; z = re.split(r"[.,;:!?(\n]", t[m.end():])[0]; z_ = re.sub(r"^(?: ?(?:surtout|absolument|jamais|pas|plus|rien))+\b", lambda x: " "*len(x[0]), z)
        if (p := re.match(r" ?(.+?) (?:(?:must|should)(?:n't| not| never) (?:ever )?(?:be |get )|ne (?:doi\w+|devrai\w+) (?:surtout )?(?:pas|jamais) (?:etre )?)$", av)) and (c := _cible(p[1]+" ")): R.append((m.start()-len(av.lstrip()), m.end(), c[0], True)); continue      # « the eye wash station must not be left out »
        if not (_NON.search(av+m[0]) or _SANS.search(av) or re.match(r" (?:surtout )?(?:pas|jamais)\b", z)) or PRON.search(re.sub(r"\b(?:(?:do|did|does|have|has|would|could|can)(?:n't| not)|never|ne|n'|cannot) ?$", "", av)): continue
        if m[0].startswith("oubli") and re.match(r" (?:surtout )?(?:pas|jamais|plus) (?:de |d')", z): continue      # « les squats tu oublies, pas de squats » : le « pas de » refuse la chose. « n'oublie pas LE sel » la garde
        q = _NON.search(av) or _SANS.search(av); deb = m.start()-len(av)+(av.rfind(" ", 0, q.start()+1)+1 if q else len(av))
        if (c := _cible(z_)) and (Y := _liste(re.split(r"[.;:!?(\n]", t[m.end():])[0], c)): R += [(deb, m.end()+j, L, True) for L, j in [c, *Y]]
        elif c and not re.search(r"\b(?:is|are|will|est|sont|sera|before|until|avant|yet|encore|too|trop|that|qui|que)\b", z_[c[1]:]) and not _NON.search(z_[c[1]:]) and not _SANS.search(z_[c[1]:]) and not _PERDRE.search(z_[c[1]:]): R.append((deb, m.end()+c[1], c[0], True))
    for m in re.finditer(r"\b(?:don't|do not|never) (leave) (?=(?:[\w'-]+ ){1,4}out\b(?! (?:at|for|on|in|all|over|to)\b))", t):      # « never leave the salary out »
        if c := _cible(t[m.end():]): R.append((m.start(), re.compile(r"\bout\b").search(t, m.end()).end(), c[0], True))
    for m in [*_ORDRE_OTER.finditer(t), *(_ON_OTE.finditer(t) if recit else ())]:          # « leave out the budget », « skip the phone number »
        z = re.split(r"[.,;:!?(\n]", t[m.end():])[0]; o = m.re is _ORDRE_OTER
        if o and (re.match(r" (?:surtout )?(?:pas|jamais|rien)\b", z) or not (TETE.search(t[:m.start()]) or re.search(r"\b(?:non?|nan|nah|nope|en fait|finalement|actually|enfin|well|hmm+|bah|du coup|instead) $", t[:m.start()])) or re.search(r"\b(?:to|de|d'|not|pas|never|n'|ne) *$", t[:m.start()]) and not re.search(r"\b(?:sure|remember|want you|need you|please) to *$", t[:m.start()])): continue
        if not re.match(r" ?(?:about )?(?:the|my|our|your|his|her|their|any|all|this|that|these|those|le|la|les|l'|mon|ma|mes|nos|notre|tes|son|sa|ses|ce|cet|cette|ces|tout\w*|tous)(?![a-z])", z) or not (c := _cible(z)): continue
        if re.match(r"drop|forget|oubli|scrap", m[0]) and not re.match(r" *(?:$|(?:and|et|but|mais|because|parce|car|it|they|we|i|on|please|pls|stp|too|entirely|completely)\b)", z[c[1]:]): continue      # « drop the price to 20 »
        R.append((m.start(), m.end()+c[1], c[0], False))
        R += [(m.start(), m.end()+j, L, False) for L, j in _liste(re.split(r"[.;:!?(\n]", t[m.end():])[0], c)]      # « leave out the tax and the tip »
    if recit: R += [(m.start(), m.end(), [m[1]], False) for m in re.finditer(r"\b(?:the |la |le |les |l')([a-z]{4,}) (?:is|are|est|sont) (?:off|cancel\w*|scrapped|dropped|annul\w*|abandonn\w*)\b", t)]
    return R
_LACHE = re.compile(r"\b(?:mais|but|bon|enfin|finalement|en fait|actually|nah|non|well|,) ?(?:laisse[sz]? tomber|oublie[sz]?(?: ca)?|tant pis|never ?mind|forget (?:it|that)|skip (?:it|that)|drop (?:it|that)|scrap (?:it|that))\W*$")      # « je pensais mettre 200 euros mais laisse tomber »
@lie
def delaisses(source, lang, U=None, D=None):
    """[(debut, fin)] : les bouts du message que la personne abandonne sans les remplacer. Une idee dont elle reparle plus loin (« scrap the flyer. hmm no, do the flyer after all ») est vivante."""
    t = cle(source)
    if len(t) != len(source): return []
    from avis import decisions; from carte import decouper; D = decisions(source, lang) if D is None else D; O = [d["ou_ancien"][0] for d in D if d.get("sur") and d["nature"] == "demande" and not d["nouveau"] and d.get("ou_ancien")]; K = [(a, b, L) for a, b, L, g in commandes(t, recit=True) if not g and signes(L, t)[-1:] == [-1]]
    if not (O or K or _LACHE.search(t) or re.search(r"tomber|oublie|tant pis|mind|forget|skip|drop|scrap", t)): return []
    U = decouper(source, lang, D) if U is None else U; suivi = {a["id"] for a, b in zip(U, U[1:]) if b["type"] == "remplissage" and _LACHE.search(cle(b["texte"]))}      # « j'aurais bien mis 35 euros | mais laisse tomber » : deux morceaux
    Z = [(u["debut"], u["fin"]) for u in U if u["id"] in suivi or u["statut"] == "abandonne" or _LACHE.search(cle(u["texte"])) or u["type"] == "demande" and any(u["debut"] <= o < u["fin"] for o in O)]
    morts = Z+[(u["debut"], u["fin"]) for u in U if _PERDRE.search(t[u["debut"]:u["fin"]]) or any(u["debut"] <= a < u["fin"] for a, _, _ in K)]      # « scrap the ad, Ollie is taking the desk » : la phrase qui abandonne ne reprend rien
    def reprise(a, b): return any(M[-1] >= b and not any(c <= M[-1] < d for c, d in morts) and signes([w], t)[-1:] == [1] for w in {w for w in re.findall(r"[a-z]{4,}", t[a:b]) if w not in FR and w not in EN} if (M := [m.start() for m in re.finditer(_tige(w), t)]))
    return [z for z in Z if not reprise(*z)]+[(a, b) for a, b, _ in K]+[m.span() for a, _, L in K for m in re.finditer(r"\d[\d.,]*(?: (?!et |and |ou |or )[a-z'-]+){0,2}? (?:"+_tige(L[0])+r")|(?:"+_tige(L[0])+r") (?:with|of|for|at|de|a|avec|pour) \d[\d.,]*(?: [a-z]{3,})?", t) if m.start() < a]      # « louer 4 tonnelles mais on oublie les tonnelles »
def delaissee(u, Z, t):
    """L'idee u tient-elle dans un bout abandonne ? Hors de lui, il ne reste ni nombre ni plus de deux mots pleins."""
    a, b = u["debut"], u["fin"]
    if not any(c < b and d > a for c, d in Z): return False
    x = "".join(" " if any(c <= i < d for c, d in Z) else t[i] for i in range(a, b)); return not re.search(r"\d", x) and len([w for w in re.findall(r"[a-z]{4,}", x) if w not in FR and w not in EN and w not in VIDES]) < 3
def omissions(libre, s):
    """Une chose a ne pas omettre que le texte rendu omet, ou une chose a omettre qu'il ajoute. C'est la derniere fois que la personne en parle qui compte. Au moindre doute (dite deux fois dans un sens et dans l'autre), rien."""
    x = nu(libre); t = cle(x)
    if not (C_ := commandes(t)): return []
    k = cle(nu(s)); R = []; vrai = x if len(x) == len(t) else t; en = len(re.findall(r"\b(?:the|and|a|to|of|for|don't|my)\b", t)) > len(re.findall(r"\b(?:le|la|les|et|un|une|de|pas|mon|ma)\b", t))
    vus = set()
    for a, b, L, garder in C_:
        if (*L, garder) in vus or R: continue
        vus.add((*L, garder)); L_ = L if en or garder else L[:1]; A = signes(L_, t, not garder); B = signes(L_, k, not garder, not garder)
        if not A or not B or A[-1] != (1 if garder else -1): continue
        if garder and set(B) == {-1} or not garder and set(B) == {1}: R.append("sens inversé : "+vrai[a:b].strip())
    return R
AGIT = r"\b(?:touch|chang|cass|break|modifi|boug|supprim|effac|delet|remov|move|edit|renam|renomm|remplac|replac|enlev|retir|deplac|ecras|overwrit|overrid)"
NEUVE = re.compile(r"(?:[,;:] |\b(?:et|and|mais|but|puis|then) )(?=(?:"+AGIR+r")\b)")
def portee(z, i):
    """Le debut de phrase qui commande le mot place avant i. « il ne marche pas, et change sa couleur » : un nouvel ordre commence, le « ne pas » d'avant ne le couvre plus. « Do not add music, use photos or... » : une seule liste."""
    L = [m for m in NEUVE.finditer(z) if m.end() < i]; return z[L[-1].end():i] if L and not re.search(r"\b(?:or|nor|ni|ou)\b", z[L[-1].start():]) else z[:i]
_DIRE = r"(?:say|tell|suggest|mention|propos|recommend|advis|talk|dis|dire|parl|conseil|sugger|recommand|repond|repet|bring|offer)"
def renvoie(c, z):
    """Apres le mot defendu, la suite l'interdit avec un petit mot : « do not suggest that », « ne me le propose pas ». Il faut le meme verbe, ou deux verbes de parole : « ajoute de la musique, mais ne la mets pas trop fort » n'interdit pas la musique."""
    v = re.match(r"(?:(?:do not|don'?t|never|please|stop|ne|n'|jamais|surtout|me|m'|le|la|les|l'|lui|nous) ?)*([a-z]{2,})", c); v = v[1] if v else ""; meme = _DIRE if re.match(_DIRE, v) else re.escape(v[:4])
    fin = "" if meme is _DIRE else r"(?=\s*(?:,|$)| (?:again|either|at all|please|du tout|non plus)\b)"      # « mets de la musique, mais ne la mets pas trop fort » : c'est la force qui est defendue
    return bool(v) and bool(re.search(r"\b(?:do not|don'?t|never|avoid|not|stop)\b (?:\w+ )?(?:"+meme+r")\w* (?:\w+ ){0,3}(?:that|it|this|them|those|so|again)\b"+fin+r"|\bne (?:me |m'|nous |lui )*(?:le |la |les |l')(?:"+meme+r")\w* (?:\w+ )?(?:pas|plus|jamais)\b"+fin+r"|\bne (?:me |m'|nous |lui )*(?:"+meme+r")\w* (?:\w+ )?(?:pas|plus|jamais)(?: de)? (?:ca|cela|le faire)\b", z))
_QUE = re.compile(r"(?:surtout )?(?:(?:ne |n')?(?:lui |leur |me )?(?:di[st]|dites|dire|ecri[st]|precise\w*|mentionne\w*|raconte\w*)(?:[- ](?:lui|leur|moi))? (?:surtout )?(?:pas|jamais) (?:que |qu')|(?:do not|don'?t|dont|never) (?:say|tell|mention|write)(?: (?:him|her|them|anyone|people))? that )")
_REFUS_ = re.compile(r"\b(?:pas|sans|jamais|aucune?|no|not|never|without|dont|don't|[a-z]+n't)\b")
def _mot_pour_mot(c, k):
    """Le refus et les deux mots qui le suivent sont dans le texte, a la ponctuation pres : « Attention, pas de noyaux : », « who wasn't there. »"""
    m = _REFUS_.search(c); J = lambda x: " "+" ".join(re.findall(r"[a-z\d]+", x.replace("'", "")))+" "
    if not m: return False
    W = J(c[m.start():]).split()[:3]; return len(W) > 1 and J(" ".join(W)) in J(k)
def _paire_retournee(R, O, c, t, k):
    """« dont mention that helen was sick » dans un long message ou « mention » revient ailleurs : le verbe ET son objet, dits ensemble une seule fois, et ensemble dans le texte sans aucun refus."""
    from analyse import NEG
    if len(R) < 2 or c.find(O[0]) > 34 or re.search(r"\b(?:tout de suite|avant|pour l'instant|encore|maintenant|yet|now|before|until|till|right away|tant que|apres|after|trop|too)\b", t[max(0, t.find(c[:24])):][:len(c)+40]): return False      # « n'en parle pas tout de suite » : c'est le moment qui est defendu
    les = lambda x, r: [z for z in re.split(r, x) if R[0].search(z) and R[1].search(z)]
    if len(les(t, r"[.!?;\n]")) != 1: return False
    libre_ = lambda z: not (re.search(r"\b(?:leav\w+ out|omit\w*|private|secret\w*|to (?:yourself|myself|themselves)|prive\w*|omet\w*|oubli\w*|forget)\b", z) or NEG.search(z) or NIER.search(z) or OTER.search(z) or _PERDRE.search(z) or TEL_QUEL.search(z))
    B = les(k, r"[.!?;\n]"); C = les(k, r"[.!?;,:\n]"); return bool(B) and (all(map(libre_, B)) or bool(C) and all(map(libre_, C)))
def sort(y, libre, s, nulle):
    """Ce que devient un interdit : « interdit perdu », « sens inversé », ou None s'il est tenu, ou si l'on ne peut pas le savoir. nulle : le texte rendu n'a aucune negation."""
    from analyse import NEG; c = cle(y).strip(); t, k = plat(libre), plat(s); i = t.find(c[:24]); av = t[max(0, i-16):i] if i > 0 else ""
    if _mot_pour_mot(c, k): return
    if not defendu(y, libre) or not _QUE.match(c) and re.search(r"\b(?:trop|too|plus|more|compli\w+|complex\w*|difficil\w*|hard|fancy|longue?s?|long|cher\w*|expensive|mechant\w*|rude)\b|\b(?:trucs?|quelque chose|something|anything) (?:de |d')?(?!(?:on|in|to|sur|dans|avant|before|until|for|about|else|pour|qui|that)\b)[a-z]{4,}", c[:44]): return      # « pas trop long » devient « bref », « pas un truc complique » devient « simple » : une nuance, pas un interdit
    if (L := next((L for i_, j_, L, g in commandes(t) if g and i_ < i+len(c) and j_ > i and re.search(r"\b(?:"+_TAIRE+r"|leave)\b", t[i_:j_])), None) if i >= 0 else None) and (B := [x for x in signes(L, k) if x]): return "sens inversé" if set(B) == {-1} else None      # l'interdit est lui-meme d'omettre : un mot de refus dans le texte rendu ne prouve rien, la chose nommee suffit
    garde = re.search(AGIT, c) or re.search(AGIT+r"\w* $", av) or _PERDRE.search(c[:26]); O = objets(c); O = O[1:] if len(O) > 1 and re.match(r"(?:ne |n')?(?:met[st]?|mettez|(?:r?ajout|utilis)\w+) (?:surtout )?(?:pas|plus|jamais) d(?:e |')|(?:do not|don'?t|never) (?:add|put|use|include) any\b", c) and re.match(r"met|r?ajout|utilis|add|put|use|include", O[0]) else O; R = [re.compile(r"\b"+(re.escape(o[:max(4, len(o)-2)]) if len(o) > 4 else o.rstrip("s")+r"(?:s|e|es|ed|ing)?\b")) for o in O]; D = [x for x in R if x.search(k)]
    voeu = re.search(r"\b(?:doi[ts]|doivent|should|must|devrai\w+|j?aime\w*|like|peu[xt])(?:n't|nt)?\b", c[:22])
    if not D: return None if not nulle or NIER.search(k) or (garde or voeu) and TEL_QUEL.search(k) else "interdit perdu"      # « touche pas au reste » : « change seulement le titre »
    if voeu and (R[0] not in D or re.search(r"aime|like", voeu[0]) and re.search(r"\b(?:mieux|meilleure?s?|autres?|better|else|other|another|chang\w*|refai\w*|rempla\w*|replace|redo)\b", t)): return      # « ne doit pas sortir de la carte » : « reste dans la carte »
    V = next((x for o, x in zip(O, R) if not (re.match(AGIT, o) or re.fullmatch(AGIR+"e?s?", o))), None); D_ = [V] if V in D else D      # « pas de viande ni de poisson » rendu « avec de la viande, sans poisson » : le « sans » de l'autre ne compte pas
    W = [(portee(z, m.end()), z[m.end():]) for z in re.split(r"[.!?;\n]", k) for m in R[0].finditer(z)] if V and V is not R[0] else []
    if W and all(NEG.search(z) and (V.search(z+x) or re.search(r"\b(?:any|them|it|aucune?|rien|anything|ne l[ea]s?|n'en)\b", z+x)) for z, x in W): return      # « range mes notes. N'en supprime aucune. » : le verbe interdit l'est toujours
    F = [portee(z, m.end())+re.split(r"[,:(](?! ?(?:et |and |but |mais )?(?:not|pas|non) (?:at|on|in|to|a|au|en|sur|dans)\b)|\b(?:et|and|mais|but|puis|then)\b", z[m.end():])[0] for x in D_ for z in re.split(r"[.!?;\n]", k) if (m := x.search(z))]      # la negation porte sur ce qui la suit : « ajoute de la musique, et pas de photo »
    if any(NEG.search(z) or NIER.search(z) or TEL_QUEL.search(z) or not garde and (OTER.search(z) or _PERDRE.search(z)) for z in F): return      # « cache les prix » tient « pas de prix », mais « retire le bandeau » ne tient pas « touche pas au bandeau »
    if nulle: return "interdit perdu"
    if any(renvoie(c, z[m.end():]+" . "+(Z[i+1] if i+1 < len(Z) else "")) for Z in [re.split(r"[.!?;\n]", k)] for i, z in enumerate(Z) for x in D_ if (m := x.search(z))): return      # « J'ai déjà réinstallé deux fois, donc ne propose pas ça »
    return "sens inversé" if R[0] in D and c.find(O[0]) < 34 and len(R[0].findall(t)) == 1 or _paire_retournee(R, O, c, t, k) else None      # dit deux fois : il est peut-etre aussi demande ailleurs
_QUAND = r"(?:lundi|mardi|mercr|jeudi|vendr|samed|diman|monda|tuesd|wedne|thurs|frida|satur|sunda|demai|tomor|today|matin|soir|morni|eveni)"
PEUT = ((r"\b(?:i|we|he|she|they) (?:can'?t|cannot|can not|won'?t be able to)\b", r"\b(?:i|we|he|she|they) can\b(?! ?not|'t)"), (r"\b(?:je|on|il|elle|j) (?:ne )?(?:peux|peut) (?:pas|plus)\b", r"\b(?:je|on|il|elle) peu[xt]\b(?! (?:pas|plus))"))
DOIT = re.compile(r"\b(?:(?:should|must)(?:n't| not|nt)|"+ORDRE+r"r?s? rien|ne [a-z]+ (?:surtout )?rien)\b[^.,;!?\n]{3,50}")
def interdits(a, libre):
    """Ceux de l'analyse, et ceux qu'elle ne lit pas : « the page shouldn't scroll », « push rien sur main »."""
    L = a["interdits"]; return L+[x for x in DOIT.findall(cle(libre)) if not any(x[:14] in cle(y) or cle(y)[:14] in x for y in L)]
def inverses(libre, s, a):
    """Le contraire de ce que la personne a dit, quand une autre negation du texte le cachait."""
    from analyse import NEG; t, k = plat(libre), plat(s); nulle = not NEG.search(k); R = [f"{x} : {y.strip()}" for y in interdits(a, libre) if (x := sort(y, libre, s, nulle))]
    if not R: R = omissions(libre, s)
    for m in re.finditer(r"\b((?:(?:a|en|au|aux|le|la|les|du|de|des|in|on|at|the|to|with|for|pour|avec) )+)([a-z]{3,}),? (?:(?:et |mais |and |but )?(?:pas|not)|et non) \1([a-z]{3,})\b", t):      # « a gauche pas a droite » : le meme petit mot des deux cotes, c'est un choix ; « avec paul, non avec marie » est une correction
        x, y = m[2], m[3]; F = [z for z in re.split(r"[.!?;,\n]", k) if re.search(r"\b"+y, z)]
        if F and not re.search(r"\b"+x[:max(4, len(x)-2)], k) and len(re.findall(r"\b"+y+r"\b", t)) == 1 and not oppose(y, k) and not any(NEG.search(z) or OTER.search(z) for z in F): R.append("sens inversé : "+m[0].strip())
    for x, y in PEUT:
        W = {m_[:5] for m_ in re.findall(r"[a-z]{4,}", re.split(r"[.,;!?\n]|\b(?:mais|but|et|and)\b", t[m.end():m.end()+60])[0]) if m_ not in FR and m_ not in EN} if (m := re.search(x, t)) else set()      # « je peux pas venir samedi, je peux dimanche » : ce n'est pas la meme chose qui est possible
        if m and not re.search(y, t) and any((n := re.search(y, z)) and not NEG.search(z) and not re.search(r"\b(?:so|so that|pour que|afin que|if|si|until|jusqu'a ce que) $", z[:n.start()]) and (any(re.search(r"\b"+w, z) for w in Q_) if (Q_ := [w for w in W if re.match(_QUAND, w)] or re.findall(r"\b\d+\b", t[m.end():m.end()+60].split(" but ")[0].split(" mais ")[0])) else not W or any(re.search(r"\b"+w, z) for w in W)) for z in re.split(r"[.!?;,\n]", k)): R.append("sens inversé : "+t[m.start():m.end()+30].strip())
    if nulle and (m := re.search(r"\b(?:(?:je|on|il|elle|j) (?:ne )?(?:peux|peut) (?:pas|plus) ([a-z]{3,}(?:er|ir|re))|(?:i|we|he|she|they) (?:can'?t|cannot|won'?t|will not) ([a-z]{3,}))\b([^.,;!?\n]*)", t)):      # « je peux pas venir samedi » rendu « je viens samedi »
        from doutes import _voisins; suite = [x for x in re.findall(r"[a-z]{4,}", m[3]) if x not in FR and x not in EN]
        for z in re.split(r"[.!?;,:\n]|\b(?:et|mais|and|but)\b", k):
            if OTER.search(z) or NIER.search(z) or suite and not any(re.search(r"\b"+x, z) for x in suite): continue
            if m[2] and re.search(r"\b(?:i|we|he|she|they)(?:'(?:ll|m|re|s)| will| am| are| is)?(?: be)? "+re.sub("e$", "", m[2])+r"(?:e|es|s|ing)?\b", z) or m[1] and any(m[1] in V for V in _voisins(set(re.findall(r"\b(?:je|on|il|elle|nous) ([a-z]{3,})", z)), "fr").values()): R.append("sens inversé : "+t[m.start():m.end()].strip()); break
    if (m := re.search(r"\b(?:c'?est|it'?s|dis|dire|say\w*|tell \w+|repond\w*) (?:(?:a|que|un|lui|leur) )*(?:non|no)\b(?! (?:problem\w*|more|longer|need|one|way|idea|wait|pas|stress|plus))", t)) and re.search(r"\b(?:oui|yes)\b", k) and not re.search(r"\b(?:oui|yes|yeah|ouais|non|no)\b", t[:m.start()]+t[m.end():]): R.append("sens inversé : "+m[0].strip())      # « reponds que cest non » rendu « réponds que c'est oui »
    return R[:1]
TEL_QUEL = re.compile(r"\b(?:laiss\w+|gard\w+|conserv\w+|leave|keep\w*|intacte?s?|tels? quels?|telles? quelles?|unchanged|inchange\w*|untouched|as (?:it|they) (?:is|are))\b")
NIER = re.compile(r"\b(?:only|just|except|exclud\w*|forbid\w*|instead|seulement|uniquement|juste|sauf|exclu\w*|ni|nobody|personne|free|tutoie\w*)\b|n't\b")
DERIVE = {"24": "h24|minuit|midnight|jour et nuit|day and night|around the clock|clock|non.?stop|jours?|days?|2 ans", "12": "midi|minuit|noon|midnight|an|annee|year|douzaine|dozen", "15": "quinzaine|quart|quarter|fortnight|2 semaines|deux semaines", "14": "2 weeks|2 semaines|two weeks|deux semaines|fortnight|quinzaine", "16": "seize", "30": "demie?|half|mois|month|trentaine", "31": "mois|month|decembre|december|reveillon|new year", "45": "quarts?|quarter", "48": "2 jours|2 days|48", "50": "moitie|half|demi|cinquantaine", "52": "an|annee|year", "60": "minute|heure|hour|soixantaine", "20": "vingtaine", "40": "quarantaine", "10": "dizaine|decuple|tenfold", "100": "centaines?|tout|tous|toute|completement|entierement|fully|all|every|a fond|hundreds?|plein", "1000": "milliers?|thousands?|k|grand", "1080": "full ?hd|hd", "2160": "4k", "365": "an|annee|year", "33": "tiers|third", "25": "quart|quarter", "75": "quarts|quarters", "200": "double|doubler", "2000": "an 2000|millenium"}
DUREE = "semaine|week|jour|day|heure|hour|h|minute|min|mois|month|an|annee|year|kilo|kg|gramme|km|kilometre|metre|m|cm|centimetre"
def converti(n, u, t):
    """« 2 semaines » et « 14 jours », « 1 h » et « 60 minutes » : le meme nombre dans une autre unite. u : le texte qui dit n, t : l'autre."""
    for A, B in ((u, t), (t, u)):                                                         # 1 h 30 et 90 minutes
        for h, m in re.findall(r"(?<!\d)(\d{1,2}) ?(?:h|heures? (?:et )?|hours? (?:and )?)(\d\d)(?!\d)", A):
            if n in ((h, m.lstrip("0") or "0", m) if A is u else (str(int(h)*60+int(m)),)) and re.search(r"(?<!\d)"+str(int(h)*60+int(m))+r" ?min", B): return True
    if n[-3:] == "000" and re.search(r"(?<!\d)"+n[:-3]+r" ?(?:km|kilomet)", t): return True      # « i ran 5k »
    if not re.search(r"(?<!\d)"+n+r" ?(?:"+DUREE+r")s?\b", u): return False
    return any(re.search(r"(?<!\d)"+str(int(v))+r" ?(?:"+DUREE+r")s?\b", t) for k in (7, 12, 24, 60, 100, 1000) for v in (int(n)*k, int(n)/k) if v == int(v))
def derive(n, t, u=""):
    """Un nombre que la personne a dit autrement : « annees 80 » et 1980, « un an » et 12 mois, « moitie prix » et 50 %, 14:30 et 2:30 pm.
    u : le texte qui ecrit n. Sans unite derriere (« all my friends » rendu « my 100 friends »), le nombre est invente, sauf pour « une douzaine », « des centaines »."""
    from nombres import en_chiffres; t = cle(en_chiffres(t)); M = set(re.findall(r"\d+", t))
    dit = {m[0] for m in re.finditer(r"\b(?:"+DERIVE.get(n, "(?!)")+r")\b", t)}; mesure = re.search(r"(?<!\d)"+n+r" ?(?:%|pour cent|percent)", u) if n in ("25", "33", "50", "75", "100", "200") else re.search(r"(?<!\d)"+n+r" ?(?:/|:|p\b|am\b|(?:"+DUREE+r"|seconde?|sec|decembre|december|janvier|january)s?\b)|(?:\d ?h ?|\d:)"+n+r"(?!\d)|\b(?:december|january) "+n+r"(?!\d)", u)
    return bool(dit) and (bool(mesure) or any(re.fullmatch(r"\w+aines?|dozen|hundreds?|thousands?|milliers?|seize|k|an 2000|millenium|(?:full ?)?hd|4k|2 days|48|(?:2|two) weeks|(?:2|deux) semaines", x) for x in dit)) or len(n) == 4 and n[:2] in ("19", "20") and n[2:] in M or n.isdigit() and (str(int(n)+12) in M and bool(re.search(r"\b"+str(int(n)+12)+r" ?(?:h|:)", t)) or int(n) > 12 and re.search(r"\b"+str(int(n)-12)+r"(?:[:.]\d\d)? ?pm\b", t) is not None)
def compte(n, t, k):
    """« 2 boutons, un rouge et un vert » devenu « un bouton rouge et un bouton vert » : ils sont tous la."""
    m = re.search(r"(?<!\d)"+n+r" ([a-z]{4,})", t) if n in ("2", "3", "4") else None
    return bool(m) and len(re.findall(r"\b"+m[1][:max(4, len(m[1])-2)], k)) >= int(n)
def oppose(x, s):
    """« twenty, not twenty-five », « 400 au lieu de 500 » : l'ancienne valeur est dite comme abandonnee, c'est juste."""
    return re.search(r"\b(?:au lieu d[e'u]s?|plutot que|et non|et pas|mais pas|instead of|rather than|and not|but not|not|non pas|down from|up from)\s?(?:(?:[a-z]+|l') ?)?"+re.escape(x)+r"(?!\w)", s) is not None
ASSEZ = re.compile(r"^(?P<u> ?[a-z%€$]+)?\s*[,;.]?\s*(?:(?:bon|allez|mouais|ou(?: meme| alors)?|disons|ok|okay|well|or(?: even)?|mais|but|enfin),? )?(?:meme |even )?(?P<n>\d+(?:[.,]\d+)?)(?P<v> ?[a-z%€$]+)?,? (?:ca (?:me )?(?:va|suffit|ira|passe)|(?:me )?(?:va|suffit|suffira)\b|c'est (?:bien|bon|ok)|is (?:fine|ok|okay|enough|good)|works|will do|would do|would be fine)(?=\s*(?:[.,;:!?]|$| (?:et|and|mais|but|pour moi|for me|now|maintenant|largement|hein|lol|mdr)\b))")
VOULAIT = re.compile(r"\b(?:(?:je|on) (?:voulai[st]|pensai[st])|j'aurais (?:aime|voulu)|(?:j'|on )avai[st] (?:prevu|pense|dit)|a la base|au depart|i wanted|i was (?:going|planning|hoping|thinking)|(?:i|we)(?:'d| had) planned|we (?:wanted|said|planned)|originally|initially)\b[^.!?\n]{0,30}$")
def deplace(x, t, m):
    """Le nombre trouve en m est-il remplace par un autre de la meme unite ? « du 60, bon 50 ça me va » ; « je voulais 25 minutes mais personne regardera, donc vise 12 minutes ». « 30 chaises, 20 tables ça suffit » garde les deux ; « 60, 50 is fine too » aussi, et « 40 places, 30 ça suffit pour les vip »."""
    z = t[m.end():m.end()+170]; a = ASSEZ.match(z); u = re.match(r" ?([a-z]{2,})", z)
    if a and a["n"] != x:
        p, q = (re.sub(r"s$", "", (w or "").strip()) for w in (a["u"], a["v"]))
        if not q or p == q or q in ("ca", "me", "is"): return True
    return bool(u and VOULAIT.search(t[max(0, m.start()-90):m.start()]) and (n := re.search(r"\b(?:donc|du coup|alors|finalement|so|instead|plutot|now|maintenant)\b[^.!?\n]{0,25}?(?<!\d)(\d+) ?"+re.escape(u[1][:4]), re.split(r"[.!?\n]", z)[0])) and n[1] != x)
def _mesure(z): return m[1][:4].rstrip("s") if (m := re.match(r" ?([a-z%€$]{2,})", z)) and m[1] not in FR and m[1] not in EN else z[:2].strip() if re.match(r" ?[€$%]", z) else ""
_TOT = re.compile(r"(?:[\s,.…]|\b(?:non|no|nan|wait|attends?|en fait|actually|plutot|rather|finalement|euh|uh|ah|bon|ok|okay|allez|disons|pardon|sorry|make it|mets|c'est|it's|on sera|on est|le|la|les|the|du|de|a|at|to|for|pour|vers|on|plus|juste?|about|like|genre|environ|he'?s|she'?s|i'?m|il a|elle a|j'?ai|il est|elle est)\b)*(?<![\w.,])(\d+)")
_JOUR = re.compile(r"\b(?:le|du|au|the|on|by) $"); _AVANT = re.compile(r"(?:\b(?:au lieu d[eu]s?|plutot que|instead of|rather than)(?: (?:les?|la|des?|the|a|en|about))? |\b(?:not|pas) |(?<!pas )(?<!jamais )\b(?:laisse tomber|oublie|forget(?: about)?|drop) (?!pas |jamais |plus )(?:[a-z']+ ){0,4})$")
def ecarte(l, m, k=""):
    """« 150 mots au lieu de 300 », « 20 slides, not 15 », « laisse tomber celui a 50 euros, prends celui a 30 » : le nombre en m est ecarte si un autre, de meme mesure, est la (et garde dans k)."""
    if not _AVANT.search(l[max(0, m.start()-50):m.start()]): return False
    u = _mesure(l[m.end():]); return any(n[0] != m[0] and (not k or re.search(r"(?<!\d)"+re.escape(n[0])+r"(?!\d)", k)) and ((y := _mesure(l[n.end():])) == u or not (y and u) and max(n.start()-m.end(), m.start()-n.end()) < 40 and not _JOUR.search(l[:n.start()])) for n in re.finditer(r"(?<![\w.,:/-])\d+(?![\w:/-]*\d)", l))
def lache(l, m):
    """Le nombre trouve en m dans l est-il laisse par la correction qui le suit ? 2 : oui, un autre de meme mesure ou le plus proche le remplace ; 1 : peut-etre ; 0 : non, la correction parle d'un autre nombre."""
    z = re.split(r"[.!?;\n](?!\d)", l[m.end():m.end()+220])[0]; T = re.finditer(RETOUR, z); r = 0
    if ecarte(l, m): return 2
    for w in T:
        milieu, y = z[:w.start()], _TOT.match(z, w.end()); u = _mesure(z)
        if y and (not re.search(r"\d", re.sub(r"^ ?(?:ou|or|a|to|-) ?\d+", "", milieu)) or u and u == _mesure(z[y.end():])): return 2
        if not y and len(milieu.split()) < 2 or re.search(r"\b(?:pas d|sans|laisse|oublie|annule|forget|drop|cancel|scratch|no )", z[w.start():w.start()+40]): r = 1
    return r
def quitte(x, z):
    """Le nombre x est-il abandonne dans la suite z ? Il faut un « enfin », « no wait »... et une autre valeur derriere, ou un vrai « laisse tomber ». « 250 francs pour ca. Finalement, pas de DJ » garde 250."""
    if not (m := RETOUR.search(z[:45])): return False
    if (e := re.search(r"(?<![\w.,])\d+", z[:m.start()])) and _mesure(z) != _mesure(z[e.end():]) and not ((n := re.search(r"(?<![\w.,])\d+", z[m.end():m.end()+40])) and _mesure(z) and _mesure(z) == _mesure(z[m.end()+n.end():])): return False      # « du 22 il faut 15 euros, euh non 18 » : c'est 15 qui part
    if x.isdigit() and (n := re.search(r"(?<![\w.,])\d+", z[m.end():m.end()+60])) and not _TOT.match(z, m.end()) and _mesure(z) != _mesure(z[m.end()+n.end():]): return False      # « la sortie du 14 est annulee enfin non decalee, il faut 12 euros »
    y = z[m.start():]; loin = re.search(r"[.!?;\n]", z[:m.start()])
    if re.match(r"scratch that|never ?mind|oublie|forget|n(?:on?|an|ah|ope)\W+(?:laisse|oublie|forget|scratch|annule|cancel|never)", y): return not loin or not z[:m.start()].strip(" .!?;\n")
    return any(v[0].strip() != x and (not x.isdigit() or v[0][:1].isdigit()) for v in re.finditer(_V, y[:18+len(m[0]) if loin else 60]))
def date_a_part(l, m):
    """« pas le 27, on sera 16, enfin non 19 » : un autre nombre est plus pres de la correction, et elle ne donne pas de date. Le 27 n'est pas abandonne."""
    z = l[m.end():m.end()+100]; w = RETOUR.search(z); return bool(w and _JOUR.search(l[:m.start()]) and re.search(r"\d", z[:w.start()]) and not re.search(r"\b(?:le|du|au|the|on) (?:the )?\d", z[w.start():w.start()+45]))
def egares(l, k):
    """Des qu'un message change d'avis une fois, l'analyse ne cherche plus aucun nombre perdu. On les cherche ici, seulement dans les phrases sans changement d'avis : « budget 250. Un DJ, non finalement pas de DJ. »"""
    from analyse import REVIREMENT; N = lambda x: re.findall(r"(?<![\w.,:/-])\d{2,}(?![a-z\d]|[.,:/-]\d)", re.sub(r"(?<=\d)[ \u00a0\u202f.,'](?=\d{3}(?!\d))", "", x)); Z = re.split(r"(?<=[.!?;\n])\s+", l)
    if not REVIREMENT.search(l) and not RETOUR.search(l): return []
    l = re.sub(r"(?<=\d)[ \u00a0\u202f.,'](?=\d{3}(?!\d))", "", l); tourne = lambda z: RETOUR.search(z) or REVIREMENT.search(z); la = lambda n: re.search(r"(?<!\d)0*"+n.lstrip("0")+r"(?!\d)", re.sub(r"(?<=\d)[ \u00a0\u202f.,'](?=\d{3}(?!\d))", "", k)); T = [(m[0], lache(l, m)) for m in re.finditer(r"(?<![\w.,:/-])\d{2,}(?![\d]|[.,:/-]\d)", l) if not la(m[0])]      # dans une phrase qui change d'avis aussi : seul le nombre vise par la correction a le droit de partir
    return [f"chiffre {'à vérifier' if x else 'perdu'} : {n}" for n, x in dict(T).items() if x < 2 and not any(y == 2 for z, y in T if z == n)]+[f"chiffre perdu : {n}" for i, z in enumerate(Z) if not tourne(z) and not (i+1 < len(Z) and tourne(Z[i+1][:12])) for n in dict.fromkeys(N(z)) if not la(n)]
def vraies(P, texte, libre, s, a):
    """Les alertes qui tiennent, une fois relues avec le message entier (libre) : le code avait pu couper trop, ou prendre un recit pour un interdit."""
    from nombres import en_chiffres, masquer; from analyse import NEG as NEG_; t, l, k = cle(nu(texte)), cle(nu(libre)), cle(nu(s)); kn = cle(en_chiffres(nu(s))); ln = masquer(cle(en_chiffres(nu(libre)))); F = finales(libre); R = []; chif = lambda y: set(re.findall(r"\d+", re.sub(r"(?<=\d)[ .,'](?=\d{3}(?!\d))", "", cle(y)))); PARTIS = {n for v, y in [*a.get("abandons", ()), *F] for n in chif(v)-chif(y)}
    sur = lambda x: any(cle(v) == x for v, _ in F) or any(lache(ln, m) for m in re.finditer(r"(?<![\w.,])"+re.escape(x)+r"(?!\d)", ln)) or x in PARTIS and len(re.findall(r"(?<!\d)"+re.escape(x)+r"(?!\d)", ln)) == 1      # au moindre doute, rien n'est declare abandonne
    for p in dict.fromkeys(P+egares(ln, kn)):
        n, _, x = p.partition(" : "); x_ = cle(x)
        if n == "interdit perdu":
            if (y := next((y for y in a["interdits"] if sort(y, libre, s, True)), None)): R.append("interdit perdu : "+y.strip())
        elif n in ("chiffre perdu", "chiffre à vérifier") and (x.isdigit() or x in _MOTS_DATE):
            tot = any(quitte(x, re.sub(r"^ (?:ou|or) \d+(?= )", "", ln[m.end():m.end()+100])) and not date_a_part(ln, m) or deplace(x, ln, m) for m in re.finditer(r"(?<!\w)"+re.escape(x)+r"(?!\d)", ln)) and x not in [cle(y) for _, y in F]      # dit juste avant « enfin », « no wait » : sa disparition est normale
            tot = tot or x in PARTIS or any(ecarte(ln, m, kn) for m in re.finditer(r"(?<!\w)"+re.escape(x)+r"(?!\d)", ln)) or n == "chiffre à vérifier" and "chiffre perdu : "+x in P
            if not tot and not (x.isdigit() and (derive(x, s, ln) or converti(x, ln, kn) or compte(x, ln, k) or re.search(r"(?<!\d)(?:19|20)"+x+r"(?!\d)", k) and len(x) == 2)): R.append(p)
        elif n == "chiffre inventé":
            if re.search(r"(?<!\w)"+x+r"(?!\d)", ln):                                           # il vient bien du message, mais d'une idee que le code a cru abandonnee
                if sur(x) and (not oppose(x, kn) and not any(RETOUR.search(kn[m.end():m.end()+60]) for m in re.finditer(r"(?<!\d)"+x+r"(?!\d)", kn)) or any(cle(v) == x for v, _ in F) and not oppose(x, kn)): R.append("abandon revenu : "+x)
            elif not derive(x, libre, kn) and not converti(x, kn, ln): R.append(p)
        elif n == "abandon revenu":
            g = next((cle(y).strip() for v, y in a.get("abandons", ()) if cle(v).strip() == x_), ""); net = re.fullmatch(_V, x_)
            if oppose(x_, k) or oppose(x_, kn): continue
            if any(cle(v) == x_ for v, _ in F) or net and x_.isdigit() or not net and (not g or not re.search(r"(?<!\w)"+re.escape(g)+r"(?!\w)", k) or oppose(g, k)): R.append(p)      # « lundi mercredi vendredi, enfin mercredi j'ai dentiste » : une liste, vendredi reste
        elif n == "monnaie inventée":
            if re.search(r"\b(?:francs?|chf|pounds?|livres|yens?|yuans?|rmb|hkd|gbp|roupies?|rupees|dirhams?|dinars?|roubles?)\b|£|¥", l): R.append(p)      # sinon le code a deja retire le signe
        elif n == "vouvoiement ajouté":
            if re.search(r"\b(?:vous|votre|vos|[a-z]{3,}ez-(?:le|la|les|moi))\b", re.sub(r"\brendez-vous\b", " ", k)): R.append(p)
        elif n == "ordre devenu un constat":
            if not re.search(r"(?:^|[.,;:!?…] |\b(?:et|mais|surtout|donc) )ne "+ORDRE+r"s? (?:surtout )?(?:pas|rien|plus|jamais)\b", k): R.append(p)
        elif n == "bavardage au début":
            if re.match(r"\W*(?:voici|bien sur|d'accord|here is|here's|sure)\b[^.:!\n]{0,60}\b(?:message|version|texte?|demande|consigne|reecri\w*|reformul\w*|rewrit\w*|request|clean\w*)\b[^.:!\n]{0,30}[:!.]", k) and not re.search(r"\bheres\b", l[:80]): R.append(p)
        elif n == "hésitation gardée":
            if not (x_ in ("je voulais dire", "non en fait") or re.search(r"(?<!\w)"+re.escape(x_)+r"(?!\w)", l) and re.search(r"[«\"]", libre)): R.append(p)
        elif n == "tu et je inversés":
            if not re.match(r"(?:peu[xt]|veu[xt]|dois|sais|vois|crois|pens|etais|avais|aurais|serais|pourrais|voudrais|connais|aimes?|mets?)", x_): R.append(p)
        elif n == "sens inversé" and (m := re.search(r"(?:n't|not|pas|plus) (?:\w+ )?([a-z]{4,})$", x_)) and re.search(r"(?:^|[.;:,!?] |\b(?:et|and|puis|then) )"+m[1][:max(4, len(m[1])-2)], k): continue      # « le texte est pas centre » : « Centre le texte »
        elif n == "sens inversé" and (m := re.match(r"pas de ([a-z]{3,})\x1f? devenu", x_)) and (-1 in signes([m[1]], plat(s)) or any(NEG_.search(portee(z, w.end())) for z in re.split(r"[.!?;\n]", plat(s)) for w in re.finditer(r"\b"+m[1][:max(4, len(m[1])-1)], z))): continue      # « no mini games » rendu « do not add any economy features or mini-games » : le refus y est
        elif n == "aparté gardé" : continue                                                     # « Chat wants trading, but no » : une maladresse, le sens est la
        else: R.append(p)
    R += [f"abandon revenu : {cle(v)}" for v, y in F if (q := lambda z: re.search(r"(?<!\w)"+re.escape(cle(z))+r"(?!\w)", sans_heures(kn) if cle(z).isdigit() else kn))(v) and not q(y) and not oppose(cle(v), kn) and not any(p.startswith("abandon") for p in R)]      # « jaune, non, orange » : seul le jaune est reste
    EU, US = r"€|\beuros?\b|\d ?e(?:ur)?\b", r"\$ ?\d|\bdollars?\b|\bbucks?\b|\busd\b"
    if any(re.search(x, l) and re.search(y, k) and not re.search(y, l) and not re.search(x, k) for x, y in ((EU, US), (US, EU))): R.append("monnaie inventée")      # « 40 euros » rendu « $40 »
    return list(dict.fromkeys(R+([] if any(p.startswith(("interdit", "sens")) for p in R) else inverses(libre, s, a))))
_MOTS_DATE = set("janvier fevrier avril mai juin juillet aout septembre octobre novembre decembre january february april june july august september october november december lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday".split())
LEGERES = ("mot perdu", "chiffre à vérifier", "unité inventée", "mots encore bruts", "oubli"); MOYENNES = ("hésitation", "argot", "vouvoiement", "chiffre perdu : short", "chiffre perdu : brief", "chiffre perdu : court", "chiffre perdu : bref", "mots importants")
def certaines(P, n):
    """Celles qui valent une seconde ecriture. n : longueur du message ; une maladresse ne se recommence que si cela prend quelques secondes."""
    return [p for p in P if not p.startswith(LEGERES) and (n < 260 or not p.startswith(MOYENNES))]
