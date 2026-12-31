"""Le directeur (26/12, apres le ratissage) : l'ancien Masterclass collait le meme paragraphe a deux demandes differentes, et disait « sans reproche » a quelqu'un qui voulait etre ferme.
Celui-ci lit la demande et les conseils de la carte, et garde seulement ceux qui aident ICI. Essaye puis retire le 26/12 : le laisser ecrire ses propres phrases. Il inventait (« propose une autre date » a quelqu'un qui voulait dire non)."""
import re; from functools import lru_cache; from pathlib import Path
from analyse import cle
SYST = {"fr": """Une personne va envoyer une demande à une IA très forte. On te donne cette demande, puis des conseils de métier numérotés. Tu choisis ceux qui iront avec elle.
Garde un conseil seulement s'il améliore CE résultat-ci. Écarte-le s'il parle d'autre chose, s'il répète la demande, ou s'il va contre elle : « sois ferme » écarte « sans reproche », « dis juste non » écarte « donne envie de répondre », « rétrécis la salle » écarte ce qui parle des commandes. Écarte-le aussi s'il change le découpage, le ton ou la longueur demandés, ou s'il donne déjà la réponse.
Réponds seulement par les numéros gardés. Si aucun ne va, réponds 0.""",
"en": """A person is about to send a request to a very strong AI. You get this request, then numbered craft advice. You choose what goes with it.
Keep a piece of advice only if it improves THIS result. Drop it if it is about something else, repeats the request, or goes against it: "be firm" drops "no blame", "just say no" drops "make them want to answer", "shrink the room" drops what is about controls. Also drop it if it changes the structure, tone or length requested, or already gives the answer.
Answer only with the numbers you keep. If none fits, answer 0."""}
EX = {"fr": [
("Écris à mon voisin que sa musique me réveille toutes les nuits depuis un mois. Sois ferme, je lui ai déjà demandé deux fois gentiment.",
 ["Le message doit donner envie de répondre : court, clair, avec une seule demande facile à accepter.", "Garde ma façon de parler.", "Dis le fait, puis ce que je voudrais, sans reproche caché ni excuse en trop.", "Donne le message prêt à envoyer, sans l'expliquer."],
 "2 4"),
("Dans mon jeu, rétrécis la gare : elle est immense alors qu'on y joue à quatre. Garde l'horloge.",
 ["L'action principale doit être agréable dès la première seconde, avant tout décor et tout menu.", "Soigne la prise en main : réponse immédiate, légère accélération.", "La difficulté monte par vagues, avec des respirations.", "Le jeu doit tourner à la même vitesse sur toutes les machines (delta time)."],
 "0"),
("Il me faut un site pour mon salon de toilettage, sombre et élégant, avec les tarifs bien visibles.",
 ["Le premier écran doit suffire : ce que c'est, l'ambiance, et une seule action, facile à retrouver partout.", "Choisis une vraie direction visuelle, tirée du métier et du lieu : trois couleurs au plus.", "Évite ce qui trahit une page faite à la chaîne : trois cartes identiques, faux avis, chiffres inventés.", "Tout ce qui se clique doit vraiment marcher, sur téléphone d'abord."],
 "1 2 3 4"),
("Je veux réviser la Révolution française, mon contrôle est vendredi. Les dates, je les connais ; ce sont les causes que je mélange.",
 ["Pars de zéro, une idée à la fois : d'abord un exemple concret, ensuite la règle.", "Choisis pour moi l'essentiel au lieu de tout couvrir.", "Montre le piège où presque tout le monde tombe.", "Ton normal, sans me parler comme à un petit."],
 "2 3 4"),
("Le bouton de sauvegarde efface le fichier au lieu de l'enregistrer. Répare ça avant tout le reste.",
 ["Trouve la cause avant de changer quoi que ce soit, puis fais la plus petite correction possible.", "Ne masque pas l'erreur : explique en une phrase pourquoi elle arrive.", "Ne profite pas de la correction pour réécrire le reste."],
 "1 2 3"),
], "en": [
("Write to my neighbor that his music has woken me up every night for a month. Be firm, I already asked twice nicely.",
 ["The message must make them want to answer: short, clear, with one request that is easy to accept.", "Keep my way of speaking.", "State the fact, then what I would like, with no hidden blame.", "Give the message ready to send, without explaining it."],
 "2 4"),
("In my game, shrink the train station: it is huge although only four of us play in it. Keep the clock.",
 ["The main action must feel good from the very first second, before any scenery and any menu.", "Get the controls right: instant response, a slight acceleration.", "Difficulty rises in waves, with breathing room.", "The game must run at the same speed on every machine (delta time)."],
 "0"),
("I need a website for my dog grooming salon, dark and elegant, with prices easy to see.",
 ["The first screen must be enough: what it is, the mood, and a single action.", "Choose a real visual direction, drawn from the trade and the place: three colours at most.", "Avoid what gives away a mass-produced page: three identical cards, fake reviews, invented figures.", "Everything clickable must really work, on phones first."],
 "1 2 3 4"),
("I want to revise the French Revolution, my test is on Friday. I know the dates; it is the causes I mix up.",
 ["Start from zero, one idea at a time: first a concrete example, then the rule.", "Choose the essentials for me instead of covering everything.", "Show the trap almost everyone falls into.", "Normal tone, do not talk to me like a child."],
 "2 3 4"),
("The save button deletes the file instead of saving it. Fix that before anything else.",
 ["Find the cause before changing anything, then make the smallest possible fix.", "Do not hide the error: explain in one sentence why it happens.", "Do not use the fix as an excuse to rewrite the rest."],
 "1 2 3"),
]}
TITRE = {"fr": ("Demande :", "Conseils :"), "en": ("Request:", "Advice:")}
FORME = r'''root ::= "0" | d (" " d)*
d ::= [1-9]'''
def couper(p): return [x for x in re.split(r"(?<=[.!]) (?=[A-ZÀÉÊÇŒ])", p) if x.strip()]
def poser(d, L, lang): a, b = TITRE[lang]; return f"{a} {d}\n\n{b}\n"+"\n".join(f"{i+1}. {x}" for i, x in enumerate(L))
# le ton demande, pas le mot : « mon directeur », « la ferme », « le magasin ferme lundi », « a law firm » ne demandent pas d'etre sec ; « pas trop ferme » demande le contraire
_TON = r"(?:sois|soyez|reste|rester|etre|ton|poli|polie|mais|un peu|tres|bien|assez|plus|message|mail|sms|lettre|reponse|mot|courrier)"; _TONE = r"(?:be|being|stay|remain|sound|but|polite and|keep it|make it|tone)"
FERME = re.compile(_TON+r" (?:tres |bien |assez |plus |un peu |vraiment |poli mais |court et )?(?:fermes?|sec|seche|directe?|franche?)\b(?! (?:du|de la|des|au|a la|vers))|\b(?:sois|soyez|reste|ton|message) (?:tres |bien |assez |plus )?(?:froide?|severe|strict|dure?)\b|\b(?:fermement|sechement|juste non|exig\w+|(?:me|nous|etre|sois|soit|soyons) rembours\w*|remboursement|refund|blunt(?:ly)?|firmly|just say no)\b|\b"+_TONE+r" (?:very |really |more |polite but |a bit |short and )?(?:firm|direct|harsh|stern|strict)\b|\b(?:very|really|more|quite) (?:firm|direct|harsh|stern|strict)(?= (?:but|and|tone|e-?mail|message|letter|reply|reminder|answer)\b| ?[.,;!]| ?$)|\ba firm (?:but|and|tone|e-?mail|message|letter|reply|reminder|answer|no)\b")
MOU = re.compile(r"\b(?:pas|sans|jamais|moins|not|never|\w+n't|without)(?: (?:trop|si|etre|un|be|being|too|so|sound|that))*(?: (?:tres|very))? ?$")
def veut_ferme(d):
    t = cle(re.sub(r"(?i)fermé", "clos", d))
    return any(not MOU.search(t[:m.start()]+re.sub(r"\S+$", "", m[0])) for m in FERME.finditer(t))
