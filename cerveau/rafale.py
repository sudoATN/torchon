"""Les rafales de termes (« ray tracing path tracing SSR normal maps... ») et les demandes redites, sans aucune IA.
plier() met la rafale de cote et laisse un repere court ; deplier() la remet en phrases. L'IA n'a plus a lire ni a recopier 100 mots de jargon, donc n'en perd plus."""
import re, sqlite3, threading
from pathlib import Path
DICO = Path(__file__).resolve().parent.parent/"dictionnaire"; SAVOIR = DICO.parent/"savoir"/"parler"
from revision import cle

MINI = 18                                                                                    # mots pleins d'affilee, sans verbe ni pronom : en dessous, c'est une enumeration normale et l'IA s'en sort tres bien
MOT = re.compile(r"\d+(?:[.,:/]\d+)*(?:[a-zA-Z%°€$]+\b|%|€|\$)?|[^\W\d_][\w&+#/]*(?:-[\w&+#]+)*(?:'(?=\w))?|\[ ?_+ ?\]")
COLLE = set("de du des d' a au aux en of for with sans pour par sur dans avec entre sous per to from in on by without".split())   # relient deux mots d'un meme terme
ARTICLE = set("le la les l' un une the an".split())
ET = set("and et ou or plus".split())
DUR = set("""ah oh i you he she it we they me him us them my your his her its our their this that these those what when where who whom which why how if because so but not no nor only until while than then as also just even never always cannot unless except maybe perhaps instead otherwise however anyway still already ever shouldn wouldn couldn wasn aren weren hasn haven hadn won
am is are was were be been being do does did have has had will would can could should shall may must might want need wanna gonna gotta let lets make makes made get gets got go goes going give gives send put see know think say tell told said says asked wants wanted needs needed likes loves hates
add fix remove move build create use write delete replace keep avoid increase decrease help please don't doesn't dont can't cant won't isn't i'm it's i'll i'd you're that's there here now okay ok yeah yo bro everything everyone nobody somebody nothing something like really very all every each both don doesn isn ain
je tu il elle on nous vous ils elles j' t' m' s' n' c' qu' me te se moi toi lui leur leurs mon ma mes ton ta tes son sa ses notre nos votre vos ce cet cette ces ca cela que qui quoi dont ou quand comment pourquoi si parce mais donc car ni ne pas jamais rien aucun aucune tout tous toute toutes chaque comme alors puis aussi toujours sauf sinon plutot pourtant ensuite deja encore dedans dehors dessus dessous y
suis es est sommes etes sont etait etaient sera serait soit ai as avons avez ont avait aura aurait fais fait faites faire faut faudrait veux veut voulez vouloir peux peut pouvez pouvoir dois doit devez va vas vont aller mets met mettez mettre ajoute ajoutez change changez enleve enlevez garde gardez envoie prends prend montre regarde donne dis dit sais sait vois voir evite utilise corrige surtout truc trucs genre vraiment tres trop merci stp svp bonjour salut voici voila ouais non oui""".split())-{"ou", "plus"}
VERBE = set("is are was were will would can could should must might has have had does do est sont etait sera serait doit doivent peut peuvent va vont a ont avait aura faut".split())                      # apres eux, ce qui precede etait leur sujet, pas un terme
SUFFIXE = re.compile(r"(?:ing|ion|ions|ment|ments|ness|ity|age|ance|ence|ure|ures|ism|ship|er|or|ers|ors|[^su]s)$")
TETES = set("cycle workflow pipeline engine speed grade shader pass sound track mode system form table chat page screen button menu map light color style effect level shot cut roll track scene frame set list card box bar icon view layer texture budget kit".split())     # noms qui ferment souvent un terme anglais, tous metiers confondus
OUVRE = set("mode plan style format page bouton menu effet carte option version chat photo film piano guitare train vol salle espace zone".split())                                             # noms francais suivis d'un autre nom sans « de » : mode nuit, plan sequence, carte memoire
NOMBRE = set("two three four five six seven eight nine ten twelve twenty deux trois quatre cinq sept huit neuf dix douze quinze vingt".split())
JOURS = set("monday tuesday wednesday thursday friday saturday sunday tomorrow tonight lundi mardi mercredi jeudi vendredi samedi dimanche demain".split())
DEVANCE = set("beau bel belle bon bonne gros grosse grand grande petit petite vieux vieil vieille nouveau nouvel nouvelle joli jolie premier premiere dernier derniere double triple".split())      # ces adjectifs annoncent le nom, ils ne ferment jamais un terme
TEINTE = set("cafe citron miel creme olive cerise chocolat noisette prune moutarde saumon caramel abricot framboise beurre poivre brique paille sable ivoire".split())      # des aliments et des matieres que le dictionnaire donne aussi comme couleurs
NOMS_E = set("musee cafe the karaoke marche cine entree soiree idee duree journee armee epee poupee fusee annee puree cle ble bebe pate sante beaute epoque canape".split())        # noms en « é », que les dictionnaires sans accents confondent avec des participes
UNITE = set("g kg mg l ml cl cm mm m km h min go mo".split())
BORNE = set("maximum minimum max mini under over below above budget environ moins plus less more least most about around".split())          # un plafond et son chiffre ne se separent jamais : « maximum 10 minutes »
OTE = set("no not non never without don't dont doesn't pas jamais sans ni aucun aucune remove delete avoid hide skip drop stop exclude ban forget except enleve enlevez supprime supprimez retire retirez evite evitez cache cachez vire virez oublie oubliez sauf interdit".split())      # suivis du repere, ils interdiraient toute la liste

_F = threading.local(); _N = {}; _E = {}; _A = {}; _X = {}                                                     # une connexion par fil, et une seule question pour toute la rafale : mot par mot, 12 s ; ainsi, moins d'une seconde
def bases():
    if not hasattr(_F, "b"): _F.b = [(l, sqlite3.connect((DICO/(l+'.db')).as_uri()+"?mode=ro", uri=True)) for l in ("fr", "en") if (DICO/(l+".db")).exists()]
    return _F.b
def charger(mots, suites=()):
    if len(_N) > 20000: _N.clear()
    if len(_E) > 50000: _E.clear()
    for Q, C, q in ((sorted(set(mots)-_N.keys()), _N, "select distinct cle,nature,lemme,mot from m where cle in (%s)"), (sorted(set(suites)-_E.keys()), _E, "select distinct cle from m where cle in (%s)")):
        for x in Q: C[x] = set() if C is _N else False
        for l, b in bases():
            for i in range(0, len(Q), 400):
                z = Q[i:i+400]
                for y in b.execute(q % ",".join("?"*len(z)), z):
                    if C is _N:
                        C[y[0]].add((l, str(y[1])[:4], bool(y[2])))
                        if l == "fr" and y[1] in ("adj", "noun"): (_A if y[1] == "adj" else _X).setdefault(y[0], set()).add(str(y[3]).lower())
                    else: C[y[0]] = True
def natures(k):
    if k not in _N: charger([k, racine(k)])
    return _N[k] or _N.get(racine(k), set())
def adjectif(m, k, accents):
    """« sucre », « lait beurre », « mines » ne sont pas « sucré », « beurré », « minés » : dans un message ecrit avec ses accents, l'adjectif doit porter les siens."""
    return k not in TEINTE and any(l == "fr" and x == "adj" for l, x, _ in natures(k)) and ((m := m.lower().replace("’", "'")) in _A.get(k, ()) or not accents and m not in _X.get(k, ()))      # sans aucun accent dans le message, « sucre » existe tel quel comme nom : il ne devient pas « sucré »
def entree(x):
    """Cette suite de mots est une entree d'un dictionnaire (« ray tracing », « creme fraiche »)."""
    t = x.replace(" ", "-")
    if x not in _E or t not in _E: charger((), [x, t])
    return _E[x] or _E[t] or x in savoir_()
_S = []
def savoir_():
    """Les noms de metier que Torchon connait deja (savoir/parler) : « parallax occlusion mapping » et « normal map » ne sont dans aucun dictionnaire. Lus a la premiere rafale seulement."""
    if not _S:
        N = set()
        for f, c in (("noms_creation.tsv", 0), ("noms_code.tsv", 0), ("domaines.tsv", 1)):
            try: L = (SAVOIR/f).read_text(encoding="utf8").splitlines()
            except OSError: continue
            for l in L:
                x = l.split("\t")
                if len(x) > c: N |= {k_(y) for y in (x[c].split("|") if c else x[:1])}
        _S.append(N | {" ".join([*x.split()[:-1], racine(x.split()[-1])]) for x in N if " " in x})
    return _S[0]
def k_(x): return "thé" if x.strip().lower() in ("thé", "thés") else cle(x).strip()             # sans son accent il se lirait « the », un article, et tomberait en fin de liste
def sigle(x): return bool(re.fullmatch(r"[A-Z][A-Z0-9]{1,6}s?", x))
def dur(x):
    """Un mot de phrase : pronom, verbe, negation. Un verbe ou un mot-outil seul dans les dictionnaires compte aussi (« temporarily denoising » reste un terme), sauf « corrected », « tracing », « glacé », qui decrivent."""
    k = re.sub(r"(?<=\w)-(?:moi|toi|nous|lui|leur|les?|la)$", "", k_(x))                        # « dis-moi », « envoie-les » : un ordre
    if x.startswith("["): return True
    if x.lower() == "maïs": return False                                                     # sans son trema, il se lirait « mais »
    if k in COLLE or k in ARTICLE or k in ET or sigle(x): return False
    if k in DUR: return True
    if re.search(r"(?:ing|ed|ant)$", k) or re.search(r"é(?:e|s|es)?$", x.lower()): return False
    N = {n for _, n, _ in natures(k)}; return bool(N) and (N == {"verb"} or N <= {"verb", "adv", "conj", "prep", "pron", "intj"} and not k.endswith(("ly", "ment")))
def plein(x): return k_(x) not in COLLE | ARTICLE | ET and not x.startswith("[")
def tronc(k): return re.sub(r"(?:istically|istic|iste|isme|ism|ment|ing|ed|er|ez|es|e|ly)$", "", k) if len(k) > 4 else k
def racine(k):
    if len(k) > 4 and k.endswith("ies"): return k[:-3]+"y"
    if len(k) > 4 and k.endswith("aux"): return k[:-3]+"al"
    return k[:-1] if len(k) > 3 and k[-1] in "sx" and not k.endswith(("ss", "us", "is", "news", "ens")) else k

INDEFINI = set("personne nobody everybody everyone somebody someone anybody anyone quelqu'un quelqu chacun".split()); QUAND = set("a at before after until till avant apres jusqu jusqu'a jusque des vers from around by".split())
def queue(W, K, t, a, b):
    """La fin de la rafale mord parfois sur la phrase suivante : « et Paul | apporte 2 chaises », « and the door closes at 11 », « before Saturday 6 pm ». Rendre ces mots au texte ne perd rien ; les garder donnerait un ordre faux (« Apporte 2 chaises »)."""
    V = lambda x: any(n == "verb" for _, n, _ in natures(K[x])); serre = lambda x: x < len(W) and not re.search(r"[,;:.!?\n]", t[W[x-1].end():W[x].start()]); nom = lambda x: W[x].group()[:1].isupper() and W[x].group()[1:].islower() and sum(w.group()[:1].isupper() for w in W[a:b]) <= 2
    if b-a < 6: return b
    if serre(b) and (K[b-1] in INDEFINI or nom(b-1) and V(b) and K[b] not in COLLE): b -= 1
    elif serre(b) and K[b-2] in ET and K[b].endswith("s") and V(b) and K[b-1] not in COLLE: b -= 1
    for x in range(b-1, max(a+4, b-9), -1):
        if K[x] in ET and x+2 < b and next((1 for y in range(x+2, min(b, x+5)) if V(y) and y+2 < len(W)+1 and y+1 < len(W) and K[y+1] in QUAND and serre(y+1) and any(z < len(W) and W[z].group()[:1].isdigit() for z in (y+2, y+3)) or K[x+1] in ARTICLE and y > x+2 and V(y) and K[y].endswith("s") and y+1 < b and W[y+1].group()[:1].isdigit() and serre(y+1)), 0): return x      # et « and the render takes 3 hours max »
    for x in range(b-1, max(a+4, b-9), -1):                                                 # « ... rusty pipes the camera moves slowly to the left » : une phrase sans « et » devant
        if K[x] in ("the", "le", "la", "les") and K[x-1] not in COLLE and next((1 for y in (x+2, x+3) if y+1 < b and V(y) and K[y].endswith("s") and any(l == "en" and n == "verb" for l, n, _ in natures(K[y])) and (K[y+1].endswith("ly") or K[y+1] in COLLE | QUAND)), 0): return x
    for x in range(b-1, max(a+4, b-6), -1):                                                 # « livraison samedi avant 10h », « deadline friday 6 pm » : une date et son nom ne se separent pas
        if K[x] in JOURS and x+1 < b and all(W[z].group()[:1].isdigit() or K[z] in ("am", "pm", "h", "heures", "max", "at", "a") or K[z] in QUAND for z in range(x+1, b)) and any(W[z].group()[:1].isdigit() for z in range(x+1, b)): return x-1 if K[x-1] not in COLLE | ARTICLE | ET and serre(x) else x
    for x in range(b-1, max(a+4, b-5), -1):
        if K[x] in ("for", "pour", "before", "avant", "until", "till", "by") and x < b-1 and (K[x+1] in JOURS or any(W[z].group()[:1].isdigit() for z in range(x+1, min(b, x+3)))) and not any(K[z] in ET for z in range(x, b)): return x
    return b
