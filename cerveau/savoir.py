"""Le directeur sans IA : il lit le message, choisit dans le savoir ecrit d'avance, et compose. Moins d'un millieme de memoire d'une IA."""
import re
from analyse import analyser, preparer, cle, R
D = R.parent/"savoir"
def charger(n, lang="fr"):
    F = {"L": [], "Q": []}; r = None
    for l in ((D/"en" if lang == "en" else D)/(n+".txt")).read_text(encoding="utf8").splitlines():
        k, _, v = l.partition(" ")
        if k in ("REGLE", "PUBLIC", "COEUR", "PIEGES", "RELIRE", "SEUILS", "METHODE"): F[k] = v
        elif k in ("?", "*"):
            v = v[2:] if k == "*" else v; v, _, sauf = v.partition(" !! "); oui, _, non = v.partition(" ! "); r = {"defaut": k == "*", "oui": re.compile(r"\b(?:"+oui.strip()+")"), "non": re.compile(non) if non else None, "sauf": re.compile(sauf) if sauf else None}; F["L"].append(r)
        elif k in ("C", "M"): r[k] = v
        elif k == "Q": a, _, q = v.partition(":: "); F["Q"].append((a.strip(), q))
    return F
def lire_mots(f): return {l.split("\t")[0]: re.compile(r"\b(?:"+"|".join(l.split("\t")[1].split())+r")\b") for l in (R/f).read_text(encoding="utf8").splitlines()}
MOTS_L = {"fr": lire_mots("fiches.tsv"), "en": lire_mots("fiches_en.tsv")}; MOTS = MOTS_L["fr"]
EN = {"fourni": re.compile(r"^\W*(?:(?:can you|pls|please)\W+)?(?:translate|correct|fix the (?:spelling|grammar)|proofread|rephrase|rewrite|improve)\b.{0,60}(?::|\")"),
      "retouche": re.compile(r"^\W*(?:(?:hey|yo|bro|can you|you need to|just|ok|now|pls|please)\W+)*(?:put|make(?! (?:me |us )?(?:an?|some|two|three|\d) )|change|replace|remove|delete|move|enlarge|shrink|swap)\b.{0,30}\b(?:title|text|button|menu|logo|photo|image|background|colou?r|font|header|footer|icon|link|column|sentence|section|page)s?\b"),
      "creer": re.compile(r"\b(?:make me|make a|create|build|write|design|generate|i need an?|i want an?)\b"),
      "panne": re.compile(r"\b(?:broken|bug\w*|crash\w*|(?:doesn't|does not|won't|isn't|not|stopped|never) (?:work\w*|load\w*|open\w*|start\w*|print\w*|charg\w*|connect\w*|respond\w*)|fix|lag\w*|freez\w*|leak\w*|delet\w* everything|loses? (?:everything|my)|shows? (?:(?:(?:a |the )?code )?(?!a[0-6]\b)[a-z]{1,2}-?\d+|an error)|(?<!that )(?<!which )makes? (?:a|an|this|that) (?:\w+ )?(?:noise|sound)|out of sync|(?:doesnt|doesn't|wont|won't) save|so slow|too slow|disconnect\w*)\b"),
      "materiel": re.compile(r"\b(?:controller|wifi|router|printer|headset|headphones|earbuds|keyboard|mouse|screen|battery|charger|bike|scooter|fridge|washing machine|dishwasher|remote(?: control)?|lawn ?mower|drill|lamp|light bulb|doorbell|thermostat|air con\w*|freezer|kettle|toaster|dryer|vacuum|oven|microwave|toilet|boiler|tv|speaker|console|coffee machine|heater|tap|faucet|my (?:pc|computer|laptop|phone|car|motorbike))\b"),
      "logiciel": re.compile(r"\b(?:site|website|page|app|button|menu|form|(?<!error )code(?! (?:d'erreur|erreur|error|[a-z]{0,2}-?\d))|script|game|program|bot|server|query|video|edit|file|spreadsheet)\b")}
