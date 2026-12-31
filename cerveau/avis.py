"""Les changements d'avis et les contradictions d'un message, francais ou anglais. Aucun dictionnaire, aucune IA : quelques millisecondes.

decisions(msg, lang) -> liste de {'ancien','nouveau','nature','sur','debut','fin','indice', + 'ou_ancien','ou_nouveau','objet'}
  ancien   ce qui ne vaut plus, recopie du message ; nouveau : ce qui le remplace, '' si c'est juste abandonne
  nature   jour, date, mois, annee, heure, moment, freq, argent, duree, poids..., quantite, nombre, couleur, lieu..., nom, groupe, mot,
           demande (une demande entiere tombe), reprise (« laisse tomber le bleu, ou plutot si garde-le » : ancien = l'annulation, elle ne vaut plus),
           maintien (« il trouve que 40 c'est trop mais je maintiens » : ancien = l'avis de l'autre, nouveau = la valeur gardee)
  sur      False au moindre doute : a montrer a l'IA, jamais a appliquer par le code
  debut/fin  le passage entier ; ou_ancien/ou_nouveau : la place exacte de chaque valeur, None si elle n'est pas ecrite telle quelle ; indice : le mot qui le revele

remettre(msg, texte, lang) -> (texte, corrections) : l'IA a garde la vieille valeur, on remet la nouvelle quand c'est sans risque.

Trois etages. 1) scanner : le message devient une suite de pieces (valeur typee, marqueur, mot, ponctuation). 2) chaque groupe de marqueurs est lu
comme une charniere : ce qui suit dit de quelle tournure il s'agit, ce qui precede est cherche par nature, objet, unite, preposition et distance.
3) menage : les corrections en chaine menent toutes a la valeur finale, une valeur reprise n'est plus abandonnee."""
import re, math, unicodedata
from functools import lru_cache

class _Sans(dict):
    def __missing__(s, c):
        d = unicodedata.normalize("NFD", chr(c).lower()); s[c] = r = d[0] if d else chr(c); return r
_T = _Sans({ord("’"): "'", ord("‘"): "'", ord("œ"): "o", ord("Œ"): "o", ord("æ"): "a", 0xa0: " ", 0x202f: " "})
def cle(x): return x.translate(_T)                                                            # sans accents, meme longueur que le texte
S = lambda x: frozenset(x.split())

# ---------- les nombres en lettres ----------
_FR = {w: i for i, w in enumerate("zero un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize".split())} | {"vingt": 20, "vingts": 20, "trente": 30, "quarante": 40, "cinquante": 50, "soixante": 60, "septante": 70, "huitante": 80, "octante": 80, "nonante": 90, "cent": 100, "cents": 100, "mille": 1000}
_EN = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())} | {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000}
_NW = _EN | _FR
_W = "|".join(sorted((w for w in _NW), key=len, reverse=True))
LETTRES = re.compile(rf"(?:{_W})(?:(?:[ -]| et (?=un\b|une\b|onze\b)| and )(?:{_W}))*(?![\w'-])")
def en_nombre(x):
    """« trois cent cinquante » -> 350 ; None si ce n'est pas UN nombre (« deux trois trucs »)."""
    tot = cur = 0; der = None
    for w in re.split(r"[ -]", x):
        if w in ("et", "and"): continue
        v = _NW[w]
        if v == 1000: tot += (cur or 1)*1000; cur = 0
        elif v == 100: cur = (cur or 1)*100 if cur < 10 or der is None else cur+100
        elif v == 20 and der == 4: cur = cur-4+80
        elif der is None or der >= 100 and v < 100 or der in (20, 30, 40, 50, 60) and v < 20 or cur % 100 == 80 and v < 20: cur += v
        else: return None
        der = v
    return tot+cur

# ---------- les unites ----------
_UN = {"argent": "€ $ £ euro euros eur balles francs franc chf dollar dollars buck bucks usd quid pounds pound gbp centimes", "duree": "min mins minute minutes sec secs seconde secondes second seconds jour jours day days semaine semaines week weeks mois month months an ans annee annees year years heure heures hour hours hrs hr nuit nuits night nights ms trimestres quarters",
"part": "% percent pourcent pourcents", "longueur": "km kms kilometres kilometre metre metres m cm mm mile miles feet foot ft inch inches pouces px pixels pixel m2", "poids": "kg kgs kilo kilos g gr gram grams gramme grammes ounce ounces lbs lb oz tonnes tonne", "donnees": "go gb mo mb ko kb to tb gigas giga megas", "vitesse": "bpm fps km/h kmh mph",
"volume": "l cl ml litre litres liter liters", "degre": "° degres degre degrees", "niveau": "lufs db hz khz dpi"}
UNITES = {u: k for k, v in _UN.items() for u in v.split()}
_NORM = {"mins": "min", "minute": "min", "minutes": "min", "secs": "sec", "seconde": "sec", "secondes": "sec", "second": "sec", "seconds": "sec", "jour": "jour", "jours": "jour", "day": "jour", "days": "jour", "semaine": "sem", "semaines": "sem", "week": "sem", "weeks": "sem", "heure": "h", "heures": "h", "hour": "h", "hours": "h", "hrs": "h", "hr": "h", "euro": "€", "euros": "€", "eur": "€", "balles": "€", "kilo": "kg", "kilos": "kg", "kgs": "kg", "month": "mois", "months": "mois", "an": "an", "ans": "an", "year": "an", "years": "an"}
UNITE = re.compile(r" ?(?:"+"|".join(sorted((re.escape(u) for u in UNITES), key=len, reverse=True))+r")(?![\w'])")

# ---------- les familles de mots qui se remplacent entre eux ----------
FAMILLES = {k: S(v) for k, v in {
"jour": "lundi mardi mercredi jeudi vendredi samedi dimanche lundis mardis mercredis jeudis vendredis samedis dimanches monday tuesday wednesday thursday friday saturday sunday mondays tuesdays wednesdays thursdays fridays saturdays sundays demain aujourd'hui tomorrow today tonight weekend week-end weekends",
"mois": "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre january february april june july august september october november december",
"moment": "matin aprem apres-midi soir morning afternoon evening",
"saison": "printemps automne hiver spring summer autumn winter",
"freq": "weekly monthly daily yearly biweekly hebdomadaire mensuel mensuelle quotidien quotidienne",
"couleur": "rouge rouges bleu bleue bleus bleues vert verte verts vertes jaune jaunes noir noire noirs noires blanc blanche blancs blanches rose roses violet violette gris grise marron beige turquoise dore doree argente bordeaux kaki orange red blue green yellow black white pink purple grey gray brown gold silver teal navy cyan magenta",
"place": "gauche droite haut bas milieu centre left right top bottom middle center",
"taille": "petit petite grand grande gros grosse moyen moyenne enorme mini small big large medium huge tiny",
"langue": "francais anglais french english espagnol spanish allemand german italien italian",
"outil": "python javascript typescript java php ruby rust lua c++ c# swift kotlin react vue svelte angular unity unreal godot roblox blender photoshop figma canva excel word notion wordpress shopify discord insta instagram tiktok youtube facebook linkedin twitter snapchat whatsapp twitch capcut iphone android windows mac linux telephone tablette ordi phone tablet laptop email mail sms pdf png jpg jpeg svg csv json mp4 mp3 gif chrome firefox safari",
"proche": "pere mere papa maman frere soeur oncle tante cousin cousine mamie papi copain copine mari femme patron boss chef collegue voisin voisine prof dad mom mum father mother brother sister uncle aunt grandma grandpa boyfriend girlfriend husband wife coworker neighbor neighbour teacher roommate landlord proprio",
"style": "aquarelle manga anime cartoon gouache watercolor vintage minimaliste minimalist gothique gothic futuriste futuristic cyberpunk medieval western realiste realistic pastel",
"ton": "formel informel formal informal casual serieux serious drole funny tutoiement vouvoiement",
"plat": "pizza pates pasta burger burgers sushi sushis tacos lasagnes lasagna risotto soupe soup couscous raclette fondue curry poulet chicken poisson fish boeuf beef",
"forme": "rond ronde ronds rondes carre carree carres carrees rectangulaire rectangulaires ovale ovales triangulaire triangulaires square oval rectangular triangular",
"nombre_de": "simple double triple"}.items()}
FAM = {m: k for k, v in FAMILLES.items() for m in v}
_NOMCOULEUR = re.compile(r"\b(?:carte|cartes|vin|feu|feux|tableau|liste|marche|nuit|livre|chambre|bac|mariage|wine|board|black|list|paper|carton) $")      # carte grise, vin rouge : pas une couleur choisie
REL = re.compile(r"(?:apres[- ]demain|ce soir|ce week-?end|(?:la )?semaine prochaine|le mois prochain|next (?:week|month|year|(?:mon|tues|wednes|thurs|fri|satur|sun)day)|this (?:weekend|evening|morning))\b")
FREQ = re.compile(rf"(?:tou(?:te)?s les (?:(?:\d+|{_W}) )?(?:jours?|semaines?|mois|ans|heures?|minutes?)|every (?:(?:\d+|{_W}|other) )?(?:days?|weeks?|months?|years?|hours?|minutes?)|(?:once|twice|une fois|deux fois) (?:a|par) (?:day|week|month|year|jour|semaine|mois|an))\b")
HEURE = re.compile(r"(?:\d{1,2} ?h(?: ?[0-5]\d)?(?![\w])|\d{1,2}:[0-5]\d(?: ?[ap]\.?m\b)?|\d{1,2} ?[ap]\.?m\b|(?:midi|minuit|noon|midnight)(?! et demi)\b|\d{1,2} o'?clock\b)")
HEURES = re.compile(r" ?heures?(?: (?:\d\d|et demie?|et quart|pile))?(?![\w'])")
CHIFFRES = re.compile(r"[$€£]?-?(?:\d{1,3}(?:[ ]\d{3})+(?![\d.,])|\d+(?:[.,]\d+)?)(?:k(?!\w))?")
MOIS = "|".join(FAMILLES["mois"]|{"may", "march"})

# ---------- les petits mots ----------
INDEF_FR = S("un une des"); INDEF_EN = S("a an some"); INDEF = INDEF_FR|INDEF_EN; DEF = S("le la les l' the"); DEMO = S("ce cet cette ces this these"); POSS = S("mon ma mes my ton ta tes your son sa ses his her notre nos our votre vos leur leurs their")
POLI = S("merci thanks thx please stp svp lol mdr haha frero bro mec man dude hein voila")
PREP = S("a au aux en dans sur sous chez avec pour par vers de du d' in on at with for to by from into onto under near within devant derriere entre behind between sans without contre")
DETS = INDEF|DEF|DEMO|POSS|S("du d' de au aux"); CONJ = S("et and mais but puis then donc so alors ou or car because parce que qui que that which who si if quand when comme as")
SUJETS = S("je j' tu il elle on nous vous ils elles i you he she we they it c' ca")
LIENS = DETS|PREP|SUJETS|S("jusqu' jusqu'a since depuis celui celle ceux until till after before avant apres min max est es sont is are it's its c'est ca sera serait ferait fait fais faire faut faudrait mets met mettez mettre mettons prends prend dit dis disons dire part partir partons vais va vas allez peux peut pourrais monte monter vise viser veux voudrais prefere aimerais i'd i'm i'll we'll we're let's lets do go say make me that them can could should stretch up want need be will would gonna just juste seulement only maybe peut etre environ around about total bien garde keep put set change passe parle parlait plutot rather like un exactly exactement please stp prenons compte comptez fr tbh honestly vas vas-y mets-en fais-en met-en jen oui yes yeah it'll there's on's s'est disait")
BE = S("sont are were etaient ont have had is est of d'entre")
FINS = S(", . ! ? ; : … \n ( ) -")

# ---------- les marqueurs ----------
_M = [("str", "(?:change|modifie) (?:that|this|ca)(?= *[,:.])|(?:je |j'|j)?(?:rigole|deconne|plaisante)|just kidding|jk|scratch that|strike that|make that|let me rephrase|je (?:me )?corrige|correction|je me (?:suis )?trompe|je me plante|my bad|my mistake|je (?:veux|voulais) dire|i mean(?:t)?|erreur|autant pour moi|au temps pour moi|on second thoughts?|(?:i )?changed my mind|j'ai change d'avis|change of plans?|changement de programme|reflexion faite"),
("pdn", "pardon|sorry|oups|oops|whoops|mince|zut"),
("alt", "ou plutot|or rather|or better|ou mieux|enfin(?! bref)|finalement|finalment|finalemnt|au final|plutot(?! que)|plutto|pluto(?! que)|rather(?! than)|instead(?! of)"),
("ret", "en fait|en faite|enfet|en fet|en vrai|actu?all?y|actuly|acutally|actualy|a la reflexion|tout compte fait|tout bien reflechi|come to think of it"),
("att", "attends?|attendez|wait|hold on|hang on|nan mais|mais non"),
("non", "nn|non|nan|no|nope|nah|naan|(?<!at )(?<!by )(?<!to )(?<!before )(?<!around )(?<!until )(?<!till )(?<!after )(?<!day )(?<!morrow )noon"),
("hes", "euh+|heu+|uh+m?|um+|hum+|hm+|mmh*|ah+|oh+|bah|ben|bon|allez|well|bref|ouais|ok|okay|lol|mdr|haha|putain|merde|damn|shit|fuck|ooh+|aie|argh|genre")]
_MR = [(k, re.compile("(?:"+v+r")(?![\w'-]|\.\w)")) for k, v in _M]
_MR.insert(0, ("str", re.compile(r"(?:j'ai dit une betise|n'importe quoi|i was wrong|i misspoke|je dis n'importe quoi)(?!\w)")))
_PREM = {w[0] for _, v in _M for w in re.split(r"\|", v.replace("(?:", "").replace("(", ""))} | set("jionrd")
FORCE = {"str": 3, "non": 2, "alt": 1.5, "pdn": 1.5, "ret": 1, "att": 1, "hes": .1}
RECAP = re.compile(r"(?:(?:yeah |yes |ouais |oui |bon |ok )?(?:go (?:with|for)|go|let's go (?:with|for)|va pour|on prend|je prends)|bref|en (?:bref|resume|gros)|pour (?:resumer|recapituler|finir)|(?:petit )?recap(?:itulons)?|donc(?: on (?:dit|garde|part sur|reste sur))?|in short|to sum up|so(?: to be clear| basically| final(?:ly)?)?|final(?: answer| version)?|to recap|au final|on (?:dit|garde|reste sur))(?!\w)")
APRES_NON = S("merci thanks thank plus seulement stop negociable negociables fumeur fumeurs compris comprise inclus incluse lu lus idea problem need one way more less matter longer doubt rush worries offense pressure clue je-sais big such other sense reason point conforme obligatoire obligatoirement gluten officiel officielle prevu later")
AVANT_NON = S("dit dis dire disent disait repondu repond repondre say says said saying tell answered replied ou or que un d'un le ce means veut if that's")
_PATIENTE = re.compile(r" (?:(?:encore|juste|just|another|about|environ|for) )?(?:(?:[\d.,]+|"+_W+r"|une?|an?) ?(?:min|sec|ms\b|heure|hour|jour|day|sem|week|mois|month|ans?\b|year|nuit|night|s\b)[a-z]*(?!,? (?:pardon|sorry|en fait|actually|finalement|plutot|instead|rather|je v\w+ dire|i mean))|(?:\d[\dh:]*(?: ?[ap]m)?|"+"|".join(FAMILLES["jour"])+r"),? (?:puis|then|et|and|avant|before)\b)")
def _marqueur(t, p, P):
    """Le marqueur qui commence en p, ou None quand le mot est employe normalement (« non fumeur », « il a dit non », « plutot calme », « I actually like »)."""
    for k, r in _MR:
        m = r.match(t, p)
        if not m: continue
        w = m[0]; av = P[-1] if P else None; mot = av.x if av and av.k == "W" else ""; ap = re.match(r"[ ]*([\w'-]+|[^\w\s]|\n)?", t[m.end():])[1] or ""
        if k == "non" and mot in ("ou", "or") and re.match(r" *, *(?:pas|aucune?|no|sans|laisse|finalement|actually|en fait)\b", t[m.end():]): return k, m.end()
        if k == "non" and w in ("no", "nah", "nope") and av and av.k in "WV" and len(av.x) > 3 and av.x not in VIDES and re.match(r" [a-z]{3,} "+re.escape(av.x)+r"\b", t[m.end():]): return k, m.end()      # « banana bread no zucchini bread »
        if k == "non":
            if ap in APRES_NON and not (ap in ("merci", "thanks", "thank") and av and av.k == "M" and av.nat != "hes") or ap == "?" or mot in AVANT_NON or av and av.k == "M" and av.x in ("oui", "yes"): return None
            if w == "no" and ap and ap[0].isalpha() and not (ap in LIENS and (ap != "a" or av and av.k in "PM") or ap in FAM and any(x.nat == FAM[ap] for x in P[-4:]) or ap in _NW or av and av.k == "M" and ap in POLI|CONJ|{"thank"} or ap in ETIQ and re.match(r" *[a-z]+ \d", t[m.end():]) or ap in ("not", "wait", "actually", "no", "nah", "sorry", "scratch", "skip", "drop", "forget", "keep", "leave", "cancel", "open", "focus", "still", "don't", "do") or any(x.x == ap and x.k == "W" and len(ap) > 3 for x in P[-9:]) and re.match(r" *[\w'-]+ (?:at|in|on|to|with|from|for|by|the|a|my|it|is|are|was)\b", t[m.end():]) or av and av.k in "PM" and _VERBE(ap)): return None      # « no music » nie, ne corrige pas
        if k == "non" and mot in ("et", "and") and ap not in ("", ",", ".") and not re.match(r"(?:non|non,|attends|pardon|en fait|finalement)\b", ap): return None      # « jeudi et non mardi » : un « pas »
        if k == "att" and not (av and av.k == "M" and FORCE[av.nat] >= 1) and _PATIENTE.match(t, m.end()): return None      # « wait 5 minutes », « lundi, attends mercredi et relance » : une etape
        colle = av and (av.k == "M" and FORCE[av.nat] >= 1)                                   # derriere un autre marqueur, le doute n'est plus permis
        if k == "att" and not colle and (mot in SUJETS|S("to can't cant couldn't not n' s' me ne vous nous must should please and et long") or ap in S("for until till que jusqu' jusqu'a the my a la le pour list room time longtemps")): return None
        if k in ("ret", "alt") and not w.startswith(("ou ", "or ")):
            if mot and (ap == "" or not ap[0].isalpha() or ap in POLI or ap in ("et", "and")) and any(x.k == "V" for x in P[-4:-1]): return k, m.end()      # « 44 plantes, 40 plantes plutot »
            if mot and ap and re.search(r"(?:don'?t|do not|pas) "+re.escape(ap)+r"\b|\b"+re.escape(ap)+" pas ", t[max(0, p-70):p]) and _VERBE(ap): return k, m.end()      # « don't add nuts actually add nuts »
            if mot and mot not in ("mais", "but", "et", "and", "alors", "so", "donc") and w not in ("enfin", "finalement"): return None      # « I actually like », « un ton plutot calme »
            if w in ("enfin", "finalement", "au final") and mot in ("et", "and"): return None                              # « et enfin mercredi » : une liste
        if k == "pdn" and not (av and av.k == "M" and FORCE[av.nat] >= 1) and (mot in S("mille demande demander je am i'm say dis dire so de te un") or ap in S("for pour de about if si") and not (ap != "about" and re.match(r" *(?:for|pour|de) \d", t[m.end():]) and av and av.k == "P")): return None
        if k == "hes" and w in ("bon", "well", "ok", "okay", "genre", "allez") and (mot and mot not in ("ah", "mais", "et", "but", "non") or w in ("bon", "genre", "allez") and ap in S("marche anniversaire a aux chez voir appetit courage niveau de d'") ): return None
        return k, m.end()
    return None

