"""La derniere main sur le texte : grammaire que l'IA legere rate, typographie, tics. Sans IA. Jamais dans une citation."""
import re, sqlite3, unicodedata
from ligature import lie
from functools import lru_cache
from revision import natures, hesitations, cle
from noms import PRENOMS
IRR = {"etre": ("suis", "es", "est"), "avoir": ("ai", "as", "a"), "aller": ("vais", "vas", "va"), "faire": ("fais", "fais", "fait"), "dire": ("dis", "dis", "dit"), "pouvoir": ("peux", "peux", "peut"), "vouloir": ("veux", "veux", "veut"), "devoir": ("dois", "dois", "doit"), "prendre": ("prends", "prends", "prend"), "mettre": ("mets", "mets", "met"), "savoir": ("sais", "sais", "sait"), "venir": ("viens", "viens", "vient")}
PERS = {"je": 0, "j'": 0, "tu": 1, "il": 2, "elle": 2, "on": 2}
def _inf(m):
    """« je lui demander » -> « je lui demande » ; un vrai nom ou un mot inconnu ne bouge pas."""
    if HORS.search(cle(m.string[:m.start()])): return m[0]
    v = m["v"]; k = cle(v); p = PERS[cle(m["s"]).strip()]
    if k in IRR: return m["d"]+IRR[k][p]
    if k.endswith("er") and any(l == "fr" and n == "verb" for l, n, _ in natures(k)): return m["d"]+(v[:-3]+"ie" if re.search(r"[ou]yer$", k) else v[:-1])+("s" if p == 1 else "")
    return m[0]
HORS = re.compile(r"\b(?:peu[xt]|puis|pourrai[st]|veu[xt]|voudrai[st]|doi[st]|devrai[st]|vas?|vais|sai[st]|faut|pour|avec|sans|chez|a|comme|selon) $")      # « peux tu me dire », « pour elle manger sain compte » : l'infinitif est juste
# ---------- l'elision : « le arbre » -> « l'arbre », mais « vide le et relance », « puis je aller », « le yoga » ----------
_MUET = re.compile(r"(?:oui|ouais|ouf|ouah|ok|ouistitis?|onz\w*|un|une|uno|uhlans?|et|ou|au|aux|[b-z])$|y(?!$|eux$)")      # rien ne s'elide devant ces mots ni devant une lettre seule (« le e », « de a à z »)
_ELIDE = re.compile(r"(?<!-)\b(?P<c>[MmTtSsJjLlDdNn])e (?=(?P<w>(?:[aeiouyéèêàâîôûœ]|h(?:ésit|abit|abill|eure|omme|istoire|ier\b))[\w-]*))"); _OBJET = {"je", "tu", "il", "elle", "on", "qui", "nous", "vous", "ils", "elles", "ne", "me", "te"}
def _elide(m):
    """Un pronom ne s'elide que devant son verbe : « je me ennuie », « il le a vu ». Apres un ordre, « le » est le complement du verbe d'avant (« rends le accessible », « dis le à Paul ») : seul un vrai nom qui suit en fait un article (« ouvre le onglet »)."""
    c, w = m["c"].lower(), m["w"].lower(); av = re.search(r"(?:^|(?P<tete>[.!?,;:«(\n]|\b(?:et|puis|mais|ou|donc|alors|ensuite|sinon|surtout|pas|bon|ok|stp|svp|plaît|merci)))? ?\b(?P<v>[\w-]+) $", m.string[max(0, m.start()-40):m.start()]); v = av["v"].lower() if av else ""; N = natures_fr(w)
    if _MUET.match(w) and not (w in ("y", "en") and c != "l"): return m[0]
    if c == "d": return m[0] if w == "a" else m[1]+"'"
    if c != "l":
        if c == "j" and w not in ("y", "en") and any(p == "1s" for p, _ in personnes(v)) and not any(p == "1s" for p, _ in personnes(w)): return m[0]      # « puis je aller », « que dois je ajouter »
        return m[1]+"'" if w in ("y", "en") or "verb" in N or not N and not formes(w, "en") else m[0]                    # « Let me in », « call me if » : de l'anglais cite
    if w in ("a", "à", "en", "y") or N and not N & {"noun", "adj", "verb"} or w in PREPO or N & {"adv", "prep"} and v not in PREPO and personnes(v): return m[1]+"'" if w == "a" and v in _OBJET else m[0]
    if av and v not in _OBJET and (av["tete"] is not None or av.start("v") == 0) and any(p[0] == "2" or p == "1s" for p, _ in personnes(v)): return m[1]+"'" if base_nom(w) and not N & {"adj", "adv", "prep"} and not infinitif(w) else m[0]
    return m[1]+"'"
def elision(s): return _ELIDE.sub(_elide, s)
SUJET = re.compile(r"(?<!-)(?P<d>\b(?P<s>[Jj]e|[Tt]u|[Ii]l|[Ee]lle|[Oo]n) (?:(?:ne |n')?(?:me |te |se |le |la |les |lui |leur |nous |vous |y |en |[mtls]['’]){0,2}))(?P<v>[a-zà-ÿ]{2,}(?:er|ir|re|oir))\b(?!-)")
def grammaire(s):
    s = re.sub(r"(^|[.!?] )[Ff]aut\b(?!-)", r"\1Il faut", s)
    s = SUJET.sub(_inf, s)
    s = re.sub(r"\b((?:[Ll]ors|[Pp]uis)?[Qq]u|[Qq]uoiqu)e (?=ils?\b|elles?\b|on\b|un\b|une\b|à\b|en\b)", r"\1'", s); s = re.sub(r"\b([Ss])i (?=ils?\b)", r"\1'", s)
    s = re.sub(r"\bde les\b(?= [a-zà-ÿ]+(?:s|x)\b(?!-))(?! (?:tou(?:s|tes)|mieux|plus|moins|deux|trois)\b)", "des", s); s = re.sub(r"\bà les\b(?= [a-zà-ÿ]+s\b(?!-))(?! (?:tou(?:s|tes)|plus|moins|trois)\b)", "aux", s)
    s = re.sub(r"\b(l'|d'|qu'|n'|s'|j'|t'|m')\s+(?=\w)", r"\1", s, flags=re.I)
    return re.sub(r"\b([^\W\d]{3,}) \1\b(?! \1|-)", lambda m: m[0] if m[1][0].isupper() or cle(m[1]) in ("nous", "vous", "tres", "haha", "tam", "cha", "faire", "bla", "cache", "passe", "toc", "non", "oui", "mieux", "dare", "tiens", "archi", "est", "leu", "wesh") or re.search(r"\b[Pp]as (?:si |trop |très )?$", s[:m.start()]) and "adj" in natures_fr(m[1]) else m[1], s)      # « Duran Duran », « 555 555 », « trois trois-pièces », « faire faire un devis » : rien en trop
# ---------- les formes : ce que le dictionnaire sait de chaque mot, accents compris ----------
@lru_cache(4)
def _base(f): return sqlite3.connect(f.as_uri()+"?mode=ro", uri=True, check_same_thread=False) if f.exists() else None      # une seule ouverture : dix fois plus rapide que rouvrir a chaque mot
@lru_cache(8192)
def formes(m, lang="fr"):
    """(nature, forme de base, description) de ce mot exact ; vide = inconnu, et alors aucune regle ne le touche."""
    import revision; b = _base(revision.DICO/(lang+".db")); m = m.lower().replace("’", "'")
    if b is None: return ()
    k = "".join(c for c in unicodedata.normalize("NFD", m.replace("œ", "oe").replace("æ", "ae")) if unicodedata.category(c) != "Mn")
    return tuple((n, l, (x or "").lower()) for w, n, l, x in b.execute("select mot,nature,lemme,sens from m where cle=?", (k,)).fetchall() if w == m)
_PERS = re.compile(r"(premi|deuxi|troisi)[eè]me personne du (singulier|pluriel)|(premi)[eè]re personne du (singulier|pluriel)")
@lru_cache(8192)
def personnes(m):
    """Les personnes de ce verbe conjugue : {("1s", "changer"), ("3s", "changer")}."""
    return frozenset(({"p": "1", "d": "2", "t": "3"}[(x[1] or x[3])[0]]+(x[2] or x[4])[0], l) for n, l, d in formes(m) if n == "verb" and l for x in _PERS.finditer(d))
@lru_cache(8192)
def natures_fr(m): return frozenset(n for n, _, _ in formes(m))
def infinitif(m): return bool(re.search(r"(?:er|ir|re)$", m)) and any(n == "verb" and not l for n, l, _ in formes(m))
def participe(m): return next((l for n, l, d in formes(m) if n == "verb" and d.startswith("participe passé masculin singulier")), "")
def base_nom(m): return any(n == "noun" and not l for n, l, _ in formes(m))
IRREG = {"1s": {"est": "suis", "a": "ai", "va": "vais", "fait": "fais", "veut": "veux", "peut": "peux"}, "2s": {"est": "es", "a": "as", "va": "vas", "veut": "veux", "peut": "peux"}, "3s": {"es": "est", "as": "a", "vas": "va", "veux": "veut", "peux": "peut"},
         "3p": {"est": "sont", "a": "ont", "va": "vont", "fait": "font", "peut": "peuvent", "veut": "veulent", "sait": "savent", "prend": "prennent", "vient": "viennent", "tient": "tiennent", "doit": "doivent", "reçoit": "reçoivent", "voit": "voient", "croit": "croient"}}
def accorder(v, p):
    """« peut » avec « tu » -> « peux » : la forme voisine du meme verbe, si le dictionnaire la connait. Sinon rien."""
    P = personnes(v); L = {l for _, l in P}
    if not P or any(q == p for q, _ in P) or natures_fr(v) & {"adv", "conj", "prep"}: return v      # « les parents comme les enfants » : « comme » est aussi le verbe commer, qui donnait « comment »
    C = [IRREG[p].get(v, "")]
    if p in ("1s", "2s"): C += [v[:-1]+"s"] if v[-1] == "t" else [v+"s"] if v[-1] in "de" and p == "2s" or v[-1] == "d" else [v[:-1]] if v.endswith("es") and p == "1s" else []
    if p == "3s": C += [v[:-1]+"t", v[:-1], v[:-2]+"it"] if v[-1] == "s" else []
    if p == "3p": C += [v+"nt"] if v[-1] == "e" else [v[:-1]+"nt"] if v.endswith("es") else [v[:-2]+"ient", v[:-1]+"ent", v[:-1]+"ssent", v[:-1]+"sent", v[:-1]+"vent", v[:-1]+"tent"] if v[-1] == "t" else [v+"ent"]
    return next((c for c in C if c and any(q == p and l in L for q, l in personnes(c))), v)
_CLIT = r"(?:ne |n')?(?:me |te |se |le |la |les |lui |leur |nous |vous |y |en |[mtls]['’]){0,2}"
ACCORD = re.compile(rf"(?<![-\w'’])(?P<d>(?P<l>(?:[Qq]u|[Ll]orsqu|[Pp]uisqu|[Ss])['’])?(?P<s>[Jj]e|[Tt]u|[Ii]ls?|[Ee]lles?|[Oo]n|[Çç]a) {_CLIT})(?P<v>[a-zà-ÿ]+)\b(?!['’-])")
def _accord(m):
    """Le verbe suit son pronom : « tu peut », « ils mange », « je veut »."""
    s = m["s"].lower(); p = {"je": "1s", "tu": "2s", "ils": "3p", "elles": "3p"}.get(s, "3s"); av = re.findall(r"[\w-]+", m.string[:m.start()])[-1:]; av = av[0].lower() if av else ""; v = m["v"]
    if re.search(r"[.!?:;,]\s*$", m.string[:m.start()]): av = ""
    if s.startswith("elle") and not m["l"] and av and (av in PREPO-{"que", "et", "ou", "ni"} or "verb" in natures_fr(av) and "conj" not in natures_fr(av)): return m[0]                         # « pour elle manger », « c'est elles que »
    if s == "ça" and av in PREPO-{"que", "et", "ou", "ni"} or s in ("tu", "je") and av and (any(q == p for q, _ in personnes(av)) or av in ("est", "a", "ai", "ont", "sont", "suis", "était", "s'est")): return m[0]      # « as tu mange », « il s'est tu »
    if v not in IRREG["3p"] and v not in IRREG["3s"] and (natures_fr(v) & {"adv", "prep", "conj", "pron", "det", "article"} or s == "ça" and natures_fr(v) != {"verb"} and not re.match(r" (?:pas|plus|jamais|bien|mal|mieux)\b", m.string[m.end():])): return m[0]      # « rends ça plus clair » : « plus » n'est pas le verbe plaire
    if m["d"].endswith("en ") and v == "fait": return m[0]                                      # « je, en fait, »
    if s in ("il", "elle") and any(q == "3p" for q, _ in personnes(v)): return m[0]             # « il mangent » : un seul ou plusieurs ? on ne sait pas
    if s == "ça" and any(q == "3p" for q, _ in personnes(v)): return m[0]
    return m["d"]+accorder(v, p)
