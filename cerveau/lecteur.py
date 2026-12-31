"""Le lecteur : avant d'ecrire, il separe ce qui s'adresse a l'IA de ce qui s'adresse au chat, a maman ou a soi-meme.
Le code coupe le message en morceaux ; l'IA deja allumee met une lettre sur chacun ; le code ne retire un morceau que si les deux sont d'accord, ou si l'IA est sure et que rien d'important ne s'y trouve."""
import re
from analyse import cle
COUPE = re.compile(r"(?<=[.!?…])[\s]+|(?<=[,;])\s+|\n+|\s+(?=(?:et|and) (?:maman|papa|mum|mom|chat)\b)")
# le « chat » qu'on veut ou qu'on refuse dans un jeu ou un site : une chose, pas les gens du live. « a game with no chat, just voice » devenait « a game with no, just voice »
OBJET = re.compile(r"\b(?:with|has|have|had|having|wants?|needs?|without|adds?|include|there'?s|there is|use|hide|remove|get|got|sans|avec|pas de|aucun) (?:(?:no|any|a|live|voice|text|group|in-game|de) )*chat\b|\b(?:live|group|voice|text|in-game|video) chat\b|\bchat (?:box|room|history|buttons?|bots?|window|bubbles?|features?|support|app|widget|overlay|logs?|messages?|page|system|option|tab|icon|area|panel|bar|screen|commands?|moderation|filter|mode|function|integration|works?|working|loads?|is (?:broken|down|slow|empty|on|off|dead|not)|isn'?t|doesn'?t|does not|no longer|stopped|stop (?:working|loading)|freezes|crashes|listen button)\b")
ECRIRE = re.compile(r"\b(?:ecri[st]?\w*|redige\w*|affiche|panneau|carte|lettre|message|mail|sms|post|tweet|discours|legende|write|card|letter|sign|poster|caption|speech|says?|saying|text)\b")
_A_DIRE = re.compile(r"\b(?:il|elle|ca|bot|alerte|overlay|qui|it|he|she|that) (?:me |te |leur |lui )?(?:dit|dise|repond|affiche|ecrit|says?|posts?|shows?|displays?|writes?|replies)\b|\b(?:bot|alerte|overlay|alert)\b"); _QUAND = re.compile(r"\b(?:quand|lorsqu\w*|a chaque|si on|si quelqu'un|whenever|when|if someone|each time|doit|doivent|must|should)\b"); _CES = re.compile(r"\b(?:tradui\w+|translat\w+|corrige\w*|ces (?:\w+ )?phrases|these (?:\w+ )?(?:sentences|lines|phrases))\b")
def aparte(x, avant="", tout=""):
    """Ce morceau parle a quelqu'un d'autre. Un merci qui suit « ecris un post » est le texte a ecrire ; « no chat » en fin de morceau peut etre un refus : on garde."""
    y = re.sub(r"\bno chat(?=\W*$)", "objet", OBJET.sub("objet", cle(x))); m = APARTE.search(y)
    return bool(m) and not (re.search(r"\b(?:merci|than)", m[0]) and (ECRIRE.search(cle(avant)) and re.search(r"[,:]\s*$", avant) or _A_DIRE.search(cle(avant)) or _QUAND.search(y, m.end()) or _CES.search(cle(tout))))      # « il dit merci pour le sub, et merci pour les bits quand on donne » : ce que le bot doit dire
def morceaux(t):
    """Phrases et bouts de phrases ; un bout d'un ou deux mots reste colle a son voisin."""
    L = []
    for x in COUPE.split(t):
        if not x or not x.strip(): continue
        x = x.strip()
        if L and L[-1][-1] in ",;" and (len(x.split()) < 3 or len(L[-1].split()) < 3) and not aparte(x) and not aparte(L[-1]): L[-1] += " "+x
        else: L.append(x)
    return L