DOUX = re.compile(r"\b(?:sans reproche|envie de repondre|mal pris|no hidden blame|want to answer|taken the wrong way|misread)\b")
GENTIL = re.compile(r"\b(?:gentiment|gentil(?:le)?s?|nicely|kindly|be nice|reste\w* cool|stay cool|poliment|politely|sympa(?:thique)?|en douceur|gently|sans (?:le |la |les )?(?:vexer|froisser|blesser))\b")
DUR = re.compile(r"\b(?:fermes?|fermement|firm(?:ly)?|decision (?:prise|made)|sans excuse|no apolog\w*|exige\w*|insist\w*|consequences?|menace\w*|mise en demeure|non negociable|non-negotiable)\b")      # « dis-le gentiment » : rien qui durcisse le ton
# un conseil qui contredit un mot net de la demande, quoi qu'en dise l'IA : « ne corrige rien pour l'instant » et « fais la plus petite correction »
_NON = r"(?:\b(?:sans|pas d[e']|aucune?|zero|no|without|not? any)\b ?(?:une? |any )?)"
CONTRE = [(re.compile(a), re.compile(b)) for a, b in (
    (r"(?:^|[.,;:!?(] ?|\b(?:mais|et|surtout|stp|svp|donc|alors|puis|juste|et toi|merci de) )(?:ne|n') ?(?:corrig\w+|repar\w+|chang\w+|modifi\w+|touch\w+) (?:a )?(?:encore |surtout )?(?:rien|pas)\b(?! (?:d'autre|au|aux|le|la|les|l'|a|autre|mon|ma|mes|son|sa|ses|ce|cette|ces|leurs?|notre|nos|de|d'|du|des|un|une|tout|trop|sur|dans)\b)|\bne (?:rien|pas) (?:corriger|reparer|changer|modifier|toucher)(?: pour l'instant)?(?=[ ]*(?:[.,;!]|$))|\bsans (?:rien )?(?:corriger|reparer|changer|modifier|toucher)(?: a)?(?: rien)?(?: pour l'instant)?(?=[ ]*(?:[.,;!]|$))|\b(?:do not|don't) (?:fix|change|touch|repair|edit) (?:it|anything|this|the code)(?: yet| for now)?(?=[ ]*(?:[.,;!]|$))|\bwithout (?:fixing|changing) (?:it|anything)\b", r"\b(?:correction|corrige|smallest|fix)\b"),
    (r"\bsans (?:m'|t'|vous |nous |s')?excus\w+|\bne (?:m'|nous |t')excuse pas|\b(?:don't|do not|without|no|not) (?:apologi\w+|apology)", r"\b(?:excuse|apology)\b"),
    (r"\b(?:une|deux|trois|[1-9]|one|two|three)(?: |-)(?:full )?pages?\b(?! (?:web|html|insta\w*|facebook))", r"\b(?:demi-page|half a page)\b"),
    (r"\b(?:1[2-9]|[2-9]\d|vingt|trente|cinquante|twenty|thirty|fifty) (?:\w+ )?(?:idees de )?(?:noms?|names?|pseudos?|slogans?)\b", r"\bdizaine de noms|\b(?:ten|dozen)(?: or so)? names\b|\bnames at most\b"),
    (r"\b(?:en couleurs|en plusieurs couleurs|multicolore|tres colore|in (?:full )?colou?rs?|full[- ]colou?r|multicolou?red|very colou?rful)\b", r"\bune seule couleur|\ba single colou?r\b"),
    (r"\b(?:tres|hyper|ultra|super) detaillee?s?\b|\b(?:very|highly|super|extremely) detailed\b", r"\bdetails fins\b|\bfine details?\b"),
    (_NON+r"(?:blagues?|humour|jokes?|humou?r)\b", r"\b(?:blague|joke)\b"))]
