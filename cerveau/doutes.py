"""Ce dont Torchon n'est pas sur. Sans IA, quelques millisecondes : chaque morceau de phrase du message est cherche dans le texte reecrit.
Mieux vaut montrer deux doutes justes que dix fausses alertes : seuls les cas nets sont signales."""
import vite, re, sqlite3
import analyse as A_
from functools import lru_cache
from analyse import cle, preparer, parole, FR, EN, DICO, revirer, REVIREMENT
VIDES = set("think guess suppose nuance zero time times temps wait either neither sorry surtout ceci cela especially alors genre truc trucs chose choses machin faire fait fais faut fallait voila enfin bref donc puis apres avant aussi encore vraiment juste comme quand parce deja bien tres trop plus moins tout tous toute toutes meme autre petit petite veux voudrais aimerais peux peut peut-etre crois pense sais sait dire dis disait vois voir regarde ecoute coup fois type style espece sorte cote niveau maniere facon moment pardon attends attend desole merci stp salut bonjour super cool grave franchement clairement carrement quoi hein stuff thing things like just really want need gonna wanna maybe please okay yeah know mean kind sort well also then were been being goes going went gone does done having getting oublie oublier oubliez forget mets mettre mettez".split())
# ce qui remplit la parole ou designe n'importe qui : disparu, rien n'est perdu. « gratuitement », « rapidement », « weekly » n'y sont pas : ils disent quelque chose
VIDES |= set("plutot combien personne quelque chaque honnetement evidemment vraiment serieusement apparemment normalement forcement effectivement simplement litteralement completement totalement tellement visiblement surement probablement malheureusement heureusement bizarrement serieux sinon ailleurs somebody someone something somewhere anybody anyone anything everybody everyone everything nobody nothing much many than does doing did other another because should could must honestly obviously basically literally actually seriously probably definitely totally completely apparently hopefully clearly simply really maybe perhaps though anyway still even".split())
LIENS = re.compile(r"\n+|(?<=[.!?…;:])\s+|,\s+|\s+(?=(?:et|mais|donc|parce que|sauf|sans|avec|pour que|and|but|because|without|so that)\b)")
def racine(m): return m[:5] if len(m) > 5 else m[:4]
def _voisins(M, lang):
    """Synonymes connus du dictionnaire ? Non : seulement la forme de base du mot, pour « allait » -> « aller »."""
    f = DICO/(lang+".db"); R = {}
    if not f.exists(): return R
    b = sqlite3.connect(f.as_uri()+"?mode=ro", uri=True)
    try:
        for m in M: R[m] = {cle(x[0]) for x in b.execute("select lemme from m where cle=? and lemme is not null limit 6", (m,)) if x[0]}
    finally: b.close()
    return R
# une interdiction en tete de morceau (« never use red », « sans texte »), et tout ce qui peut la dire autrement dans le texte rendu
INTERDIT = re.compile(r"^(?!(?:\S+ ){0,3}(?:n')?(?:oubli|hesit|forget))(?:(?:et|and|but|mais|donc|alors|so|please|surtout|stp|oh|also|aussi) )*(?:never|do not|don'?t|no|without|sans|pas d(?:e |')|jamais (?=(?:de|le|la|les|une?)\b)|aucune?|ne \w+ (?:(?:surtout|absolument) )?(?:pas|jamais)|(?:ne |n')?\w+ (?:pas|jamais) (?:de |d')|nothing about|not a word about|rien sur|pas un mot sur)\b(?! ?(?:know|care|think|idea|problem|worr\w*|matter|way|need|rush|doubt|panique|pression|stress|soucis?|problemes?|doute|cesse|arret|blague|joke|wait|pitie|deconner|hesit\w*|pun|offen[cs]e|cap|lie|clue|choice|la vie|faire expres|mentir|rire)\b)")
NIER = re.compile(r"\b(?:no|not|cannot|never|without|avoid\w*|none|nothing|only|except|exclud\w*|forbid\w*|free|instead|ne|pas|jamais|sans|aucune?|evit\w*|interdi\w*|seulement|uniquement|sauf|exclu\w*|rien|ni|hors|missing|lacks?|broken|silent|mute\w*|empty|absente?s?|manqu\w*|panne|vides?|cass\w*|disparu\w*)\b|n't\b|\bn'")
# ---------- ce qui ne demande rien : reaction, serment, tic, mot jete a quelqu'un d'autre ----------
# « je plaisante », « just kidding » n'y sont pas : ils annulent ce qui precede ; « c'est pas vrai » seul peut corriger un fait.
# On retire les facons de parler ; s'il ne reste aucun mot perdu, aucun chiffre, aucun interdit, le morceau n'etait que du bavardage. « whatever color » garde « color » : la question est posee.
PARLER = re.compile(r"\b(?:"
    r"(?:il|elle|ils|on|(?:mon|ma|mes) \w+)(?: va| vont)? (?:me|nous) (?:tue\w*|massacr\w*|engueul\w*|defonc\w*|etrangl\w*|butt?e\w*|trucid\w*)(?: \w+)?(?: si (?:tu|vous|je|on) \w+)?|(?:he|she|they|my \w+)(?:'s|'re|'ll| is| are| will)?(?: gonna| going to)? (?:kill|murder|strangle) me|"
    r"je (?:vais|veux) (?:peter un (?:cable|plomb)|craquer|mourir|pleurer|devenir (?:fou|folle|dingue)|exploser|tout casser)|je (?:craque|pleure|rigole|(?:te |vous )?(?:jure|promets))|j'en (?:peux (?:plus|vraiment plus)|ai (?:marre|ras le bol|plein le \w+))|ras le bol|(?:ca|il|elle|c') ?me (?:saoul\w*|soul\w*|gonfle\w*|gave\w*|rend\w* (?:fou|folle|ouf|dingue)|casse les \w+|fait (?:chier|rire|marrer|peter un \w+))|"
    r"i(?:'m| am) (?:so |literally |honestly |just )*(?:done|dead|dying|crying|screaming|losing (?:it|my mind)|going (?:insane|crazy|nuts)|fed up|sick of (?:it|this))|(?:it|this|he|she)(?:'s| is)? (?:driving|drives|drove) me (?:crazy|nuts|insane|mad|up the wall)|(?:it|this)(?:'s| is) killing me|i can'?t (?:even|anymore|with this)|"
    r"i swear(?: to god)?|trust me|believe me|mark my words|i guess|i dunno|you know(?: what i mean| the drill)?|if (?:that|it) makes sense|(?:or )?whatever|who cares|no offen[cs]e|no joke|no cap|lol+|lmao+|lmfao|rofl|(?:ha|he){2,}h?|mdr+|ptdr+|xd+|tkt|t'inquiete\w*|t'en fais pas|no worries|not gonna lie|to be honest|for real|since when|my bad|oh well|so yeah|it is what it is|what was that|are you (?:kidding|serious|joking)(?: me)?|seriously|"
    r"(?:actually |okay |ok |wait )*(?:hold on|hang on)(?: a (?:sec\w*|minute|moment))?|(?:one|just a|give me a|two) sec(?:ond|s)?|deux sec\w*|une seconde|(?:c'est|it'?s|that'?s|thats) (?:pas vrai|not (?:even )?true) (?:(?:or )?whatever|lol+|lmao+|mdr+|omg|bref|enfin bref|wtf|putain)|(?:oh|non mais|mais|omg|oh my god) (?:c'est pas vrai|it'?s not true)|(?:somebody|someone|please|pls)(?: please)? help(?: me)?|au secours|n'importe quoi|(?:si )?tu vois(?: (?:ce que je veux dire|le genre|le truc|quoi))?|comment (?:dire|on dit|ca s'appelle)|what'?s it called|how do you say(?: it)?|je (?:ne )?sais (?:plus|pas trop)|(?:bon |enfin )?bref|sans (?:deconner|mentir|blague|rire)|je t'en supplie|franchement|serieux|sur (?:ma|la) (?:vie|tete)(?: de \w+(?: \w+)?)?|(?:la vie|vie) de ma mere|wallah|on s'en (?:fout|fiche|tape|moque)|peu importe|tant pis|oh la la|punaise|purée|la vache|enfin bon|et voila|et tout(?: (?:ca|le reste|le tralala))?|tout ca tout ca|promis(?: jure)?|i promise|honestly|literally|basically|like i said|comme (?:je (?:l'ai )?(?:dis|dit)|d'hab\w*)|as i said|i mean|je veux dire"
    r")\b|^(?:promise|final|done|period|definitif|point final|oops|oups)$")