# ---------- les verbes qu'il faut reconnaitre ----------
ORDRES = S("ajoute ajoutez mets mettez met fais faites ecris ecrivez cree creez genere donne donnez trouve prepare redige traduis corrige corrigez change changez refais remplace envoie dis explique montre liste resume construis code dessine imagine propose calcule verifie organise planifie reserve commande invite appelle garde laisse utilise prends rajoute inclus termine commence ouvre ferme augmente baisse reduis add make write create build give find draft translate fix send tell explain show list draw design plan book order invite call keep leave use include put start open close increase reduce lower raise turn end finish set move rename generate compose post schedule print buy achete imprime dessinez parle")
JETTE = re.compile(r"(?:laisse(?:z|s)? (?:tomber|beton)|(?:on )?oublie[sz]?|on laisse tomber|zappe[z]?|abandonne[z]?|forget(?: about)?|scratch|skip|ditch|never ?mind|nvm|lose|leave out|don't bother with|scrap|(?:c'est|plus|pas) (?:plus )?(?:la peine|besoin) de|no need for|don't need|i don't need|(?:i )?don't want|(?:je )?(?:ne )?veux (?:plus|pas) de)(?![\w-])")
RETIRE = re.compile(r"(?:annule[z]?|enleve[z]?|retire[z]?|vire[z]?|supprime[z]?|eteins|cache[z]?|cancel|cut|get rid of|turn off|hide|remove|drop|delete|take out|coupe[z]?)(?![\w-])")
GARDE = re.compile(r"(?:garde[sz]?|laisse[sz]?(?! tomber)|remets?|remettez|conserve[z]?|keep|leave|put|mets|on (?:le |la |les )?garde|let's keep|je (?:le |la |les )?garde)(?![\w])")
PRON = S("le la les it them that this ca y en him her tout all")
MAUVAIS = re.compile(r"(?:(?:c'est|ce sera|it's|its|s(?= too| closed| fully| sold)|that's|thats|this is|is|are|was|il est|elle est|on est|i'm|je suis|ca fait|ca va etre|ca) (?:way |un peu |beaucoup |bien |far |a bit |deja |already |closed |toujours )?(?:trop|pas (?:assez|possible|bon|ouvert|dispo\w*|libre)|ferie|ferme|complet|pris|occupe|mort|impossible|nul|moche|too|not|closed|booked|taken|full|a holiday|off|busy|bad|wrong|sold out|ugly|short|tight|juste|cher|chaud|naze)|(?:je|on|il|elle|i|we|he|she|they|ils) (?:ne |n')?(?:peu[xt]|sui[st]|est|can't|cannot|travaille|bosse|work|serai|ferme|pourrai|won't)(?: (?:pas|plus))?|(?:ca|it) (?:marche|passe|colle|va|doesn't|won't) ?(?:pas|plus|work|fit)?|(?:y'?a|il y a) (?:deja|pas|personne|greve)|trop |too |pas possible|doesn't work|won't work|ferme|closed)")
DESSERT = re.compile(r"(?:c'est (?:un )?|it's (?:a )?|that's (?:a )?|is a |j'ai |je suis |il y a |y'?a |i have |i've |i'm |there's |on a |we have )[^.!?\n]{2,45}?\b(?:donc|alors|so|du coup)\b")      # « le 14 c'est un dimanche donc le lundi 15 »
def _VERBE(w): return w in ORDRES or w in S("change let's skip cancel remove") or bool(re.match(r"(?:re)?(?:do|make|use|put|go)$", w))

_JOURS = {"mon": "monday", "tue": "tuesday", "tues": "tuesday", "wed": "wednesday", "weds": "wednesday", "thu": "thursday", "thur": "thursday", "thurs": "thursday", "fri": "friday", "sat": "saturday", "sun": "sunday"}
_TAILLES = S("xs s m l xl xxl")
class Piece:
    __slots__ = ("k", "s", "e", "x", "nat", "u", "val", "obj", "pre", "fin", "i", "q")
    def __init__(p, k, s, e, x, nat="", u="", val=None): p.k, p.s, p.e, p.x, p.nat, p.u, p.val, p.obj, p.pre, p.fin, p.i, p.q = k, s, e, x, nat, u, val, frozenset(), "", e, 0, ""
    def copie(p):
        n = Piece.__new__(Piece); n.k, n.s, n.e, n.x, n.nat, n.u, n.val, n.obj, n.pre, n.fin, n.i, n.q = p.k, p.s, p.e, p.x, p.nat, p.u, p.val, p.obj, p.pre, p.fin, p.i, p.q; return n
@lru_cache(8192)
def lemme(w): return re.sub(r"(?<=\w{3})ing$|(?<=\w{3})(?:s|x)$", "", w)
ETIQ = S("level niveau page chapitre chapter etape step version salle room season saison episode table chambre question exercice exo ligne line numero no. partie part tome volume wave vague manche round slide phase acte act quai gate bus ligne taille size pointure etage floor")      # « niveau 2 » : un numero, pas une quantite
VIDES = DETS|PREP|CONJ|SUJETS|LIENS|S("pas not no non ne n' plus moins more less than max maxi maximum min minimum environ fois times grand petit small big de par per each chacun chaque pile dernier finally merci please stp svp alors aussi too also tout toute tous all chaque pendant during ici la-bas here there still encore toujours very tres trop well now maintenant sinon else gens truc trucs premiers premieres derniers prochains first last next autres other d'autres yen ya yena y'a y'en thanks thx frero bro mec man dude hein voila was were be been every each always depuis since ago hier yesterday chaque dont la-dessus dessus half quel quelle")|BE

# ---------- etage 1 : le message en pieces ----------
MASQUE = re.compile(r"```.*?(?:```|$)|`[^`\n]+`|«[^»\n]{2,}»|“[^”\n]{2,}”|\"[^\"\n]{2,}\"|https?://\S+|www\.\S+|\b[\w.+-]+@[\w-]+\.\w[\w.]*|\b\w+\.(?:com|fr|ch|net|org|io|py|js|html?|css|json|txt|docx?|xlsx?)\b|\b\d+(?:\.\d+){2,}\b|\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|(?<=[^\s\d])[_/]\S+", re.S)
MOT = re.compile(r"(?:aujourd'hui|quelqu'un|don't|can't|won't|doesn't|didn't|isn't|aren't|let's|i'm|i'd|i'll|we'll|we're|it'll|it's|that's|there's|they're|c'est|s'est|(?:qu|jusqu|lorsqu|puisqu|[jltdsmnc])'|c\+\+|c#|[a-z]+(?:-[a-z]+)*\d*|\w+)")
_AVANT_NOM = S("a chez avec pour de d' par et and with for to from by qui que pas not non no nan c'est it's ou or at plutot est is appelle demande ask call invite tell")
def scanner(msg):
    """(texte sans accents ni citations, pieces). Le meme message est relu par motif_refus.py puis ici : la lecture est gardee, chacun recoit sa copie des pieces."""
    z, P = _scanner(msg); return z, [p.copie() for p in P]
@lru_cache(48)
def _scanner(msg):
    t = cle(msg); mq = [m for m in MASQUE.finditer(t)]
    if mq and sum(m.end()-m.start() for m in mq) < .7*len(t):                                 # une citation, un lien, du code : rien n'y est un changement d'avis
        L = list(t)
        for m in mq: L[m.start():m.end()] = "\x02"*(m.end()-m.start())
        z = "".join(L)
    else: z = t
    P = []; p = 0; n = len(z)
    while p < n:
        c = z[p]
        if c in " \t\r": p += 1; continue
        if c == "\x02":
            q = p
            while q < n and z[q] == c: q += 1
            P.append(Piece("W", p, q, "\x02")); p = q; continue
        v = None
        if c.isdigit() or c in "$€£" or c == "-" and p+1 < n and z[p+1].isdigit() and (p == 0 or not z[p-1].isalnum()):
            m = HEURE.match(z, p)
            if m: v = Piece("V", p, m.end(), m[0], "heure", "h", _h(m[0]))
            else:
                m = CHIFFRES.match(z, p)
                if m: v = _mesure(z, p, m.end(), float(re.sub(r"[ $€£k-]", "", m[0]).replace(",", "."))*(1000 if m[0].endswith("k") else 1), P, m[0][0] in "$€£")
        elif c.isalpha():
            m = MOT.match(z, p); w = m[0] if m else c; pr = w[0] in _PREM and _marqueur(z, p, P)
            if pr: P.append(Piece("M", p, pr[1], z[p:pr[1]], pr[0])); p = pr[1]; continue
            f = FREQ.match(z, p) if w in ("tous", "toutes", "every", "once", "twice", "une", "deux") else None; r = None if f else REL.match(z, p) if w in ("apres", "apres-demain", "ce", "la", "semaine", "le", "next", "this") else None
            if f or r: v = Piece("V", p, (f or r).end(), (f or r)[0], "freq" if f else "jour", "", (f or r)[0])
            elif w in ("midi", "minuit", "noon", "midnight"): v = Piece("V", p, p+len(w), w, "heure", "h", 0. if w in ("minuit", "midnight") else 12.)
            elif w in _NW or w.split("-")[0] in _NW or w == "une":
                m = LETTRES.match(z, p); val = en_nombre(m[0]) if m else None; e = m.end() if m else p+len(w)
                if (m and m[0] in ("un", "one") or w == "une") and re.match(r" (?:is|est) ", z[e:]) and not (P and P[-1].x in S("this that the each which l' le quelqu' any every no")): val = 1
                elif m and m[0] in ("un", "one") or w == "une": val = 1 if UNITE.match(z, e) and not (P and P[-1].x in ("l'", "le")) else None
                if val is not None and not (w == "neuf" and P and P[-1].k == "W" and P[-1].x not in VIDES): v = _mesure(z, p, e, float(val), P)
                elif m and len(m[0].split()) > 1 and val is None: P.append(Piece("W", p, e, m[0])); p = e; continue
            elif w in _JOURS and (w in ("fri", "tues", "weds", "thurs", "thur") or P and (P[-1].x in ("on", "next", "this", "by") or w != "mon" and P[-1].x == "for" or P[-1].k in "PM" and any(x.nat == "jour" for x in P[-8:]))): v = Piece("V", p, p+len(w), w, "jour", "", _JOURS[w])
            elif w in FAM or w in ("may", "march") and (msg[p].isupper() or P and P[-1].nat == "date"):
                nat = FAM.get(w, "mois"); e = p+len(w)
                if nat == "couleur":
                    x = re.match(r" (?:fonce|clair|pale|vif|pastel)e?s?\b", z[e:]); e += x.end() if x else 0
                    if _NOMCOULEUR.search(z[max(0, p-9):p]) or w == "orange" and P and P[-1].x in ("d'", "l'"): nat = ""
                if nat == "mois" and w == "mai" and msg[p-1:p] == "'": nat = ""
                if nat: v = Piece("V", p, e, z[p:e], nat, "", re.sub(r"s$", "", z[p:e]) if nat in ("jour", "couleur") else z[p:e])
            if not v:
                e = p+len(w); q = P[-1] if P else None
                if w == "droit" and any(x.nat == "place" for x in P[-3:]): v = Piece("V", p, e, w, "place", "", "droite")
                elif w in _TAILLES and (q and q.x in ("taille", "size", "tailles") or any(x.nat == "pointure" for x in P[-4:]) and q.k in "PM" and re.match(r" *(?:$|[,.!]|en fait|actu|plutot|pardon|sorry|finalement|i mean|instead)", z[e:])): v = Piece("V", p, e, w, "pointure", "", w)
                elif w in ("a", "an") and q and q.x in ("for", "of", "takes", "about") and (y := re.match(r" (week|month|year|day|hour)(?![\w'-])", z[e:])): v = Piece("V", p, e+y.end(), z[p:e+y.end()], "duree", _NORM[y[1]], 1.)      # « a list for a week »
                elif msg[p:e] in ("XS", "S", "M", "L", "XL", "XXL") and (q and (q.x in ("taille", "size") or q.k == "M" and any(x.nat == "pointure" for x in P[-6:]))): v = Piece("V", p, e, w, "pointure", "", w)
                elif msg[p].isupper() and len(w) > 2 and not msg[p:e].isupper() and w not in VIDES and "'" not in w and (q and not (q.k == "P" and q.x in ".!?\n:") and not (q.k == "M" and (len(P) < 2 or P[-2].x in ".!?\n"))) or msg[p].isupper() and q and q.k == "M" and w not in ORDRES|VIDES and len(w) > 2:
                    v = Piece("V", p, e, w, "nom", "", w)
                else: P.append(Piece("W", p, e, w)); p = e; continue
        else:
            q = p
            while q < n and z[q] == c and c in ".!?-": q += 1
            q = max(q, p+1); P.append(Piece("P", p, q, "…" if q-p > 1 and c == "." else "?" if c == "?" else c if c in FINS else ","  if c in "—–/" else " ")); p = q; continue
        if v: P.append(v); p = v.e; continue
        p += 1
    P = [x for x in P if x.x != " "]
    for i, x in enumerate(P): x.i = i
    for i, x in enumerate(P):
        if x.k != "V": continue
        x.pre = next((P[j].x for j in range(i-1, max(-1, i-3), -1) if P[j].k == "W"), "") if i and P[i-1].k == "W" else ""
        if i and P[i-1].k == "W" and any(p.k == "W" and p.x in ("wait", "attend", "attends", "attendez") for p in P[max(0, i-2):i]): x.q = "attente"      # « wait 6 hours » : une attente a faire, qui ne remplace aucune valeur d'avant
        if x.nat == "nombre":                                                                 # l'objet compte : « 12 cartons de gobelets », « 8 de serviettes », « 3 grandes tables »
            if x.pre in ETIQ: x.nat = "numero"; x.obj = frozenset([lemme(x.pre)]); continue
            O = []; j = i+1
            while j < len(P) and len(O) < 2 and j < i+5 and (P[j].k == "W" and P[j].x != "\x02" or P[j].nat == "taille" and j == i+1):
                if P[j].k == "V": j += 1; continue                                            # « 1 big tent »
                w = P[j].x
                if w in ("de", "d'", "of", "grandes", "petites", "grands", "petits", "big", "small", "long", "short", "autres") and (j == i+1 or O or w not in ("de", "d'", "of")): j += 1; continue
                if w in VIDES or len(w) < 3 or O and P[j-1].x not in ("de", "d'", "of"): break
                O.append(lemme(w)); x.fin = P[j].e; j += 1
            if not O and i+1 < len(P) and P[i+1].k == "V" and P[i+1].nat == "couleur": O = [lemme(P[i+1].x)]; x.fin = P[i+1].e      # « 2 rouges et 5 verts »
            if O and j < len(P) and P[j].k == "W" and P[j].x not in VIDES and len(P[j].x) > 3: x.q = lemme(P[j].x)      # « 3 versions courtes ... 2 courtes »
            if O: x.obj = frozenset(O); x.nat = "quantite"
            elif x.pre in ("le", "du", "au", "the") and x.val == int(x.val) and 1 <= x.val <= 31 and not (j < len(P) and P[j].x in ("est", "sont")): x.nat = "date"
        elif x.nat not in FAMILLES and x.nat != "nom" and i+2 < len(P) and P[i+1].x in ("de", "d'", "of", "par", "per", "for", "pour") and P[i+2].k == "W" and P[i+2].x not in VIDES: x.obj = frozenset([lemme(P[i+2].x)])
    return z, P