FOURNI = re.compile(r"^\W*(?:(?:tu peux|peux tu|stp|s'il te plait)\W+)?(?:traduis|traduit|traduire|translate|corrige|reformule|reecris|ameliore)\b.{0,60}(?::|\"|«)|^\W*(?:corrige\w* (?:moi )?(?:(?:juste|seulement) )?(?:.{0,40}, (?:juste |seulement )?)?(?:les |toutes les |mes |l'|la )?(?:fautes?|orthographe|grammaire)|(?:correct|fix|check) (?:only )?(?:the |my |this |all |any )?(?:spelling|grammar|typos?))\b|^\W*(?:(?:tu peux|peux tu|stp|s'il te plait|can you|pls|please)\W+(?:me )?)*(?:traduis|traduit|traduire|translate)\b.{0,60}\b(?:en|vers l[ea']|to|into|in) ?(?:anglais|francais|allemand|italien|espagnol|portugais|chinois|japonais|arabe|russe|english|french|german|italian|spanish|portuguese|chinese|japanese|arabic|russian)\b")
RETOUCHE = re.compile(r"^\W*(?:(?:wesh|salut|yo|stp|tu peux|peux tu|il faut que tu|faut que tu|faut|juste|et|bon|alors)\W+)*(?:mets?|mettre|change[rs]?|modifie[rz]?|remplace[rz]?|enleve[rz]?|retire[rz]?|supprime[rz]?|deplace[rz]?|agrandi[rst]*|redui[rst]*)\b.{0,70}\b(?:titre|texte|bouton|menu|logo|photo|image|fond|couleur|police|header|footer|barre|icone|lien|colonne|phrase|mot|section|page)s?\b")
CREER = re.compile(r"\b(?:fais|fait|faire|cree[rz]?|creer|construis|genere|dessine|il me faut|je veux un|je voudrais un|j'ai besoin d'un)\b")
PANNE = re.compile(r"\b(?:marche (?:pas|plus|ap)|marchent (?:pas|plus)|bug\w*|(?<!\bmes )(?<!\bles )(?<!\bdes )(?<!\bma )(?<!\bla )(?<!\bune )(?<!\btes )(?<!\bses )(?<!\bde )plante(?:r|nt|s)?|en panne|casse[es]?(?! (?:la tete|les pieds))|(?<!refuse de )(?<!refusent de )repare\w*|rame\w*|lag\w*|(?<!une )(?<!mon )(?<!cette )(?<!l')affiche (?:(?:(?:un |le |ce )?code )?(?!a[0-6]\b)[a-z]{1,2}-?\d+|une erreur|(?:un |le |ce )?code (?:d'erreur|erreur))\b|freeze\w*|deconnecte\w*|s'eteint|(?:s'allume|imprime|charge|demarre|connecte|chauffe|tourne) (?:pas|plus)|repond (?:pas|plus)|vidange (?:pas|plus)|fuit|clignote\w*|fait (?:un|du|des) (?:drole de )?(?:bruit|boucan)|bip\w*|efface\w* (?:tout|encore|toujours|mes)|perd\w* (?:tout|mes)|decale[es]?|desynchro\w*|saccade\w*|fix|broken|glisse|deregle\w*)\b")
MATERIEL = re.compile(r"\b(?:manette|wifi|box|imprimante|casque|ecouteurs?|clavier|souris|ecran|batterie|chargeur|velo|scooter|moto|frigo|lave.?linge|lave.?vaisselle|four\b|micro.?ondes?|aspirateur|telecommande|tondeuse|perceuse|tronconneuse|lampe|ampoule|sonnette|volets?|portail|thermostat|ventilateur|clim(?:atis\w+)?|congelateur|hotte|bouilloire|grille.?pain|trottinette|chasse d'eau|evier|appareil photo|chaudiere|radiateur|chauffage|seche.?linge|voiture|mixeur|machine a laver|tele|enceinte|console|cafetiere|chauffe.?eau|robinet|mon (?:pc|ordi|ordinateur|tel|telephone|iphone))\b")
LOGICIEL = re.compile(r"\b(?:site|page|appli\w*|app|bouton|menu|formulaire|code(?! (?:d'erreur|erreur|error|[a-z]{0,2}-?\d))|script|jeu|programme|bot|serveur|montage|video|fichier|tableau)\b")
# une vraie question : on veut comprendre ou choisir, rien ne doit bouger
QUESTION = {"fr": re.compile(r"\b(?:(?:ne |n')?(?:touche|change|modifie|corrige|code)s? (?:a |pas |encore )?(?:rien|pas)\b.{0,25}\b(?:pour l'instant|pour le moment|encore|avant|tout de suite|dis[- ]moi)|(?:dis|explique)[- ]moi (?:juste|seulement|d'abord|simplement) (?:pourquoi|comment|ce que|si|d'ou)|juste (?:dis|explique)[- ]moi|(?:trouve|dis[- ]moi|explique|cherche)(?:[- ]moi)? (?:pourquoi|la cause|d'ou ca vient)\b.{0,50}\bavant de|(?:c'est )?(?:juste )?une question\b.{0,40}\b(?:rien|pas)\b)"),
  "en": re.compile(r"\b(?:(?:don't|do not|dont) (?:change|touch|fix|build|edit|do|modify) (?:(?:anything|any of it|nothing)(?! else)|(?:it|that|this) (?:yet|for now)|(?:it|that|this),? (?:i (?:just |only )?(?:want|wanna|need)(?: to)? (?:know|understand)|(?:just )?(?:tell|explain)))|just (?:tell|explain|show)(?: to)? me (?:why|how|what|if|whether)|(?:tell me|find(?: out)?|explain) (?:why|the cause|how to see)\b.{0,60}\b(?:before (?:changing|touching|fixing)|first)|(?:just a |quick )?question,? (?:don't|do not|dont))")}
POURQUOI = {"fr": re.compile(r"^\W*(?:(?:mais|et|bon|dis|stp|frere|frero)\W+)*(?:pourquoi|comment ca se fait|c'est (?:normal|quoi le probleme))\b"), "en": re.compile(r"^\W*(?:(?:but|and|so|ok|okay|hey)\W+)*(?:why|how come|is it normal)\b")}
# diriger un travail deja en cours : annuler, envoyer, repartir entre agents, mettre en pause
PILOTER = {"fr": re.compile(r"\b(?:revert|rollback|(?:push|merge|commit|deploie|deploy)(?:e|er|es|s)?\b|(?:\d+|deux|trois|quatre|cinq|six|plusieurs|tes|les|des) agents\b(?! immo| de (?:secu|police|la |l'|voyage|nettoyage)| secret| patho| chimi| commerc| municip| d'(?:accueil|entretien|assurance))|reviens? (?:en arriere|a (?:la |l')(?:ancienne|version|derniere))|remets? (?:la |l')(?:ancienne|version)|annule (?:la|le|les|tes|ta|ton|tout|juste) ?(?:derniere?s?|modifs?|changements?|ce que)|(?:finis|termine)\w* .{0,40}\b(?:puis|et apres|ensuite) (?:pause|arrete|stop))"),
  "en": re.compile(r"\b(?:revert|roll ?back|undo (?:the|that|your|it|only|just)|push (?:to|it|that|anything|on)|commit|merge|deploy|(?:\d+|two|three|four|five|six|several|your|the|more|like) agents\b(?! of)|swarm|(?:stop|pause) (?:the (?:new|current)|everything|all of them|them)|finish (?:what|that|it|the|your).{0,40}\b(?:then|and) (?:pause|stop)|(?:into|in) one build)\b")}