# la meme idee dite autrement : l'image du message, et ce qui la dit dans le texte rendu. « my wallet is crying » est dit par « cheap » ; sans lui, c'est un vrai oubli.
NON_ = r"\b(?:pas|sans|aucune?|jamais|no|not|without|never|don'?t|avoid\w*|evit\w*|free of|allerg\w*|ni|zero|nor)\b"      # « with eggs » n'est pas dit par « vegan », « no eggs » si
_SOUS = r"(?:[$€£]|(?:euros?|eur|e|dollars?|bucks|francs?|chf|balles|pounds?|quid|usd|gbp)\b)"      # « moins de 10 ans » ne dit pas « pas cher »
DIT = [(re.compile(a), re.compile(b)) for a, b in (
    (r"\b(?:(?:my|mon|ma) )?(?:wallet|portefeuille|porte-monnaie|bank account|compte en banque|banquier|banker)\b(?: \S+){0,4}|\bruiner\b|\bfauchee?s?\b|\bbroke\b(?! \w)|\bpas (?:de|une|un) (?:sous?|thunes?|fric|argent|rond|balle)\b|\bcout\w+ (?:pas )?(?:un bras|les yeux de la tete|une blinde|trop cher)|\b(?:pas|not) (?:trop |too |that )?(?:cher|expensive|pricey)\b|\b(?:an )?arm and a leg\b|\b(?:a|une) (?:fortune|blinde)\b|\bcheap\w*|\bno (?:money|cash)\b", r"\bcheap|\baffordabl|\bbudget|\binexpensive|\blow[- ](?:cost|price)|not (?:too )?expensive|pas (?:trop )?cher|moins cher|bon marche|\babordabl|\beconomi|petits? prix|peu couteu|moindre cout|\bgratuit(?!ement)|\bfor free\b|\b(?:under|below|less than|moins de|up to|jusqu'a|ne (?:doit|dois) pas depasser) (?:[$€£] ?\d|[\d ., ]*\d ?"+_SOUS+r")|(?:[$€£] ?\d+|\d ?"+_SOUS+r") (?:maximum|max|at most|au plus)\b|pas (?:beaucoup )?d'argent|not have (?:much|any) money"),
    (NON_+r"[^,.]{0,20}\b(?:gros mots?|swear\w*|curs(?:e|es|ing)|vulgair\w*|vulgarite|insultes?)\b(?: words?)?", NON_+r"[^,.]{0,20}\b(?:vulg|grossi|gros mots?|insult|profan|swear|curs(?:e|ing))|clean language|family[- ]friendly|langage (?:correct|soigne|propre)|tout public"),
    (NON_+r"[^,.]{0,20}\b(?:oeufs?|eggs?)\b", r"\bvegan|\bvegetalien"), (NON_+r"[^,.]{0,20}\b(?:produits? )?(?:laits?|laitiers?|dairy|milk|fromages?|cheese)\b", NON_+r"[^,.]{0,20}\b(?:lact|lait|dairy|milk)|\b(?:dairy|lactose)[- ]free|\bvegan|\bvegetalien"), (NON_+r"[^,.]{0,20}\b(?:viandes?|meat|chicken|poulet)\b", r"\bveg(?:an|etarien\w*|etarian|etalien\w*|gie)\b|\bvege\b|"+NON_+r"[^,.]{0,20}\b(?:meat|viande)|\bmeat[- ]free"),
    (r"\b(?:vex\w+|froiss\w+|bless\w+|upset|offend\w*|hurt (?:his|her|their) feelings)\b", r"\bpoli(?:e?s?|ment|te|tely|tesse)\b|\bgentil(?!e)|\bcourtois|\baimabl|\bdelicat|\bbienveill|\btact\b|\btactful|\bdouceur|\bkind(?:ly|ness)?\b(?! of)|\bcourteous|\bgentl[ey]|\brespectueu|\brespectful|"+NON_+r"[^,.]{0,20}\b(?:vex|froiss|bless|offens|offend|upset|hurt)"),
    (r"(?:"+NON_+r"|\b(?:nothing|rien)\b)[^,.]{0,14}\b(?:fancy|complique\w*|complicated|complex\w*|elabore\w*|extravagan\w*|sophisti\w*)\b|\b(?:something|quelque chose de|un truc) simple\b", r"\bsimpl|\bsobre|\bbasi(?:c|que)|\bplain\b|\bstraightforward|\bminimal"),
    (r"\b(?:touch\w*|chang\w*|modifi\w*|boug\w*) (?:pas|rien) (?:au |a |le |tout le |d')(?:reste|autre)(?: \w+)?|\b(?:don'?t|do not|not) (?:touch|change|modify|edit) (?:anything|the rest|any(?:thing)? other)(?: else| \w+)?|\b(?:laisse|leave|garde|keep) (?:tout )?(?:le reste|the rest|everything else)(?: \w+)?", r"\bseulement|\buniquement|\bexclusivement|\bonly\b|\bjuste?\b|\bnothing else|\brien d'autre|\breste\b|\bthe rest\b|\beverything else"),
    (r"\b(?:c'est|it'?s|that'?s|there'?s|il y a) (?:pas (?:la meme chose|pareil)|(?:not the same|a difference|the (?:whole )?point|une (?:difference|nuance))|different)\b(?! (?:between|entre|que|from))", r""),
    (r"\b(?:noob|newbie|nul|nulle|debutante?s?|beginner|suck at|j'y connais rien|connais rien)\b", r"\bdebutant|\bbeginner|\bnovice|\bnew to\b|\bne (?:connais|sais)|\bn'y connais|\bdo not know|\bdon't know"),
    (r"\b(?:asap|vite|hurry|presse|urgente?)\b", r"\bvite\b|\brapidement|\burgen|\bas soon as|\bdes que possible|\bquickly|\bsoon\b|\bbref delai|\bplus tot possible"),
    (r"\b(?:relou\w*|chiante?s?|penible\w*|annoying|saoulante?s?|gavante?s?)\b", r"\bpenibl|\bagac|\benerv|\bdesagreabl|\bfatig|\bannoy|\birrita|\bfrustra|\bgenant|\blass"),
    (r"(?:\b(?:l[ae]s?|mon|ma|mes) |\bl')\w+ (?:je|on) (?:gere|maitrise|m'en (?:occupe|charge)|m'en sors)\b|\bi(?:'ve| have)? got (?:the |my )?\w+ covered|\bi'?(?:ll| will) (?:handle|do|take care of) (?:the |my )?\w+(?: myself)?$", r"\bseulement|\buniquement|\bonly\b|\bsauf\b|\bexcept|\brien que\b"))]
