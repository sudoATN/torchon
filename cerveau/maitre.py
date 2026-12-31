"""Carre et Masterclass, refaits le 26/12 apres trois epreuves a l'aveugle (banc/).
Ce qui aide une IA : ce que la personne n'a pas ecrit (les questions), pas un cours de metier. Donc : la demande bien ecrite, ses reponses, puis une carte de metier courte.
Jamais dans le prompt : une question sans reponse, un trou « [A COMPLETER] », une demande de commentaires ou de relecture."""
import re
from pathlib import Path
from analyse import cle, preparer
from metier import _GENS
S = Path(__file__).resolve().parent.parent/"savoir"; _C = {}
def cartes(lang):
    if lang not in _C:
        L = []
        for l in ((S/"en" if lang == "en" else S)/"cartes.txt").read_text(encoding="utf8").splitlines():
            if l.startswith("@"): n, s, r = [x.strip() for x in l[1:].split("|", 2)]; L.append({"nom": n, "sujets": s.split(), "oui": re.compile(r"\b(?:"+r+")") if r else None, "c": "", "m": []})
            elif l.startswith("c:"): L[-1]["c"] = l[2:].strip()
            elif l.startswith("m:"): L[-1]["m"].append(l[2:].strip())
        _C[lang] = L
    return _C[lang]
PAR_INTENTION = {"reparer": "bug", "retouche": "retouche", "repondre": "avis", "depannage": "panne"}
OBJET = re.compile(r"\b(?:site|page|appli\w*|app|jeu|game|website|script|code|logo|affiche|poster|video|plugin|bot|excel|tableur)\b")
NETS = [("post", r"\bpost (?:insta\w*|linkedin|facebook|fb|tiktok|twitter)\b|\b(?:ecri\w+|write|redige\w*)(?: moi)? (?:un|a|me a) post\b"),      # des mots qui ne trompent pas, avant de demander le sujet
        ("lettre", r"\blettre de motiv\w*|\bcover letter\b"), ("discours", r"\b(?:discours|speech|eulogy|eloge funebre)\b"),
        ("reviser", r"\b(?:oral|controle(?! (?:technique|parental|d'acces|qualite))|examen?|interro|revisions?|reviser|bac|brevet|exam|midterm|quiz)\b.{0,40}\b(?:demain|lundi|mardi|mercredi|jeudi|vendredi|samedi|dans|cours|sur|de|tomorrow|on|monday|friday)\b|\b(?:reviser|revision|explique|explain)\b"),
        ("sport", r"\b(?:muscu\w*|halteres?|dumbbells?|marathon|semi-marathon|workout|abdos|pompes|squats?|courir (?:un |mon |10|5))\b"),
        ("voyage", r"\b(?:\d+|un|deux|trois|quatre|cinq|three|four|five) (?:jours?|semaines?|nuits?|days?|weeks?|nights?) (?:a|au|en|in|dans les?) (?!la maison|l'avance|advance|a row)[a-z]{4,}|\b(?:itineraire|roadtrip|road trip|city trip)\b"),
        ("message", r"\b(?:ecri\w+|write|repond\w*|reply|text)\b.{0,14}\b(?:a|to) (?:mon|ma|mes|un|une|my|a) |^\W*(?:(?:how (?:do|can|should) i|help me|can you|please|aide moi a|je (?:veux|dois)|il faut que je) )?(?:relance\w*|remercie\w*|previens|prevenir|avertis|avertir|tell|remind) (?:mon|ma|mes|my) (?:[a-z-]+ )?"+_GENS+r"\b|\blet my (?:[a-z-]+ )?"+_GENS+r" know\b|\bgenre sms\b|\b(?:un|a) (?:sms|texto|text message)\b")]