# ce que la personne refuse (« sans hashtag ni emoji », « no text », « qui ne rime pas ») et les mots des cartes qui en parlent. Un refus partiel (« pas trop de texte », « sans texte sur le fond ») ne retire rien
PROCHES = [(re.compile(rf"(?:{a})\b"), re.compile(rf"\b(?:{b})\b")) for a, b in (
    (r"hash ?-?tags?|mots?[- ]dieses?", r"hash ?tags?|mots?[- ]dieses?"), (r"emojis?|emoticones?|smileys?|emoticons?", r"emojis?|smileys?"),
    (r"textes?|mots?|ecritures?|text|words?|writing|lettering", r"peu de mots|tout texte|un texte doit venir|few words|all text|text has to go"),
    (r"dialogues?|repliques?|dialogs?|spoken lines?", r"repliques?|dialogues?|personnages parlent|line of dialogue|characters speak"),
    (r"formules?|formulas?|formulae", r"formules dans|une formule|the formulas|a formula"), (r"rimes?|rhym(?:es?|ing)", r"rimes?|rhymes?"),
    (r"couleurs?|colou?rs?", r"trois couleurs|three colou?rs|quelle couleur|what colou?r"), (r"titres?|titles?|headings?", r"titres?|titles?|headings?"),
    (r"sous-?titres?|subtitles?|captions?", r"sous-titres?|subtitles?"), (r"musiques?|music", r"musique|music"), (r"boutons?|buttons?", r"boutons?|buttons?"), (r"refrains?|chorus(?:es)?", r"refrain|chorus"))]