CASSE = re.compile(NON_+r"[^,.]{0,12}\b(?:break|breaking|mess up|messing up|ruin\w*|wreck\w*|casser?|niquer?|abimer?|peter) (?:the |my |le |la |les |mon |ma |mes |l')?(?P<n>[a-z]{4,})")      # « dont break the login » : dit par « keeping the login working »
INTACT = re.compile(r"\bkeep|\bstill\b|\bintact|\bpreserv|\bunchanged|\bgard|\bconserv|\bcontinu|\bsans (?:abimer|affecter|toucher|modifier|casser)|\bwithout\b|\bne (?:touche|change|modifie)|\bdo not\b")
ADRESSE = re.compile(r"^(?:(?:okay|ok|yo|hey|no|bon|et) )*(?:(?:le )?chat (?:calm|stop|shut|chill|relax|no|yes|be (?:quiet|nice)|don't|arretez?(?: \w+){0,2} (?:spam|flood)|taisez|calmez)\b|(?:thanks?|thank you|thx|merci)(?: \w+){0,3} (?:for the|pour (?:le|les|la|ton|l')) ?(?:dono\w*|donation|dons?|sub\w*|abo\w*|raid|follow|bits)\b(?! of|-| (?:letter|page|form|button|email|mail|link|list|campaign|receipt|box|system|goal|bar|alerts?|requests?|d['e])))")
MERCI = re.compile(r"(?:(?:ok|okay|oh|bon|et|and|yo|hey|wow|ha) )*(?:thanks?|thank you|thx|merci(?! d(?:e |')(?!votre|notre|autre)(?:\w+ )?\w+(?:er|ir|re)\b)|bravo|well done|good job)(?: (?:so much|very much|a lot|beaucoup|infiniment|encore|again|d'avance|in advance))?(?: (?:(?:de|pour|for) (?:tout |all )?(?:votre|ton|ta|your|the) [a-z]+|(?:to |a )?(?:you |my |the |mes |les |le |la )?[a-z']+(?: (?:to |a )?(?:you |my |the |mes |les |le |la )?[a-z']+)?))?")      # « thank you snitches » : un remerciement lance en l'air, sauf si l'on demande d'ecrire un merci ; « merci de vérifier » est une demande
_POLI = re.compile(r"(?:(?:ok|okay|and|et|bon) )*(?:(?:many |un grand )?thanks?(?: you| u)?|thx|merci|mille mercis?)(?: (?:so much|very much|a lot|a million|beaucoup|bien|infiniment|encore|again|to you|a (?:toi|vous)|(?P<a>d'avance|in advance|par avance|a l'avance)))*(?: (?:for|pour|de) (?:your|ton|votre|any|toute) (?:help|time|aide|temps|reponse|answer))?(?: (?:stp|svp|please))?")      # la politesse seule, en fin de message
def merci(y, texte=""):
    """« Thanks in advance. » a la fin : rien a garder. Sauf si c'est le texte a ecrire : « finis par : merci d'avance », « write thank you »."""
    if not (m := _POLI.fullmatch(y)): return False
    t = cle(texte).rstrip(" .!?…\"»"); i = t.rfind(y)
    if not texte or i < 0: return bool(m["a"])
    return not re.search(r"(?:[:«\"“]|\b(?:say|says|saying|dis|dit|dire|ecris|ecrit|write|add|ajoute|mets?|avec|with|by|par|put|mot|word|phrase|just|juste|un|le|a|the))\W*$", t[:i]) and (bool(m["a"]) or not t[:i].strip() or bool(re.search(r"[.!?\n]\s*$", t[:i])))