# ce qui se dit a quelqu'un d'autre : le code le reconnait seul
# un remerciement de live ouvre le morceau (« ok merci pour l'abo ») ; « ecris une lettre de merci pour les dons », « thanks for the 3 tips » s'adressent a l'IA
APARTE = re.compile(r"^(?:(?:ok|okay|oh|ah|aw+|hey|yo|wow|omg|bon|alors|et|and|so|mais|but|euh|uh|um),? )*(?:(?:thanks?|thank you|thx)(?: you)?(?: so much| a lot| \w+)? for the (?:subs?|gifted(?: subs?)?|raid(?! of)|bits?(?! of)|dono(?:s|tes?)?|follow(?:s|ers?)?(?!(?:-| )up)|prime(?! (?:rib|minister|numbers?|cut|steak|rate|time|example|video)\b)|\d+(?! \w)|\d+ (?:gifted|subs?|bits|months?|bucks|dollars))|merci (?:pour|a \w+ pour) (?:le|les|l'|ton) ?(?:subs?|abo(?:s|nnements?)?(?! (?:gratuit|d['e]|a |au |premium|mensuel|annuel|offert|que))|raid|dons?(?! d['e])|follow(?:s|ers?)?|bits))\b|\b(?:(?:shut up|calm down|relax),? chat|chat,? (?:shut up|calm down|relax|stop|no|chill|be quiet|listen)|(?:no|yo|guys|okay|ok|hey|what'?s up|lol no),? chat\b|(?:maman|papa|mum|mom|dad|cherie?|babe|mamie)\b.{0,30}\b(?:minutes?|secondes?|j'arrive|attends?(?=\W*$| ?[,.;!?…]| (?:stp|svp|un peu|un moment|une? (?:sec|min)|(?:deux|2|cinq|5|\d+) ?(?:s|sec|min|mn)|j'|je |non|ok|la$|maman|papa))|coming|hold on|one sec|wait|later|je (?:mange|finis|viens))|j'arrive (?:maman|papa)|j'arrive dans (?:une?|deux|trois|\d+) (?:sec\w*|min\w*)$|(?:i'?m )?coming (?:mom|mum|dad)|(?:ta gueule|tais[- ]toi|calme[- ]toi|vos gueules|taisez[- ]vous),? (?:le )?chat|le chat,? (?:ta gueule|calmez|taisez|arretez)|(?:okay |ok |bon |alors )?(?:where was i|ou j'en etais|j'en etais ou|what was i saying|je disais quoi)|(?:attends?|wait|hold on|deux secondes),? (?:on sonne|le chat|the dog|someone's at|mon tel|my phone)|bless you|a tes souhaits)\b")
LETTRES = "ABC"
SYST = """You read a message that a person dictated or typed for an AI. It is cut into numbered pieces. You do not answer it. For each piece, give one letter.

A = meant for the AI: a request, a rule, a prohibition, a question, a problem, a fact, a reason, a detail. Also any correction or change of mind.
B = NOT meant for the AI: said to someone else in the room (chat, viewers, mom, a friend, a dog), thanks for a donation or a sub, a sentence read aloud from someone else, talking to oneself with no information.
C = for the AI, but only for later: an idea to keep in mind and not to do now.

When in doubt, answer A."""
EX = [("1. thank you Kevin for the raid\n2. okay so the login page is broken\n3. guys stop spamming\n4. it shows a blank screen\n5. and later we could add avatars\n6. but not now", "1A".replace("A","B")+" 2A 3B 4A 5C 6C"),
      ("1. bon le tableau est trop large,\n2. oui papa je descends la poubelle après,\n3. réduis-le\n4. et garde les couleurs\n5. ah mince le chien\n6. surtout ne change pas les chiffres.", "1A 2B 3A 4A 5B 6A"),
      ("1. « mets des zombies partout » non mais il est fou lui\n2. je veux une forêt calme\n3. avec des biches\n4. un jour on fera la neige.", "1B 2A 3A 4C"),
      ("1. make the header smaller,\n2. I already told you twice,\n3. and don't touch the footer.\n4. no wait,\n5. touch it too", "1A 2A 3A 4A 5A")]
def lire(m, texte):
    """[(morceau, lettre)] ; None si le message n'a pas besoin de lecteur."""
    L = morceaux(texte)
    if not 2 <= len(L) <= 40: return None
    f = "root ::= "+" ".join(f'"{"" if i == 0 else " "}{i+1}" l' for i in range(len(L)))+"\nl ::= "+" | ".join(f'"{x}"' for x in LETTRES)
    r = m.dire(SYST, EX, "\n".join(f"{i+1}. {x}" for i, x in enumerate(L)), 6*len(L)+8, 0, 7, f)
    return list(zip(L, re.findall(r"[A-C]", r)))