_SANS = re.compile(r"\b(?:sans|pas d[e']|jamais d[e']|aucune?|zero|no|without)\b ?|\b(?:don'?t|do not|doesn't|not) (?:use|add|put|want|need|include|have)\b ?|\bnot any\b ?")
_DET = r"(?:(?:aucune?|une?|any|an?|seule?|single|le moindre|la moindre|d[e'](?! ?(?:trop|plus))|no) ?)*"; _LIEN = re.compile(r" ?(?:, ?(?:ni |or |nor |no |sans |et |and )?|(?:et sans|and no|and without|et pas de|ni|et|ou|and|or|nor) )(?:de |d')?"+_DET)
_FIN = re.compile(r" ?(?:$|[.,;:!?)\n]|(?:pour|for|mais|but|et|and|ni|nor|or|ou|du tout|dessus|dedans|at all|on it|in it|please|pls|plz|stp|svp|s'il|merci|thanks|about|a propos|just|juste|que|only)\b)")
def refus(d):
    """Les familles de PROCHES que la demande refuse en entier."""
    R = set()
    for m in _SANS.finditer(d):
        if re.search(r"(?:\b(?:a|ai|as|avons|avez|ont|is|are|have|has|had|got|there's|i've) (?:encore |toujours |still |yet )?)$", d[:m.start()]): continue      # « il n'y a pas de titre, trouve-en un » : un etat, pas un refus
        i = m.end()+len(re.match(_DET, d[m.end():])[0]); T = set()
        if y := re.match(r"[a-z-]+ (?=(?:ni|nor|or) )", d[i:]): i += 0 if any(a.match(d, i) for a, _ in PROCHES) else _LIEN.match(d, i+y.end()-1).end()-i      # « sans photo ni emoji »
        while x := next(((k, y) for k, (a, _) in enumerate(PROCHES) if (y := a.match(d, i))), None):
            i = x[1].end(); T.add(x[0]); fin = _FIN.match(d, i)
            if not fin: T.discard(x[0])                                                      # « sans texte sur le fond » : seulement la
            if not (y := _LIEN.match(d, i)): break
            i = y.end()
        R |= T
    if re.search(r"\b(?:ne rime(?:nt)? (?:pas|jamais)|non rimee?s?|vers libres?|(?:doesn't|don't|does not|do not|not|never) (?:have to )?rhyme|free verse|unrhymed)\b", d) and not re.search(r"\b(?:quand|si|when|if|why|pourquoi)\b[^.!?]{0,30}\brim|\b(?:why|when|if)\b[^.!?]{0,30}rhyme", d): R.add(5)
    return R
def contredit(demande, conseil):
    d, c = cle(demande), cle(conseil); X = CONTRE[1:] if re.search(r"(?<!ne )(?<!don't )(?<!not )(?<!je )(?<!i'll )\b(?:corrige|repare|fix)\b", d) else CONTRE      # « corrige le bug, ne change rien » demande bien une correction
    d = d.replace("’", "'"); return any(a.search(d) and b.search(c) for a, b in X) or any(PROCHES[k][1].search(c) for k in refus(d))