PUBLIC = re.compile(r"(?:and |so )?chat (?:my \w+|(?:snitch|notic|laugh|cri|scream|spamm|freak|troll|roast|clown|vot|ask|lov|hat|want|agre|disagre|decid|pick|guess|warn|complain|suggest|figur|lik|cheer|boo|panick|die|call|tricked|bait)e?d|said|knows|saw|went|lost|lies|lied|told|chose)")      # « chat snitched », « chat my ears » : le public du live ; « chat bubbles », « chat disabled », « chat encrypted » sont des choses a faire : il faut un verbe de gens
PERDU = re.compile(r"(?:(?:ok|okay|so|well|alright|bon|alors|euh|um|uh|honestly|franchement|pfff?) )*(?:i (?:honestly |really )?(?:don'?t|do not) (?:even |really )?know (?:where|how) to (?:start|begin)|(?:je |j')?(?:ne )?sais (?:meme |vraiment )?(?:pas|plus) (?:trop |vraiment |du tout )?(?:par (?:ou|quoi) commencer|comment (?:dire(?: ca)?|expliquer(?: ca)?))|where do i (?:even )?(?:start|begin)|par (?:ou|quoi) commencer)")      # la phrase d'elan qui ouvre un message ; ailleurs, elle peut dire que la personne debute
def bavardage(x, sortie="", texte=""):
    """Ce morceau ne demande rien, ou ce qu'il dit est deja dans le texte rendu avec d'autres mots."""
    from lecteur import aparte, appel, indice, PRENOM, ECRIRE
    y = cle(x).strip(" ,.;:!?…"); s = cle(sortie)
    import bavard
    if bavard.vide(x, texte): return True
    if re.search(r"\d", y): return False
    if ADRESSE.search(y) or aparte(y) or PUBLIC.fullmatch(y) or merci(y, texte): return True
    if texte and (MERCI.fullmatch(y) and not ECRIRE.search(cle(texte)) or PERDU.fullmatch(y) and cle(texte).lstrip(" ,.").startswith(y[:20]) and len(cle(texte).split()) > len(y.split())+3): return True
    if appel(x) and (p := cle(PRENOM.search(x)["p"])) not in s and len(re.findall(rf"\b{p}\b", cle(texte or x))) < 2 and (re.search(rf"\b{p}[ ,]+(?:je|j'|i|i'm|tu|you|attends|viens|wait|come|shut|arretez?)\b", y) or indice(re.sub(r"(?i)\b(?:the dog|le (?:chien|chat))\b", " ", texte))): return True      # « Kevin viens la » ; « Kevin ferme la porte » peut etre dans une histoire : il faut un autre signe de live
    if (c := CASSE.search(y)) and re.search(rf"(?:{INTACT.pattern})[^.!?]{{0,40}}\b{c['n'][:5]}|\b{c['n'][:5]}[^.!?]{{0,40}}(?:{INTACT.pattern})", s): return True      # dans la meme phrase : « Fix the login. Do not use red. » ne le dit pas
    z = PARLER.sub(" ", y); vu = z != y
    for a, b in DIT:
        if a.search(z) and b.search(s): z = a.sub(" ", z); vu = True
    if not vu or INTERDIT.search(z.strip()) and len(z.split()) > 1 and any(m not in VIDES for m in re.findall(r"[a-z]{3,}", z[INTERDIT.search(z.strip()).end():])): return False
    S = {m[:k] for m in re.findall(r"[a-z]{3,}", s) for k in (3, 4, 5)}
    return not any(m not in FR and m not in EN and m not in VIDES and m not in PETITS and (m if len(m) == 3 else racine(m)) not in S for m in re.findall(r"[a-z]{3,}", z))
PETITS = set("sans aucun aucune without never the and but for you your his her its our their are was were has had have will would can could should them they this that these those with from into about les des une est sont mais dans pour sur avec par qui que quoi ses mes tes nos vos leur leurs elle ils nous vous lui moi toi cette ces aux ton son mon tant oui non yes not too all any one out get got let him she how why who what when where only even ever here there now".split())
def _dit(k, y, s):
    """Le nombre k du morceau est dans le texte, en chiffres ou en lettres. « une » et « neuf » sont aussi des mots ordinaires : il faut la meme unite derriere (« 1 min » -> « une minute »)."""
    from revision import LETTRES
    if re.search(rf"(?<!\d){k}(?!\d)", s): return True
    W = [w for w, v in LETTRES.items() if v == k]+["une"]*(k == "1"); u = re.search(rf"(?<!\d){k} ?([a-z]{{3,}})", y)
    return bool(W) and bool(re.search(rf"\b(?:{'|'.join(W)})\b"+(rf" (?:\w+ )?{u[1][:3]}" if u and k in "19" else ""), s)) and bool(u or k not in "19")
def pleins(t): return [m for m in dict.fromkeys(re.findall(r"[a-z]{4,}", cle(t))) if m not in FR and m not in EN and m not in VIDES and m not in PETITS]
CREUX = set("soit etre avoir quelque quelques quelqu quelconque prendre mettre donner rendre aller venir tenir mener porter passer chose etat action fait maniere facon very take give make have having being become person something someone somebody point part state degree extent used using certain particular great large small little good".split())      # dans une definition, ces mots ne disent rien : « rien » : quoi que ce soit
@lru_cache(8192)
def gloses(m, lang):
    """Une definition d'un seul mot plein est un synonyme : « gosse » : enfant, garçon ou fille ; « pareil » : de la même manière. Les autres parlent de trop de choses : « walk » : a trip made by walking, et tout voyage passait pour une marche. Le mot entier, pas son début : « travail » n'est pas « traverser »."""
    import parler; b = parler.base(lang); R = set()
    if not b: return frozenset()
    L = b.execute("select lemme,sens from m where cle=? and mot<>upper(mot) limit 8", (m,)).fetchall()
    for l in {cle(x[0]) for x in L if x[0] and " " not in x[0]}-{m}: L += b.execute("select '',sens from m where cle=? and mot<>upper(mot) limit 8", (l,)).fetchall()
    for _, s in L:
        for g in re.sub(r"\([^)]*\)?", " ", cle(s or "")).split(" ; "):
            if len(g.split()) <= 8 and not re.search(r"\b(?:personne du|participe|pluriel|feminin|masculin|plural|past|tense|participle|conjugaison|indicatif|subjonctif|prenom|surname|commune|village)\b", g):
                for h in re.split(r"[,.:]|\b(?:ou|or|et|and)\b", g):
                    if len(P := [w for w in re.findall(r"[a-z]{4,}", h) if w not in FR and w not in EN and w not in VIDES and w not in PETITS and w not in CREUX]) == 1 and len(h.split()) <= 3: R.add(P[0])
    return frozenset(R)