CHAT_ANIMAL = re.compile(r"\b(?:mon|ma|ton|son|notre|votre|un|une|petit|gros|du|au|des|mes|my|your|her|his|our|a|pet|black|langue de) chat(?:te|on|s)?\b(?! (?:room|bot|vocal|box))|\bchat(?:te|on)? (?:qui (?:dort|mange|miaule)|miaule|dort|ronronne|vomit|mange|a vomi|noir|roux|sterilise|castre)")
# un merci n'est lance a quelqu'un du live que s'il parle d'un don, d'un abo, ou nomme la personne ; « le chien », « my phone » ne coupent la parole que s'ils surgissent (« ah mince le chien »), pas quand le message parle d'eux
_LIVE = r"(?:(?:the|all|those|your|le|les|l'|ton|ta|tes|\d+|an?|une?) ?)*(?:gifted|subs?|bits|dono\w*|dons?|donations?|raids?|follow\w*|prime|tips?|abos?|abonnements?|likes?|\d+)\b"
_SURGIT = r"(?:(?:^|[.!?,;] ?)(?:(?:et|and|non|no|bon|ok|euh|uh|oh|ah)[ ,.!]+)*(?:ah|oh|aie|mince|zut|merde|shit|damn|crap|oups|oops|attends?|wait|hold on|(?:une|deux) secondes?|one sec|putain|punaise)[ ,.!]+)"
INDICE = re.compile(r"\b(?:chat|viewers?|(?<!les )(?<!the )(?<!these )(?<!those )(?<!two )(?<!of )(?<!with )(?<!for )(?<!my )(?<!bad )(?<!nice )guys|(?<!avec )(?<!pour )(?<!tous )(?<!entre )(?<!que )les gars(?! (?:du|de|des|qui|d')\b)|(?<!my )(?<!our )(?<!your )(?<!for )(?<!ma )(?<!mon )(?<!ta )(?<!pour )(?<!de )(?<!with )(?<!avec )(?:mom|mum|dad|maman|papa|mamie),? (?:wait|one|two|i'm|i am|not|deux|une|attends?(?=\W*$| ?[,.;!?…]| (?:stp|svp|un peu|un moment|une? (?:sec|min)|(?:deux|2|cinq|5|\d+) ?(?:s|sec|min|mn)|j'|je |non|ok|la$|maman|papa))|j'arrive|je|oui|non|c'est bon)|(?:oui|non|(?<!j')(?<!on )(?<!nous )(?<!il )(?<!elle )(?<!qui )attends?|deux minutes|j'arrive|coming|yes|no|(?<!i )(?<!we )wait),? (?:mom|mum|dad|maman|papa|mamie)|thanks? (?:you )?(?:(?:so much|a lot|\w+) )?for (?="+_LIVE+r")|merci (?:beaucoup |bien |\w+ )?pour (?="+_LIVE+r")|(?<!meatball )(?<!sandwich )subs?(?! sandwich)|(?<!police )raid(?! ?\d| array| disks?)|dono\w*|where was i|j'en etais|(?<!quand )(?<!lorsqu')on sonne|someone's at|(?:mon tel|my phone)(?:'s| is)? (?:sonne|ringing|buzzing)(?! (?:pas|plus|jamais|trop|tout|dans)))\b|"+_SURGIT+r"(?:the dog|le chien|my dog|mon chien|my phone|mon tel|mon telephone)\b(?! (?:est|is|a|has|ne|won't|doesn't|keeps)\b)")
VOCATIF = re.compile(r"(?i)(?<=\bno) chat\b(?=[,.!]* (?:i|i['’]m|you|we|he|she|it|its|it['’]s|that['’]?s|they|stop|guys|not|don['’]?t|no|never|lol|what|why|bro)\b)|(?<=\byo) chat\b|(?<=\bnon) le chat\b(?=[,. ]+(?:on|je|j')(?! l(?:e |['’])))|(?:^|(?<=[.!?,] ))(?:okay |ok |yo |hey )?chat,\s*")
def sans_nom(t):
    """Retire le mot « chat » lance aux gens du live, jamais celui d'une chose."""
    O = [m.span() for m in OBJET.finditer(cle(t))] if len(cle(t)) == len(t) else []
    return VOCATIF.sub(lambda m: m[0] if any(a < m.end() and m.start() < b for a, b in O) else "", t)