PREPO = set("à a de d' en dans autour pour avec sans chez entre par vers sur sous comme selon contre après avant derrière devant et ou ni que qu'à malgré envers hors sauf même parmi c'est".split())

# ---------- l'ordre donne a l'IA : « change », jamais « changes » ni « met » ----------
DEMANDE = set("ajouter changer corriger supprimer enlever retirer remplacer vérifier garder éviter réduire augmenter baisser mettre faire écrire rédiger créer générer modifier expliquer résumer traduire proposer lister indiquer utiliser afficher agrandir déplacer préciser décrire trouver donner montrer dire réparer refaire reformuler simplifier présenter inclure prévoir laisser conserver répondre coder concevoir construire analyser comparer calculer organiser envoyer adapter rendre remettre remonter insérer intégrer optimiser nettoyer trier ranger classer séparer dessiner imaginer inventer raccourcir éclaircir assombrir relire améliorer lire prendre choisir détailler chercher signaler souligner préparer respecter".split())
_IMP = {"mettre": "mets", "remettre": "remets", "faire": "fais", "refaire": "refais", "écrire": "écris", "réduire": "réduis", "traduire": "traduis", "agrandir": "agrandis", "décrire": "décris", "dire": "dis", "inclure": "inclus", "prévoir": "prévois", "répondre": "réponds", "concevoir": "conçois", "construire": "construis", "rendre": "rends", "raccourcir": "raccourcis", "éclaircir": "éclaircis", "assombrir": "assombris", "relire": "relis", "lire": "lis", "prendre": "prends", "choisir": "choisis"}
@lru_cache(512)
def imperatif(i):
    """« ajouter » -> « ajoute », « enlever » -> « enlève », « envoyer » -> « envoie ». Vide si le dictionnaire ne confirme pas."""
    if i in _IMP: return _IMP[i]
    if not i.endswith("er"): return ""
    r = i[:-2]; C = [r+"e", re.sub(r"[eé]([^aeiouyéè]+)$", r"è\1e", r), re.sub(r"y$", "ie", r), r+r[-1]+"e"]
    return next((c for c in C if any(q == "1s" and l == i for q, l in personnes(c))), "")
ORDRES = {imperatif(i): i for i in DEMANDE if i in _IMP}                                     # les autres se calculent a la demande : le dictionnaire peut manquer
_TROIS = {{"rends": "rend", "réponds": "répond", "prends": "prend"}.get(v, v[:-1]+"t" if not v.endswith("ts") else v[:-1]): v for v in _IMP.values()}; _TROISR = "|".join(v for v in _TROIS if v)      # « met » -> « mets »
def ordre(m):
    """Ce mot, en tete de phrase, est-il un ordre donne a « tu » ?"""
    m = m.lower(); return m in ORDRES or m in ("va", "sois", "aie", "viens") or m.endswith("e") and any(q == "1s" and l.endswith(("er", "rir", "llir")) for q, l in personnes(m)) and not natures_fr(m) & {"prep", "conj", "adv", "pron", "det", "article", "intj"}
def tutoie(s):
    """Combien de fois ce texte tutoie, combien de fois il vouvoie."""
    t = len(re.findall(r"(?i)\b(?:tu|te|toi|ton|ta|tes|t['’](?=\w))\b", s))+sum(ordre(m[1]) for m in re.finditer(r"(?:^|[.!?:] |\n)(?:Ne |N['’])?([A-Za-zÀ-ÿ]+)", s)); v = len(re.findall(r"(?i)\b(?:vous|votre|vos)\b", re.sub(r"(?i)s'il vous pla[iî]t|\bpou(?:vez|rriez)-vous\b", "", s))); return t, v
_VOUS = {"faites": "fais", "dites": "dis", "refaites": "refais", "soyez": "sois", "ayez": "aie", "allez": "va", "tenez": "tiens", "venez": "viens"}
def _de_vous(w):
    """« ajoutez » -> « ajoute », « finissez » -> « finis »."""
    k = w.lower(); n = _VOUS.get(k) or next((v for i, v in _IMP.items() if any(q == "2p" and l == i for q, l in personnes(k))), "") or next((imperatif(l) for q, l in personnes(k) if q == "2p" and l.endswith("er")), "")
    return (n[0].upper()+n[1:] if w[0].isupper() else n) if n else ""
_DET = r"(?:les?|la|l['’]|une?|des?|du|mon|ma|mes|ton|ta|tes|ce|cet|cette|ces|au|aux|à|en)"
TETE = r"(?:^|(?<=[.!?:] )|(?<=\n))"
REFUSE = re.compile(r"(?i)(?:ne |n['’])|(?:évite|arrête|cesse|interdis|refuse|empêche|oublie|supprime|bannis|proscris)\b")      # apres « Évite » ou « Ne fais pas », un infinitif est ce qu'il ne faut pas faire
LISTE = re.compile(r":|(?i:\b(?:aide|étapes?|points?|tâches?|objectifs?|buts?|options?|choix|titres?|suivante?s?|listes?|idées?|questions?|parties|chapitres?|sections?|erreurs?|choses?|programme|planning|plan|journée|semaine|règles?|consignes?|conseils?|missions?|projets?|envies?|exemples?|phrases?|verbes?|mots?|textes?)\b)")      # la phrase d'avant annonce une liste : « Explique ces étapes. Créer le compte. »
def _suite(m):
    """« Refais le menu et changer la police » : le second ordre suit le premier, sauf s'il depend d'un verbe ou d'un « pour »."""
    if not ordre(m["o"]) or any(infinitif(w.lower()) or w.lower() in ("pour", "de", "d", "à", "sans", "afin", "laisse", "fais") and i > 2 and w.lower() in ("pour", "sans", "afin") for i, w in enumerate(re.findall(r"[A-Za-zà-ÿÀ-Ý]+", m["a"]))): return m[0]
    if m["o"].lower() in ("laisse", "regarde", "imagine", "va", "viens", "écoute", "compare") or REFUSE.match(m["o"]) or m["i"] not in DEMANDE or re.search(r"\bentre\b", m["a"]): return m[0]      # « Évite les pop-ups et ajouter des pubs » : l'interdit porte sur les deux
    return m["a"]+m["l"]+(imperatif(m["i"]) or m["i"])
def _bouge(P):
    """« Refais le menu. Changer la police. » : au milieu d'ordres, une demande a l'infinitif devient un ordre. Jamais un but (« Créer un site. C'est mon rêve. »)."""
    for i in range(1, len(P)):
        m = re.match(r"([A-ZÀ-Ý][a-zà-ÿ]+(?:er|ir|re))(?= "+_DET+r"(?: |(?<=['’])))", P[i]); a = re.match(r"(?:Ne |N['’])?([A-Za-zÀ-ÿ]+)", P[i-1])
        if not m or not a or m[1].lower() not in DEMANDE or not ordre(a[1]) or infinitif(a[1].lower()) or REFUSE.match(P[i-1]) or LISTE.search(P[i-1]) or any(":" in p for p in P[:i]) or re.search(r"[?:]\s*$|\b(?:ou|est|sont|serait|sera|semble|me|m['’]|peut|doit|faut|permet\w*|rend|prend|coûte|suffit)\b", P[i]) or re.search(r":\s*$", P[i-1]) or i+1 < len(P) and re.match(r"(?:C['’]est|Ce |Cela|Ça|Voilà|Tel)", P[i+1]): continue
        L = re.findall(r"[a-zà-ÿ'’-]+", P[i][m.end(1):]); v = "" if any(any(q[0] == "3" for q, _ in personnes(w)) and not re.fullmatch(r"(?:l|d)['’].*|"+_DET+r"|qui|de|d['’]|leurs?|nos|vos|ses?|son|sa|deux|trois", L[k-1]) for k, w in enumerate(L) if k > 1 and not re.search(r"\bqu[ie'’]", " ".join(L[:k]))) else imperatif(m[1].lower())      # « Lire les notes aide à comprendre » : un vrai verbe suit, ce n'est pas un ordre
        if v: P[i] = v[0].upper()+v[1:]+P[i][m.end(1):]
    return P
_SANS_SUJET = r"(?:(?!\b(?:ils?|elles?|on|qui|ça|cela|ce|c'est|tout|comment|pourquoi|quand|où|si|que|dont|pendant|car)\b|\bqu['’]|, )[^.!?;:A-ZÀ-Ý])"      # rien ici ne peut servir de sujet au second verbe
def ordres(s):
    s = re.sub(r"(?:^|(?<=\. )|(?<=: )(?=[mM]et|[fF]ait|[rR]end|[pP]rend)|(?<=\n)|(?<=[!?] )(?=[A-ZÀ-Ý]))(?![Ll]it (?:une?|des)\b)([A-ZÀ-Ý]?[a-zà-ÿ]+)(?= (?:les?|la|l['’]|une?|des|mon|ma|mes|ce|cette|ces|moi|-?moi)\b(?! (?:an|année|mois|semaine|jour|nuit|veille|matin|soir|même|\d)))(?![^.!?]*, (?:il|elle|ce|cette|le|la)\b)", lambda m: next(((v[0].upper()+v[1:] if m[1][0].isupper() else v) for v in [_TROIS.get(m[1].lower(), "")] if v), m[1]), s)      # « Met le », « Prend cette » ; « Écrit la semaine dernière, ce texte » reste, et « une pub : Réduit les rides » aussi
    s = re.sub(TETE+r"(?P<n>[Nn]e |[Nn]['’])?(?P<v>[A-Za-zÀ-ÿ]+es)(?=(?P<x>-(?:moi|le|la|les|lui|leur|nous)\b| (?:pas|plus|rien|jamais|moi|les?|la|une?|mon|ma|mes|cette|ce|que)\b))", lambda m: (m["n"] or "")+m["v"][:-1] if (m["n"] or "noun" not in natures_fr(m["v"]) or re.match(r"-| (?:moi|les?|une?|la|mon|ma|mes)\b", m["x"]) and base_nom(m["v"][:-1])) and any(q == "2s" and l.endswith(("er", "rir", "llir")) and (m["n"] or l in DEMANDE or l in ("toucher", "regarder", "oublier", "parler", "poser", "commencer", "terminer", "arrêter", "essayer", "tester", "centrer", "aligner", "lancer", "installer", "coller", "copier", "couper", "ouvrir", "fermer", "compter")) for q, l in personnes(m["v"])) and ordre(m["v"][:-1]) else m[0], s)      # « Ajoutes un bouton », « Ne touches pas »
    s = re.sub(TETE+rf"((?:S['’]il te plaît,? )?[Nn]e (?:(?:me|te|le|la|les|lui|leur|nous) ){{0,2}})({_TROISR})(?= (?:pas|rien|plus|jamais)\b)", lambda m: m[1]+_TROIS[m[2]], s)      # « Ne me dit pas »
    s = re.sub(TETE+r"(?P<a>(?:S['’]il (?:te|vous) plaît,? )?(?P<o>[A-ZÀ-Ýa-zà-ÿ]+)\b(?:-\w+)*"+_SANS_SUJET+r"{0,90}?(?:,| et|, et| puis| mais|, mais) ne (?:(?:me|te|le|la|les|lui|leur|nous) ){0,2})(?P<v>"+_TROISR+r")(?= (?:pas|rien|plus|jamais)\b)", lambda m: m["a"]+_TROIS[m["v"]] if ordre(m["o"]) and m["o"].lower() not in ("imagine", "regarde", "écoute", "suppose") else m[0], s)      # « Fais un résumé et ne met pas de tableau » ; « Mon fils ne mange rien et ne prend pas... » a un sujet
    s = re.sub(TETE+r"E([a-zà-ÿ]{3,})\b", lambda m: "É"+m[1] if m[0] != "Elie" and cle(m[0]) not in PRENOMS and ordre("é"+m[1]) and not natures_fr("e"+m[1]) else m[0], s)
    s = re.sub(TETE+r"(?P<a>(?P<o>[A-ZÀ-Ý][a-zà-ÿ]+)\b"+_SANS_SUJET+r"{0,70}?,? et (?:puis )?)(?P<v>"+_TROISR+r")(?= (?:les?|la|l['’]|une?|mon|ma|mes|ce|cette)\b(?! (?:an|année|mois|semaine|jour|nuit|veille|matin|soir|même)\b))", lambda m: m["a"]+_TROIS[m["v"]] if ordre(m["o"]) and m["o"].lower() not in ("imagine", "regarde", "écoute", "suppose") else m[0], s)      # « Change la couleur et met le titre en gras »
    s = re.sub(TETE+r"(?P<v>[A-ZÀ-Ý]?[a-zà-ÿ]+) l['’]en (?=[a-zà-ÿ])", lambda m: m["v"]+"-le en " if ordre(m["v"]) else m[0], s)
    s = re.sub(rf"(?:{TETE}|(?P<e>\b(?:et|puis|mais) |(?<=plaît)[ ]|(?<=plaît,)[ ]|(?<=\w,)[ ]))(?P<v>[A-ZÀ-Ý]?[a-zà-ÿ]+) (?P<p>moi|les?|la)(?P<q> (?:moi|lui|leur|nous))?(?=\s*[.!?,;:]|\s*$|(?P<r> [\w-]+))", _trait, s)
    s = re.sub(TETE+r"(?P<a>(?P<o>[A-ZÀ-Ý][a-zà-ÿ]+)(?:-\w+)*(?: [^\s.!?;:,]+){1,14}?)(?P<l>,? (?:et|puis|et puis|et aussi) )(?P<i>[a-zà-ÿ]+(?:er|ir|re))(?= "+_DET+r"\b|\s+l['’])", _suite, s)
    P = _bouge(re.split(r"(?<=[.!?])\s(?=[A-ZÀ-Ý])", s)) if "\n" not in s else [s]; return " ".join(P)