class Dit:
    """Ce que le texte rendu dit, pour y chercher un mot du message : le mot, sa forme de base, ecrit en deux mots (« vscode » : VS Code), ou un synonyme donne par le dictionnaire."""
    def __init__(d, sortie, lang, V=()):
        s = cle(sortie); d.mots = set(re.findall(r"[a-z]{3,}", s+" "+s.replace("-", ""))); d.lang = lang; d.V = V or {}; d.colle = re.sub(r"[^a-z0-9]", "", s)
        d.S = {m[:k] for m in d.mots for k in (3, 4, 5)}; d.S |= {l[:k] for m in d.mots for l in d.V.get(m, ()) for k in (3, 4, 5)}; d.T = d.mots | {l for m in d.mots for l in d.V.get(m, ())}      # « ran » dit aussi « running »
    @property
    def G(d):
        if not hasattr(d, "g"): d.g = {x for m in d.mots if len(m) > 3 and m not in VIDES and m not in PETITS for x in gloses(m, d.lang)}
        return d.g
    def __contains__(d, m):
        from parler import connu                                                              # « site » est dans « website » ; « king » n'est pas dans « working »
        r = racine(m); L = d.V.get(m, ()); g = set(gloses(m, d.lang))
        return r in d.S or any(racine(l) in d.S for l in L) or len(m) > 5 and m in d.colle or len(m) == 4 and d.lang == "en" and m[1:] != "ing" and any(w.endswith(m) and len(w) > 6 and connu(w[:-4], "en") for w in d.mots) or bool(g & d.T) or m in d.G or any(l in d.G for l in L)
# ce que la personne a elle-meme laisse tomber : sa disparition est normale
CORRIGE = re.compile(r"^(?:(?:et|and|but|mais|oh|ah|euh|so|ok|okay) )*(?:no|non|nan|nah),? (?:not|wait|the|my|it|he|she|they|we|i|you|that|this|its|it's|that's|i'm|le|la|les|il|elle|ils|elles|on|je|j'ai|c'est|mon|ma|mes|plutot|en fait|attends?)\b(?! (?:more|need|veux|peux|vais|want|wanna|won't|can't|don'?t|do not|dois|refuse)\b)")      # « no the bench broke » : une correction, pas un interdit
TOUR = re.compile(r"\b(?:(?:no|non|nan|nah|nope)(?=\s*[,.;!?]|\s+(?:wait|no|non|attends?|actually|en fait|finalement|pardon|sorry|focus|scratch|forget|oublie|juste|just)\b)|wait|attends?(?! (?:que|de|le|la)\b)|finalement|actually|en fait|scratch that|never ?mind)\b")
RESTE = re.compile(r"\b(?:one|a single|1) thing\b|\b(?:une seule|1 seule) chose\b|\bfocus\b|\b(?:just|only|juste|seulement|uniquement) (?:the|a|an|one|le|la|les|l'|un|une)\b|\bque (?:le|la|les|l') ?\w+ (?:alors|du coup|finalement)\b|\bnothing else\b|\brien d'autre\b")
TROP = re.compile(r"\b(?:no|non|nan|nah),? (?:wait,? )?(?:that's|thats|it's|its|c'est|ca fait) (?:way |a bit |un peu |beaucoup )?(?:too much|too many|trop)\b"); JUSTE = re.compile(r"(?:(?<=[,.;!?] )|(?<=\bso )|(?<=\bdonc ))(?:just|only|juste|seulement|que)\b")      # « confetti, fireworks, a dance, no that's too much. just confetti »
_BOUT = r"(?=\s*(?:[,.;!?]|$)| (?:actually|please|stp|svp|lol|mdr|either|at all|du tout|finalement|hein|ok|okay|(?:to|a) (?:him|her|them|lui|eux|elle|personne|anyone)|(?:in|dans) (?:the|le|la|l'|my|mon|ma) ?(?:letter|e?mail|message|text|texte|speech|lettre|discours|courriel))\b)"      # « don't write it too big » ne retire rien : seule la taille est visee
RETIRE = re.compile(r"^[\s,.;!?]*(?:(?:actually|no|non|nan|wait|attends?|en fait|finalement|enfin|and|et|mais|but|oh|ah|well|bon)[ ,]+)*(?:(?:don'?t|do not) (?:say|mention|write|put|include|tell (?:him|her|them)) (?:that|this|it)\b"+_BOUT+r"|(?:ne )?(?:le |l')?(?:dis|mets|ecris|marque) (?:pas|rien) (?:ca|cela)\b"+_BOUT+r"|(?:ne )?parle pas de (?:ca|cela)\b"+_BOUT+r"|forget (?:that|it|about (?:that|it))\b(?! (?:the|we|i|you|he|she))|oublie(?: ca| cette idee)?(?=\s*(?:[,.;!?]|$))|scratch that|never ?mind(?! the)|laisse tomber(?! (?:le|la|les|l')))")
EXIGE = re.compile(r"\b(?:must|should|has to|have to|needs?|gotta|faut|faudrait|doi(?:t|s|vent)|devrai\w*|(?:c'est|it'?s|that'?s) (?:pour|for))\b")      # « no it must be waterproof », « non c'est pour ma grand-mère » : corrige, mais demande aussi
def corrige(y): return bool(CORRIGE.search(y)) and not EXIGE.search(y)
def laches(t):
    """« une fête, de la musique, une boule disco, non, une seule chose, le bowling » : les idées enumerees avant ce resserrement sont abandonnees."""
    Z = []
    for m, r in [(m, RESTE) for m in TOUR.finditer(t)]+[(m, JUSTE) for m in TROP.finditer(t)]:
        if (f := r.search(t, m.end(), m.end()+130)) and (r is JUSTE or proche(m[0], t[m.end():f.start()], f[0])): Z.append(t[max([x.end() for x in re.finditer(r"[.!?\n]\s", t[:m.start()])] or [0]):f.start()])      # la raison (« chat says that's too much ») part avec les idées
    return Z