_FAUSSE = re.compile(rf"to(?= (?!de\b|d'|et\b|pour\b|max|min|ou\b|sur\b|en\b)[\w])|an(?= (?:hour|evening|hr|item|article|episode|issue|order|entry|update|image|adult|email|email|inch)\b)|go(?= (?:to|home|with|there|and|in|out)\b)")
def _h(x):
    m = re.match(r"(\d+)\D*(\d\d)?", x)
    return (int(m[1])+int(m[2] or 0)/60+(12 if re.search(r"p\.?m", x) and int(m[1]) < 12 else 0)) if m else x
def _mesure(z, s, e, val, P, argent=False):
    """Un nombre et ce qui le suit : une unite, un mois, « heures », ou rien."""
    if argent: return Piece("V", s, e, z[s:e], "argent", "€", val)
    m = HEURES.match(z, e)
    if m and (P and P[-1].x in S("a vers avant apres des jusqu'a jusqu' de pour") or len(m[0]) > 8 and val < 25) and val <= 24 and (m[0].strip() != "heures" or P[-1].x not in ("de", "pour")): return Piece("V", s, m.end(), z[s:m.end()], "heure", "h", val+(.5 if "demi" in m[0] else 0))
    m = UNITE.match(z, e)
    if m and _FAUSSE.match(z, m.end()-len(m[0].strip())): m = None                            # « 9 to 5 », « 45 an hour », « 2 go to » : de l'anglais, pas des unites
    if m:
        u = m[0].strip(); return Piece("V", s, m.end(), z[s:m.end()], UNITES[u], _NORM.get(u, lemme(u)), val)
    m = re.match(r"(?:er|e|eme|st|nd|rd|th)?(?= ?(?:of )?(?:"+MOIS+r")\b)|(?:st|nd|rd|th)\b", z[e:])
    if m or P and (P[-1].nat == "mois" or P[-1].nat == "jour" and P[-1].e == s-1) and val <= 31 and not z[e:e+1].isalnum() and not (P[-1].nat == "jour" and re.match(r" [a-z]{4,}", z[e:]) and not re.match(r" (?:"+MOIS+")", z[e:])): return Piece("V", s, e+(m.end() if m else 0), z[s:e+(m.end() if m else 0)], "date", "", val)
    if z[e:e+1].isalpha() and z[s:e][-1:].isdigit(): return None                              # « 3060ti », « 4k » : un nom, pas une valeur
    if 1900 <= val <= 2100 and re.fullmatch(r"\d{4}", z[s:e]): return Piece("V", s, e, z[s:e], "annee", "", val)
    return Piece("V", s, e, z[s:e], "nombre", "", val)

# ---------- etage 2 : comparer deux valeurs ----------
NUM = S("numero nombre quantite date heure argent duree annee")|frozenset(_UN)
def _num(v): return v.nat in NUM and isinstance(v.val, float|int)
def meme(a, b): return a.val == b.val and (a.nat == b.nat or "nombre" in (a.nat, b.nat)) and not (a.obj and b.obj and not a.obj & b.obj)
def accord(a, b, colle):
    """A quel point b peut remplacer a. 0 : jamais. colle : rien de serieux entre a et le marqueur."""
    if b.q == "attente": return 0
    if a.nat == b.nat:
        if a.nat == "numero": return 6 if a.obj == b.obj else 0
        if a.nat == "quantite": return 6 if a.obj & b.obj else 5 if a.q and a.q in b.obj else (2 if colle else 0)
        if a.nat in NUM and a.obj and b.obj and not a.obj & b.obj: return 1.5
        return 5 if a.u == b.u else 4
    if {a.nat, b.nat} in ({"jour", "date"}, {"freq", "duree"}, {"heure", "moment"}): return 0 if "heure" in (a.nat, b.nat) else 3
    if {a.nat, b.nat} == {"heure", "duree"}: return 3 if "h" in (a.u, b.u) and b.u in ("h", "min") and colle else 0
    if b.nat == "nombre" and _num(a): return 4.2 if a.nat == "nombre" else 4.4 if colle else 3.5
    if a.nat == "nombre" and _num(b): return 3.5 if colle and b.nat != "annee" else 0
    if b.nat == "annee" and a.nat in ("argent", "quantite"): return 0
    return 0
def _ratio(a, b): return abs(math.log(max(b.val, .1)/max(a.val, .1))) if _num(a) and _num(b) else 0