# « Kevin ferme la porte », « et non Jeanne je mange pas maintenant » : un prenom en tete de phrase, puis un ordre ou une reponse
PRENOM = re.compile(r"(?:^|(?<=[.!?…] ))(?:(?:et|and|mais|but|oui|non|no|yes|yeah|ok|attends?|wait|hey|yo)[ ,]+)*(?P<p>[A-ZÀ-Ý][a-zà-ÿ]{2,})(?P<v>,| (?=(?:je|j'|i|i'm|tu|you|arrete\w*|stop|ferme\w*|close|shut|laisse|leave|viens|come|attends?|wait|baisse|turn|pose|put|donne|give|pas|not|what|quoi|deux|two)\b))")
def appel(x):
    from revision import natures
    m = PRENOM.search(x); return bool(m) and not any(n in ("verb", "adv", "adj", "prep", "conj", "intj", "pron", "det") for _, n, _ in natures(cle(m["p"]))) and cle(m["p"]) not in ("claude", "chatgpt", "gemini", "gpt")
def indice(x): return bool(INDICE.search(OBJET.sub("objet", CHAT_ANIMAL.sub("animal", cle(x)))))                   # « mon chat miaule » : la bete, pas le chat du live
def soupcon(texte): return indice(texte) or appel(texte)
RACONTE = re.compile(r"^(?:(?:and|et|so|but|mais|the|my|le|mon) )*(?:chat|viewers?|guys|les gars|(?:les )?viewers) (?!(?:stop|calm|relax|shut|chill|listen|wait|look|no|yes|yo|please|come|go|be|help|thanks|merci|non|oui|on|je|i|you|we|vous|tu|(?:arret|calm|tais|ecout|regard|attend)\w*)\b)[a-z']+[,;.!? ]*$")
def fait_colle(x):
    """Le fait dit juste avant ou juste apres un bout de deux mots qui parle du live (« chat snitched ») : lui s'adresse a l'IA. Rien si le bout interpelle quelqu'un (« chat, », « oui maman, »), car son voisin lui parle aussi."""
    P = [y for y in re.split(r"(?<=[,;])\s+", x) if y.strip()]; F = [y for y in P if not RACONTE.match(cle(y))]
    return " ".join(F) if len(F) < len(P) and sum(len(y.split()) for y in F) >= 3 and not any(indice(y) or appel(y) or aparte(y) for y in F) else ""
# ---------- sans ponctuation, un aparte emportait toute la demande : on ne retire que ses propres mots ----------
_COURT = re.compile(APARTE.pattern.replace(".{0,30}", ".{0,30}?")); COURT = 14; RESTE = 6
_SUITE = re.compile(r"[\s,]*(?:j'arriv\w+|j'arrice|jarrive|je (?:viens|finis|mange apres|descends)|i'?m coming|coming|dans (?:une?|deux|trois|cinq|\d+) (?:sec|min)\w*|in (?:a|one|two|five|\d+) (?:sec|min)\w*|attends?|wait|hold on|one sec\w*|deux sec\w*|stp|svp|please|pls|merci|thanks|ok|promis|maman|papa|mom|mum|dad|chat)(?![\w'])")
_FAIT = re.compile(r"\d|€|\$|\b(?:"+"|".join("lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday janvier fevrier avril juin juillet aout septembre octobre novembre decembre january february april june july august september october november december rouge bleue? verte? jaune noire? blanche? blanc violette? grise? red blue green yellow black white purple pink gr[ea]y".split())+r")\b|\b(?:pas d[e']|sans|aucune?|no|without|not|don'?t|ne \w+ (?:pas|rien)|jamais|never)\b|\w\.\w|\w[_@/]\w|\w\(")
def fait_sur(x):
    """Un chiffre, un jour, une couleur, un refus, un fichier, un lien, un nom propre : la demande de quelqu'un, pas une parole en l'air."""
    return bool(_FAIT.search(cle(x)) or re.search(r"(?<=[^\W_] )[A-ZÀ-Ý][a-zà-ÿ]{2,}|\w\(\)", x))