def proche(tour, entre, reste):
    """« a slide, a pool, no, that would cost a fortune, just the swing » : le resserrement repond au « non ». « a tent, a stove, actually it rains a lot there, and only the kids can swim » : il parle d'autre chose, la tente reste."""
    if re.fullmatch(r"(?:[\s,.;:!?]|\b(?:wait|attends?|finalement|actually|en fait|scratch that|never ?mind|nope|nah|no|non|nan|it's|it is|c'est|i want|i need|we need|je veux|il faut|il me faut|on garde|on prend|let's (?:do|have|keep)|keep|garde|ok|okay|yeah|yes|oui|ouais|well|bon|mais|but|and|et|so|donc|alors|also|focus|maybe|peut-etre)\b)*", entre): return True
    return bool(re.match(r"no|non|nan|nah|nope|scratch|never", tour)) and "focus" not in reste and not re.search(r"\b(?:and|et|but|mais|or|ou)\s*$", entre)
def repris(m, suite): return bool(re.search(r"\b(?:no|non|nan|nah|not|pas|oublie|forget|drop)\b,? (?:(?:not|pas|the|le|la|les|de|du|des|d'|l') ?){0,2}"+re.escape(m)+r"\b", suite))      # « half, no not half »
DONNE = re.compile(r"(?:(?:et|and|puis|then|also|aussi|please|stp|ok|okay|bon|alors|so) )*((?:sors?|donne|fais|fournis|trouve|ecris|balance|file|envoie|prepare|dessine|genere|redige|propose|montre|ponds?|liste)(?=[ -]moi\b)|(?:give|show|send|get|make|find|write|draw|build)(?= me\b))[ -](?:moi|me) (?!confiance|signe|peur|mal\b|rire|plaisir|penser|marrer|chier|laugh|cry|sick|feel|look|want|wrong|crazy|started|a break|une pause)")      # le verbe d'une demande ne compte pas : « sors moi la liste » est rendu par « fournis-moi la liste »
DEMANDE = re.compile(r"(?:(?:et|and|puis|then|also|aussi|please|stp|mais|but) )*(?:merci d(?:e |')(?!votre|notre|autre)(?=(?:bien )?\w+(?:er|ir|re)\b)(?!(?:m'|me |nous |bien )?(?:aider|repondre|dire|faire|lire|comprendre)\b)|(?:mets|rajoute|ajoute|garde|prevois|inclus|insere|enleve|retire|supprime|add|put|keep|include|insert|remove) (?!(?:me|moi|ca|it|that|this|going|ca|on|up|in mind)\b))")
NIE = re.compile(r"\b(?:zero|out|off|left alone|leave|laiss\w*|gard\w*|keep\w*|intacte?s?|tels? quels?|unchanged|allerg\w*|refus\w*|detest\w*|hate\w*|dislike\w*|autre\w*|other|else|retir\w*|enlev\w*|supprim\w*|remov\w*|interdi\w*|prevent\w*|empech\w*)\b")
SOUHAIT = re.compile(r"(?:(?:et|and|also|aussi|mais|but|so|donc|puis|then) )*(?:(?:i|we) (?:want|need|would like|gotta have)|i'd like|(?:je|on) (?:veu[xt]|voudrai[st]|aimerai[st])|il (?:me |nous )?faut) (?:an?|the|some|une?|le|la|les|des|du|de la|my|mon|ma|mes) (?!(?:\w+ )?(?:hands?|advice|avis|answers?|reponses?|help|aide|conseils?|ideas?|idees?|solutions?|opinions?|break|pause|miracle|max\w*|minimum|results?|resultats?|plans?|coup|resume|summary|version|texte?|list\w*|explanation|explication|favou?r|service|minute|second\w*|job|change|changement|difference)\b)")
_RAISON = r"\b(?:et|and|mais|but|puis|then|car|because|parce|sinon|otherwise|il|ils|elle|elles|he|she|they|it's|c'est)\b"
def vises(y):
    """Ce qu'un interdit vise, meme en deux lettres : « ne parle pas de son ex évidemment » : ex."""
    y = re.sub(r"\b[a-z]+n't\b", " ", y)                                                    # « don't touch them » visait « don »
    return [m for m in re.findall(r"[a-z]{2,}", re.split(_RAISON, y)[0]) if m not in FR and m not in EN and m not in PETITS and m not in VIDES and m not in ("ne", "me", "te", "se", "ni", "pas", "ca", "as", "at", "by", "he", "us", "surtout", "ceci", "cela", "these", "those", "jamais", "never", "sans", "without", "aucun", "aucune", "any", "use", "parle", "parler", "touche", "toucher", "utilise", "ajoute", "add", "put", "say", "tell", "mention", "mentionne", "include", "change", "touch")]
def tenu(y, i, s, d):
    """L'interdit est-il dans le texte rendu ? Oui si ce qu'il vise y est nie ; « ne parle pas de ça » : si le texte interdit quelque chose. None : le texte en parle sans le nier, ou n'en parle qu'a moitie, un autre controle s'en charge."""
    O = vises(y[i.end():]) or vises(y); Z = [z for z in re.split(r"[.!?;\n]", s) if NIER.search(z) or NIE.search(z)]
    if not O: return bool(Z)
    if any(re.search(r"\b"+re.escape(m if len(m) < 5 else m[:max(4, len(m)-2)]), z) for z in Z for m in O): return True
    return None if any(m in d if len(m) > 2 else re.search(rf"\b{m}\b", s) for m in O) or re.search(r"\b(?:only|exclusively|seulement|uniquement|exclusivement|rien que|nothing but)\b|\w-free\b", s) else False      # « no text » : « an image-only poster »