BUG = {"fr": re.compile(r"\b(?:bug\w*|crash\w*|(?:il|elle|ca|appli|site|jeu|page)(?: \w+)? plante\w*|erreur \d+|typeerror|undefined|exception|freez\w*|(?:se |est )figee?s?|lance rien|fait rien quand|ne (?:marche|fonctionne) (?:pas|plus))\b"), "en": re.compile(r"\b(?:bug\w*|crash\w*|(?:type|syntax|reference|index|key|value)error|undefined|exception|freez\w*|traceback|still broken|does nothing|nothing happens|(?:it )?does not work|weird symbols|closes instantly)\b")}
DEMANDE_CHANGE = {"fr": re.compile(r"\b(?:mets?|mettre|change\w*|remplace\w*|enleve\w*|retire\w*|supprime\w*|deplace\w*|agrandi\w*|redui\w*|raccourci\w*|baisse\w*|monte\w*|coupe\w*|corrige\w*|refais|refaire|ajoute\w*|garde\w*|modifie\w*|augmente\w*|rends?)\b"), "en": re.compile(r"\b(?:put|make (?:it|the|this|that|them)|change|replace|remove|delete|move|enlarge|shrink|swap|turn|keep|cut|shorten|add|reduce|increase|lower|raise|adjust|tweak)\b")}
REGLAGE = re.compile(r"\b(?:the|my|your|le|la|les|mon|ma|mes|ton|ta) (?:\w+ ){1,2}(?:feels?|looks?|is|are|est|sont|fait|font) (?:way |just |a bit |kinda |really |too |trop |un peu |vraiment |hyper )*\w+[,;.]? (?:so |just |alors |donc )?(?:make (?:it|them) (?!into)|(?:rends|mets|fais)[- ]l(?:e|a|es) )|\b(?:change|corrige|modifie|touche) que (?:le|la|les|l')|\b(?:juste|seulement|only|just) (?:the |la |le |les )?(?:taille|couleurs?|police|marges?|espacement|header|colors?|font|size|spacing)\b")
# la chose existe deja : on la corrige, on ne la reinvente pas. Les conseils de creation seraient hors sujet.
EXISTANT = {"fr": re.compile(r"\b(?:(?:t'as|tu as|tu m'as|t'a) (?:encore |tout |deja |pas )?(?:mis|fait|change|casse|enleve|oublie|supprime|laisse|pris|rajoute|ajoute)|remets?\b|(?:le|la|les|ton|ta|tes) (?:\w+ ){1,2}(?:(?:il|elle|ils|elles) )?(?:est|sont|fait|se (?:remet|met|coupe|decale|lance|ferme)|reste|affiche) (?:encore |toujours |vraiment |grave |hyper |super )*(?:trop|pas|plus|moche|nul|vide|a zero|lent|faible|fort|petit|grand|claque)|trop (?:grand|petit|fort|faible|lent|rapide|long|court|gros|sombre|clair|vide|charge)|j'ai (?:demande|dit)|je t'(?:ai|avais) (?:demande|dit))"),
  "en": re.compile(r"\b(?:(?:you|u) (?:just |also |already |have |even )?(?:made|put|changed|broke|nuked|removed|deleted|did|added|forgot|gave|used|kept)|put .{1,30} back|(?:the|your|my|this|that) (?:\w+ ){0,2}(?:is|are|feels?|looks?|sounds?|keeps?|resets?) (?:still |way |just |so |really |kinda |a bit |like )*(?:too|not|empty|ugly|wrong|weird|off|bad|slow|weak|boring|floaty|trash|dog|mid)|too (?:big|small|strong|weak|slow|fast|long|short|dark|bright|loud|empty)|i (?:asked|said|told))\b")}
ERREUR = re.compile(r"\b(?:(?:type|syntax|reference|index|key|value|name|import|attribute|modulenotfound|runtime|nullpointer|assertion)(?:error|exception)\b|(?<!page )(?<!page d')(?<!page 'd)\b(?:erreur|error|http) [45]\d\d\b(?! page)|traceback|stack ?trace|cannot read propert|segfault|econnrefused|unhandled)")
AJOUR = re.compile(r"\bmet\w* (?:\w+ )?a jour (?:juste |que |seulement )?(?:le|la|les|l'|mon|ma|mes|ton|ta|tes)\b|\bupdate (?:just |only )?(?:the|my|your|this)\b|^\W*(?:raccourci\w*|rallonge\w*|allonge\w*|reformule\w*|shorten|rephrase)\b|\b(?:fais|rends|make)[- ](?:it |le |la |les )?(?:plus (?:long|court)|shorter|longer)")
def refus_d_agir(t): return re.sub(r"\b(?:fai[st]|cree|make|create) (?:une|a|la|the) (?:nouvelle |new )?branche?\b|\b(?:ne |n')?(?:push|merge|commit|deploie|deploy)\w* (?:pas|rien)\b|\b(?:don't|dont|do not|never) (?:push|merge|commit|deploy)\w*", " ", t)
PUBLIER = re.compile(r"\b(pouvoir|pour|veux|vais|va|dois|doit|faut|peux|peut|avant de|de) (?:(?:le|la|les|tout) )?poster (?=sur|en|le |la |les |ca|mon|ma |mes|tout|ce|quand|chaque)|\b(le|la|les) poster (?=en ligne|sur (?:\w+ )?(?:github|insta\w*|tik ?tok|youtube|reddit|discord|x\b|twitter|linkedin|les reseaux))")
def sens(t):
    """« poster sur github » est un verbe, « sur laquelle on clique » n'est pas une comparaison."""
    return re.sub(r"\b(sur|dans|avec|pour|par|a) (laquelle|lequel|lesquel\w*)\b", r"\1 cela", PUBLIER.sub(lambda m: (m.group(1) or m.group(2))+" publier ", t))