POSSESSIF = set("my your his her our their mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs".split())
SUJETS = set("i you we they je tu il elle on nous vous ils elles to can could should must will would".split()); AGENT = SUJETS | set("faut peux peut veux veut dois doit pouvez voulez devez vais va".split())
COMPTE = set("times fois days jours hours heures weeks semaines minutes nights nuits".split())
def verbal(k, m=""):
    """« covers », « couvre » : apres un sujet, le verbe qui ouvre la liste. « broken » decrit, il n'ouvre rien ; « achète » n'est pas « acheté », malgre le dictionnaire sans accents."""
    N = natures(k); V = any(x == "verb" for _, x, _ in N) and not re.search(r"(?:ed|ing|é|ée|és|ées)$", k)
    if V and m and m.lower() not in _A.get(k, ()) and any(re.search(r"ée?s?$", z) for z in _A.get(k, ())): return not re.search(r"ée?s?$", m.lower())
    return V and (not any(x == "noun" or l == "en" and x == "adj" for l, x, _ in N) or k.endswith("s") and any(l == "en" and x == "verb" for l, x, _ in N))
_UN = r"(?:une?|one|a|an|deux|trois|two|three|\d+)"; _MOT = r"(?:mots?|termes?|noms?|lignes?|articles?|ingr[ée]dients?|[ée]l[ée]ments?|words?|terms?|names?|items?|lines?|entry|each|chacune?)"
CONSIGNE = re.compile(rf"(?i)(?<!\w)(?:{_UN} (?:[^\W\d_]+ ){{1,3}}(?:par|per|for each|for every|pour chaque) {_MOT}|(?:(?:class|rang|tri|ordonn|list)[ée]\w* |sorted |ordered |listed |arranged )?(?:(?:par|dans l'|en|in|by) ?)?(?:ordre )?(?:alphab[ée]ti\w+|abc|croissant|d[ée]croissant)(?: order)?|(?:avec|with) (?:{_UN}|la|leur|the|their) (?:[^\W\d_]+ ){{0,2}}(?:d[ée]finitions?|traductions?|exemples?|translations?|examples?)(?: (?:simples?|courtes?|each|chacune?))?)(?!\w)")
def consignes(t, W, a, b):
    """« un glossaire, une phrase par mot, classé par ordre alphabétique | droit fil biais... » : ce qui dit comment faire la liste, juste avant ou juste apres elle, n'en fait pas partie."""
    if b-a < MINI: return a, b
    c = a
    while m := next((m for m in CONSIGNE.finditer(t, W[c].start(), W[min(b, c+14)-1].end()) if sum(plein(w.group()) for w in W[c:b] if w.start() < m.start()) < 4), None):
        c = next((x for x in range(c, b) if W[x].start() >= m.end()), b)
        if c >= b-1: return a, b
    F = [m for m in CONSIGNE.finditer(t, W[max(c, b-14)].start(), W[b-1].end())]
    if F and sum(plein(w.group()) for w in W[c:b] if w.start() >= F[-1].end()) < 3: b = next(x for x in range(c, b) if W[x].start() >= F[0].start())
    return c, b
def etendues(t):
    """Les rafales du texte : (debut, fin, le mot dur qui suit est un verbe)."""
    W = list(MOT.finditer(t)); R = []; i = 0; K = [k_(w.group()) if w.group().lower() != "maïs" else "maiz" for w in W]; n = 0
    for k in K:                                                                             # sans aucune lecture sur disque : un message normal s'arrete ici
        n = 0 if k in DUR or k.startswith("[") else n+1
        if n >= MINI: break
    else: return []
    charger(K+[racine(k) for k in K])
    ordre = lambda x: x+1 < len(W) and K[x+1] in ARTICLE and not (any(n == "noun" for _, n, _ in natures(K[x])) and (K[x].endswith("s") or any(K[z] in VERBE for z in range(x+3, min(len(W), x+6))))) and K[x] not in COLLE | ARTICLE | ET and any(n == "verb" for _, n, _ in natures(K[x])) and t[W[x].end():W[x+1].start()].isspace()      # « hide the price » au milieu des noms : un ordre, il reste au texte
    D = [dur(w.group()) or ordre(x) or K[x] in ("at", "au") and x+2 < len(W) and K[x+1] in BORNE and K[x+2][:1].isdigit() for x, w in enumerate(W)]      # « at least 60 fps » reste au texte
    for x in range(1, len(W)):
        if K[x] == "but" and K[x-1] in ("au", "du", "le", "un", "de", "les", "des"): D[x] = False      # « tir au but » : le nom français, pas le « mais » anglais
    for x in range(len(W)-1):
        if D[x] != D[x+1] and not {K[x], K[x+1]} & (DUR | COLLE | ARTICLE | ET | QUAND | BORNE | NOMBRE) and not ordre(x) and entree(f"{K[x]} {K[x+1]}"): D[x] = D[x+1] = False      # « découd-vite », « ouvre-boîte » : un verbe seul couperait la liste, mais les deux mots sont un nom connu
    for x in range(len(W)-1):                                                                # « they say it's control arm... » : « it' » et « s » sont une petite phrase, pas un terme
        if K[x] in ("et", "puis", "mais", "donc") and K[x+1] == "on": D[x+1] = True              # « ... creme fraiche et on ouvre a 11h » : le « on » francais commence une phrase, « on » anglais non
        if K[x][-1:] == "'" and K[x][:-1] in DUR and K[x+1] in ("s", "re", "ve", "ll", "m", "d", "t"): D[x] = D[x+1] = True
    while i < len(W):
        if D[i]: i += 1; continue
        j = i
        while j < len(W) and not D[j]: j += 1
        a, b = i, j; i = j
        bouts = [x for x in range(a+1, b) if re.search(r"[.!?…]\s|\n", t[W[x-1].end():W[x].start()])]
        if b < len(W) and bouts and not re.search(r"[.!?…\n]", t[W[b-1].end():W[b].start()]) and sum(plein(W[x].group()) for x in range(bouts[-1], b)) < 8: b = bouts[-1]                       # la derniere phrase commence par des noms mais contient un verbe : elle reste au texte
        if b < len(W) and k_(W[b].group()) in VERBE and not re.search(r"[,;:.!?\n]", t[W[b-1].end():W[b].start()]):       # « ... normal maps the quality must » : « the quality » est le sujet du verbe
            s = next((x for x in range(b-1, max(a, b-5), -1) if k_(W[x].group()) in ARTICLE), b-1); b = s
        elif b < len(W) and K[b] in ("it", "them", "him", "us", "me") and b-a > 4 and not re.search(r"[,;:.!?\n]", t[W[b-1].end():W[b].start()]): b -= 2 if K[b-1] not in ET and (K[b-1].endswith("s") or not any(x == "verb" for _, x, _ in natures(K[b-1]))) else 1      # « pipes and it starts », « pipes render it » : seul le dernier mot part ; « ... quiet lake Paul checks it » : un sujet et son verbe
        elif b < len(W) and K[b] in ("than", "que", "qu'", "that", "which", "who", "qui", "dont") and not re.search(r"[,;:.!?\n]", t[W[b-1].end():W[b].start()]):      # « more fog than rain », « normal maps that look real » : la suite parle des derniers mots
            b = next((x for x in range(b-1, max(a, b-5), -1) if K[x] in BORNE), max(a+1, b-3))
        if b < len(W) and not re.search(r"[,;:.!?\n]", t[W[b-1].end():W[b].start()]):       # « ... farewell sparklers and the band plays until 11 » : une nouvelle phrase commence a « and the »
            b = next((x-1 for x in range(b-1, max(a+1, b-10), -1) if K[x] in ARTICLE and K[x-1] in ET), b)
        b = queue(W, K, t, a, b); P = lambda x, y: sum(plein(W[z].group()) for z in range(x, y)); bouts = [x for x in bouts if x < b]
        while bouts and P(a, bouts[0]) < 8: a = bouts.pop(0)                                                                # une vraie phrase courte devant (« Plan a barbecue for 12 people. ») reste au texte
        while bouts and P(bouts[-1], b) < 8: b = bouts.pop()                                                                # et une phrase courte derriere aussi (« Petit budget. »)
        a = next((x for x in range(min(b-1, a+14), a, -1) if re.match(r"\s*:", t[W[x-1].end():W[x].start()])), a)               # « il me faut un truc enorme : chars... » : la liste commence apres les deux-points
        x = next((x for x in range(a+1, min(b-1, a+4)) if K[x] in ARTICLE and K[x-1] in ET), None) if a and not re.search(r"[,;:.!?\n]", t[W[a-1].end():W[a].start()]) else None
        if x: a = next((y+1 for y in range(x+2, min(b-1, x+6)) if verbal(K[y], W[y].group())), a)          # « ... under each dish and the prep list covers onions, limes » : la phrase d'avant finit a « dish », la liste commence apres « covers »
        if a and b-a > 6 and W[a-1].end()+1 == W[a].start() and K[a-1] in AGENT and any(x == "verb" for _, x, _ in natures(K[a])) and (l_ := re.search(r"(?:er|ir|oir|re)$", K[a]) or K[a-1] in SUJETS):      # « what can i cook with chicken... », « il faut ranger tournevis... », « i train 4 times chicken... » : le verbe reste au texte, sinon l'IA lirait « what can i everything »
            a += 1
            while a < b-1 and (K[a] in COLLE | ARTICLE or W[a].group().isdigit() and K[a+1] in COMPTE or K[a] in COMPTE and W[a-1].group().isdigit()): a += 1
        if K[a] in ("a", "an") and b-a > 7 and re.match(r"(?i)an?$", W[a].group()): a += 1      # « make me a packing checklist for camping with tent... » : la demande reste au texte
        if a and b-a > 6 and K[a-1] in ("a", "an"): a = next((y+1 for y in range(a+1, min(b-6, a+10)) if K[y] in ("about", "with", "featuring", "including") and plein(W[y+1].group())), a)      # « a talk of 15 minutes about kubernetes... » : l'exposé est la demande, la suite est la liste
        if a and b-a > 6 and K[a-1] in POSSESSIF and (a == 1 or K[a-2] in ET or re.search(r"[.!?…,;:\n]", t[W[a-2].end():W[a-1].start()])) and W[a-1].end()+1 == W[a].start(): a = next((y+1 for y in range(a+1, min(b-1, a+4)) if verbal(K[y], W[y].group())), a)      # « mon pere achete tomates cerises... » : le sujet et son verbe restent au texte
        if K[a] in ARTICLE and a:                                                            # « un expose sur les volcans avec magma lave... » : l'objet meme de la demande reste au texte
            c = next((x for x in range(min(b-1, a+7), a, -1) if K[x] in COLLE), None)
            if c: a = c+1 if K[c] in ("avec", "with") else next((x+(2 if x+2 < b and entree(f"{racine(K[x])} {racine(K[x+1])}") else 1) for x in range(c+1, b) if plein(W[x].group())), a)
        if a and b-a > 6 and W[a-1].group().isdigit() and W[a-1].end()+1 == W[a].start(): a += 1 if K[a] in COMPTE else -1 if a > 1 or b < len(W) else 0      # « i train 4 times | chicken... », « i have | 4 chicken thighs... » : un nombre ne quitte pas son mot
        a, b = consignes(t, W, a, b)
        while a < b and not plein(W[a].group()) and k_(W[a].group()) not in ARTICLE: a += 1
        while a < b and not plein(W[b-1].group()): b -= 1
        P = [x for x in range(a, b) if plein(W[x].group())]
        if len(P) >= MINI and len(P) >= .68*(b-a): R.append((W[a].start(), W[b-1].end()))
    return R