_PAIRE = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)?(?: ?[x×/] ?| (?:par|by|sur|out of) )\d+(?:[.,]\d+)?(?!\w)")      # « 1920 x 1080 », « 12 sur 20 » : deux nombres qui n'en font qu'un
class Lecture:
    def __init__(L, msg, lang):
        L.msg, L.lang = msg, lang; L.t, L.P = scanner(msg); L.D = []; L.morts = set(); L.pris = set()
    def txt(L, s, e): return L.msg[s:e].strip(" ,.;:!?…-\n")
    def noter(L, A, N, nature, sur, indice, objet=""):
        """A et N : (debut, fin) dans le message ; N None = rien ne remplace."""
        a = L.txt(*A) if not isinstance(A, str) else A; b = "" if N is None else N if isinstance(N, str) else L.txt(*N)
        if not a or cle(a) == cle(b): return
        S_ = [x for x in (A, N) if isinstance(x, tuple)]+([indice] if indice else [])
        L.D.append({"ancien": a, "nouveau": b, "nature": nature, "sur": bool(sur), "debut": min(x[0] for x in S_), "fin": max(x[1] for x in S_), "indice": L.txt(*indice) if indice else "",
                    "ou_ancien": A if isinstance(A, tuple) else None, "ou_nouveau": N if isinstance(N, tuple) else None, "objet": objet})
    def bord(L, i): return i >= len(L.P) or L.P[i].k in "PM" or L.P[i].x in CONJ or L.P[i].x in POLI
    def phrase(L, i):                                                                         # debut de la phrase qui contient la piece i
        while i > 0 and not (L.P[i-1].k == "P" and L.P[i-1].x in ".!?\n;…"): i -= 1
        return i
    def morceau(L, i):
        """Le dernier morceau de phrase avant la piece i : (premiere, derniere+1), et s'il demande quelque chose."""
        P = L.P; j = i
        while j > 0 and P[j-1].k in "PM": j -= 1
        d = j
        while d > 0 and P[d-1].k not in "P" and not (P[d-1].x in ("et", "and", "puis", "then") and d < j and (_VERBE(P[d].x) or P[d].x in INDEF)): d -= 1
        k = d
        while k < j and (P[k].k == "M" or P[k].x in CONJ|POLI|S("aussi also tu peux can you peux-tu could yo hey salut hello hi coucou bonjour maintenant now first")): k += 1
        return k, j, k < j and (_VERBE(P[k].x) or bool(re.match(r"(?:je (?:veux|voudrais)|j' ?aimerais|il (?:me |nous )?faut|i (?:want|need)|i'd like|we need|on (?:veut|fait))", L.t[P[k].s:P[k].s+25])))
    # ----- la charniere -----
    def charnieres(L):
        P = L.P; i = 0; n = len(P); R = []
        while i < n:
            if P[i].k != "M": i += 1; continue
            j = i+1; C = [P[i]]
            while j < n:
                if P[j].k == "M": C.append(P[j]); j += 1
                elif P[j].k == "P" and (P[j].x in ",…-" or P[j].x == ":" and C[-1].nat == "str"): j += 1
                elif P[j].x in ("mais", "but", "et", "and", "ou", "or") and j+1 < n and P[j+1].k == "M": j += 1
                elif P[j].k == "P" and P[j].x in ".!" and j+1 < n and P[j+1].k == "M" and FORCE[P[j+1].nat] >= 1 and (FORCE[C[-1].nat] >= 1): j += 1      # « non. attends. »
                elif P[j].k == "P" and P[j].x in ".!" and C[-1].nat in ("non", "att") and j+1 < n: j += 1; break                                                                     # « non. mardi. »
                else: break
            deb = i
            while deb > 0 and P[deb-1].x in ("mais", "but", "et", "and"): deb -= 1
            f = min(4, sum(max((FORCE[c.nat] for c in C if c.nat == k), default=0) for k in FORCE)); R.append((deb, j, f, {c.nat for c in C}, (C[0].s, C[-1].e), {c.x for c in C})); i = j
            if len({c.x for c in C if c.nat == "alt"}) > 1: R[-1] = R[-1][:2]+(max(f, 2),)+R[-1][3:]      # « enfin plutot »
        return R
    def suite(L, j, maxi=7):
        """Apres la charniere : de petits mots, puis une valeur. Rend l'indice de la valeur, ou None."""
        P = L.P; k = j+(j < len(L.P)-1 and P[j].x in ("mais", "but"))
        while k < len(P) and k-j <= maxi:
            if P[k].k == "V": return k
            if P[k].k == "W" and P[k].x in LIENS or P[k].k == "M" and P[k].nat in ("hes", "alt", "ret"): k += 1; continue
            return None
        return None
    def serie(L, k):
        """Les valeurs qui se suivent a partir de k : « 8 gobelets 12 serviettes », « mercredi 9h », « de 10h a 18h »."""
        P = L.P; V = [P[k]]; i = k+1
        while i < len(P):
            if P[i].k == "V":
                if P[i].nat in FAMILLES and P[i].nat not in ("jour", "mois", "moment", P[k].nat): break
                V.append(P[i]); i += 1; continue
            if P[i].k == "W" and P[i].s < V[-1].fin: i += 1; continue
            q = i
            while q < len(P) and q-i < 2 and (P[q].x in PREP|DEF|S("et and") or P[q].x == "," and V[-1].nat in ("quantite",)): q += 1
            if q < len(P) and q > i and P[q].k == "V" and P[q].nat != "nom" and not (P[q].nat in FAMILLES and P[q].nat not in ("jour", "mois", "moment", P[k].nat)): i = q; continue
            break
        return V
    def avant(L, i, b, f, libre=False):
        """Les anciennes valeurs que b peut remplacer, meilleures d'abord : [(note, valeur)]."""
        P = L.P; C = []; bornes = 0; rang = 0; j = i-1; colle = True; dernier = None
        while j >= 0 and i-j < (60 if libre else 40):
            p = P[j]
            if p.k == "P" and p.x in ".!?\n;…": bornes += p.x != "…" or P[j-1].k == "W"
            if p.k == "V" and p.s not in L.morts:
                q = accord(p, b, rang == 0 and i-j <= 5+len(p.obj))
                if q and not meme(p, b):
                    explicite = p.nat == b.nat and (p.nat != "quantite" or p.obj & b.obj or p.q in b.obj) and p.nat != "nombre"
                    if bornes <= (2 if explicite else 1) and (explicite or i-j < 18):
                        if p.pre and p.pre == b.pre and p.pre not in DEF: q += 1.5
                        if b.nat == "nombre" and p.nat == "quantite" and not L.t[p.fin:P[i].s].strip(" ,"): q += .8      # « a table at 8 for 4 people, no 5 » : le nombre et son nom touchent la marque
                        q -= .25*rang+.03*(i-j)+.7*bornes+min(1.2, .6*_ratio(p, b)); C.append((q, p))
                    rang += 1
                elif q and dernier is None: dernier = p; rang += .3
                else: rang += .4
            j -= 1
        return sorted(C, key=lambda x: -x[0])
    def liste(L, a):
        """a fait partie d'une liste de valeurs de meme nature (« rouge et bleu ») : laquelle change ?"""
        P = L.P; i = a.i
        def voisin(d):
            k = i+d; vu = False
            while 0 <= k < len(P) and abs(k-i) <= 5:
                if P[k].k == "V": return vu and P[k].nat == a.nat and P[k].nat != "heure"
                if P[k].x in ("et", "and", "ou", "or", ","): vu = True
                elif P[k].k != "W" or P[k].x not in PREP|DETS and not (P[k].s < a.fin): return False
                k += d
            return False
        return voisin(-1)
    def remplacer(L, i, k, f, ind, natures=(), sure=True, libre=False):
        """La valeur k remplace la meilleure valeur d'avant i. Vrai si une decision est prise."""
        P = L.P; V = L.serie(k); b = V[0]; ap = P[V[-1].i+1] if V[-1].i+1 < len(P) else None; seul = L.t[P[k-1].s:P[k-1].e] in ("juste", "seulement", "only", "just") if k else False
        if ap and len(V) == 1 and b.nat in ("nombre", "jour") and ap.x in BE and f < 2 and not re.match(r" (?:is|est|are|sont) (?:enough|fine|ok|plenty|better|mieux|bien|suffisant|assez|good|great)", L.t[b.e:]): return False                                     # « en fait 3 sont partis »
        if ap and b.nat == "nombre" and ap.x in BE and f >= 1.5 and len(V) == 1:                                                    # « one is vegetarian, no wait two are »
            a = next((p for p in reversed(P[max(0, i-14):i]) if p.k == "V" and p.nat == "nombre" and p.i+1 < i and P[p.i+1].x in BE), None)
            if a and not meme(a, b): L.noter((a.s, P[a.i+1].e), (b.s, ap.e), "nombre", True, ind); L.morts.add(a.s); return True
        if ap and b.nat == "nombre" and ap.x in ("d'entre", "of", "sont", "are", "ont"): return False
        fin = next((q for q in range(V[-1].i+1, len(P)) if P[q].k == "P" or P[q].k == "M" or P[q].s >= V[-1].fin), len(P))
        if fin < len(P) and P[fin].x in ("que", "than", "qu'") and re.search(r"\b(?:plutot|rather|prefere|better|mieux)\b", L.t[max(0, P[i-1].s if i else 0):b.s]): return False      # « plutot 5 que 6 » compare
        if f < 2 and fin < len(P)-1 and P[fin].x in SUJETS-S("it ca c'") and b.nat in ("jour", "nombre", "moment", "mois"): return False       # une autre phrase commence : « en fait mardi je peux aussi »
        paire = None
        if b.nat == "nombre":
            paire = next((m for m in reversed(list(_PAIRE.finditer(L.t, P[max(0, i-12)].s, P[i-1].e))) if i), None) if i else None; n_ = _PAIRE.match(L.t, b.s)
            if paire and n_ and not re.search(r"[.!?\n]", L.t[paire.end():P[i].s]): L.noter(paire.span(), n_.span(), "nombre", sure and f >= 1, ind); L.morts |= {p.s for p in P if paire.start() <= p.s < paire.end()}; return True
        if len(V) > 1:                                                                        # plusieurs valeurs d'un coup : elles s'alignent une a une
            AV = [p for p in P[:i] if p.k == "V" and p.s not in L.morts and i-p.i < 40]; couples = []; pris = set()
            for n_, v in enumerate(V):
                if v.nat == "nombre" and n_ and not any(p.nat == "nombre" and p.pre and p.pre == v.pre and p.s not in pris for p in AV): continue      # « for 4 at 7, no for 6 at 8 » : chacun le sien
                T = [(accord(p, v, False)+(3 if p.val == v.val else 0)+(1 if p.pre == v.pre else 0)-(0 if len(AV) < 2 else .02*(i-p.i))-(.3*abs((len(AV)-q)-(len(V)-n_)))-min(1, .5*_ratio(p, v)), p.s, p) for q, p in enumerate(AV) if p.s not in pris and accord(p, v, False) >= 3 and (p.nat == v.nat or v.nat == "nombre")]
                if T: x = max(T)[2]; pris.add(x.s); couples.append((x, v))
            if couples and couples[0][1] is V[0]:
                s = {v.val for v in V if v.nat == "quantite"}
                for a, v in couples:
                    if a.val != v.val or a.nat == "quantite" and not a.obj & v.obj: L.valeur(a, v, sure and f >= 1.5 and not (f < 2 and len(V) > 2), ind)
                return True
        C = L.avant(i, b, f, libre)
        if len(V) > 1 and C and _num(b) and sum(v.val for v in V if _num(v)) == C[0][1].val and C[0][1].nat in ("nombre", "quantite"): return False      # « on est 5, en fait 3 adultes et 2 enfants »
        if seul:                                                                              # « lundi et mardi, non en fait juste lundi »
            G = [p for p in P[:i] if p.k == "V" and p.nat == b.nat and i-p.i < 14]
            if len(G) > 1 and any(meme(p, b) for p in G): L.noter((G[0].s, G[-1].fin), (b.s, b.fin), b.nat, f >= 1.5, ind); L.morts |= {p.s for p in G if not meme(p, b)}; return True
        if not C: return False
        if b.nat == "jour" and P[b.i-1].x in ("un", "a", "une"): return False                 # « c'est un dimanche » decrit
        if any(p.nat == b.nat and meme(p, b) and p.s not in L.morts and i-p.i < 14 for p in P[:i] if p.k == "V") and (f < 2 or L.liste(C[0][1])): return False      # deja dite dans la liste
        q, a = C[0]; loin = i-a.i; s = sure
        if ind and L.t[ind[0]:ind[1]] == "no" and a.nat == "nombre" and b.nat == "quantite" and a.i and ((w := P[a.i-1]).k == "V" and w.nat in ("outil", "nom") or w.k == "W" and w.x not in VIDES and not _VERBE(w.x)): return False      # « Python 3.12, no 3.13 features » : un interdit
        if b.nat in FAMILLES and b.nat not in ("jour", "mois", "moment", "couleur") and (loin > 12 or b.nat == "proche" and ap and not L.bord(b.i+1) and ap.x not in PREP): return False      # « no my boss changed it » : il agit, il ne remplace personne
        if a.nat == "nom" and (loin > 6 or f < 1.5) and not (a.pre and a.pre == b.pre and loin < 12):
            if loin > 3: return False
            s = False
        if len(C) > 1 and q-C[1][0] < (.35 if C[1][1].val != a.val else 0): s = False
        if a.nat == b.nat and a.nat not in NUM and L.liste(a): s = False
        if b.nat == "nombre" and a.nat == "quantite" and L.liste(a): s = False
        if f < 1 or b.nat == "forme": s = False                                               # « un logo rond, non carre » : une correction, ou « rond et non carre » ?
        if f < 1.5 and (loin > 9 or any(P[x].x in ".?!" for x in range(a.i, i-1) if P[x].k == "P") and b.nat in ("jour", "nombre")): s = False
        if a.nat == "quantite" and b.nat == "quantite" and not a.obj & b.obj and a.q not in b.obj:
            if f < 1.5 or loin > 5+len(a.obj): return False
            s = s and a.val == b.val
        if q < 2.4 or ind and b.nat == "duree" and re.fullmatch(r"(?:attend\w*|wait|hold on|hang on)", L.t[ind[0]:ind[1]]): s = False      # « 10 minutes, attends 5 minutes » : les deux se disent
        if q < 1: return False
        if paire and paire.start() <= a.s < paire.end(): s = False                             # « 30 out of 40, no 35 » : lequel des deux ?
        L.valeur(a, b, s, ind); return True
    def valeur(L, a, b, sur, ind):
        n = a.nat if b.nat in ("nombre",) or a.nat == "date" else b.nat
        memeobj = bool(a.obj & b.obj) or not b.obj or not a.obj or a.nat != "quantite"
        x = (a.s, a.fin if a.nat == "quantite" else a.e); y = (b.s, b.fin if b.nat == "quantite" else b.e)
        if a.nat == "quantite" and memeobj and b.nat != "quantite": x = (a.s, a.e)
        L.noter(x, y, n, sur, ind, " ".join(sorted(a.obj or b.obj))); L.morts.add(a.s); L.pris.add(b.s)
        if a.nat == b.nat == "quantite":                                                      # « 3 pommes rouges non 5 pommes vertes »
            c, d = (next((p for p in L.P[v.i+1:v.i+5] if p.s >= v.fin), None) for v in (a, b))
            if c and d and c.k == d.k == "V" and c.nat == d.nat and c.nat in FAMILLES and c.s == a.fin+1 and d.s == b.fin+1 and not meme(c, d): L.valeur(c, d, sur, ind)

    # ----- retrouver de quoi on parle -----
    def cible(L, k):
        """L'objet d'un verbe a partir de k : ('it', fin) pour un pronom ou rien, sinon ({lemmes}, fin)."""
        P = L.P; O = []; j = k; n = len(P)
        while j < n and P[j].k in "WV" and len(O) < 4:
            w = P[j].x
            if w in ("pour", "for", "because", "car", "parce", "et", "and", "mais", "but", "si", "if", "ou", "or", "on", "je", "i", "c'est", "it's", "il", "elle", "he", "she", "dans", "in", "que", "sur", "with", "avec", "finalement", "too", "aussi"): break
            if w not in VIDES|PRON: O.append(lemme(w))
            j += 1
        if O and not any(P[x].x in DETS|PREP for x in range(k, j)) and not (j-k <= 2): O = O[:1]
        return (frozenset(O) if O else "it"), j
    def mention(L, O, i):
        """La derniere fois que l'objet O est nomme avant la piece i : (debut, fin) avec son petit mot."""
        P = L.P
        for j in range(i-1, -1, -1):
            if len(O) > 1 and P[j].k in "WV" and lemme(P[j].x) in O and not (j and lemme(P[j-1].x) in O or j+1 < i and lemme(P[j+1].x) in O or j+2 < i and lemme(P[j+2].x) in O) and j and P[j-1].k in "WV" and P[j-1].x not in VIDES: continue
            if P[j].k in "WV" and (lemme(P[j].x) in O or P[j].k == "V" and str(P[j].val) in O):
                d = j
                while d > 0 and (P[d-1].k == "W" or P[d-1].nat in ("outil", "style")) and P[d-1].x not in VIDES and not _VERBE(P[d-1].x) and j-d < 2: d -= 1
                while d > 1 and P[d-1].x in ("de", "d'", "of", "a", "en", "in", "du", "des", "au", "sur", "on") and lemme(P[d-2].x) in O: d -= 2      # « tableau de bord »
                if d > 0 and P[d-1].x in DETS|S("deux trois two three"): d -= 1
                f = j+1
                while f < i and P[f].k in "WV" and lemme(P[f].x) in O: f += 1
                return P[d].s, P[f-1].e, d
        return None
    def mentions_demande(L, d):                                                               # le nom est-il dans quelque chose qu'on voulait, et pas dans une description ?
        P = L.P; j = L.phrase(d); s = L.t[P[j].s:P[d].s]
        if d+2 < len(P) and any(P[x].x in ("is", "are", "est", "sont", "marche", "doesn't", "isn't") for x in range(d+1, min(len(P), d+3))): return False
        return not re.search(r"\b(?:j'ai (?!besoin|envie)|i have|i've|il y a|there(?:'s| is| are)|le probleme|the issue|the problem|j'avais|i had|cree par|bug)\b", s)

    # ----- les tournures -----
    def lire(L):
        P = L.P; R = L.charnieres(); n = len(P); faits = set(); liste = bool(re.search(r"\b(?:d'abord|ensuite|premierement|first|firstly|secondly|step|etape)\b", L.t))
        L.pas_dit(); L.avis_autre()
        for i, j, f, K, ind, X in R:
            if i == 0 and f < 3 or j >= n and f < 2: 
                if i == 0: continue
            if liste and f < 2 and K <= {"alt", "hes"}: continue
            if any(d["debut"] <= ind[0] < d["fin"] for d in L.D if d["nature"] in ("demande", "maintien", "reprise")): continue
            if f < 1 and L.apres_coup(i, j): faits.add(i); continue
            if L.inverse(i, j, f, ind) or L.reprise(i, j, f, ind) or L.jeter(i, j, f, ind) or L.pas_x_y(i, j, f, ind): faits.add(i); continue
            if L.mauvais(i, j, f, ind): faits.add(i); continue
            k = L.suite(j)
            if k is not None and P[k].k == "V":
                neg = any(P[x].x in ("pas", "not") for x in range(j, k))
                if L.t[P[k].e:P[k].e+3].startswith(" ?") or P[k].e < len(L.t) and L.t[P[k].e] == "?": 
                    if f < 2: continue
                if not neg:
                    f2 = f; q = next((x for x in range(k+1, len(P)) if P[x].s >= P[k].fin), len(P)); q += q < len(P) and P[q].x == ","
                    if q < len(P) and P[q].k == "M" and P[q].nat in ("str", "pdn", "alt", "ret") and L.bord(q+1): f2 = max(f, 2)      # « 14h euh 15h pardon »
                    if f2 < 1:                                                                # « euh » ou « bon » seuls : deux valeurs collees, ou un accord dit apres
                        if re.match(r"[ ,]*(?:ca (?:me )?va|c'est (?:bien|bon|ok)|is (?:fine|ok|enough|good)|suffit|works)", L.t[P[k].fin:]): f2 = 1.5
                        elif re.match(r"[ ,]*(?:en comptant|si on compte|counting|if (?:you|we) count|including) ", L.t[P[k].fin:]) and P[k].nat in ("nombre", "quantite") or "allez" in X and k-j == 0 and P[k].nat == "quantite" and any(p.k == "V" and p.nat == "quantite" and p.obj & P[k].obj and p.fin >= P[i-1].e-1 for p in P[max(0, i-4):i]): f2 = 1.5      # « 90 euh 110 en comptant les enfants », « 1 page, bon allez 2 pages »
                        elif k-j > 1 or not any(p.k == "V" and p.fin >= P[i-1].e-1 for p in P[max(0, i-4):i]) or K == {"hes"} and X & S("bref ok okay genre lol mdr haha"): continue
                    if P[k].nat != "nom" or f >= 1.5:
                        if L.remplacer(i, k, f2, ind): faits.add(i); continue
            if f >= 1 and (L.objet(i, j, f, ind) or L.deteste(i, j, f, ind)): faits.add(i); continue
            if L.retour(i, j, f, ind) or f >= 1.5 and L.aligner(i, j, f, K, ind): faits.add(i); continue
            if (f >= 2 and "non" in K or f >= 1 and "att" in K) and L.apres_raison(i, j, f, ind): faits.add(i); continue
            if f >= 2 and "non" in K and L.idee(i, j, f, ind): faits.add(i); continue
            if L.rien(i, j, f, K, ind): faits.add(i); continue
            if f >= 1 and L.apres_coup(i, j): faits.add(i)
        L.contraste(); L.jeter_seul(); L.voulais(); L.recap(); L.mauvais_seul(); L.jeter_apres(); L.permis(); L.consequence(); L.ordre()
        return L.menage()
    def apres_coup(L, i, j):
        """Le mot vient apres : « mardi, jeudi plutot », « 14h 15h pardon »."""
        P = L.P
        if i < 2: return False
        k = next((x for x in range(i-1, max(-1, i-4), -1) if P[x].k == "V" and P[x].fin >= P[i-1].e), None)
        if not k: return L.groupe_apres(i, j)
        a = k-1; ent = False
        while a > 0 and (P[a].k == "P" and P[a].x in ",….-" or P[a].k == "M" and P[a].nat == "hes" or P[a].k == "W" and P[a].x in LIENS and k-a < 7): ent |= P[a].k != "W"; a -= 1
        ok = lambda p: p.nat in ("str", "pdn", "alt", "ret")
        M = [p for p in P[i:j] if p.k == "M" and ok(p)]
        if not M or not L.bord(j) and P[j-1].k != "P" and P[k].nat != "pointure" or not (ent or any(p.nat in ("pdn", "str") for p in M)): return False
        o = P[a] if P[a].k == "V" else next((P[x] for x in range(a, max(-1, a-3), -1) if P[x].k == "V" and P[x].fin >= P[a].e), None)
        if o and accord(o, P[k], True) < 3 and P[k].nat != "nom":                              # « a week in Norway, ten days actually »
            z = [p for p in P[L.phrase(o.i):o.i] if p.k == "V" and accord(p, P[k], True) >= 4 and k-p.i <= 9]; o = z[0] if len(z) == 1 else None
        if not o or accord(o, P[k], True) < 3 or meme(o, P[k]) or o.nat == "nom" and not any(p.nat in ("pdn", "str") for p in M): return False
        L.valeur(o, P[k], not L.liste(o), (M[0].s, M[-1].e)); return True
    def groupe_apres(L, i, j):                                                                # « wash the cat, the dog i mean »
        P = L.P; d = i-1; M = [p for p in P[i:j] if p.k == "M" and p.nat in ("str", "pdn")]
        if P[d].k == "P": d -= 1
        c = d
        while c > 0 and P[c-1].k == "W" and P[c].x not in DETS: c -= 1
        if P[c-1].x in PREP and c > 2 and P[c].x not in DETS: c -= 1
        if P[c].x in PREP-DETS and (L.bord(j) or P[j-1].k == "P") and c > 2 and P[c-1].x == "," and d-c <= 3:       # « un stage en boulangerie, en patisserie pardon »
            a = c-2
            while a > 0 and P[a].k == "W" and P[a].x != P[c].x and c-a < 6: a -= 1
            M = M or [p for p in P[i:j] if p.k == "M" and p.nat in ("ret", "alt")]
            if M and P[a].x == P[c].x: L.noter((P[a+1].s, P[c-2].e), (P[c+1].s, P[d].e), "groupe", True, (M[0].s, M[-1].e)); return True
            return False
        if not M or not L.bord(j) and P[j-1].k != "P" or P[c].x not in DETS or c < 2 or P[c-1].x != "," or d-c > 3: return False
        a = c-2; cl = next((s for s in (INDEF, DEF, POSS, DEMO) if P[c].x in s), None)
        while a > 0 and P[a].k == "W" and P[a].x not in DETS and c-a < 5: a -= 1
        if not cl or P[a].x not in cl: return False
        L.noter((P[a].s, P[c-2].e), (P[c].s, P[d].e), "groupe", True, (M[0].s, M[-1].e)); return True
    def inverse(L, i, j, f, ind):
        m = re.match(r"(?:c'est |it's |plutot |the |l'|le |a |en |juste |just )*(inverse|contraire|other way (?:a)?round|opposite|vice[- ]versa|swap(?:ped)?(?: them)?|reverse[d]?)(?![\w])(?! (?:of|de|du))", L.t[L.P[j].s:] if j < len(L.P) else "")
        if not m or f < 1: return False
        P = L.P; e = P[j].s+m.end(); AV = [p for p in P[:i] if p.k == "V" and not any(q.k == "V" and q.s < p.s < q.fin for q in P[max(0, p.i-2):p.i])][-6:]
        for b in reversed(AV):                                                                # les deux dernieres valeurs de meme nature
            for a in reversed([x for x in AV if x.i < b.i]):
                if accord(a, b, True) >= 2 and a.val != b.val and (a.nat == b.nat or "nombre" in (a.nat, b.nat)) and not any(P[x].x in ".!?\n" for x in range(a.i, b.i)):
                    NV = [p for p in P[j:] if p.k == "V" and p.s >= e][:2]; ok = len(NV) == 2 and {x.val for x in NV} == {a.val, b.val} and not any(x.x in "\n?" and x.k == "P" for x in P[j:NV[1].i])
                    if a.nat in NUM and (a.obj or b.obj) or ok:
                        na, nb = (NV if NV[0].val == b.val else NV[::-1]) if ok else (b, a)
                        L.noter((a.s, a.fin), (na.s, na.fin) if ok else L.msg[b.s:b.e]+L.msg[a.e:a.fin], a.nat, True, (ind[0], e), " ".join(sorted(a.obj))); L.noter((b.s, b.fin), (nb.s, nb.fin) if ok else L.msg[a.s:a.e]+L.msg[b.e:b.fin], b.nat, True, (ind[0], e), " ".join(sorted(b.obj)))
                        for d in L.D[-2:]: d["inversion"] = True
                    else:
                        x = (a.s, b.fin); L.noter(x, L.msg[b.s:b.e]+L.msg[a.e:b.s]+L.msg[a.s:a.e]+L.msg[b.e:b.fin], a.nat, not L.t[a.e:b.s].count(","), (ind[0], e)); L.D[-1]["inversion"] = True
                    L.pris |= {p.s for p in NV}; return True
        k, q, dem = L.morceau(i)
        if q > k: L.noter((P[k].s, P[q-1].e), L.msg[ind[1]:e].strip(" ,."), "groupe", bool(re.match(r"[ ,:]*(?:donc |so |mets |put )?(?:le |la |les |l'|the )?[\w'-]+(?: [\w'-]+)? (?:d'abord|en premier|first)\b", L.t[e:])), (ind[0], e)); return True
        return False
    def refus(L, i):
        """Une annulation ou un interdit juste avant la charniere : (debut, fin, lemmes de l'objet)."""
        P = L.P; d = i
        while d > 0 and P[d-1].k in "PM": d -= 1
        q = d
        for k in range(d-1, max(-1, d-14), -1):
            if P[k].k == "P" and P[k].x in ".!?\n" and k < d-1 and q-k > 12: return None
            if k and not (P[k-1].k in "PM" or P[k-1].x in CONJ|S("ne n' surtout on je i")): continue
            m = JETTE.match(L.t, P[k].s) or RETIRE.match(L.t, P[k].s) or re.match(r"(?:don't|dont|do not|ne |n'|pas de|pas d'|pas (?:trop|en|du|la|le|les)|no|sans|without|surtout pas|\w+ (?:pas|plus))(?![\w-])", L.t[P[k].s:])
            if m:
                O = {lemme(p.x) for p in P[k:q] if p.k in "WV" and p.x not in VIDES|PRON}; return P[k-(k > 0 and P[k-1].x in ("ne", "n'"))].s, P[q-1].e, O
        return None
    def reprise(L, i, j, f, ind):
        """« ... ou plutot si garde le », « en fait non garde la musique », « wait no keep it »."""
        P = L.P
        if j >= len(P): return False
        m = re.match(r"(si|oui|yes|yeah)(?![\w'])(?!,? (?:on|tu|il|elle|je|c'est|possible|jamais|you|i|besoin|vous))", L.t[P[j].s:]); s = P[j].s+(m.end() if m else 0); g = GARDE.match(L.t, s+len(re.match(r"[\s,]*", L.t[s:])[0]))
        u = re.match(r"(?:(?:maybe|peut[- ]etre|juste|just|allez) )*(?:one|une?|deux|two)(?: seule?| max| petite?)?(?=\s*(?:$|[.,!;\n]))", L.t[P[j].s:])      # « no hashtags. ok maybe one »
        g = g or re.compile(r"(?:add|ajoute[rz]?|use|utilise[rz]?|include|inclus)(?![\w'-])").match(L.t, s+len(re.match(r"[\s,]*", L.t[s:])[0])); r = u and L.refus(i)
        if r and re.match(r"(?:no|pas d|zero|sans|without)", L.t[r[0]:]) and r[2]: L.noter(r[:2], (P[j].s, P[j].s+u.end()), "reprise", True, ind, " ".join(sorted(r[2]))); return True
        if not (m or g) or f < 1 and not m: return False
        r = L.refus(i)
        if not r and g and f >= 1.5:                                                          # « a fox, maybe a wolf, no let's keep the fox »
            O, q = L.cible(next((x for x in range(j, len(P)) if P[x].s >= g.end()), len(P))); z = L.mention(O, i) if O != "it" else None
            h = z and re.compile(r"\b(?:maybe|peut[- ]etre|ou bien|ou|or|et si|what about)\b,? (?:on (?:mettait|prenait|faisait) )?(?:an? |the |une? |le |la |l'|some |des )?(?P<b>[\w-]{3,}(?: [\w-]{3,})?)[ ,.!…?-]*$").search(L.t[:ind[0]], z[1])
            if h and lemme(h["b"]) not in O: L.noter(h.span("b"), z[:2], "groupe", True, (ind[0], P[q-1].e)); return True
        if not r:                                                                             # « un renard non un herisson non garde le renard finalement »
            if not g or not L.D: return False
            d = L.D[-1]; O, q = L.cible(next((x for x in range(j, len(P)) if P[x].s >= g.end()), len(P)))
            if O == "it" or not d["ou_nouveau"] or d["fin"] < P[max(0, i-8)].s or not O & {lemme(w) for w in re.findall(r"[\w'-]+", cle(d["ancien"]))}: return False
            L.D.pop(); a = next((p for p in P if p.k == "V" and p.s == d["ou_ancien"][0]), None); L.morts.discard(d["ou_ancien"][0])
            L.noter(d["ou_nouveau"], d["ou_ancien"], d["nature"], True, ind); return True
        e = P[j].e; O = "it"
        if g:
            k = next((x for x in range(j, len(P)) if P[x].s >= g.end()), len(P)); O, q = L.cible(k); e = P[q-1].e
            if O != "it" and not O & r[2]: return False
        elif m and j+1 < len(P) and not L.bord(j+1):                                           # « si supprime les »
            q = j+1
            while q < len(P) and P[q].k in "WV" and P[q].x not in CONJ: q += 1
            if not {lemme(p.x) for p in P[j+1:q]} & (r[2]|{p.x for p in P if r[0] <= p.s < r[1]}): return False
            e = P[q-1].e
        L.D[:] = [d for d in L.D if not (d["nature"] == "demande" and d["fin"] >= r[0] and d["debut"] < r[1])]
        L.noter(r[:2], (P[j].s, e), "reprise", True, ind, " ".join(sorted(r[2]))); return True
    def _abandon(L, k, m, i, ind, f, dur):
        """Le verbe d'abandon va de la piece k a la place m : de quoi parle-t-il ?"""
        P = L.P; o = next((x for x in range(k, len(P)) if P[x].s >= m), len(P)); O, q = L.cible(o); e = P[q-1].e if q else m
        if O != "it":
            z = L.mention(O, k)
            if not z or not L.mentions_demande(z[2]): return False
            nv = next((x for x in range(q, len(P)) if P[x].k != "P"), None); N = None; b = None
            if nv is not None:                                                                # « laisse tomber le bleu, mets du rouge »
                b = L.suite(nv) if P[nv].x not in S("because parce car on he she il elle") else None; a = next((p for p in P if p.k == "V" and z[0] <= p.s < z[1]), None)
                if b is not None and a is not None and accord(a, P[b], True) >= 4 and a.nat != "quantite" and not meme(a, P[b]) and P[b].nat != "nom": N = (P[b].s, P[b].fin); L.morts.add(a.s)
            L.noter(z[:2], N, "demande" if not N else P[b].nat, f >= 1 or not dur, (min(ind[0], P[k].s), e), " ".join(sorted(O))); return True
        c, d, dem = L.morceau(i)
        if d <= c: return False
        seul = all(P[x].k in "WV" and P[x].x not in S("est sont is are") for x in range(c, d)) and P[c].x in DETS and d-c <= 6      # « the desk ad, actually skip it »
        if not dem and not seul: return False
        L.noter((P[c].s, P[d-1].e), None, "demande", (dem or seul) and i-d <= 3 and not any(P[x].x in ("et", "and", ",") for x in range(c, d)) and (not dur or bool(re.match(r"laisse|never|nvm|oublie|forget|zappe|on ", P[k].x))), (min(ind[0], P[k].s), e)); return True
    def jeter(L, i, j, f, ind):
        P = L.P
        if j >= len(P): return False
        s = P[j].s; k = j
        while k < len(P) and P[k].x in ("on", "tu", "peux", "can", "you", "let's", "just", "juste", "we", "je"): k += 1
        if k >= len(P): return False
        m = JETTE.match(L.t, s) or JETTE.match(L.t, P[k].s) or RETIRE.match(L.t, P[k].s)
        if m and f >= 1: return L._abandon(k, m.end(), i, ind, f, False)
        m = re.match(r"(?:plus |surtout )?(?:pas de |pas d'|no more |no (?!one\b)|aucune? |without (?:the |a )?|sans |not the |pas (?:le |la |les |l')|(?:don't|dont|do not|never) \w+ (?:the |my |a |any )?|(?:ne |n')?\w+ (?:surtout )?pas (?:de |d'|le |la |les |l'|mon |ma |mes ))", L.t[s:])      # « deep voice, no, no voice »
        if m and f >= 1:
            o = next((x for x in range(j, len(P)) if P[x].s >= s+m.end()), len(P)); O, q = L.cible(o)
            if O != "it":
                z = L.mention(O, i)
                if z and L.mentions_demande(z[2]):
                    if re.match(r"(?:not |pas l)", m[0]) and L.pas_x_y(i, j, f, ind): return True
                    apres = any(lemme(p.x) in O and P[p.i-1].x not in ("no", "pas", "de", "d'", "the", "le", "la", "les") for p in P[q:q+9])      # « wait no moonlight, yeah moonlight » : pas une annulation
                    L.noter(z[:2], (P[j].s, P[q-1].e), "demande", not apres and not re.match(r"(?:don't|do not|never|ne |n')\W*(?:write|say|type|ecri|dis|note)", m[0]), ind, " ".join(sorted(O))); return True
        return False
    def jeter_seul(L):
        """Sans marqueur : « scratch the arrow », « nvm ». Le verbe doit ouvrir un morceau, et l'objet avoir deja ete demande."""
        P = L.P
        for k, p in enumerate(P):
            if p.k != "W" or not k or not (P[k-1].k in "PM" or P[k-1].x in ("et", "and", "mais", "but")): continue
            m = JETTE.match(L.t, p.s)
            if not m or re.match(r"\s*(?:pas|jamais|to |how|que |quand)\b", L.t[m.end():]) or any(d["debut"] <= p.s < d["fin"] for d in L.D): continue
            i = k
            while i and P[i-1].k == "P": i -= 1
            r = [x for x in P[max(0, k-2):k] if x.k == "M"]; nu = L.cible(next((x for x in range(k, len(P)) if P[x].s >= m.end()), len(P)))[0] == "it"
            if nu and re.match(r"(?:skip|scratch|lose)", m[0]) and not re.match(r" (?:it|that|them)", L.t[m.end():]): continue
            L._abandon(k, m.end(), i, (p.s, m.end()), 1 if r or nu or not re.match("don't|i don't|je|veux|pas|plus|c'est", m[0]) else 0, True)
            suite = next((x for x in range(k+1, min(len(P), k+9)) if P[x].k == "M"), None)
            if suite is None:                                                                 # « ... le bleu, si garde le » sans marqueur
                q = next((x for x in range(k+1, min(len(P), k+9)) if P[x].x == "si" and P[x-1].k == "P"), None)
                if q: L.reprise(q, q, 1, (P[q].s, P[q].e))
    def pas_x_y(L, i, j, f, ind):
        """« annule enfin non pas annule decale », « rouge, enfin pas rouge, bordeaux », « not tuesday, thursday »."""
        P = L.P
        if j >= len(P) or P[j].x not in ("pas", "not"): return False
        k = j+1
        while k < len(P) and P[k].x in DETS|PREP: k += 1
        if k >= len(P) or P[k].k not in "WV" or P[k].k == "W" and P[k].x in VIDES: return False
        w = lemme(P[k].x); a = next((p for p in reversed(P[max(0, i-22):i]) if p.k in "WV" and (lemme(p.x) == w or p.k == "V" and P[k].k == "V" and meme(p, P[k]))), None)
        if not a: return False
        q = k+1; z = a.i+1
        while q < len(P) and z < i and P[q].x == P[z].x and P[q].k == "W" and P[k].k == "W": q += 1; z += 1      # « full caps, nan pas full caps »
        if z > a.i+1 and (q >= len(P) or L.bord(q) and not (P[q].x == "," and q+1 < len(P) and P[q+1].x not in SUJETS|LIENS) or P[q].x in SUJETS): L.noter((a.s, P[z-1].e), None, "demande", f >= 1.5, ind); return True
        while q < len(P) and (P[q].k == "P" and P[q].x in ",….-" or P[q].k == "M" or P[q].x in DETS|PREP|S("mais but c'est it's juste just plutot")): q += 1
        if q >= len(P): return False
        b = P[q]
        if P[k].k == "V":
            v = L.suite(k+1, 9)
            if v is None or accord(P[k], P[v], True) < 3:
                if P[v if v is not None else k].x == P[k].x: return False
                L.noter((a.s, a.e), None, a.nat, False, ind); return True
            L.valeur(a, P[v], f >= 1, ind); return True
        if b.k != "W" or b.x in VIDES: return False
        L.noter((a.s, a.e), (b.s, b.e), "mot", (f >= 1.5 or a.x[-2:] == b.x[-2:]) and q-k <= 3, ind); return True
    def mauvais(L, i, j, f, ind):
        """« mardi... ah mais mardi c'est ferie, jeudi alors » : la valeur est redite avec ce qui cloche, une autre suit."""
        P = L.P; k = L.suite(j, 3)
        if k is None and j < len(P) and MAUVAIS.match(L.t, P[j].s) and i and f < 3:                       # « 40, hmm c'est trop, 35 »
            a = next((P[x] for x in range(i-1, max(-1, i-7), -1) if P[x].k == "V"), None); de = j
        elif k is not None: a = next((p for p in reversed(P[:i]) if p.k == "V" and p.val == P[k].val and p.nat == P[k].nat), None); de = k+1
        else: return False
        if not a and k is not None and de < len(P) and DESSERT.match(L.t, P[de].s) and f >= 1.5: a = P[k]              # « on repousse au 14, enfin le 14 ... », ou une premiere mention
        if not a or de >= len(P): return False
        ds = de > j and not MAUVAIS.match(L.t, P[de].s) and DESSERT.match(L.t, P[de].s)
        if de > j and not ds and not MAUVAIS.match(L.t, P[de].s): return False
        for q in range(de, min(len(P), de+22)):
            if P[q].k == "V" and accord(a, P[q], False) >= 3 and not meme(a, P[q]) and P[q-1].x not in ("et", "and"):
                if ds:
                    if P[q].s < ds.end(): continue
                    if P[q].nat != a.nat and q+1 < len(P) and P[q+1].k == "V" and P[q+1].nat == a.nat: q += 1
                    if len(re.findall(r"\w+", L.t[ds.end():P[q].s])) > 4: return False
                    if a.nat != "jour" or P[k] is not a: L.valeur(a, P[q], P[q].nat == a.nat, (ind[0], ds.end())); return True
                    return False
                deb = q
                while deb > de and P[deb-1].k != "P": deb -= 1
                pre = L.t[P[deb].s:P[q].s]; ap = L.t[P[q].fin:P[q].fin+14]
                if deb == de or re.search(r"\b(?:pas|not|et|and|que|than)\b", pre) or not (L.bord(q+1) or P[q].fin > P[q].e or q+1 < len(P) and P[q+1].k == "V" or re.match(r" (?:alors|then|it|them|instead|plutot|donc|c'est|is|it is|works|ca|pour|for|at|a|max|maximum|please|stp|si|if|avec|with)\b", ap)): return False
                L.valeur(a, P[q], P[q].nat == a.nat or P[q].nat in ("nombre", "duree"), (ind[0] if ind else P[de].s, P[q-1].e)); return True
        return False
    def mauvais_seul(L):
        P = L.P
        for k in range(1, len(P)-3):
            if P[k].k == "P" and P[k].x in ",.…" and P[k+1].k == "W" and P[k-1].e and any(p.k == "V" and p.fin >= P[k-1].e and p.s not in L.morts for p in P[max(0, k-4):k]) and re.match(r"(?:mais |but |non )?(?:c'est|it's|that's|ca fait) (?:un peu |way |a bit |beaucoup )?(?:trop|pas assez|too|not enough)|(?:trop|too) \w+,", L.t[P[k+1].s:]): L.mauvais(k, k+1, 1, (P[k+1].s, P[k+1].e))
    def retour(L, i, j, f, ind):
        """« level twenty. or was it twenty five? nah twenty » : on revient a la premiere valeur."""
        P = L.P; k = L.suite(j, 3)
        if k is None or f < 1.5 or P[k].nat == "nom": return False
        b = P[k]; d = [p for p in P[max(0, i-30):i] if p.k == "V" and accord(p, b, True) >= 3]
        if len(d) >= 2 and not meme(d[-1], b) and any(meme(p, b) for p in d[:-1]) and i-d[-1].i <= 8: L.valeur(d[-1], b, True, ind); return True
        return False
    def aligner(L, i, j, f, K, ind):
        """Sans valeur typee : la suite recommence comme le debut (« open on the explosion, no, open on the quiet part », « un chat non un chien »)."""
        P = L.P; n = len(P); e = j
        while e < n and P[e].k in "WV" and e-j < 9 and not (e > j and P[e].x in CONJ|S("pour for avec with sans without because c'est it's its c") and not (e-j < 3 and P[j].x not in DETS|PREP and any(P[x].x == P[j].x and x+e-j < i and P[x+e-j].x == P[e].x for x in range(max(0, i-14), i)))): e += 1
        d = i
        while d > 0 and P[d-1].k in "PM" and i-d < 2: d -= 1
        if e == j or d == 0: return False
        if P[j].x == "\x02":                                                                    # « appelle-le "Nova", non attends, "Orbit" »
            if P[d-1].x == "\x02": L.noter((P[d-1].s, P[d-1].e), (P[j].s, P[j].e), "nom", f >= 2, ind); return True
            return False
        if K <= {"alt", "hes"} and not {p.x for p in P[i:j]} & {"ou plutot", "or rather", "ou mieux", "or better", "enfin", "finalement"}: return False      # « le piano, plutot le soir »
        G = P[j:e]; deb = d
        while deb > 0 and P[deb-1].k != "P" and d-deb < 14: deb -= 1
        if any(p.k == "V" and p.nat in ("jour", "moment", "heure", "date", "mois") for p in G) and not any(p.k == "V" and p.nat in ("jour", "moment", "heure", "date", "mois") for p in P[deb:d]): return False
        if P[j].x in S("pas not je i on we he she il elle tu you c'est it's that's that ca ce this ne if si my-god") and not (P[j].x in ("je", "i", "on", "we") and any(p.x == G[min(1, len(G)-1)].x for p in P[deb:d])): return False
        if not re.search(r"[a-z]", G[0].x): return False
        cl = lambda w: next((s for s in (INDEF_FR, INDEF_EN, DEF, POSS, DEMO) if w in s), frozenset([w]))
        av = next((x for x in range(d-1, deb-1, -1) if P[x].x == G[0].x and G[0].x not in DETS|PREP), None)
        if av is not None:                                                                    # le meme verbe recommence
            q = 0
            while q < len(G) and av+q < d and P[av+q].x == G[q].x: q += 1
            if q >= len(G) or av+q >= d or d-av-q > 7 or G[q].x in BE or P[av+q].x in BE: return False
            if P[av+q-1].x in DETS and q: q -= 1
            L.noter((P[av+q].s, P[d-1].e), (G[q].s, G[-1].e), "groupe", f >= 2 and len(G)-q <= 7, ind); return True
        if len(G) >= 2 and G[1].x == P[d-1].x and G[0].x not in VIDES and d > 1 and P[d-2].k == "W" and P[d-2].x not in VIDES and P[d-2].x != G[0].x and f >= 2 and len(G[1].x) > 2:
            L.noter((P[d-2].s, P[d-1].e), (G[0].s, G[1].e), "mot", True, ind); return True
        if G[0].x in DETS|PREP and len(G) >= 2:
            if G[1].x in S("fait effet vrai plus tout moins cas") or len(G) > 7: return False
            nq = next((p for p in P[max(deb, d-5):d] if p.k == "V" and p.nat == "quantite" and p.obj & {lemme(g.x) for g in G}), None)
            if nq and G[0].x in INDEF: L.noter((nq.s, nq.fin), (G[0].s, G[-1].e), "quantite", False, ind); return True      # « deux lits, non un grand lit »
            av = next((x for x in range(d-1, max(deb-1, d-9), -1) if P[x].x in cl(G[0].x)), None)
            fin = e >= n or P[e].k in "PM" or P[e].x in CONJ|S("pour for avec with sans without")
            if av is None or av == d-1:
                if "pdn" in K or "str" in K:                                                  # « place du marche non pardon sur le parking »
                    av = d-1
                    while av > deb and d-av < 4 and P[av-1].k == "W": av -= 1
                    L.noter((P[av].s, P[d-1].e), (G[0].s, G[-1].e), "groupe", False, ind); return True
                return False
            if av and P[av-1].k == "W" and P[av-1].x in PREP and G[0].x in PREP and P[av-1].x == G[0].x: av -= 1
            if any(p.x in CONJ for p in P[av:d]):
                if G[0].x in INDEF_FR|{"a", "an"} and f >= 2 and fin and len(G) <= 3 and P[av+2].x in ("qui", "that", "who"): L.noter((P[av].s, P[d-1].e), (G[0].s, G[-1].e), "groupe", False, ind); return True
                return False
            verbe = any(p.k == "W" and (p.x in BE|SUJETS or _VERBE(p.x)) for p in G[1:]) or any(p.x in BE for p in P[av:d])
            if verbe: return False
            L.noter((P[av].s, P[d-1].e), (G[0].s, G[-1].e), "groupe", f >= 2 and fin and d-av <= 5 and (G[0].x not in ("de", "a", "to", "du", "d'") or G[0].x == "a" and P[av].x in INDEF_EN and L.lang != "fr" or G[0].x == "a" and bool(re.search(r"\b(?:the|give|make|my|with|and|want|i|me)\b", L.t))), ind); return True
        if len(G) <= 2 and not (P[j-1].k == "P" and P[j-1].x in ".!\n") and P[d-1].k in "WV" and G[0].x not in VIDES and not _VERBE(G[0].x) and P[d-1].x not in VIDES and f >= 2 and d-1 > 0 and not (P[d-1].k == "V" and P[d-1].nat != "nom") and P[d-1].x != G[0].x and (P[d-2].x in PREP|DETS or P[d-2].k == "P" or i == d and P[d-2].k == "W" and d > 2 and P[d-3].x in DETS and L.bord(e)) and G[0].x not in S("focus stop pourri nul moche bof mauvais bad ugly lame serieux seriously really vraiment tant dommage laisse regarde look listen ecoute"):      # un mot nu contre un mot nu
            L.noter((P[d-1].s, P[d-1].e), (G[0].s, G[-1].e), "mot", len(G) == 1 and "str" in K and i == d and P[d-2].x in DETS, ind); return True
        return False
    def apres_raison(L, i, j, f, ind):
        """« les hoodies a 55, non le fournisseur a augmente, 62 » : la raison d'abord, la valeur ensuite."""
        P = L.P
        if j >= len(P) or P[j].x not in DETS|SUJETS|S("c'est it's that's there's y'a parce because y"): return False
        for q in range(j+1, min(len(P)-0, j+12)):
            if P[q].k == "V" and P[q].nat != "nom":
                if P[q-1].x in ",…." or P[q-2].x in ",…." and P[q-1].x in LIENS:
                    r = L.t[P[j].s:P[q].s]; ap = L.bord(next((x for x in range(q+1, len(P)) if P[x].s >= P[q].fin), len(P)))
                    ap = ap or any(P[x].k == "V" and P[x].nat == P[q].nat and P[x+1].x == P[q+1].x for x in range(max(0, i-9), i-1))      # « left wall ... right wall »
                    if ap and not re.search(r"\b(?:pas|not)\b", r[-12:]): return L.remplacer(i, q, 2, ind)
                elif re.search(r"\b(?:dit|veut|prefere|says|said|wants|prefers) (?:du |de |en |le |la |a )?$", L.t[P[j].s:P[q].s]): return L.remplacer(i, q, 2, ind)      # « rouge, non le chat dit violet »
            if P[q].x in "?\n;": return False
        return False
    def objet(L, i, j, f, ind):
        """« le bouton en vert, le titre en gris. non le bouton plutot en bleu » : la chose est renommee, sa valeur change."""
        P = L.P; q = j; n = len(P)
        while q < n and q-j < 4 and P[q].k == "W" and P[q].x in LIENS|{"aussi"}: q += 1
        if q >= n or P[q].k != "W" or P[q].x in VIDES or len(P[q].x) < 4: return False
        w = lemme(P[q].x); b = next((x for x in range(q+1, min(n, q+7)) if P[x].k == "V" or P[x].k == "P" or P[x].x in ("pas", "not", "et", "and")), None)
        if b is None or P[b].k != "V" or P[b].nat == "nom": return False
        for m in range(i-1, max(-1, i-40), -1):
            if P[m].k == "W" and lemme(P[m].x) == w:
                a = next((x for x in range(m+1, min(i, m+7)) if P[x].k == "V" or P[x].k == "P"), None)
                if a is not None and P[a].k == "V" and accord(P[a], P[b], True) >= 3 and not meme(P[a], P[b]): L.valeur(P[a], P[b], f >= 1.5, ind); return True
                return False
        return False
    def deteste(L, i, j, f, ind):
        """« un gateau au chocolat, non elle deteste le chocolat, citron »."""
        P = L.P; m = re.match(r"(?:mais |but )?(?:\w+ )?(?:il|elle|je|on|ils|elles|he|she|they|i|we|\w+)(?: est| is| are| sont| suis)? (?:n'|ne )?(?:hates?|detestent?|aiment? pas|can't have|doesn't like|don't like|allergi\w+(?: to| aux?| a)?) (?:le |la |les |l'|the |ca |au )?(?P<x>[\w-]{3,}),? (?:donc |alors |so |plutot |mets |make it )?(?:au |a la |a l'|du |de la |le |la )?(?P<y>[\w-]{3,})(?= *(?:$|[,.!;\n]))", L.t[P[j].s:] if j < len(P) else "")
        a = m and next((p for p in reversed(P[max(0, i-15):i]) if p.k in "WV" and lemme(p.x) == lemme(m["x"])), None)
        if not a or m["y"] in VIDES: return False
        L.noter((a.s, a.e), (P[j].s+m.start("y"), P[j].s+m.end("y")), "mot", True, ind); return True
    def idee(L, i, j, f, ind):
        """« et si on mettait des zombies. non c'est nul » : une idee lancee puis jetee."""
        P = L.P; d = i
        while d > 0 and P[d-1].k in "PM": d -= 1
        c = L.phrase(d)
        while c < d and (P[c].k in "PM" or P[c].x in CONJ-{"si"}|S("new idea nouvelle idee")): c += 1
        if c >= d or not re.match(r"(?:et )?(?:what if|si on|si tu|how about|what about|pourquoi pas|imagine|on pourrait|we could|maybe we|peut[- ]etre qu)", L.t[P[c].s:]): return False
        if not re.match(r"[\s,.!]*(?:(?:non|no|nan|nah)[\s,.!]+)*(?:c'est|that's|thats|it's|trop|too|bad|mauvaise|laisse|forget|oublie|bof|nul|stupid)", L.t[ind[1]:]) and j < len(P) and P[j-1].k != "P": return False
        L.noter((P[c].s, P[d-1].e), None, "demande", True, ind); return True
    def rien(L, i, j, f, K, ind):
        """« ajoute un bouton. en fait non. » : la charniere ferme la porte, sans rien proposer."""
        P = L.P
        if "non" not in K or not K & {"ret", "att", "alt", "str"} or f < 2.5: return False
        if not L.bord(j) and P[j-1].k != "P": return False
        c, d, dem = L.morceau(i)
        if not dem or d <= c or i-d > 2: return False
        N = None; q = j
        if j < len(P) and P[j].x in ("que", "qu'", "that", "to"):                             # « dis que je rentre pas pour noel, attends non, que je rentre le 26 » : seule la fin change
            a = next((x for x in range(d-1, c, -1) if P[x].x == P[j].x), None)
            while q < len(P) and (P[q].k in "WV") and (q < j+2 or P[q].x not in ("et", "and")): q += 1
            if a and q > j+1: L.noter((P[a].s, P[d-1].e), (P[j].s, P[q-1].e), "groupe", True, ind); return True
            return False
        net = j >= len(P) or P[j-1].k == "P" and P[j-1].x in ".!\n…" or _VERBE(P[j].x) or P[j].x in CONJ|POLI|{"juste", "just", "seulement", "only"}
        if j < len(P) and P[j-1].x in ",…" and (P[j].x == "\x02" or P[j].x not in SUJETS|VIDES and L.bord(j+1)): N = (P[j].s, P[j].e)      # « ajoute des confettis. non attends, des ballons »
        elif j < len(P) and _VERBE(P[j].x) and P[j-1].x != ".":
            while q < len(P) and P[q].k in "WV" and P[q].x not in CONJ: q += 1
            N = (P[j].s, P[q-1].e)
        L.noter((P[c].s, P[d-1].e), N, "demande", net and N is None and not any(P[x].x in ("et", "and") for x in range(c, d)) and (j >= len(P) or not re.match(r"(?:c'est|it's|that's|i|je)\b", L.t[P[j].s:])), ind); return True
    def contraste(L):
        """« 6 pas 5 », « 5 et pas 6 », « pas 5 mais 3 », « Karim qui conduit, pas Stephane »."""
        P = L.P
        for m in re.finditer(r"\b(?:c'est|it's|it is) (?:pas |not )?(?P<b>[\w-]{3,}) (?:qui|who|that) [^.,!?\n]{2,45}?,? (?:et |and )?(?:pas|not) (?P<a>[\w-]{3,})(?= |$|[.,!?\n])", L.t):      # « c'est karim qui conduit, pas stephane » : sans majuscule, la tournure suffit
            if m["a"] not in VIDES and m["b"] not in VIDES and m["a"] != m["b"] and m["a"] not in FAM and not L.t[m.end():].startswith((" qui", " who")) and re.search(r",? (?:et |and )?(?:pas|not) $", L.t[:m.start("a")]) and (", " in m[0] or re.match(r" et| and", L.t[m.start("a")-8:])): L.noter(m.span("a"), m.span("b"), "nom", True, (m.start("a")-4, m.start("a")-1))
        com = bool(re.search(r"\b(?:dis[- ]lui|dis[- ]leur|dis que|demande[- ]lui|preven\w+|previens|msg|message|mail|email|sms|annonce|tell (?:him|her|them|my)|let (?:him|her|them)|letter|lettre|post)\b", L.t))
        for k, p in enumerate(P):
            if p.k != "W" or p.x not in ("pas", "not") and not (p.x == "non" and k and P[k-1].x == "et"): continue
            v = k+1
            while v < len(P) and v-k < 4 and P[v].x in DETS|PREP: v += 1
            if v >= len(P) or P[v].k != "V" or P[v].s in L.morts or P[v].s in L.pris: continue
            y = v+1+(v+1 < len(P) and P[v+1].x in PREP and P[v+1].x == P[v-1].x)              # « pas a 8h a 9h », « pas lundi mardi »
            if y < len(P) and P[y].k == "V" and P[y].nat == P[v].nat and P[v].nat in ("jour", "heure", "mois", "date", "couleur", "place") and not meme(P[y], P[v]) and L.bord(y+1) and not (y+1 < len(P) and P[y+1].x in ("et", "and", "ni", "ou", "or", "nor")): L.valeur(P[v], P[y], True, (p.s, p.e)); continue
            a = P[v]; bas = L.t[a.fin:a.fin+12]; av = L.t[max(0, p.s-14):p.s]
            if re.match(r",? (?:de plus|non plus|more|mais aussi|only|either|par)\b", bas) or re.search(r"\b(?:pourquoi|why|si|if|c'est|est|is|sont|are|suis|sait|sais|know|ou|or|surtout|n'est) $", av) and not re.match(r",? (?:mais|but|c'est|it's)", bas): continue
            avant = next((x for x in range(k-1, max(-1, k-9), -1) if P[x].k == "V" and (P[x].nat == a.nat or "nombre" in (a.nat, P[x].nat)) and accord(P[x], a, True) >= 3 and not meme(P[x], a)), None)
            q = next((x for x in range(k, len(P)) if P[x].k == "P" and P[x].x in ".!?\n"), None)
            if q and P[q].x == "?" and re.search(r"\b(?:pourquoi|why|comment|how|est-ce|quel\w*|which|what|si|if)\b", L.t[P[L.phrase(k)].s:p.s]) or P[v-1].x in ("de", "d'") and not (avant is not None and P[avant].pre in ("de", "d'")) or P[v-1].x in DEF and not any(meme(x, a) for x in P[:k] if x.k == "V") and avant is not None: continue
            entre = L.t[P[avant].e:p.s] if avant is not None else ""
            if avant is not None and P[avant].s not in L.morts and not re.search(r"[!?\n;]|\.(?=\s)", entre) and (a.nat not in ("taille", "place") or avant >= k-3):
                b = P[avant]; clause = L.t[P[L.phrase(avant)].s:p.s]
                verbal = re.search(r"\b(?:je|tu|il|elle|on|ils|elles|j'|ne|ca|cela|nous|vous) ?(?:n'|ne |l'|y |le |la |les )?\w+ $", L.t[max(0, p.s-24):p.s]) or p.x == "not" and re.search(r"\b(?:do|does|did|is|are|was|will|can|could|would|should|may|might|i|we|you|must) $", L.t[max(0, p.s-9):p.s])
                fait = re.search(r"\b(?:marche|fonctionne|works?|working|bug\w*|ouvert\w*|open|opens|dispo\w*|available|supporte|supports?|compatible|affiche|shows?|plante|crash\w*|j'aime|i like|i love|mange\w*)\b", clause)
                if verbal or fait: continue
                deja = any(meme(x, a) for x in P[:avant] if x.k == "V"); nom = a.nat == "nom"
                ap = re.match(r"[ ,]*(?:mais|but) ", bas)
                if ap: continue
                ok = (deja or not com and not re.search(r"\b(?:mais|but|ms) $", av)) and not (nom and len(entre) > 40 and not deja) and not L.liste(b); A2, B2 = L.serie(v), L.serie(avant); L.valeur(a, b, ok, (p.s, p.e)); L.D[-1]["contraste"] = True
                if len(A2) == 2 and len(B2) >= 2 and accord(A2[1], B2[1], False) >= 4 and not meme(A2[1], B2[1]) and B2[1].i < k: L.valeur(A2[1], B2[1], ok, (p.s, p.e)); L.D[-1]["contraste"] = True      # « lundi a 9h, pas mardi a 10h »
                continue
            m = re.match(r"[^.!?\n]{0,30}?(?:,|\bmais\b|\bbut\b|\bplutot\b)", L.t[a.e:])               # « pas 5 pages mais 3 »
            if m:
                q = next((x for x in range(v+1, min(len(P), v+9)) if P[x].k == "V"), None)
                if q and P[q].s < a.e+m.end()+14 and P[q].s >= a.e+m.end() and accord(a, P[q], True) >= 3 and not meme(a, P[q]) and P[q-1].x not in ("pas", "not", "ni", "et") and P[q].x not in ("double",):
                    fort = m[0].endswith(("mais", "but", "plutot")); clos = q+1 >= len(P) or P[q+1].k == "P" or P[q].fin > P[q].e or not P[q+1].x in SUJETS
                    if clos and (fort or P[q-1].k == "P") and not any(x.x in SUJETS|S("jusqu'a max") for x in P[v+1:q]): L.valeur(a, P[q], fort or any(meme(x, a) for x in P[:k] if x.k == "V"), (p.s, p.e))
    def voulais(L):
        """« je voulais faire 25 minutes mais personne regardera, donc vise 12 minutes » : une intention passee, puis autre chose."""
        P = L.P
        for m in re.finditer(r"\b(?:(je|j'|on|i|we) ?(?:voulais|pensais|comptais|voulait|pensait|avais (?:dit|prevu|pense)|avait (?:dit|prevu)|wanted|was (?:thinking|going|gonna|planning)|were (?:thinking|going|gonna)|planned|thought|said)|(?:a la base|au depart|au debut|initialement|originally|initially|at first))\b", L.t):
            a = next((p for p in P if p.k == "V" and p.s >= m.end() and p.nat != "nom"), None)
            if not a or a.s-m.end() > 45 or a.s in L.morts or re.search(r"[.!?\n]", L.t[m.end():a.s]): continue
            c = re.compile(r"\b(?:mais|but|donc|so|now|maintenant|finalement|du coup)\b").search(L.t, a.e, min(len(L.t), a.e+110))
            if not c: continue
            b = next((p for p in P if p.k == "V" and p.s >= c.end() and accord(a, p, False) >= 3 and not (p.i+1 < len(P) and P[p.i+1].x in BE|{"qui", "who", "that"})), None)
            if not b or b.s-c.end() > 80 or meme(a, b) or re.search(r"[?\n]|\b(?:pas|not|depuis|since|ou|or)\b", L.t[c.end():b.s][-14:]) or b.s in L.pris: continue
            if a.nat == "quantite" and not a.obj & b.obj and b.obj: continue
            if b.nat == "nombre" and a.nat != "nombre" and (b.i and P[b.i-1].x not in PREP|DEF|ORDRES|S("vise fait dit max plutot") or re.search(r"\ben (?:a|ai|avait) $", L.t[:b.s][-9:])): continue
            net = a.nat == b.nat and a.u == b.u and L.t[c.end():b.s].count(".") == 0
            L.valeur(a, b, bool(m[1]) and net and bool(re.search(r"\b(?:vise|mets|fais|prends|on (?:part|fait|dit|va|reste|prend|sera|est)|en fait|let's|make|aim|go|donc|so|plutot|finalement|c'est|je (?:veux|prefere|vais)|i(?:'d| want| need| prefer))\b", L.t[c.start():b.s])), (m.start(), m.end()))
    def avis_autre(L):
        """« il pense que 40 c'est trop mais je maintiens » : on garde 40. « mon pote dit 30 mais je reste sur 40 » : 30 tombe."""
        P = L.P; T = L.t
        for m in re.finditer(r"\b(?:il|elle|ils|elles|on me|he|she|they|(?:mon|ma|mes|my|le|la|les|the) [\w-]+(?: [\w-]+)?|[a-z]{3,}) (?:me |m')?(?:pense(?:nt)?|trouve(?:nt)?|dit|disent|veut|veulent|propose(?:nt)?|conseille(?:nt)?|thinks?|says?|said|wants?|suggests?|finds?|reckons?|prefere)\b", T):
            a = next((p for p in P if p.k == "V" and p.s >= m.end() and p.nat != "nom"), None)
            if not a or a.s-m.end() > 30 or re.search(r"[.!?\n]", T[m.end():a.s]): continue
            x = re.compile(r"[^.!?\n]{0,60}?(?:[,. ]+(?:mais|but|me(?= moi)|ms)(?: non| no| moi| nan)?,?|[,.] *(?:moi|me|perso|personally|non|nah),?) (?P<g>(?:je|j|on|i|we|i'm|im|we're|moi je) ?(?:(?:le |la |les |'m |am )?(?:maintiens?|garde|reste|tiens|keep(?:ing)?|stand|stick(?:ing)?|insiste|m'en fous|staying|veux|prefere|want|prefer|dis|say|vais|going)))\b(?P<r>[^.!?\n]{0,30})").match(T, a.e)
            if not x: continue
            b = next((p for p in P if p.k == "V" and p.s >= x.end("g") and p.s < x.end("r") and accord(a, p, False) >= 3), None); g = (x.start("g"), x.end("g"))
            avant = next((p for p in P if p.k == "V" and p.s < m.start() and accord(a, p, False) >= 3), None); jug = MAUVAIS.search(T, a.e, x.start("g"))
            if b is not None and meme(a, b): b = None                                         # « i'm keeping it at 200 »
            tenir = re.search(r"maint|garde|reste|tien|keep|stand|stick|insist|fous|stay", x["g"])
            if b is not None and not meme(a, b): L.valeur(a, b, True, g); L.D[-1]["autre"] = True
            elif b is None and tenir and jug: L.noter((m.start(), m.start()+len(re.split(r"[,. ]+(?:mais|but|ms|moi|me|perso|personally|non|nah)\b", T[m.start():x.start("g")])[0])), (a.s, a.fin), "maintien", True, g); L.pris.add(a.s)
            elif b is None and tenir and avant and not meme(a, avant): L.valeur(a, avant, True, g); L.D[-1]["autre"] = True
    def pas_dit(L):
        """« j'ai pas dit supprime les photos, j'ai dit supprime les doublons »."""
        for m in re.finditer(r"(?:j'ai (?:pas|jamais) dit|je t'ai pas (?:dit|demande)|i (?:didn't|never|did not) (?:say|said|ask(?:ed)?(?: for)?)) (?:de |que )?(?P<a>[^.!?\n]{3,70}?)[,.;]+ *(?:(?:mais|but|non|no)[ ,]+)?(?:j'ai dit|je t'ai (?:dit|demande)|i said|i asked(?: for)?) (?:de |que )?(?P<b>[^.!?\n,]{3,80})", L.t):
            L.noter(m.span("a"), m.span("b"), "demande", True, (m.start(), m.start("a")))
    def recap(L):
        """« bref dimanche », « donc jeudi 18h » : le resume a le dernier mot, si on sait de quoi il parle."""
        P = L.P
        for k in range(1, len(P)):
            if not (P[k-1].k == "P" and P[k-1].x in ".!?\n…," or P[k].x == "bref"): continue
            m = RECAP.match(L.t, P[k].s)
            if not m: continue
            q = next((x for x in range(k, len(P)) if P[x].s >= m.end()), len(P)); e = q
            while e < len(P) and P[e].x not in ".!?\n" : e += 1
            v1 = next((x for x in range(q, e) if P[x].k == "V"), e); e = next((x for x in range(v1, e) if P[x].x == ","), e)
            C = P[q:e]; plein = [p for p in C if p.k == "W" and p.x not in VIDES]
            if not C or len(plein) > 2 or any(p.x in ("pas", "not", "si", "if", "?") for p in C) or e < len(P) and P[e].x == "?" or k and m[0] in ("so", "donc") and P[k-1].x == ",": continue
            for b in [p for p in C if p.k == "V" and p.nat != "nom" and p.s not in L.pris and p.s not in L.morts]:
                A = [p for p in P[:k] if p.k == "V" and p.s not in L.morts and accord(p, b, False) >= 4 and p.nat == b.nat]
                if A and not any(meme(p, b) for p in A) and len({p.val for p in A}) == 1 and not b.nat == "nombre" and all(lemme(p.x) in {lemme(z.x) for z in P[:k]} for p in plein): L.valeur(A[-1], b, len(plein) == 0 and m[0] not in ("so", "donc"), (P[k].s, m.end()))
                elif len({p.val for p in A}) > 1 and any(meme(p, b) for p in A) and not plein and len({p.val for p in A}) == 2 and "ou" in {z.x for z in P[A[0].i:A[-1].i]}|({"ou"} if "or" in {z.x for z in P[A[0].i:A[-1].i]} else set()):      # « mardi ou jeudi ? bref jeudi »
                    a = next(p for p in A if not meme(p, b)); L.valeur(a, b, True, (P[k].s, m.end()))
    def deja_vu(L, s, e): return any(d["debut"] < e and s < d["fin"] for d in L.D)
    def jeter_apres(L):
        """L'objet d'abord, l'abandon ensuite : « la baisse de loyer laisse », « la reservation en ligne on oublie ». Et « laisse le mail a Julien, je lui ai deja dit »."""
        for m in _OBJ_JETTE.finditer(L.t):
            O = {lemme(w) for w in re.findall(r"[\w-]+", m["o"]) if w not in VIDES and len(w) > 2}
            i = next((p.i for p in L.P if p.s >= m.start("o")), 0)
            if not O or L.deja_vu(*m.span()): continue
            z = L.mention(frozenset(O), i)
            if z and L.mentions_demande(z[2]): L.noter(z[:2], None, "demande", True, m.span(), " ".join(sorted(O)))
        for m in _LAISSE_FAIT.finditer(L.t):
            if not L.deja_vu(*m.span()): L.noter(m.span("o"), None, "demande", True, m.span())
    def permis(L):
        """Un interdit leve : « pas en anglais. bon en anglais ca passe »."""
        for m in _PERMIS.finditer(L.t):
            w = lemme(m["x"]); i = next((p.i for p in L.P if p.s >= m.start("x")), 0)
            if m["x"] in VIDES or L.deja_vu(*m.span("x")): continue
            a = next((x for x in re.finditer(r"\b(?:pas (?:trop )?(?:en |de |d'|du |la |le |les )?|sans |no |not (?:in )?|without )([\w-]{3,})", L.t[:m.start()]) if lemme(x[1]) == w), None)
            if a: L.noter(a.span(), (m.start("x"), m.end()), "reprise", True, m.span(), w)
    def consequence(L):
        """Un probleme, puis ce qu'on fait a la place : « Rome mais c'est trop cher, du coup Naples », « 15h j'ai dentiste, donc 17h »."""
        P = L.P; T = L.t
        for m in _DONC.finditer(T):
            k = next((p.i for p in P if p.s >= m.end()), None)
            if k is None: continue
            d0 = max(0, m.start()-130); q = L.suite(k, 5)
            if q is not None and P[q].s not in L.pris and P[q].s not in L.morts and not re.search(r"\b(?:pas|not)\b", T[m.end():P[q].s]):
                b = P[q]; A = [p for p in P[:k] if p.k == "V" and p.s >= d0 and p.s not in L.morts and accord(p, b, False) >= 4 and p.nat == b.nat and not meme(p, b) and (p.nat != "quantite" or p.obj & b.obj)]
                if A and len({p.val for p in A}) == 1:
                    a, z = A[0], A[-1]; r = T[z.e:m.start()]
                    if len(re.findall(r"[.!?\n]", r)) > 1 or len(r) > 75: continue
                    redit = z is not a and re.match(r" ?(?:'s|is|was|est|sera|c'est|c |j|i |i'|je |on |il |elle |we |my |y'?a|mon |ma |the |ya )", r) or z is not a and re.match(r" (?:le |la |les |l')", r) and _PROBLEME.search(r)
                    juge_ = a.nat == "nom" and re.match(r"[ ,]*(?:mais|but|\.)", r) and a.pre == b.pre and _PROBLEME.search(r) or z is a and re.match(r"[ ,]*(?:mais|but) ", r) and _PROBLEME.search(r)
                    if (redit or juge_) and L.bord(next((x for x in range(q+1, len(P)) if P[x].s >= b.fin), len(P))): L.valeur(a, b, True, m.span())
                    continue
        for m in _REDIT.finditer(T):                                                          # un lieu, une chose : redit avec ce qui cloche, puis son remplacant
            O = {lemme(w) for w in re.findall(r"[\w-]+", m["g"]) if w not in VIDES and len(w) > 2}
            if not O or L.deja_vu(*m.span()) or not _PROBLEME.search(m["r"]): continue
            if re.search(r"\b(?:pas|not|et|and)\b", m["b"]) : continue
            i = next((p.i for p in P if p.s >= m.start("g")), 0); z = L.mention(frozenset(O), i)
            if z and T[z[0]:z[1]] and all(any(lemme(w) == o for w in re.findall(r"[\w-]+", T[z[0]:z[1]])) for o in O) and L.mentions_demande(z[2]):
                g = T.rfind(m["g"], 0, m.start("g")); L.noter((g, g+len(m["g"])) if g >= 0 else z[:2], m.span("b"), "groupe", True, m.span("r"))
        for m in re.finditer(r"\b(?:mais|but) (?:c'etait|c'?etai[ts]?|cetai[ts]?|that was|it was|thats) [^.!?\n]{3,60}?[,.] *(?:sans|without|now|la|maintenant)\b[^.,!?\n]{0,25}? (?:c'est|c|ce|on est|on sera|it's|its|we're|we are) (?=\d)", T):      # « 15 mais c'etait avec les profs, sans eux c'est 12 »
            a = next((p for p in reversed(P) if p.k == "V" and p.e <= m.start() and m.start()-p.fin < 25 and p.nat in ("quantite", "nombre", "argent")), None); b = next((p for p in P if p.s >= m.end()-1 and p.k == "V"), None)
            if a and b and a.s not in L.morts and b.s not in L.pris and not meme(a, b): L.valeur(a, b, True, m.span())
        for m in re.finditer(r"\b(?:dit|dis|veut|pense|says?|said|wants?) (?:que |that )?", T):       # « mon frere dit 3 jours c'est nul faut 5, il a raison »
            a = next((p for p in P if p.k == "V" and m.end() <= p.s <= m.end()+3), None)
            x = a and re.compile(r"[^.!?\n,]{0,25}?,? ?(?:c'est|c|ce|it's|its|that's|thats) (?:trop |too )?(?:nul|pas assez|trop court|short|peu|not enough|trop peu|naze)[ ,]*(?:il |we |on |you )?(?:faut|need|mets|fais|prends) (?=\d)").match(T, a.e)
            b = x and next((p for p in P if p.k == "V" and p.s >= x.end()), None)
            if b and a.s not in L.morts and b.s not in L.pris and accord(a, b, True) >= 3 and not meme(a, b): L.valeur(a, b, True, x.span())
    def ordre(L):
        """La correction donnee comme un ordre : « 500 words. make it 800 ». Un oubli qui change le compte. Un souvenir corrige. « Y is better »."""
        P = L.P; T = L.t
        def paire(m, fort):                                                                   # la valeur qui finit la tournure et la precedente de meme nature
            b = next((p for p in P if p.k == "V" and p.s >= m.end()), None)
            if not b or b.s != m.end() or b.s in L.pris: return
            A = [p for p in P[:b.i] if p.k == "V" and p.e <= m.start()+1 and p.s > m.start()-60 and p.nat == b.nat and p.u == b.u and (p.nat != "quantite" or p.obj & b.obj)]
            if len(A) > 1 and A[-1].val+A[-2].val == b.val and A[-2].s not in L.morts: L.valeur(A[-2], b, True, m.span()); return      # « 300 max, ma mere met 100 en plus donc 400 »
            if not A and b.nat == "nombre" and (a := next((p for p in reversed(P[:b.i]) if p.k == "V"), None)) and a.nat in ("quantite", "argent", "duree") and 0 <= m.start()-a.fin < 2 and a.s not in L.morts and not meme(a, b) and L.bord(b.i+1): L.valeur(a, b, False, m.span()); return      # « 50 personnes, je crois qu'on sera plutot 60 »
            if A and A[-1].s not in L.morts and not meme(A[-1], b): L.valeur(A[-1], b, len({p.val for p in A}) == 1 and (fort or any(meme(p, b) for p in P[b.i+1:b.i+9] if p.k == "V")), m.span())
        for m in re.finditer(r"[,.;…]? *(?:j'(?:ai|avais) oublie|i forgot|(?:ah? )?(?:oui|yes)? ?(?:y'?a|il y a|there's) aussi)\b[^.!?\n]{2,50}?[, ]+(?:donc |dc |du coup |alors |so )?(?:ca fait|c'est|that's|that makes|it's|on (?:est|sera)|we're|dc|donc|so) (?=[\d$€£])", T): paire(m, True)
        for m in re.finditer(r"[,.;…]? *(?:je crois|jcrois?|je pense|i think|il me semble) (?:que |qu'|that )?(?:c'est |c |it's |plutot |on (?:est|sera) )*(?=\d)", T): paire(m, False)
        for m in re.finditer(r"\b(?:alors|donc|dc|du coup|so) (?=\d|(?:"+_W+r")\b)", T): paire(m, bool(re.search(r"\b(?:cancel\w*|annule\w*|desist\w*|vien\w* (?:pas|plus)|not coming|can't (?:come|make it)|dropped out)\b", T[max(0, m.start()-45):m.start()])))
        for m in re.finditer(r"[,.;…]? *\b(?:nvm|never ?mind|forget (?:it|that)|laisse(?: tomber)?|oublie),? (?:le |on |at |a )?(?=[\w\d])", T): paire(m, True)      # « for fri, nvm sat »
        for m in re.finditer(r"\b(?:should be|must be|make it|soit|en|doit etre|be) (?:a |an |un |une )?(?P<a>[a-z-]{3,})[.,;] *(?:en |le |la |a |un |une )?(?P<b>[a-z-]{3,}) (?:is|would be|looks|c'est|est|serait|ce serait|sera) (?:better|nicer|mieux)\b(?! (?:than|que))", T):
            if m["a"] not in VIDES and m["b"] not in VIDES|S("that this which what") and not L.deja_vu(m.start("a"), m.end("b")): L.noter(m.span("a"), m.span("b"), "mot", True, (m.end("b"), m.end()))
        for i in range(1, len(P)-3):                                                          # « entre 2 et 3 nuits, allez 3 nuits » : l'un des deux choix est redit
            a, c = P[i], P[i+2]
            if a.k != "V" or c.k != "V" or not (P[i+1].x in ("ou", "or") or P[i+1].x in ("et", "and") and P[i-1].x in ("entre", "between")) or a.s in L.morts: continue
            b = next((p for p in P[i+3:i+12] if p.k == "V"), None)
            if b and _CHOISI.fullmatch(T, c.fin, b.s) and L.bord(next((x for x in range(b.i+1, len(P)) if P[x].s >= b.fin), len(P))) and meme(a, b) != meme(c, b) and (accord(a, b, True) >= 3 or accord(c, b, True) >= 3 or a.nat == b.nat == c.nat): d = c if meme(a, b) else a; L.valeur(d, b, True, (c.fin, b.s))
        for m in _ORDRE.finditer(L.t):
            b = next((p for p in P if p.s >= m.end() and p.k == "V"), None)
            if not b or b.s != m.end() or b.s in L.pris or not _num(b): continue
            i = b.i
            while i and P[i-1].s >= m.start(): i -= 1
            a = next((p for p in reversed(P[max(0, i-7):i]) if p.k == "V"), None)
            if a and a.s not in L.morts and not meme(a, b) and (a.nat == b.nat and (a.nat != "quantite" or a.obj & b.obj) or b.nat == "nombre" and _num(a) and a.nat not in ("date", "annee", "heure") or a.nat == "nombre" and b.nat == "heure" and a.pre in ("at", "a", "vers", "for", "pour")) and L.bord(next((x for x in range(b.i+1, len(P)) if P[x].s >= b.fin), len(P))): L.valeur(a, b, True, m.span())
    def prudence(L, D):
        """Deux garde-fous. Une condition ne remplace rien (« 800, enfin 900 si c'est bien »). Un aller-retour rend la premiere valeur (« 30, non 45, en vrai 30 »)."""
        P = L.P; R = []
        for d in D:
            if d["ou_nouveau"] and d["nature"] not in ("demande", "reprise", "maintien") and not d.get("inversion"):
                s, e = d["ou_nouveau"]
                if not d["sur"] and d["nature"] in ("jour", "heure", "date", "nombre", "duree", "argent", "mois") and any(re.match(r"[ ,:]*(?:c'est |it's |le |a )?"+re.escape(cle(d["nouveau"]))+r"\b", L.t[m.end():m.end()+40]) for m in re.finditer(r"\b(?:bref|du coup|final answer|en resume|recap|to sum up)\b", L.t[e:]) for m in [re.compile(re.escape(m[0])).search(L.t, e+m.start())]): d = {**d, "sur": True}      # « ... bref dimanche » confirme
                if d["sur"] and d["ou_ancien"] and d["nature"] in ("groupe", "mot") and d["ou_ancien"][1] <= s and __import__("revision").rival(L.t, *d["ou_ancien"], max(d["ou_ancien"][1], next((p.s for p in P if p.k == "M" and d["ou_ancien"][1] <= p.s < s), s)), s, e): d = {**d, "sur": False}      # « le logo sur l'affiche, non le slogan » : logo ou affiche ?
                if _SI.match(L.t, e): d = {**d, "sur": False, "condition": True}
                elif d["ou_ancien"] and d["sur"] and not d.get("contraste"):
                    a = next((p for p in P if p.k == "V" and p.s == d["ou_ancien"][0]), None); b = next((p for p in P if p.k == "V" and p.s == s), None)
                    x = a and b and a.s < b.s and next((p for p in P[b.i+1:b.i+30] if p.k == "V" and p.s >= b.fin and p.val == a.val and (p.nat == a.nat and (not p.obj or not a.obj or p.obj & a.obj) or "nombre" in (p.nat, a.nat) and _num(p) and _num(a) and (not p.obj or not a.obj) and p.nat not in ("argent", "date", "heure", "annee"))), None)
                    if x and not any(y["ou_ancien"] and y["ou_ancien"][0] == x.s for y in D):
                        av = L.t[max(0, x.s-16):x.s]; ap = L.t[x.fin:x.fin+34]
                        if re.search(r"\b(?:pas|not|que|than|of|sur|instead of|au lieu d\w+) (?:le |la |a )?$", av): pass
                        elif re.match(r" ?(?:'s (?:the|my|a)|j'?(?:ai|suis|e |peu)|je (?:peux|suis|bosse|travaille)|i (?:have|can't|work|am)|i'm|on a |il y a|y'?a |(?:c'est|c|est|it's|is|was|sera|tombe) (?!(?:tres |plus |bien )?(?:bon|bien|ok|good|fine|parfait|perfect|mieux|better)\b))", ap) or MAUVAIS.match(L.t, x.fin+1): pass      # redite pour dire pourquoi elle tombe
                        else:
                            fort = re.search(r"\b(?:en vrai|en fait|finalement|actually|fr|nah|nan|non|no|bon|allez|vas[- ]y|wait|yeah|ouais|si|garde|keep|back to|on (?:reste|garde|part|revient)(?: sur| a)?)[ ,]*(?:le |la |a |c'est |it's )?$", av) or re.match(r"[ ,]*(?:(?:c'est|c|it's|is|ca) (?:tres |plus |bien )?(?:bon|bien|ok|good|fine|va|parfait|perfect|mieux|better|suffit|marche)|works|marche|convient|suffit)\b", ap)
                            if fort: d = {**d, "ancien": L.txt(b.s, b.e), "nouveau": L.txt(x.s, x.e), "ou_ancien": (b.s, b.e), "ou_nouveau": (x.s, x.e), "fin": max(d["fin"], x.e)}
                            elif x.s-b.e < 70: d = {**d, "sur": False}
            R.append(d)
        return R
    # ---------- etage 3 : le menage ----------
    def menage(L):
        """« 15, non 18, non en fait 20 » : 15 et 18 menent a 20. Une valeur reprise a la fin n'est plus abandonnee. Pas deux fois la meme."""
        D = sorted(L.D, key=lambda d: (d["debut"], d["fin"])); vu = set(); R = []
        for n, d in enumerate(D):
            if d["ou_nouveau"] and not d.get("inversion"):
                g = 0; cur = d
                while g < 9:                                                                  # suivre la chaine jusqu'a la valeur finale
                    s = next((x for x in D if x is not cur and x["ou_ancien"] and x["ou_ancien"][0] == cur["ou_nouveau"][0] and x["ou_nouveau"]), None) if cur["ou_nouveau"] else None
                    if not s: break
                    cur = s; g += 1
                if g: d = {**d, "nouveau": cur["nouveau"], "ou_nouveau": cur["ou_nouveau"], "fin": max(d["fin"], cur["fin"]), "sur": d["sur"] and cur["sur"]}
            if d["ou_nouveau"] and not d.get("inversion") and d["nature"] in NUM and _pareil(d["ancien"], d["nouveau"]): continue      # revenu a la premiere valeur
            k = (cle(d["ancien"]), cle(d["nouveau"]), d["ou_ancien"] if d.get("inversion") else 0)
            if k[0] == k[1] or k in vu: continue
            if any(x["ou_ancien"] and x["ou_ancien"] == d["ou_ancien"] and not d.get("inversion") for x in R): continue
            vu.add(k); R.append(d)
        return L.prudence(R)