AVIS = re.compile(r"^\W*(?:(?:ok|oui|non|bon|ca|alors|euh|ouais|mais|franchement)\W+)*(?:ca claque|c'est (?:\w+ ){0,3}(?:beaux?|belle|magnifique|moches?|nul|deg(?:ue|eu)\w*|kitch|kitsch))\b|\bc'est (?:nul|moche|deg(?:ue|eu)\w*) ce que tu (?:me |m')|\bce que tu (?:me fais?t?|m'as fait) (?:est |c'est )?(?:nul|moche|deg(?:ue|eu))|^\W*(?:(?:oui|ok|non|lance le|lance)\W+)*je (?:ne )?veux pas (?:de )?(?:ce|cet|cette|ces)\b|\brends? (?:le|la|les) (?:\w+ ){0,3}plus (?!vite|rapide)")
NEUF = re.compile(r"\b(?:fais|cree|construis|ecris)[- ](?:moi )?(?:un|une) (?!effort)")
RECIT = re.compile(r"\b(?:une? (?:histoire|conte|scene|roman|nouvelle|bd|dessin|affiche|blague|poeme)|a (?:story|tale|scene|novel|comic|drawing|poster|joke|poem)|an? \w+ (?:story|scene|joke))\b")      # une histoire ou la voiture tombe en panne n'est pas une panne
VIVANT = re.compile(r"\b(?:mon|ma|mes|notre|nos|my|our) (?:\w+ )?(?:chiens?|chienne|chats?|chatte|chatons?|chiots?|lapins?|hamster|cheval|poules?|perruche|poisson|dogs?|cats?|puppy|kittens?|rabbit|horse|hens?|parrot|fish|fils|fille|bebe|enfants?|ado|son|daughter|baby|kids?|child|toddler|plantes?|tomates|orchidee|plants?|tomatoes|orchid|dos|ventre|genou|back|belly|knee)\b(?!'s)"); OUVRAGE = re.compile(r"\b(?:affiche|logo|image|dessin|photo|poster|drawing|picture|portrait|texte|text|histoire|story|discours|speech|chanson|song|mail|message|cv|titre|title)s?\b")
def intention(t, lang="fr"):
    """Avant le metier : que veut-on faire ? Fourni, ecrire a quelqu'un, retoucher, depanner, reparer, ou creer."""
    t = sens(t)
    if lang == "en": FO, RE, CR, PA, MA, LO = (EN[k] for k in ("fourni", "retouche", "creer", "panne", "materiel", "logiciel"))
    else: FO, RE, CR, PA, MA, LO = FOURNI, RETOUCHE, CREER, PANNE, MATERIEL, LOGICIEL
    M = MOTS_L[lang]
    if FO.search(t) or FOURNI.search(t) or EN["fourni"].search(t): return "fourni"
    if QUESTION[lang].search(t) or POURQUOI[lang].search(t) and not CR.search(t) and not MA.search(t) and not re.search(r"\b(?:put|make|fix|change|revert|remets?|corrige|repare|refais|enleve)\b.{0,30}\b(?:back|it|the|then|le|la|les|ca)\b", t): return "repondre"
    if re.search(M["message"], t[:60]): return "message"
    if PILOTER[lang].search(t) and not CR.search(refus_d_agir(t)[:40]): return "piloter"
    if lang == "fr" and AVIS.search(t) and not NEUF.search(t): return "retouche"              # un avis sur ce qui est deja fait : on ajuste, on ne repart pas de zero
    if ERREUR.search(t) and not CR.search(t[:ERREUR.search(t).start()]): return "reparer"      # un message d'erreur colle : c'est un bug, quoi qu'il dise autour
    if fiction(t) and len(t.split()) > 25: return "creer"
    if RE.search(t) or REGLAGE.search(t) and not PA.search(t) or AJOUR.search(t) and not PA.search(t) and not re.search(r"\b(?:fais|cree|build|create|make) (?:moi |me )?(?:un|une|a|an)\b", t): return "retouche"
    if PA.search(t) and not CR.search(t[:PA.search(t).start()]) and not RECIT.search(t[:PA.search(t).start()]):
        if MA.search(t) and not LO.search(t): return "depannage"
        if LO.search(t) or M["jeu_video"].search(t): return "reparer"
    if EXISTANT[lang].search(t) and not (VIVANT.search(t) and not OUVRAGE.search(t) and not LO.search(t)) and not CR.search(t) and not PA.search(t): return "retouche"
    b = BUG[lang].search(t)
    if b and not re.search(r"\b(?:fais|cree|creer|build|create|make) (?:moi |me )?(?:un|une|a|an)\b", t[:b.start()]): return "depannage" if MA.search(t) and not LO.search(t) else "reparer"
    return "creer"