NETS = [(n, re.compile(r)) for n, r in NETS]
AVIS = re.compile(r"\bj'?\s?hesite\b|\btu ferais quoi\b|\bque ferais.tu\b|\b(?:should i|would you)\b|\best.ce que je (?:dois|devrais)\b")
def carte(texte, lang="fr", choix=None):
    """La carte qui convient, ou rien. Dans le doute : rien, car un conseil a cote abime la reponse."""
    if choix and choix[0] == "carte": return next((x for x in cartes(lang) if x["nom"] == choix[1]), None)      # l'aiguilleur a deja choisi (26/12) ; le reste ne sert que sans IA
    import savoir as V
    from aiguiller import net
    if not choix and (k := net(texte)): return next((x for x in cartes(lang) if x["nom"] == k), None)      # la demande nomme elle-meme l'objet du metier : meme carte avec et sans IA
    t = V.sens(cle(preparer(texte, lang))); i, n = choix or (V.intention(t, lang), V.metier(t, lang)); L = cartes(lang); P = {x["nom"]: x for x in L}
    if i in ("piloter", "fourni") or n in ("piloter", "fourni"): return None
    oui = lambda x: any(not V.refuse(t, m.start()) for m in x["oui"].finditer(t))
    if i in ("reparer", "retouche", "depannage"): return P[PAR_INTENTION[i]]
    if not OBJET.search(t):
        for x, r in NETS:
            if (m := r.search(t)) and not V.refuse(t, m.start()): return P["prevenir" if x == "message" and oui(P["prevenir"]) else x]
        for x in ("annonce", "tarif", "droits", "affaires", "habitude", "musique", "bricolage"):                # des sujets que le code et l'IA rangent mal : le mot net decide
            if oui(P[x]) and not (x in ("droits", "bricolage", "musique") and i == "message"): return P[x]
        if AVIS.search(t): return P["avis"]
    if len(t.split()) < 40 and oui(P["nom"]) and not re.search(r"\b(?:site|page|jeu|app\w*|logo|affiche|website|game)\b", t): return P["nom"]      # « trouve un nom pour mon jeu » garde la carte du nom
    if re.search(r"\b(?:trouve|cherche|idees? de|find|give me)\b.{0,25}\b(?:noms?|names?)\b", t): return P["nom"]
    if i == "repondre" or n == "repondre":
        return P["commerce"] if oui(P["commerce"]) and re.search(r"\b(?:remplir|attirer|vendre plus|trouver|comment|plus de clients)\b", t) else P["avis"] if re.search(r"\?|\b(?:hesite|choisir|ou bien|mieux|vaut|ferais|penses|conseil\w*|avis|should|better|would you|which|worth)\b", t) else None
    for x in L:
        if x["oui"] and x["nom"] != "nom" and n in x["sujets"] and oui(x): return x
    return next((x for x in L if not x["oui"] and n in x["sujets"]), None)
def interroger(texte, lang, choix):
    """Poser des questions n'a de sens que pour un travail a faire ou un avis a donner, pas pour une retouche, un ordre ou une question simple."""
    if choix and choix == ("carte", "doute") and len(texte.split()) > 25: return False                   # plusieurs retouches precises d'un coup : demander « le nom de la musique » n'aide personne (26/12)
    if choix and choix[0] == "carte": return choix[1] not in ("rien", "retouche")                        # « doute » (deux sujets, message vague) : pas de conseil, mais des questions
    if choix and choix[0] in ("piloter", "fourni", "retouche"): return False
    return bool(choix and choix[0] == "creer") or carte(texte, lang, choix) is not None
def questions(m, texte, ecrit, lang, choix=None):
    import questionner as q, metier
    e = ecrit if len(ecrit) < 3600 else ecrit[:2600]+" [...] "+ecrit[-900:]                # tres long : le debut et la fin suffisent pour voir ce qui manque
    return metier.meler(q.questionner(m, e, lang), texte, ecrit, choix[1] if choix and choix[0] == "carte" else "", lang)
def questions2(m, texte, ecrit, lang, choix=None):
    """26/12 : l'IA choisit elle-meme parmi les questions du metier, en lisant le message ; le code ecarte ce qui reste repondu, creux ou mal ecrit. Trois au plus."""
    import questionner as q, metier
    e = ecrit if len(ecrit) < 3600 else ecrit[:2600]+" [...] "+ecrit[-900:]; c = choix[1] if choix and choix[0] == "carte" else ""
    T = texte+" . "+ecrit; B = {}; M = {y: (x[1], B.setdefault(y, x[2]))[0] for x in metier.mots(lang).get(c, {}).get("questions", []) if (y := q.sauver(x[0], T, lang))}; K = sorted((x for x in M if not metier.repondu(x, T)), key=lambda x: B[x] == "but"); L = []
    seul = lang == "fr" and not metier._NOUS.search(cle(T)); S, devant = metier.secours(c, T, lang); IA = q.questionner2(m, e, K, lang, S, S if devant else None)
    for a, b, x in IA:
        if seul and metier._VOUS.search(cle(a)) and not re.search(r"\bcombien\b|\bvous vous\b|\bentre vous\b", cle(a)) and q.creuse(a := q.au_singulier(a), T, lang): continue
        if (y := metier.alleger(a, M.get(a, b), T, x)):                                         # une question double dont une moitie est deja dite perd cette moitie
            L.append((*y, x if y[0] == a else q.exemple(y[0], x, lang)))
    E = {x[0]: x[2] for x in L}; R = metier.meler([x[:2] for x in L], texte, ecrit, "", lang, 3)
    if IA and not R and S: R = [S[:2]]; E = {S[0]: S[2]}                                     # elle cherchait un fait, mais le message le donnait deja : la question qui sert toujours
    return [(a, b, E.get(a, "")) for a, b in R]