def _trait(m):
    """« Donne moi », « Mets le en bleu », « Dis le moi » : le trait d'union de l'ordre. « Pèse le pour et le contre » reste."""
    v, p, q, r = m["v"], m["p"], m["q"], (m["r"] or "").strip().lower()
    if not ordre(v) or v.lower() in ("reste", "comme", "entre", "contre") or m["e"] and p != "moi" and not ((x := re.search(TETE+r"(?:S['’]il te plaît,? )?([A-ZÀ-Ýa-zà-ÿ]+)\b[^.!?]{2,90}$", m.string[:m.start("v")])) and ordre(x[1]) and m["e"].strip()): return m[0]      # « il arrive et prend la clef » a un sujet
    if p != "moi" and not q and r and r not in ("en", "dans", "sur", "à", "et", "avec", "plutôt", "maintenant", "ensuite", "aussi", "juste", "vite"): return m[0]
    if p != "moi" and not q and r in ("et", "avec", "dans", "sur", "à") and "noun" in natures_fr(p): return m[0]
    if p != "moi" and re.match(r" et l[ae]s?\b", m.string[m.end():]): return m[0]              # « Compare le et la »
    if p == "moi" and (q or r in ("et", "même", "aussi", "qui", "non")): return m[0]
    return (m["e"] or "")+v+"-"+p+("-"+q.strip() if q else "")
# ---------- a qui parle-t-on, et sur quel ton : on ne passe au « tu » que si la personne tutoie, et sa politesse reste ----------
_POLI = re.compile(r"\b(?:stp|svp|merci|s'?(?:il|te|vous)? ?(?:te|vous) pla[iî]t|please|pls|plz|thanks?|thx)\b"); _TOI = re.compile(r"(?<!\b[a-z]')\b(?:tu|te|toi|tes|ta|t'\w+|stp|wesh|frr|bro)\b|(?:^|[,.!?] ?)(?:frere|mec|poto)\b")
_VOUV = re.compile(r"\b(?:vous|votre|vos|faites|dites|(?!(?:assez|chez|nez|rez|allez)\b)[a-z]{2,}ez)\b")
@lru_cache(2048)
def _nu_ordre(k):
    """« mets », « ajoute », « repete » : un ordre au singulier, tape avec ou sans accents. 2 : ce mot n'est rien d'autre ; 1 : aussi un nom (« liste », « demande »)."""
    if k in {cle(v) for v in _IMP.values()}|{"sois", "viens", "tiens", "dis"}: return 2
    import revision; b = _base(revision.DICO/"fr.db"); L = [x[1:] for x in b.execute("select mot,nature,lemme,sens from m where cle=?", (k,)) if x[0][-1] == "e"] if b and k[-1:] == "e" and len(k) > 3 else []
    return 0 if not any(n == "verb" and (l or "").endswith(("er", "rir", "llir")) and "personne du singulier" in (x or "") for n, l, x in L) or any(n in ("prep", "conj", "adv", "pron", "det", "intj") for n, *_ in L) else 1 if any(n in ("noun", "adj") for n, *_ in L) else 2
@lru_cache(64)
def tutoiement(k):
    """La personne (texte sans accents) tutoie-t-elle ? « tu », « toi », ou un ordre au singulier en tete, apres « et », ou devant « moi »."""
    return bool(_TOI.search(k)) or any((o := _nu_ordre(m[1])) and (o > 1 or m[2]) for m in re.finditer(r"(?:^\W*|[.!?,;:\n] *|\b(?:et|puis|mais|alors|donc|stp) )(?:(?:salut|bonjour|coucou|hello|ok|bon|alors|donc|et|puis|stp) )*(?:n'|ne )?([a-z]+)(?=([ -](?:\d+|deux|trois|moi|les?|la|une?|des|mon|ma|mes|cet?|cette|ces|pas|rien)\b| l')?)", k)) or any(_nu_ordre(m[1]) for m in re.finditer(r"\b([a-z]+)[ -]moi\b", k))
@lru_cache(64)
def vouvoie(k): return bool(_VOUV.search(k) or re.search(r"\bsvp\b", k) and not tutoiement(k))
@lru_cache(64)
def poli(k): return bool(_POLI.search(k))
_VOUS_DIT = re.compile(r"\b(?:[a-z]{2,}ez|etes|faites|dites)[- ]vous\b|\bvous (?:(?:ne|n'|me|m'|nous|le|la|les|l'|lui|leur|y|en) ?){0,3}(?:[a-z]{2,}ez|etes|faites|dites)\b"); _RAPPORTE = re.compile(r"[«»\"“”]|\b(?:m'|nous |lui |leur )(?:a|ont|avait|avaient) (?:dit|ecrit|repondu|demande|envoye)\b|\b(?:il|elle|on|ils|elles) (?:me |m'|nous )?(?:dit|disent|ecrit|ecrivent|demande|demandent|repond)\b|\bj'ai recu (?:ca|ceci|cela)\b")
def vous_perdu(s, texte):
    """La personne dit « vous » a quelqu'un, sans jamais tutoyer, et le texte lui dit « tu » : « pouvez-vous me confirmer » rendu « pourrais-tu me confirmer » (29/12). Etroit expres : ni un message cite, ni une demande d'ecrire a quelqu'un d'autre, ni un texte qui garde un seul « vous »."""
    from plume import _AUTRUI; k = cle(texte).replace("’", "'"); t = cle(s).replace("’", "'"); sans = lambda z: re.sub(r"s'?il vous plait|\brendez-vous\b", " ", z)
    if not (m := _VOUS_DIT.search(sans(k))) or tutoiement(k) or _TOI.search(k) or _RAPPORTE.search(k) or _AUTRUI.search(k): return ""
    if re.search(r"\b(?:vous|votre|vos|veuillez|(?!(?:assez|chez|nez|rez)\b)[a-z]{3,}ez|faites|dites)\b", sans(t)): return ""
    return m[0] if re.search(r"\b(?:tu|te|toi)\b|\bt'[a-z]", t) else ""
def suivis(x):
    """Les infinitifs que le meme ordre commande plus loin dans la phrase : « Veuillez ajouter un bouton et enlever le menu »."""
    return [y[1] for y in re.finditer(r"(?:,| et| ou| puis) (?:de |d['’]|à )?(?:ne pas )?([a-zà-ÿ]+(?:er|ir|re))\b", re.split(r"[.!?;:\n]", x)[0]) if infinitif(y[1])]
def coordonnes(x):
    """Les memes, avec leur pronom : « ... et me la resumer », « ... et lui proposer un cafe »."""
    return [y[1] for y in re.finditer(r"(?:,| et| ou| puis) (?:de |d['’]|à )?(?:ne (?:pas|rien|plus|jamais) )?(?:(?:me|te|se|le|la|les|lui|leur|nous|vous|y|en) |[mtsl]['’](?:y |en )?){0,3}([a-zà-ÿ]+(?:er|ir|re))\b", re.split(r"[.!?;:\n]", x)[0]) if infinitif(y[1])]
def adresse(s, texte=""):
    """Un texte qui tutoie ne vouvoie pas a la phrase suivante. S'il reste un vrai « vous » (des clients, une equipe), rien ne bouge ; ni un verbe que la personne a ecrit elle-meme (« une affiche : fermez la porte »)."""
    k = cle(texte); t, v = tutoie(s); dit = set(re.findall(r"[a-z]{3,}(?:ez|tes)\b", k)); t = t or re.search(r"\b[Vv]euillez\b", s) and tutoiement(k) and not vouvoie(k); svp = "s'il te plaît, " if poli(k) and not poli(cle(s)) else ""
    if not t or v or re.search(r"\bvous\b", re.sub(r"s'il vous plait", "", cle(texte))): return s
    s = re.sub(r"(?i)\b(s['’]il) vous (pla[iî]t)", r"\1 te \2", s); s = re.sub(r"\b([Pp])ouvez-vous\b", r"\1eux-tu", s); s = re.sub(r"\b([Pp])ourriez-vous\b", r"\1ourrais-tu", s)
    def suite(m):
        """Les ordres suivants de la meme phrase, au meme mode : « Ajoute un mode sombre et enleve la pub »."""
        L = suivis(m["r"]); X = [y for y in re.findall(r"\b[a-zà-ÿ]{2,}(?:er|ir|re)\b", m["r"]) if infinitif(y)]
        if (X or m["n"]) and (m["n"] and X or len(X) != len(L) or not imperatif(m["i"]) or not all(y in DEMANDE and imperatif(y) for y in L)): return m[0].replace("euillez", "euillez\0")      # « Veuillez relire la lettre et me la resumer » : a moitie tutoyee, la phrase serait cassee ; elle reste comme elle est
        return m[0] if not L or "veuillez" in dit else m[0][:len(m[0])-len(m["r"])]+re.sub(r"((?:,| et| ou| puis) )([a-zà-ÿ]+(?:er|ir|re))\b", lambda k: k[1]+cle_imp(k[2]) if k[2] in L else k[0], m["r"])
    cle_imp = lambda w: (lambda v: v[0].lower()+v[1:])(imperatif(w))
    s = re.sub(TETE+r"[Vv]euillez (?P<n>ne pas )?(?P<i>[a-zà-ÿ]+)\b(?P<r>[^.!?;:\n]*)", suite, s)
    s = re.sub(TETE+r"([Vv])euillez (?P<n>ne pas )?(?P<i>[a-zà-ÿ]+)\b", lambda m: next(((x[0].upper()+x[1:]) for v in [imperatif(m["i"])] if v and "veuillez" not in dit and all(y in DEMANDE for y in suivis(m.string[m.end():])) for x in [svp+("n'" if m["n"] and cle(v)[0] in "aeiou" else "ne " if m["n"] else "")+v+(" pas" if m["n"] else "")]), m[0]), s)
    return re.sub(r"((?:^|[.!?:,;] |\n|\bet |\bpuis )(?:[Nn]e |[Nn]['’])?)([A-Za-zÀ-ÿ]{3,}(?:ez|tes))\b(?!-(?:vous|y|en)\b| ?[,!])", lambda m: m[0] if cle(m[2]) in dit or m[2].lower() == "allez" and not re.match(r" (?:à|au|aux|dans|sur|chez|en|vers|plus|droit|jusqu\w*|[a-zà-ÿ]+(?:er|ir|re))\b", m.string[m.end():]) or m.string[m.end():m.end()+1] == "\0" else m[1]+(_de_vous(m[2]) or m[2]), s).replace("\0", "")      # « Allez file » : une interjection