FICTION = re.compile(r"\b(episodes?|scenarios?|personnages?|suspense|tension|zombies?|monstres?|jump ?scares?|horreur|bagarre|intrigue|saison \d|characters?|storyline|plot|horror|monsters?|scenes?|fight scene)\b")
FILME = re.compile(r"\b(?:videos?|episodes?|anim\w*|films?|court.metrage|series?|short film|movies?)\b"); JOUE = re.compile(r"\b(?:jeu|jeux|joueur\w*|game\w*|player\w*|roblox)\b")
def fiction(t): return bool(FILME.search(t)) and not JOUE.search(t) and len({m[1].rstrip("s") for m in FICTION.finditer(t)}) >= 2     # une histoire filmee ou animee, pas une video de promotion ni un jeu
def metier(t, lang="fr"):
    t = sens(t); i = intention(t, lang)
    if i in ("creer", "retouche", "reparer") and fiction(t): return "serie"
    if i in ("fourni", "message", "retouche", "depannage", "repondre", "piloter"): return i
    tete = re.split(r"\b(?:pour|for|about|sur)\b", t, maxsplit=1); K = [n for n, r in MOTS_L[lang].items() if r.search(tete[0])] if len(tete) > 1 and len(tete[0]) < 60 else []
    if len(K) == 1 and K[0] not in ("general", "recherche"): return K[0]
    S = {n: sum({m.group(0).rstrip("s"): 4/(1+m.start()/25) for m in reversed(list(r.finditer(t)))}.values()) for n, r in MOTS_L[lang].items()}; n = max(S, key=S.get)
    return n if S[n] else "general"

def mots_vagues(prises, texte, lang):
    """En Masterclass, le mot vague de la personne est repris puis defini : c'est ce qui relie chaque ajout a sa demande."""
    P = []; vus = set(); F = ("Voici ce que « {} » veut dire ici. ", "De même, « {} » doit se voir dans le résultat. ") if lang == "fr" else ("Here is what \"{}\" means in this case. ", "In the same way, \"{}\" must show in the result. ")
    for l in prises:
        v = vague(l, texte, lang) if len(vus) < 2 and len(l["oui"].pattern) > 14 else None      # une ligne qui vaut pour tout ne definit aucun mot
        P.append((F[len(vus)].format(v) if v and v not in vus else "")+l["C"]+" "+l["M"])
        if v: vus.add(v)
    return P
def refuse(t, i):
    """« pas de texte » : le mot est refuse, il ne doit declencher aucun ajout sur le texte. « pas de grosses montees » reste un besoin."""
    if re.search(r"(?:\b(?:do not|don't|never) (?:do this: )?(?:\w+ )?(?:any |a |an |the |more )?|\b(?:ne |n')\w+ (?:surtout )?(?:pas|jamais) (?:ceci : )?(?:\w+ )?(?:de |d'|des |du |le |la |les |un |une )?)$", t[max(0, i-60):i]): return True
    if re.search(r"\b(?:garde\w*|laisse|keep|leave|put) (?:bien )?(?:les?|la|the|my|mes|tes|your) $", t[max(0, i-24):i]): return True      # « garde les couleurs » n'est pas un changement de couleur
    return bool(re.search(r"\b(?:pas|aucune?|sans|surtout pas|jamais|no|without|not|never|any|enerve\w*|saoul\w*|deteste\w*|marre|hate|horreur) (?:de |d'|du |des |la |le |les |l')?$", t[max(0, i-22):i])) and not re.match(r"cher|casser|payer|sans", t[i:])

PLAINTE = re.compile(r"(?:degenere|chiant|nul|moche|relou|pourri|degueu|enervant|agacant|penible|horrible|casse|lent|bizarre|chelou|gros|petit|grand|quel|tout|toute|meme|autre|certain|plusieurs|chaque|aucun|anglais|francais|espagnol|allemand|italien|chinois|english|french|spanish|german|other|some|same|vieux|vieille|bad|ugly|annoying|awful|broken|weird|slow|big|small|old)")      # une plainte ou une taille n'est pas une direction a suivre
DEFEND = re.compile(r"\b(?:ne (?:touche|change|modifie|supprime|efface|mets|fais|utilise|reinstalle|ajoute|refais|publie|donne)\w* (?:pas|rien|jamais|plus|que|surtout)|n'(?:utilise|efface|ajoute|envoie|installe|oublie)\w* (?:pas|rien|jamais|que)|(?:do not|don't|never|without) \w+)\b")
def essentiel(ecrit, lang, maxi=4):
    """Les points de la demande qui ne se negocient pas, repris mot pour mot du message reecrit : interdits, chiffres, « meme », « seulement ». Rien n'est invente."""
    P = []; Q = []; note = lambda t: 3*bool(re.search(r"\b(?:ne|n'|pas|sans|aucune?|jamais|don't|do not|without|never|no|not)\b", t))+2*bool(re.search(r"\b(?:uniquement|seulement|surtout|exactement|obligatoire\w*|absolument|memes?|maximum|minimum|only|exactly|must|same|at most|at least)\b", t))+bool(re.search(r"\d|\b(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b", t))
    def cite(m): Q.append(re.sub(r'^[«"]\s*|\s*[»"]$', "", m.group(0))); return f"\x01{chr(0xe000+len(Q)-1)}"      # un mot cite reste cite, mais ses mots ne comptent pas
    def rendre(x): g = '"' if lang == "fr" else "'"; return re.sub("\x01(.)", lambda m: g+Q[ord(m.group(1))-0xe000]+g, x)
    for ph in re.split(r"(?<=[.!?])\s+|\n+", re.sub(r"«[^»]*»|\"[^\"]*\"", cite, ecrit)):
        k = re.match(r"(.+?),? (?:mais|but) (.+)", ph)
        if k and len(ph.split()) > 16 and not note(cle(k[1])) and note(cle(k[2])): ph = k[2]                    # l'interdit seul, pas toute la demande devant
        ph = re.sub(r"(?i)^(?:can|could|would|will) you (?:please )?(.+?) ?\?$|^(?:peux-tu|tu peux|pourrais-tu|est-ce que tu peux) (.+?) ?\?$", lambda m: m[1] or m[2], ph)      # une demande polie est une demande
        t = cle(ph)
        if ph.rstrip().endswith((":", "?")) or not 3 <= len(ph.split()) <= 28: continue
        if re.search(r"plus tard|for later|not now|pas maintenant|build it now", t): continue
        if (BUG[lang].search(t) or re.search(r"\b(?:not work\w*|isn't work\w*|stopped work\w*|(?:marche|fonctionne|repond|charge|s'ouvre|s'affiche) (?:pas|plus)|n'est pas (?:normal|pareil|la meme chose)|not the same|(?:i|je) (?:am|suis|vais) \w+|lose my mind|ne le veu\w+ pas|deja (?:dit|signale)|already (?:told|said|reported)|there is a difference)\b", t)) and not DEFEND.search(t): continue      # une plainte n'est pas une exigence a verifier
        n = note(t)
        if re.search(r"\b(?:peut-etre|environ|maybe|about|around)\b", t): n = 0
        if n and not re.match(r"(?:je (?:ne )?sais pas|j'hesite|i (?:don't|do not) know)", t): P.append((-n, len(P), rendre(ph.strip().rstrip(".!").strip())))
    G = sorted(sorted(P)[:maxi], key=lambda x: x[1]); return [x[2] for x in G]