def tailler(x):
    """Le morceau sans les seuls mots de l'aparte ; "" s'il n'etait que cela. S'il reste un fait dans un bout trop court pour etre compris seul (« attends maman je viens vendredi »), le morceau reste entier."""
    k = cle(x); m = _COURT.search(k)
    if not m or len(k) != len(x): return x
    j = m.end()
    while (z := _SUITE.match(k, j)) and z.end() > j: j = z.end()
    avant, apres = x[:m.start()].rstrip(" ,;"), x[j:].lstrip(" ,;"); n = [len(re.findall(r"\w+", y)) for y in (avant, apres)]; f = [fait_sur(y) for y in (avant, apres)]
    if sum(n) < RESTE: return x if any(f) else ""
    if not any(f) and sum(n)+len(re.findall(r"\w+", x[m.start():j])) <= COURT: return ""
    return ", ".join(y for y in (avant, apres) if re.search(r"\w", y))
def retirer(brut, entier, net):
    """brut sans les apartes qui separent entier de net. None si un seul des bouts retires n'y est pas retrouve mot pour mot : le doute laisse l'ancien chemin."""
    from difflib import SequenceMatcher
    M = lambda t: re.findall(r"[\w']+", t); A, B = M(entier), M(net); s = brut
    for op, a, b, c, d in SequenceMatcher(None, [cle(x) for x in A], [cle(x) for x in B], False).get_opcodes():
        if op == "equal": continue
        if op != "delete": return None
        r = re.compile(r"(?i)(?<!\w)"+r"\W+(?:(?:euh+|heu+|uh+|um+|hein|genre|bah|ben)\W+)*".join(map(re.escape, A[a:b]))+r"(?!\w)[\s,;.!?…]*"); L = list(r.finditer(s))
        if len(L) != 1: return None
        x, y = s[:L[0].start()].rstrip(" ,;"), s[L[0].end():]; s = (x+(" " if x[-1:] in ".!?…\n" else ", ") if re.search(r"\w", x) and re.search(r"\w", y) else x)+y
    return s.strip()
def recoller(L):
    s = " ".join(L).strip(); s = re.sub(r"([.!?])\s*[,;]\s*", r"\1 ", s); s = re.sub(r"^[\s,;]+", "", s); s = re.sub(r",\s*$", ".", s); s = re.sub(r"(?:,\s*)?\b(?:et|and),\s+", ", ", s); return re.sub(r"\s+,", ",", s)
def sans_apartes(texte, m=None):
    """Rend le message sans les apartes. Sans moteur : seulement ce que le code reconnait a coup sur."""
    if not soupcon(texte): return texte
    L = morceaux(texte); R = lire(m, texte) if m else None
    long_ = lambda x: len(re.findall(r"\w+", x)) > COURT
    for i, x in enumerate(L):                                                                # l'aparte colle a la demande : ses mots partent, la demande reste
        if (long_(x) or fait_sur(x)) and aparte(x, L[i-1] if i else "", " ".join(L[:i])) and (y := tailler(x)): L[i] = y if y != x else "\0"+x
    garde = [x for i, x in enumerate(L) if x[0] == "\0" or not aparte(x, L[i-1] if i else "", " ".join(L[:i])) and not (R and len(R) == len(L) and R[i][1] == "B" and not long_(x) and (indice(x) or appel(x)))]
    # « somebody has like nine million, chat snitched, » : le bout trop court avait ete colle a son voisin, et le fait partait avec lui
    for i, x in enumerate(L):
        if x not in garde and (f := fait_colle(x)): L[i] = f; garde = [y for y in L if y in garde or y == f]
    # « ok chat, make it blue » : le morceau parle a l'IA, seul le mot part. Et jamais plus de la moitie du message.
    for i, x in enumerate(L):
        if x not in garde and re.search(r"\b(?:not|don't|make|fix|add|want|need|write|change|remove|find|veux|mets|fais|ajoute|repare|ecris|redige|corrige|enleve|supprime|explique|refais|resume|traduis|trouve|jamais|never)\b", cle(x)): garde = [y for y in L if y in garde or y == x]
    garde = [x.lstrip("\0") for x in garde]; s = sans_nom(recoller(garde)) if garde else texte
    return s if 4*len(re.findall(r"\w+", s)) >= len(re.findall(r"\w+", texte)) and len(s.split()) >= 2 else sans_nom(texte)