def couper(M, lang, appris):
    """Range une suite de mots sans virgule en termes. Le nom principal est a la fin en anglais (« planar reflections »), au debut en francais (« lumiere douce »)."""
    K = [k_(m) for m in M]; n = len(M); best = [(-1e9, 0)]*(n+1); best[0] = (0, 0)
    nat = [natures(k) for k in K]; adj = [bool(N) and not any(x == "noun" for _, x, _ in N) or lang == "en" and bool(re.search(r"(?:ed|ic|al|ive|ular|ous|less)$", k)) and (not N or any(l == "en" and (x == "adj" or lem) for l, x, lem in N)) for k, N in zip(K, nat)]
    plu = [bool(re.search(r"[^su]s$", k)) and (k.endswith("sis") or not any(l == "en" and x == "noun" and not lem for l, x, lem in N) or any(l == "en" and x == "noun" and lem for l, x, lem in N)) and not adj[x_] for x_, (k, N) in enumerate(zip(K, nat))]
    rac = [racine(k) for k in K]; ac = bool(re.search(r"[à-ÿ]", "".join(M).lower())); fradj = [(adjectif(m, k, ac) or bool(re.search(r"é(?:e|s|es)?$", m)) and not re.search(r"ités?$", m) and racine(k) not in NOMS_E) and not (x+1 < n and K[x+1] in COLLE) for x, (k, m) in enumerate(zip(K, M))]; frnom = [not any(l == "fr" for l, _, _ in N) or any(l == "fr" and x == "noun" for l, x, _ in N) for N in nat]      # « espagne », absent des dictionnaires : un nom
    charger(K, [z for d in range(n) for f in range(d+2, min(n, d+5)+1) for y in (" ".join(K[d:f]), " ".join(K[d:f-1]+[racine(K[f-1])])) for z in (y, y.replace(" ", "-"))]); deux = [" ".join(map(tronc, K[x:x+2])) for x in range(n-1)]; suite_ = " "+" ".join(K)
    for f in range(1, n+1):
        for d in range(max(0, f-7), f):
            if best[d][0] < -1e8: continue
            s, S = 0, K[d:f]; C = [x for x in range(d, f) if K[x] not in COLLE | ARTICLE]
            if not C or len(C) > 4 or K[d] in COLLE or K[f-1] in COLLE | ARTICLE or f < n and K[f] in COLLE or any(K[x] in ARTICLE and x > d and K[x-1] not in COLLE for x in range(d, f)): s -= 40
            if any(k in ET for k in S) and not entree(" ".join(S)): s -= 40
            c = len(C)
            if c > 1 and entree(" ".join(S)) or c > 1 and entree(" ".join(S[:-1]+[racine(S[-1])])): s += 1.5*c-(.6 if lang == "en" and f < n and adj[f-1] else 0)
            elif c > 1:
                s += {2: 1.2, 3: 1.4, 4: .9}[c] if c < 5 else 0; tete = next((x for x in range(d+1, f-1) if K[x] not in COLLE and entree(" ".join(K[x:f-1]+[racine(K[f-1])]))), None) if lang == "en" and c < 5 else None; corps = next((x for x in range(f-1, d+1, -1) if entree(" ".join(K[d:x]))), None) if lang == "en" else None
                if tete and not any(plu[d:tete]): s = 1.5*sum(x >= tete for x in C)+(.15 if adj[tete-1] or K.count(K[tete-1]) > 2 or suite_.count(" "+" ".join(K[tete:f-1]+[racine(K[f-1])])) > 1 else -.05)-.05*(tete-d-1)+(.2 if tete-d > 1 and K[tete-1].endswith("ed") else 0)      # « hardware ray tracing », « parallax corrected cube maps » : un terme connu, precede de ce qui le precise
                elif corps and (adj[corps-1] or K[f-1].endswith("ing") or plu[f-1] and rac.count(rac[f-1]) > 1 or any(x == "adj" for y in (" ".join(K[d:corps]), "-".join(K[d:corps])) for _, x, _ in natures(y))) and not K[corps-1].endswith("ing") and f-corps == 1: s = 1.5*(c-1)+.1      # « ray traced reflections », « blue noise sampling » : le terme connu precise le dernier nom
                elif lang == "en":
                    s -= 1.3*sum((not nat[x] or not nat[x-1]) and not adj[x-1] and K[x] not in TETES and (M[x-1]+M[x]).islower() and not sigle(M[x]) and not sigle(M[x-1]) for x in range(d+1, f))      # « spain italy » : deux noms que personne ne relie
                    if adj[f-1]: s -= 1.5
                    elif not SUFFIXE.search(K[f-1]) and K[f-1] not in TETES and K[f-1] not in appris and not sigle(M[f-1]): s -= .5
                    s -= (.3 if K[f-1].endswith("ing") and K[f-2].endswith("ion") else .9)*sum(plu[x] or bool(re.search(r"(?:ion|ing|ment)$", K[x])) and not adj[x] for x in C[:-1])      # « reflections hybrid » : le terme finissait avant
                    s -= .5*sum(plu[x] for x in C[:-1])+.4*sum(K[x] in TETES for x in C[:-1])
                    s -= .8*sum(sigle(M[x]) for x in C[1:-1])+(.9 if sigle(M[f-1]) and sigle(M[d]) else 0)
                    if K[f-1] in appris: s += .5
                    s -= .35*sum(adj[x] and not adj[x-1] and not K[x].endswith("ed") and not sigle(M[x-1]) for x in C[1:-1] if x-1 >= d)      # « zucchini | frozen spinach »
                    if sigle(M[f-1]) and not adj[f-2] and any(x == "noun" for _, x, _ in nat[f-2]): s -= 1.4        # « denoising SVGF » : deux termes ; « adaptive SSR » : un seul
                    if c == 2 and deux.count(deux[d]) > 1: s += .6                                                 # deux mots qui reviennent ensemble
                    if f < n and K[f-1].endswith("ed") and not sigle(M[f]): s -= .6
                else:
                    if racine(K[f-1]) in DEVANCE and f < n: s -= 2                                   # « exposition de vieux | maillots »
                    if adj[d]: s -= .8
                    elif fradj[d]: s -= .1
                    s -= sum(.4 if K[x-1] in OUVRE else 1.25 if frnom[x] else .9 for x in C[1:] if not (fradj[x] and (nat[x-1] or not frnom[x])) and K[x-1] not in COLLE | ARTICLE | UNITE and not M[x-1][0].isdigit() and not sigle(M[x]) and not M[x][0].isupper() and not M[x][0].isdigit())
                    if M[d][0].isupper() and not sigle(M[d]) and d: s -= 1.5                                        # « train Tokyo Kyoto | train Kyoto Tokyo » : un nom propre suit, il n'ouvre pas
                    if re.fullmatch(r"\d+[a-z]+", K[d]) and re.sub(r"\d", "", K[d]) not in UNITE and d: s -= 1.5      # « textures 4k »
                    s += .3*any(K[x] in COLLE for x in range(d, f)); s -= .9*sum(sigle(M[x]) for x in C[1:])+.3*sum(fradj[x] and frnom[x] and fradj[x-1] for x in C[2:])      # « abdos obliques | mollets »
            elif lang == "en" and d and K[d].endswith("ing"): s -= 1                          # « blue noise | sampling » : un gerondif seul termine presque toujours le terme d'avant
            elif lang == "en" and adj[d] and not sigle(M[d]) or lang == "fr" and fradj[d] and not frnom[d]: s -= 1
            for x in range(d+1, f):                                                          # « 200 g farine » ouvre un terme, « DLSS 5 » en ferme un
                if M[x][0].isdigit() and M[x].isdigit() and not M[x-1][0].isupper() and K[x-1] not in COLLE | BORNE: s -= 3
            if d and M[d][0].isdigit() and K[d-1] in BORNE or f < n and K[f-1] in BORNE and M[f][0].isdigit(): s -= 40
            if f < n and K[f-1] in NOMBRE and K[f] not in COLLE | ET: s -= 6                 # « deux | gateaux au chocolat »
            if d < f-1 and K[d] in BORNE and M[d+1][0].isdigit(): s += 3
            elif any(K[x] in BORNE and M[x+1][0].isdigit() for x in range(d+1, f-1)): s -= 6
            if f < n and f-2 >= d and K[f-1] in UNITE and M[f-2].isdigit() or f < n and f-1 == d and re.fullmatch(r"\d+[a-z]+", K[d]) and re.sub(r"\d", "", K[d]) in UNITE: s -= 3      # « 200 g farine »
            if M[f-1].isdigit() and f < n and not (f-2 >= d and M[f-2][0].isupper()): s -= 3
            if M[d].isdigit() and d and M[d-1][0].isupper(): s -= 2
            if best[d][0]+s > best[f][0]: best[f] = (best[d][0]+s, d)
    L = []; f = n
    while f: d = best[f][1]; L.append((d, f)); f = d
    return L[::-1]

def flous(L, lang):
    """La part des termes de plusieurs mots que rien ne confirme : ni dictionnaire, ni petit mot de liaison, ni adjectif. Au-dela d'un tiers, les coupes seraient devinees."""
    def flou(x):
        M = MOT.findall(x); K = [k_(m) for m in M]
        if len(K) < 2 or any(k in COLLE | ET for k in K) or any(map(sigle, M)) or re.search(r"\d", x) or K[-1] in TETES or K[0] in OUVRE: return False
        if any(entree(" ".join(y)) for d in range(len(K)-1) for f in range(d+2, len(K)+1) for y in (K[d:f], K[d:f-1]+[racine(K[f-1])])): return False
        N = [natures(k) for k in K]; return not (any(re.search(r"(?:ed|ing|ic|al|ive|ion|ment)s?$", k) or any(n == "adj" for _, n, _ in z) for k, z in zip(K, N)) if lang == "en" else any(any(l == "fr" and n == "adj" for l, n, _ in z) for z in N[1:]))
    return sum(map(flou, L))/max(1, len(L))
def devine(T, brut, lang): return not re.search(r"[,;:.!?\n|•]", brut) and flous(T, lang) > .25      # trop de coupes au hasard : la suite des mots revient telle qu'elle a ete dite
def etale(M, x, i, j):
    """(debut, coupe, fin) quand le sigle M[x] touche son nom complet, devant ou derriere ; sinon None."""
    n = len(M[x]); nom = lambda a, b: a >= i and b <= j and not any(map(sigle, M[a:b])) and "".join(k_(m)[0] for m in M[a:b]) == M[x].lower()
    if not sigle(M[x]): return None
    return (x-n, x, x+1) if nom(x-n, x) else (x, x+1, x+1+n) if n > 2 and nom(x+1, x+1+n) else None
def participe(m):
    k = k_(m); N = natures(k); return len(k) > 4 and k.endswith("ed") and not k.endswith("eed") and (not N or any(l == "en" and x == "verb" and lem for l, x, lem in N))
def termes(brut, lang):
    """Les termes de la rafale, dans l'ordre et mot pour mot. La virgule ecrite commande ; sans virgule, on coupe au nom principal."""
    B = [b for b in re.split(r"\s*(?:[,;:|•]+(?=\s|$)|[.!?…]+(?=\s|$)|\n+|\s[-–—]+\s)\s*", brut) if b.strip()]; L = []
    appris = {k_(x[-1]) for b in B if 2 <= len(x := b.split()) <= 3}
    for m in re.findall(r"[\w-]+", brut): appris |= {k_(m)} if len(re.findall(rf"(?i)(?<!\w){re.escape(m)}(?!\w)", brut)) > 2 and SUFFIXE.search(k_(m)) else set()
    if lang == "en":                                                                         # « box projected, parallax corrected cube maps » : deux participes qui precisent le meme nom, un seul terme
        for i in range(len(B)-2, -1, -1):
            x, y = B[i].split(), re.split(r"\s+", B[i+1])
            if 1 < len(x) < 4 and participe(x[-1]) and not participe(x[0]) and 2 < len(y) < 6 and participe(y[1]) and not participe(y[-1]): B[i:i+2] = [B[i]+", "+B[i+1]]
    for b in B:
        W = list(MOT.finditer(b)); M = [w.group() for w in W]
        if not W: continue
        c = sum(map(plein, M))
        if "," in b: L.append(b.strip()); continue
        if len(B) > 3 and c <= 3 and not any(k_(m) in ET for m in M) or c == 1: L.append(b.strip()); continue
        P = [(0, 0)]; P = []; i = 0
        for j in [x for x in range(len(M)) if k_(M[x]) in ET]+[len(M)]:                      # « et », « and » separent, sauf dans « noir et blanc »
            if j < len(M) and 0 < j < len(M)-1 and entree(" ".join(k_(M[x]) for x in (j-1, j, j+1))): continue
            if len(B) > 1 and b is B[-1] and 0 < i and j == len(M) and j-i == 3: P.append((i, j)); break      # « ..., ray queries and inline ray tracing » : apres « and », la personne a deja separe
            while i < j:
                x, c, y = next((e for x in range(i, j) for e in [etale(M, x, i, j)] if e), (j, j, j))                 # « BVH bounding volume hierarchy », « ambient occlusion AO » : le sigle et son nom complet se tiennent
                if x > i: P += [(i+d, i+f) for d, f in couper(M[i:x], lang, appris)]
                if y > x: P += [(x, c), (c, y)]
                i = y
            i = j+1
        L += [b[W[d].start():W[f-1].end()].strip() for d, f in P]
    return [x for x in L if x]