LANGUES = {"anglais": "engl", "english": "angl", "francais": "fren", "french": "fran", "allemand": "germ", "german": "alle", "espagnol": "span", "spanish": "espa", "italien": "ital", "italian": "ital", "chinois": "chin", "chinese": "chin", "portugais": "port", "portuguese": "port", "arabe": "arab", "arabic": "arab", "japonais": "japa", "japanese": "japo"}
def renonce(y, avant, d):
    """« make it gold. no, not gold, green » : l'or, propose puis retire, a disparu du texte ; c'est ce qui etait demande. « not tiny », jamais propose avant, est une vraie limite."""
    return bool(re.fullmatch(r"(?:(?:no|non|nan)[ ,]+)?(?:not|pas) [a-z']+(?: [a-z]+)?\W*", y)) and bool(O := [m for m in vises(y) if m != "not"]) and all(re.search(rf"\b{m}\b", avant) and m not in d for m in O)
@vite.retenir(cle=lambda: getattr(A_, "DOUX", None))
def traduit(x, sortie, lang):
    try: from recoudre import _traduit; return _traduit(x, sortie, lang)
    except Exception: return False
def oublis(texte, sortie, lang="fr", maxi=2):
    """Les morceaux du message dont presque rien ne se retrouve dans le texte reecrit."""
    from bavard import degre as passe
    if re.search(r"^\s*[«\"]", sortie): return []
    from analyse import langue, melange; from revision import LETTRES; import parler
    s = cle(sortie); p = preparer(parole(texte), lang); D = []; mixte = melange(re.findall(r"[a-z']+", cle(texte))); sort = langue(re.findall(r"[a-z']+", s))
    L = [x.strip() for x in LIENS.split(p) if x and x.strip()]; vus = set(); V = _voisins({m for x in L for m in pleins(x)}|set(re.findall(r"[a-z]{3,}", s+" "+s.replace("-", ""))), lang); d = Dit(sortie, lang, V); t = cle(p); Z = laches(cle(texte)); j = 0
    for x in L:
        y = cle(x); j = max(j, t.find(y, j)); suite = t[j+len(y):]
        if m := re.search(r"\b(?:en|in) ("+"|".join(LANGUES)+r")\b", y):                       # « réponds en anglais » perdu change tout ; « in English » va de soi dans un texte rendu en anglais
            if m[1][:4] not in s and LANGUES[m[1]] not in s and m[1] not in (("francais", "french") if sort == "fr" else ("anglais", "english")): D.append((9, x)); continue
        if bavardage(x, sortie, texte) or REVIREMENT.search(x) or corrige(y): continue      # une correction (« non pardon ») disparait, c'est normal
        if traduit(x, sortie, lang): continue                                               # argot deja rendu en clair
        if RETIRE.match(suite) or len(y.split()) <= 5 and any(y in z for z in Z) or len(y.split()) <= 4 and CORRIGE.match(suite.lstrip(" ,.;")): continue
        if renonce(y, t[:j], d): continue
        i = INTERDIT.search(y)
        if i and not mixte and not re.search(r"\d", y) and re.search(r"[a-z]", y[i.end():]):
            q = tenu(y, i, s, d)
            if q is False: D.append((9, x))
            if q is False or q and (len(z := re.split(_RAISON, y[i.end():], maxsplit=1)) < 2 or re.search(r"\b(?:meme s'?|meme quand|even (?:if|when|though))\s*$", z[0])): continue
            if q: y = z[1]                                                                    # « pas de noix il est allergique au sésame aussi » : l'interdit est tenu, la suite se cherche encore
        if mixte and langue(re.findall(r"[a-z']+", y)) != sort: continue                       # un morceau francais dans un texte rendu en anglais : tous ses mots changent, rien n'est perdu
        M = [m for m in pleins(y) if racine(m) not in vus]; n = re.findall(r"\d+", y)
        if n and all(_dit(k, y, s) for k in n) and len(M) < 5: continue                        # « au bout de 50 calls je me mange des 429 » : les deux chiffres sont la, la phrase aussi
        if lang == "fr": A = parler.argot("fr"); M = [m for m in M if m not in A and (parler.connu(m, "fr") or not parler.connu(m, "en"))]      # « retry » -> « nouvelle tentative », « caisse » -> « voiture » : traduit
        M = [m for m in M if not (m in LETTRES and re.search(r"(?<!\d)"+LETTRES[m]+r"(?!\d)", s))]      # « cinquante balles » -> « 50 euros »
        if q := DONNE.match(y): M = [m for m in M if m != q[1]]
        perdus = [m for m in M if m not in d and not repris(m, suite)]
        if len(perdus) >= 2 and len(perdus) > .66*len(M): D.append((len(perdus)/len(M)*len(perdus)*(.1 if passe(x, texte) else 1), x))      # sans doute dit en passant : apres tout le reste
        elif len(M) == len(perdus) == 1 and not n and (q or DEMANDE.match(y) or SOUHAIT.match(y)): D.append((1, x))        # « et mets les réponses à la fin », « I want a discord bot » : un seul mot plein, mais une demande entiere
    if D: from notes import redit; D = [z for z in D if z[0] == 9 or not redit(z[1], texte, sortie)]      # des fautes de frappe corrigees ne sont pas des oublis ; un interdit ou une langue perdus (9) restent toujours
    D = sorted(D, reverse=True)[:maxi]
    return [x for x in L if any(x == d for _, d in D)]