def politesse(s, lang="fr"):
    """« Mets s'il te plaît le bouton en bleu » : la politesse coupe l'ordre en deux, elle passe devant."""
    if lang == "en": return re.sub(TETE+r"(Make|Add|Change|Fix|Write|Give|Remove|Keep|Put|Send|Show|Tell|Explain|Use|Create|Build|Draw|Find|Move|Set)( me| it| them)? please (?=(?:the|an?|my|this|these|those|your|some|all|sure|me)\b)", lambda m: "Please "+m[1].lower()+(m[2] or "")+" ", s)
    return re.sub(TETE+r"(?P<o>(?:Ne |N['’])?[A-Za-zÀ-ÿ]+(?:-[a-z]+){0,2}(?: (?:pas|plus|rien|jamais|bien))?) (?P<p>s['’]il (?:te|vous) pla[iî]t) (?="+_DET+r"\b|l['’]|\d|que\b|quelques)", lambda m: "S"+m["p"][1:].replace("plait", "plaît")+", "+m["o"][0].lower()+m["o"][1:]+" " if ordre(re.sub(r"^(?:Ne |N['’])", "", m["o"]).split()[0].split("-")[0]) or re.match(r"(?:Ne |N['’])?\w+ez\b|(?:Ne )?(?:Fai|Di)tes\b", m["o"]) else m[0], s)

# ---------- les accords et les confusions de sons, seulement quand le dictionnaire tranche ----------
COULEURS = set("bleu vert noir blanc gris violet brun blond".split()); SUIVI = r"(?=\s*[.,;:!?)]|\s*$| (?:et|ou|avec|pour|sur|dans|qui|que|en|sans|où|mais|car|afin|à|au|aux|chez|quand|depuis|comme|parce|si)\b)"
FIGES = set("cool chic kitsch punk snob standard médecin rapporteur soldat amateur vainqueur assassin kaki bidon cochon chien mat fan".split())      # « elle est cool », « elle est médecin » : le dictionnaire a « coole » et « médecine », personne ne les dit
@lru_cache(4096)
def accord_adj(w, genre):
    """« lent » au feminin -> « lente », au pluriel -> « lents » ; vide si le dictionnaire ne connait pas la forme."""
    if w in FIGES: return ""
    if w == "frais" and genre != "mp": return "fraîche"+("s" if genre == "fp" else "")
    F = formes(w); adj = any(n == "adj" and not l for n, l, _ in F); pp = participe(w)
    if not (adj or pp) or natures_fr(w) & {"adv", "prep", "conj", "pron", "intj", "det"} and w not in ("clair", "court", "sûr", "flou", "petit", "grand", "gros", "doux", "frais", "fort"): return ""
    fem = [w+"e", w+w[-1]+"e", w[:-1]+"ve", w[:-1]+"se", w[:-2]+"ère", w[:-2]+"ète", w[:-1]+"che", w+"he", w+"ue", w[:-1]+"que", w[:-2]+"rice", w[:-2]+"elle"] if not w.endswith("e") else []; C = {"fs": fem, "fp": [f+"s" for f in fem], "mp": [w+"s", w[:-2]+"aux" if w.endswith("al") else w+"x"]}[genre]; d = {"fs": "féminin singulier", "fp": "féminin pluriel", "mp": "masculin pluriel"}[genre]
    return next((c for c in C for n, l, x in formes(c) if l and (n == "adj" and l == w or n == "verb" and pp and l == pp) and d in x[:60]), "")
_ETRE = r"(?:est|était|sera|serait|semble|reste|devient|paraît)"; _ETREP = r"(?:sont|étaient|seront|seraient|semblent|restent|deviennent|paraissent)"; _ADV = r"(?:(?:pas|plus|trop|très|bien|déjà|vraiment|assez|encore|toujours|jamais|un peu|si|aussi|complètement|totalement|parfaitement) ){0,3}"
def _adj(m, genre):
    w = m["w"]; ap = re.findall(r"[a-zà-ÿ]+", m.string[m.end():m.end()+20])[:1]
    if w in ("tout", "plein", "grognon") or w == "fort" and ap and not re.match(r"\s*(?:[.,;:!?)]|$)", m.string[m.end():]) or w in COULEURS and re.match(r" [a-zà-ÿ]", m.string[m.end():]) and (not ap or ap[0] not in ("mais", "avec", "pour", "sur", "dans", "en", "car", "à")): return m[0]      # « bleu foncé », « noir et blanc » : invariable
    if re.match(r" (?:public|de gamme|défense|marché|ouverte?s?|teint|format|écran)\b", m.string[m.end():]) or w == "court" and re.match(r"(?:Une|Cette) ", m["d"]) and re.search(TETE+r"$", m.string[:m.start()]): return m[0]      # « grand public », « secret défense » ; « Une rumeur court » : le verbe
    if w.endswith("ant") and w not in ("important", "intéressant", "amusant", "élégant", "puissant", "brillant"): return m[0]                    # « une canonnade éclatant sur eux » : le verbe, pas l'adjectif
    a = accord_adj(w, genre); return m["d"]+a if a else m[0]
def _seul(w, large=()):
    """Un vrai nom au singulier, et rien d'autre : ni verbe (« il les porte »), ni adjectif (« les mini jeux »), ni nombre. large : les autres natures permises ici."""
    N = natures_fr(w); return "noun" in N and N <= {"noun", *large} and base_nom(w) and not any("pluriel" in d[:40] or "invariable" in d for _, _, d in formes(w)) and w not in ("deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize", "vingt", "trente", "quarante", "cinquante", "soixante", "cent", "mille", "quart", "demi", "mi", "après-midi", "orange", "marron", "mini", "maxi", "super", "extra", "standard", "pro", "bio")
def _plur(m):
    w = m["w"]; C = (w+"s", w+"x", w[:-2]+"aux" if w.endswith("al") else w+"x"); ap = m.string[m.end():]; large = (("verb",) if m["d"].strip().lower() not in ("les", "leurs") or re.match(r" (?:sont|ont|étaient|seront)\b", ap) else ())+(("adj",) if re.match(r"\s*[.,;:!?]|\s*$| (?:sont|ont|étaient|seront|qui|de|du|des|dans|pour|sur|avec)\b", ap) else ())
    return m["d"]+next((c for c in C for n, l, d in formes(c) if n == "noun" and l == w and "pluriel" in d[:30]), w) if _seul(w, large) and w[-1] not in "sxz" and not ((y := re.match(r",? (?:et|ou) ([a-zà-ÿ]+)", ap)) and base_nom(y[1]) and not infinitif(y[1]) and not re.match(r" (?:le|la|les|moi)\b", ap[y.end():])) and not ((x := re.match(r" ([a-zà-ÿ]+[sx])\b", ap)) and not formes(x[1])) and not (x and any(n == "noun" and "pluriel" in d[:30] for n, _, d in formes(x[1])) and w not in ("mot", "point")) else m[0]
_FEM = re.compile(r"(?!(?:million|bastion|cation|motion|caption|station|section|action|question|option|édition|version)$)[a-zà-ÿ]{4,}(?:tion|sion)$|(?!(?:été|comité|traité|côté|pâté|décolleté|arrêté|invité|député|velouté)$)[a-zà-ÿ]{3,}ité$")      # ces noms sont toujours feminins ; les premiers servent aussi en anglais (« le Station F »)
def _genre(m):
    n = m["n"]; vo = cle(n)[0] in "aeiouyh"
    if not _FEM.match(n) or not base_nom(n) or natures_fr(n) != {"noun"}: return m[0]
    d = m["d"]; r = {"du": "de l'" if vo else "de la ", "au": "à l'" if vo else "à la ", "un": "une ", "ce": "cette ", "cet": "cette ", "le": "l'" if vo else "la "}.get(d.lower()) or ("" if vo else {"mon": "ma ", "ton": "ta ", "son": "sa "}[d.lower()])
    return (r[0].upper()+r[1:] if d[0].isupper() else r)+n if r else m[0]
def _infinitif(m):
    w = m["w"]; i = w[:-1]+"er"; return m["d"]+i if participe(w) == i and (m["f"] and not ("noun" in natures_fr(w) and re.match(r"(?i)(?:veu|voud|faut)", m["f"])) or not natures_fr(w) & {"noun", "adj"}) else m[0]      # « il veut canapé et table »
def _passe(m):
    w = m["w"]; p = w[:-2]+"é"; return m["d"]+p if infinitif(w) and participe(p) == w and w not in ("dîner", "souper", "déjeuner", "goûter", "boulanger", "boucher", "plancher", "danger", "berger", "clocher") else m[0]
FIXES = [(re.compile(a), b) for a, b in (
    (r"\b([Aa]u cas) ou\b(?! (?:un|une|le|la|les|par|bien|des) )", r"\1 où"), (r"\b([Dd])['’]ou (?=vien|sort|part|tu|il|elle|ce|cette|la|le)", r"\1'où "), (r"\b([Jj])usqu['’]a\b", r"\1usqu'à"), (r"(?<![-\w'’])la où (?=je|tu|il|elle|on|nous|vous|ça|c['’])", "là où "),
    (r"\b((?:jour|moment|endroit|lieu|époque|année|ville|pays|page|niveau|mesure|coin|cas)) ou (?=(?:je|tu|il|elle|on|ils|elles) |j['’])", r"\1 où "), (r"\b((?:[Dd]is-moi|[Ss]avoir|[Ss]ais pas|[Mm]ontre-moi|[Ee]xplique-moi)) ou (?=(?:je|tu|il|elle|on|se|est|sont|trouver|aller|mettre|ça) |c['’])", r"\1 où "), (r"(^|(?<!\?)[.!] )Ou (?=(?:est|sont|se trouve\w*|puis-je|dois-je|trouver|aller)\b(?!-ce)[^.!]*\?)", r"\1Où "),
    (r"(?<!\by )\b([Aa]) (?=partir d|cause d[eu'’]|côté d[eu]\b|propos d[eu]\b|travers l|condition (?:de|que)\b|peu près\b|gauche\b|droite\b|nouveau\b|chaque fois\b|ne pas\b)", lambda m: m[0] if m[1] == "a" and re.match(r"chaque fois (?!qu)\w", m.string[m.end():]) and re.search(r"\w $", m.string[:m.start()]) else "À " if m[1] == "A" else "à "), (r"\b([Gg]râce) a (?=\w)", r"\1 à "), (r"\b([Cc])['’]est (?:à|a) dire\b", r"\1'est-à-dire"),
    (r"(^|[.!?] |\b(?:qu['’]|comment |pourquoi |quand |où |combien ))([Ee])st ce qu(?=e\b|['’])", r"\1\2st-ce qu"), (r"\b(a|va|sera|fera|aura) t[ '’-](il|elle|on)\b", r"\1-t-\2"), (r"(?<=[a-zà-ÿ])-t['’](il|elle|on)\b", r"-t-\1"), (r"\b([Cc])omme même(?=\s*(?:[.,;!?]|$))", lambda m: "Quand même" if m[1] == "C" else "quand même"), (r"\b([Mm]algré)s\b", r"\1"), (r"\b([Pp]armi)s\b", r"\1"),
    (r"\ben sorte à ce que\b", "en sorte que"), (r"\b([Pp]allier) (?:à|a) (?=l|ce|cette|ces|son|sa|ses|mon|ma|mes|un|une|tout)", r"\1 "), (r"\b([Pp]allier) au (?=\w)", r"\1 le "), (r"\b([Pp]allier) aux (?=\w)", r"\1 les "), (r"(^|[.!?] )Si (j['’]|tu |il |elle |on )aur(ais|ait)\b", r"\1Si \2av\3"), (r", voir même\b", ", voire même"),
    (r"\b((?:un|le|mon|ton|son|ce|du|de|des|les|mes|prendre|prends) )rendez vous\b", r"\1rendez-vous"), (r"\b([Ww])eek end(s?)\b", r"\1eek-end\2"), (r"\b([Aa])ujourd hui\b", r"\1ujourd'hui"), (r"\b([Vv])is à vis\b", r"\1is-à-vis"), (r"\b([Bb])ien sur(?=\s*(?:[.,;!?]|$)| que\b)", r"\1ien sûr"),
    (r"\b((?:[Ll]e|[Dd]u|[Uu]n|[Cc]e|[Mm]on|[Ss]on|[Aa]u|de) )language\b", r"\1langage"), (r"\b((?:[Ll]a|[Uu]ne|[Mm]a|[Ss]a|de) )connection\b", r"\1connexion"), (r"\b((?:[Ll]e|[Dd]u|[Uu]n|de|[Mm]on|[Aa]u) )traffic\b", r"\1trafic"), (r"\b([Pp]ar) example\b", r"\1 exemple"),
    (r"(?<!\bavant )(?<!\baprès )(?<!\ben )(?<!\bdu )(?<!\bpas )(?<!\bdessus )(?<!\bmalgré )(?<!\bsomme )(?<!\bc'est )\b([Tt])out les\b(?! \w+(?:er|ir|re)\b)(?= ([\w-]+)|)", lambda m: m[0] if m[2] and any(q == "3s" for q, _ in personnes(m[2])) and "noun" not in natures_fr(m[2]) else m[1]+"ous les"), (r"((?:^|[.!?] |\b(?:dans|sur|pendant|de|pour|par|[Cc]['’]est) ))([Tt])out (?=la [a-zà-ÿ]+|l['’][a-zà-ÿ]*(?:ance|tion|sion|ité|ette)\b)", r"\1\2oute "), (r"\b([Tt])oute les\b", r"\1outes les"), (r"\bca\b", "ça"), (r"(^|[.!?] )Ca (?=[a-zà-ÿ])", r"\1Ça "), (r"\b([Tt])res\b", r"\1rès"), (r"\b([Dd])eja\b", r"\1éjà"), (r"\b([Vv])oila\b", r"\1oilà"), (r"\betre\b", "être"), (r"(?<!\bun )(?<!\bdes )(?<!\bdu )(?<!\bmon )(?<!\bmes )(?<!\bton )(?<!\btes )(?<!\bce )(?<!\bces )(?<!\bde )(?<!\bvrai )(?<!\d )\b([Mm])eme(s?)\b(?! (?:de|du|d['’]|sur|avec|qui|internet|drôle))", lambda m: _meme(m)), (r"\b([Dd]e) meme\b(?=\s*(?:[.,;!?]|$)| (?:que|pour)\b)", r"\1 même"), (r"\b([Aa])pres\b", r"\1près"), (r"(^|[.!?,] )([Pp])eut être (?=que\b|qu['’])", r"\1\2eut-être "))]