NEUTRE = set("de du des d' of".split()) | ARTICLE                                              # seuls liens sans poids : « cafe avec sucre » et « cafe sans sucre » sont deux choses
def signature(x): return tuple(racine(k_(m))+z for m, z in re.findall(r"([^\W_]+)([+#]*)", x) if k_(m) not in NEUTRE and k_(m)+"'" not in NEUTRE)      # C, C++ et C# aussi
def fusionner(L, ecrite=False):
    """Chaque terme une seule fois : pluriel, mots dans un autre ordre, sigle et nom complet. Rend (termes, fusions) : ce qui est fondu est toujours dit."""
    G = []; F = []
    for x in L:
        s = signature(x); sur = all(natures(k) for k in s) and x == x.lower() and not re.search(r"\d", x) and not any(k_(m) in COLLE for m in x.split())
        for i, (y, t, sy) in enumerate(G):
            autre = len(s) > 1 and sorted(s) == sorted(t) and sur and sy and not (entree(k_(x)) and entree(k_(y)))      # « milk chocolate » et « chocolate milk » : deux entrees, deux choses
            if s == t and not x[0].isdigit() and (not ecrite or x.lower() == y.lower()) or autre and not ecrite: F.append((y, x)); break
        else: G.append((x, s, sur))
    T = [x for x, _, _ in G]
    for g in [x for x in T if sigle(x)]:
        nu = g.rstrip("s").lower(); C = [x for x in T if x != g and len(p := [m for m in re.findall(r"[^\W\d_]+", x) if k_(m) not in COLLE | ARTICLE]) == len(nu) > 1 and "".join(k_(m)[0] for m in p) == nu and not any(sigle(m) for m in p)]
        if len(C) != 1 or len(nu) == 2 and T.index(g) != T.index(C[0])+1: continue                                    # deux lettres : trop de hasards, le sigle doit suivre son nom (« ambient occlusion AO »)
        i, j = T.index(g), T.index(C[0]); T[min(i, j)] = f"{C[0]} ({g})"; T.pop(max(i, j)); F.append((f"{C[0]} ({g})", g))
    for g in [x for x in T if re.fullmatch("[A-Z]{2}", x)]:
        S = [x for x in T if x.startswith(g+" ")]
        if len(S) > 2: T.remove(g); F.append((S[0], g))                                       # « RT » tout seul a cote de « RT reflections, RT shadows, RT caustics » ne dit plus rien
    return T, F
def _coque(m):
    """Un mot d'une syllabe reduit a ce que l'oreille garde : ray et RA -> ra, rate -> rat, path et patch -> pat, back -> pak. None si le mot est plus long : on ne devine pas."""
    k = k_(m); k = re.sub(r"(?<=[aeiou][^aeiou])e$", "", k)
    for a, b in (("tch|ch$|th", "t"), ("ck|c|q|g", "k"), ("b", "p"), ("d", "t"), ("(?<=[aeo])[iy]$", "")): k = re.sub(a, b, k)
    return k if re.fullmatch(r"[^aeiouy][aeiou][ptk]?", k) else None
def echos(T, lang):
    """(termes, [(garde, entendu)]) d'une transcription automatique : « rate tracing, back tracing » a cote de « ray tracing, path tracing ». La machine a mal entendu le premier mot, la fin (p, t, k ou rien) ne s'entend pas.
    Il faut quatre termes sur le meme nom, un modele connu du dictionnaire, et un echo qui ne l'est pas. Seulement en anglais : rien vu de tel en francais."""
    if lang != "en": return T, []
    D = [(x, *x.split()) for x in T if len(x.split()) == 2]; H = [racine(k_(x.split()[-1])) for x in T]; E = []
    for x, a, n in D:
        if H.count(racine(k_(n))) < 4 or not (c := _coque(a)) or entree(k_(x)): continue
        M = [y for y, b, m in D if y != x and k_(m) == k_(n) and entree(k_(y)) and (z := _coque(b)) and z[:2] == c[:2]]
        if len(M) == 1: E.append((M[0], x))                                                # deux modeles possibles : on ne choisit pas
    return [x for x in T if x not in {y for _, y in E}], E
def grouper(T, lang):
    """Rapproche les termes qui ont le meme nom principal (« planar reflections », « glossy reflections »), a partir de trois. Aucune famille devinee."""
    def tete(x):
        s = signature(re.sub(r"\(.*?\)", "", x)); return (s[-1] if lang == "en" else s[0]) if len(s) > 1 and not x[0].isdigit() else s[0] if s else x
    H = [tete(x) for x in T]; G = []; vu = set()
    for x, h in zip(T, H):
        if H.count(h) < 3: 
            if G and G[-1][0] is None: G[-1][1].append(x)
            else: G.append((None, [x]))
        elif h not in vu: vu.add(h); G.append((h, [y for y, z in zip(T, H) if z == h]))
    return G

RUBRIQUES = set("breakfast lunch dinner supper morning afternoon evening matin midi soir gouter dejeuner diner entrees plats desserts starters mains".split())
DONNEE = re.compile(r"(?i)\b(?:tradui\w*|translat\w+|corriger?|orthographe|proofread\w*|spell ?check|alphab[ée]ti\w+|(?:trie[rz]?|(?<!la )(?<!en )(?<!ma )(?<!sa )(?<!une )(?<!de )classe[rz]?)(?:[- ]moi)?(?= (?:les|ces|cette|ce|le|la|mes|par|tout\w*|dans|du|de)\b|\s*:)|(?:à|a|de|pour|faut|peux|veux) (?:trier|classer)|sort (?:these|this|the)|compte[rz]? (?:les|le|combien)|count (?:the|how)|anagram\w*|transcri\w+|recopie[rz]?|mot pour mot|word for word|verbatim|in (?:this|that|the) (?:\w+ )?order|order (?:of|for|matters)|dans (?:cet|le bon|un) ordre|dans l'ordre|ordre (?:exact|précis|suivant)|(?:these|the following|following) columns?|colonnes? suivantes?|(?:ces|les) colonnes)\b|\bLISTE?-\d")      # la liste est alors la matiere du travail : on n'y touche pas
LITTERAL = re.compile(r"(?i)tradui|translat|corrig|orthogr|proofread|spell|anagram|transcri|recopie|mot pour mot|word for word|verbatim|LISTE?-\d")      # la, chaque caractere compte. Pour trier, compter ou suivre un ordre, la liste peut sortir du message, a condition de revenir telle quelle : ni fondue, ni regroupee
def _dernier(g):
    """Sans ponctuation, « 2 heures par semaine pas plus et je veux tomates courgettes... » : seul le dernier ordre commande la liste, et « pas plus » est un plafond, pas un interdit."""
    k = cle(g).replace("’", "'"); X = [m.start() for l in ("fr", "en") for m in re.finditer(rf"(?<![\w']){DEVANT[l]}(?!\w)", k)]
    return re.sub(r"(?i)\b(?:pas plus|no more|not more|not only|pas seulement)\b", " ", g[max(X, default=0):] if len(k) == len(g) else g)
TITRES = re.compile(r"(?:[.!?…;]\s+|\n\s*)[^\W\d_][^.!?…;:,\n]{0,30}:\s")                   # « Paul : ... Marie : ... » : des titres rangent la suite, la mettre a plat perdrait qui fait quoi
def intouchable(texte, a, b):
    """Des nombres, une adresse, du code ou une citation : ce n'est pas du jargon dicte."""
    x = texte[a:b]; M = MOT.findall(x); g = texte[:a]; T = [m for m in M if plein(m)]; n = [k_(m) for m in MOT.findall(_dernier(re.split(r"[.!?…\n]", g)[-1]))]
    if TITRES.search(x): return True
    if len({k_(m) for m in M} & RUBRIQUES) > 1: return True                                    # « breakfast oatmeal banana lunch chicken... », « matin course midi salade... » : des titres rangent la suite, la mettre a plat perdrait qui va avec quoi
    if set(n[-8:]) & OTE or n and n[-1] in ("at", "au") and k_(M[0]) in BORNE: return True                                                        # « remove watermark cookie banner... » : le repere ferait tout enlever
    try:
        from exclus import _OUVRE; l_ = cle(re.split(r"[.!?…\n]", g)[-1]).replace("’", "'"); y_ = cle(re.split(r"[,;\n]", x)[0]).replace("’", "'"); y_ = " ".join(y_.split()[:6]) if "," in x else " ".join(y_.split()[:3])
        if any(m.end() > len(l_)-12 for m in _OUVRE.finditer(l_+" "+y_)): return True          # « pour mon fils sans arachides, noix, lait... » : une liste d'interdits ; l'IA doit lire le refus, et « Même chose pour ceci » le perdrait
    except Exception: pass
    if sum(m[0].isupper() and not sigle(m) and not m.isupper() for m in T) > .5*len(T): return True      # des noms de personnes ou de lieux : on ne sait pas les couper
    if not re.search(r"[.!?…:]\s*$", g) and not (n and n[-1] in VERBE) and not (len(n) > 3 and n[-1] in ("avec", "with")) and sum(plein(m) for m in MOT.findall(g)) < 3 and (g.strip() or any(k_(m) in COLLE | ARTICLE for m in M[:8]) or sum(plein(m) for m in MOT.findall(texte[b:])) < 6): return True      # « Logo for a small bakery, warm colors... » : l'objet de la demande est dans la suite, l'IA doit le lire
    return sum(m[0].isdigit() for m in M) > .3*len(M) or bool(re.search(r"\[[^\]_]+\]", x)) or bool(re.search(r"https?:|www\.|@\w|[{}<>=\\$;]\S|\w\(\)", x)) or g.count('"') % 2 == 1 or g.count("«") > g.count("»") or g.count("“") > g.count("”")
def soigner(x, lang, texte):
    """Les accents des termes, quand la liste n'en porte aucun : ils ne passent plus par l'IA, ni par le nettoyage du reste du texte."""
    if lang != "fr" or re.search(r"[à-ÿ]", texte.lower()): return x
    from analyse import accents; return accents(x)
_MO = "janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|january|february|march|april|may|june|july|august|september|october|november|december"
DATE = re.compile(rf"\b(?:{_MO}) \d|\b\d{{1,2}}(?:er|st|nd|rd|th)? (?:of )?(?:{_MO})\b|\b(?:at|a|vers) \d{{1,2}}(?:[:h]\d\d)? ?(?:am|pm|h)?\b|\b\d{{1,2}}(?:[:h]\d\d) ?|\b\d{{1,2}} ?(?:am|pm|h)\b")
def plier(texte, lang, stricte=False):
    """(texte plie, rafales). Un message normal ressort identique, au caractere pres. stricte : la liste revient dans son ordre, sans rien fondre (« par ordre alphabétique », « dans cet ordre »)."""
    if "```" in texte or re.search(r"(?m)^[ \t]*(?:\d{1,2}[.)]|[-*•])[ \t]+", texte) or any(LITTERAL.search(m.group()) and not re.search(r"(?i)(?:\bne |\bn'|n[’']?t |\bnot |\bnever |\bsans )(?:me |te |les? |la )?$", texte[:m.start()]) for m in DONNEE.finditer(texte)): return texte, []
    R = []; s = ""; p = 0; en = lang == "en"; X = [m.group() for m in DONNEE.finditer(texte)]; stricte = stricte or bool(X); fourni_ = any(not re.match("(?i)alphab", x) for x in X)
    for a, b in etendues(texte):
        if intouchable(texte, a, b) or fourni_ and re.search(r":\s*$", texte[:a]): continue
        un = re.search(r"(?i)(?<!\w)(?:an?|my|your|his|her|our|their) $" if en else r"(?i)(?<!\w)(?:une?|des|mon|ma|mes|ton|ta|tes|son|sa|ses|notre|nos|votre|vos|leurs?) $", texte[:a])                             # « I have a couch bed frame... » : l'article part avec la liste, sinon l'IA lirait « I have a everything »
        if un: a = un.start()
        if DATE.search(cle(texte[a:b])): continue                                            # une date ou une heure : une phrase pleine de fautes, pas une liste de mots (« on march 28 » devenait « on march and 28 »)
        brut = texte[a:b]; T = termes(brut[len(un[0]):] if un else brut, lang); T, F = (T, []) if stricte else fusionner(T, brut.count(",") >= len(T)-2)
        T, E = echos(T, lang) if re.search(r"\[ ?_+ ?\]", texte) else (T, [])                    # « [ __ ] » : le juron cache par la transcription automatique, donc un texte que personne n'a relu
        if un and T: T[0] = un[0]+T[0]
        if len(T) < 8: continue
        if devine(T, brut, lang): T, F, E = [brut], [], []
        T = [soigner(x, lang, brut) for x in T]
        g = texte[p:a]; d = texte[b:]; n = f"{'LIST' if en else 'LISTE'}-{len(R)+1}"; av = (s+g).rstrip(); dernier = (re.findall(r"[\w'’]+", av) or [""])[-1]; k = k_(re.split("['’]", dernier)[-1])
        if k in ("have", "has", "got", "ai", "as", "avez") and re.search(r"(?i)\b(?:everything|all|anything|tout|ce que)\b(?:\W+\w+){0,4}\W*$", av) or re.search(r"(?i)\b(?:everything|anything|all|tout ce que?)['’]? ?(?:that )?(?:you|we|i|they|tu|vous|on|je|j|il|elle)\b['’ ]*(?:can |could |already |d[ée]j[àa] )?(?!(?:is|am|are|was|like|s|m|re|est|es|suis|sont)$)[\w]+$", av): k = "tout"      # « use everything you have », « everything you know » : deja complet
        verbe = any(x == "verb" for _, x, _ in natures(k)); deux = [k_(x) for x in re.findall(r"[^\W_]+", av)[-2:]]
        suit = bool(av) and av[-1] not in ".!?…," and (av[-1] == ":" or bool(un) and av[-1].isalnum() and k not in ET or verbe and k != "tout" and len(deux) > 1 and deux[0] in AGENT or k != "tout" and k in COLLE | ARTICLE or en and k in ("s", "re", "about", "featuring") or bool(re.search(r"(?i)(?:^|[.!?…,;:] ?|\b(?:and|et) )(?:the|my|our|his|her|le|la|les|mon|ma|mes|son|sa|un|une|a) (?:[^\W\d_]+ ){1,3}[^\W\d_]+$", av)) and verbal(k, dernier) or k in DUR-{"everything", "it", "me", "that", "them", "tout", "ca", "all", "stp", "svp", "please", "merci"} or any(x == "verb" for _, x, _ in natures(k)) and not any(x == "noun" for _, x, _ in natures(k)))
        coeur = f"everything in {n}" if en else f"tout ce qui est dans {n}"
        if suit: r = " "+coeur
        else: av = re.sub(r"(?i)[ ,;]+(?:et|and)$", "", av).rstrip(",;"); r = ("" if not av else " " if av[-1] in ".!?…" else ". ")+(f"Take into account {coeur}" if en else f"Tiens compte de {coeur}")      # neutre expres : « prevois 6 œufs » serait un ordre que personne n'a donne
        reste = d.lstrip(" ,;"); colle = bool(re.match(r"[.!?…\n]", reste)) or not reste
        if not colle: reste = re.sub(r"^(?:and|et)\s+", "", reste); r += ". "; reste = reste[:1].upper()+reste[1:]
        elif not reste: r += "."
        R.append({"stricte": stricte, "repere": n, "coeur": coeur, "termes": T, "groupes": [(None, T)] if stricte else grouper(T, lang), "fusions": F+E, "echos": E, "brut": brut, "avant": av[-160:], "apres": reste[:160], "mots": len(brut.split())})
        s = av+r; texte = texte[:b]+reste; p = b                                                             # les positions suivantes ne sont plus justes si le texte a bouge : on recommence sur le reste
        q, R2 = plier_suite(texte[p:], lang, len(R), stricte); return s+q, R+R2
    return texte, []