def vague(l, texte, lang):
    """L'adjectif exact de la personne (« tranquille », « stylé ») auquel ce conseil repond, s'il y en a un."""
    import sqlite3
    from analyse import DICO
    if len(cle(texte)) != len(texte) or not (DICO/(lang+".db")).exists(): return None
    b = sqlite3.connect((DICO/(lang+'.db')).as_uri()+"?mode=ro", uri=True)
    try:
        for m in l["oui"].finditer(cle(texte)):
            f = re.match(r"\w*", texte[m.start():]).group(0)
            if len(f) > 3 and not re.search(r"\b(?:les?|la|l'|des?|du|une?|mes|mon|ma|ses|the|an?|my|its)[ ']?$", cle(texte)[:m.start()]) and not refuse(cle(texte), m.start()):
                r = b.execute("select nature from m where cle=? limit 1", (cle(f),)).fetchone()
                if r and r[0] == "adj" and not PLAINTE.match(cle(f)): return f.lower()
    finally: b.close()

AJOUTS = {"blog": r"\bblog", "boutique": r"boutique|vendre|achet|panier|commander", "réservation": r"reserv|rendez-vous|\brdv\b", "tableau de bord": r"tableau de bord|dashboard|statistiques|\bstats?\b", "messagerie": r"messagerie|\bchat\b|discut|messages? prives?", "abonnement": r"abonn", "assistant": r"assistant|chatbot|\bbot\b|\bia\b",
  "blog ": r"\bblog", "shop": r"\bshop|\bstore\b|\bsell|\bbuy|\bcart\b|checkout", "booking system": r"\bbook|reserv|appointment", "dashboard": r"dashboard|\bstats?\b|analytics", "messaging": r"messag|\bchat\b|\bdms?\b", "subscription": r"subscri", "assistant ": r"assistant|chatbot|\bbot\b|\bai\b"}
def accorder(x, t, lang):
    """« N'ajoute ni blog, ni reservation » : sauf ce que la personne demande justement."""
    m = re.search(r"N'ajoute ((?:ni [^,.:]+, )*ni [^,.:]+?)(?= sans me le demander)" if lang == "fr" else r"(?:Don't|Do not) add ([^.:]+?)(?= without asking)", x)
    if not m: return x
    L = [re.sub(r"^(?:ni|an?|or|nor) ", "", k.strip()) for k in re.split(r", (?:or )?| or | ni (?=\w+$)" if lang == "en" else r", ", m[1])]
    G = [k for k in L if not ((v := AJOUTS.get(k+" ") or AJOUTS.get(k)) and any(not refuse(t, h.start()) for h in re.finditer(v, t)))]
    if len(G) == len(L) or not G: return x
    if lang == "fr": n = "N'ajoute "+", ".join("ni "+k for k in G) if len(G) > 1 else "N'ajoute pas "+("d'" if G[0][0] in "aeiou" else "de ")+G[0]
    else: n = "Don't add "+", ".join(G[:-1])+(" or " if len(G) > 1 else "")+G[-1]
    return x[:m.start()]+n+x[m.end():]
def delegue(x, t):
    """« Je te laisse faire » : le plan est relu par l'IA, pas renvoye a la personne."""
    if not re.search(r"\b(?:je te laisse (?:faire|gerer|choisir)|fais (?:au mieux|toi meme|comme tu veux)|a toi de (?:voir|jouer)|up to you|do your thing|your call)\b", t): return x
    return x.replace("On corrige ce tableau ensemble avant d'animer, car", "Relis et corrige toi-même ce tableau avant d'animer, sans attendre mon accord, car").replace("We correct this table together before animating, because", "Reread and correct this table yourself before animating, without waiting for my approval, because")