_UN_MEME = re.compile(r"\b(un|des|du|mon|mes|ton|tes|son|ses|le|les|ce|ces|quelques|plusieurs|\d+) (?:petits?|nouveaux?|autres?|bons?|super|meilleurs?|derniers?|premiers?|vieux|gros) $", re.I)      # « un nouveau meme » : l'image drole
def _meme(m):
    d = _UN_MEME.search(m.string[:m.start()]); fin = re.match(r" (?:(?:pas|si|quand|plus|moins|que)\b|s['’]ils?\b)", m.string[m.end():])      # « les derniers même s'ils sont chers »
    return m[0] if d and not fin and bool(m[2]) == (d[1].lower() in ("des", "mes", "tes", "ses", "les", "ces", "quelques", "plusieurs") or d[1].isdigit()) else m[1]+"ême"+m[2]
def fixes(s):
    """Les fautes de son et d'accent qui n'ont qu'une lecture possible."""
    Z = []                                                                                  # « radio-canada.ca », « photo-apres.jpg », une adresse mail en « .ca » : une adresse ou un fichier n'est pas du francais
    if _NET.search(s): s = _NET.sub(lambda m: (Z.append(m[0]), f"\x03{len(Z)-1}\x04")[1], s)
    for r, b in FIXES: s = r.sub(b, s)
    return re.sub(r"\x03(\d+)\x04", lambda m: Z[int(m[1])], s) if Z else s
_NET = re.compile(r"(?<![\w.@/-])[\w./@-]*\w[.@/][A-Za-z]\w*(?:[./@-]\w+)*")
PASSIF = re.compile(TETE+r"(?P<s>(?:L[ae]s?|L['’]|Une?|Mon|Ma|Mes|Ton|Ta|Tes|Ce|Cette|Ces|Aucune?) ?[^.!?,;:]{2,50}?) (?P<n>ne )?doi(?:ven)?t (?P<p>pas |jamais |plus )?être laissée?s? (?P<i>[a-zà-ÿ]+)\b")
def _passif(m):
    """« Le chat ne doit pas être laissé sortir » n'est pas francais : « Il ne faut pas laisser le chat sortir »."""
    if not infinitif(m["i"]) or bool(m["n"]) != bool(m["p"]) or re.search(r"\b(?:qui|que|dont|est|sont)\b", m["s"]): return m[0]
    return ("Il ne faut "+m["p"] if m["n"] else "Il faut ")+"laisser "+m["s"][0].lower()+m["s"][1:]+" "+m["i"]
PASSIF2 = re.compile(r"\bque (?P<s>(?:les?|la|l['’]|une?|mon|ma|mes|ton|ta|tes|ce|cette|ces) ?[^.!?,;:]{2,50}?) (?P<n>ne )?doi(?:ven)?t (?P<p>pas |jamais |plus )?être laissée?s? (?P<i>[a-zà-ÿ]+)\b")
def _passif2(m):
    """La meme au milieu d'une phrase : « Precise que le chat ne doit pas etre laisse sortir » -> « Precise qu'il ne faut pas laisser le chat sortir »."""
    x = _passif(m); return m[0] if x == m[0] else "qu'i"+x[1:]
def _pluriel(m):
    """« Les ennemis attaque », « Les boutons est gris » : le nom est au pluriel, le verbe suit."""
    v = m["v"]; n = m["n"]
    if not any(k == "noun" and "pluriel" in d[:30] for k, _, d in formes(n)): return m[0]
    if v in ("est", "a", "marche") and re.match(r"\s*(?:[,/]|(?:et|ou|de|du|des|sont|ont)\b)", m["r"]): return m[0]      # « Les façades est et sud », « Les options a et b », « Les boutons marche et arrêt »
    if v not in ("est", "a", "va", "fait", "peut", "doit", "veut", "était", "sera", "marche", "reste") and natures_fr(v) != {"verb"} and not re.match(r" (?:trop|pas|la|le|les|un|une|des|mon|ma|mes)\b(?! (?:plus|moins|mieux)\b)", m["r"]): return m[0]
    return m["d"]+n+" "+(accorder(v, "3p") if any(q == "3s" for q, _ in personnes(v)) else v)+m["r"] if not (v in ("est", "a") and re.match(r" une?\b", m["r"])) else m[0]
def accords(s):
    s = fixes(s); s = re.sub(TETE+r"(?P<d>(?:Tous |Toutes )?(?:[Ll]es|[Mm]es|[Tt]es|[Cc]es|[Ss]es|[Nn]os|[Dd]es) )(?P<n>[a-zà-ÿ]{3,}[sx]) (?P<v>[a-zà-ÿ]+)\b(?!['’-])(?P<r>.{0,12})", _pluriel, s); s = ACCORD.sub(_accord, s); s = PASSIF2.sub(_passif2, PASSIF.sub(_passif, s))
    s = re.sub(r"\b(?P<d>[Ee]lle (?:ne |n['’])?"+_ETRE+" "+_ADV+r")(?P<w>[a-zà-ÿ]{2,})\b(?!['’-])", lambda m: _adj(m, "fs") if not re.search(r"\b(?:et|ou|ni|pour|avec) $", m.string[:m.start()]) else m[0], s)
    s = re.sub(r"\b(?P<d>[Ee]lles (?:ne |n['’])?"+_ETREP+" "+_ADV+r")(?P<w>[a-zà-ÿ]{2,})\b(?!['’-])", lambda m: _adj(m, "fp"), s)
    s = re.sub(r"\b(?P<d>[Ii]ls (?:ne |n['’])?"+_ETREP+" "+_ADV+r")(?P<w>[a-zà-ÿ]{2,})\b(?!['’-])", lambda m: _adj(m, "mp"), s)
    s = re.sub(r"(?:"+TETE+r"|(?<=, )|(?<=\bque )|(?<=\bcar )|(?<=\bsi )|(?<=\bmais )|(?<=\bquand ))(?P<d>(?:[Ll]a|[Cc]ette|[Mm]a|[Tt]a|[Ss]a|[Uu]ne) (?P<n>[a-zà-ÿ]{3,}) (?:ne |n['’])?"+_ETRE+" "+_ADV+r")(?P<w>[a-zà-ÿ]{3,})\b(?!['’-])", lambda m: _adj(m, "fs") if base_nom(m["n"]) and m["n"] not in ("plupart", "moitié", "majorité", "réponse", "couleur", "teinte", "suite", "question") else m[0], s)
    s = re.sub(r"\b(?P<d>(?:[Uu]ne|[Cc]ette) (?P<n>[a-zà-ÿ]{3,}) )(?P<w>[a-zà-ÿ]{3,})"+SUIVI, lambda m: _adj(m, "fs") if base_nom(m["n"]) and m["n"] not in ("fois", "sorte", "espèce", "couleur", "teinte", "demi", "heure", "minute", "seconde", "journée", "année", "nuit", "semaine", "matinée", "soirée") and (m["w"] in COULEURS or m["w"] in ("court", "petit", "grand", "gros", "plat", "rond", "flou", "discret", "complet", "urgent", "clair") or not natures_fr(m["w"]) & {"noun"}) and not (m["w"] in COULEURS and re.match(r" (?:et|ou) ", m.string[m.end():])) else m[0], s)
    s = re.sub(r"\b(?P<d>(?:[Ll]es|[Dd]es|[Cc]es|[Mm]es|[Tt]es|[Ss]es|[Nn]os|[Ll]eurs|[Aa]ux|[Qq]uelques|[Pp]lusieurs) )(?P<w>[a-zà-ÿ]{3,})\b(?!['’-])", _plur, s)
    s = re.sub(r"\b(?P<d>[Dd]u|[Aa]u|[Uu]n|[Cc]et?|[Ll]e|[Mm]on|[Tt]on|[Ss]on) (?P<n>[a-zà-ÿ]{5,})\b(?!['’-])", _genre, s)
    s = re.sub(r"(?P<d>(?P<f>\b(?:vais|vas|va|vont|peux|peut|peuvent|veux|veut|voudrais|voudrait|doit|dois|devrait|devrais|faut|faudrait|pouvoir|vouloir|devoir) |\b(?:[Pp]eux|[Pp]ourrais|[Vv]eux|[Dd]ois)-(?:tu|je) )(?:(?:ne )?(?:pas|plus|bien|aussi|juste|tout|encore) )?(?:me |te |se |le |la |les |lui |leur |nous |vous |y |en |[mtsl]['’]){0,2}|\b(?:[Pp]our|[Ss]ans|[Aa]fin de) (?:me |te |se |le |la |les |lui |leur |[mtsl]['’])?)(?P<w>[a-zà-ÿ]{2,}é)\b(?!['’-])", _infinitif, s)
    s = re.sub(r"\b(?P<d>(?:[Jj]['’]ai|[Tt]u as|[Ii]ls ont|[Nn]ous avons|[Vv]ous avez|[Oo]n a) (?:(?:pas|plus|déjà|bien|tout|jamais|aussi|trop|toujours|encore|juste) ){0,2})(?P<w>[a-zà-ÿ]{2,}er)\b(?!['’-])", _passe, s)
    return re.sub(TETE+r"(?:Il|Elle) est (une?) (?P<n>[a-zà-ÿ]+)(?=[^.!?]*[.!?]|$)", lambda m: f"C'est {m[1]} {m['n']}" if base_nom(m["n"]) and m["n"] not in ("heure", "fois", "temps", "moment", "âge", "point", "cas", "jour", "fait", "lieu", "endroit", "autre", "peu", "monde", "pays", "chose", "question", "règle", "vérité", "façon", "limite") and not re.match(r"[^.!?]* (?:et|ou|que|où|qui|à|si)\b", m.string[m.end():]) else m[0], s)