REMPLACE = re.compile(r"[\s,.;]*(?:(?:enfin|non|nan|no|ou|or|wait)[ ,]+)*(?:plutot|rather|i mean)\b|[\s,.;]*enfin (?:[\w']+ ){1,3}plutot\b")      # « drôle, enfin tendre plutôt »
def seuls(texte, sortie, lang="fr", maxi=2):
    """Un mot isole entre deux virgules, disparu : « une touche pour le passer, echap, ». Trop court pour `oublis`, et pourtant c'est la reponse. L'IA confirme ensuite. Des voisins disparus ensemble font un seul doute."""
    s = cle(sortie); D = []; P = re.split(r"[,.;:!?\n]+", texte); V = _voisins({m for x in P for m in pleins(x)}|set(re.findall(r"[a-z]{3,}", s)), lang); d = Dit(sortie, lang, V); t = cle(texte); Z = laches(t); j = 0; avant = -2
    for i, x in enumerate(P):
        j = max(j, t.find(cle(x), j)); suite = t[j+len(x):]
        x = re.sub(r"\bj([bcdfgklmnpqrstv]\w+)", lambda m: "je "+m[1] if m[1] in VIDES or m[1] in ("vais", "suis", "dois") else m[0], x); y = cle(x).strip(); M = re.findall(r"[a-z]+", y)      # « jfais quoi » : aucun mot plein ; « jpeg » et « json » en sont
        if not 1 <= len(M) <= 2 or not (p := pleins(x)) or REVIREMENT.search(x) or CORRIGE.search(y) or INTERDIT.search(y) or RESTE.search(y) or bavardage(x, sortie, texte) or any(m in d for m in p) or re.search(r"\d|\b(?:it|ca|sera|forget|drop|oublie|laisse|voila|one more)\b", y): continue
        if RETIRE.match(suite) or REMPLACE.match(suite) or any(y in z for z in Z) or all(repris(m, suite) or re.search(r"\b(?:don'?t|do not|pas)\b[^.!?,;]{0,25}\b"+m[:4], suite) for m in p) or CORRIGE.match(suite.lstrip(" ,.;")) or renonce(y, t[:j], d): continue
        from notes import redit
        if redit(x, texte, sortie): continue
        if avant == i-1: D[-1] += ", "+x.strip()
        else: a = P[i-1].strip() if i else ""; D.append((a[-40:].split(" ", 1)[-1] if len(a) > 40 else a)+", "+x.strip() if len(a.split()) > 2 and any(m in d for m in pleins(a)) else x.strip())      # « une touche pour le passer, echap » se comprend ; seul, « echap » non
        avant = i
    return D[:maxi]
def clair(x, texte):
    """Un doute reduit a un nombre (« 60 ») ne se comprend pas : on montre le morceau du message ou il se trouve, « jveux du 60 »."""
    if len(re.findall(r"[^\W\d_]{3,}", x)) or not (n := re.findall(r"\d+", x)): return x
    for m in re.finditer(r"(?:[^,.;:!?\n]|(?<=\d)[.,:](?=\d))+", texte):
        if re.search(rf"(?<!\d){n[0]}(?!\d)", m[0]) and len(m[0].split()) > 1:
            M = m[0].split(); i = next(k for k, w in enumerate(M) if re.search(rf"(?<!\d){n[0]}(?!\d)", w)); return " ".join(M[max(0, i-6):i+5])      # assez pour se comprendre, assez court pour se lire d'un coup d'oeil
    return x
RELIRE = {"fr": """On te donne un texte, puis un morceau du message d'origine. Cherche où le texte dit cette idée, même avec d'autres mots.
Si le texte la dit, recopie exactement les quelques mots du texte qui la disent. Si le texte ne la dit nulle part, écris : rien. Si le morceau n'est qu'une façon de parler, une hésitation ou une plaisanterie, écris : bavardage.""",
"en": """You get a text, then a piece of the original message. Find where the text says this idea, even in other words.
If the text says it, copy exactly the few words of the text that say it. If the text says it nowhere, write: nothing. If the piece is only a way of speaking, a hesitation or a joke, write: chatter."""}
EXR = {"fr": [("Texte : Répare le portail, il grince beaucoup depuis l'orage.\nMorceau : il fait un boucan pas possible", "il grince beaucoup"), ("Texte : Répare le portail, il grince beaucoup depuis l'orage.\nMorceau : et repeins le en vert", "rien"), ("Texte : Écris à mon oncle que je ne viendrai pas. Le message doit rester gentil.\nMorceau : dis pas pourquoi je viens pas", "rien"), ("Texte : Écris à mon oncle que je ne viendrai pas. Le message doit rester gentil.\nMorceau : faut pas que ça le vexe", "doit rester gentil"), ("Texte : Écris à mon oncle que je ne viendrai pas. Le message doit rester gentil.\nMorceau : sinon il va me massacrer mdr", "bavardage")],
"en": [("Text: Fix the gate, it has been squeaking a lot since the storm.\nPiece: it makes a hell of a noise", "squeaking a lot"), ("Text: Fix the gate, it has been squeaking a lot since the storm.\nPiece: and paint it green", "nothing"), ("Text: Write to my uncle that I am not coming. Keep the message kind.\nPiece: don't tell him why", "nothing"), ("Text: Write to my uncle that I am not coming. Keep the message kind.\nPiece: don't want him to be upset", "Keep the message kind"), ("Text: Write to my uncle that I am not coming. Keep the message kind.\nPiece: he's gonna kill me lol", "chatter")]}
def confirmer(m, D, sortie, lang="fr"):
    """L'IA relit chaque oubli possible et cite les mots qui le disent. Une citation absente du texte ne prouve rien : le doute reste."""
    en = lang == "en"; R = []; plat = lambda x: " ".join(re.findall(r"[a-z0-9]+", cle(x)))
    for x in [x for i, x in enumerate(D) if not any(x in y or y in x for y in D[:i])]:       # « chat noir » trouve deux fois : une seule question
        if bavardage(x, sortie): continue                                                    # rien a demander a l'IA : trois faux doutes sur dix venaient de la, et chaque question coute quelques secondes
        r = plat(m.dire(RELIRE[lang], EXR[lang], ("Text: " if en else "Texte : ")+sortie[:2600].replace("\n", " ")+("\nPiece: " if en else "\nMorceau : ")+x, 24, 0, 7))
        if r not in ("bavardage", "chatter") and (r in ("rien", "nothing", "") or len(r) < 3 or " "+r not in " "+plat(sortie) or not any(k.isdigit() or len(k) > 2 and k not in FR and k not in EN and k not in PETITS for k in r.split())): R.append(x)      # « make the » ou « et le » ne prouve rien
    return R