# Une phrase de carte ne vaut pas toujours pour toutes les demandes de sa case : « series, repetitions, repos » donne a quelqu'un qui apprend a faire un creneau, le mur a percer pour un costume en mousse (vraie IA, 27/12).
# Chaque phrase qui ne sert que dans certains cas le dit donc dans savoir/cartes.txt (si, sauf), et des phrases « p: » attendent leur cas precis. L'IA ne voit que ce qui peut servir ; le code ne se fie pas a elle pour ecarter le reste.
S = Path(__file__).resolve().parent.parent/"savoir"; _R = []
_REFUS = re.compile(r"(?:\b(?:(?:pas|jamais|plus) (?:de |d'|un |une |du |des )|sans (?:de |d'|aucune? |les? |la |une? )?|aucune? |ni (?:de |d')?|no |without (?:any |an? |the )?|not (?:any |an? |the ))|n't (?:want|need|use|add|like|have|include) (?:any |an? )?)$")
def regles():
    """({phrase: (si, sauf)}, {phrase c: [phrases p]}), lues une fois. Les conditions, ecrites dans le fichier francais, valent pour les deux langues : les phrases y ont le meme numero."""
    if not _R:
        N = {}; K = {}; C = {}; P = {}
        for lang in ("fr", "en"):
            n = None
            for l in (S/("en/cartes.txt" if lang == "en" else "cartes.txt")).read_text(encoding="utf8").splitlines():
                if l.startswith("@"): n = l[1:].split("|")[0].strip(); K[lang, n] = []; C[lang, n] = []
                elif l.startswith("$"): a, b = l[1:].split(" ", 1); N[a] = b
                elif l[:2] in ("c:", "m:"): K[lang, n] += couper(l[2:].strip())
                elif l.startswith("p:"): C[lang, n].append(l[2:].strip())
                elif (x := re.match(r"(si|sauf) ([\d ]+): (.+)", l)):
                    for i in x[2].split(): P.setdefault((n, int(i)), {}).setdefault(x[1], []).append(x[3])
        def lire(L):
            while (s := "|".join(L)) != (s := re.sub(r"\{([A-Z]+)\}", lambda x: "(?:"+N[x[1]]+")", s)): L = [s]
            return s
        D = {k: (lire(v.get("si", [])), lire(v.get("sauf", []))) for k, v in P.items()}
        _R.append(({y: D[n, i] for (l, n), L in K.items() for i, y in enumerate(L+C[l, n], 1) if (n, i) in D}, {L[0]: C[k] for k, L in K.items() if L}))
    return _R[0]
_lu = lru_cache(None)(re.compile)                                                         # seulement les conditions de la carte choisie : les preparer toutes prendrait une seconde
def _oui(r, d): return any(not _REFUS.search(d[max(0, m.start()-24):m.start()]) for m in r.finditer(d))      # « pas de batterie », « no title » : le mot refuse ne donne pas raison a la phrase
def hors_cas(demande, conseil):
    si, sauf = regles()[0].get(conseil, ("", "")); d = cle(demande).replace("’", "'")
    return bool(si and not _oui(_lu(si), d) or sauf and _lu(sauf).search(d))
def precis(demande, conseils):
    """Les phrases ecrites pour ce cas-ci, s'il y en a : les plus utiles, donc proposees en premier."""
    return [y for x in conseils[:1] for y in regles()[1].get(couper(x)[0] if couper(x) else "", []) if not hors_cas(demande, y)]
def tamiser(demande, conseils):
    """Les conseils d'une carte qui peuvent servir a cette demande. Sans IA."""
    return [y for y in [*precis(demande, conseils), *(y for x in conseils for y in couper(x) if not hors_cas(demande, y))] if not contredit(demande, y)]