_PETITS = "le|la|les|un|une|des|du|de|dans|sur|avec|pour|que|qui|et|mais|par|mon|ma|mes|ce|cette|je|tu|il|elle|on|ne|est|the|an?|in|on|of|to|for|with|and|that|is|it|you|i|my|your|from|at"
def repetes(s):
    """Une petite IA qui tourne en rond : la meme phrase deux fois de suite, les memes mots deux fois de suite."""
    s = re.sub(r"((?:^|(?<=[.!?] ))[A-ZÀ-Ý][^.!?:]{6,}\.)(?: \1)+(?=\s|$)", lambda m: m[0] if ":" in s[:m.start()] else m[1], s)      # « Écris un refrain : On va gagner. On va gagner. », « Au secours ! Au secours ! » : voulu
    return re.sub(rf"(?<![\w'’-])((?!(\w+) \2 )(?!(?:et|and) |\w+ (?:et|and) )(?:{_PETITS}) (?:{_PETITS})) \1(?![\w'’-])", r"\1", re.sub(r"(?<![\w'’-])(de|le|et|un|du|je|tu) \1(?= )", r"\1", s), flags=re.I)      # « dans le dans le coin », « of the of the » ; « appeler un chat un chat », « on and on and on » restent
JOURS_ = "Lundi|Mardi|Mercredi|Jeudi|Vendredi|Samedi|Dimanche"; MOIS_ = "Janvier|Février|Mars|Avril|Mai|Juin|Juillet|Août|Septembre|Octobre|Novembre|Décembre"
GUIL = re.compile(r"(?:(?<=^)|(?<=[\s(])|(?<=[\s(][dlnsmtcDLNSMTC]['’])|(?<=[Qq]u['’]))\"(?P<q>[^\"\n{}<>=;\\$_]*?[A-Za-zÀ-ÿ][^\"\n{}<>=;\\$_]*?)(?P<v>,?)\"(?=\s|[.,;!?)]|$)")
CODE = re.compile(r"(?i)\b(?:terminal|console|commandes?|shell|bash|powershell|cmd|python|javascript|sql|html|css|json|regex|script|echo|grep|git|npm|curl|docker|excel|formule|print|printf|import|sudo|code)\b")      # des guillemets de code, l'IA qui lira en a besoin tels quels
def guillemets(s):
    """« J'ai pensé à "Pixel Perdu" » : les guillemets francais. Du code ({"a": 1}, =SI(A1;"oui"), print("x")) garde les siens."""
    return s if '"' not in s or s.count('"') % 2 or CODE.search(s) or re.search(r"(?:^|\s)--?\w[\w-]* \"", s) or re.search(r"[\[{(=:;,\w]\"\S[^\"\n]*\"\s*[:,;\])]|\"\s*[:=]|`", s) and re.search(r"[\[{(=;]\"|\"\s*[:=]\s*[\"\d{\[]|`", s) else GUIL.sub(lambda m: f"« {m['q'].strip()} »{m['v']}", s)
def usages(s):
    """Usages anglais dans un texte francais : « Lundi 3 Mars », « en Anglais », « 19.99 € », « €50 »."""
    s = re.sub(rf"(?<=[a-zà-ÿ,\d] )({JOURS_})(?= (?:\d|prochain|matin|soir|midi|après|et |à |ou |de |pour )|[.,;!?]|$)", lambda m: m[1].lower(), s); s = re.sub(rf"(?<=\b\d )({MOIS_})\b|(?<=\b\d\d )(?!(?<=14 )Juillet)({MOIS_})\b|(?<=\b1er )({MOIS_})\b", lambda m: m[0].lower(), s)
    s = re.sub(r"\b([Ee]n) (Français|Anglais|Espagnol|Allemand|Italien|Portugais|Chinois|Japonais|Arabe|Russe|Coréen)\b", lambda m: m[1]+" "+m[2].lower(), s)
    s = re.sub(r"(?<![\d.])(\d+)\.(\d\d) ?(?=€|euros?\b|francs?\b|CHF\b)", r"\1,\2 ", s); return re.sub(r"(?<!\w)(?<!\d[ \u00a0\u202f])€ ?(\d+(?:[.,]\d\d)?)(?![\d.,]*\d)", lambda m: m[1].replace(".", ",")+" €", s)

# ---------- qui parle : « mon » reste « mon » ----------
_MIEN = {"ton": "mon", "ta": "ma", "tes": "mes", "your": "my"}
def personne(s, texte):
    """La personne dit « mon chien » et l'IA a ecrit « ton chien » : on lui rend son chien. Rien ne bouge si elle dit aussi « ton chien » ou « son chien » (« ecris a Paul que je veux son livre » -> « ton livre »), ni dans une citation."""
    t = cle(texte)
    if re.search(r"\b(?:l[ea]s? (?:[tsv]iens?|[tsv]iennes?|votres?|leurs?(?= (?:[,.;:!?]|$|\w*(?:e|ent|a|ont) )))|yours|hers|theirs)\b", t): return s      # « mes parents viennent, et les tiens apres » : l'IA a peut-etre echange les deux, on n'ajoute pas une faute
    def g(m):
        k = m[1].lower(); n = cle(m[2]); a = r"(?:my|our)" if k == "your" else r"(?:mon|ma|mes)"; b = r"(?:your|yo|ur|his|her|their)" if k == "your" else r"(?:ton|ta|tes|votre|vos|son|sa|ses|leurs?)"
        if not re.search(rf"\b{a} (?:\w+ )?{re.escape(n)}\b", t) or re.search(rf"\b{b} (?:\w+ )?{re.escape(n)}\b", t): return m[0]
        x = _MIEN[k]; return (x.capitalize() if m[1][0].isupper() else x)+" "+m[2]
    return "".join(x if i % 2 else re.sub(r"\b([Tt]on|[Tt]a|[Tt]es|[Yy]our) ([a-zà-ÿ]{3,})\b", g, x) for i, x in enumerate(PROTEGE.split(s)))
_JE = re.compile(r"\b(?:je |j')(?:ne |n'|me |m'|te |t'|le |la |l'|les |lui |leur |y |en |vous )*([a-z]{4,})"); _TU = re.compile(r"\btu (?:ne |n'|me |m'|te |t'|le |la |l'|les |lui |leur |y |en )*([a-z]{4,})")
def inverses(s, texte):
    """« je travaille » devenu « tu travailles » : le verbe meme, avec l'autre personne, et plus du tout la bonne. Hors citation."""
    r = lambda x: re.sub(r"(?:es|[estx])$", "", x); s = cle(re.sub(r"«[^»]*»|\"[^\"]*\"", " ", s)); t = cle(texte); J, T = {r(x) for x in _JE.findall(t)}, {r(x) for x in _TU.findall(t)}; j, u = {r(x) for x in _JE.findall(s)}, {r(x) for x in _TU.findall(s)}
    return sorted((J-T) & (u-j)) if not re.search(r"\b(?:dis|dit|dire|ecri\w*|demande|reponds|explique|rappelle|previens|message|mail|sms|texto|lettre) ", t) else []      # « ecris a Paul que je l'attends » : le « tu » du message a Paul est permis

# ---------- l'anglais ----------
_SEMAINE = "monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|april|june|july|september|october|november|december|english|french|spanish|german|italian|chinese|japanese|portuguese|russian|korean|american|british|european"
def _anglais(m): return bool(formes(re.match(r"[a-z]+", m.string[m.end():])[0], "en"))      # « il a été » cite dans un texte anglais n'est pas « an été »
def _apres_a(m):
    """« a » n'est un article que devant un nom, un adjectif ou un adverbe : « vitamin a every morning », « plan a involves » parlent de la lettre."""
    if m[1] == "A" and re.search(r"[\w,'’)] $", m.string[:m.start()]): return False              # « does vitamin A actually help »
    w = re.match(r"[a-z]+", m.string[m.end():])[0]; N = {n for n, _, _ in formes(w, "en")}; return bool(N) and (bool(N & {"noun", "adj", "adv"}) and not (N & {"det", "pron"}) or w.endswith(("ed", "ing")))
_SUJ = r"(^|[.!?,;:] |\n|, but |\b(?i:if|because|when|what|where|why|how|that|think|sure|know) )"      # « The file I sent you was old » : ce « you » n'est pas le sujet
ANGLAIS = [(re.compile(a), b) for a, b in (
    (rf"(?<![\w./@#-])(?<!variable )(?<!column )(?<!named )(?<!called )({_SEMAINE})(?![\w/@-]|\.\w)", lambda m: m[1].capitalize()), (r"\b([Ii])ts (?=(?:an?|the|not|been)\b(?!-))", r"\1t's "), (r"(^|[.!?,] |\b(?:but|because|and|think|know) )([Ii])ts (?=really\b)", r"\1\2t's "), (r"(?<!\bword )(?<!\bmot )\b([Dd])ont\b(?! (?:le|la|les|je|tu|il|elle|on|nous|vous|ils|un|une|ce|cette)\b| [lj]['’])", r"\1on't"), (r"(?<!\bthe )(?<!\ba )\b([Cc])ant (?=[a-z])", r"\1an't "), (r"\b([Ww])ont (?=[a-z])", r"\1on't "), (r"\b([Dd]oes|[Dd]id|[Ii]s|[Aa]re|[Ww]as|[Ww]ere|[Hh]as|[Hh]ave|[Ww]ould|[Cc]ould|[Ss]hould)nt\b", r"\1n't"), (r"\b([Yy])oure\b", r"\1ou're"), (r"\b([Tt]hat|[Ww]hat|[Tt]here)s (?=(?:an?|the|not|no|why|what|how|it|all|my|your|wrong|happening|going)\b)", r"\1's "), (r"(?<![\w'’])[Ii]m (?=[a-z])", "I'm "), (r"(?<![\w'’])[Ii]ve (?=[a-z])", "I've "),
    (r"\b([Yy])our (?=(?:an?|the|not)\b(?!-))", r"\1ou're "), (r"\b([Ss]hould|[Cc]ould|[Ww]ould|[Mm]ust|[Mm]ight)(n't)? of (?!course)", lambda m: m[1]+(m[2] or "")+" have "), (r"\b([Aa])lot\b", r"\1 lot"), (r"\b([Hh]e|[Ss]he) don['’]t\b", r"\1 doesn't"), (r"\b([Tt]hey|[Ww]e) was\b", r"\1 were"), (r"\b([Tt]hey|[Ww]e) has\b", r"\1 have"), (_SUJ.replace("(?i:if|", "(?i:and|if|")+r"([Ii]t) don['’]t\b", r"\1\2 doesn't"), (_SUJ+r"([Yy]ou) was\b", r"\1\2 were"), (_SUJ+r"([Yy]ou) has\b", r"\1\2 have"),
    (r"(^|[.!?] |\b(?:if|because|but) )([Hh]e|[Ss]he|[Ii]t) have (?=an?\b|the\b|no\b|to\b|\d)", r"\1\2 has "),
    (r"(?<!\b[Ii]l )(?<!\b[Ee]lle )(?<!\b[Ee]t )(?<!\by )(?<!\ben )(?<!\bqui )\b([Aa]) (?=[aeiou][a-z]{2,})(?!u[bcfgklmnprst][aeiou]|uni(?!n)|eu|ewe|one\b|once\b|oui|(?:and|are|also|any|all|out|off|instead|over|already|into|onto|against|above|under|until|unless|even|only|as|is|in|on|or|at)\b)", lambda m: m[1]+"n " if _apres_a(m) else m[0]), (r"\b([Aa])n (?=[bcdfgjklmnpqrstvwyz][a-z]*[aeiouy][a-z]*\b)(?=[a-z]{3,})(?!(?:led|sos|mri|mba|rsi|nda|seo|fbi|fda|sla|roi|nft|rfid)\b)(?!\w+[.@_/]\w)", lambda m: m[1]+" " if _anglais(m) else m[0]), (r"\b([Aa])n (?=(?:user|users|university|unique|unit|useful|usual|european|one)\b)", r"\1 "),
    (r"(?<![\w'’])(the|an?|of|to|and|for|with|my|your|is|are|from|this) \1(?![\w'’-])", lambda m: m[0] if m[1] in ("is", "a", "to", "this") and re.search(r"\b(?:what|it|that|this|\w+ing|\d) $", m.string[:m.start()]) else m[1]))]      # « what it is is a bug » se dit