def diriger(texte, niveau, a=None, choix=None, ecrit=None):
    a = a or analyser(texte); lang = a["langue"]; propre = preparer(texte, lang); t = cle(propre); i0, n = choix or (intention(t, lang), metier(t, lang)); rep = i0 == "reparer"; F = charger(n, lang); inter = cle(" ".join(a["interdits"])); mots = len(t.split()); E = set(a["emotions"])
    L = []; F["L"] = [l for l in F["L"] if not (l["non"] and l["non"].search(inter)) and not (l["sauf"] and l["sauf"].search(t))]
    for i, l in enumerate(F["L"]):
        V = [x for x in l["oui"].finditer(t) if x.group(0)]; N = {x.group(0) for x in V if refuse(t, x.start())}; m = {x.group(0) for x in V} - N      # « change pas la vitesse, elle est parfaite » : refuse une fois, refuse partout
        if m: L.append((-len(m), i, l))
    if n == "retouche" and MOTS_L[lang]["jeu_video"].search(t):                    # regler un jeu n'est pas deplacer un bouton : ni debordement ni mise en page
        J = [l for l in charger("jeu_video", lang)["L"] if not l["defaut"] and l["oui"].search(t)][:2]
        L = [x for x in L if not re.search(r"téléphone|on phone", x[2]["C"])]+[(-1, 50+i, l) for i, l in enumerate(J)]; F["L"] = [x[2] for x in L]
    prises = [l for _, _, l in sorted(L, key=lambda x: x[:2])]; code = None
    if rep:                                                                    # reparer : la methode du code, et rien du metier qui parle d'apparence
        FC = charger("code", lang); bug, garde, tel, lent = FC["L"][:4]
        code = [lent] if lent["oui"].search(t) else [bug]
        code += [l for l in (garde, tel) if l["oui"].search(t)]
        prises = code+([l for l in prises if "coyote" not in l["C"]] if n == "jeu_video" else [])
        if n != "jeu_video": F = {**FC, "L": code}
        else: F["L"] = prises
    Q = [q for r, q in F["Q"] if not (r and re.search(r"\b(?:"+r+")", t))]
    if rep: Q = [q for r, q in (F["Q"][:1] if n == "jeu_video" else [])+FC["Q"][0 if n == "code" else 1:] if not (r and re.search(r"\b(?:"+r+")", t))]
    if rep and n == "video": Q = []                                                 # un montage n'affiche pas de message d'erreur
    if n == "general" and (mots >= 8 or re.search(r"\b(?:second|first|third|last|deuxieme|premiere?|troisieme|derniere?|it|that)\b", t)): Q = []                                      # mieux vaut se taire que poser une question vague
    if re.search(r"\b(?:prix|tarifs?|prices?|pricing)\b", inter): Q = [q.replace("les textes exacts, les prix et les horaires", "les textes exacts et les horaires").replace("the exact texts, prices and opening hours", "the exact texts and opening hours") for q in Q]      # il a dit de ne pas les mettre
    X = PHRASES[lang]; H = []                                                    # ce que l'emotion demande
    if n != "depannage" and re.search(r"\b(?:\d+|dix|cent|mille|plusieurs|enieme) ?(?:e|eme)? fois(?! par)|encore une fois|toujours pas|deja dit\b|(?<!que )je (?:te l'|t')(?:avais|ai) (?:deja |bien )?dit|\b(?:\d+|three|ten|hundred|several) times|already told|told you|still (?:not|there|broken)\b", t) and E & {"colère", "fatigue", "déception", "énervement ou urgence probable"}: H.append(X["repete"])
    if "enthousiasme" in E and re.search(r"\b(?:garde|mais|change pas|touche pas|keep|but|don't (?:touch|change))\b", t): H.append(X["aime"])
    if "urgence" in E and n not in ("message", "apprendre", "depannage", "repondre") and re.search(r"\b(?:(?:fai[st]|repond\w*|tres|plus|au plus|besoin) vite|vite (?:stp|svp|fait|s.il te plait)|urgen|depech|tout de suite|asap|as soon as|pour (?:ce soir|demain|dans)|en retard|deadline|hurry|(?:need|want|fix|do|send|finish)\b.{0,25}\bright now|by (?:tonight|tomorrow))", t): H.append(X["presse"])
    if re.search(r"\b(?:pour plus tard|(?:fais|fait|construis|commence|touche)\w* pas (?:maintenant|tout de suite)|pas (?:maintenant|tout de suite)|(?:on|je) (?:verra|fera|ferai|garde)\w* (?:ca )?(?:plus tard|apres|pour plus tard)|for later|not now|(?:don't|dont|do not) (?:build|do|make|start|add) (?:it|that|this)(?: (?:now|yet))|(?:note|write) (?:it|that|this) down)\b", t) and n != "repondre": H.append(X["tard"])
    if "doute" in E and n not in ("recherche", "repondre", "piloter") and not re.search(r"\b(?:(?:sais|sait|jsp|jsais) ?(?:pas|plus)? ?(?:pk|pourquoi|comment|d'ou|ce que|ce qu')|(?:not sure|don't know) (?:why|how|what)|(?:sais|jsp|jsais) ?(?:pas)? encore|(?:not sure|don't know|dunno|idk) yet)", t) and n not in ("depannage", "message"): H.append(X["doute"])
    maj = lambda s: s[0].upper()+s[1:]
    posees = []
    if niveau == "carre":
        P = [" ".join(l["C"] for l in prises[:1 if mots < 6 else 3])] if prises else []
        if H: P.append(" ".join(H[:2]))
        q = Q[:1 if mots < 12 else 2]
        posees = q
        if q: P.append(X["demande"]+" ".join(maj(x) for x in q))
    elif niveau == "masterclass":
        petit = mots < 6 and n in ("general",) or n in ("fourni", "retouche"); P = []
        P.append(F["REGLE"]+(X["interdit"] if a["interdits"] else ""))
        if H: P.append(" ".join(H))
        if not petit: P += [F["PUBLIC"], F["COEUR"]]
        elif n != "general": P.append(F["COEUR"])
        if not petit or n != "general": P += mots_vagues(prises[:7], propre, lang)+[l["C"]+" "+l["M"] for l in F["L"] if l["defaut"] and l not in prises][:3 if mots < 6 else max(3, 8-len(prises[:7]))]; P += [delegue(F[k], t) for k in ("SEUILS", "METHODE") if k in F]
        P.append(accorder(F["PIEGES"], t, lang))
        posees = Q[:3]
        if Q: P.append(X["questions"]+" ".join(maj(x) for x in Q[:3])+X["trou"])
        if not petit or n != "general": P.append(X["relis"]+F["RELIRE"]+X["corrige"]+(X["montre"] if n not in ("fourni", "repondre") else X["seul"]))
    else: P = []
    K = essentiel(ecrit, lang, 2 if niveau == "carre" else 4 if mots < 350 else 6) if ecrit and P and mots >= 12 and n != "fourni" else []
    if niveau == "carre" and len(K) == 1 and len(K[0].split()) > 14 and len(K[0]) > .9*len(ecrit.strip()): K = []      # une seule phrase : la recopier n'apprend rien
    if K:                                                                      # la reflexion part de SA demande, pas d'une regle generale
        s = (X["points" if niveau == "masterclass" else "point"] if niveau != "masterclass" or n not in ("repondre", "piloter", "retouche") else X["fermes"]).format(" ; ".join(f"« {k[0].lower()+k[1:]} »" if lang == "fr" else f'"{k}"' for k in K))
        if niveau == "masterclass":
            P.insert(1, s); P[-1] = P[-1].replace(X["montre"], X["montre"][:-1]+X["ou"])      # demande a la toute fin : au milieu, l'IA l'oubliait (essai du 25/12)
        else: P.insert(len(P)-bool(posees), s)
    return {"metier": n, "paragraphes": P, "prises": len(prises), "questions": [maj(x) for x in posees], "langue": lang}