# deux demandes sans rapport dans un message : « ne reecris pas le reste » venait juste apres le toast de fiancailles, alors qu'il parlait du logiciel qui plante (vraie IA, 27/12)
# « aussi », « sinon », « also » ne suffisent pas : « un site pour ma boulangerie. Also add a logo » est une seule demande. Il faut que la personne le dise (« rien a voir », « two separate requests »), ou qu'elle numerote les deux
_SEPARE = re.compile(r"(?i)\b(?:rien [àa] voir|sans (?:aucun )?rapport|(?:deux|2) (?:demandes|questions|choses|sujets|besoins)(?: (?:bien |tr[èe]s |compl[èe]tement )?(?:distinct|diff[ée]rent|s[ée]par|ind[ée]pendant)\w*)|unrelated|on a different note|(?:two|2) (?:(?:completely |totally )?(?:separate|different|unrelated|distinct)) (?:\w+ )?(?:requests?|questions?|things?|topics?|tasks?))\b")
_RANG = re.compile(r"(?i)(?:^|(?<=[.!?:;\n] ))(?:(?:first|second)(?:ly)?,|[12][).] |(?:et )?(?:premi[èe]rement|deuxi[èe]mement|d'une part|d'autre part)\b|(?:la|the) (?:premi[èe]re|deuxi[èe]me|seconde|first|second)(?: (?:demande|request|one))? (?:concerne|est|is|:))")
_COUPE = re.compile(_RANG.pattern[:-1]+r"|(?:(?:and |et )?(?:rien [àa] voir|sans (?:aucun )?rapport|unrelated|separately|on a different note|autre chose|second(?:ly)?)\b))")
POUR = {"fr": ("Sur la première demande : ", "Sur la seconde : "), "en": ("On the first request: ", "On the second one: ")}
def deux(demande, c, lang):
    """(rang de la demande que vise la carte c, ""), ou None. Seulement si la personne separe elle-meme ses deux demandes et si les deux moities relevent, sans IA, de deux metiers differents. L'autre demande ne recoit rien : personne n'a verifie que sa carte est la bonne."""
    B = [m.start() for m in _COUPE.finditer(demande)]
    if len(B) == 1 and B[0] > 25: B = [0]+B
    if len(B) == 3 and B[0] < 5 and B[1]-B[0] < 45: B = B[1:]
    if len(B) != 2 or min(B[1]-B[0], len(demande)-B[1]) < 25: return None
    if not _SEPARE.search(demande) and not all(_RANG.match(demande, b) for b in B): return None
    import maitre
    K = [maitre.carte(_COUPE.sub("", x).strip(" ,:;."), lang) for x in (demande[B[0]:B[1]], demande[B[1]:])]
    if not all(K) or K[0]["nom"] == K[1]["nom"] or {"retouche", "avis"} & {k["nom"] for k in K}: return None
    i = next((i for i, k in enumerate(K) if k["c"] == c), None)
    return None if i is None else (i, "")
BREF = re.compile(r"\b(?:en|in) (?:une?|deux|trois|[1-3]|one|two|three|a single|a few)(?: \w+)? (?:lignes?|phrases?|mots|lines?|sentences?|words)\b")
def conseiller(m, demande, conseils, lang="fr"):
    """(conseils gardes, "") : l'IA choisit, le code ecarte encore un conseil de douceur donne a quelqu'un qui veut etre ferme."""
    P = [y for y in precis(demande, conseils) if not contredit(demande, y)]; L = (P+[y for x in conseils for y in couper(x) if not hors_cas(demande, y)])[:9]
    if not L: return [], ""
    d = demande if len(demande) < 2600 else demande[:1900]+" [...] "+demande[-600:]; dur = veut_ferme(demande)
    r = m.dire(SYST[lang], [(poser(a, b, lang), c) for a, b, c in EX[lang]], poser(d, L, lang), 20, 0, 7, FORME)
    K = [L[i-1] for i in dict.fromkeys(int(x) for x in r.split() if x.isdigit()) if 0 < i <= len(L)]
    K = [x for x in K if not (dur and DOUX.search(cle(x))) and not (not dur and GENTIL.search(cle(demande)) and DUR.search(cle(x))) and not contredit(demande, x)]      # rien de garde : silence, meme si une phrase est ecrite pour un cas qui ressemble ; l'IA a lu la demande, pas nos conditions
    K = K[:3]                                                                          # trois phrases au plus : au-dela, la reponse gonfle sans etre meilleure
    if BREF.search(cle(demande)): K = K[:1]                                              # une reponse en trois lignes ne demande pas un cours
    if K and (z := deux(demande, conseils[0], lang)):
        K = [POUR[lang][z[0]]+K[0][0].lower()+K[0][1:], *K[1:3]]
    return K, ""