_SI = re.compile(r"(?: [\w'-]+){0,2}? *,? ?(?:(?:mais |but |only |seulement )?(?:si|if)(?! (?:possible|je suis honnete|je me trompe pas|i'm honest|je compte|on compte|tu (?:peux|veux)|you (?:can|want)|vous|ca te|that's ok|il te|il vous|jamais))|s'(?:il|ils) (?!te |vous |le faut)|sauf si|au cas ou|unless|in case|a condition)\b")
_FINP = r"(?= *(?:$|[,.!;\n]|pour l'instant|finalement|for now))"
_OBJ_JETTE = re.compile(r"(?:^|[,.!?;\n…] *|\b(?:non|nan|no|nah|ah|euh|hmm|bon|enfin|finalement|en fait|actually) )(?P<o>(?:le |la |les |l'|the |my |mon |ma |mes )[^,.!?;\n]{3,45}?),? (?:tu peux )?(?:laisse(?:r|z)?(?: tomber)?|(?:on |j')(?:laisse(?: tomber)?|oublie|zappe|abandonne|enleve|vire|annule)|oublie[rz]?|zappe|annule|forget (?:it|that)|(?:let's )?(?:skip|drop|scrap|cut) (?:it|that)|leave it out|never ?mind|nvm|(?:c'est |est )?(?:pas (?:la peine|necessaire|utile|besoin)|inutile)|(?:is |are )?(?:not (?:needed|necessary)|unnecessary))"+_FINP)
_LAISSE_FAIT = re.compile(r"\b(?:laisse|oublie|leave|forget|skip) (?P<o>(?:le |la |les |l'|the |mon |ma )[^,.!?;\n]{3,40}?),? (?:car |because |parce que |pcq )?(?:je|j'|jlui|jl'|on|il|elle|c'est|i|he|she|it's|we) ?[^,.!?\n]{0,14}?\b(?:deja|already|plus besoin)\b")
_PERMIS = re.compile(r"(?:[,.;\n!]|\b(?:bon|enfin|finalement|ok|well|actually)) *(?:bon |enfin |ok |well |actually |finalement )*(?:en |le |la |les |l'|un peu d[e'] ?|in )?(?P<x>[\w-]{3,})(?: (?:aussi|too|also))? (?:ca|c'est|is|it's|are) (?:passe|va|marche|ok|bon|fine|good|works|possible)(?: (?:aussi|quand meme|too))?(?! (?:pas|trop))\b")
_DONC = re.compile(r"\b(?:donc|du coup|dc|alors|so|ce sera|on (?:part|va) (?:plutot )?(?:a|sur|en)|it'll be|then|let's (?:do|say|go))\b")
_PROBLEME = re.compile(r"\b(?:trop|too|complet\w*|ferme\w*|closed|pris\w*|taken|booked|full|occupe\w*|busy|travaux|impossible|cher\w*|expensive|mort|annule\w*|cancel\w*|plus (?:dispo\w*|libre\w*|possible)|pas (?:dispo\w*|libre\w*|possible|ouvert\w*|la)|not (?:available|free|open)|unavailable|sold out|en greve|on strike|casse\w*|broken|under construction|reserve\w*|inonde\w*|flooded)\b")
_REDIT = re.compile(r"(?:[,.!?;\n…] *|\b(?:non|no|mais|but|ah|oh|wait|attends) )(?P<g>(?!(?:non|no|oh|ah|mais|but|wait|attends|et|and) )(?:le |la |les |l'|the )?[\w'-]+(?: [\w'-]+){0,3}?) (?P<r>(?:est|sont|sera|is|are|was|isn't) [^,.;!?\n]{3,40}[,.;]? *(?:donc|du coup|alors|so|ce sera|it'll be|then|on (?:fait|va|part)|let's (?:do|use)|prends|use)(?: (?:ce sera|plutot|on (?:fait|va|part)|ca|it'll be|use|prends|we'll (?:use|take)))*) (?P<b>(?:au |a la |a l'|aux |dans |sur |chez |the |le |la |l'|in the |at the )[\w'-]+(?: (?:de |du |d')?[\w'-]+){0,2})(?= *(?:$|[,.!;\n]))")
_ORDRE = re.compile(r"(?<![\w])(?:(?:non|no|nah|nan|plutot|wait),? )?(?:make (?:it|that)|mets[- ]en|mets[- ]en plutot|fais[- ]en|change (?:it|that|ca) (?:to|en|pour)|passe (?:la |le |les |ca )?a|(?<=, )mets)(?: plutot| like| say| more like)? (?=\d)")
_CHOISI = re.compile(r"[\s,.;?…!-]*(?:(?:bon|allez|ok|okay|go|bah|ben|finalement|du coup|disons|let's (?:go|say|do)|on (?:prend|part sur|dit)|va pour|well|fine|alright|i'll take|je prends)[\s,.…]+(?:(?:pour|for|with|sur|a|on|le|la|les|the|en) )?)+")
def _pareil(a, b):                                                                            # « 30 minutes » et « 30 » ; « 8am » et « 8pm » different
    a, b = (re.sub(r"(?<=\d) (?=\d{3})", "", cle(x)) for x in (a, b)); x, y = (re.match(r"\W*(\d+(?:[.,:h]\d+)?) ?(.*)", z) for z in (a, b))
    return bool(x and y and x[1] == y[1] and (not x[2] or not y[2] or x[2] == y[2]))