def anglais(s):
    for r, b in ANGLAIS: s = r.sub(b, s)
    s = re.sub(r"(?<=\w) ([?!])(?=\s|$)", r"\1", s); return re.sub(r"(?<=[a-z\d]) ([;:])(?= [A-Za-z])", r"\1", s)

# ---------- la typographie ----------
_UN = r"(?:km/h|km|cm|mm|kg|Go|Mo|To|Ko|ml|cl|min|CHF|francs?|euros?|€|%|fps|px|m²|m2|m)"
REPETE = re.compile(r"(?<=\w)([!?])\1+|([!?])(?:\s*\2)+(?=\s*$|\s+[A-ZÀ-Ý])")      # « use ?? in C# » : un opérateur, pas une insistance
def typo_fr(s):
    s = REPETE.sub(lambda m: m[1] or m[2], s); s = re.sub(rf"(?<=\d)(?={_UN}(?![\w]))", " ", s); s = re.sub(r"\b(\d{1,2}) ?[hH] ?(\d{2})\b", r"\1 h \2", s); s = re.sub(r"\b(\d{1,2})[hH]\b", r"\1 h", s)
    s = re.sub(r"(?<=[^\s:;!?/«])([!?]+|(?<!\x02);)(?=\s|$)", r" \1", s); s = re.sub(r"(?<=[^\s:/\d\x02]):(?=\s|$)|(?<=\d):(?=\s+\D)", " :", s); s = re.sub(r"« ?(?=\S)", "« ", s); s = re.sub(r"(?<=\S) ?»", " »", s)
    return s
ABREGE = re.compile(r"(?:^|[\s(])(?:\w|(?:[a-z]{1,2}\.)+[a-z]|etc|ex|cf|vs|dr|mr|mrs|ms|mme|prof|st|ave|approx|env|tel|ch|chap|fig|vol|pp|ft|lbs?|oz|al|[ivx]{2,}|(?<=\d )in|inc|ltd|jr|sr|min|max)\.$", re.I)
def _maj(m):
    """Une phrase commence par une majuscule ; pas ce qui suit « p. ex. » ou « 3 p.m. », ni un fichier, ni un mot sans voyelle (npm)."""
    if m[1] == ". " and ABREGE.search(m.string[max(0, m.start()-12):m.start()+1]) or re.match(r"[\w-]*[._/\\@]\w", m.string[m.start(2):]) or not re.search(r"[aeiouy]", cle(m[2])): return m[0]
    return m[1]+m[2][0].upper()+m[2][1:]
def typo(s):
    s = re.sub(r"[ \t]{2,}", " ", s); s = re.sub(r" +(,(?!\d)|\.{3}(?=\s*$|\s+[A-ZÀ-Ý])|\.(?![\w/\\.*+]))", r"\1", s); s = REPETE.sub(lambda m: m[1] or m[2], s); s = re.sub(r"(\.)\s*\1(?![\w./\\])(?<!\.\.)", r"\1", s) if "..." not in s else s      # « le .env », « ../src », « en .NET » restent
    s = re.sub(r"(^|(?<!\.\.)(?<!\?(?=\?))(?<!!(?=!))(?<![*+](?=\?))[.!?] |\n)([a-zà-ÿ][a-zà-ÿ']+)", _maj, s)
    return s.strip()
# ---------- les mots de la personne, que l'IA a « ameliores » ----------
SIMPLE = {"receive": ("get", "gets", "got", "getting"), "obtain": ("get", "gets", "got", "getting"), "purchase": ("buy", "buys", "bought", "buying"), "utilize": ("use", "uses", "used", "using"), "acquire": ("get", "gets", "got", "getting")}
RECHERCHE = re.compile(r"\b(?P<v>[Rr]eceiv|[Oo]btain|[Pp]urchas|[Uu]tiliz|[Aa]cquir)(?P<f>es?|s|ed|ing|)\b(?P<r> (?:(?:the|a|an|any|some|my|your|more|this|that|these|those|enough|new) )*(?P<o>[A-Za-z]{3,}))")
def _simple(m, t):
    i = next(k for k in SIMPLE if k.startswith(m["v"].lower())); F = SIMPLE[i]; o = re.escape(cle(m["o"]))
    if m["v"].lower() in t or re.search(r"\b(?:been|being|be|was|were|is|are|have|has|had|having) (?:\w+ly )?$", av := m.string[:m.start()].lower()) or m["f"] == "ed" and re.search(r"(?:^|[.!?:,] ?|\b(?:the|an?|my|your|his|her|our|their|all|any|each|every|of|for|from|with|and|or|new|newly|recently|these|those|no|to|some) )$", av) or not re.search(rf"\b(?:{'|'.join(F)}) (?:(?:the|a|an|any|some|my|your|more|this|that|these|those|enough|new) )*{o}\b", t): return m[0]
    v = F[2] if m["f"] == "ed" else F[3] if m["f"] == "ing" else F[1] if m["f"] in ("s", "es") or m["f"] == "e" and i[-1] != "e" else F[0]
    return (v.capitalize() if m["v"][0].isupper() else v)+m["r"]
_DET = r"(?:l[ae]s?|une?|des?|du|aux?|ce(?:t|tte|s)?|[mts](?:on|a|es)|notre|votre|nos|vos|leurs?|quel(?:le)?s?|chaque|aucune?|plusieurs)"; APPAREIL = set("mac macbook switch xbox playstation wifi internet ipad iphone kindle steam bluetooth web frigo sud nord est ouest".split())
@lru_cache(None)
def _produits():
    """Les logiciels connus de Torchon. Un pays, un fleuve, une planete gardent leur article : « france est en finale » se corrige en « La France est en finale »."""
    from parler import lignes, aplat
    return {k for f in ("noms_code.tsv", "noms_creation.tsv") for x in lignes(f) if (k := aplat(x[0])) and not re.search(r"(?:file|script|event|store|storage|service)$", k)}      # « le LocalScript » : une chose, l'article est juste
def nus(s, texte):
    """« lumen + nanite activés, pas sûr que nanite soit utile » devenu « le Lumen et le Nanite » : un produit que la personne nomme sans article, comme sujet d'un verbe, n'en prend pas. « sur switch » -> « sur la Switch » est juste : il faut l'avoir vu sujet."""
    t = cle(texte); sujet = lambda k: re.search(rf"(?:^|[.,;:!?(] |\b(?:que|quand|si|et|mais|car) ){re.escape(k)} (?:ne |n')?(?:est|soit|sont|a|fait|marche|plante|met|renvoie|bug|refuse|affiche|rame|crash|tourne|supporte|gere|permet|prend|dit|donne|demande|bloque|me|se)\b", t); lies = lambda a, b: re.search(rf"\b{re.escape(a)} ?(?:\+|et|&|,|ou) ?{re.escape(b)}\b|\b{re.escape(b)} ?(?:\+|et|&|,|ou) ?{re.escape(a)}\b", t)
    N = {cle(x) for x in re.findall(r"\b[Ll][ae] ([A-ZÀ-Ý][\w.-]*[a-zà-ÿ][\w-]*)", s)}; N = {k for k in N if k not in APPAREIL and re.search(rf"\b{re.escape(k)}\b", t) and not re.search(rf"\b(?:{_DET} |[ld]'){re.escape(k)}\b", t)}
    sur = {k for k in N if k in _produits() and sujet(k)}; sur |= {k for k in N for x in sur if k != x and lies(k, x)}
    return re.sub(r"\b([Ll])[ae] ([A-ZÀ-Ý][\w.-]*[a-zà-ÿ][\w-]*)(?! (?:[a-zà-ÿ]+ )?(?:(?:de|du|des)\b|d['’]))", lambda m: m[2] if cle(m[2]) in sur else m[0], s) if sur else s
def _en_francais(t, i):
    """Le message parle-t-il français juste avant i ? « my budget is 3 grand max » : trois mille ; « je peux 350 grand maximum » : 350 au plus, meme au milieu d'un message en anglais."""
    from analyse import langue, melange, FR, EN; from nombres import en_chiffres; M = re.findall(r"[a-z']+", t); L = re.findall(r"[a-z']+", t[:i])[-6:]
    f, e = sum(m in FR or re.fullmatch(r"cents?|mille|deux|trois|quatre|cinq|sept|huit|neuf|vingts?|\w+ante|dix|douze|quinze|allez|euros?", m) is not None for m in L), sum(m in EN for m in L)
    if melange(M) and (n := re.search(r"(\d+) ?$", x := cle(en_chiffres(t[:i])))) and any(0 < int(k) and n[1] != k and 1/3 <= int(k)/int(n[1]) <= 3 for k in re.findall(r"(?<![\d.,])\d{2,6}(?![\d.,])", x[:n.start()])) and int(n[1]): return True      # « 400 francs, that's over my budget I can do 350 grand maximum » : les deux langues melees, et un autre montant du meme ordre
    return f > e if f or e else langue(M) == "fr" and sum(m in FR for m in M) > sum(m in EN for m in M)
def fidele(s, texte):
    """Les mots justes de la personne, abimes par une IA trop polie ou qui traduit mot a mot."""
    t = cle(texte)
    if re.search(r"\d ?grands?\b", s) and (g := re.search(r"\bgrand (?:max\w*|mini\w*)", t)) and _en_francais(t, g.start()) and not re.search(r"\d ?(?:k\b|grands?\b(?! m(?:ax|ini)))", t): s = re.sub(r"(\d) ?grands?\b", r"\1", s)      # « 350 grand maximum » (350 au plus) devenu « 350 grand », trois cent cinquante mille
    if re.search(r"\b(?:ham)?burger menus?\b", t): s = re.sub(r"\b([Mm]enus?) (?:de |à |du |en )((?:ham)?burger)s?\b", r"\1 \2", s)      # le bouton a trois barres d'un site
    return nus(RECHERCHE.sub(lambda m: _simple(m, t), s), texte)
def dernier_mot(s, texte):
    """« election du tresorier, ah non du secretaire » recopie « election du tresorier » : l'IA a garde le mot abandonne, et le nouveau n'est nulle part. Le code le remet, s'il n'y a qu'un endroit possible."""
    from analyse import finales; k = cle(s)
    if len(k) != len(s): return s
    for v, n in finales(texte):
        a, b = cle(v).strip(), cle(n).strip(); x, y = (re.fullmatch(r"((?:du|de la|des|au|aux|a la|of the|to the|with the|avec le|avec la|chez le|chez la) |de l'|a l')([a-z-]{3,})", z) for z in (a, b))
        if not x or not y or len(re.findall(rf"(?<![\w-]){re.escape(y[2][:-1])}", k)): continue
        L = [m for m in re.finditer(rf"(?<![\w'-]){re.escape(a)}(?![\w-])", k)]
        if len(L) == 1 and not re.search(r"\b(?:pas|non|not|ni|sans|sauf|plutot que|au lieu|instead|except|rather than) (?:\w+ )?$", k[:L[0].start()]): s = s[:L[0].start()]+n.strip()+s[L[0].end():]; k = cle(s)
    return s
def trancher(s, texte):
    """L'IA a recopie une hesitation (« Lisbonne, mais attends, Porto ») : le code tranche a sa place, s'il y arrive proprement."""
    s = personne(dernier_mot(s, texte), texte); s = "".join(x if i % 2 else adresse(fidele(x, texte), texte) for i, x in enumerate(PROTEGE.split(s)))
    if not hesitations(s, texte): return s
    from analyse import reviser; r = reviser(s); return r if len(r.split()) >= .5*len(s.split()) and not hesitations(r, texte) else s