def plier_suite(reste, lang, n, stricte=False):
    q, R = plier(reste, lang, stricte); l = "LIST" if lang == "en" else "LISTE"
    for i in range(len(R), 0, -1):
        q = re.sub(rf"\b{l}-{i}\b", f"{l}-{i+n}", q); R[i-1].update(repere=f"{l}-{i+n}", coeur=R[i-1]["coeur"].replace(f"{l}-{i}", f"{l}-{i+n}"))
    return q, R

def enumerer(T, lang):
    et = " and " if lang == "en" else " et "; T = [x.replace(", ", et) for x in T]           # « box projected, parallax corrected cube maps » est un seul terme : sa virgule le couperait en deux dans la liste
    return T[0] if len(T) == 1 else ", ".join(T[:-1])+et+T[-1]
def lien(a, b):
    """A quel point deux voisins vont ensemble : 2, deux sigles nus (BVH, TLAS, BLAS) ; 1, un mot en commun ou deux sigles suivis d'un nom ; 0, rien."""
    S = [[m for m in re.findall(r"\w+", x) if sigle(m)] for x in (a, b)]; nu = [bool(s) and (sigle(x) or x.endswith(f"({s[-1]})")) for s, x in zip(S, (a, b))]
    return 2 if all(nu) else 1 if all(S) or {racine(k_(m)) for m in re.findall(r"[^\W\d_]{4,}", a)} & {racine(k_(m)) for m in re.findall(r"[^\W\d_]{4,}", b)} else 0