@lru_cache(64)
def _lire(msg, lang):
    try: return Lecture(msg, lang).lire()
    except RecursionError: return []
SIGNE = re.compile("|".join(v for _, v in _M if _ != "hes")+r"|\b[ao]h\b|\bpas\b|\bnot\b|\bfinal\b|"+JETTE.pattern+r"|voulais|pensais|voulait|wanted|thought|\bwas\b|avait|avais|\bmais\b|\bbut\b|trop|\btoo\b|bref|recap|donc|\bso\b|euh|uh|um|bon|sum up|short|resume|said|\bsi\b|laisse|oublie|\bdc\b|necessa|utile|needed|\bgo\b|on prend|forgot|crois?|semble|think|better|mieux|aussi|zappe|nvm|\bmoi\b|\bme\b|\bsera\b|rigole|deconne|make it|mets|passe|change|du coup|alors|then|\bdit\b|ca va|\ballez\b|\bok\b|pardon|a la base|depart|debut|originally|initially|first")
def decisions(msg, lang="fr"):
    """Les decisions du message, accordees avec motif_refus.py : un revirement motive (« non 15 h c'est trop tard ») n'est juge que la-bas."""
    from motif_refus import trancher
    return trancher(msg, _decisions(msg, lang)) if msg else []
def _decisions(msg, lang):
    if not msg or not SIGNE.search(cle(msg)): return []                                       # la plupart des messages simples s'arretent ici
    if len(msg) <= 6000: return [dict(d) for d in _lire(msg, lang)]
    R = []; p = 0                                                                             # un tres long message : par tranches, coupees entre deux paragraphes ou deux phrases
    while p < len(msg):
        e = len(msg) if len(msg)-p <= 6000 else max((msg.rfind(x, p+3000, p+6000)+len(x) for x in ("\n", ". ", " ") if msg.rfind(x, p+3000, p+6000) > 0), default=p+6000)
        for d in _lire(msg[p:e], lang): R.append({**d, "debut": d["debut"]+p, "fin": d["fin"]+p, **{k: d[k] and (d[k][0]+p, d[k][1]+p) for k in ("ou_ancien", "ou_nouveau")}})
        p = e
    return R
