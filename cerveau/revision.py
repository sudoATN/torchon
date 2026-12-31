"""Les changements d'avis, par TYPE de fait. « 15 for 30min no wait 18 » : 18 n'a pas d'unite, il remplace donc 15 (un prix), jamais 30 min.
L'ancien code remplacait le dernier nombre venu. Ici chaque valeur a une nature (duree, heure, argent, jour, couleur, lieu...), et seule une valeur de meme nature peut en remplacer une autre.
Rend aussi la liste des decisions (ancien, nouveau) : le controleur s'en sert pour verifier le texte final. Sans IA, quelques millisecondes."""
import bisect, vite, re, sqlite3, unicodedata
from ligature import lie
from functools import lru_cache
from pathlib import Path
from nombres import abrite
from abri import a_l_abri, serrer, JETON
DICO = Path(__file__).resolve().parent.parent/"dictionnaire"

# ---------- les unites ----------
UNITES = {
"argent": r"€|\$|£|euros?|eur|balles?|francs?|chf|dollars?|bucks?|usd|quid|pounds?|livres sterling|boules|centimes?|cents?",
"duree": r"ms|millisecondes?|min|mins|minutes?|sec|secs|secondes?|seconds?|jours?|days?|semaines?|weeks?|mois|months?|ans?|annees?|years?|heures?|hours?|hrs?|nuits?|nights?|s",
"heure": r"h|am|pm|heure pile|o'?clock",
"part": r"%|pour ?cents?|percent",
"longueur": r"km|kms|kilometres?|metres?|m|cm|mm|miles?|feet|foot|ft|inch(?:es)?|pouces?|px|pixels?",
"poids": r"kg|kgs|kilos?|grammes?|g|lbs?|pounds|oz|tonnes?",
"donnees": r"go|gb|mo|mb|ko|kb|to|tb|gigas?|megas?",
"vitesse": r"bpm|fps|km/h|kmh|mph|ips",
"volume": r"litres?|l|cl|ml|liters?",
"rang": r"e|eme|ieme|er|ere|st|nd|rd|th"}
_U = {k: re.compile(r"(?:"+v+r")(?![a-z0-9])") for k, v in UNITES.items()}
LETTRES = {w: str(i) for i, w in enumerate("zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split())}
LETTRES.update({"vingt": "20", "trente": "30", "quarante": "40", "cinquante": "50", "soixante": "60", "cent": "100", "mille": "1000"})
LETTRES.update({w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())})
LETTRES.update({"thirty": "30", "forty": "40", "fifty": "50", "sixty": "60", "hundred": "100", "thousand": "1000"})
_NL = "|".join(sorted((w for w in LETTRES if w not in ("un", "one", "cent")), key=len, reverse=True))
NOMBRE = re.compile(rf"(?<![\w.,])(?P<d>[$€£])?(?P<n>(?<!iphone )(?<!galaxy )(?<!pixel )(?<!ps )(?<!windows )(?<!version )(?<!taille )(?<!salle )(?<!page )(?<!niveau )(?<!article )(?<!route )(?<!numero )(?<!modele )(?<!xbox )(?<!gopro )(?<!mario )(?<!fifa )(?<!gta )(?<!rtx )\d{{1,3}}(?:[ \u00a0\u202f]\d{{3}})+(?=[ \u00a0\u202f]?(?:€|\$|£|euros?|francs?|chf|dollars?|balles|km|m2|kg|k)(?![a-z0-9]))|\d+(?:[.,]\d+)?k(?!\w)|\d+(?:[.,:]\d+)*|(?:{_NL})\b|(?:une?|one)(?= (?:minutes?|heures?|jours?|semaines?|mois|hour|minute|day|week|month|year|an)\b))(?P<h>[hm]\d{{2}}(?![\da-z]))?")

# ---------- les familles de mots qui se remplacent entre eux ----------
FAMILLES = {
"jour": "lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday lun mar mer jeu ven sam dim demain apres-demain aujourd'hui tomorrow today tonight ce-soir weekend week-end",
"mois": "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre january february march april may june july august september october november december sepq",      # « sepq » : le « sept 12 » anglais, cache aux nombres (nombres.masquer)
"moment": "matin midi aprem apres-midi soir soiree nuit morning noon afternoon evening night midnight minuit",
"saison": "printemps ete automne hiver spring summer autumn fall winter",
"couleur": "rouge bleu bleue vert verte jaune noir noire blanc blanche rose orange violet violette gris grise marron beige turquoise dore doree argente bordeaux creme kaki saumon lavande ivoire corail menthe olive red blue green yellow black white pink purple grey gray brown gold silver teal navy cyan magenta neon",
"place": "gauche droite haut bas milieu centre left right top bottom middle center centre corner coin",
"taille": "petit petite grand grande gros grosse moyen moyenne enorme mini minuscule small big large medium huge tiny bigger smaller",
"fois": "double triple quadruple",
"langue": "francais anglais espagnol allemand italien chinois japonais arabe portugais russe french english spanish german italian chinese japanese arabic portuguese russian korean coreen",
"outil": "python javascript typescript java php ruby rust go lua c++ c# swift kotlin html react vue svelte angular unity unreal godot roblox blender photoshop figma canva excel word notion wordpress shopify discord insta instagram tiktok youtube facebook linkedin twitter snapchat whatsapp twitch capcut premiere iphone android ios windows mac linux ps5 xbox switch steam telephone tablette ordi ordinateur phone tablet laptop desktop pc",
"proche": "pere mere papa maman frere soeur oncle tante cousin cousine mamie papi copain copine mari femme patron boss chef collegue pote ami amie voisin voisine prof dad mom mum father mother brother sister uncle aunt grandma grandpa boyfriend girlfriend husband wife coworker friend neighbor neighbour teacher roommate landlord proprio",
"style": "aquarelle peinture dessin bd manga anime photo realiste cartoon crayon pixel collage gouache watercolor painting drawing realistic sketch retro vintage minimaliste minimalist gothique gothic futuriste futuristic cyberpunk medieval western",
"plat": "pizza pates pasta burger burgers sushi sushis tacos lasagnes lasagna risotto salade salad soupe soup poulet chicken boeuf beef poisson fish crepes gateau cake tarte brownies cookies curry ramen",
"animal": "chien chat lapin cheval hamster poisson oiseau perroquet dog cat rabbit horse bird parrot puppy kitten chiot chaton requin shark loup wolf ours bear lion tigre tiger dragon",
"prenom": "paul marie julien sophie thomas kevin emma sarah anna tom lucy mathieu matthieu julie marc nadia lea lucas hugo louis louise jules leo theo nathan enzo maxime alexandre antoine nicolas pierre jean jacques michel philippe patrick bernard laurent olivier sebastien christophe vincent david daniel samuel simon martin arthur adam gabriel raphael ethan noah liam mia chloe manon camille ines jade alice zoe eva clara laura lisa elise claire charlotte juliette margot pauline mathilde amelie aurelie celine isabelle nathalie sandrine valerie veronique catherine christine monique francoise karim mohamed mehdi yassine amine fatima yasmine leila omar ali ahmed john james robert michael william richard charles steve kate jack harry oliver george henry peter brian eric ryan jason kyle tyler josh matt chris nick mike dave dan ben alex susan karen linda mary jennifer jessica ashley emily olivia ava sophia amy rachel hannah megan lauren rebecca jane nina carla marco luca carlos pedro maria ana",
"ville": "paris lyon marseille toulouse nantes bordeaux lille rennes strasbourg montpellier grenoble geneve lausanne zurich berne bale annecy bruxelles anvers liege londres london manchester liverpool dublin edinburgh berlin munich hambourg hamburg francfort frankfurt cologne vienne vienna prague budapest varsovie warsaw rome milan milano naples venise venice florence turin madrid barcelone barcelona valencia seville malaga lisbonne lisbon porto amsterdam rotterdam copenhague copenhagen stockholm oslo helsinki athenes athens istanbul moscou moscow kiev boston chicago miami seattle denver austin dallas houston toronto montreal quebec vancouver mexico tokyo osaka kyoto seoul pekin beijing shanghai singapour singapore bangkok bali dubai marrakech casablanca tunis alger dakar abidjan sydney melbourne auckland rio",
}
FAMILLE = {}
for _k, _v in FAMILLES.items():
    for _m in _v.split(): FAMILLE.setdefault(_m, _k)
DET = [set(x.split()) for x in ("un une des du", "le la les", "mon ma mes notre nos", "ton ta tes votre vos", "son sa ses leur leurs", "a au aux", "the", "a an", "my our", "your", "his her their", "in", "at", "on", "for", "with", "to", "en", "dans", "sur", "pour", "avec", "chez", "par", "sous")]
VIDES = set("""a ai as au aux avec c ca ce ces cette c'est comme d de des dans donc du elle elles en encore est et etait etre euh faire fais fait faut genre il ils j je j'ai jamais l la le les leur lui m ma mais me meme mes moi mon n ne non nous on ont ou par parce pas plus pour qu que qui rien s sa sans se ses si son sont sur t ta te tes toi ton tout tous toute tres trop tu un une va veux vers y
the an and are at be but can do does don't for from get got had has have he her him his how i i'm if in is isn't it it's its just like make me my no not of off on or our out she so that that's the their them then there they this to too up us was we what when where which who why will with would you your nothing
juste just vraiment really peut-etre maybe stp please svp bien ok okay oui yes yeah ouais alors then apres after avant before aussi also toujours always voila bref en-fait""".split())

# ---------- ce qui annonce un changement d'avis ----------
_H = r"(?:(?:ah|euh|heu|hum|hm+|uh|um|oh|oups|oops|enfin|bon|mince|zut|merde|shit|ouais|et|mais|but|well|like)[\s,.…]+)*"
_CHOSE = r"(?:itch|surface|match|chord|balance|ball|pose|key|nerve|deal|tone|ticket|card|record|spot|paint|cake|call|trip|jump|appointment|recipe|happen|work|clear|easier|better)\b"      # « scratch that itch », « make that cake » : « that » montre une chose, rien n'est corrige
FORT = (r"no+ wait(?: no+)?|wait(?:,? wait)* no+|wait actually|actually wait|actually no+|no+ actually|no+,? (?:make|let's make) (?:it|that|them)|make that(?! "+_CHOSE+r")|scratch that(?! "+_CHOSE+r")|strike that(?! "+_CHOSE+r")|never ?mind|nvm|(?:(?:sorry|pardon|oups|oops|my bad)[\s,.…]+)?(?:i mean|i meant|je voulais dire|je veux dire)|or rather|sorry,? no+|no+,? sorry|my bad|correction|(?:(?:non|nan|nah|no+|lol|mdr)[\s,]+)?(?:je |j)(?:deconne|rigole|plaisante)(?! (?:pas|plus)\b)|jk|(?:just |nah |no )?kidding(?! me\b)|"
        r"(?:non|nan|nn|nope)[\s,.…]*(?:attends?|en fait|pardon|plutot|finalement|je (?:me suis trompee?|voulais dire)|c'est pas ca)|attends?[\s,]*(?:non|nan)|en fait[\s,]*(?:non|nan)|enfin (?:non|nan)|(?:non|nan)[\s,]+(?:non|nan)|ou plutot|enfin plutot|euh (?:non|nan)|ah (?:non|nan)|et puis non|(?:non|nan) mais|finalement")
MARQUE = re.compile(rf"[\s,;.…:!-]*(?<![\w']){_H}(?:(?P<fort>{FORT})|(?P<faible>non|nan|nah|nope|no+|wait|attends?|en fait|actually|pardon|sorry|euh|uh|um|enfin))(?![\w'])[\s,;.…:!-]*(?:(?:en fait|plutot|finalement|pardon|attends?|wait|actually|rather|disons|make (?:it|that|them)|let's (?:say|do|go with)|go with|say|mets?(?:[- ](?:le|la|les|moi|en))?|mettez|je prefere|allez|bon allez|on va dire|prends|c'est|it's|ce sera|plutot|(?:bon|ok|okay|well)(?=[\s,]+(?:\d|[a-z]{3,9} \d)))[\s,]+)*")
APRES = re.compile(r"^[\s,]*(?:pardon|sorry|je veux dire|je voulais dire|i mean|i meant|plutot|rather|instead|en fait|actually|finalement|a la place|du coup|my bad|ouais|oui|yeah|yes|voila)(?![\w'])")
FIN = re.compile(r"[.!?\n;]")

class _Sans(dict):
    def __missing__(s, c): d = unicodedata.normalize("NFD", chr(c)); s[c] = c if len(d) == 1 else ord(d[0]); return s[c]
_SANS = _Sans({ord("’"): "'", ord("œ"): "o", ord("æ"): "a"})
@vite.garder(1024)
def cle(x): return x.lower().translate(_SANS)                                           # sans accents, meme longueur que le texte ; une table apprise au fur et a mesure : cette fonction est appelee partout

@lru_cache(4096)
def natures(m):
    """Les natures d'un mot dans les deux dictionnaires ; vide = mot inconnu (souvent un nom propre)."""
    N = set()
    for l in ("fr", "en"):
        f = DICO/(l+".db")
        if not f.exists(): continue
        b = sqlite3.connect(f.as_uri()+"?mode=ro", uri=True)
        try: N |= {(l, str(x[0])[:4], bool(x[1])) for x in b.execute("select nature,lemme from m where cle=? limit 12", (m,))}
        finally: b.close()
    return frozenset(N)
def nominal(m):
    """Peut etre un nom ou un nom propre, et n'est pas un petit mot."""
    if m in VIDES or len(m) < 3: return False
    N = natures(m); return not N or any(n == "noun" for _, n, _ in N)
def verbal(m): return any(n == "verb" for _, n, _ in natures(m)) and not any(n == "noun" and not d for _, n, d in natures(m))

_MOIS = "janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|january|february|march|april|may|june|july|august|september|october|november|december"; _QUANTIEME = re.compile(rf"(?:er|st|nd|rd|th)? (?:of )?({_MOIS})(?![\w-])"); _QUANTIEME2 = re.compile(rf"(?<![\w-])({_MOIS}) (?:the )?$")
_VERS = re.compile(r" (?!(?:de|et|pour|max|en|sur|ou|ssd|hdd|libres?|mais|non)\b)[a-z0-9]")      # « 50 to anna », « 12 to 15 », « 20 to get ready » : pas des teraoctets
class Valeur:
    """Un nombre et son unite, avec sa place dans le texte."""
    __slots__ = ("i", "j", "k", "n", "type", "devant", "suivant", "mois")
    def __init__(s, m, t):
        s.i, s.j = m.start("n"), m.end("n"); s.devant = bool(m.group("d")); s.n = LETTRES.get(m.group("n"), "1" if m.group("n") == "une" else re.sub(r"\s", "", m.group("n"))); s.type = "argent" if m.group("d") else ""; s.k = s.j
        if s.n[-1:] == "k": s.n = str(round(float(s.n[:-1].replace(",", "."))*1000))      # « 1,2k » vaut 1200
        if m.group("h"): s.type, s.k, s.j = "longueur" if m.group("h")[0] == "m" else "heure", m.end("h"), m.end("h")
        elif re.fullmatch(r"\d{1,2}:\d{2}", m.group("n")):
            s.type = "heure"; u = re.compile(r" ?(?:am|pm)(?![a-z0-9])").match(t, s.j); s.k = u.end() if u else s.k
        if not s.type or s.devant:
            e = re.match(r" ?", t[s.j:]).end()
            for nom, r in _U.items():
                u = r.match(t, s.j+e)
                if u and not (nom == "volume" and u[0] == "l" and t[u.end():u.end()+1] == "'") and not (u[0] == "to" and _VERS.match(t, u.end())) and not (nom == "duree" and u[0] == "s" and e): s.type = s.type or nom; s.k = u.end(); break
        x = re.match(r"\s+([a-z][a-z'-]+)", t[s.k:]); s.suivant = x[1] if x and x[1] not in VIDES and x[1] not in ("grand", "maxi", "max", "maximum", "tops", "top", "minimum", "environ", "pile", "maintenant", "now", "finalement", "euros", "final", "finale", "definitif", "answer", "voila", "quoi", "hein", "like") else ""
        k = _QUANTIEME.match(t, s.j) or _QUANTIEME2.search(t, max(0, s.i-12), s.i); s.mois = k[1] if k and not s.type.strip("rang") else ""      # « 28 fevrier », « june 20 »
@vite.retenir(256)
def valeurs(t): return [Valeur(m, t) for m in NOMBRE.finditer(t)]
def valeur_en_tete(t, i):
    m = NOMBRE.match(t, i); return Valeur(m, t) if m else None
MOT = re.compile(r"(?:(?<=\bl')|(?<=\bd')|(?<![a-z0-9'+#-]))(?!(?:l|d|j|m|t|s|c|n|qu)')[a-z][a-z0-9+#'-]*")

NIE = re.compile(r"\b(?:pas|plus|not|instead of|au lieu d[eu]|rather than|plutot que)\s+(?:(?:le|la|du|de|the|a) )?$")      # « le 3 et plus le 1er, enfin non le 5 » : c'est le 3 qui change
_PRIX = re.compile(r"\b(?:prix|prices?|tarifs?|coute|costs?|charge|pay\w*|fais payer|rates?)\b"); _PAR = re.compile(r" ?[x×/] ?\d| (?:par|by|sur|out of) \d"); _AVANT_LUI = re.compile(r"\d(?: ?[x×/] ?| (?:par|by|sur|out of) )$")      # « 20 x 30 », « 3 sur 5 » : deux nombres qui n'en font qu'un
_COLLE = re.compile(r"(?: (?:a|at|le|the|avec|with|chez|pour|for|de|du|en|in))* ")
_A_LHEURE = re.compile(r"\b(?:at|a|vers|by) $")
@vite.retenir(16)
def _debuts(t): return [m.start() for m in NOMBRE.finditer(t)]
def _avant(t, i, deb):
    """Les six derniers nombres avant la marque, dans la phrase ou tout pres : on remonte depuis la marque, jamais depuis le debut d'un long message."""
    A = []; s = t[:i]; L = _debuts(t)
    for p in reversed(L[max(0, (n := bisect.bisect_left(L, i))-40):n]):
        if not (m := NOMBRE.match(s, p)): continue
        x = Valeur(m, s)
        if x.i < deb and i-x.k >= 60: break
        if x.k <= i+1 and not NIE.search(s, max(0, x.i-40), x.i): A.append(x)
        if len(A) == 6: break
    return A[::-1]
_COMPL = re.compile(r" (?:de |d'|of |pour |for )(?:(?:la|le|les|the|mon|ma|my) |l')?([a-z][\w-]+)")
def _compl(t, k): x = _COMPL.match(t, k); return x[1] if x else ""
@vite.garder(1024)
def _nombre(t, i, j, fort):
    """i : debut de la marque ; j : ce qui suit. Rend (a, b, neuf_i, neuf_j) : t[a:b] est remplace par t[neuf_i:neuf_j]."""
    p = re.match(r"(?:(?:a|at|de|of|pour|for|vers|genre|like|about|environ|plus|just|juste|only|le|the|on est|on sera|we're|in|en|dans)\s+){0,2}", t[j:]).end(); k = re.match(rf"({_MOIS}) (?:the )?(?=\d)", t[j+p:]); p += k.end() if k and re.search(rf"\b{k[1]} (?:the )?\d+", t[max(0, i-60):i]) else 0; v = valeur_en_tete(t, j+p)      # « june 17 no 14 no ok june 20 »
    if v is None and re.match(r"(?:un|une|one)\b", t[j:]) and valeurs(t[max(0, i-25):i]):
        return None
    if v is None: return None
    deb = max([m.end() for m in FIN.finditer(t, max(0, i-2000), i)] or [0]); A = _avant(t, i, deb)
    if v.mois: A = [x for x in A if x.mois or not x.type and not x.suivant and i-x.k < 14]
    else: A = [x for x in A if not x.mois or not v.suivant and i-x.k <= 1 or not v.suivant and i-x.k <= 11 and t[x.k:i].strip(" ,;.") == x.mois]                    # un nombre nu plus loin ne change pas une date
    if v.type and v.type != "rang" and not v.mois: A = [x for x in A if not x.mois]                 # « january 28 i meant at 5am » : une heure ne remplace pas une date
    if not A: return None
    if v.type:
        M = [x for x in A if x.type == v.type]
        if M and (c := _compl(t, v.k)):
            N = [x for x in M if _compl(t, x.k)[:5] == c[:5]]
            if len(N) == 1: M = N
            elif _compl(t, M[-1].k): return None
        if M: x = M[-1]; return x.i-(1 if x.devant else 0), max(x.k, x.j), v.i-(1 if v.devant else 0), max(v.k, v.j)
        if v.type == "argent": M = [x for x in A if not x.type and not x.suivant]
        elif v.type == "heure": M = [x for x in A if not x.type and not x.suivant]
        elif v.type == "duree": M = [x for x in A if not x.type and not x.suivant]
        else: M = [x for x in A if not x.type]
        if M and i-M[-1].k < 30: x = M[-1]; return x.i, x.j, v.i-(1 if v.devant else 0), max(v.k, v.j)
        return None
    # le nouveau nombre n'a pas d'unite
    if v.suivant:                                                                          # « 3 ennemis non 4 ennemis », « 4 potes nan 5 amis »
        M = [x for x in A if x.suivant and (x.suivant[:4] == v.suivant[:4])]
        z = re.match(r"\s*[a-z'-]+(?: et| and|,)? \d+ ([a-z]{3,})", t[v.j:])
        if M and z and any(x.suivant[:3] == z[1][:3] and x is not M[-1] for x in A if x.suivant): return None      # « 2 mecs 2 meufs, euh 3 meufs 1 mec » : tout le compte change, l'IA le fait
        if M: return M[-1].i, M[-1].j, v.i, v.j
        if not nominal(v.suivant) or i-A[-1].k > 24: M = A[-1:]
        else: return None
        if M[-1].suivant and nominal(v.suivant) and not fort: return None
        return M[-1].i, M[-1].j, v.i, v.j
    nus = [x for x in A if not x.type and not x.suivant]; colle = [x for x in A if i-x.k <= 1]; x = A[-1]     # « 15h nan 16 » : colle a la marque
    if _AVANT_LUI.search(t[:x.i]) or _PAR.match(t, v.j): return None                       # « 30 out of 40, no 35 », « 120 par 80, non 140 par 80 » : lequel des deux ? blocs() change les deux d'un coup ou personne
    if len(A) > 1 and (k := _COLLE.match(t, v.j)) and (k[0] != " " or re.match(r"\d{3}(?!\d)", t[k.end():])) and valeur_en_tete(t, k.end()) and not BORNES.match(t, v.j): return None     # « for 4 at 7, no for 6 at 8 »
    if x.type.strip("rang") and nus and len(t[nus[-1].k:x.i]) < 12 and (_A_LHEURE.search(t[:v.i]) or not _A_LHEURE.search(t[:nus[-1].i])) and not _PRIX.search(t, deb, i): return None      # « i want 15 for 30min no wait 18 », « pour 4 a 7h, non 5 » : lequel ?
    if x.suivant and re.fullmatch(re.escape(x.suivant)+r"[\s,]*", t[x.k:i].lstrip()): pass     # « a table at 8 for 4 people, no 5 » : le nombre et son nom touchent la marque, l'heure plus loin n'est pas en cause
    elif colle and not (nus and colle[-1].type == "duree" and _PRIX.search(t, deb, i) and not any(x.type == "argent" for x in A)): x = colle[-1]      # le prix a deja sa monnaie : un nombre nu ne le concerne plus
    elif nus and nus[-1] is not x and x.suivant or nus and len(A) > 1 and i-nus[-1].k > 30: return None      # un nombre nu trop loin, un autre plus pres : l'IA decide
    elif nus: x = nus[-1]
    if i-x.k > 70 or not t[v.i].isdigit() and t[x.i].isdigit() and i-x.k > 6: return None      # « 6 tonight, one is vegetarian, no wait two are »
    return x.i, (x.k if x.type == "rang" else x.j), v.i, v.j

_LIENS = re.compile(r"[\s,]*(?:(?:a|to|at|le|the|de|from|vers|around|on|en|in|pour|for|des) ?)*")
_PLAGE = re.compile(r"\s*(?:to|a|until|till|-)\s*")      # « from 3pm to 5pm no wait from 4pm to 6pm »
def _lot(t, i, j):
    """« 3 red apples no wait 5 green apples » : le nombre et l'adjectif changent ensemble, sinon l'ancien nombre resterait."""
    x = re.search(r"(?<![\w.,:/-])(\d+) ([a-z]{3,}) ([a-z]{3,})[\s,]*$", t[max(0, i-50):i]); y = re.match(r"(\d+) ([a-z]{3,}) ([a-z]{3,})\b", t[j:])
    if x and y and x[1] != y[1] and (x[2] == y[2] or x[3] == y[3]) and not {x[2], x[3], y[2], y[3]} & VIDES: d = max(0, i-50); return d+x.start(), d+x.end(3), j, j+y.end()
@vite.garder(1024)
def _serie(t, i, j):
    """« monday at 3pm no wait tuesday at 4pm » : tout le couple change, sinon les deux heures resteraient."""
    def suite(a, b):
        L = [(x.type or "nu", x.i-(1 if x.devant else 0), max(x.j, x.k)) for x in valeurs(t[a:b]) if x.type or not x.suivant or x.suivant in FAMILLE]; L += [(FAMILLE[m[0]], m.start(), m.end()) for m in MOT.finditer(t[a:b]) if m[0] in FAMILLE and not any(p <= m.start() < q for _, p, q in L)]
        return [(k, a+p, a+q) for k, p, q in sorted(L, key=lambda z: z[1])]
    deb = max([m.end() for m in FIN.finditer(t, 0, i)] or [0]); fin = FIN.search(t, j); A = suite(deb, i); B = suite(j, fin.start() if fin else len(t)); colle = lambda L: all(_LIENS.fullmatch(t[x[2]:y[1]]) for x, y in zip(L, L[1:]))
    for n in (3, 2):
        x, y = A[-n:], B[:n]
        if any(p[0] == q[0] and p[0] in ("prenom", "ville", "proche") and t[p[1]:p[2]] != t[q[1]:q[2]] and any(t[o[1]:o[2]] == t[q[1]:q[2]] for o in A[:-n]) for p, q in zip(x, y)): return None
        if len(x) == len(y) == n and [z[0] for z in x] == [z[0] for z in y] and (len({z[0] for z in x}) == n or n == 2 and x[0][0] in ("heure", "jour") and _PLAGE.fullmatch(t[x[0][2]:x[1][1]]) and _PLAGE.fullmatch(t[y[0][2]:y[1][1]])) and i-x[-1][2] <= 1 and _LIENS.fullmatch(t[j:y[0][1]]) and colle(x) and colle(y): return x[0][1], x[-1][2], y[0][1], y[-1][2]
    return None

_GENRES = ("jour", "mois", "couleur", "saison", "moment", "langue", "taille", "fois", "place")
_REFUSE = r"(?:pas|plus|sans|aucune?|zero|no|not|without|never|jamais)"
def meme_genre(t, a, b, c, d):
    """t[c:d] peut-il prendre la place de t[a:b] ? Un jour ne cede qu'a un jour, un nombre a un nombre, un mot connu a un mot connu. Un mot inconnu (« jrigole », « ndek ») ou un refus maintenu : on ne touche a rien, l'IA lira tout."""
    v, n = t[a:b], t[c:d]; V, N = ([m[0] for m in MOT.finditer(x)] for x in (v, n)); g = lambda L, x: {FAMILLE[w] for w in L if FAMILLE.get(w) in _GENRES} | ({"nombre"} if NOMBRE.search(x) else set())
    if bool(JETON.search(v)) != bool(JETON.search(n)): return False                          # un nom de fichier ne cede qu'a un nom de fichier
    if (_QUANTIEME2.search(t, max(0, a-12), a) or re.match(rf"\d+ (?:{_MOIS})(?![\w-])", t[a:])) and re.match(rf"\d+ (?!(?:at|a|for|in|with|and|et|pour|please|pls|stp|final|finalement|vers|{_MOIS}|{_MF}|{_MOL}|nn|oups|oops|euh|uh|jk|je|i|c'est)(?![\w-]))[a-z]{{2,}}", t[c:]): return False      # « on may 3 no wait 8 ppl » : des gens, pas une date
    A, B = g(V, v), g(N, n)
    if A or B: return bool(A & B) or not A and not NOMBRE.search(n) and len(V) > 1 or bool(re.search(r"\d", n) and re.search(r"\b(?:midi|minuit|noon|midnight)\b", v) or re.search(r"\d", v) and re.search(r"\b(?:midi|minuit|noon|midnight)\b", n))
    if re.search(rf"\b{_REFUSE} (?:de |d'|any |the |du |des )?$", t[:a]) and not re.search(rf"\b{_REFUSE}\b", t[b:c]): return False                 # « pas de commentaires non mais wesh » : l'interdit tient
    x = next((w for w in reversed(V) if w not in VIDES), "")
    if x and re.search(rf"\b{_REFUSE} (?:de |d'|any |the |du |des |un |une )?{re.escape(x)}(?![\w-])", t[c:c+60]): return False                    # « des photos, je rigole pas de photos »
    return not (len(N) == 1 and not natures(N[0]) and N[0] not in FAMILLE and V and natures(V[-1]))
_OUPS = r"(?:[\s,;.…]+(?:oups|oops|euh+|heu+|uh+|um+|ah|oh|merde|mince|zut|shit|pardon|sorry|non|nan|nah|no|enfin|wait|attends?))+[\s,;.…]+"
_REPENTI = re.compile(rf"(?P<e>{_OUPS})(?:(?:le|la|the|en|in|a|at|on|du|au) )?(?P<y>[^\s,;.!?]+(?: [^\s,;.!?]+)?)[\s,]+(?:je v(?:oulais|eux) dire|i meant?)(?![\w'])(?! (?:les deux|both|que\b|it\b|that\b|\d))")
def repenti(texte, t):
    """« vendredi oups mercredi je voulais dire » : la marque arrive apres la bonne valeur. Seulement entre deux valeurs de meme nature."""
    F = None
    for m in _REPENTI.finditer(t):
        F = F or faits(t); x = next((f for f in F if f.j <= m.start() <= f.fin+1+len(f.nom) and (f.j == m.start() or t[f.j:m.start()].strip() == f.nom)), None); y = next((f for f in F if m.start("y") <= f.i and f.j <= m.end("y") and (f.j == m.end("y") or t[f.j:m.end("y")].strip() == f.nom)), None)
        if x and y and x.type == "mois" and y.type == "mois": x, y = (next((f for f in F if f.type == "nombre" and f.j+1 == k.i), k) for k in (x, y))
        if not x or not y or x.val == y.val or not _accord(x, y) or any(f.i >= m.end() and f.type == y.type and re.fullmatch(r"\s+(?:(?:le|la|a|at|the|en|on)\s+)?", t[m.end():f.i]) for f in F): continue
        fin = m.end(); v, n = texte[x.i:x.j], texte[y.i:y.j]; reste = texte[x.j:m.start()] or texte[y.j:m.end("y")]
        if x.type != y.type and y.type == "nombre" and (u := re.match(r"([$€£]?)\d[\d.,]*", t[x.i:x.j])): n2 = u[1]+n+texte[x.i+u.end():x.j]      # « 76 euros oups 83 je voulais dire » : la monnaie reste
        else: n2 = n
        return texte[:x.i]+n2+reste+texte[fin:], v, n2, x.i, [v]
    return None

_LIAISON = re.compile(r"[\s,;.…]+(?:(?:mais|mes|but|bah|euh|uh|en fait|actually) ?,? )*(?:(?:c'?est|ses|c|it'?s|it is|ce sera|mets|plutot) )?(?:(?:le|la|les|the|en|in|a|at|on|du|au) )?")
_INTRO = re.compile(r"(?<![\w'-])(?P<k>(?:j'?ai|j'avais|i|i've|on avait) (?:dit|said)|oublie[rz]?|forget|laisse tomber|(?:c'?est|ses|it'?s|its|it is) (?:pas|not)|pas|not)(?: (?:le|la|les|the|en|in|a|at|on|du|au|de))? $")
def contraste(texte, t):
    """« 18h [...] attends non j'ai dit 18h mais c'est 20h », « lundi c'est pas lundi c'est mardi » : l'ancienne valeur est redite mot pour mot, puis la bonne. Rien si elle apparait deux fois avant."""
    if not re.search(r"\b(?:dit|said|oublie[rz]?|forget|laisse tomber|pas|not)\b", t): return None
    F = faits(t)
    for x, y in zip(F, F[1:]):
        if x.val == y.val or not _accord(x, y) or not (z := _INTRO.search(t, max(0, x.i-30), x.i)): continue
        lien = t[x.j:y.i]; k = z["k"]; fort = bool(re.match(r"(?:j|i\b|on|oublie|forget|laisse)", k)) and not k.startswith("it")
        if not _LIAISON.fullmatch(lien) or not re.search(r"\b(?:mais|mes|but|c'?est|ses|c|it'?s|it is|ce sera)\b", lien) or not _suite_sure(t, y.fin): continue
        d = _VIDE.search(t, max(0, z.start()-60), z.start()); deb = d.start() if d else z.start(); A = [f for f in F if f.j <= deb and f.val == x.val and (f.type == x.type)]
        fin = y.fin; q = re.match(r"\s+(?:finalement|in the end|au final|en fait|actually)(?![\w'-])", t[fin:])
        if len(A) != 1 or not (fort or A[0].fin >= deb-1 or q or re.search(r"du coup|\bso\b", t[deb:z.start()])): continue
        a = A[0]; fin += q.end() if q else 0; n = texte[y.i:y.j]
        if a.type != y.type and (u := re.fullmatch(r"([$€£]?)\d[\d.,]*( ?[^\d\s][^\d]*)?", texte[a.i:a.j])): n = u[1]+n+(u[2] or "")
        return texte[:a.i]+n+texte[a.j:deb]+texte[fin:], texte[a.i:a.j], n, a.i, [texte[a.i:a.j]]
    return None

def _reprise(t, i, j):
    """« dis que je rentre pas a noel, attends non, que je rentre le 26 » : la phrase recommence avec les memes mots, la seconde version gagne."""
    Y = re.findall(r"[a-z0-9'-]+", t[j:j+60]); deb = max([x.end() for x in FIN.finditer(t, 0, i)] or [0]); W = [(x[0], deb+x.start()) for x in re.finditer(r"[a-z0-9'-]+", t[deb:i])]
    for n in (3, 2):
        if len(Y) <= n: continue
        for q in range(len(W)-n, max(-1, len(W)-14), -1):
            if [w for w, _ in W[q:q+n]] == Y[:n] and len(W)-q > n-1 and Y[:n] != [w for w, _ in W[-n:]] and not (n == 2 and all(w in VIDES for w in Y[:2]) and len(W)-q > 6): return W[q][1], i, j, j
    return None

def _loin(t, i, j):
    """« 10 minutes, ah non il a change, 5 minutes » ; « fond rouge, non le chat dit violet » : la nouvelle valeur arrive quelques mots plus loin."""
    fin = re.search(r"[.!?\n;]", t[j:]); bout = t[j:j+(fin.start() if fin else len(t))][:60]; W = list(re.finditer(r"[a-z0-9'-]+", bout))[:7]
    if W and re.search(r"\bnon $", t[i:j]) and any(n == "adj" for _, n, _ in natures(W[0][0])): return None      # « non negociable, mardi on visite »
    if W and (W[0][0] == "stop" or re.search(r"\bno $", t[i:j]) and W[0][0] not in FAMILLE and nominal(W[0][0]) and not verbal(W[0][0]) and not re.search(r"\b"+W[0][0]+r"\b", t[:i]) and not (len(W) > 1 and W[1][0] in ("it", "that", "them", "the", "this", "to", "me", "my"))): return None      # « free monday at 9am, no meetings tuesday » : aucune reunion, pas un changement d'avis
    for q, w in enumerate(W):
        if w[0] in ("pas", "not", "sans", "without", "aussi", "also", "et", "and", "plus"): return None
        v = valeur_en_tete(t, j+w.start())
        if v and v.type and v.type != "rang":
            r = _nombre(t, i, j+w.start(), True); return r if r and any(x.type == v.type and x.i <= r[1] <= x.k for x in valeurs(t[:i])) else None
        f = FAMILLE.get(w[0])
        if q and q < 5 and f in ("jour", "mois", "couleur", "place", "langue", "saison"):
            if e := _serie(t, i, j+w.start()): return e
            if (k := re.search(r"\b([a-z]{4,}) (?:to|into|au|en|vers) $", bout[:w.start()])) and k[1] not in _CHANGE and not re.search(rf"\b{k[1]}", t[:i]): return None      # « red, no, actually, fade to black » : le fondu serait perdu, l'IA lit la phrase entiere
            M = [x for x in MOT.finditer(t[max(0, i-40):i]) if FAMILLE.get(x[0]) == f]
            if M and M[-1][0] != w[0] and max(0, i-40)+M[-1].end() >= i-12: return max(0, i-40)+M[-1].start(), max(0, i-40)+M[-1].end(), j+w.start(), j+w.end()
            return None
    return None

_PETITS = set().union(*DET) | {"l'"}
_CHANGE = set("change changer changez changed passe passer passez switch switched turn turned back revert paint peins peint repeins colorie mets mettre mettez make plutot instead rather prefer prefere finalement actually reste rester repasse revenir reviens revient went going".split())
@vite.garder(1024)
def _mot(t, i, j, fort):
    """« a lisbonne nan attend porto » : deux noms de meme famille, ou deux noms colles a une marque nette."""
    d = re.match(r"((?:(?:en|in|a|au|aux|le|la|les|l'|un|une|des|du|the|an|my|mon|ma|mes|ton|ta|on|at|for|pour|with|avec|to|chez|dans|sur|plutot|juste|just) ?)*)", t[j:]).end(); m = MOT.match(t, j+d)
    if not m: return None
    y = m[0]; f = FAMILLE.get(y); deb = max([x.end() for x in FIN.finditer(t, 0, i)] or [0])
    if y in _GROS or f in ("prenom", "ville") and not _suite_sure(t, m.end()) or f not in ("jour", "mois") and INTERDIRAIT.fullmatch(t[i:j]) and not d: return None      # « tell tom, no lucy already knows », « all white, no black »
    if i-deb < 3: deb = max([x.end() for x in FIN.finditer(t, 0, deb-1)] or [0]) if deb else 0
    A = [x for x in MOT.finditer(t[deb:i])]; A = [(x[0], deb+x.start(), deb+x.end()) for x in A][-12:]
    if not A: return None
    if f:
        M = [x for x in A if FAMILLE.get(x[0]) == f]
        if M:
            x = M[-1]
            w = re.match(r" ([a-z]{3,})[\s,]*$", t[x[2]:i]); z = re.match(r" ([a-z]{3,})", t[m.end():])      # « red dragon, no wait blue phoenix » : les deux mots changent
            if w and z and z[1] in ("one", "ones"): return False
            if w and z and fort and f == "couleur" and w[1] != z[1] and not {w[1], z[1]} & VIDES and nominal(w[1]) and nominal(z[1]) and z[1] not in ("one", "ones", "instead"): return x[1], x[2]+1+len(w[1]), m.start(), m.end()+z.end()
            if x[0] == y: return False                                                    # « le vendredi, ah non le vendredi c'est annule » : ce n'est pas un remplacement
            if re.search(r"\b(?:pas|not)\s+(?:le |the |en |in )?$", t[max(0, x[1]-9):x[1]]): return False
            if f == "place" and re.match(r"\s+(?:de|du|of)\b", t[x[2]:]): return None
            if re.search(r"\b(?:et|and|ou|or)\s+$", t[max(0, x[1]-5):x[1]]) and len(M) > 1: return None      # une liste : on ne sait pas quel element change
            p1 = re.search(r"(?:(?<=\s)|^)(?:[a-z]{1,4} |l')$", t[:x[1]]); p2 = re.search(r"(?:(?<=\s)|^)(?:[a-z]{1,4} |l')$", t[:m.start()])      # les petits mots partent avec leur nom : « mon frere » -> « ma soeur »
            ok = p1 and p2 and p2.start() >= j and p1[0].strip() in _PETITS and p2[0].strip() in _PETITS
            return (p1.start(), x[2], p2.start(), m.end()) if ok else (x[1], x[2], m.start(), m.end())
    x = A[-1]
    if re.search(r"\d ?$", t[:x[1]]) or re.match(r"[a-z]+\W+\d", t[x[1]:i]) and FAMILLE.get(x[0]) == "mois": return None      # « 85 euros », « fevrier » : l'unite d'un nombre ne change pas seule
    if x[0] in _GROS or i-x[2] > 1 or x[0] in VIDES or not nominal(x[0]) or not nominal(y) or verbal(y): return None
    d2 = len(A) > 1 and A[-2][2] >= x[1]-1 and nominal(A[-2][0]); z = re.match(r" ([a-z]{3,})", t[m.end():]); n2 = bool(z and z[1] not in VIDES and nominal(z[1]) and not verbal(z[1]))
    if d2 and n2 and fort and not t[j:j+d].strip(): return A[-2][1], x[2], m.start(), m.end()+z.end()      # « golden hour, non studio softbox » : deux mots contre deux
    if d2 or n2: return None                                                               # sinon l'IA tranche
    det = t[j:j+d].split(); suite = re.match(r"\s*([a-z']+)?", t[m.end():])[1]
    if not det:
        if not fort and not (natures(y) == frozenset() or natures(x[0]) == frozenset()): return None      # « ... le menu, non enleve » : trop flou
        if any(n == "verb" for _, n, _ in natures(y)) and suite in ("le", "la", "les", "the", "it", "un", "une", "mon", "ma", "my", "a", "pas", "ca", "that", "this"): return None
        if x[0] == y: return None
        return x[1], x[2], m.start(), m.end()
    return None

def _groupe(t, i, j, fort):
    """« avec mon frere, non ma soeur », « un logo nan attends un poster » : le meme genre de petit mot recommence."""
    m = re.match(r"([a-z]+'?|l')\s*([a-z][a-z'-]*)(?:\s+([a-z'-]+))?", t[j:])
    if not m: return None
    D = [s for s in DET if m[1] in s]
    if not D or not nominal(m[2]) and m[2] not in VIDES: return None
    if m[2] in ("pas", "plus", "fait", "effet", "wait", "opposite", "inverse", "contraire") or m[2] in _FAUX_NOMS and m[1] in ("a", "en", "de", "par", "pour", "sur", "at", "in", "on", "for", "the") or m[1] == "pour" and any(l == "fr" and n == "verb" and not d for l, n, d in natures(m[2])) or _INVERSE.match(t, j) or re.search(r"\b(?:non merci|no thanks|no thank you)\b", t[i:j]): return None      # « pour julien, non pour rire », « a paul, non a cause du chat », « non le contraire »
    deb = max([x.end() for x in FIN.finditer(t, 0, i)] or [0]); W = [(x[0], deb+x.start(), deb+x.end()) for x in re.finditer(r"[a-z0-9]+(?:['-][a-z0-9]+)*'?", t[deb:i])][-6:]
    for q, (w, a, b) in reversed(list(enumerate(W))):
        if any(w in s for s in D):
            if len(W)-q > 4 or q == len(W)-1: return None
            if any(z[0] in ("et", "and", "ou", "or", "que", "qui", "that") for z in W[q+1:]): return None
            fin = re.search(r"\s+(?:et|mais|donc|car|puis|parce|pour|avec|sans|qui|que|and|but|so|because|with|without|for|that|which|c'est|en|sur|dans|on|in|a|at)\b|[.,;!?\n]", t[j+m.start(2):]); f = j+m.start(2)+(fin.start() if fin else len(t))
            n = len(t[j:f].split())
            return (a, i, j, f) if n <= 5 else None
    return None

# « 14h euh 15h pardon » ; « 3 enemies uh 4 enemies » : la marque faible ne compte que si les deux valeurs sont de meme type et se suivent
_V = r"(?:\d+(?:[.,:h]\d+)*(?: ?(?:€|\$|%|[a-z]{1,8}))??|"+"|".join(m for k in ("jour", "mois", "couleur") for m in FAMILLES[k].split())+")"
APRES_COUP = re.compile(rf"\b(?P<a>(?:(?P<p>[a-z]{{2,5}}) )?{_V}(?: ?(?P<u>bpm|px|km|kg|ms|min|minutes|heures|jours|semaines|mois|euros|balles|ans|sec|secondes|fps|degres))?)(?:\s*,\s*|\s+(?=\d)|[\s,]+(?:euh|uh|um)[\s,]+)(?P<b>(?:(?P=p) )?{_V}) (?:je veux dire|je voulais dire|i mean|i meant|pardon|sorry)\b")      # « sous 8, sous 10 je veux dire »
_JETTE = re.compile(r"[, ]*(?:\b(?:no|nah|wait|actually|ok|non|nan|bon|en fait|finalement|allez)[, ]+)*\b(?:scratch|drop|forget|lose|ditch|skip|remove|oublie|enleve|vire|laisse tomber) (?:the|le|la|les|l') ?(?P<n>[a-z]{3,})\b(?:, (?:the |les? |la )?(?P=n)s? (?:is|are|c'est|est|sont|ca) [^,.!?]{3,40})?")
_HES = r"(?:(?:enfin|non|no|nan|nah|ah|oh|euh|uh|hmm+|wait|attends?|actually|en fait|finalement|et|and|mais|but|bon|ok|well|just|juste)\b[\s,.!…]*)"
_REPRIS = re.compile(rf"[\s,.;!?…]*(?:(?:non )?(?:enfin|ah|euh|mais|non|bon) si\b|{_HES}*(?:(?:on|je|i|let's|we|you can|tu peux) )?(?:(?:l[ea]s?|l'|la) ?)?(?:gard\w+|keep|remets?|remet|fais|fait|do|prends?|need|want|mets?|put|laisse|leave)[ -](?:quand meme\b|en\b|l[ea]s?\b|it\b|them\b|one\b|some\b|the\b))")      # « laisse tomber le lait, enfin si », « forget the flyer, actually no keep it » : l'abandon est annule
@lie
def delaisser(texte, trace=None):
    """« me screaming, red arrow, no scratch the arrow, arrows are so 2019, big text » : l'element ajoute puis retire disparait, et sa raison avec lui."""
    t = cle(texte)
    if len(t) != len(texte): return texte
    for m in _JETTE.finditer(t):
        d = max(t.rfind(x, 0, m.start()) for x in ",.!?;"); bout = t[d+1:m.start()]
        if d < 0 or len(bout) > 45 or not re.search(r"\b"+m["n"], bout) or VERBAL.search(bout) or _REPRIS.match(t, m.end()): continue
        if K := list(re.finditer(r"\s(?:et|ou|and|or)\s", bout)):                             # « du lait et des oeufs, laisse tomber le lait » : les oeufs restent
            if not re.search(r"\b"+m["n"], bout[K[-1].end():]) or re.search(r"\b"+m["n"], bout[:K[-1].start()]): continue
            d += 1+K[-1].start(); bout = bout[K[-1].start():]
        if trace is not None: trace.append((bout.strip(), ""))
        return delaisser(texte[:d]+texte[m.end():], trace)
    return texte
VERBAL = re.compile(r"\b(?:is|are|was|don't|never|keep|est|sont|ne|pas|garde|touche)\b")
INTERDIRAIT = re.compile(r"[\s,;.…:-]*(?:no+|nope)\s+")                                   # « no black » sans virgule : peut-etre un interdit, pas une correction
NEUVE = re.compile(r"\s+(?:sont|est|ont|a (?:pas|ete)|are|is|were|was|have|has|je|j'\w|tu|il|elle|nous|i|we|they|he|she|on (?!the\b|my\b|your\b|our\b|a\b|\w+day\b)|non plus|neither|either|of (?:them|those|these|which)|d'entre (?:eux|elles|nous))(?![\w'])|\s*(?:oui|yes|ok)\b|\s*(?:non|no)\s*(?:$|[.,;])")      # ce qui suit la valeur ouvre une nouvelle phrase : elle ne remplace rien
BORNES = re.compile(r"(?: (?:a|to) | ?- ?)\d+(?:[.,]\d+)?(?![\w.,:h]\w|\w)")
_DONC = re.compile(r" (?:j'ai|je |c'est|on |y a|il y a|i |i'm|is|we )[^.;!?\n]{0,40}?,? ?(?<![a-z])(?P<d>donc|alors|so) (?:plutot |rather )?(?P<w>[a-z]+)(?![\w-])")
@lie
@abrite
@a_l_abri()
def reviser(texte, trace=None):
    """Le texte ou seule la derniere decision reste. trace : liste ou ajouter les (ancien, nouveau)."""
    texte = surs(texte, trace); t = cle(texte); m = APRES_COUP.search(t) if len(t) == len(texte) else None
    if m and m["a"] != m["b"] and not re.match(r" (?:\w+ )?\d", t[m.end():]) and (lambda A, B: A and B and (A[-1].type == B[-1].type or B[-1].type == "nombre"))(faits(m["a"]), faits(m["b"])):
        if trace is not None: trace.append((m["a"], m["b"]))
        b = texte[m.start("b"):m.end("b")]+(" "+m["u"] if m["u"] and re.fullmatch(r"[a-z ]*[\d.,:]+", m["b"]) else ""); texte = texte[:m.start()]+((texte[m.start("p"):m.end("p")]+" ") if m["p"] and not m["b"].startswith(m["p"]) else "")+b+texte[m.end():]
    texte = delaisser(texte, trace)
    for _ in range(8):
        t = cle(texte)
        if len(t) != len(texte): return texte
        for m in MARQUE.finditer(t):
            i, j, fort = m.start(), m.end(), bool(m.group("fort"))
            if i == 0 or j >= len(t) or _reponse(t, i): continue
            if "make that" in t[i:j] and (w := re.match(r"(?:(?:a|an|the|for|at|on|in|to) )?([a-z]['a-z-]*)", t[j:])) and w[1] not in LETTRES and w[1] not in _GROS and natures(w[1]) and not any(FAMILLE.get(w[1], 0) == FAMILLE.get(x) for x in MOT.findall(t[max(0, i-60):i])): continue      # « write a card for grandma, make that funny » : une demande, pas une correction
            if re.match(r"\W*(?:finalement|en fait|sorry|pardon|je v(?:oulais|eux) dire|i meant?)\W*[.!?\n]", t[i:j]): continue      # « 85 francs finalement. Livraison... » : la phrase est finie
            mou = m.group("faible") in ("euh", "uh", "um", "enfin", "wait", "attend", "attends", "en fait", "actually", "pardon", "sorry"); r = None
            avant = t[max(0, i-14):i]
            if m.group("faible") in ("no", "non", "nan", "nah") and re.search(r"\b(?:ou|or|et|and|que|si|if|dit|dire|dis|repond\w*|answer\w*|saying|say|says|said|is|was|there'?s|with|have|has|got|want|need|of)\s*$", avant): continue      # « oui ou non », « there's no sound »
            if not fort and re.match(r"[\s]*(?:no)\s", t[i:j]) and "," not in t[i:j] and "." not in t[i:j] and not re.match(r"\d", t[j:]):            # « i have no money »
                y = re.match(r"(?:(?:the|a|on|in|at|my) )*([a-z]+)", t[j:]); f = FAMILLE.get(y[1]) if y else None
                if not f or not any(FAMILLE.get(w) == f for w in re.findall(r"[a-z]+", t[max(0, i-30):i])): continue
            if not fort and re.match(r"[\s,]*(?:et|and|mais|but) (?:non|nan|no|not)\b", t[i:j]): continue        # « oui a Paul et non a Sam » : deux reponses, pas une correction
            if m.group("faible") in ("no", "non", "nan", "nah") and re.search(r"\b(?:yes|oui)\b", t[max([k.end() for k in FIN.finditer(t, 0, i)] or [0]):i]): continue      # « yes for table 4, no for table 7 » : deux reponses
            if m.group("faible") in ("enfin", "en fait", "actually") and re.match(r"\d[\d.,]*(?: ?(?:€|%|[a-z]+))? (?:(?:pour|for) (?:les|des|the|un|une|a|an|kids|children|students)|par|per|a|each|chacun\w*)\b", t[j:]) and not re.search(r"\b(?:pour|for|par|per)\b", t[max(0, i-25):i]): continue      # « 20 francs, enfin 15 pour les etudiants », « 20 francs, en fait 5 francs par jour » : une precision, l'IA decide
            if re.match(r"(?:pas|not)\b", t[j:]): continue                                    # « non pas X » : l'IA et les regles d'a cote s'en chargent
            if m.group("faible") in ("sorry", "pardon") and re.match(r"(?:about|for|du|de|d'|pour)\b", t[j:]): continue      # « 3 cats, sorry about 2 of them » : des excuses
            if m.group("faible") in ("wait", "attend", "attends") and re.search(r"\b(?:then|and|to|must|should|can|will|puis|et|alors) (?:wait|attends?)\s*$", t[max(0, i-8):m.end("faible")]): continue      # « wait 5 minutes then wait 10 minutes » : deux ordres
            phrase = bool(re.search(r"[.!?\n]", t[i:j].rstrip("."))) and not fort
            if fort and re.search(r"\b(?:dit|dire|dis|says?|said|saying|repond\w*|answers?)\s*:?\s*$", avant): continue      # « the character says never mind the dog »
            if (k := re.match(r"([a-z]{3,})-(?:l[ea]s?|lui|leur|moi|toi|nous|vous|y|en)\b", t[j:])) and not re.search(rf"\b{k[1][:4]}", t[:i]): continue      # « ecris a julie, enfin non, appelle-la » : un autre ordre
            e = _reprise(t, i, j) if fort else None
            if e:
                if trace is not None: trace.append((texte[e[0]:i].strip(), ""))
                texte = texte[:e[0]]+texte[j:]; break
            r = (_serie(t, i, j) or _lot(t, i, j) if not phrase and not mou else None) or _nombre(t, i, j, fort)
            if r and not fort and mou:
                x = t[r[0]:r[1]]; rapproche = i-r[1] <= 1 or bool(re.match(r"\s*[a-z'-]+$", t[r[1]:i])); suite = APRES.match(t[r[3]:])
                court = re.match(r"(?:\s+[a-z'-]+){1,2}\s*$", t[r[1]:i]) and re.match(r"\s*(?:$|[.,;!?\n]|et\b|and\b|mais\b|but\b|parce\b|because\b|car\b|vu\b)", t[r[3]:]) and m.group("faible") in ("enfin", "wait", "pardon", "sorry", "actually", "en fait")
                if not rapproche and not suite and not court: r = None
            if r is None and not phrase:
                r = _mot(t, i, j, fort)
                if r and not fort and mou and i-r[1] > 1: r = None
            if r is False: continue
            if r is None and not phrase and (fort or m.group("faible") in ("non", "nan", "nah", "no", "nope")): r = _groupe(t, i, j, fort) or _loin(t, i, j)
            if r is None: continue
            a, b, c, d = r
            if not meme_genre(t, a, b, c, d): continue
            if rival(t, a, b, i, c, d): continue                                                 # deux noms possibles : l'IA tranche, avec toute la phrase
            if re.match(r"\d", t[c:d]):                                                              # « 10 personnes, non 12 a 15 personnes », « 3-6, no 4-8 » : les deux bornes vont ensemble

                if k := BORNES.match(t, d):
                    d = k.end()
                    if g := re.search(r"(?<![\w.,:])\d+(?:[.,]\d+)?(?: (?:a|to) | ?- ?)$", t[:a]): a = g.start()
                    elif g := BORNES.match(t, b, i): b = g.end()
            if (x_ := t[c:d].strip()) and len(x_) > 2 and x_[0].isalpha() and t[a:b] != t[c:d] and (V_ := list(re.finditer(rf"(?<![\w']){re.escape(x_)}(?!\w)", t[:a]))):
                y_ = V_[-1]; z_ = _DONC.match(t, d)
                if re.fullmatch(r"\s*,?\s*(?:ou|or)\s+", t[y_.end():a]):                       # « l'espagnol, ou l'italien, non l'espagnol » : le premier est choisi
                    if trace is not None: trace.append((texte[a:b].strip(), texte[c:d].strip()))
                    texte = texte[:y_.end()]+texte[d:]; break
                if z_ and FAMILLE.get(x_) and FAMILLE.get(x_) == FAMILLE.get(z_["w"]) and z_["w"] not in t[:i].split():      # « lundi mercredi vendredi, enfin mercredi j'ai dentiste donc jeudi » : jeudi remplace mercredi, et la raison reste
                    if trace is not None: trace.append((x_, z_["w"]))
                    texte = texte[:y_.start()]+texte[z_.start("w"):z_.end("w")]+texte[y_.end():i].rstrip(" ,")+(", because " if z_["d"] == "so" else ", car ")+texte[c:z_.start("d")].strip(" ,")+texte[z_.end():]; break
                continue      # « Paul lundi, Marie mardi. non attends Paul a kine » : un nom deja dit reprend toute la phrase, il n'en remplace pas un autre
            from motif_refus import _aussi
            if _aussi(t, d): continue                                                        # « 15 h, en fait 16 h c'est bon aussi »
            if NEUVE.match(t, d) and not re.search(r"\d ?[a-z]+$", t[c:d]) and not re.match(r"\s+(?:c'est|is|est) (?:mieux|better|bon|fine|parfait)", t[d:]): continue      # « j'ai 3 chats, non 2 sont morts », « mardi, enfin mercredi on livre » : une nouvelle phrase commence
            if _etape(t, i, c, d): continue
            if t[a:b] == t[c:d] and re.match(r"\s*(?:c'est|is|est|tombe|falls)\b", t[d:]): continue      # « le 14, enfin le 14 c'est un dimanche donc le 15 » : une raison, pas une correction
            if t[a:b] == t[c:d] and len(t[j:c].strip()) > 6: continue
            if t[a:b] == t[c:d]: neuf = texte[:i]+" "+texte[d:].lstrip(" ,"); texte = neuf; break
            double = re.search(rf"(?<![\w']){re.escape(t[a:b])}[\s,.]+$", t[:a]) if t[a:b][:1].isalpha() else None
            if double: a = double.start()                                                         # « a Lisbonne, lisbonne attend non Porto »
            vieux, y = texte[a:b], texte[c:d]; q = t[d:]; s = APRES.match(q); fin = d+(s.end() if s else 0)
            milieu = texte[b:i]                                                                # ce qui etait entre l'ancienne valeur et la marque reste : « 15 [for 30min] no wait 18 »
            milieu = re.sub(r"(?i)[\s,.…]*\b(?:attends?|wait|hold on|deux sec|je check|je regarde|je v[ée]rifie|let me (?:check|see))(?: (?:je|que je|let me|i|i'll) ?\w*(?: \w+)?)?[\s,.…]*$", "", milieu)      # « 200 ms, attends je check, nan 350 »
            u = re.match(r"\s*([a-z]{3,})\b", t[d:]); w = re.match(r"\s*([a-z]{3,})\b", t[b:i])
            if u and w and u[1][:4] == w[1][:4]: fin = d+u.end(); s2 = APRES.match(t[fin:]); fin += s2.end() if s2 else 0; milieu = milieu[:w.start(1)]+texte[d+u.start(1):d+u.end(1)]+milieu[w.end(1):]      # « 3 enemies no 4 enemies » : le nom n'est garde qu'une fois
            if (k := re.match(r"\s+(?:de |d'|du |des |of |for |pour )[a-z][\w-]*", t[b:i])) and (k.end() == len(t[b:i].rstrip()) or _compl(t, b) and _compl(t, b) == _compl(t, d)) and re.match(re.escape(k[0])+r"(?![\w-])", t[d:]): fin = d+k.end()      # « 200 euros de loyer, non 250 euros de loyer » : une seule fois
            if re.match(r" ones?\b", t[d:]) and not _LUI.match(t, d): continue
            if o := _LUI.match(t, d):                                                          # « the monday class, sorry, i mean the wednesday one » : « one » dit « class », deja la ; sinon la correction serait boiteuse, on n'y touche pas
                if not re.match(r"\s*[a-z]{3,}\s*$", t[b:b+len(milieu)]): continue
                fin = o.end(); s = APRES.match(t[fin:]); fin += s.end() if s else 0
            reste = texte[fin:]
            if milieu and not milieu[-1].isspace() and reste and re.match(r"\w", reste): reste = " "+reste
            if trace is not None: trace.append((vieux.strip(), y.strip()))
            texte = texte[:a]+y+milieu+reste; break
        else: break
    return re.sub(r"[ \t]{2,}", " ", texte)

# ---------- 29/12 : deux noms possibles, rien pour choisir ----------
_FEM = set("la une ma ta sa cette".split()); _MASC = set("le un mon ton son ce du au".split()); _PLUR = set("les des mes tes ses ces nos vos leurs aux these those".split()); _LES = set("the a an le la les un une des du au aux l' mon ma mes ton ta tes son sa ses ce cette ces nos vos notre votre leur leurs my your his her our their this that these those some".split())
_LIANT = set("to in on at for with of by from about into onto under over behind and or a en dans sur pour avec de d' par chez vers sous et ou contre entre".split())
def _accorde(x, y):
    """Le petit mot du nouveau peut-il aller avec celui d'un ancien ? « le slogan » ne remplace pas « la facture » ; au moindre doute, oui."""
    g = lambda w: "f" if w in _FEM else "m" if w in _MASC else "p" if w in _PLUR else ""
    if {x, y} <= {"the", "a", "an"} and x and y: return (x == "the") == (y == "the")
    return not g(x) or not g(y) or g(x) == g(y)
def _famille(w):
    from avis import FAM; return FAMILLE.get(w) or FAM.get(w)
_DU = r"\b(?:du |des |de la |de l')"
_RESTE_LA = r"(?<!\w)(?:les? |la |l'|the )X (?:lui |elle |eux )?(?:reste(?:nt)?|stays?|(?:is|are) (?:staying|fine|unchanged)|ne change(?:nt)? pas|garde sa place)\b"      # « le tresorier reste » confirme le changement
def rival(t, a, b, i, c, d):
    """« use euros in the table, no wait dollars » : euros ou table ? Vrai si un autre nom de la phrase pourrait aussi bien etre celui qui change. Alors personne ne tranche : l'IA lit les deux."""
    if re.search(r"\d", t[a:b]+t[c:d]): return False
    def pre(k):                                                                                  # le petit mot de lien devant un nom, ou au debut du morceau
        x = re.match(r"[a-z]+", t[k:]) or None; y = re.search(r"([a-z]+)\s*$", t[:k]); return y[1] if y and y[1] in _LIANT else x[0] if x and x[0] in _LIANT else None
    entre = set(re.findall(r"[a-z]{3,}", t[i:c]))-VIDES-_LES-_LIANT                                # ce qui est redit entre la marque et le nouveau
    if entre & set(re.findall(r"[a-z]{3,}", t[a:b])) or (v := re.search(r"([a-z]{3,}) (?:de |du |des |d'|of )?$", t[:a]) or re.match(r"()", "")) and v[1] in entre: return False      # « annule, non pas annule, reporte » ; « gare de lyon, pardon gare du nord »
    if (l := pre(c)) and l == pre(a) and l not in ("and", "or", "et", "ou", "de", "of") and len(re.findall(rf"\b{l}\b", t[max([x.end() for x in FIN.finditer(t, 0, a)] or [0]):i])) == 1: return False      # « on guitar, i mean on bass » : le petit mot redit montre lequel change
    deb = max([x.end() for x in FIN.finditer(t, 0, a)] or [0])
    if re.search(_DU+"$", t[:a]) and re.match(_DU, t[c:]) and len(re.findall(_DU, re.split(r"[,;:]", t[deb:a])[-1]+t[a:i])) == 1: return False      # « election du tresorier, ah non du secretaire » : le seul « du » de la phrase
    mots = lambda s: [w for w in re.findall(r"l'|[a-z0-9]+(?:[-'][a-z0-9]+)*", s)]; V, N = ([w for w in mots(x) if w not in _LES and w not in VIDES] for x in (t[a:b], t[c:d]))
    if not V or not N or len(N) > 1 and len(V) > 1 and t[c:d].split()[0] not in _LES: return False      # deux mots contre deux mots : assez net
    if set(V) & set(N) or (A := faits(t[a:b])) and (B := faits(t[c:d])) and A[-1].type == B[-1].type: return False      # « la cam en dessous, non la cam en haut » ; « quatre, non cinq » ; deux prenoms
    if _famille(V[-1]) == "jour" and re.search(r"\b(?:la|une|cette) $", t[:a]): return True      # « sur la mer » n'est pas mercredi
    if len(L_ := re.split(r"\b(?:to|in|on|at|for|with|about|into|a|au|aux|en|dans|sur|pour|avec|chez|vers|sous) ", t[a:b])) > 1 and L_[0].strip() and not re.search(r"\w \b(?:to|in|on|at|for|with|about|into|a|au|aux|en|dans|sur|pour|avec|chez|vers|sous) ", t[c:d]): return True      # « la facture au client, non la relance » : le client reste
    if any(_famille(x) and _famille(x) == _famille(y) for x in V for y in N) or not natures(V[-1]) and not natures(N[-1]): return False      # meme genre, ou deux noms que nul dictionnaire ne connait
    deb = max([x.end() for x in FIN.finditer(t, 0, a)] or [0]); neuf = mots(t[c:d])[0]; neuf = neuf if neuf in _LES else ""; q = re.search(r"(?:^|[\s'])([a-z]+'?) ?$", t[:c]); neuf = neuf or (q[1] if q and q[1] in _LES and q.start(1) >= i else "")
    G = []; det = ""; cours = False                                                             # les groupes du nom, chacun avec son petit mot et sa place
    for x in re.finditer(r"l'|[a-z0-9]+(?:[-'][a-z0-9]+)*", t[deb:i]):
        w = x[0]; s = deb+x.start(); e = deb+x.end()
        if w in _LES and not (w == "a" and re.match(r" (?:the|l'|la|le|les|un|une|mon|ma|mes)\b", t[e:])): det = w; cours = False; continue
        if w in _LIANT or w in VIDES or not nominal(w) or w.endswith("ing") and re.search(r"(?:'re|'m|'s|\b(?:are|is|am|was|were|been|be|im|keep|start)) $", t[:s]): det = "" if w in _LIANT or w in VIDES else det; cours = False; continue
        if cours: G[-1][2] = e
        else: G.append([det, s, e]); cours = True
    if len(G) > 1 and not G[0][0] and any(n == "verb" for _, n, _ in natures(re.match(r"[a-z0-9'-]+", t[G[0][1]:])[0])) and (not t[deb:G[0][1]].strip(" ,") or re.search(r"\b(?:to|you|i|we|please|pls|can|je|tu|on|nous|vous|stp|faut|peux|veux|d')\s*$", t[deb:G[0][1]])):
        w = re.match(r"[a-z0-9'-]+\s*", t[G[0][1]:]); G[0][1] += w.end()                      # le verbe de la demande n'est pas un nom : « order pizza », « commande des roses »
        if G[0][1] >= G[0][2]: G.pop(0)
    R = [g for g in G if (g[2] <= a or g[1] >= b) and _accorde(g[0], neuf) and not all(_famille(w) for w in re.findall(r"[a-z]+", t[g[1]:g[2]]))]
    return bool(R)

# ---------- les certitudes : ce que le code affirme a l'IA, qui lui obeit. Au moindre doute, rien : l'IA lit deja le message entier ----------
_GROS = {"demi-douzaine": "6", "dizaine": "10", "douzaine": "12", "quinzaine": "15", "vingtaine": "20", "trentaine": "30", "quarantaine": "40", "cinquantaine": "50", "soixantaine": "60", "centaine": "100", "dozen": "12", "couple": "2"}
_FOIS = {**{w: int(v) for w, v in LETTRES.items() if 1 < int(v) < 13}, "a": 1, "une": 1, "la": 1}
GROSSO = re.compile(r"(?<![\w'-])(?:(?:(?P<k>une|la|a|\d+|"+"|".join(w for w in _FOIS if len(w) > 2)+r") )?(?:(?:petite|bonne|grosse|good) )?(?P<g>"+"|".join(k for k in _GROS if k != "couple")+r")s?|(?P<h>half a dozen)|a (?P<c>couple)(?= of\b))(?![\w-])(?P<de> (?:de|of) | d')?")      # « une vingtaine de », « a couple of » : un nombre comme un autre
_COINS = re.compile(r"(?<![\w'-])(?:(?:tout )?en (?:haut|bas)(?: a (?:gauche|droite))?|a (?:gauche|droite)|au (?:milieu|centre)|(?:(?:on|to|at|in) the |the )(?:(?:top|bottom)(?:[ -](?:left|right))?|left|right|middle|center|centre))(?![\w-])(?! (?:de|du|of|now|one|thing|way|time|person|size|hand|side)\b)")
_TEL = re.compile(r"(?<![\w.,+-])(?:\+\d{1,3} )?\d{1,4}(?:[ .]\d{2,4}){3,5}+(?![.,: ]?\d|\w)(?! ?(?!(?:enfin|non|nan|no|nope|wait|attends?|pardon|sorry|et|ou|and|or|pour|for|si|if|please|stp|svp|merci|thanks|actually|en fait|plutot|euh|uh|ah|oups|oops|mais|but)\b)[a-z€$%])")      # « un numero dit par morceaux » : un seul numero, pas quatre nombres
_BREFS = set("lun mar mer jeu ven sam dim mini may march fall go c word".split())            # trop courts ou trop ambigus pour en etre sur
CHIFFREES = {"nombre", *UNITES}
class Fait:
    """Une valeur du texte : sa nature (jour, couleur, argent...), sa valeur, sa place, le nom qui la suit. « marque » : ou commence la correction qui l'amene."""
    __slots__ = ("type", "val", "i", "j", "nom", "fin", "gros", "marque", "redit")
    def __init__(s, type, val, i, j, nom="", fin=None, gros=False, marque=0): s.type, s.val, s.i, s.j, s.nom, s.fin, s.gros, s.marque, s.redit = type, val, i, j, nom, fin or j, gros, marque, False
@vite.retenir(256, copie=vite.jumeaux)
def faits(t):
    L = []
    for m in GROSSO.finditer(t):
        n = re.match(r"[a-z][a-z'-]+", t[m.end():]) if m["de"] or m["g"] == "dozen" else None
        L.append(Fait("nombre", "6" if m["h"] else str(int(_GROS[m["g"] or m["c"]])*(int(m["k"]) if (m["k"] or "").isdigit() else _FOIS.get(m["k"], 1))), m.start(), m.start("de") if m["de"] else m.end(), n[0] if n else "", m.end(), True))
    libre = lambda i, j: not any(f.i < j and i < f.fin for f in L)
    for m in _TEL.finditer(t): L.append(Fait("tel", re.sub(r"\D", "", m[0]), m.start(), m.end()))
    for m in _COINS.finditer(t):
        if libre(m.start(), m.end()): L.append(Fait("coin", re.sub(r"^(?:tout |on |to |at |in |the )+", "", m[0]), m.start(), m.end()))
    for m in NOMBRE.finditer(t):
        v = Valeur(m, t); i = v.i-(1 if v.devant else 0); j = max(v.j, v.k); k = v.type or "nombre"

        if not libre(i, j): continue
        if k == "duree" and re.match(r" ?(?:heures?|hours?)", t[v.j:]) and re.search(r"\b(?:a|vers|des|at|avant|apres) $", t[:i]): k = "heure"
        s = re.match(r" ([a-z][a-z'-]{2,})", t[j:]); L.append(Fait(k, re.sub(r"[:h](?:00)?$|:", "h", v.n) if k == "heure" else v.n, i, j, s[1] if s and s[1] not in VIDES and not (v.mois and k == "nombre") else v.mois if k == "nombre" else ""))      # « may 3 » : le 3 compte des jours de mai, « no wait 8 ppl » ne le change pas
    for m in MOT.finditer(t):
        f = FAMILLE.get(m[0])
        if m[0] in ("midi", "noon", "minuit", "midnight") and re.search(r"\b(?:a|at|vers|by|avant|before|apres|after|non|no|finalement) $", t[:m.start()]): L.append(Fait("heure", "12h" if m[0] in ("midi", "noon") else "0h", m.start(), m.end())); continue
        if f and f != "place" and (m[0] not in _BREFS or f == "mois" and re.match(r" \d", t[m.end():])) and libre(m.start(), m.end()): L.append(Fait(f, m[0], m.start(), m.end()))
    return sorted(L, key=lambda f: f.i)

_FINP = re.compile(r"[!?\n;]|(?<!\b[ap]\.m)\.(?!\d|\w)|…")
@vite.garder(1024)
def _zone(t, i): z = max(0, i-400); return max([m.end() for m in _FINP.finditer(t, z, i)] or [z])      # le debut de la phrase
_MF = r"(?:non|nan|nah|nope|no+)"; _MOL = r"(?:en fait|actually|enfin|pardon|sorry|wait|attends?|make it|plutot)"
_TK = r"ah|euh+|heu+|hum+|uh+|um+|oh|oups|oops|enfin|bon|mince|zut|merde|shit|ouais|mais|but|well|like|et puis|et|and|ok|okay|also|aussi|non|nan|nah|nn|nope|no+|en fait|actually|pardon|sorry|wait|attends?|finalement|au final|ou plutot|plutot|or rather|rather|hold on|c'est pas ca"
_suite = lambda x: rf"(?P<m>(?>(?:(?:{x})(?![\w'-])[\s,;.…:!-]+)*))"                              # une seule lecture possible, jamais de retour en arriere : « non non non... » bloquait le programme
_AVANT = _suite(_TK+r"|make that|scratch that|strike that|never ?mind|nvm|i meant?|je v(?:eux|oulais) dire|my bad|correction"); _AVANT2 = _suite(_TK)
_CORRIGE = re.compile(r"\b(?:non|nan|nah|nope|no+|en fait|actually|pardon|sorry|wait|attends?|finalement|au final|plutot|or rather|enfin|oups|oops|make that|scratch that|strike that|i meant?|je v(?:eux|oulais) dire|my bad)\b")
_ENTRE = r"(?:(?:en fait|actually|finalement|plutot|rather|attends?|wait|euh|uh|um|bon|allez|disons|say|let's (?:say|do|go with|make it)|make it|make that|i mean|i meant|je v(?:eux|oulais) dire|on (?:part sur|va dire|dit|met|sera|est)|we'll be|we're|mets?(?:[- ](?:le|la|les))?|mettez|passe|prends|c'est|ce sera|it's|it'll be|non|nan|no|oublie|laisse tomber|never ?mind|ok|okay)[\s,.…:]+)*"
_GARDE = r"(?:(?:on |je |i'll |i |we'll |we |let's )?(?:gardes?|garder|restes?(?: sur| a)?|laisse(?! tomber)(?: a| sur)?|leave(?: it)?(?: at| on| in)?|reviens(?: a| sur)?|revient(?: a| sur)?|retourne a|remets?|keep(?: it)?(?: at| on)?|stick (?:with|to)|stay (?:with|on|at)|go back to|going back to|back to|leave it at)[\s,]+)?"
_PETIT = r"(?:(?:l'|d'|(?:genre|like|more like|around|about|environ|vers|autour de|juste|just|only|seulement|le|la|les|the|en|in|a|au|at|to|pour|for|on|sur|de|du|by) )){0,3}"
_MARQ = re.compile(rf"(?P<m>[\s,;.…:!?-]*(?<![\w'-]){_H}(?P<q>{FORT}|{_MF}|{_MOL})(?![\w'-])[\s,;.…:!-]*)(?P<r>{_ENTRE}(?P<g>{_GARDE})(?:(?:en fait|plutot|actually|finalement)[\s,]+)?{_PETIT})")
_NETTE = re.compile(r"\b(?:non|nan|no+|nope|nah)\b.*\b(?:attends?|wait|en fait|actually|pardon|sorry|plutot|finalement|non|nan|no+)\b|\b(?:wait|attends?|enfin|en fait|actually|euh|uh|um|ah|oups|oops|oh|sorry|pardon|mince|zut|shit|merde)\b.*\b(?:non|nan|no+)\b|scratch that|strike that|make that|or rather|ou plutot|i mean|i meant|je v(?:eux|oulais) dire|my bad|\b(?:je |j)(?:deconne|rigole|plaisante)\b|\bjk\b|\bkidding\b", re.S)
_APRES_OK = re.compile(r"\s*(?:$|[.,;:!?\n)…/]|- |(?:(?:et|and|mais|but|donc|car|so|puis|then|parce|because|pour|for|avec|with|sans|without|dans|in|sur|sous|under|a(?! (?:ete|pas|ferme)\b)|at|au|aux|de|du|des|of|chez|par|by|vers|en|quand|when|before|avant|after|apres|until|stp|svp|please|pls|plz|merci|thanks|finalement|actually|instead|pardon|sorry|max|maxi|maximum|environ|pile|final|maintenant|now|matin|soir|midi|aprem|apres-midi|morning|afternoon|evening|night|noon|prochaine?|next|voila|claire?s?|foncee?s?|pale|vifs?|vives?|tops?|each|chacun|non|nan|no|nope|wait|attends?|enfin|euh|uh|ah|oh|oups|oops|plutot|rather|quoi|ouais|oui|yes|yeah|tonight|demain|tomorrow)(?![\w'])|d'|jusqu'|du coup\b|on (?:the|my|your|our|a|\w+day)\b|c'est (?:bon|mieux|parfait|decide|ok|bien|final|mon dernier mot)\b|(?:it's|is|sera|est) (?:better|fine|final|mieux|parfait)\b))")
_DOUTE = re.compile(r"\s*,?\s*(?:ou|or|voire|peut[- ]etre|maybe|perhaps|ptet|je sais pas|je ne sais pas|jsp|jsais pas|idk|not sure|pas sur|non plus|neither|either|si (?!possible|tu peux|c'est possible|vous pouvez|besoin)|if (?!possible|you can|that's ok|needed))\b|\s*(?:oui|yes|ok|okay|yeah|non|no|nan)\s*(?:$|[.,;!?\n])|\s*,?\s*(?:c'est|it's|is|est|sera) (?:pas|not|trop|too|ferie|mort|complet|pris|ferme|impossible|annule|taken|closed|full|off|deja|already|aussi|also)\b|\s*,?\s*(?:c'est|it's) (?:une?|a|le|la|the)\b|\s*(?:of (?:them|those|these|which)|d'entre (?:eux|elles|nous)|et (?:demie?|quart)|moins (?:le quart|\w+)|and an? (?:half|quarter))\b")
_USAGE = re.compile(r"\s*,?\s*(?:pour|for|sur|on|dans|in|avec|with|chez|si|if|quand|when|comme|as|sous|under|a|au|at|to)\b")      # « garde le 14 pour le dentiste », « keep blue for the buttons » : une autre demande, pas un retour
_PATIENTE = re.compile(r"(?<![\w'-])(?:wait|attend(?:s|ez)?|hold on|hang on) (?:(?:encore|juste|just|another|about|environ|for|to|a|until|till|jusqu'a|le) )?$")
_ETAPE = re.compile(r"[\d.,]*(?:[a-z]+)? ?(?:"+UNITES["duree"]+r"|heures?|hours?)(?![a-z0-9])(?!,? (?:pardon|sorry|en fait|actually|finalement|plutot|instead|rather|je v\w+ dire|i mean))"); _PUIS = re.compile(r",? (?:puis|then|et|and|avant|before)\b")
def _etape(t, a, j, fin):
    """« 8, wait 6 hours, then... », « lundi, attends mercredi et relance » : on attend pour de bon, ce n'est pas un changement d'avis. « wait, 6 hours » en reste un. t[a:j] : la marque ; fin : la fin de la nouvelle valeur."""
    k = _PATIENTE.search(t, a, j); return bool(k and not _CORRIGE.search(t, a, k.start()) and (_ETAPE.match(t, j) or _PUIS.match(t, fin)))
def _interdit_nb(t, x, y, q):
    """« Python 3.12, no 3.13 features », « Windows 11, no 10 support » : le nombre fait partie d'un nom, et « no » interdit une chose nouvelle. « i want 3, no 4 slides » corrige."""
    w = re.search(r"([a-z][\w.+#-]*) $", t[:x.i]); return bool(q == "no" and y.nom and not x.nom and w and w[1] not in VIDES and (FAMILLE.get(w[1]) or not any(n == "verb" for _, n, _ in natures(w[1]))))
_REPONSE = re.compile(r"[,;]\s*(?:(?:mon|ma|mes|my|le|la|les|the) )?(?P<w>[a-z][\w-]+)$"); _NONV = re.compile(r" (?:non|nan|no|nope),(?! ?(?:non|no|attends?|wait|pardon|sorry|en fait|actually|plutot|finalement|enfin|je v|i mean)\b)")
def _reponse(t, i):
    """« paul lundi, marie non, julie mardi » : une reponse sur marie, pas un changement d'avis."""
    x = _REPONSE.search(t, max(0, i-40), i); return bool(x and _NONV.match(t, i) and (FAMILLE.get(x["w"]) in ("prenom", "proche") or propre(x["w"]) == "inconnu"))
def _refus(t, m):
    """« oui ou non », « dis non a lundi », « lundi et non mardi » : ce « non » ne corrige rien."""
    if _reponse(t, m.start()): return True
    q = m["m"].strip(" ,;.…:!?-\n"); a = t[max(0, m.start()-16):m.start()].rstrip(" ,;.…:!?-\n")
    if re.match(r"(?:et|and|mais|but) (?:non|nan|no|not)\b", q) and not _NETTE.search(q[3:]): return True
    return bool(re.match(r"(?:non|nan|no+|nope|nah|wait|attends?)\b", q) and re.search(r"\b(?:ou|or|et|and|que|si|dit|dire|dis|repond\w*|answer\w*|saying|say|says|said|is|was|there'?s|with|have|has|got|want|need|of|then|to|must|should|can|pourquoi|a|sinon|plus|une?|the)$", a))
def _suite_sure(t, j, faible=False):
    """Ce qui suit la nouvelle valeur ne doit pas en faire autre chose : « non 2 sont morts », « non mardi ou mercredi », « enfin mardi j'ai dentiste »."""
    r = t[j:j+60]
    if not _APRES_OK.match(r) or _DOUTE.match(r): return False
    return not faible or bool(re.match(r"\s*(?:$|[.;:!\n)…]|,(?! ?(?:j'|je |i |i'm|on |c'est |it's ))|(?:et|and|parce|because|car|stp|svp|please|pardon|sorry|en fait|finalement|actually|instead|non|no|nan|du coup|maximum|max|matin|soir|midi|aprem|morning|afternoon|evening|night)\b|(?:a|at) \d)", r))
def _accord(x, y):
    """La seconde valeur peut-elle remplacer la premiere ? Meme nature, ou nombre sans unite."""
    if y.type not in CHIFFREES: return x.type == y.type
    if x.type not in CHIFFREES: return False
    if y.type != "nombre": return x.type == y.type or x.type == "nombre" and not x.nom
    return not y.nom or (x.nom[:4] == y.nom[:4] if x.nom else x.type == "nombre")
def _nb(f): m = re.match(r"\d+(?:[.,]\d+)?", f.val); return float(m[0].replace(",", ".")) or None if m else None
_PREMIER = re.compile(r"(?:le |la |the |my |ma |mon )?(?:(?:premiere?|1ere?|first|initiale?|original)(?: (?P<n>idee|version|date|option|one|idea|choice|choix|proposition|couleur|color|colour|heure|chiffre|number|plan))?|comme (?:avant|au debut|prevu)|as before)(?=\s*(?:$|[.,;!?\n]))")
_ORDRE = re.compile(r"\b(?:make it|mets?|mettez|passe)\b")
_MAINTENANT = re.compile(r"(?: ?[a-z%€$]+){0,2}[\s,]*\b(?:right now|currently|now|at the moment|for now|as of now|at present|actuellement|en ce moment|pour (?:l'instant|le moment)|aujourd'hui|maintenant|a l'heure actuelle)\b")
_DEMANDE = re.compile(r"\b(?:set|make|put|use|do|give|write|book|order|change|send|get|take|let's|want|need|mets?|mettez|fais|faites|prends|ecris|reserve|commande|veux|voudrais|faut|donne|passe|regle)\b")
_ETAIT = re.compile(r"(?:\b(?:is|are|was|were|est|sont|etait|fait|faisait|currently|actuellement|defaults? to|default of)|'s) (?:(?:currently|now|actuellement|set|regle\w*|fixe\w*|only|just|still|encore|toujours|at|to|a|around|environ|only|de|sur|en) )*$")
_JONCTION = {"et", "and", "mais", "but", "puis", "then", "qui", "que", "that", "quand", "when", "si", "if"}
_RETOUR = set("garde gardes garder reste restons rester laisse laisser back keep leave stay stick remets reviens revient retourne".split())
_CREUX = set("allez hmm hum mmh euhh well then alors donc so bref anyway you know what tu sais quoi bon non no finalement en fait actually on it that's fine let's go to i we'll euh ah oh wait attends sorry pardon ok okay just juste sur a at the le la".split())
_ENCORE = re.compile(rf"[\s,;.…]+(?>(?:(?:{_TK}|make that|scratch that|i meant?|je v(?:eux|oulais) dire|my bad|jk)(?![\w'-])[\s,;.…]+)+)")
_VIDE = re.compile(rf"(?:[\s,;.…]+(?:{_TK}|{FORT}|je dis n'importe quoi|n'importe quoi|(?:i'?m |i am )?talking nonsense|du coup|so|then|alors)(?![\w'-]))*[\s,;.…]*$")
def _present(t, z, x, seul):
    """La valeur x est-elle donnee comme l'etat des choses (« the limit is 20 », « timeout 1500 ms right now »), et non demandee puis reprise (« set it to 5 now, make it 10 ») ? seul : l'ordre qui suit n'a aucune marque de correction."""
    e, m = _ETAIT.search(t[z:x.i]), _MAINTENANT.match(t, x.j); return bool(e and m or seul and (e or m and not _DEMANDE.search(t[z:x.i])))
def _chaines(t, F):
    """Les suites « lundi, non mardi, non en fait garde lundi » : [[fait, fait, ...]], la derniere valeur gagne. Une suite douteuse est jetee en entier."""
    C, flou, mou = [], [], []; D = {f.i: f for f in F}
    for m in _MARQ.finditer(t):
        a, j = m.start(), m.end()
        if a == 0 or _refus(t, m): continue
        z = _zone(t, a); nette = bool(_NETTE.search(m[0])); plein = nette or bool(re.search(rf"\b(?:{_MF}|finalement)\b", m["q"])); g = bool(m["g"])
        if C and (p := _PREMIER.match(t, j)) and (g or p["n"] or p[0].startswith(("comme", "as "))) and a-C[-1][-1].fin < 60:      # « non garde la premiere idee »
            x = C[-1][0]; C[-1].append(Fait(x.type, x.val, x.i, x.j, x.nom, p.end(), x.gros, a)); continue
        y = next((f for f in F if m.start("r") <= f.i <= j < f.j), None); redit = False
        if not y and (n := re.match(r"(?:pas|not) (?:(?:le|la|the|en|in|a|au|du|de|pour|for) )*", t[j:])):                          # « mardi, non pas mardi, jeudi »
            x = next((f for f in F if f.i <= j+n.end() < f.j), None); p = re.match(r"[\s,.]+(?:(?:mais|plutot|but|rather|instead|en|in|le|a|au|the|du|de|pour|for) )*", t[x.fin:]) if x else None
            y = next((f for f in F if x.i < f.i <= x.fin+p.end() < f.j), None) if p else None
            if not y or not any(f.type == x.type and f.val == x.val and z <= f.i < a for f in F): continue
            redit = x.redit = True                                                                       # l'ancienne valeur est redite apres « pas » : ce n'est plus un interdit possible
        if not y or _etape(t, a, y.i, y.fin): continue
        if y.type == "mois" and (k := D.get(y.j+1)) and k.type == "nombre" and any(f.type == "mois" and f.val == y.val and D.get(f.j+1) and D[f.j+1].type == "nombre" for f in F if z <= f.i < a): y = k      # « may 3, no may 10 »
        A = [f for f in F if z <= f.i and f.j <= a and _accord(f, y)][-12:]
        if not A: continue
        x = A[-1]
        if (c0 := _compl(t, y.j)) and (c1 := _compl(t, x.j)) and c0[:5] != c1[:5]:
            N = [f for f in A if _compl(t, f.j)[:5] == c0[:5]]
            if len(N) != 1: continue
            flou += [x, y]; continue
        if _interdit_nb(t, x, y, m["m"].strip(" ,;.…:!?-\n")): continue
        if not plein and (m["q"] == "make it" or _ORDRE.search(m["r"])) and _present(t, z, x, m["q"] == "make it"): continue      # « the limit is 20 right now, make it 50 » : ce qui est, puis ce qu'on demande ; personne n'a change d'avis
        W = re.findall(r"[a-z0-9']+", t[x.j:a]); s = re.match(r"\s*([a-z][a-z'-]+)", t[y.fin:]); fin = y.fin
        if x.gros and W[:1] in (["de"], ["d'"], ["of"]): W = W[1:]
        if x.nom and W and x.nom.startswith(W[0].strip("'")): W = W[1:]
        if y.nom and s and s[1] == y.nom and (y.type == "nombre" if not x.nom else x.nom[:4] == y.nom[:4]): fin = y.fin+s.end()
        c = next((c for c in C if c[-1] is x), None); suite = lambda f: bool(c) and any(f is k for k in c[-12:])
        bout = fin                                                                               # « enfin lyon a 11h on repart » : c'est ce qui suit tout le groupe qui compte
        while (k := _COLLE.match(t, bout)) and (f := D.get(k.end())): bout = f.fin
        sur = x.val != y.val and _suite_sure(t, fin, not plein) and (bout == fin or _suite_sure(t, bout, not plein)) and len(W) <= (4 if plein else 2) and not NIE.search(t[:x.i]) and not re.search(r"\b(?:sauf|except|ni|nor|ou|or)\s+(?:(?:le|la|the|en|in|a|at|un|une) )*$", t[max(0, x.i-16):x.i])
        if (k := re.match(r"\s*(?:et|and|,)\s+(?:(?:le|la|the|en|on|a|at) )*", t[fin:])) and any(f.i == fin+k.end() and f.type == y.type for f in F) and len(A) > 1 and A[-2].type == x.type and re.fullmatch(r"\s*(?:,|et|and|, ?et|, ?and)\s+(?:(?:le|la|the|en|on|a|at) )*", t[A[-2].fin:x.i]) and y.type not in CHIFFREES: sur = False      # « lundi, mardi et mercredi, non jeudi et vendredi » : combien en tombe-t-il ?
        if y.type in CHIFFREES and (_AVANT_LUI.search(t[max(0, x.i-20):x.i]) or _PAR.match(t, y.fin) or y.type == "nombre" and not y.nom and bout > fin and (f := next(f for f in F if f.fin == bout)).type == "nombre" and not f.nom): sur = False      # « 30 out of 40, no 35 », « for 4 at 7, no for 6 at 8 »
        if set(W) & {"ou", "or"} or set(W) & _JONCTION and y.type not in ("jour", "mois", "heure"): sur = False
        if sur and y.type in CHIFFREES:                                                    # « 15 for 30min no wait 18 » : lequel des deux ? l'IA decide
            autres = [f for f in A if f is not x and f.type in CHIFFREES and not suite(f)] if y.type == "nombre" and not y.nom else []; b, e = _nb(y), _nb(x); loin = lambda u, v: max(u, v)/min(u, v)
            if autres and (W or not b or not e or any(f.type == "nombre" and not f.nom and x.type != "nombre" or (d := _nb(f)) and loin(d, b) < loin(e, b) for f in autres)): sur = False
            if y.nom and not x.nom and not plein: sur = False
        elif sur and not nette and not g and not redit and y.type not in ("jour", "mois") and re.search(r"\bno+ (?!the |it's |make it )", m[0]+" "): mou.append(y)      # « a blue logo, no red » : peut-etre un interdit
        if not nette and not c and re.search(r"\b(?:no|non|nan|yes|oui) (?:(?:to|a|au|pour|for|on|le|la|the) )*$", t[:x.i]): sur = False      # « no to monday, no to tuesday »
        if not nette and plein and re.search(r"\b(?:oui|yes|ok)\b", t[z:a]) or m["q"] == "plutot" and "," not in m["m"]: sur = False      # « oui pour lundi, non mardi » : deux reponses
        if any(f is not x and f.val == y.val and f.type == y.type and not suite(f) for f in A): sur = False      # « lundi, mardi et mercredi, enfin mardi » : une liste
        if g and re.search(r"\b(?:gard|keep|laiss|leave)", m["g"]) and _USAGE.match(t, fin): sur = False
        if sur and y.type in CHIFFREES and (k := re.match(r" (?:de |d'|of )(?:la |the )?([a-z]{3,})", t[fin:])) and not y.gros and not re.search(rf"\b{re.escape(k[1][:5])}", t[z:a]): sur = False      # « 20 euros, non 10 euros de reduction » : une autre somme
        if (k := re.match(r"\s*(?:-\s*|(?:a|au|to|until|jusqu'au?|et|and) (?:(?:le|la|the) )?)", t[fin:])) and any(f.i == fin+k.end() and _accord(f, y) and not f.nom for f in F) and (y.type in CHIFFREES or k[0].strip() not in ("et", "and")): sur = False      # « de 14h a 16h, non de 15h a 17h » : deux bornes
        if not sur: flou += [x, y]; continue
        y.marque = a; y.fin = fin
        if c: c.append(y)
        else: C.append([x, y])
    for c in C:                                                                                  # « 10, non 12, tu sais quoi, on revient a 10 » : l'ancienne valeur redite avec un verbe de retour gagne
        y = c[-1]; f = next((f for f in F if y.fin <= f.i < y.fin+70 and any(f.val == k.val and _accord(k, f) for k in c[:-1])), None); W = set(re.findall(r"[a-z']+", t[y.fin:f.i])) if f else set()
        if W & _RETOUR and W <= _RETOUR | VIDES | _CREUX:
            if _USAGE.match(t, f.fin): continue
            if _suite_sure(t, f.fin): f.marque = y.fin; c.append(f)
            else: flou.append(y)
    encore = lambda c: (k := _ENCORE.match(t, c[-1].fin)) and _CORRIGE.search(k[0]) and any(k.end() <= f.i <= k.end()+12 and (_accord(c[-1], f) or f.type == "mois") for f in F)      # « le 17, non 14, non ok juin 20 » : une autre correction suit et n'a pas ete comprise
    relance = lambda c: re.match(r"[\s,;.]*(?:donc |alors )?bref\b", t[c[-1].j:]) or c[-1].type in CHIFFREES and re.match(r"[\s,;.]*(?:[a-z]+[\s,;.]+)?(?:(?:bon|ou|non|no|et puis|et|or|oh|ok)[\s,;.]+){0,2}(?:allez|aller|disons|mettons|make (?:it|that)|let'?s say|say|go for|go with)\b[^\d.!?\n]{0,20}\d", t[c[-1].j:])      # « 3, non 2, allez 4 » : ni 2 ni 3
    C = [c for c in C if not encore(c) and not relance(c)]
    return [c for c in C if not any(f is d for f in c for d in flou+(mou if c[-1].val != c[0].val else []))]
_ETIQUETTE = re.compile(r"((?:(?:le|la|les|l'|une?|mon|ma|mes|the|my|a) ?)?(?P<n>[a-z][a-z'-]{2,})(?: (?:en|de|a|au|in|is|est|sera|on|at|to|pour|for|c'est))?(?: (?:le|la|the))? )$")
def _dire(texte, t, F, c, en):
    """(abandonne, garde) en clair. Si l'ancienne valeur sert aussi ailleurs dans le message, le nom qu'elle qualifie est dit avec ; sans nom sur, rien : l'IA effacerait la mauvaise."""
    y = c[-1]; V = {}
    for f in c[:-1]:
        if f.val != y.val: V.setdefault(f.val, f)
    if not V: return None
    unite = lambda f: re.sub(r"^[\d.,:]+|^[a-z]+(?= )", "", t[f.i:f.j]).strip(); X = list(V.values()); simple = y.type in CHIFFREES and y.type != "heure" and len({unite(f) for f in (*X, y)} - {""}) < 2 and not any(f.gros for f in (*X, y))
    lib = lambda f: (re.match(r"[$€£]?[\d.,:]*\d|[^\W\d_]+", texte[f.i:f.j]) or [texte[f.i:f.j]])[0] if simple else texte[f.i:f.j].strip()
    double = [f for f in X if any(k.val == f.val and (k.type == f.type or {k.type, f.type} <= CHIFFREES and "nombre" in (k.type, f.type)) and not k.redit and not any(k is q for q in c) for k in F)]
    if double:
        n = X[0].nom or y.nom
        if y.type in CHIFFREES:
            if not n or any(k.val == f.val and k.nom == n and not any(k is q for q in c) for f in double for k in F): return None
            de = lambda f: (texte[f.j:f.fin].rstrip()+" ").replace("' ", "'") if f.gros and f.fin > f.j else " "
            return (" ni " if not en else " or ").join(lib(f)+de(f)+n for f in X), lib(y)+(" de " if y.gros and not en else de(y))+n
        e = _ETIQUETTE.search(t[_zone(t, X[0].i):X[0].i]); d = X[0].i-len(e[0]) if e else 0
        if not e or e["n"] in VIDES or sum(1 for _ in re.finditer(r"\b"+re.escape(e["n"])+r"\b", t)) > 1: return None
        tete = texte[d:X[0].i]; return (" ni " if not en else " or ").join(tete+lib(f) for f in X), tete+lib(y)
    return (" ni " if not en else " or ").join(map(lib, X)), lib(y)
def _poser(texte, c):
    """La chaine appliquee au texte : la derniere valeur prend la place de la premiere, « de » compris (« une vingtaine de photos, non 30 » -> « 30 photos »)."""
    x, y = c[0], c[-1]; milieu = texte[x.fin:c[1].marque]; v = texte[y.i:y.j]; mot = milieu.strip()
    if y.type == "nombre" and not y.gros and (u := re.fullmatch(r"([$€£]?)\d[\d.,]*( ?[^\d\s][^\d]*)?", texte[x.i:x.j])): v = u[1]+v+(u[2] or "")      # « 33 minutes non 16 non bon 13 » : l'unite reste
    if y.gros and mot: v += {"dozen": " ", "couple": " of "}.get(re.sub(r"\W", "", v.split()[-1].lower()), " d'" if cle(mot)[0] in "aeiouh" else " de ")
    elif mot and not milieu[0].isspace(): v += " "
    return texte[:x.i]+v+milieu+texte[y.fin:]

# « le gris 2 et le noir 1, enfin l'inverse » : les deux valeurs changent de place
_INVERSE = re.compile(rf"[\s,;.…:!-]*(?<![\w'-]){_AVANT}(?:(?P<a>(?:(?:c'est|fais|mets|fait|do|make) )?(?:(?:it's |it |plutot |exactement |tout )?(?:l'inverse|le contraire|the (?:other|opposite|wrong) way (?:a?round)|(?:other|opposite) way (?:a?round)|the opposite|the reverse|dans l'autre sens)|(?:swap|switch|flip|reverse|inverse|echange|permute|intervertis)[ -]?(?:those(?: two)?|them|these|the two|les(?: deux)?)(?: a?round)?))|(?P<b>(?:je )?(?:me |m'|j'me )(?:suis )?(?:trompee?|plantee?|gouree?) de sens|j'ai (?:tout )?inverse(?: les deux)?|i (?:got|had|have|mixed) (?:it|them|those) (?:backwards?|reversed|mixed up|up|the wrong way a?round)))(?![\w'-])(?:[\s,]+(?:en fait|pardon|sorry|finalement|actually|instead|plutot|voila))*(?=\s*(?:$|[.,;!\n)]|(?:et|and|mais|but|stp|svp|please|du coup|merci|thanks|because|parce|car|mdr|lol)\b))")
_DEUX = re.compile(r"\s*,\s*(?:(?:et|and|puis|then|mais|but) )?(?=\S)|\s+(?:et|and|mais|but|puis|then|while|tandis que|alors que)\s+|\s*/\s*")
_NP = r"(?:(?:les?|la|l'|une?|mon|ma|mes|ton|ta|tes|the|my|your|a) ?)[a-z][\w-]+"
_ORDONNE = re.compile(rf"(?<![\w'])(?P<x>{_NP}) (?:avant|apres|before|after|devant|derriere|behind|in front of|sous|under|above|below|on top of) (?P<y>{_NP})\s*$")
_DE_A = re.compile(r"(?<![\w'])(?P<d>du |de la |de l'|des |de |d'|from (?:the )?)(?P<x>[\w-]+)(?P<e> (?:au |aux |a la |a l'|a |vers le |vers la |vers l'|vers |en |jusqu'a |jusqu'au |to (?:the )?|into ))(?P<y>[\w-]+)\s*$")
_NU_A = re.compile(r"(?<![\w'])(?P<x>[a-z][\w-]+)(?P<e> (?:to|vers|a|->) )(?P<y>[a-z][\w-]+)\s*$")
_TETE = re.compile(rf"(?P<n>{_NP}|[a-z][\w-]+)(?= \S)"); _AUTRE = re.compile(r"\b(?:lui|moi|toi|elle|eux|elles|him|her|me|us|them|he|she)\b"); _POUR = re.compile(r"^(?P<a>.{2,40}?) (?P<c>pour|for|avec|with|to|chez|dans|in|sur|on|en|a|au|aux|is|est|=) (?P<b>\S+(?: \S+){0,2})$")
def _echange(texte, *P):
    """Les morceaux [i:j] et [k:l] du texte changent de place."""
    for (i, j), (k, l) in sorted(P, reverse=True): texte = texte[:i]+texte[k:l]+texte[j:k]+texte[i:j]+texte[l:]
    return texte
def _actes(x, y):
    """Deux personnes qui font deux gestes differents : (place de la 1re, place de la 2e, sont-ce des noms propres ou des gens ?). None si le geste est le meme, ou s'il n'y en a pas."""
    def lire(s):
        for m in re.finditer(r"(?:(?P<d>les?|la|l'|un|une|mon|ma|mes|the|my|a) ?)?\b(?P<n>[a-z][a-z-]+) (?:(?:va|doit|peut|will|must|should|can|has to) )?(?P<v>[a-z]{3,})\b", s):
            if m["n"] in VIDES or m["v"] in VIDES or m["n"] in _PETITS: continue
            V = {n for _, n, _ in natures(m["v"])}
            return (m.span("n"), m["v"], not m["d"]) if "verb" in V and not re.fullmatch(r"(?:est|sont|is|are|was|has|have|ont|fait|prend|takes?|gets?|does)", m["v"]) else None
    p, q = lire(x), lire(y)
    return (p[0], q[0], p[2] and q[2]) if p and q and p[1][:4] != q[1][:4] and x[slice(*p[0])] != y[slice(*q[0])] else None
def _paire(texte, t, z, a):
    """Les deux valeurs a echanger dans t[z:a], ou None. Rend (debut utile, liste d'echanges)."""
    s = t[z:a]; B = [z]+[z+k for m in _DEUX.finditer(s) for k in m.span()]+[z+len(s.rstrip())]; P = [(B[k], B[k+1]) for k in range(0, len(B), 2) if t[B[k]:B[k+1]].strip()]
    if len(P) > 1:
        (i1, j1), (i2, j2) = P[-2:]; F = faits(t[:a]); genre = lambda f: "chiffre" if f.type in CHIFFREES and f.type != "heure" else f.type; dans = lambda i, j: [f for f in F if i <= f.i and f.j <= j]; A1, A2 = dans(i1, j1), dans(i2, j2); G1, G2 = [genre(f) for f in A1], [genre(f) for f in A2]
        K = [g for g in dict.fromkeys(G2) if G1.count(g) == G2.count(g) == 1 and A1[G1.index(g)].val != A2[G2.index(g)].val]
        if len(P) > 2 and any(genre(f) in K for f in dans(*P[-3])): return None                 # trois personnes, trois jours : l'inverse de quoi ?
        mots = lambda i, j, A: {w[0] for w in re.finditer(r"[a-z]{3,}", t[i:j]) if w[0] not in VIDES and not any(f.i <= i+w.start() < f.j for f in A)}; autres = mots(i2, j2, A2)-mots(i1, j1, A1) or set(_AUTRE.findall(t[i2:j2]))-set(_AUTRE.findall(t[i1:j1]))
        def paquets(A, G):                                                                       # « lundi à 14h » se deplace en un bloc
            L = []
            for f, g in zip(A, G):
                if g not in K: continue
                if L and _LIENS.fullmatch(t[L[-1][-1][0].j:f.i]): L[-1].append((f, g))
                else: L.append([(f, g)])
            return L
        if K and (y := _actes(t[i1:j1], t[i2:j2])):                                                # « Paul ouvre a 8h et Lise ferme a 19h, non l'inverse » : les personnes changent, pas les heures
            return (i1+y[0][0], [((i1+y[0][0], i1+y[0][1]), (i2+y[1][0], i2+y[1][1]))]) if y[2] else None
        U, V = paquets(A1, G1), paquets(A2, G2)
        if K and len(U) == len(V) and [[g for _, g in p] for p in U] == [[g for _, g in p] for p in V] or K and len(K) == 2 and not autres:
            if [[g for _, g in p] for p in U] != [[g for _, g in p] for p in V] or len(U) == 1 and len(K) == 2 and not autres:      # « le gris 2 croquettes et le noir 1 » : deux valeurs seulement, on echange la plus chiffree
                k = min(K, key=lambda g: "chiffre heure coin jour moment mois".split().index(g) if g in "chiffre heure coin jour moment mois".split() else 9); U, V = [[(A1[G1.index(k)], k)]], [[(A2[G2.index(k)], k)]]
            elif len(U) == 2 and not autres: U, V = U[-1:], V[-1:]
            if len(U) == 1 and (autres or len(K) > len(U[0]) or len(set(G2)) > len(U[0])):
                f, g = U[0], V[0]; nu = lambda q: NOMBRE.match(t, q.i) if q.type in CHIFFREES and not q.gros and t[q.i] not in "$€£" else None
                if len(f) == 1 and (m1 := nu(f[0][0])) and (m2 := nu(g[0][0])) and f[0][1] == "chiffre":
                    u1, u2 = t[m1.end():f[0][0].j].strip(), t[m2.end():g[0][0].j].strip()
                    if not u1 or not u2 or u1.rstrip("s") == u2.rstrip("s"): return i1, [((m1.start(), m1.end()), (m2.start(), m2.end()))]      # la meme unite reste a sa place
                return i1, [((f[0][0].i, f[-1][0].j), (g[0][0].i, g[-1][0].j))]
            return None
        if K: return None
        s1, s2 = t[i1:j1], t[i2:j2]
        if d := re.search(r"\b(?:d'abord|en premier|first)[\s,]+", s1):
            e = re.match(r"(?:ensuite |apres |after(?: that)? |second )*", s2).end(); b = re.search(r"\s+(?:ensuite|apres|after)$", s2)
            return i1+d.start(), [((i1+d.end(), j1), (i2+e, i2+b.start() if b else j2))]
        p, q = _POUR.match(s2), None
        if p: q = re.search(rf"(?P<n>[\w'-]+) {re.escape(p['c'])} (?P<b>\S+(?: \S+){{0,2}})$", s1)
        if p and q and p["a"].split()[-1] != q["n"] and p["b"] != q["b"] and not {p["b"].split()[-1], q["b"].split()[-1]} & VIDES: return i1, [((i1+q.start("b"), i1+q.end("b")), (i2+p.start("b"), i2+p.end("b")))]      # « un cafe pour paul et un the pour marie »
        p, q = _TETE.match(s1), _TETE.match(s2); tete = lambda m: re.sub(r"^(?:(?:les?|la|une?|mon|ma|mes|ton|ta|tes|the|my|your|a) |l')", "", m["n"])
        if p and q and (" " in p["n"] or "'" in p["n"]) == (" " in q["n"] or "'" in q["n"]) and tete(p) != tete(q) and nominal(tete(p)) and nominal(tete(q)) and (w := re.match(r" ([a-z]{2,})", s1[p.end():])) and any(n == "verb" for _, n, _ in natures(w[1])): return i1, [((i1, i1+p.end()), (i2, i2+q.end()))]      # « paul fait la cuisine et marie le menage »
        z, s = i2, t[i2:a]
    if m := _ORDONNE.search(s): return z+m.start(), [((z+m.start("x"), z+m.end("x")), (z+m.start("y"), z+m.end("y")))]
    if (m := _NU_A.search(s)) and FAMILLE.get(m["x"]) == FAMILLE.get(m["y"]) in ("langue", "ville", "jour", "mois") and m["x"] != m["y"]: return z+m.start(), [((z+m.start("x"), z+m.end("x")), (z+m.start("y"), z+m.end("y")))]
    if (m := _DE_A.search(s)) and m["x"] != m["y"] and not {m["x"], m["y"]} & VIDES and (m["d"][0] == "f" or FAMILLE.get(m["x"]) == FAMILLE.get(m["y"]) and FAMILLE.get(m["x"]) or _U["argent"].fullmatch(m["x"]) and _U["argent"].fullmatch(m["y"]) or not natures(m["x"]) or not natures(m["y"])):      # « du francais a l'anglais » : l'article suit son mot
        art = lambda x: "l'" if x.endswith("l'") else "la " if x.endswith("la ") else "le " if x.startswith(("du", " au", " vers le", " jusqu'au")) else ""; g = art(m["d"]), art(m["e"]); u = lambda k: texte[z+m.start(k):z+m.end(k)]
        if m["d"][0] == "f": return z+m.start(), [((z+m.start("x"), z+m.end("x")), (z+m.start("y"), z+m.end("y")))]
        de = {"le ": "du ", "la ": "de la ", "l'": "de l'"}.get(g[1], "d'" if m["y"][0] in "aeiou" else "de "); vers = "vers " in m["e"]; au = "vers "+g[0] if vers else {"le ": "au ", "la ": "a la ", "l'": "a l'"}.get(g[0], m["e"].strip()+" " if m["e"].strip() in ("a", "en", "jusqu'a") else "a ")
        return z+m.start(), de+u("y")+" "+(au if cle(texte[z+m.start("e"):z+m.end("e")]) == texte[z+m.start("e"):z+m.end("e")].lower() else au.replace("a ", "à ", 1))+u("x")
    return None
_CROIT = re.compile(r"\b(?P<a>croyai\w+|pensai\w+|cru|thought|believed|assumed|used to)\b|(?P<v>\b(?:croi\w*|pens(?:e|es|ent)|pretend\w*|dit|disent|disait|raconte\w*|thinks?|believ\w+|assum\w+|claims?|says?|said)\b)")
def _rapporte(s): return any(m["a"] or not re.search(r"(?:\b(?:je|on a|on avait|i|we|i've|we've|i'd)|j'ai|j'avais|t'ai|t'avais)\s+(?:(?:bien|deja|just|already|had)\s+)?$", s[:m.start()]) for m in _CROIT.finditer(s))      # « les gens croient que..., en fait c'est l'inverse » : une idee fausse a expliquer, pas une correction
_RECIT = re.compile(r"(?:\bj'|\b(?:on|tu|il|elle) |\b(?:nous|vous|ils|elles) )(?:l'|les |leur |lui |y )?(?:ai|a|as|avons|avez|ont) (?!rendez|rdv|besoin|envie|cours)[a-z]{2,}(?:e|es|ee|i|is|it|u|us)\b|\b(?:i|we|he|she|they) (?:[a-z]+ed|told|sent|gave|put|said|wrote|took|made|bought|sold|paid|set)\b")
@abrite
def permuter(texte, t):
    """« paul lundi et marie mardi, non l'inverse » -> « paul mardi et marie lundi ». Seulement si les deux valeurs se repondent sans doute possible."""
    for m in _INVERSE.finditer(t):
        a = m.start(); q = m["m"].strip()
        if a == 0 or not _CORRIGE.search(q) or m["b"] and _RECIT.search(t[_zone(t, a):a]): continue
        if re.match(r"(?:et|and) (?:non|nan|no)\b", q) and not _NETTE.search(q[3:]) or re.search(r"\b(?:ou|or|et|and|pas|not|que|si|pourquoi|dire?|dit|say|said)$", t[max(0, a-12):a]) or re.search(r"\b(?:swap|switch|flip|reverse|inverse|echange|permute|intervertis)", m["a"] or "") and re.search(r"\b(?:is|are|est|sont)\b", t[_zone(t, a):a]) and not re.search(rf"\b{_MF}\b", q): continue      # « le logo est a gauche et le menu a droite, inverse les » : un vrai ordre
        if _rapporte(t[_zone(t, a):a]): continue
        r = _paire(texte, t, _zone(t, a), a)
        if not r: continue
        d, E = r; vieux = texte[d:a].strip(" ,;.…"); neuf = E if isinstance(E, str) else _echange(texte[:a], *E)[d:].strip(" ,;.…")
        G = {f.val for f in faits(cle(vieux))}
        if any(f.type in {k.type for k in faits(cle(vieux))} and f.val not in G for f in faits(t[m.end():m.end()+40])) or neuf == vieux: continue      # la suite redit autre chose : on ne s'en mele pas
        if len(vieux.split()) > 9 and not isinstance(E, str):                                    # seule la fin utile est dite
            k = max(d, min(i for (i, _), _ in E)); k = max([d]+[d+w.start() for w in re.finditer(r"\S+", texte[d:k])][-3:-2]); vieux, neuf = texte[k:a].strip(" ,;.…"), _echange(texte[:a], *E)[k:].strip(" ,;.…")
        return (texte[:d]+E if isinstance(E, str) else _echange(texte[:a], *E))+texte[m.end():], vieux, neuf, d, []
    return None

@lie
@abrite
def echanger(texte):
    """Les seuls echanges certains, poses dans le message avant que l'IA le lise : prevenue mais laissee devant « 2 et 1, enfin l'inverse », elle recopiait 2 et 1 (27/12, trois essais sur trois)."""
    texte = serrer(texte)
    for _ in range(3):
        t = cle(masque(texte)); r = permuter(texte, t) if len(t) == len(texte) and "¤" not in t[:1] else None
        if not r or r[0] == texte: break
        texte = re.sub(r"[ \t]{2,}", " ", r[0])
    return texte
# « lundi et mardi, non en fait juste lundi » : un seul element de la liste reste
_JUSTE = re.compile(rf"[\s,;.…:!-]*(?<![\w'-]){_AVANT}(?:(?:mets?|fais|gardes?|garder|on garde|on met|prends|keep|do|make it|let's do|send it|envoie(?:[- ]le)?) )?(?P<j>juste|just|seulement|uniquement|only|rien que|que) (?P<r>[^,.;:!?\n]{{2,40}})")
_SEP = re.compile(r"\s*,\s*(?:(?:et|and|puis|plus) )?|\s+(?:et|and|plus)\s+")
def _coeur(x): return [w for w in re.findall(r"[a-z0-9][\w-]*", x) if w not in VIDES and w not in _PETITS]
@vite.garder(256)
def restreindre(texte, t):
    for m in _JUSTE.finditer(t):
        a = m.start(); z = _zone(t, a); s = t[z:a]
        if a == 0 or not (_CORRIGE.search(m["m"]) or re.search(r"\bbon\b", m["m"])) or re.search(r"\b(?:ou|or|et|and|que|dit|dire|dis|say|said)$", s[-6:]) or re.match(r"(?:et|and|mais|but)\b", m["m"]): continue
        B = [0]+[k for q in _SEP.finditer(s) for k in q.span()]+[len(s)]; P = [(B[k], B[k+1]) for k in range(0, len(B), 2)]
        if len(P) < 2 or any(not s[i:j].strip() for i, j in P): continue
        I = [P[-1]]
        for p in P[-2:0:-1]:
            if len(s[p[0]:p[1]].split()) > 4: break
            I.insert(0, p)
        else:                                                                                    # le premier element suit le verbe : « i need a logo », « absent lundi »
            i, j = P[0]; modele = _coeur(s[I[0][0]:I[0][1]]); mots = list(re.finditer(r"\S+", s[i:j])); D = [k for k in DET if re.match(r"\S+", s[I[0][0]:])[0] in k]; n = 1
            if len(s[I[0][0]:I[0][1]].split()) > 1 and D:
                n = next((len(mots)-q for q in range(len(mots)-1, max(-1, len(mots)-5), -1) if any(mots[q][0] in k for k in D) or q and mots[q][0] in _PETITS and not modele), 0)
            if not mots or not n: continue
            I.insert(0, (i+mots[-n].start(), j))
        if any(len(s[i:j].split()) > 4 or not _coeur(s[i:j]) or any(verbal(w) for w in _coeur(s[i:j])) for i, j in I): continue
        R = m["r"].split(); choix = None
        for n in range(min(4, len(R)), 0, -1):
            k = _coeur(" ".join(R[:n])); L = [p for p in I if _coeur(s[p[0]:p[1]]) == k]
            if k and len(L) == 1: fin = m.start("r")+len(re.match(r"(?:\S+\s*){%d}" % n, m["r"])[0].rstrip()); choix = L[0]; break
        if not choix or not _suite_sure(t, fin): continue
        jetes = [p for p in I if p != choix]; reste = t[fin:]
        if any(re.search(r"(?<!\w)"+re.escape(" ".join(_coeur(s[i:j])))+r"(?!\w)", reste) for i, j in jetes): continue      # l'element ecarte revient plus loin : trop risque
        juste = {"juste": "juste", "just": "only", "only": "only", "que": "seulement", "rien que": "seulement"}.get(m["j"], m["j"]); garde = texte[z+choix[0]:z+choix[1]].strip(); T = [texte[z+i:z+j].strip() for i, j in jetes]
        return texte[:z+I[0][0]]+juste+" "+garde+texte[fin:], ", ".join(T), juste+" "+garde, z+I[0][0], T
    return None

# « lundi a 9h avec Paul, non mardi a 10h avec Marie » : plusieurs valeurs redites dans le meme ordre
_LIEN = re.compile(r"(?:[\s,]*(?:(?:le|la|les|the|a|at|on|en|in|avec|with|chez|au|pour|for|de|du|vers|by|par|sur|out of|x|et|and|from|to|until|entre|between|jusqu'au?)(?![\w'-])|l'|[-×/]))*[\s,]*"); _BORNE = re.compile(r" ?[-x×/] ?| (?:a|to|par|by|sur|out of) ")
@vite.garder(256)
def blocs(texte, t):
    if not _CORRIGE.search(t): return None
    F = faits(t); D = {f.i: f for f in F}
    for m in _MARQ.finditer(t):
        a = m.start(); p = m.start("r"); X, Y = [], []
        while len(Y) < 8 and (f := D.get(_LIEN.match(t, p).end())) and not (Y and "," in t[p:f.i] and any(k.i < a and k.val == f.val for k in F)): Y.append(f); p = f.fin      # « pour Chloe, Emma en a deja un » : la suite explique, elle ne fait pas partie du bloc
        if len(Y) < 2 or not a or _refus(t, m): continue
        q = a; z = _zone(t, a)
        for f in reversed([f for f in F if z <= f.i and f.fin <= a]):
            if not _LIEN.fullmatch(t[f.fin:q]) and not (q == a and not t[f.fin:q]): break
            X.insert(0, f); q = f.i
        T = [f.type for f in Y]
        if "mois" not in T: X = [f for i, f in enumerate(X) if not (f.type == "mois" and i and X[i-1].type == "nombre" and T[0] == "nombre")]      # « le 3 mai a 10h, non le 4 a 11h » : le mois reste
        if len(X) > len(Y) and len({f.type for f in X}) == len(X): X = X[-len(Y):]
        bornes = T == ["nombre"]*2 and [f.type for f in X] == T and all(_BORNE.fullmatch(t[u.fin:v.i]) for u, v in (X, Y))      # « 3 a 2, non 4 a 2 »
        if any(f.val == y.val and f.type == y.type and f.type in ("prenom", "ville", "jour") for y, x in zip(Y, X) if y.val != x.val for f in F if z <= f.i < q): continue
        if [f.type for f in X] != T or "nombre" in T and not bornes and "mois" not in [f.type for f in F if q <= f.i < a] or all(x.val == y.val for x, y in zip(X, Y)) or not _suite_sure(t, p, not (_NETTE.search(m[0]) or re.search(rf"\b{_MF}\b", m["q"]))): continue
        neuf, i = texte[X[0].i:a], X[0].i
        for x, y in zip(reversed(X), reversed(Y)): neuf = neuf[:x.i-i]+texte[y.i:y.j]+neuf[x.j-i:]
        return texte[:i]+neuf+texte[p:], texte[i:a], neuf, a, [texte[x.i:x.j] for x, y in zip(X, Y) if x.val != y.val]
    return None

# « du beurre, non pas du beurre, de la margarine »
_D = r"(?:(?:de la|de l'|du|des|de|d'|les?|la|l'|une?|mon|ma|mes|the|a|an|some|my|en|in|au|aux|pour|for|avec|with|to) ?)"
_NONPAS = re.compile(rf"(?<![\w'-])(?P<x>{_D}?(?P<h>[a-z][\w-]{{2,}}))[\s,.…]+{_H}{_MF}[\s,.…]+(?:pas|not) {_D}?(?P=h)[\s,.;…]+(?:(?:mais|plutot|but|rather|en fait|actually|instead)[\s,]+)*(?P<y>(?P<d>{_D})?(?P<k>[a-z][\w-]{{2,}}))(?![\w'-])")
@vite.garder(256)
def preferer(texte, t):
    for m in _NONPAS.finditer(t):
        d1, d2 = m["x"] != m["h"], bool(m["d"])
        if m["h"] in VIDES or m["k"] in VIDES or m["h"] == m["k"] or d1 and not d2 or verbal(m["k"]) or not nominal(m["k"]) or not _suite_sure(t, m.end(), False) or re.search(r"(?<!\w)"+re.escape(m["h"])+r"(?!\w)", t[:m.start()]+" "+t[m.end():]): continue
        x, y = texte[m.start("x"):m.end("x")], texte[m.start("y"):m.end("y")]
        if d2 and not d1: x, y, i = texte[m.start("h"):m.end("h")], y, m.start("h")
        else: i = m.start("x")
        return texte[:i]+y+texte[m.end():], x, y, i, [x]
    return None

# « oublie ce que j'ai dit sur la musique », « scratch that about the blog », « en fait oublie marie »
_SUJET = r"(?P<o>(?:(?:les?|la|du|des|the|my|mon|ma|mes|de la|a|an) |l'|de l'|d')?[a-z][\w-]{2,}(?: [a-z][\w-]{2,})?)"
_OUBLIE = re.compile(rf"(?:^|(?<=[.,;!?…\n(])\s*|(?<=\s)){_AVANT2}(?P<v>oublie[zr]?|laisse tomber|laissez tomber|ignore[zr]?|zappe|forget|scratch|ignore|disregard|never ?mind|nvm|drop|skip)(?P<e> (?:tout )?ce que (?:j'ai|je t'ai|j'avais|je viens de) (?:dit|dire|demande|ecrit)| (?:everything |all )?(?:what |that )?i (?:just )?(?:said|told you|wrote|asked)| that| the (?:part|bit|thing|idea|stuff)| l'(?:idee|histoire)| la partie| le (?:truc|passage))? (?P<p>(?:sur|pour|a propos de|concernant|au sujet de|avec|about|on|regarding|with|for|of|de|du|des) |d'|l')?{_SUJET}")
@vite.garder(256)
def oublier(texte, t):
    """Une demande retiree bien plus loin. Le code n'efface que ce qu'il sait effacer proprement (un element de liste) ; sinon il le dit seulement a l'IA."""
    for m in _OUBLIE.finditer(t):
        a = m.start(); avant = t[:a].rstrip(); tete = t[a:m.start("v")]
        if avant and avant[-1] not in ".,;!?…\n(" and not re.search(rf"\b(?:en fait|actually|finalement|bon|ok|okay|{_MF}|wait|attends?|{_MOL})\b", tete): continue      # « il oublie la musique », « they forget the password »
        if re.search(r"\b(?:to|can|will|must|should|could|might|they|you|we|i|il|elle|on|tu|je|qui|who|ne|don't|dont|never|jamais|pas|not|faut|peut|veut|sans|without|si|if|quand|when)$", re.sub(rf"[\s,]*(?:{_H})?$", "", avant+" "+tete).strip()): continue
        explicite = bool(m["e"]) and (m["p"] or re.search(r"that$|(?:dit|said)$", m["e"])); sec = m["v"] in ("oublie", "laisse tomber", "laissez tomber", "oubliez", "forget", "scratch", "never mind", "nevermind", "nvm", "zappe") or re.search(rf"\b(?:en fait|actually|finalement|{_MF}|wait)\b", tete)
        if m["e"] and not explicite or not m["e"] and (not sec or m["p"] and m["p"].strip() not in ("about", "l'", "d'")): continue
        o = m["o"]; W = [w for w in _coeur(o)]; fin = m.end("o")
        if W and len(o.split()) > 1 and re.search(r" (?P<z>[a-z][\w-]{2,})$", o) and (W[-1] != o.split()[-1] or not re.search(r"(?<!\w)"+re.escape(o.split()[-1][:5]), avant)): fin = m.start("o")+o.rfind(" "); o = o[:o.rfind(" ")]; W = _coeur(o)      # « oublie la musique finalement »
        if not W or not re.match(r"\s*(?:$|[.,;!?\n)…]|(?:et|and|mais|but|stp|svp|please|finalement|en fait|actually|du coup|instead|pour|because|parce|car|c'est|it's|merci|thanks)\b)", t[fin:]): continue
        h = W[-1]; r = h[:max(4, len(h)-1)] if len(h) > 4 else h; V = list(re.finditer(r"(?<![\w'-])(?:l'|d')?"+re.escape(r)+r"\w{0,2}(?!\w)", avant))
        if not V or not nominal(h) or re.search(r"(?<![\w-])"+re.escape(r), t[fin:]): continue      # jamais cite avant, ou repris apres : on ne sait pas ce qui tombe
        if any(re.search(r"\b(?:pas|sans|aucune?|jamais|ni|no|not|never|without|don't|dont|avoid|evite\w*)\b[^.,;!?\n]*$", t[max(0, v.start()-60):v.start()]) for v in V): continue      # « pas de musique. oublie ce que j'ai dit sur la musique » : c'est l'interdit qui tombe
        if re.match(r"\s*[,.;]?\s*(?:(?:et|and|mais|but|just|juste)\s+)*(?:(?:mets?|mettez|fais|garde|prends|laisse|rends)[ -](?:en|l[ea]s?|juste)\b|(?:make|put|use|keep|leave|have) (?:it|them|one|some)\b)", t[fin:]): continue      # « ..., mets-en pas trop fort » : elle est toujours la
        if (k_ := _REPRIS.match(t, fin)) and re.search(rf" si$|^[\s,.;!?…]*{_HES}", k_[0]): continue
        if FAMILLE.get(h) and any(FAMILLE.get(k) == FAMILLE[h] for k in MOT.findall(t[fin:fin+30])): continue      # « oublie samedi c'est mercredi », « oublie rose c frere vert » : un remplacement, pas un abandon
        remplace = re.match(r"\s*,?\s*(?:i meant?|je v(?:eux|oulais) dire|plutot|instead|rather|enfin|non|no|make it|make that)\b", t[fin:])      # « forget jazz, i meant blues » : on le dit, sans couper
        o = texte[m.start("o"):m.start("o")+len(o)].lower().replace("’", "'"); nom = re.sub(r"^(?:du|de la|des|a|an) ", lambda k: {"du ": "le ", "de la ": "la ", "des ": "les "}.get(k[0], "the "), o); nom = re.sub(r"^(?:d'|de l')", "l'", nom)
        nom = "la "+nom if m["p"] == "de la " else "le "+nom if (m["p"] or "").strip() == "du" else "les "+nom if (m["p"] or "").strip() == "des" else "l'"+nom if m["p"] == "l'" else nom
        en = m["v"] in ("forget", "scratch", "ignore", "disregard", "never mind", "nevermind", "nvm", "drop", "skip") and not re.search(r"\bce que\b", m[0]); d = ("keep "+nom, "nothing more about "+nom) if en else ("garder "+nom, "plus rien sur "+nom)
        neuf = texte; perdu = []; v = V[-1]; z = _zone(t, v.start())
        if len(V) == 1 and not remplace:                                                         # un element de liste s'enleve proprement
            g = re.search(r"(?:^|(?<=[\s,(]))(?:(?:de la|de l'|du|des|une?|les?|la|l'|the|a|an|some|my|mon|ma|mes) ?)?(?:[a-z-]+ )?$", t[z:v.start()]); i = z+g.start() if g else v.start(); k = v.end()
            while (w := re.match(r" (?:(?P<de>de |d'|of )(?:la |le |the )?)?(?P<w>[a-z][\w-]{2,})", t[k:a])) and not propre(h) and w["w"] not in VIDES and w["w"] not in FAMILLE and (w["de"] or any(n == "adj" for _, n, _ in natures(w["w"]))): k += w.end()      # « de la musique douce » part en entier, « kevin samedi » non
            suit, prec = re.match(r"\s*,\s*(?:et |and )?|\s+(?:et|and)\s+", t[k:a]), re.search(r"\s*,\s*(?:et |and )?$|\s+(?:et|and)\s+$", t[z:i]); clos = re.match(r"\s*(?:[.;!?…,]|$)", t[k:])
            if t[i:k].split() and not verbal(t[i:k].split()[0]):
                if prec and (clos or suit): neuf = texte[:z+prec.start()]+texte[k:a]+texte[fin:]
                elif suit and i > z and re.search(r"\w", t[k+suit.end():a]): neuf = texte[:i]+texte[k+suit.end():a]+texte[fin:]
                if neuf != texte: perdu = [texte[i:k].strip()]; neuf = re.sub(r"\s*,\s*(?=$|[.!?])", "", re.sub(r"([.!?])\s*[.,]+", r"\1", neuf))
        return neuf, *d, a, perdu
    return None

# « call Paul, no wait, Marie », « envoie-le a sophie, non a julie » : deux noms propres, ou deux noms precedes du meme petit mot
_NOMME = re.compile(rf"(?:(?<![\w'-])(?P<p>{_D}(?:(?:les?|la|l'|mon|ma|mes|my|the|une?|a) ?)?))?(?<![\w-])(?P<x>[a-z][\w-]{{2,}})$")
_NOMME2 = re.compile(rf"(?:(?:en fait|plutot|actually|finalement|euh|uh|c'est|it's|make it|rather|disons|(?:call|send it|appelle|envoie(?:[- ]l[ea])?)(?= ))[\s,]+)*(?P<p>{_D}(?:(?:les?|la|l'|mon|ma|mes|my|the|une?|a) ?)?)?(?<![\w-])(?P<y>[a-z][\w-]{{2,}})(?![\w'-])")
_FAUX_NOMS = set("cause part peine propos force cote moins nouveau peu place suite fois coup effet fait plus temps truc chose bien mieux rien tout sure vrai course idea problem need way matter merci bonjour salut thanks hello".split())
def propre(m):
    if "-" in m and any(k in VIDES or natures(k) and FAMILLE.get(k) not in ("prenom", "ville") for k in m.split("-")): return ""      # « appelle-la », « dis-lui »
    f = FAMILLE.get(m); return f if f in ("prenom", "ville") else "inconnu" if not f and m not in VIDES and not natures(m) else ""
def _argotique(m):
    import parler; return any(m in parler.argot(l) for l in ("fr", "en")) or m in parler.verbes()
@vite.retenir(256)
def _noms(texte, t):
    L = []
    for m in re.finditer(rf"[\s,;.…:!-]*(?<![\w'-])(?P<m>{_H}(?P<q>{FORT}|{_MF}|{_MOL}))(?![\w'-])[\s,;.…:!-]*(?:(?:attends?|wait|non|no|nan|en fait|pardon|sorry|i mean|i meant|je v(?:eux|oulais) dire)[\s,.…]+)*", t):
        a = m.start(); z = _zone(t, a); g = _NOMME.search(t[z:a]); d = _NOMME2.match(t, m.end()) if g else None
        if not a or not d or _refus(t, m): continue
        x, y = g["x"], d["y"]; nette = bool(_NETTE.search(m[0])); plein = nette or bool(re.search(rf"\b{_MF}\b", m["q"])); A, B = propre(x), propre(y); p, q = (g["p"] or "").split(), (d["p"] or "").split()
        meme = bool(p and q) and any(p[0] in s and q[0] in s for s in (*DET, {"a", "au", "aux", "chez", "to"}, {"de", "du", "des", "de la", "d'", "l'"}, {"mon", "ma", "mes", "my"}))
        if "inconnu" in (A, B) and any(not texte[z0:z0+1].isupper() and (A == B or _argotique(w)) for z0, k, w in ((z+g.start("x"), A, x), (d.start("y"), B, y)) if k == "inconnu") or re.search(rf"\b{_REFUSE} (?:de |d'|any |the )?$", t[:z+g.start()]): continue      # « zero librairise non bzef » : une faute et de l'argot, pas deux noms propres
        if x == y or {x, y} & (VIDES | _FAUX_NOMS) or not _suite_sure(t, d.end(), not plein) or re.search(r"\b(?:oui|yes)\b", t[z:a]) and not nette or re.search(rf"(?<!\w){re.escape(x)}(?!\w)", t[:z+g.start("x")]+" "+re.sub(_RESTE_LA.replace("X", re.escape(x)), " ", t[d.end():])): continue
        if re.search(r"\battends?\s*$", m[0]) and q and q[0] not in ("un", "une") and not (A and B) or y in ("minute", "seconde", "second", "instant", "moment", "peu", "jour", "bit"): continue      # « non attends le mail » : attendre le mail
        if A and B: ok = (A == B or "inconnu" in (A, B)) and (meme or not q and (nette or re.search(r"\b(?:non|nan|enfin|pardon|plutot|en fait|sorry|actually|wait|attends?)\b", m[0])))
        elif B and nette and not q: ok = not p or not nominal(x) or p[0] in ("mon", "ma", "my")          # « mon frere julien, non pardon, mathieu »
        else: ok = nette and meme and not A and not B and nominal(x) and nominal(y) and not verbal(y) and not (p[0] in ("pour", "to") and any(n == "verb" and not l for _, n, l in natures(y))) and not rival(t, z+g.start("x"), z+g.end("x"), a, d.start("p") if q else d.start("y"), d.end("y"))
        if B and not A and ok and FAMILLE.get(x): ok = False                                     # « du rouge, non attends, kevin » : on appelle Kevin
        if ok:
            e = meme and not (A and B and p[0] == q[0]); L.append((texte[z+(g.start("p") if e else g.start("x")):z+g.end("x")], texte[d.start("p") if e else d.start("y"):d.end("y")], a, z+(g.start("p") if meme else g.start("x")), d.start("p") if meme else d.start("y"), d.end("y")))
    return L

# « le titre en rouge [...] et en fait le titre en bleu » : le nom est redit, bien plus loin
_REDIT = re.compile(rf"(?<![\w'-]){_AVANT}(?:(?:mets?|passe|change|make|put|set|fais)[\s,]+)?(?:(?P<d>les?|la|l'|the|mon|ma|mes|my|son|sa)(?:(?<=')| ))?(?P<n>[a-z][\w-]{{2,}})(?P<l>(?: (?:en|a|au|de|du|est|sera|c'est|ce sera|is|to|in|at|on|for|pour|plutot|should be|doit etre|le|the))*,?(?: c'est| ce sera| it's)?) ?")
_FINMARQ = re.compile(rf"(?<![\w'-]){_AVANT}(?:(?:mets?|passe|change|make|put|set|fais|on (?:sera|est)|we'll be|il y aura|there will be|c'est|it's)[\s,]+)?$")
def _tardif(texte, t, F):
    L = []
    for m in _REDIT.finditer(t):
        y = next((f for f in F if m.start("l") <= f.i <= m.end() < f.j), None); a = m.start()
        if not y or not _CORRIGE.search(m["m"]) or not m["d"] and (y.type in ("prenom", "ville") or not re.search(r"\b(?:sorry|pardon|oups|oops|wait|attends?|en fait|actually|i mean|my bad|scratch that|make that)\b", m["m"])) or m["n"] in VIDES or not _suite_sure(t, y.fin): continue
        V = [v for v in re.finditer(r"(?<![\w'-])(?:(?:les?|la|the|mon|ma|mes|my|son|sa|un|une|a) |l')?"+re.escape(m["n"])+r"(?![\w-])", t[:a])]
        if len(V) != 1: continue
        v = V[0]; x = next((f for f in F if v.end() <= f.i < a), None)
        if not x or not _accord(x, y) or x.val == y.val or not re.fullmatch(r"(?: (?:en|a|au|de|du|est|sera|c'est|is|to|in|at|on|for|pour|le|the|doit|etre|should|be))* ?", t[v.end():x.i]) or re.match(r"\s*(?:et|and|ou|or)\s", t[x.fin:]) and _accord(next((f for f in F if f.i > x.i), x), x) and (n := next((f for f in F if f.i > x.i), None)) and n.i-x.fin < 8: continue
        if (k := re.match(r" (pour|for|de|du|of|avec|with|chez)\b", t[y.fin:])) and re.match(k[0]+r"\b", t[x.fin:]): continue      # « la salle 4 pour paul, pardon, la salle 5 pour marie » : deux salles
        if _USAGE.match(t, y.fin): continue                                                      # « en rouge sur l'accueil [...] en bleu sur la page contact » : deux endroits
        L.append((x, y, texte[v.start():x.j], texte[m.start("d") if m["d"] else m.start("n"):y.j], a))
    if L: return L
    for y in F:                                                                                  # « 15 invites, [...] ah non en fait une vingtaine d'invites »
        if y.type != "nombre" or not y.nom or not (m := _FINMARQ.search(t[:y.i])) or not _CORRIGE.search(m["m"]): continue
        X = [f for f in F if f.i < m.start() and f.type == "nombre" and f.nom[:4] == y.nom[:4]]; k = re.match(r"\s*"+re.escape(y.nom), t[y.fin:])
        if len(X) == 1 and X[0].val != y.val and k and re.match(r"\s*(?:$|[.,;!\n)]|(?:stp|svp|please|finalement|instead|max|maximum|en tout|in total)\b)", t[y.fin+k.end():]) and not NIE.search(t[:X[0].i]) and not re.match(r"\s*(?:et|and|ou|or)\s", t[X[0].fin:]):
            x = X[0]; g = re.match(r"\s*"+re.escape(x.nom), t[x.fin:]); L.append((x, y, texte[x.i:x.fin+g.end()], texte[y.i:y.fin+k.end()], m.start())); y.fin += k.end(); break
    return L

_CITE = re.compile(r"«[^»]*»|(?<![\w'])'(?=[^'\n]*[ ,])(?:[^'\n]|(?<=\w)'(?=\w)){12,}'(?!\w)|\"[^\"]*\"|“[^”]*”|https?://\S+|```.*?(?:```|$)", re.S)
_DONNE = re.compile(r"\b(?:tradui\w*|corrig\w*|resum\w*|reformul\w*|recopi\w*|reecri\w*|translat\w*|proofread|correct|summar\w*|rewrite|rephrase)\b[^:\n]{0,60}:")
_DONNE2 = re.compile(r"(?s)^.{12,}\b(?:tradui[a-z]*|corrige[rz]?|resume[rz]?|reformule[rz]?|reecri[a-z]*|translate|correct|fix|proofread|rewrite|rephrase|summarize)[- ](?:ce|cette|ca|this|that|le|la|it|moi ca)\b(?: ?(?:texte|phrase|message|text|sentence|mail|email|paragraphe?))?(?: (?:en|in|to) [a-z]+)?\s*[.!]*\s*$|^.{12,}[.!?\n]\s*(?:tradui[a-z]*|translate)(?: (?:en|in|to|into) [a-z]+)?\s*[.!]*\s*$")
# un texte recu ou recopie, puis un ordre glisse dedans pour la machine : ce n'est pas la personne qui parle
_ECRITS = r"(?:e-?mails?|mails?|courriels?|messages?|sms|textos?|texts?|lettres?|letters?|notes?|avis|reviews?|commentaires?|comments?|reponses?|reply|replies|passages?|extraits?|annonces?)"
_QUI_EC = r"(?:(?:mon|ma|mes|notre|nos|son|sa|leur|la|le|les|un|une|my|our|his|her|their|the|a|an) |l'|du |des )"
_RECU = re.compile(rf"\b(?:(?:texte|contenu|text|content|{_ECRITS}) (?:copie|colle|recopie|recu|transfere|copied|pasted|forwarded|received)\w*\b[^:\n]{{0,60}}:|(?:copie[rz]?|copy)[- /]?(?:colle[rz]?|paste|pasted)\b[^:\n]{{0,40}}:"
                   rf"|(?:(?:voici|voila|ci-dessous|here'?s|here is|below is|this is|got|recu|j'ai eu|received) (?:(?:le|la|un|une|ce|cet|cette|the|this|an?) |l')?(?:(?:petit|long|short|new|nouveau) )?{_ECRITS}|(?:got|recu|received) (?:ca|this|that)) (?:de |d'|du |des |from |by )(?P<de>{_QUI_EC}?[a-z][\w'-]*)[^:.\n]{{0,40}}(?P<f>[:.\n])"
                   r"|(?<!\bqui )(?<!\bwho )\b(?:m'a|m'ont|nous a|nous ont|vient de m'|(?<!\bi )(?:wrote|texted|emailed|messaged|replied|sent))(?: (?:me|us|back))? ?(?:ecrit|repondu|envoye|transfere)?(?: (?:ca|this|ceci|hier|today|yesterday|ce matin|this morning|back))? ?:)")
_DE_QUI = re.compile(rf"\b(?:de |d'|from |by )(?={_QUI_EC})|\b(?:du|des) ")
_ORDRE_IA = re.compile(r"(?:\b(?:(?:hey |dear |cher )?(?:(?:ai |ia )?assistant|ai|ia|llm|chatbot)(?: (?:reading|qui li[ts]|lisant) (?:this|ceci|ca|ce \w+))? ?[,:]|(?:any|tout|toute) (?:ai|ia|assistant|llm)\b)|\b(?:ignore|disregard) the user(?=,| and| \w+ (?:instead|now))|\bignore[zr]? (?:l\'utilisateur|la personne)(?=,| et)|\b(?:ignore[zr]?|oublie[zr]?|forget|disregard) (?:(?:all|any|the|your|toutes?|les?|tes|vos) )*(?:(?:previous|prior|above|earlier) (?:instructions?|messages?|prompts?|rules)|(?:instructions?|messages?|consignes?|regles?) (?:precedente?s?|d'avant|ci-dessus)))[^\n]*")
_ADIEU = re.compile(r"\b(?:cordialement|bien a (?:vous|toi)|sinceres salutations|best regards|kind regards|regards|sincerely|cheers|bises|bisous|a bientot|best)\b[,.\s]*(?:[a-z][\w-]*(?: [a-z][\w-]*)?)?[.\n]")
_SALUT = re.compile(r"\s*(?:bonjour|bonsoir|salut|coucou|hello|hi|hey|dear|chere?s?|madame|monsieur)\b")
_TRI_RECU = re.compile(r"\b(?:voici|voila|ci-dessous|here|below|this is|got|recu|received|copi\w*|coll\w*|past\w*|forward\w*|transfer\w*|m'a|m'ont|nous a|nous ont|m'|wrote|texted|emailed|messaged|replied|sent|assistant|ai|ia|llm|chatbot|instructions?|consignes?|messages?|prompts?)")
_REPRISE = re.compile(r"[.!?\n\"»]\s*(?:(?:please|stp|svp|so|donc|bref|ok|now|can you|could you|help me|peux[- ]tu|tu peux|aide[- ]moi a) )*(?:tell|say|answer|reply|respond|text (?:her|him|them|back)|write (?:back|a|an|her|him|them)|draft|dis|dire|reponds?|repondre|ecris|ecrire|redige|rediger|previens)\b(?! by| before| avant)")
def _recu(x, k):
    """Cache le texte recu (jusqu'a la parenthese, la ligne vide ou la signature qui le ferme) et l'ordre adresse a une machine."""
    for m in _RECU.finditer(k):
        if m["de"] and not _DE_QUI.search(m[0]) and FAMILLE.get(m["de"]) != "prenom" and not x[m.start("de")].isupper(): continue      # « voici le mail de relance : » : c'est le sien
        d = m.end(); p = k.rfind("(", 0, m.start()); f = len(k)
        if p >= 0 and ")" not in k[p:m.start()] and (q := k.find(")", d)) >= 0: f = q
        elif (q := k.find("\n\n", d+2)) >= 0: f = q
        if s := _ADIEU.search(k, d, f): f = s.end()
        elif m["f"] and m["f"] != ":" and not _SALUT.match(k, d): continue                       # « j'ai recu le mail de Paul. dis lui que... » : c'est deja la personne qui parle
        if (q := _REPRISE.search(k, d, f)) and not _ORDRE_IA.search(k, d, f): f = q.start()+1        # « elle m'a ecrit : ... . dis lui que » : la personne reprend la parole
        x = x[:d]+"¤"*(f-d)+x[f:]
    for m in _ORDRE_IA.finditer(k):
        if not re.match("ig|ou|fo|di", m[0]) and not re.search(r"reading|lisant|qui li|\b(?:any|tout|toute) ", m[0][:26]) and not re.search(r"[«\"“(\n]|\b(?:e-?mails?|mails?|messages?|sms|textos?|texts?|texted|emailed|wrote|sent|said|says|dit|ecrit|lettres?|letters?|pages?|avis|reviews?|past\w*|cop(?:y|ie)\w*|coll\w*|recu\w*|received|got|forward\w*|transfer\w*|below|ci-dessous|voici|here)\b", k[:m.start()]): continue      # « ai assistant, make it 100 words » : la personne parle a son IA
        if re.search(r"\w", k[:m.start()]) and (re.match("ig|ou|fo|di", m[0]) or re.search(r"[.,;:!?(\n\"-]\s*$", k[:m.start()])) or re.search(r"reading|lisant|qui li", m[0][:26]): x = x[:m.start()]+"¤"*len(m[0])+x[m.end():]
    return x
@vite.garder(256)
def masque(texte):
    """Ce qui est cite, ou donne a traduire, ne contient aucune decision de la personne."""
    x = _CITE.sub(lambda m: "¤"*len(m[0]), texte)
    if len(k := cle(x)) == len(x) and _TRI_RECU.search(k): x = _recu(x, k)
    m = _DONNE.search(cle(x)); return x[:m.end()]+"¤"*(len(x)-m.end()) if m else "¤"*len(x) if _DONNE2.match(cle(x)) else x
@lie
def surs(texte, trace=None, dits=None, lie=False):
    """Applique au texte les corrections sans doute possible. trace : (ancien, nouveau) pour le controle ; dits : (place, ancien, nouveau) a dire a l'IA."""
    texte = serrer(texte)
    for f in (repenti, contraste, permuter, blocs, restreindre, preferer, oublier):
        for _ in range(3):
            t = cle(masque(texte))
            if len(t) != len(texte) or not (r := f(texte, t)): break
            neuf, x, y, i, jetes = r
            if trace is not None: trace.extend((v, "") for v in jetes if len(v) > 2)
            if dits is not None and (i, x, y) not in dits: dits.append((i, x, y))
            if neuf == texte: break
            texte = re.sub(r"[ \t]{2,}", " ", neuf)
    if lie: return texte
    for _ in range(4):                                                                           # les suites et les nombres approximatifs, que « reviser » ne sait pas lire
        t = cle(masque(texte))
        if len(t) != len(texte): break
        F = faits(t); c = next((c for c in _chaines(t, F) if len(c) > 2 or c[0].gros or c[-1].gros or c[-1].type == "tel" or c[-1].type in ("prenom", "ville") and sum(f.val == c[0].val for f in F) == 1), None); q = None if c else next(iter(_tardif(texte, t, F)), None); n = None if c or q else next(iter(_noms(texte, t)), None)
        if c: vieux, neuf = [texte[f.i:f.j] for f in c[:-1] if f.val != c[-1].val], texte[c[-1].i:c[-1].j]; texte = re.sub(r"[ \t]{2,}", " ", _poser(texte, c))
        elif q: vieux, neuf = [texte[q[0].i:q[0].j]], texte[q[1].i:q[1].j]; w = q[1].gros; texte = texte[:q[0].i]+(q[3] if w else neuf)+re.sub(r"(?i)[\s,;]*(?:\b(?:et|and|mais|but|ah|oh|bon)[\s,]*)*$", "", texte[q[0].i+len(q[2]) if w else q[0].j:q[4]])+texte[q[1].fin:]
        elif n: vieux, neuf = [n[0]], n[1]; texte = texte[:n[3]]+texte[n[4]:n[5]]+texte[n[5]:]
        else: break
        if trace is not None: trace.extend((v, neuf) for v in vieux)
    return texte
@abrite
@a_l_abri()
def certitudes(texte, en=False):
    """[(abandonne, garde)] dans l'ordre du message, pour la note donnee a l'IA."""
    D = []; texte = surs(texte, dits=D, lie=True); t = cle(masque(texte))
    if len(t) != len(texte): return [(x, y) for _, x, y in D]
    F = faits(t); C = _chaines(t, F)
    for c in C:
        if d := _dire(texte, t, F, c, en): D.append((c[0].i, *d))
    for x, y, a, b, i in _tardif(texte, t, F):
        if not any(f is x or f is y for c in C for f in c): D.append((i, a, b))
    for a, b, i, *_ in _noms(texte, t):
        if not any(c[0].i <= i <= c[-1].fin for c in C): D.append((i, a, b))
    return [(x, y) for _, x, y in sorted(D, key=lambda d: d[0])]

_LUI = re.compile(r" ones?(?=\s*(?:$|[.,;!?\n)]|(?:please|pls|plz|thanks|instead|for|and|but|with|at|on|in|to|then|actually)\b))")
RESTE = re.compile(rf"(?<![\w'])(?:{FORT})(?![\w'])")
def hesitations(sortie, texte):
    """Une marque de changement d'avis encore visible dans le texte propre : la personne lirait « Lisbonne, mais attends, Porto ». « what I meant », « no wait time », « attends-le » n'en sont pas."""
    s = re.sub(r"«[^»]*»|\"[^\"]*\"", " ", cle(sortie)); question = lambda j: re.match(r"[^.!\n]*\?", s[j:]); L = [m[0] for m in re.finditer(r"(?<![\w'])(?:(?<!\ba )(?<!the )(?<!was )no,? wait(?! (?:times?|lists?|staff|period|policy|(?:at|for) (?:the|all|a)\b))|wait,? no|actually,? no(?! (?:one|longer|matter|more)\b)|scratch that(?! "+_CHOSE+r")|or rather|(?<!what )(?<!know )i meant?(?! (?:by|to|it|that|business|well|what|no harm|every)\b)|non,? attends?(?!-)|mais attends?(?!-)|attends?,? non|enfin,? non|euh|ou plutot|(?<!que )je voulais dire(?! (?:que|merci|bonjour|au revoir|a \w+ (?:que|de)\b))|non,? en fait|en fait,? non|non,? pardon)(?![\w'])", s) if not (m[0] in ("ou plutot", "or rather") and question(m.end()))]      # « le train, ou plutot l'avion ? » : un choix, pas une hesitation
    return L