def paquets(G, maxi=14):
    """Des phrases de quatorze termes au plus, sans couper une famille quand elle tient dans une phrase."""
    P = [[]]
    for _, T in G:
        for i in range(0, len(T), len(T) if _ is None else maxi):
            x = T[i:i+(len(T) if _ is None else maxi)]
            if _ is None:
                while x:
                    c = place = maxi-len(P[-1])
                    if len(x) > place and (len(x)-place) % maxi not in (1, 2):               # un ou deux termes de reste : ils rejoignent la phrase d'avant, la couper plus tot en ferait une de plus. Sinon la phrase peut finir jusqu'a quatre termes plus tot, plutot que de separer deux voisins qui vont ensemble ; jamais une phrase de plus
                        y = P[-1][-1:]+x; o = len(y)-len(x); C = [z for z in range(place, max(place-5, -o), -1) if (len(x)-z+maxi-1)//maxi == (len(x)-place+maxi-1)//maxi and z+o > 0]
                        c = min(C, key=lambda z: (lien(y[z+o-1], y[z+o]), -z), default=place)
                    P[-1] += x[:c]; x = x[c:]; x and P.append([])
            elif len(P[-1])+len(x) > maxi: P.append(list(x))
            else: P[-1] += x
    P = [p for p in P if p]
    if len(P) > 1 and len(P[-1]) < 3: x = P.pop(); P[-1] += x
    return P
NEUTRE_ = set("take into account everything all anything in from of the consider include included also please and keep mind list liste it that is are tiens tenez compte tout ce qui est dans de prends prenez en integre inclus aussi pense a et ceci les elements considere considerer make sure use utilise every item items".split())
def placer(sortie, r):
    """L'IA a parfois glisse « Take into account everything in LIST-1 » devant la phrase que la liste devait suivre. Une phrase qui ne contient que le repere se deplace sans rien changer d'autre."""
    n = r["repere"].split("-")[1]; H = list(re.finditer(r"[^.!?…\n]+[.!?…]+", sortie)); x = next((i for i, h in enumerate(H) if re.search(rf"(?i)(?<!\w)LISTE?-{n}(?!\d)", h.group())), None)
    if x is None or {k_(m) for m in re.findall(r"[^\W\d_]+", H[x].group())}-NEUTRE_: return sortie
    sac = lambda x: {racine(k_(w))[:6] for w in re.findall(r"[^\W\d_]{4,}|\d+", x)}-{k[:6] for k in DUR}
    A = sac((re.split(r"(?<=[.!?…])\s+", r["avant"].strip()) or [""])[-1]); note = lambda h: len(A & sac(h.group()))/max(1, min(len(A), 5))
    if len(A) < 2: return sortie
    y = max(range(len(H)), key=lambda i: (note(H[i]) if i != x else 0, -i))
    if y <= x or note(H[y]) < .5 or "\n" in sortie[H[x].start():H[y].end()].strip(): return sortie
    b = H[x].group().strip(); g = sortie[:H[x].start()]; m = sortie[H[x].end():H[y].end()]; return g+(m if g[-1:] == " " else m.lstrip() if not g else m).replace("  ", " ")+" "+b+sortie[H[y].end():]
LIENS = {"en": ("The same goes for ", "Add to that ", "Also consider ", "Finally, keep in mind "), "tu": ("Même chose pour ceci : ", "Ajoute à cela : ", "Pense aussi à ceci : ", "Enfin, garde en tête ceci : "),
    "vous": ("Même chose pour ceci : ", "Ajoutez à cela : ", "Pensez aussi à ceci : ", "Enfin, gardez en tête ceci : ")}      # « the same goes for » prolonge n'importe quel verbe ecrit par l'IA avant la liste ; la meme ouverture cinq fois de suite se lisait mal
def deplier(sortie, rafales, lang):
    """Remet les termes a la place du repere, en phrases. Repere change ou perdu : apres la phrase qui ressemble le plus a celle d'avant ; sinon a la fin."""
    en = lang == "en"; vous = not en and bool(re.search(r"(?i)\bvous\b|\b(?!chez|assez|nez)\w{2,}ez\b", sortie))
    for r in rafales:
        sortie = placer(sortie, r)
        seul = "Take into account " if en else "Tenez compte de ceci : " if vous else "Tiens compte de ceci : "; n = r["repere"].split("-")[1]; P = paquets(r["groupes"], 999 if r.get("stricte") else 14); C = LIENS["en" if en else "vous" if vous else "tu"]; suite = "".join(" "+(C[-1] if i == len(P)-2 > 0 else C[i % (len(C)-1)])+enumerer(p, lang)+"." for i, p in enumerate(P[1:]))
        nom_ = rf"[\"'«“*`(\[]*\s?(?:the |la |l[ae]s? |une? )?(?:technical |technique )?LISTE?s?(?: technique| technical)?\s?[-–—_ ]?\s?(?:n[°ou]\.? ?)?{n}(?!\d)(?:\s?[\"'»”*`)\]]+)?"
        m = re.search(rf"(?i)(?:(?:everything|anything|all(?: of)?(?: the)?(?: \w+)?|every \w+|the (?:\w+ )?(?:items|elements|terms|content|contents)|tou(?:te?s?|s)(?: (?:ce qui|ce que|les?|la|l'))?(?: ?\w+)?|(?:les? |l')?(?:\w+ )?(?:éléments|termes|contenu|ensemble))\s?(?:that |which |qui )?(?:is |are |est |se trouve |sont |figure |contient |contained |listed |présente?s? )?(?:in|from|on|of|dans|de|sur|à)?\s?)?(?<!\w){nom_}", sortie)
        if m:
            x = enumerer(P[0], lang); d = sortie[:m.start()]; f = sortie[m.end():]
            if not d.strip() or re.search(r"[.!?…\n]\s*$", d): d += " " if d[-1:] in tuple(".!?…") else ""; x = seul+x if not re.match(r"\s*\w", f) else x[:1].upper()+x[1:]
            elif not en and re.search(r"(?i)\bcompte d[eu] ?$", d): x = (" " if d[-1] != " " else "")+"ceci : "+x
            elif d[-1:].isalnum() or d[-1:] in ",:": x = " "+x
            b = re.search(r"[.!?…](?=\s|$)|\n|$", f); fin = b.end() if b.group() not in ("", "\n") else b.start(); q = f[:fin]; q += "" if b.group() not in ("", "\n") else "."
            sortie = d+x+q+suite+f[fin:]; sortie = re.sub(rf"(?i)(?<!\w)LISTE?-{n}(?!\d)", "cette liste" if not en else "that list", sortie); continue      # un second rappel du repere devient un renvoi
        tout_ = seul+enumerer(P[0], lang)+"."+suite; H = list(re.finditer(r"[^.!?…\n]+(?:[.!?…]+|$|(?=\n))", sortie)); sac = lambda x: {racine(k_(w))[:6] for w in re.findall(r"[^\W\d_]{4,}|\d+", x)}-{k[:6] for k in DUR}
        ici = None; S = re.split(r"(?<=[.!?…])\s+", r["avant"])[-1:]; A = sac(" ".join(S)); Z = sac(re.split(r"(?<=[.!?…])\s+", r["apres"].lstrip(" .!?…\n"))[0])
        note = lambda X, h: len(X & sac(h.group()))/max(1, min(len(X), 5))
        if H and A and note(A, h := max(H, key=lambda h: note(A, h))) >= .4: ici = h.end()
        elif H and Z and note(Z, h := max(H, key=lambda h: note(Z, h))) >= .4: ici = h.start()
        if ici is None: ici = len(sortie.rstrip())
        g, d = sortie[:ici].rstrip(" "), sortie[ici:]; g += "." if g and g[-1] not in ".!?…\n:" else ""
        sortie = g+(" " if g and g[-1] != "\n" else "")+tout_+(" "+d.lstrip(" ") if d.strip() and d[0] != "\n" else d)
    return sortie

def recouper(T, J, mots):
    """Les coupes de l'IA aident quand les notres sont incertaines : « Suisse Belgique Pologne » se separe si elle a ecrit « Suisse, Belgique » ; « pince », « poitrine » se rejoignent si elle a ecrit « pince poitrine ». Aucun mot ne change ni ne bouge."""
    R = []
    for x in T:
        W = x.split()
        if len(W) < 2 or tuple(mots(x)) in J or entree(k_(x)) or any(k_(w) in COLLE for w in W): R.append(x); continue
        i = p = 0
        while i < len(W):
            f = next((f for f in range(len(W), i, -1) if tuple(mots(" ".join(W[i:f]))) in J), 0)
            if f: R += [" ".join(W[p:i])]*(i > p)+[" ".join(W[i:f])]; i = p = f
            else: i += 1
        if p < len(W): R.append(" ".join(W[p:]))
    i = 0
    while i < len(R)-1:
        f = next((f for f in (i+3, i+2) if f <= len(R) and tuple(mots(" ".join(R[i:f]))) in J), 0)
        if f: R[i:f] = [" ".join(R[i:f])]
        i += 1
    return R
def restaurer(source, sortie, lang, rafales=()):
    """Une longue liste que l'IA a recopiee elle-meme : s'il manque un terme, s'il a change ou s'il revient deux fois, la liste d'origine reprend sa place. Introuvable dans le texte : ce qui manque est ajoute a la fin."""
    def manque(s, M, brut): g = s.rstrip(); return g+("" if g[-1:] in tuple(".!?…") else ".")+(" Also include: " if lang == "en" else " À inclure aussi : ")+enumerer([soigner(x, lang, brut) for x in M], lang)+"."
    try:
        for a, b in etendues(source):
            brut = source[a:b]; T = termes(brut, lang); uni = lambda x: re.sub(r"(?<=\w)-(?=\w)", " ", x); rac = lambda m: racine(k_(re.sub("[œŒ]", "oe", m))); mots = lambda x: [rac(m) for m in MOT.findall(uni(x)) if plein(m)]      # « tire bouchon » et « tire-bouchon » : le meme
            if TITRES.search(brut): continue
            if any(r["brut"] in brut or brut in r["brut"] for r in rafales) or len(T) < 14 or len(brut.split())/len(T) > (1.8 if "," in brut else 2.5): continue
            S = set(mots(brut)); ailleurs = set(mots(source[:a]+" "+source[b:])); O = mots(sortie); la = set(O); import difflib
            vu = lambda m: m in la or m in ailleurs or not natures(m) and bool(difflib.get_close_matches(m, la, 1, .8))      # une faute de frappe corrigee n'est pas une perte
            M = [x for x in T if not all(map(vu, mots(x)))]; meilleur = None
            for z in re.finditer(r"[^.:;!?\n()]+", sortie):
                I = list(re.finditer(r"(?:(?!\s*,|\s(?:et|and)\s).)+", z.group())); I = [(z.start()+i.start(), z.start()+i.end(), mots(i.group())) for i in I]; ok = [i for i, x in enumerate(I) if x[2] and x[2][-1] in S and (set(x[2]) <= S or not i)]
                if len(ok) >= 6 and len(ok) >= .5*len(I) and (not meilleur or len(ok) > len(meilleur[1])):
                    fin = ok[-1]+1
                    while fin < len(I) and len(sortie[I[fin][0]:I[fin][1]].split()) == 1 and I[fin][2] and not set(I[fin][2]) & ailleurs: fin += 1      # « ..., embout. » : un mot invente au bout
                    meilleur = I[ok[0]:fin], ok
            I = meilleur[0] if meilleur else []; double = [x for x in {tuple(i[2]) for i in I} if sum(tuple(i[2]) == x for i in I) > max(1, sum(tuple(mots(y)) == x for y in T))]
            if not M and not double: continue
            if I and all(set(i[2]) <= S or not set(i[2]) <= ailleurs for i in I[1:]):
                d, f = I[0][0], I[-1][1]; W = list(MOT.finditer(uni(sortie), d, I[0][1])); x = len(W)
                while x and (not plein(W[x-1].group()) or rac(W[x-1].group()) in S): x -= 1
                Z_ = {k_(m) for m in MOT.findall(T[0])}
                while x < len(W)-1 and not plein(W[x].group()) and k_(W[x].group()) not in Z_: x += 1      # « for my son without peanuts » : le « sans » d'avant la liste reste
                d = W[x].start() if x < len(W) else d; dans = set(mots(sortie[d:f])); dehors = set(mots(sortie[:d]+" . "+sortie[f:]))-ailleurs
                if any(m in dehors and m not in dans for x in T for m in mots(x)):              # rangee par rayons, ou commencee dans la phrase d'avant : la remettre entiere ici redirait tout, on ajoute seulement ce qui manque
                    continue
                e = re.match(r"\s*(?:,|et|and)?\s*etc\b(\.?)", sortie[f:]) if not re.search(r"\betc\b", source) else None
                L = recouper(T, {tuple(i[2]) for i in I}, mots) if "," not in brut else T; L = [brut] if devine(L, brut, lang) else L; sortie = sortie[:d].rstrip()+" "*(d > 0)+enumerer([soigner(x, lang, brut) for x in L], lang)+(e[1] if e else "")+sortie[f+(e.end() if e else 0):]
            elif M:                                                                             # une description redite en phrases (« summer tour » devenu « touring this summer ») n'a rien perdu : il faut un vrai trou, un tiers des termes, avant d'ajouter
                proche = lambda m: vu(m) or len(m) > 3 and any(z[:4] == m[:4] for z in la)
                if len(M := [x for x in M if not all(map(proche, mots(x)))]) >= len(T)/3 and False: sortie = manque(sortie, M, brut)
    except Exception: pass                                                                 # ce filet ne doit jamais faire perdre le texte
    return sortie

# ---------- les demandes redites ----------
VIDE = {"en": set("""a an the i you we i'm i'd i'll i've let's here am is are be been being to of so well ok okay oh yeah yes hey please pls just really very super totally absolutely definitely seriously way literally again also too
will would can could should must shall need needs want wants wanna gonna gotta have has having get gets got give gives make makes making made put puts add adds do does did create build let sure ensure certain remember said told mean listen look bro bruh dude man guys looks looking looked any me but wait actually whole damn fucking fuck shit much""".split()),
"fr": set("""un une le la les l' de du des d' au aux je tu on nous vous j' t' m' s' n' c' qu' me te se c'est c est es etre soit sera serait que alors donc bref ne n' bon ben bah ouais oui ok hein quoi voila stp svp merci plait vraiment tres trop super absolument surtout carrement grave encore aussi bien juste franchement serieux
serieusement puis veux veut voudrais voudrait aimerais aimerait souhaite faut faudrait dois doit doivent devra devrait peux peut pourrais pourrait ai as avoir aurais besoin fais fait faire faites mets met mettre mettez ajoute ajoutez ajouter donne donnez donner cree creer rends rendre repete dit oublie frere frr mec putain bordel merde wesh""".split())}      # ce qu'on peut changer dans une demande sans changer la demande ; « enleve », « garde », « plus », « moins », « tout » n'y sont pas
_PASSE = {"en": r"(?:(?:and|but|also|so|then|plus|oh|ok|okay|please|again|seriously|btw|yeah|anyway|now|once more|(?:like|as) i (?:already )?(?:said|told you)|i (?:already )?(?:said|told you|repeat|mean)(?: that)?|i'?m telling you(?: that)?|i keep saying(?: that)?|trust me|i swear|remember(?: that)?|don'?t forget(?: that| to)?|(?:please )?(?:make|be) sure(?: that| to)?|ensure(?: that)?)[ ,:]+)+",
"fr": r"(?:(?:et|mais|aussi|donc|puis|alors|bon|ah|oh|stp|svp|sinon|du coup|en tout cas|serieux|franchement|encore une fois|je (?:te |le |vous )?(?:l'ai )?(?:re)?(?:dis|dit|repete)(?: que)?|j'insiste|c'est important|je te jure(?: que)?|comme (?:je (?:t'|vous |l'|te l')?ai |deja )?dit|(?:n')?oublie(?:z)? pas(?: que| de)?|(?:fais|faites) en sorte (?:que|de)|assure[- ]toi (?:que|de)|surtout(?! pas))[ ,:]+)+"}
PASSE = {l: re.compile(r"\W*"+x) for l, x in _PASSE.items()}
MEMES = """big bigger large larger|fast faster quick quicker quickly|show see display|picture pictures photo photos image images pic pics|remove delete erase|start begin|finish complete|kids children|phone smartphone|movie film|funny hilarious|pretty beautiful|scary frightening|mistake error|buy purchase|shop store
gros grand grosse grande|rapide vite rapidement|montre montrer montrez voir affiche afficher|photo photos image images|enleve enlever enlevez supprime supprimer supprimez retire retirer retirez vire virer|commence commencer demarre demarrer|fini finir termine terminer|drole marrant rigolo|joli beau|enfants gosses gamins momes|telephone portable smartphone tel|faute erreur|argent fric thune"""
CANON = {m: g.split()[0] for g in MEMES.replace("\n", "|").split("|") for m in g.split()}      # peu de mots, et seulement ceux qui se valent dans une consigne : un doute, et les deux demandes restent
DEVANT = {"en": r"(?:i (?:really |just |also |still )*(?:want|need|wanna|would like|expect|don'?t want|don'?t need)|i'd like|we (?:want|need)|you (?:must|should|need to|have to|gotta)|(?:it|(?:the|my) (?:[a-z'-]+ ){1,3}?) ?(?:must|should|has to|have to|needs? to|shouldn'?t)|do not|don'?t|never|(?:make|add|put|remove|use|keep|give|show|write|send|change|delete|create|build|include|fix|move|paint|call|book|blur|find|skip|check|explain|start|tell|ask|plan)(?= (?:the|a|an|my|it|me|all|some|every|everything|anything|your|this|that|with|sure|no|two|three|\d)\b)|wait for|explain)",
"fr": r"(?:je (?:ne )?(?:veux|voudrais|souhaite)|j'(?:aimerais|ai besoin)|il (?:me |nous |te )?(?:faut|faudrait)|faut|tu (?:dois|devrais)|(?:ca|cela|(?:le|la|les|mon|ma|mes) (?:[a-z'-]+ ){1,3}?|l'(?:[a-z'-]+ ){1,3}?) ?(?:ne )?(?:doi(?:t|vent)|devrai(?:t|ent))|(?:mets|met|ajoute|enleve|fais|utilise|garde|change|ecris|donne|montre|cree|envoie|supprime|retire|evite|affiche|corrige|remplace|explique|dis|propose|demande|commence|trouve|signe)(?= (?:moi|le|la|les|l'|un|une|des|du|mon|ma|mes|ton|ta|tes|pas|tout|par|deux|trois|\d)\b|-)|n'oublie|ne (?:mets?|fais|touche|change|dis|parle|corrige))"}
MENE = re.compile(r"(?<![\w'])(?:let|lets|help|helps|watch|see|hear|make|makes|have|tell|ask|teach|laisse[rz]?|aide[rz]?|regarde[rz]?|vois|fais|dis|demande)(?: [\w']+){1,4}\s*$")      # « let the kids | make the cake » : la suite est ce qu'on les laisse faire
SUJET = {"en": r"(?:and|but|because|cause|so|then) (?:(?:if|when|i|you|he|she|it|they|we|there|nothing|no|at|for|on|every|my|the)(?!\w)|i'?m\b|it'?s\b)|(?:i|he|she|they|we) (?:hate|like|love|only|have|already|am|is|think|know|can|cant|can't) (?=(?:the|a|an|my|it|this|that|to|him|her|only|\d))|(?:and|but) (?:then|also|finally|lastly)(?!\w)|(?:my|the) [a-z'-]+ (?:is|are|was|has|says|wants|thinks|needs)(?!\w)|(?<=, )(?:no|without|nothing) ",
"fr": r"(?:et|mais|parce qu[e']|car|donc|puis) (?:(?:si|quand|je|tu|il|elle|on|ils|elles|nous|vous|ca|c'est|y a|rien|pas|a|au|pour|sur|dans|apres|chaque)(?!\w)|j'|qu')|(?:je|il|elle|on|ils) (?:deteste|aime|suis|est|a|peux|peut|sais|pense|dit) (?=(?:le|la|les|l'|un|une|mon|ma|ca|que|pas|en|a|\d))|j'ai (?=(?:le|la|les|un|une|deja|pas|\d))|(?:et|mais) (?:puis|aussi|enfin|apres|ensuite|(?:le|la|l'|les) ?(?:derniere?s?|autres?|premiere?s?))(?!\w)|(?:mon|ma|mes|le|la|les) [a-z'-]+ (?:est|sont|a|dit|veut|pense|mange)(?!\w)|(?<=, )(?:pas|sans|aucune?|rien) "}      # la ou une autre phrase commence, meme si ce n'est pas un ordre : l'ordre d'avant s'arrete la
LIE = set("that if when what because cause who which where whatever how why as to i you we they unless until while whether than of for with in on by of de du des avec dans sur par si que quand ce parce car ou qui comme pour de quoi ne pourquoi dont lorsque sauf the a le la les un une do don't dont not never didn't would pas je tu il elle on thing chose truc should must can could will may might shall can't cant won't wont shouldn't cannot let lets let's help gonna wanna gotta please doit doivent peut peux peuvent veux veut faut dois va vont devrait devraient stp svp faire laisse aide".split())      # apres eux, « i want » ou « mets » n'ouvre pas une nouvelle demande : « the color i want », « si je veux »
INTERDIT = re.compile(r"(?<![\w'])(?:don'?t|do not|doesn'?t|not|never|without|no|nobody|nothing|avoid|can'?t|cannot|shouldn'?t|mustn'?t|won'?t|isn'?t|pas|jamais|sans|aucune?|rien|evite[rz]?|interdit)(?!\w)")
PLAFOND = re.compile(r"(?<!\w)(?:(?:under|below|less than|(?:no|not) (?:more|longer) than|at most|maximum|max|maxi|up to|pas plus (?:de|que)|moins de|au plus|au maximum) (\d[\d.,:]*) ?([^\W\d_]+)?|(\d[\d.,:]*) ?([^\W\d_]+)?,? (?:maximum|max|maxi|at most|or less|tops|pas plus|au plus|grand max|au maximum|(?:not|no) more))(?!\w)")
RETOUR = re.compile(r"(?<![\w'])(?:actually|instead|never ?mind|nvm|scratch|forget (?:it|that|what)|changed my mind|on second thought|rather|nan|finalement|en fait|plutot|a la place|laisse tomber|annule|cancel|pardon|sorry|or maybe|ou alors)(?!\w)|(?<![\w'])(?:wait(?! (?:for|until|till))|attends?(?! (?:que|le|la|mon|ma)))(?!\w)(?<!can wait)(?<!to wait)(?<!will wait)|(?:^|[,.] ?)\W*(?:no|non)\s*(?:[,.!:]|$|wait|actually|attends?|en fait|plutot|make|mets)")
RENVOI = re.compile(r"(?<![\w'])(?:it|its|it's|(?:this|that|these|those)(?! (?!is|was|must|should|looks?|has|have|can|will|needs?|too)[a-z]{3,})|he|she|they|him|her|them|his|their|ones?|both|same|ca|cela|c'est|il|elle|ils|elles|lui|leur|celui|celle|ceux|celles|dessus|dedans|y|there|pareil)(?!\w)|\b(?:le|la|les) (?:mets?|fais|met|mettre|faire|voir|garde|veux)\b|-(?:le|la|les|lui|en|y)\b|(?:\b[jmtsln]'|\b(?:tu|il|elle|on|ils|elles|nous|vous|qui|y) )en\b|\ben (?:faire|faut|mettre|ajouter|avoir|veux|mets?)\b")
IMPERSONNEL = re.compile(r"\b(?:il (?:me |nous |te |vous )?(?:faut|faudrait|y a)|there (?:is|are|must|should))")
CADRE = {"en": re.compile(r"^\W*(?:(?:and|ok|now|then|next|also)[ ,]+)*(?:(?:for|on|in|about|regarding|concerning|as for) (?:(?:the|a|my) )*([\w-]+(?: [\w-]+)?)|(?:the|my) ([\w-]+(?: [\w-]+)?)\s*(?:[:.,]|$)|([\w-]+(?: [\w-]+)?) ?: )"),
    "fr": re.compile(r"^\W*(?:(?:et|ok|puis|maintenant|ensuite|sinon|bon|alors|apres|d'abord)[ ,]+)*(?:(?:(?:pour|sur|dans|concernant|cote|niveau|au niveau de|quant aux?|en ce qui concerne|a propos de) |(?:au niveau |a propos )(?:du|des|de l'|d') ?|pour l'|sur l'|dans l')(?:(?:le|la|les|un|une|mon|ma|mes|du|des) |l')*([\w-]+(?: [\w-]+)?)|(?:(?:le|la|les|mon|ma|mes) |l')([\w-]+(?: [\w-]+)?)\s*(?:[:.,]|$)|([\w-]+(?: [\w-]+)?) ?: )")}
PORTEE = set("for on in at when if during to from under before after until except by per between inside behind into through sur dans pour sous quand si pendant avant apres sauf chez vers a aux en par entre depuis jusqu'a contre devant derriere or ou than and et then puis".split())
AVANT = PORTEE-set("for to a aux and et or ou then puis pour en".split())                      # ce qui place une demande dans le temps ou l'espace ; « to », « for » ouvrent aussi « i want you to »
SEUL = re.compile(r"(?<!not )(?<!pas )\b(?:only|seulement|uniquement|rien que|(?:veux|mets|garde) que (?:du|des|de la|un|une)|(?<!i )(?<!we )just (?!make|put|add|want|need|like|do|get|give|keep|use|remove|write)|juste (?:un|une|le|la|les|l'|du|des|de))(?:\b|(?<=[ ']))")
FORMULE = re.compile(r"(?<![\w'])(?:i mean it|i'?m (?:dead |so |being |really )*serious|no joke|no kidding|for real|i insist|(?:that|it)'?s (?:really |very |super )*important|just to be clear|at all|du tout|je (?:ne )?(?:rigole|plaisante|deconne) pas|sans deconner|c'est (?:tres |vraiment |super |hyper )*important|j'insiste|hein|je (?:suis|suis tres) serieux)(?![\w'])")
CAUSE = r"because|cause|parce qu[e']|car|puisque"
SUITE = {l: re.compile(rf"\W*(?:and|et|or|ou|but|mais) (?!(?:{DEVANT[l]}|{x}))") for l, x in (("en", r"(?:i|you|he|she|it|we|they|there|if|when)(?!\w)"), ("fr", r"(?:je|tu|il|elle|on|nous|vous|ils|elles|ca|si|quand)(?!\w)|j'|c'est"))}      # « ecris le nom sur le gateau | et sur la boite » : ce bout ne tient pas debout sans ce qui precede
DET = r"(?:an?|the|my|your|his|her|our|their|this|that|some|two|three|une?|le|la|les|des|mon|ma|mes|ton|ta|tes|son|sa|ses|nos|vos|leurs?|deux|trois)"
CACHES = re.compile(rf"(?i)(?<![\w'’])(?:{DET} (?:[^\W\d_]+ )?(?:man|guys|dude|bro|can|well|look|build|fr[eè]re|mec|merde)|{DET} (?:mean|certain|whole|damn|bon|bonne|grave|juste)|(?:be|is|are|looks?) mean)(?![\w'’])")      # « a mean dog », « avec le mec » : ici ces mots disent quelque chose
ACCENTUES = set("être voilà très répète répété crée créer créez plaît à là sérieux sérieusement carrément".split())
FORTS = set("very super too way much so really extremely tres trop hyper vraiment carrement ultra".split())
ENCORE = re.compile(r"(?<!\w)(?:again|encore(?! une fois)|(?:de|a) nouveau|twice|once more)(?!\w)")
INSISTE = re.compile(r"(?:told|said|repeat|mean|telling|saying|remember|forget|sure|ensure|swear|trust|seriously|please|again|dis|dit|repete|insiste|important|jure|oublie|surtout|serieux|en sorte|encore une fois)")
VOULU = re.compile(rf"(?<!\w)(?:i|we|you|je|j|on|tu|il|want|need|must|should|has|have|needs?|veux|voudrais|faut|faudrait|doi(?:t|s|vent)|devrai(?:t|s|ent)|is|are|est|sont)(?!\w)")
FINIT = re.compile(r"\W*(?:because|cause|so that|since|car|parce|puisque|pour que|otherwise|except|sauf|unless|like|comme|genre|with|avec|which|qui|for|pour|on|sur|and that|et ca)(?!\w)")
def demandes(texte, lang):
    """Coupe le texte en demandes : aux points, et sans ponctuation la ou une demande reprend (« i want... », « mets... »). Mises bout a bout, elles redonnent le texte au caractere pres."""
    k = cle(texte).replace("’", "'"); P = []
    if len(k) != len(texte): return [(0, len(texte))] if texte else []
    for m in re.finditer(r"(?:[^.!?…\n;]|\.(?=\w))+(?:[.!?…;]+\s*|\n+\s*|$)", k):
        a, b = m.span(); C = [a]
        for y in re.finditer(rf"(?<=[\s,:])(?:{_PASSE[lang]})?(?<![\w'])(?:(?:{DEVANT[lang]})(?!\w)|(?:{SUJET[lang]}))", k[a:b]):
            c = a+y.start(); av = re.findall(r"[\w']+", k[C[-1]:c])
            if len(av) > 1 and (av[-1] not in LIE or re.search(r"[,:]\s*$", k[a:c])): C.append(c)
        P += list(zip(C, C[1:]+[b]))
    if P: P[0] = (0, P[0][1])
    return P if P and all(x[1] == y[0] for x, y in zip(P, P[1:])) and P[-1][1] == len(texte) else [(0, len(texte))] if texte else []
def germe(m): return CANON.get(m) or CANON.get(racine(m)) or tronc(racine(m))
def _montre(p, lang):
    """Un mot vide sans ses accents ou sans sa majuscule peut etre un vrai mot : « en dés », « gravé », « dû », « Will », « my man ». On le marque, pour qu'il compte."""
    vide = lambda w: cle(w) in VIDE[lang] or cle(w) in PORTEE
    p = CACHES.sub(lambda m: re.sub(r"[^\W\d_]+$", lambda w: w.group()+"zz", m.group()), p)
    return re.sub(r"[^\W\d_]+", lambda m: m.group()+"zz" if vide(m.group()) and (lang == "fr" and re.search(r"[éèêûùîô]", m.group().lower()) and m.group().lower() not in ACCENTUES | {"où", "après", "dès"} or re.fullmatch(r"[A-Z][a-z]+", m.group()) and re.search(r"[\w,] $", p[:m.start()]) and p[m.end():m.end()+1] not in ("'", "’")) else m.group(), p)
def dire(p, lang):
    """Ce qu'une demande dit, sans sa facon de le dire : nature, interdit, nombres, mots pleins dans l'ordre avec ce qui les introduit."""
    brut = FORMULE.sub(" ", re.sub(r"\[ ?_+ ?\]", " ", cle(_montre(p, lang)).replace("’", "'"))).strip(" ,"); brut = re.sub(r"\b(\w{4,})-(?:moi|nous|toi|lui|leur)\b", r"\1", brut) if lang == "fr" else brut; m = PASSE[lang].match(brut); k = brut[m.end():] if m else brut; tete = k
    k = PLAFOND.sub(lambda m: f" max{m[1] or m[3]} {m[2] or m[4] or ''} ", k); neg = bool(INTERDIT.search(k)); k = IMPERSONNEL.sub(" ", re.sub(r"\b(?:has|have|needs?|wants?|got|ought|supposed) to\b", " ", INTERDIT.sub(" ", k))); X = []; lien = ""; fort = set(); force = False
    for m in re.finditer(r"[^\W\d_]*\d[\w.,:]*(?<![.,:])|[^\W\d_]+(?:'(?:t|s|m|d|ll|re|ve)\b)?(?:-[^\W\d_]+)*(?:'(?=\w))?|[,:()]", k):
        w = m.group(); w = re.sub(r"'s$", "", w); force, f = w in FORTS, force
        if not w[0].isalnum():
            if lien in AVANT: X.append((lien, ".", lien))                                    # « white inside, ... » : rien ne le suit, c'est lui le detail
            lien = ","
        elif w in PORTEE: lien = w
        elif w in ("with", "avec", "like", "genre", "comme"): lien = lien if lien in PORTEE else w
        elif w in ("me", "you", "us") and lien in PORTEE-{"and", "or", "then", "than", "if", "when"}: X.append((w, lien, w)); lien = ""      # « send it to me », « to you »
        elif w in VIDE[lang] or lang == "fr" and w in ("a", "y") or w in ("my", "your", "mon", "ma", "mes", "ton", "ta", "tes") and not re.search(r"\b(?:le|un|ce) $", k[:m.start()]): lien = lien or "."
        else: X.append((germe(w), lien, w)); lien = ""; f and fort.add(germe(w))
    if lien in AVANT: X.append((lien, ".", lien))
    T = [x[0] for x in X]; nature = lambda k, n: any(x == n for _, x, _ in natures(k))
    if re.search(r"\?\s*$", p) and not re.match(r"\W*(?:(?:can|could|would|will) you|(?:est-ce que )?tu (?:peux|pourrais)|(?:peux|pourrais|pouvez|pourriez)[- ](?:tu|vous))", tete): g = "question"
    elif re.search(r"(?<!\w)(?:if|unless|when|si|quand|lorsque)(?!\w)", k): g = "condition"
    elif re.search(r"\b(?:you|it|they|we) (?:can|could|may|might)\b|\b(?:on peut|vous pouvez|ca peut)\b", k) and not re.match(r"\W*(?:can|could) you", tete): g = "permission"
    elif re.match(r"\W*(?:i (?:need to|have|must|got|should|will|told|had|was|made|did|think|added|changed|already|like|love)|i'll|i'm|i've|je (?:dois|vais|suis|pense|crois|sais)|j'ai (?!besoin)|on (?:a|est))\b", tete): g = "moi"
    elif re.match(rf"\W*{DEVANT[lang]}", tete) or re.search(r"\b(?:must|should|has to|have to|needs? to|doi(?:t|vent)|devrai(?:t|ent)|faut|please|stp|svp)\b", k): g = "ordre"
    elif re.search(r"(?<![\w'])(?:is|are|was|were|has|had|est|sont|etait|etaient|sera|ont|a deja|means?|likes?|said|dit|aime)(?!\w)", k): g = "fait"
    else: g = "ordre"
    nu = " ".join(re.findall(r"[\w']+", tete)) if g == "ordre" and not neg and not VOULU.search(tete) and not (m and INSISTE.search(m.group())) else ""      # « rince le riz », « the bell rings » : dit deux fois, c'est peut-etre une etape a refaire
    return {"dit": bool(neg or VOULU.search(tete) or re.match(rf"\W*{DEVANT[lang]}", tete)), "fort": fort, "encore": bool(ENCORE.search(tete)), "nu": nu, "T": T, "S": set(T), "X": X, "neg": neg, "N": {x for x in T if re.search(r"\d", x)}, "qui": set(re.findall(r"(?<!\w)(?<!\ble )(?<!\bun )(?<!\bce )(?:my|your|our|mon|ma|mes|ton|ta|tes|notre|nos|votre|vos)(?!\w)", brut)), "genre": g, "renvoi": bool(RENVOI.search(IMPERSONNEL.sub(" ", tete))) or not any(nature(x[2], "noun") or not natures(x[2]) and not x[2][0].isdigit() for x in X),
        "retour": bool(RETOUR.search(brut)), "seul": bool(SEUL.search(brut)) or bool(re.search(r"\b(?:not only|pas seulement|pas que)\b", brut)), "brut": brut, "cadre": bool(re.search(r":\s*$", p)), "texte": p, "noms": {k_(x) for x in re.findall(r"(?<=[\w,] )[A-Z]\w+", p)}}
def _valeurs(d):
    from revision import FAMILLE
    V = {}
    for _, _, w in d["X"]: 
        if w in FAMILLE: V.setdefault(FAMILLE[w], set()).add(w)
    return V
QUEUE = re.compile(rf"(?i)\s*,\s*|\s+(?=(?:with|avec|like|genre|comme|{CAUSE})(?!\w))")
def _tete(p, S, lang):
    """(debut, detail) : la ou « The logo must be bigger, like 200 pixels » a fini de dire S. « le logo sur mobile », « la porte de la maison », « une page tarifs » n'ont pas de detail a part : ce sont d'autres demandes."""
    for m in QUEUE.finditer(p):
        d = dire(p[:m.start()], lang)
        if d["S"] == S:
            q = p[m.end():].strip(); mot = (re.findall(r"[\w']+", cle(q)) or [""])[0]; return (d, q) if mot not in PORTEE or re.search(r"(?i)\b(?:too|also|aussi|even|même|meme)\b", q) else None
        if not d["S"] <= S: return None
    return None
def _couvre(D, i, j, rub, lang):
    """La demande i est-elle deja dite, en entier, par la demande j ? Au moindre doute : non, et les deux restent."""
    F, G = D[i], D[j]; a, b = min(i, j), max(i, j); entre = D[a+1:b]; voisins = not any(x["S"] for x in entre)
    if not F["S"] or not F["S"] <= G["S"] or F["retour"] or F["cadre"] or not F["qui"] <= G["qui"] or rub[i] != rub[j] and not {*rub[i], *rub[j]} <= F["S"] & G["S"]: return False
    if F["S"] != G["S"]:
        t = _tete(G["texte"], F["S"], lang); m = None if t or rub[i] != rub[j] else CADRE[lang].match(cle(G["texte"]).replace("’", "'"))
        if m and not m[2]: x = G["texte"][m.end():]; d = dire(x, lang); t = (d, "") if d["S"] == F["S"] else _tete(x, F["S"], lang)      # « for the website make the logo bigger », puis « make the logo bigger » en parlant toujours du site
        if not t: return False
        G = t[0]
    if G["retour"] or F["genre"] != G["genre"] or F["neg"] != G["neg"] or F["seul"] != G["seul"]: return False
    if F["dit"] and not G["dit"] and not any(x.startswith("max") for x in F["S"]): return False      # « the leg thing and the worm, you gotta do the worm » : l'ordre ne se fond pas dans une enumeration
    if F["fort"]-G["fort"] or F["encore"] != G["encore"] or F["nu"] and F["nu"] == G["nu"]: return False      # « tres chaude » ne se perd pas dans « chaude » ; « rince encore le riz » est une etape de plus
    l = [next((x[1] for x in Y["X"] if x[0] in F["S"]), "") for Y in (F, G)]
    if l[0] != l[1] and {*l} & AVANT: return False                                              # « before lunch call Tom », « after lunch call Tom »
    if (F["renvoi"] or G["renvoi"]) and not voisins: return False                                 # « it must be fast » : on ne sait pas de quoi il parle, sauf si les deux se suivent
    c = [x for x in G["T"] if x in F["S"]]
    if list(dict.fromkeys(c)) != list(dict.fromkeys(F["T"])):                                    # « envoie Marc a Julie » et « envoie Julie a Marc » ont les memes mots ; « une cuisine moderne » et « la cuisine doit etre moderne » aussi
        borne = any(x[:3] == "max" and x[3:4].isdigit() for x in F["S"])                      # « pas plus de 300 euros pour le carrelage » et « le carrelage, 300 euros maximum »
        if len(F["S"]) > 3 or F["neg"] or F["noms"] or G["noms"] or not borne and any(x[1] in PORTEE for x in F["X"][1:]+[y for y in G["X"][1:] if y[0] in F["S"]]) or not borne and not any(n == "adj" for x in F["X"] for _, n, _ in natures(x[2])): return False
        if borne: return not any(x[1] in PORTEE-{"pour", "for", "on", "sur"} for x in F["X"][1:]+G["X"][1:])
    if [x[1] for x in F["X"][1:] if x[1] in PORTEE] != [x[1] for x in G["X"][1:] if x[1] in PORTEE and x[0] in F["S"]]: return False      # « avant le film » et « apres le film »
    V = _valeurs(F)
    for m in entre:                                                                          # entre les deux, quelqu'un a change d'avis : la repetition est alors la vraie reponse
        if m["retour"] and (len(m["S"]) < 3 or m["renvoi"] or m["S"] & F["S"]) or any(set(v) != V[f] for f, v in _valeurs(m).items() if f in V): return False
        if m["S"] & F["S"] and m["genre"] in ("ordre", F["genre"]) and (m["neg"] != F["neg"] or F["N"] and m["N"] and m["N"] != F["N"] or {"remove", "enleve"} & (m["S"] ^ F["S"])): return False
    return True
def _rubriques(texte, P, lang):
    """De quoi parle-t-on a ce moment : « pour le site ... », « the flyer: ... ». Le meme ordre sous deux rubriques fait deux demandes."""
    R = []; r = ()
    for a, b in P:
        m = CADRE[lang].match(cle(texte[a:b]).replace("’", "'"))
        if m: r = tuple(germe(x) for x in (m[1] or m[2] or m[3]).split()[:2] if x not in VIDE["en"] | VIDE["fr"]) or r
        R.append(r)
    return R
def _trier(texte, lang):
    """(morceaux, fiches, {i: j} dit en entier par j, {i: (j, detail)} dont seul le detail est nouveau)."""
    P = demandes(texte, lang); D = [dire(texte[a:b], lang) for a, b in P]; charger([x[2] for d in D for x in d["X"]]); rub = _rubriques(texte, P, lang); perdu = {}; colle = {}; n = len(P); zones = etendues(texte)
    libre = lambda i: i not in perdu and i not in colle and D[i]["S"] and not any(a < P[i][1] and P[i][0] < b for a, b in zones) and not re.search(r"\bLISTE?-\d|[«»\"“”]|\[[^\]_]*\]", texte[P[i][0]:P[i][1]]) and texte[:P[i][0]].count('"') % 2 == 0 and texte[:P[i][0]].count("«") <= texte[:P[i][0]].count("»")
    def tient(i, j):                                                                         # la phrase d'apres s'appuie-t-elle sur celle qu'on enleve ?
        s = next((x for x in range(i+1, n) if x not in perdu and D[x]["brut"]), None)
        if i and not re.search(r"[.!?…;:\n]\s*$", texte[P[i-1][0]:P[i-1][1]]) and MENE.search(D[i-1]["brut"]) and not re.match(r"(?:and|but|then|so|et|mais|puis|donc) ", D[i]["brut"]): return False
        if i+1 < n and not re.search(r"[.!?…;\n]\s*$", texte[P[i][0]:P[i][1]]) and SUITE[lang].match(D[i+1]["brut"]): return False
        if len(D[i]["S"]) == 1 and not D[i]["neg"] and not re.match(rf"\W*(?:{DEVANT[lang]})", PASSE[lang].sub("", D[i]["brut"])) or i+1 < n and not re.search(r"[.!?…,;:\n]\s*$", texte[P[i][0]:P[i][1]]) and re.match(r"\W*(?:don'?t|do not|never|ne|n'|must|should)(?![\w'])", D[i+1]["brut"]): return False      # « the doors don't open » : « the doors » est un sujet, pas une demande
        if s is None or s == j: return True
        k = IMPERSONNEL.sub(" ", PASSE[lang].sub("", D[s]["brut"])); return not FINIT.match(D[s]["brut"]) and (not RENVOI.search(" ".join(k.split()[:3])) or re.match(r"\W*(?:puis |then )?(?:the|my|les?|la|l'|mon|ma|mes) ?[a-z-]{3,} (?!(?:la|les?) )", k) or not any(D[x]["S"] for x in range(j+1, i) if x not in perdu) and j < i)
    for b in range(1, n):
        for a in range(b):
            if not libre(a) or not libre(b) or not D[a]["S"] & D[b]["S"]: continue
            i, j = (b, a) if _couvre(D, b, a, rub, lang) else (a, b) if _couvre(D, a, b, rub, lang) else (None, None)
            if i is not None:
                if tient(i, j) and j not in {y for x, y in colle.items()}: perdu[i] = j
                continue
            S = D[a]["S"] & D[b]["S"]; x, y = texte[P[a][0]:P[a][1]].strip(), texte[P[b][0]:P[b][1]].strip()
            if len(S) < 2 or D[a]["genre"] != "ordre" or D[b]["genre"] != "ordre" or a in {v[0] for v in colle.values()}: continue
            u, v = _tete(x.rstrip(" .!…;,"), S, lang), _tete(y.rstrip(" .!…;,"), S, lang)
            if u and v:                                                                      # « like 200 pixels » puis « like 300 pixels » : le second remplace peut-etre le premier, on ne les met pas bout a bout
                e, h = dire(u[1], lang), dire(v[1], lang)
                if e["S"] & h["S"] or e["N"] and h["N"] or _valeurs(e).keys() & _valeurs(h).keys(): continue
            if v and (u or D[a]["S"] == S) and dire(v[1], lang)["S"] and not RENVOI.search(cle(v[1])) and not INTERDIT.search(cle(v[1])) and not re.search(rf"(?<![\w'])(?:{DEVANT[lang]}|{SUJET[lang]}|{CAUSE})", cle(v[1])):      # chacune a son detail : le second rejoint la premiere
                L = list(D); L[a] = u[0] if u else D[a]; L[b] = v[0]
                if _couvre(L, b, a, rub, lang) and tient(b, a): colle[b] = (a, v[1])
    return P, D, perdu, colle
FOURNI = re.compile(r"(?i)\b(?:tradui\w*|translat\w+|orthographe|proofread\w*|spell ?check|transcri\w+|recopie\w*|mot pour mot|word for word|verbatim|count (?:the|how)|compte[rz]? (?:les|le|combien)|twice|(?:two|three|four|five|ten|\d+) times|(?:deux|trois|quatre|cinq|dix|\d+) fois)\b")      # le texte est alors la matiere du travail : ses redites comptent
def alleger(texte, lang):
    """(texte ou chaque demande n'est dite qu'une fois, [{"garde": phrase, "retire": [phrases], "ajoute": [details]}]). Rien de nouveau ne disparait : une phrase ne part que si une autre dit deja tous ses mots, et son detail rejoint la premiere."""
    if len(texte.split()) < 12 or "```" in texte or re.search(r"(?m)^[ \t]*(?:\d{1,2}[.)]|[-*•])[ \t]+", texte) or FOURNI.search(texte): return texte, []
    P, D, perdu, colle = _trier(texte, lang)
    if not perdu and not colle: return texte, []
    R = {}; bout = {}; M = [texte[a:b] for a, b in P]; brut = list(M)
    fin = lambda i: fin(perdu[i]) if i in perdu else i
    for i, j in perdu.items(): R.setdefault(fin(j), {"garde": brut[fin(j)].strip(), "retire": [], "ajoute": []})["retire"].append(brut[i].strip())
    for i, (j, q) in colle.items(): r = R.setdefault(j, {"garde": brut[j].strip(), "retire": [], "ajoute": []}); r["retire"].append(brut[i].strip()); r["ajoute"].append(q); bout.setdefault(j, []).append(q)
    for j, Q in bout.items():
        c = M[j].rstrip(); z = c.rstrip(" .!…;,")
        for q in Q: w = q.split()[0].lower(); z += (" and " if lang == "en" else " et ")+q[len(w):].lstrip() if w in ("with", "avec") and re.search(rf"(?i)\b{w}\b", z) else ", "+q      # « avec une fenetre » puis « avec un ilot » : un seul « avec »
        f = c[len(c.rstrip(" .!…;,")):]; M[j] = z+(f or ("," if "".join(M[j+1:]).strip() else ""))+M[j][len(c):]
    s = ""; maj = False
    for i, x in enumerate(M):
        if i in perdu or i in colle:
            f = re.search(r"[.!?…;]+\s*$|\n\s*$", x); debut = not s.strip() or bool(re.search(r"[.!?…;]\s*$|\n\s*$", s))
            if f and not debut: s = s.rstrip(" ,:")+f.group()                                   # la phrase s'arretait la : son point revient a ce qui precede
            elif not f and debut: maj = x.strip()[:1].isupper() or maj
            continue
        if maj: x = re.sub(r"(?i)^\W*(?:and|et|but|mais|also|then|puis)[ ,]+", "", x); x = x[:1].upper()+x[1:]; maj = False
        s += x
    return s.rstrip(" ,") if s.strip() else texte, [R[k] for k in sorted(R)] if s.strip() else []
def repetitions(texte, lang):
    """Les phrases qui redemandent la meme chose : [{"phrases": [...], "forte": i, "nouveau": {i: [mots absents de la forte]}}]. Rien n'est retire ici : alleger() le fait."""
    P, D, perdu, colle = _trier(texte, lang); fin = lambda i: fin(perdu[i]) if i in perdu else fin(colle[i][0]) if i in colle else i; G = {}
    for i in sorted({*perdu, *colle}): G.setdefault(fin(i), []).append(i)
    R = []
    for f, L in sorted(G.items()): g = sorted([f, *L]); R.append({"phrases": [texte[P[i][0]:P[i][1]].strip() for i in g], "forte": g.index(f), "nouveau": {g.index(i): sorted(x[2] for x in D[i]["X"] if x[0] not in D[f]["S"]) for i in L if D[i]["S"]-D[f]["S"]}})
    return R