_REMET = S("jour heure date annee mois duree argent quantite nombre part longueur poids donnees vitesse volume degre niveau couleur moment numero")
_RELATIF = re.compile(r"(?:apres-)?demain|aujourd'hui|ce soir|tomorrow|today|tonight")
def _boite(avant, vieux, neuf):
    """Le mot neuf irait-il mal derriere les mots d'avant ? « d'mai », « de avril », « an red shirt », « on tomorrow » : le code laisse alors le texte, et la note le dit."""
    p = re.search(r"([a-z]+'|[a-z]+ )$", cle(avant[-12:])); p = p[1].strip() if p else ""
    if bool(_RELATIF.fullmatch(vieux)) != bool(_RELATIF.fullmatch(neuf)) and re.fullmatch(r"on|le|la|next|this|every|chaque|ce|cet|cette|du|au|by|prochain", p): return True
    return bool(re.match("[aeiouyh]", vieux)) != bool(re.match("[aeiouyh]", neuf)) and bool(re.fullmatch(r"[a-z]*'|de|du|le|la|au|ce|cet|an?|ma|ta|sa|mon|ton|son", p))
def remettre(msg, texte, lang="fr"):
    """Le texte de l'IA dit encore la vieille valeur : on remet la nouvelle. (texte, [(ancien, nouveau)]). Seulement quand c'est sans risque : decision sure,
    nouvelle valeur absente du texte, ancienne presente une seule fois, et jamais dite ailleurs dans le message pour autre chose."""
    D = [d for d in decisions(msg, lang) if d["sur"] and d["ou_ancien"] and d["ou_nouveau"] and d["nature"] in _REMET and not d.get("inversion")]
    if not D or not texte: return texte, []
    M = scanner(msg)[1]; F = []; vieux = {d["ou_ancien"][0] for d in D}
    for d in D:
        a = next((p for p in M if p.k == "V" and p.s == d["ou_ancien"][0]), None); b = next((p for p in M if p.k == "V" and p.s == d["ou_nouveau"][0]), None)
        if not a or not b or a.val == b.val: continue
        T = [p for p in scanner(texte)[1] if p.k == "V"]; pareil = lambda p, v: p.val == v.val and (p.nat == v.nat or _num(p) and _num(v) and (p.u == v.u or "nombre" in (p.nat, v.nat) or "quantite" in (p.nat, v.nat)))
        A = [p for p in T if pareil(p, a)]
        if len(A) != 1 or any(pareil(p, b) for p in T) or any(p.k == "V" and p.s not in vieux and p.val == a.val and not d["debut"] <= p.s < d["fin"] for p in M): continue
        t = A[0]; brut = texte[t.s:t.e]; neuf = msg[b.s:b.e]
        if a.nat != b.nat and (n := re.match(r"\W*(\d+)", neuf)) and re.search(rf"(?<![\d.,:]){n[1]}(?![\d]|[.,:]\d)", texte) or not re.search(r"\b(?:le|the) $", cle(msg[max(0, a.s-4):a.s])) and re.match(r" ?(?:h|am|pm|heures?)? ?(?:to|a|and|et|-|–|till|until|jusqu'a) ?\d", cle(msg[a.e:a.e+16])): continue      # « from 3 to 4 pm no 5 » rendu « from 3 to 5 p.m. » : 5 est la, et 3 est le debut de la plage
        if re.search(r"\b(?:not|non|pas|plus|rather than|instead of|plutot que?|au lieu d\w*)\W+(?:(?:at|a|le|la|the|l|en|in|de|d)\W+)*$", cle(texte[max(0, t.s-30):t.s])): continue      # « noon on the 24th, not midnight » : le texte refuse deja l'ancienne valeur
        if _num(a) and _num(b):                                                               # le nombre seul change, l'unite du texte reste ; une autre unite : on prend tout
            x, y = re.match(r"\W*(\d[\d ]*(?:[.,:h]\d+)?(?:[kK](?!\w))?)", brut), re.match(r"\W*(\d[\d ]*(?:[.,:h]\d+)?(?:[kK](?!\w))?)", neuf)
            if b.u and a.u and a.u != b.u: pass
            elif x and y and t.nat != "heure" and x[1].strip() and y[1].strip(): neuf = brut[:x.start(1)]+y[1].strip()+brut[x.start(1)+len(x[1].rstrip()):]
            elif t.nat == "heure" and a.nat == b.nat == "heure": pass
            else: continue                                                                    # l'un en lettres, l'autre en chiffres : a l'IA
        elif cle(brut) != cle(msg[a.s:a.e]): continue                                         # accord ou langue differents : pas au code
        elif a.nat != b.nat and "date" in (a.nat, b.nat): continue                            # « vendredi, non le 14 » : « repoussee a 14 » ne se dit pas, une note suffit
        elif _boite(texte[:t.s], cle(brut), cle(neuf)): continue
        elif brut[:1].isupper(): neuf = neuf[:1].upper()+neuf[1:]
        if (n := re.search(r"\d+", neuf)) and (k := re.match(r"(?:\W| [ap]\.?m\b\.?){0,4}\b(?:not|pas|non|and not|et non|et pas)\b (?:(?:at|a|à|le|the) )?("+n[0]+r")(?!\d|[.,:]\d)", texte[t.e:])) and (o := re.search(r"\d+", brut)):      # « at 3 not 12 » rendu « at 12, not 3 p.m. » : les deux reprennent leur place, sinon la meme heure serait dite deux fois
            texte = texte[:t.s]+neuf+texte[t.e:t.e+k.start(1)]+o[0]+texte[t.e+k.end(1):]; F.append((brut, neuf)); continue
        texte = texte[:t.s]+neuf+texte[t.e:]; F.append((brut, neuf))
    return rang(texte, msg), F
def rang(texte, connu=""):
    """« the 13rd », « the 1th » : un nombre remis a sa place garde la terminaison de l'autre. Seulement ce que ni la personne ni l'IA n'a ecrit."""
    def f(m):
        n = int(m[1]); return m[1]+("th" if n % 100 in (11, 12, 13) else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")) if m[0] not in connu else m[0]
    return re.sub(r"(?<![\w.,])(\d{1,3})(?:st|nd|rd|th)\b", f, texte)
if __name__ == "__main__":
    import sys; sys.stdout.reconfigure(encoding="utf8")
    for d in decisions(" ".join(sys.argv[1:])): print(d)