# tournoi a l'aveugle du 27/12 (banc/tournoi/verdict.md) : sur un plan, une recette, une panne, un conseil de metier fait gonfler la reponse et la rend moins bonne ; la demande bien ecrite et les reponses de la personne suffisent
SANS = set("cuisine fete sport reviser panne habitude voyage bricolage jardin animal budget".split())
_ECRIRE = re.compile(r"\b(?:ecri[st]\w*|redige\w*|prepare|fais|faire|write|draft|make|compose|reponds?|reply|lettre|mail|e-?mail|message|mot|note|text|annonce|post|ad|caption|legende)\b")
_PAS_SEUL = re.compile(r"\b(?:versions?|propositions?|idees?|ideas?|options?|conseils?|tips|advice|explique\w*|explain|pourquoi|why|comment|how|corrige\w*|traduis\w*|translate|seulement|only|just the|sans (?:commentaire|explication|l'expliquer)|entretien|interview)\b")
def seul_texte(nom, ecrit, M, lang):
    """Un texte a remettre : la reponse doit etre ce texte et rien d'autre. Tournoi du 27/12 : les commentaires autour ont coute des points sur quatre messages."""
    t = cle(ecrit); a = {"message": 0, "prevenir": 0, "lettre": 0, "annonce": 1, "post": 1}.get(nom)
    if a is None or not _ECRIRE.search(t) or _PAS_SEUL.search(t) or re.search(r"sans l'expliquer|without explaining", cle(" ".join(M))): return ""
    return (("Give only the text, ready to send.", "Give only the text, ready to post.") if lang == "en" else ("Donne seulement le texte, prêt à envoyer.", "Donne seulement le texte, prêt à publier."))[a]
def niveau(ecrit, n, texte, lang, choix, Q, court=False, avis=None):
    """Ce qui est garde pour chaque niveau : le texte, la carte, et les questions avec leur debut de phrase."""
    import metier
    k = carte(texte, lang, choix) if n != "propre" else None; t = cle(ecrit); k = None if k and k["nom"] in SANS else k; nom = k["nom"] if k else ""; garde = lambda p: " ".join(y for y in re.split(r"(?<=[.!?]) ", p) if cle(y).strip(" .") not in t)
    if k and avis is None:                                                                # sans l'IA pour choisir : au moins, rien qui ne serve que dans un autre cas
        from conseiller import tamiser; T = tamiser(ecrit, [k["c"], *k["m"]]); k = {**k, "c": T[0] if T else "", "m": [" ".join(T[1:7])]}
    M = [] if not k else [k["c"]] if n == "carre" or court else [k["c"]+" "+k["m"][0], *k["m"][1:]]
    M = [x for x in map(garde, M) if x]
    if avis is not None and k and n != "propre":                                          # le directeur a lu CE message : ses phrases d'abord, puis les seuls conseils qu'il a gardes
        G, P = avis; L = [] if n == "carre" and P else G[:1] if n == "carre" or court else G
        M = [x for x in ((garde(P) if P else ""), garde(" ".join(L))) if x]
    if nom and not court:                                                                 # les mots de la personne deviennent ceux du metier ; Masterclass ajoute les notions cles
        d = metier.phrase(metier.dires(texte, nom, lang, 1 if n == "carre" else 3, ecrit), lang, nom)
        M = ([d] if d else [])+M
    if n != "propre" and not court and nom and (x := seul_texte(nom, ecrit, M, lang)): M = [*M[:-1], M[-1]+" "+x] if M else [x]
    q = [] if n == "propre" else list(Q)
    if q: from questionner import LIBRE; q = [*q, (LIBRE[lang], "")]
    return {"texte": "\n\n".join([ecrit]+M), "ecrit": ecrit, "carte": M, "questions": [x[0] for x in q], "amorces": [x[1] for x in q], "exemples": [x[2] if len(x) > 2 else "" for x in q]}
def remplir(n, reponses):
    """Le texte d'un niveau avec les reponses. Sans IA. Une question sans reponse ne laisse aucune trace."""
    from questionner import placer
    dit = [x for q, p in zip(n["questions"], n["amorces"]) if reponses.get(q, "").strip() and (x := placer(q, p, reponses[q]))]
    phrases = [x for x in dit if "\n" not in x]                                             # du code colle garde ses lignes, a part, apres les phrases
    suite = "".join(x+(" " if re.search(r"[.!?…][\s»\"”)]*$", x) else "\n") for x in phrases).rstrip()      # une reponse qui finit par un lien n'a pas de point : la suivante passe a la ligne
    return "\n\n".join([n["ecrit"]]+([suite] if phrases else [])+[x for x in dit if "\n" in x]+n["carte"])