JURON = re.compile(r"\s*,?\s*\b(?P<j>putain|bordel(?: de merde)?|merde|bon sang|purée|damn it|goddamn it|for fuck's sake|for god's sake|dammit)\b(?=\s*(?:[.!?,]|$))", re.I)
NOM = re.compile(r"\b(?:une?|le|la|les|des?|du|ce|cette|ma|ta|sa|mon|ton|son|notre|quelle?|(?:une?|le|la|les|des?|du|ce|cette|mon|ma|ton|ta|quel|quelle|en) (?:vraie?|véritable|gros(?:se)?|sacrée?|beau|belle|petite?|grande?|énorme|immense|bon|bonne|foutue?|sale|pure?|plein|telle?)|en|avec|sans|par|et|ou|mots?|dire|dis|dit|the|a|words?|say|says|said|and|or)$", re.I)
def _juron(m):
    """« une purée », « dans la merde », « le mot putain » : un nom, pas un juron. Et la purée n'en est un qu'en tête de phrase."""
    a = m.string[:m.start()]; return m[0] if re.search(r":\s*$", a) or NOM.search(a) and "," not in m[0] or m["j"].lower() == "purée" and not re.search(r"(?:^|[.!?])\s*$", a) else ""
def jurons(s):
    r = JURON.sub(_juron, re.sub(r",\s*(?:putain|bordel|merde|bon sang|purée|damn it|dammit),(?= (?:est|a|sont|ont|n[e'’]|et|ou|va|vont|peut|doit|faut|is|are|was|has|and|or|can|must)\b)", "", s, flags=re.I)); r = re.sub(r"([.!?]) *[.!?,](?=\s|$)", r"\1", r) if r != s else r      # « Quand même ? Merde ! » ne laisse pas deux points de suite
    return re.sub(r"^[\s,.!…]+", "", r) if r != s and len(r.split()) > 2 else s
LETTRES = {"fr": "zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf vingt".split(), "en": "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()}
def chiffres(s, texte, lang):
    """« on est 11 » reste « 11 » : un chiffre ecrit en chiffres ne devient pas des lettres. Et aucune monnaie que la personne n'a pas dite."""
    a = set(re.findall(r"(?<![\d.,])\d+(?![\d.,]\d)", texte)); b = set(re.findall(r"\d+", s))
    for n in a-b:
        if 3 < int(n) <= 20: s = re.sub(r"(?<![\w-])"+LETTRES[lang][int(n)]+(r"(?= (?:mille|cents?|(?!(?:mais|sans|dans|dès|puis|depuis|vers|sous|plus|moins|très|pas|alors|à|mes|tes|ses|les|des|ces|nos|vos)\b)\w+[sx])\b)" if lang == "fr" and n == "9" else r"(?![\w-])"), n, s, count=1, flags=re.I)
    if not __import__("trier").monnaie_dite(texte) and not re.search(r"[€$£¥]|\beur|franc|\d ?(?:e|fr|k)\b|chf|dollar|buck|usd|gbp|hkd|rmb|yuan|yen|balle|boules|pound|quid|livres|\bcent", cle(texte)): s = re.sub(r"(\d) ?(?:€|euros?|francs?|CHF|dollars?|\$)(?![\w-])", r"\1", s)
    return s
_N = r"(?<![\w.,:])(?P<n>\d+|une?|one|"+"|".join(m for L in LETTRES.values() for m in L[2:])+r")"; _AJOUT = re.compile(_N+r" (?P<u>[a-z]{3,}) (?P<d>de |d'|of )(?P<x>(?:l[ae]s? |the )?[a-z]{3,})")
_ELLIPSE = re.compile(_N+r" (?P<u>[a-z]{3,}) (?:de |d'|of )[^.;:!?\n\d]{2,40}?(?:,| et| and| puis| plus| ou| or)+ (?P<n2>\d+|[a-z-]{2,}) (?P<d>de |d'|of )(?P<x>(?:l[ae]s? |the )?[a-z]{3,})")
def _nb(n): return next((str(L.index(n)) for L in LETTRES.values() if n in L), "1" if n in ("une", "one") else n)
@lie
def ellipses(s, texte):
    """« 6 caisses de pommes et 4 de poires » : les 4 sont des caisses. L'IA ecrivait « 4 sacs de poires »."""
    t, k = cle(texte), cle(s)
    if len(t) != len(texte) or len(k) != len(s): return s
    E = {(_nb(m["n2"]), m["x"]): (_nb(m["n"]), texte[m.start("u"):m.end("u")]) for i in range(len(t)) if (t[i].isalnum() and (not i or not t[i-1].isalnum())) and (m := _ELLIPSE.match(t, i))}
    for m in reversed(list(_AJOUT.finditer(k)) if E else []):
        if not (e := E.get((_nb(m["n"]), m["x"]))) or m["u"].rstrip("sx") == cle(e[1]).rstrip("sx") or re.search(r"\b"+re.escape(m["u"].rstrip("sx")), t): continue
        n, u = e; un, deux = _nb(m["n"]) == "1", n == "1"
        if un and not deux: u = re.sub(r"(?<=[xs])es$|s$", "", u) if m["d"] == "of " else re.sub(r"s$", "", u)
        elif deux and not un and u[-1] not in "sx": u += "s"
        s = s[:m.start("u")]+u+s[m.end("u"):]
    return s
PROTEGE = re.compile(r"(«[^»]*»|“[^”]*”|\"[^\"]*\"|https?://\S+|```.*?```|`[^`]*`)", re.S)
# « i » : la personne, sauf quand c'est une variable (« i = 0 », « the letter i », « loop with i from 0 »)
MOI = re.compile(r"(?i:(?<!variable )(?<!letter )(?<!index )(?<!counter )(?<!set )(?<!let )(?<!int )(?<!part )(?<!with )(?<!for )(?<!the )(?<!each )(?<!unit )(?<!print )(?<!return ))(?<![\w.+=<>*/-])i(?=[ '’?!]|$)(?! ?(?:[=<>+*/]|(?:is|from|goes|and j|by|of|in|to|as|at|equals|starts)\b))")
def soigner(s, lang):
    if lang == "fr": s = re.sub(r"(-(?:le|la|les|moi)\b(?:(?!\b(?:ils?|elles?|on|qui|ça|cela|ce|c'est|tout|comment|pourquoi|quand|où|si|que|dont|pendant|car)\b|\bqu['’]|, )[^.!?;:A-ZÀ-Ý]){0,50} et )(rend|met|fai[t]|prend)(?= (?:le|la|les|l['’]|un|une)\b)", lambda k: k[1]+{"rend": "rends", "met": "mets", "fait": "fais", "prend": "prends"}[k[2]], s)      # « mets-le en vert et rend le bouton » : un ordre prend un s
    f = (lambda x: typo_fr(usages(repetes(politesse(ordres(accords(grammaire(re.sub(r"\b([Jj])'ai m'(?=[a-zà-ÿ]{4,})", r"\1e me suis ", jurons(x))))))))) ) if lang == "fr" else (lambda x: anglais(repetes(politesse(MOI.sub("I", jurons(x)), "en"))))
    if lang == "fr": s = guillemets(s)
    L = PROTEGE.split(s); s = typo(f("".join(f"\x01{i}\x02" if i % 2 else x for i, x in enumerate(L))))      # citations, codes et adresses sortent du texte pendant tout le soin, majuscules comprises
    return re.sub("\x01(\\d+)\x02", lambda k: L[int(k[1])], s)
TICS = {"fr": re.compile(r"\b(?:genre|truc de ouf|du coup|(?<![^.!?,;] )en gros(?=,)|grave|jsp|chelou|ouf|relou|wesh|teuf|meuf|keuf|kiffe\w*|seum|daron\w*|balec|askip|tkt|osef)\b"), "en": re.compile(r"\b(?:gonna|wanna|gotta|kinda|lemme|ur|u(?!\.\w)|pls|bro|dude|lol|idk|tbh|ngl|lowkey|sus|yeet|cuz|cause)\b")}
# les mots de TICS dans leur sens de tous les jours : « ce genre de film », « du coup de feu », « acheter en gros », « a U-turn »
_NORMAL = re.compile(r"\b(?:(?:ce|le|un|du|au|mon|ton|son|notre|votre|leur|quel|meme|tout|autre|aucun|chaque|mauvais|bon|premier|seul|beau|nouveau|deux|trois|leurs|ces|les|des) )genre\b|\b(?:du )?(?=du )du coup (?:de|d'|du|franc|droit|gauche|suivant|dur|monte)|\b(?:achet\w*|vend\w*|vente|commerce|prix|achat|marchand) en gros\b|\b(?:du|le) coup\b(?= (?:de|d'|franc))|\bu[- ](?:turns?|shaped?|boats?|bend|haul|value)\b|\bletter u\b|(?:^|[.!?] )ouf(?= ?[,!.])|\b(?:un|gros|grand) ouf\b")
_A_LIRE = re.compile(r"\b(?:verifi\w*|corrig\w*|traduis\w*|traduire|relis|relire|lis|analys\w*|expliqu\w*|reformul\w*|check|proofread|translate|correct|review|rephrase|explain|phrases?|sentences?|citations?|quotes?|expressions?|proverbes?|proverb|textes?|text|mots?|words?|ecrit|dit|says?)\b[^:\n]{0,60}: *(?P<c>.+)", re.S)
def cite(x, texte):
    """La personne montre-t-elle ce mot, au lieu de le dire ? « verifie ma phrase : ... », « what does lowkey mean », « le mot relou », ou entre guillemets."""
    import parler; k = cle(texte); a = _A_LIRE.search(k); G = [m.span() for m in re.finditer(r"«[^»]*»|\"[^\"]*\"|“[^”]*”", texte)] if len(k) == len(texte) else []
    L = [m.span() for m in re.finditer(r"(?<![\w'])"+re.escape(cle(x).strip())+r"(?![\w'])", k)]
    return bool(L) and all(a and i >= a.start("c") or any(g <= i < h for g, h in G) or parler.cite(k, i, j) or re.match(r"[ ,]*(?:is|est) (?:an?|une?) (?:[a-z]+ )?(?:idiom|expression|word|phrase|mot|slang)", k[j:]) for i, j in L)
def defauts(sortie, texte, lang):
    """Ce qui rend un texte indigne : hesitation encore visible, argot recopie, faute nette. Hors citation."""
    P = []; s = re.sub(r"«[^»]*»|\"[^\"]*\"", " ", cle(sortie))
    if h := [x for x in hesitations(sortie, texte) if not cite(x, texte)]: P.append("hésitation gardée : "+h[0])
    N = [m.span() for m in _NORMAL.finditer(s)]; m = next((m for m in TICS[lang].finditer(s) if not (m[0] in ("cause", "grave") or m[0] == "genre" and not re.match(r" (?:\d|un|une|des|de |le |la )", s[m.end():]) or any(a <= m.start() < b for a, b in N) or cite(m[0], texte))), None)      # « à cause de » ne cache plus l'argot qui suit
    if m: P.append("argot recopié : "+m[0])
    if lang == "fr" and re.search(r"(?:^|[,.!?] )frere[,.!?]", s): P.append("argot recopié : frere")
    if lang == "fr" and (x := inverses(sortie, texte)): P.append("tu et je inversés : "+x[0])
    if re.search(r"\b(?:the )?chat (?:me dit|vous|dit|says|said|wants|told)\b", s): P.append("aparté gardé : chat")
    return P
if __name__ == "__main__":
    for a, b in (("Je lui demander si je peux venir à 15h", "Je lui demande si je peux venir à 15 h"), ("Il fait 7km en 30min, c'est quoi ?", "Il fait 7 km en 30 min, c'est quoi ?"), ("Je veux le faire. il faut que il parte!", "Je veux le faire. Il faut qu'il parte !"), ("Tu me envoyer 3 photos", "Tu me envoies 3 photos"), ("Dis « il faut que il 15h »", "Dis « il faut que il 15h »"), ("On va le dîner", "On va le dîner"), ("Peux-tu me dire quel outil dois-je utiliser ?", "Peux-tu me dire quel outil dois-je utiliser ?"), ("Je suis là pour le plaisir", "Je suis là pour le plaisir"), ("Voir https://a.fr/x?b", "Voir https://a.fr/x?b")):
        r = soigner(a, "fr"); print("ok  " if b in (None, r) else "RATE", r)