PHRASES = {"fr": {"repete": "J'ai déjà signalé ce problème : vérifie qu'il est vraiment réglé avant de me répondre, et montre-moi comment tu l'as vérifié.", "tard": "Ce que je garde pour plus tard, note-le à part dans une liste, sans le commencer ni le préparer.", "aime": "Ce que je t'ai dit aimer ne doit pas bouger.", "presse": "C'est pressé : donne-moi d'abord une version simple qui marche, puis améliore-la.",
  "doute": "Là où j'hésite, propose-moi deux pistes courtes au lieu de choisir à ma place.", "demande": "Avant de commencer, demande-moi : ", "interdit": " Ce que j'ai interdit passe avant toutes les idées, y compris les tiennes.",
  "questions": "Avant de commencer, pose-moi ces questions en une seule fois, dans cet ordre : ", "trou": " Ne devine jamais un fait qui manque : si je ne réponds pas à l'une d'elles, laisse un repère visible, [À COMPLÉTER].",
  "fermes": "Ces points de ma demande ne se négocient pas : {}. Si une idée, même bonne, en contredit un, c'est l'idée qui cède.", "point": "À la fin, vérifie sur le résultat, pas de mémoire : {}.", "points": "Ces points de ma demande ne se négocient pas : {}. Si une idée, même bonne, en contredit un, c'est l'idée qui cède. Avant de choisir une solution, compare-en deux et garde celle qui respecte le mieux ces points.",
  "relis": "Avant de me rendre le travail, relis-le ", "corrige": ". Corrige ce que cette relecture révèle", "montre": ", puis montre-moi le résultat avec trois phrases sur tes décisions les plus importantes.", "ou": ", dont une qui dit où se voient mes points non négociables.", "seul": ", puis donne seulement le résultat."},
 "en": {"repete": "I have already reported this problem: check that it is really solved before answering, and show me how you checked it.", "tard": "What I am keeping for later goes in a separate list: do not start it or prepare it.", "aime": "What I told you I like must not change.", "presse": "This is urgent: give me a simple version that works first, then improve it.",
  "doute": "Where I hesitate, offer me two short options instead of choosing for me.", "demande": "Before you start, ask me: ", "interdit": " What I have ruled out comes before every idea, including yours.",
  "questions": "Before you start, ask me these questions all at once, in this order: ", "trou": " Never guess a missing fact: if I do not answer one of them, leave a visible marker, [TO FILL IN].",
  "fermes": "These points of my request are not negotiable: {}. If an idea, even a good one, contradicts one of them, the idea gives way.", "point": "At the end, check this on the result itself, not from memory: {}.", "points": "These points of my request are not negotiable: {}. If an idea, even a good one, contradicts one of them, the idea gives way. Before choosing a solution, compare two and keep the one that respects these points best.",
  "relis": "Before you hand it over, reread it ", "corrige": ". Fix what this rereading reveals", "montre": ", then show me the result with three sentences about your most important decisions.", "ou": ", one of them saying where my non-negotiable points show.", "seul": ", then give only the result."}}

AVEC = {"fr": ("Voici ce que tu dois savoir. ", "Il te manque encore ceci, demande-le-moi avant de commencer : "), "en": ("Here is what you need to know. ", "This is still missing, ask me before you start: ")}
def completer(texte, questions, reponses, lang="fr"):
    """Les reponses de la personne entrent dans la consigne, a la place des questions. Sans IA. Une question sans reponse reste une question."""
    deb = PHRASES[lang]["demande"], PHRASES[lang]["questions"]; P = texte.split("\n\n"); i = next((k for k, p in enumerate(P) if p.startswith(deb)), None)
    if i is None or not any(r.strip() for r in reponses): return texte
    dit = [f"{q} {r.strip()[0].upper()+r.strip()[1:]}{'' if r.strip()[-1] in '.!?' else '.'}" for q, r in zip(questions, reponses) if r.strip()]; reste = [q for q, r in zip(questions, reponses) if not r.strip()]
    trou = PHRASES[lang]["trou"] if P[i].endswith(PHRASES[lang]["trou"].strip()) else ""
    N = [AVEC[lang][0]+" ".join(dit)]+([AVEC[lang][1]+" ".join(reste)+trou] if reste else [])
    return "\n\n".join(P[:i]+N+P[i+1:])
