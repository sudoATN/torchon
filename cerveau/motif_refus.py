"""Les revirements motives : « 14 h, non 15 h c'est trop tard » garde 14 ; « non 15 h c'est mieux » prend 15 ; « 15 h c'est trop tard donc 14 », « finalement la premiere idee ».
UN SEUL ENDROIT decide. verdicts(texte) rend pour chaque revirement la valeur gardee, les valeurs rejetees et « sur ». Tout le reste du code obeit :
  sur      : eclaircir(texte) recrit le passage sans rien d'ambigu ; accorder() et trancher() alignent revision.py, analyse.py et avis.py sur la meme decision ;
  incertain : personne n'y touche (respecter), l'IA lit le message tel quel, et doute() montre les deux valeurs si le texte final n'en garde qu'une.
« Sur » se merite. Il faut : une raison connue ET lue jusqu'au bout de la phrase (_acheve) ; un sens (« trop tard ») qui colle dans toutes les lectures, car les jours, les mois et l'heure tournent (_ecart) ; des unites comparables ; une seule personne qui parle (tiers). Sinon : incertain.
Un « non B » suivi d'une phrase qu'on ne comprend pas (_proposition) est incertain aussi : se taire laisserait revision.py et avis.py trancher seuls.
Un simple « 14, non 15 » sans raison ni renvoi n'est pas pour ici : revision.py et avis.py le lisent tres bien.
Comment : les valeurs du message (avis.scanner) forment une chaine quand TOUT ce qui les separe est connu (non, plutot, pas, donc, une raison). Un seul mot inconnu casse la chaine : on se tait."""
import re
from ligature import lie
from functools import lru_cache
from avis import cle, scanner, accord, LETTRES, VIDES, FAMILLES, ORDRES, _num
from revision import FAMILLE, masque, natures
from nombres import masquer
def _r(x): return re.compile("(?:"+x+r")(?![\w'-])")

# ---------- les mots d'une raison ----------
_HAUT = r"(?:tard|long(?:ue)?s?|cher|chere|chers|cheres|loin|grande?s?|gros(?:se)?s?|haut|haute|beaucoup|nombreux|lourde?s?|eleve|elevee|late|long|expensive|far|big|large|much|many|high|heavy|pricey|steep)"
_BAS = r"(?:tot|courte?s?|peu|petite?s?|juste|serree?|bas|basse|leger|legere|faible|early|short|few|little|small|low|tight|cheap|soon)"
_CHER = re.compile(r"(?:cher|chere|chers|cheres|expensive|pricey|steep|cheap|juste|loin|far|grande?s?|big|large|petite?s?|small|lourde?s?|heavy|leger|legere|serree?|tight)$")      # ces mots-la ne disent rien d'une heure ou d'un jour
_STOP = r"(?!(?:avant|before|apres|after|sinon|otherwise|sauf|except|unless|until|jusqu'?a?|donc|alors|so|then|non|nan|no|nah|plutot|rather|finalement|pour|for|mets|make|et|and|but|mais|car|because|en|a|au|aux|je|j'|on|i|we|disons|allez|c'est|ca|it|it's|the|le|la|les|at|to|du|dans|in|chez|if|si|say|let's|go|instead|actually|wait|attends|merci|please|stp|ou|or|que|qu'|par|with|avec)(?![\w]))"
_ADV = r"(?:vraiment|bien|un peu|un poil|beaucoup|carrement|franchement|way|far|a bit|a little|really|just|deja|already|encore|still|tellement|quand meme|largement|probably|surement|peut[- ]etre|clairement|clearly|toujours|always|aussi|also|en fait|actually|super|tres|very|so|much|honnetement|honestly)"
_C = r"(?:c ?'?est|cest|c|ce serait|ca serait|ce sera|ca sera|c ?'?etait|(?:ca|il|elle|ils|elles|ce|it|they|that|he|she) (?:est|sont|serait|seraient|sera|seront|etait|fait|font|ferait|fera|parait|semble|va etre|is|are|was|were|would be|will be|looks?|feels?|sounds?|seems?)|(?:tout|everything) (?:est|is|sera)|everything's|est|sont|serait|sera|fait|font|ferait|is|are|was|were|would be|will be|that's|it's|it'd be|it'll be|its|they're|he's|she's|looks?|feels?|sounds?|seems?)"
_AV = rf"(?:{_ADV} )*"
_BIEN = r"(?:bien|bon|bonne|beau|belle|beaux|belles|cool|stylee?s?|mignon\w*|drole|classe|fort|good|nice|cute|cool|pretty|genial\w*|dar|swag|frais|fraiche|ouf|stylax|chouette|sympa\w*|sweet|awesome|fun|canon|bombe|top|feu|ouf|delire|tuerie|la classe)"
_PIRE = r"(?:cher|chere|chers|complique\w*|risque\w*|loin|dure?s?|difficiles?|galere|bruyant\w*|moches?|lente?s?|penible|fatigant\w*|expensive|complicated|risky|far|difficult|noisy|crowded|annoying|boring|tiring)"
_DEFAUT = r"(?:sombres?|nuit|noire?s?|clair(?:e|es|s)?|foncee?s?|pales?|ternes?|fades?|tristes?|agressi(?:f|fs|ve|ves)|criarde?s?|voyante?s?|flash\w*|sinistres?|froide?s?|chaude?s?|sales?|vieux|vieille?s?|dure?s?|difficiles?|faciles?|lente?s?|rapides?|vite|salee?s?|sucree?s?|grasse?s?|gras|epicee?s?|banale?s?|serieu(?:x|se|ses)|strictes?|large?s?|etroite?s?|chargee?s?|pleine?s?|vides?|bruyante?s?|violente?s?|simples?|enfantine?s?|kitsch|ringarde?s?|formel\w*|familiere?s?|humides?|techniques?|epaisse?s?|epais|fine?s?|mince?s?|lointaine?s?|risquee?s?|compliquee?s?|fatigante?s?|penibles?|chiante?s?|moches?|laide?s?|nul(?:le)?s?|dangereu(?:x|se|ses)|fragiles?|molle?s?|mou|acides?|amere?s?|fort en gout)"      # « trop » + un defaut : un reproche. « trop » + un mot qui n'est pas ici : on ne sait pas (« trop joli »)
_LAID = r"(?:moches?|laide?s?|nul(?:le)?s?|affreu(?:x|se)|horribles?|ec(?:oe|o|e)urante?s?|fermee?s?|prise?s?|completes?|complet|occupee?s?|impossibles?|ferie|mort|chiante?s?|ridicules?|nazes?|pourrie?s?|debiles?|awful|ugly|terrible|closed|booked(?: up)?|full|busy|taken|gross|disgusting|boring|bad|ridiculous|unavailable|sold out|horrible|worse|pire|a pain|not happening|no good|useless|no use|a (?:bank |public )?holiday|en (?:conges?|vacances|travaux|greve)|on strike|under construction)"
_NET = r"(?:closed|complet|completes?|booked(?: up)?|full|sold out|impossible|taken)"
_NONBON = r"(?:possibles?|bon|bonne|bien|ideal\w*|pratiques?|dispo\w*|libres?|ouverte?s?|top|terribles?|ouf|jolie?s?|beau|belle|genial\w*|jouables?|faisables?|raisonnables?|great|good|ideal|available|free|open|nice|working|doable|practical|realistic|realiste|la peine|mieux|better|parfaite?|perfect|ideale?)"
_JAM = r"(?:jamais|guere|mal|nulle part|never|hardly|nowhere|rien)"
_BLOC = (r"(?:je |j'|on |tu )?(?:ne |n')?(?:peux|peut|pourrai|pourra|pourrait|pourrais) pas(?: la| le| les)?(?: faire)?|j'?peux pas|(?:ca |il |elle |ils |elles )?(?:ne |n')?(?:me |m'|nous )?(?:rentre|rentrent|rentrera|marche|marchent|marchera|passe|passent|passera|va|vont|ira|tient|tiennent|tiendra|suffit|suffira|colle|convient|arrange|fonctionne|fait) (?:pas(?: du tout)?|jamais|guere|mal|plus(?=\s*(?:$|[,.;!\n])))|(?:it |they |that )?(?:never|hardly) (?:fits?|works?|works out|does)|(?:il )?y ?'?a (?:deja )?(?:personne|rien|(?:pas|plus) (?:de place|de table|rien))|there(?:'s| is| are)? (?:nobody|no ?one|no (?:room|space|place|table|seats?|slots?))(?: left)?|(?:nobody|no ?one)(?:'s| is| will be)? (?:there|home|free|around|available)|ca (?:ne |n')?(?:le |va le )?(?:fait|faire) pas|"
         r"(?:i|we|you|he|she|they) ?(?:can'?t|cannot|won'?t)(?: (?:do|make)(?: (?:it|that))?)?|can'?t(?: make it)?|(?:it |they |that )?(?:won'?t|doesn'?t|don'?t|can'?t|wouldn'?t) (?:fit|work|open|do)|(?:il )?y ?'?a (?:deja )?trop de [a-z]+|there(?:'s| is| are) too (?:much|many) [a-z]+|(?:je |j')?(?:n')?aime pas(?: trop)?|i (?:don'?t like|hate)(?: it| that)?|ca (?:craint|pue|coince|bloque)|(?:(?:il|elle|ca|on|ils|elles|c'est) )?ferme(?:nt)?(?= le [a-z]+di\b)|(?:(?:it|they|he|she) )?close[sd]?(?= on )|(?:it |that )?sucks|bof(?: bof)?")
_OUI = (rf"(?:c ?'?est|cest) parti|(?:{_C} )?{_AV}(?:mieux|better|parfaite?s?|perfect|ideale?s?|ideal|nickel|impec\w*|great|suffisant\w*|enough|plenty|raisonnables?|reasonable|preferable)(?: (?:comme ca|like that))?|{_C} {_AV}(?:bien|bon|bonne|good|fine|ok|okay|top|cool|assez|large|jouables?|faisables?|possibles?|doable|libres?|dispo\w*|ouverte?s?|free|open|available|jolie?s?|belle|beau|nice|nicer|cheaper|closer|easier|quieter|safer|warmer|prettier|clearer|simpler|fairer|cleaner|smoother|comfier|cozier|softer|brighter|faster|quicker|healthier|fresher|stronger|plus sympa|pas mal|not bad|pas (?:grave|cher|chere)|la bonne|le bon|the right one|the one|what i want|ce que je veux|ce qu'il faut)|"
        r"(?:ca |it |that |they )?(?:me |m'|nous )?(?:va|suffit|suffira|ira|passe|marche|marchera|rentre|colle|convient|arrange|tient|works?|fits?|will do|will work|does it|should do|le fait)(?! (?:pas|plus|a|au|aux|en|vers|chez|de|dans|to|in|on|for|out)\b)(?: (?:bien|mieux|nickel|parfaitement|large|better|fine|well|great|perfectly|too))?|(?:je|i|on|we) (?:prefere|prefer)(?: ca| that| it)?|(?:ca|it|that|on|we|everyone|tout le monde) (?:(?!(?:pas|not|jamais|never|plus|no)\b)[a-z']+ ){1,3}(?:mieux|better)")
_PRED = (r"(?:(?:ne |n')?(?:peut|peuvent|peux|pourra|pourront|veut|veulent|sera|seront|est|sont|suis) (?:pas|plus)(?: la| libres?| dispo\w*| possible| ouvert\w*| rentree?)?|(?:can'?t|cannot|won'?t|isn'?t|aren'?t|not|am not|is not|are not)(?: make it| come| be there| free| available| around| there| in| open)?|travaille(?:nt|s)?|bosse(?:nt|s)?|works?|working|"
         r"(?:(?:est|sont|suis|sera|is|are|am|will be|'m) )?(?:deja |already |en |toujours )?(?:absente?s?|occupee?s?|busy|prise?s?|vacances|conge|conges|deplacement|formation|reunion|partie?s?|away|off|out|closed|fermee?s?(?! [aà]\b)|completes?|complet|booked|full|taken|malade|sick|travelling|traveling)|(?:a|ont|ai|has|have|got) (?:deja |already )?(?:cours|dentiste|piscine|foot|danse|sport|rdv|rendez-vous|reunion|exam|boulot|classe?|practice|training|work|school|a meeting|une reunion|un rendez-vous|un rdv|the dentist|un truc|something))")
_GENS = "|".join(sorted({*FAMILLES["proche"], *(w for w, n in FAMILLE.items() if n == "prenom")}, key=len, reverse=True))
_SUJ = rf"(?:j'|i'm|im|he's|she's|they're|we're|je|on|il|elle|ils|elles|i|we|he|she|they|tout le monde|everyone|(?:(?:mon|ma|mes|my|le|la|the|son|sa|notre|our) )?(?:{_GENS})(?: (?:et|and) (?:{_GENS}))?|(?:le|la|les|l'|the|mon|ma|my|notre|our) ?(?!(?:meme|same|plus|premier|first)\b)[a-z][a-z'-]{{2,}})"
_R = [("trop", _r(rf"(?:{_C} )?{_AV}(?:(?P<p>pas|not) )?(?:trop|too)(?: (?:de |d')?(?:(?P<adj>much|many)(?: {_STOP}[a-z]{{3,}})?|{_STOP}(?P<adj2>[a-z]{{3,}})))?")),
      ("assez", _r(rf"(?:{_C} )?{_AV}(?:pas|not)(?: {_ADV})? (?:(?:assez|enough|suffisant\w*|sufficient)(?: {_STOP}(?P<adj>[a-z]+))?|(?P<adj2>[a-z]+) enough)|(?:(?:it|they|that) )?(?:won't be|wouldn't be|isn't|aren't|ain't|will not be) (?:enough|sufficient)|(?:{_C} )?insuffisant\w*|(?:{_C} )?insufficient")),
      ("laid", _r(rf"{_C} {_AV}{_LAID}|{_C} (?:plus|no longer) (?:possible|dispo\w*|libres?|available|free|la peine)|(?:{_C} )?{_AV}(?:pas|not|jamais|never) (?:(?:super|tres|very|vraiment|really|so) )?{_NONBON}|(?:(?:it|they|that) )?(?:won't be|wouldn't be|isn't|aren't|ain't|will not be) {_AV}{_NONBON}|{_NET}")),
      ("plus", _r(rf"{_C} {_AV}(?P<c>plus|more|moins|less) (?P<adj>(?!(?:than|que|de|qu)\b)[a-z]+)|{_C} {_AV}(?P<k>later|earlier|bigger|smaller|longer|shorter|higher|lower)")),
      ("bloc", _r(_BLOC)), ("bien", _r(rf"(?:{_OUI})(?! {_JAM}\b)")), ("faible", _r(rf"{_SUJ} ?{_PRED}"))]

# ---------- ce qui relie deux valeurs ----------
_PETIT = r"(?:a l'|a|au|aux|en|in|at|on|for|pour|le|la|les|l'|un|une|des|the|an|de|du|d'|with|avec|dans|sur|chez|to|vers|around|genre|juste?|just|only|seulement|celui|celle|ceux|ceci|the one|one|plus|about|environ|by|mon|ma|my|c'est|ce sera|ca sera|ce serait|it's|it is|that's|that|it|jusqu'a|until|avant|apres|before|after|maxi?|minimum)"
_NON = r"(?:non(?! plus)|nan|nn|naan|no|nope|nah)"
_COR = (r"(?:ou plutot|or rather|or better|ou mieux|plutot|plutto|rather|instead|finalement|en fait|enft|en vrai|actu?ally|enfin|attends?|attendez|wait|hold on|hang on|pardon|sorry|oups|oops|my bad|disons|on (?:va )?di(?:t|re)|let's say|say|scratch (?:that|it)|forget (?:that|it)|oublie ca|donc|dc|du coup|alors|so|then|change (?:(?:ca|it|that) )?(?:en|to|pour))")
_VERBE = (r"(?:(?:re)?mets|mettons|mettez|fais|faisons|prends|prenons|make|let's (?:do|go (?:with|for)|make|keep|use|try)|go (?:with|for)|(?:on )?(?:part|reste|repart|garde|prend|met|fait)(?: sur| pour| a)?|va pour|"
          r"je (?:prefere|dirais|veux|prends|garde|mets)|i(?:'d| would| want|'ll| will)? ?(?:prefer|say|want|rather|take|go with|go for|keep)|on y va (?:pour|a)|partons (?:sur|pour)|use|keep|garde|reste a|tant pis|autant|better)(?:[- ](?:le|la|les|moi|en|it|them|that|ca))?(?: (?:plutot|rather|sur|pour))?")
_OU = r"(?:ou(?: alors| bien| peut[- ]etre)?|or(?: maybe)?|voire|sinon|peut[- ]etre|maybe|perhaps|et si on (?:disait|mettait))"
_HES = r"(?:ah+|oh+|euh+|heu+|uh+m?|um+|hum+|hm+|ben|bah|bon|well|ouais|oui|yes|yeah|ok|okay|mais|but|allez|hein|lol|mdr|haha|like|putain|merde|zut|mince|shit|damn|du tout|merci|thanks|please|stp)"
_PAS = r"(?:(?:surtout |et |and )?(?:pas|not)|(?:on )?(?:oublie|laisse tomber|zappe|forget(?: about)?|skip|scratch|drop)(?! (?:ca|that|it)\b))"
_T = [*_R, ("pas", _r(_PAS)), ("cor", _r(_COR)), ("verbe", _r(_VERBE)), ("ou", _r(_OU)), ("et", _r("et|and|puis")), ("car", _r("car|parce que|pcq|because|cause|since|vu que|puisque")), ("non", _r(_NON)), ("hes", _r(_HES)), ("petit", re.compile(rf"{_PETIT}(?:(?<=')|(?![\w'-]))"))]
_SEP = re.compile(r"[\s,;:.!…()–—-]+"); _SUITE = re.compile(r"(?:pour|for|a|to|chez|with|avec|dans|in|since|vu|parce que|because|car|comme|quand|when|le|la|les|the|du|de|on|at|sur|before|avant|apres)\b[^,;.!?\n]*")
_DIT = re.compile(r"\b(?:dit|dis|dire|repond\w*|said|says?|told|tells?|answer\w*|ou|or) $")
class Raison:
    """pol : -1 la valeur est rejetee, +1 confirmee, 0 on ne sait pas. sens : « H » trop haut, « B » trop bas. fort : elle parle surement de la valeur."""
    __slots__ = ("pol", "sens", "fort", "s", "e", "virgule", "lie", "copule", "nue", "seche", "apres", "temps")
def _raison(nom, m, s):
    r = Raison(); r.s, r.e = s+m.start(), s+m.end(); r.pol, r.sens, r.fort, r.virgule, r.lie, r.apres = -1, "", nom != "faible", False, False, False; g = m.groupdict(); adj = g.get("adj") or g.get("adj2") or ""; r.temps = bool(_HORLOGE.search(m[0])); r.copule = bool(re.match(_C+r"\b", m[0])); r.nue = bool(re.match(r"(?:est|sont|serait|sera|fait|font|ferait|is|are|was|were|would be|will be|looks?|feels?|sounds?|seems?)\b", m[0])); r.seche = nom in ("trop", "assez") and not r.copule
    if nom == "bien": r.pol = 1
    elif nom == "trop":
        if g["p"] or re.fullmatch(_BIEN, adj): r.pol = 1
        elif adj and not re.fullmatch(_HAUT+"|"+_BAS, adj): r.pol = -1 if re.fullmatch(_DEFAUT, adj) or re.search(r"\btoo\b", m[0]) or re.search(r"\btrop d[e']", m[0]) or (N := natures(adj)) and not any(n == "adj" for _, n, _ in N) else 0      # « trop dar », « trop chic » : compliment ou reproche ?
        else: r.sens = "B" if re.fullmatch(_BAS, adj) else "H"
    elif nom == "assez" or "suffi" in m[0]: r.sens = "H" if re.fullmatch(_BAS, adj) and adj != "juste" else "B"
    elif nom == "plus":
        r.pol = 0 if g["k"] or re.fullmatch(_HAUT+"|"+_BAS, adj) and not re.fullmatch(_PIRE, adj) else (-1 if re.fullmatch(_PIRE, adj) else 1)*(1 if g["c"] in ("plus", "more") else -1)
        if r.pol < 0 and re.fullmatch(r"cher\w*|expensive", adj): r.sens = "H" if g["c"] in ("plus", "more") else "B"
    if adj and _CHER.match(adj): r.sens = r.sens.lower()                                   # vrai pour un prix ou une quantite, muet pour une heure
    return r
def _jetons(g, s):
    """L'entre-deux decoupe en morceaux connus : [(nom, debut, fin, raison)]. None s'il reste un seul mot inconnu."""
    rate = set(); n = len(g)
    def va(p, apres, petit=False):
        m = _SEP.match(g, p); L = [("sep", p, m.end(), None)] if m else []; p = m.end() if m else p
        if p == n: return L
        if (p, apres, petit) in rate: return None
        for nom, r in _T:
            if petit and nom in _NOMS_R: continue                                            # « l'an passe » : « passe » n'est pas une raison
            m = r.match(g, p)
            if not m or m.end() == p or nom == "non" and _DIT.search(g[:p]): continue
            x = va(m.end(), nom in _NOMS_R, nom == "petit")
            if x is not None: return [*L, (nom, p, m.end(), _raison(nom, m, s) if nom in _NOMS_R else None), *x]
        if apres and (m := _SUITE.match(g, p)):                                              # « trop tard pour Paul » : la fin de la raison
            for q in [*(p+y.start() for y in re.finditer(r" ", m[0])), m.end()][:7]:
                x = va(q, False)
                if x is not None: return [*L, ("suite", p, q, None), *x]
        rate.add((p, apres, petit)); return None
    return va(0, False)
_NOMS_R = {n for n, _ in _R}
class Lien:
    """Ce qui separe deux valeurs : genre (non, cor, ou, ''), nie (« pas 15 »), raison, milieu (texte sans rapport, garde tel quel)."""
    __slots__ = ("genre", "nie", "raison", "milieu", "article", "phrase", "libre", "flou", "pur", "tiers", "conclu")
def _tourne(g, J):
    """« je peux pas avant », puis une autre valeur : la suite de la raison en change le sens, elle ne dit plus rien de sur."""
    for i, (n, s, e, _) in enumerate(J):
        r = next((x[3] for x in reversed(J[:i]) if x[3]), None)
        if r and (n == "suite" and _TOURNE.search(re.sub(r"^(?:comme|because|car|parce que|since|vu)\b", "", g[s:e])) or n == "petit" and re.fullmatch(r"avant|apres|before|after|jusqu'a|until", g[s:e])): r.pol = 0
_INCISE = re.compile(r",? (?:j'|(?:elle|il|ils|elles|on|je|ca|it|they|i|we|he|she|c'est|i'm|it's|they're|he's|she's) )[^,.;:?!\n]{2,45}(?=,)")
_CHOIX = r"(?:(?:re)?mets|mettez|prends|prenez|fais|faites|make|book|use|take|set|do|reserve|cale|choisis|pick)(?:[- ](?:le|la|les|moi|en|it|them|that|ca))?"
_TIERS = re.compile(rf"(?:(?:[,;.:]|\b(?:mais|but|while|whereas|alors que|tandis que))\s*(?:(?:et|and|mais|but) )?(?:(?:le|la|les|l'|mon|ma|mes|son|sa|notre|nos|the|my|our|his|her) ?[a-z'-]+|lui|elle|eux|elles|moi|toi|nous|vous|him|he|she|they|me|us|(?P<x>[a-z]{{3,}}))|(?:^|(?<=\s))(?<!et )(?<!and )(?<!avec )(?<!with )(?<!pour )(?<!chez )(?<!for )(?<!a )(?<!to )(?:{_GENS}))(?: (?:lui|elle|il|dit|says?|said|prefere|veut))?[\s,:]*$")
def _tiers(t):
    """« Paul veut 14 h, Marie non, 15 h c'est mieux » : deux personnes, deux avis. t : le texte entre la premiere valeur et le « non »."""
    m = _TIERS.search(t); return bool(m and (not m["x"] or m["x"] in _CONNUS or not natures(m["x"]) and not re.fullmatch(_HES, m["x"])))
_TOURNE = re.compile(r"\b(?:avant|before|apres|after|plus tot|plus tard|earlier|later|sooner|sinon|otherwise|sauf|except|unless|a moins|jusqu\w*|until|till|d'ici|que|qu|than|mais|but|si|if|quoique|although|though|tant pis|prefere\w*|prefer|mieux|better|finalement|plutot|rather|instead|parfaite?|perfect|bien|bon|ok|fine|great)\b")      # apres une raison, ces mots peuvent en retourner le sens : « je peux pas avant »
def _lien(z, a, b):
    """Le lien entre la fin d'une valeur et le debut de la suivante, ou None."""
    g = z[a:b]; J = _jetons(g, a); mil = 0
    libre = conclu = False
    if J is None and "?" not in g and (m := re.search(rf"\b{_CHOIX} (?:(?:plutot|rather|instead) )?(?:{_PETIT} )?$", g)):      # « 20 h c'est mort y a le match mets 19 h » : la raison est claire, ce qui la suit importe peu
        d = len(g)-len(g.lstrip(" ,;:")); x = next((x for n, r in _R if n in ("trop", "assez", "laid", "bloc") and (x := r.match(g, d))), None)
        if x and 0 < m.start()-x.end() < 50 and not re.search(rf"\b(?:{_NON}|{_PAS}|ou|or)\b", g[x.end():m.start()]) and (J := _jetons(g[:x.end()], a)) is not None:
            if not any(y[3] and y[3].pol < 0 for y in J): J = None
            else: J = [*J, ("suite", x.end(), m.start(), None), ("verbe", m.start(), len(g), None)]; libre = True
    if J is None and (m := re.search(r"\b(?:donc|dc|du coup|alors|so) (?P<f>[^,;.!?\n]{0,24})$", g)) and "?" not in g and len(g) < 90 and _jetons(m["f"], a) is not None: conclu = True; J = [("cor", 0, len(g), None)]      # « 400 is insane so yeah 300 » : la conclusion, si elle revient a une valeur deja dite
    if J is None and (m := re.search(r"[\s,;.]*\b(?:donc|dc|du coup|alors|so)\b(?P<f>[^,;.!?\n]{1,45})$", g)) and not re.search(r"\b(?:pas|not|non|no|ou|or|et|and|que|than)\b", m["f"]) and (J := _jetons(g[:m.start("f")], a)) is not None:      # « 15 h c'est trop tard donc cale la reunion a 14 h »
        if not any(x[3] and x[3].pol < 0 for x in J): J = None
        else: libre = True
    flou = False
    if J is None and (m := _INCISE.match(g)) and not re.search(rf"\b(?:{_NON}|ou|or)\b", m[0]) and (J := _jetons(g[m.end():], a+m.end())) is not None:      # « pas la jaune elle jure avec le canape, la grise »
        if any(x[0] not in ("sep", "petit", "cor", "verbe", "hes") for x in J): J = None
        else: flou = True; mil = 0; J = [(n, x+m.end(), y+m.end(), r) for n, x, y, r in J]
    if J is None:                                                                           # « a 14 h avec Paul et Marie, non 15 h » : le milieu reste, le lien commence a « non »
        for m in reversed(list(re.finditer(rf"(?:^|[\s,;.…!-])({_NON})(?![\w'])", g))):
            if m.start() < 80 and not re.search(r"[?\n]", g[:m.start()]) and not _DIT.search(g[:m.start(1)]) and (J := _jetons(g[m.start(1):], a+m.start(1))) is not None: mil = m.start(1); break
        if J is None: return None
    _tourne(g[mil:], J)
    if any(n == "pas" and any(x[0] not in ("petit", "sep") for x in J[i+1:]) for i, (n, *_) in enumerate(J)): return None
    l = Lien(); l.libre = libre; l.flou = flou; l.conclu = conclu; N = [x[0] for x in J]; l.tiers = bool(mil and _tiers(g[:mil])); l.pur = "non" in N and not {"verbe", "cor", "hes"} & set(N) and not re.search(r"\b(?:c'est|ce sera|it's|it is|that's) \S{0,4}$", g);      # « non 8 » tout nu. « euh non 8 », « ah non pardon 8 » : la langue a fourche, 8 est la bonne valeur
    l.milieu = mil; l.nie = "pas" in N; l.genre = "non" if "non" in N else "cor" if "cor" in N else "ou" if "ou" in N else ""
    if "car" in N and l.genre in ("", "ou"): l.genre = "car"
    if "et" in N and not l.genre and not l.nie and re.search(r"\b(?:entre|between) (?:(?:le|la|les|the) )?\S+(?: \S+){0,2}$", z[max(0, a-40):a]): l.genre = "ou"      # « entre rouge et noir »
    if "et" in N and not l.genre and not l.nie: return None                                 # « le 3 et le 5 » : une liste
    if "verbe" in N and l.genre in ("", "ou") and l.nie: l.genre = "cor"
    l.phrase = bool(re.search(r"[.!]\s", g))
    R = [x for x in J if x[3]]; l.raison = R[-1][3] if R else None; q = b
    if l.raison: k = J.index(R[-1]); l.raison.virgule = k > 0 and "," in g[mil+J[k-1][1]:mil+J[k-1][2]]; l.raison.lie = any(x in ("non", "cor") for x in N[:k]); w = N[k+1:]; l.raison.apres = "car" in N[:k] or not l.raison.seche and w == ["sep", "petit", "sep"] and bool(re.search(r"\b(?:le|on|the|tous les|every)\s*$", g)) and not re.search(r"[,;.:!]", z[l.raison.e:b])      # « le 12, non le 12 c'est pris, le 19 » : la virgule ferme la raison, elle visait le 12. « dimanche, elle ferme le samedi » : la raison vise la suivante
    for n, s, e, _ in reversed(J):
        if n == "petit" and re.fullmatch(r"(?:le|la|les|l'|the|un|une|celui|celle)", z[a+mil+s:a+mil+e]): q = a+mil+s; break
        if n != "sep": break
    l.milieu = mil and a+mil; l.article = q; return l

# ---------- comparer ----------
_ORDRE = {w: i for L in ("lundi mardi mercredi jeudi vendredi samedi dimanche", "monday tuesday wednesday thursday friday saturday sunday", "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre", "january february march april may june july august september october november december") for i, w in enumerate(L.split())}
_TEMPS = {"heure", "jour", "date", "moment", "mois"}
_FACT = {u: (d, f) for d, L in {"temps": "ms .001 sec 1 min 60 h 3600 jour 86400 nuit 86400 night 86400 sem 604800 mois 2629800 moi 2629800 trimestre 7889400 quarter 7889400 an 31557600", "poids": "g 1 gr 1 gramme 1 gram 1 kg 1000 lb 453.6 lbs 453.6 oz 28.35 tonne 1000000",
    "long": "mm .001 cm .01 m 1 metre 1 km 1000 kms 1000 kilometre 1000 ft .3048 foot .3048 feet .3048 inch .0254 inche .0254 pouce .0254 mile 1609", "vol": "ml .001 cl .01 l 1 litre 1 liter 1", "mem": "kb .001 ko .001 mb 1 mo 1 mega 1 megas 1 gb 1000 go 1000 giga 1000 gigas 1000 tb 1000000 to 1000000"}.items() for u, f in zip(L.split()[::2], map(float, L.split()[1::2]))}
def _mesures(a, b):
    """Les deux nombres dans la meme unite, ou None (1 semaine et 4 jours se comparent, 20 euros et 30 dollars non). Un nombre nu prend l'unite de l'autre."""
    if not (_num(a) and _num(b)): return None
    if {a.nat, b.nat} == {"heure", "duree"}: f = lambda v: v.val*3600 if v.nat == "heure" else v.val*_FACT[v.u][1] if v.u in _FACT else None; x, y = f(a), f(b); return None if x is None or y is None else (x, y)      # « 30 minutes, non 2 h »
    if a.nat == b.nat == "date" or a.u == b.u or "heure" in (a.nat, b.nat): pm = lambda v, w: v.val+12 if v.nat == "nombre" and w.nat == "heure" and v.val < 12 <= w.val and re.search(r"p\.?m", w.x) else v.val; return pm(a, b), pm(b, a)      # « 3 pm, no 4 »
    x, y = (_FACT.get(v.u) for v in (a, b))
    if x and y: return (a.val*x[1], b.val*y[1]) if x[0] == y[0] else None
    return None if a.u and b.u or (a.u or b.u) and {a.nat, b.nat} & {"quantite", "date", "annee", "numero"} else (a.val, b.val)
def _pareille(a, b):
    if _num(a) and _num(b): m = _mesures(a, b); return bool(m) and abs(m[0]-m[1]) < 1e-6*max(1, abs(m[0])) and (a.nat == "numero") == (b.nat == "numero")
    return a.val == b.val and (a.nat == b.nat or "nombre" in (a.nat, b.nat))
def _tours(d, n): return {(x > 0)-(x < 0) for x in ((d, d-n) if d > n/2 else (d, d+n) if d < -n/2 else (d, -d) if abs(d) == n/2 else (d,))}
def _ecart(v, w, temps):
    """Les signes possibles de v - w. Un jour, un mois, une date ou une heure tournent : apres vendredi vient lundi, apres 23 h vient 1 h. Deux lectures, deux signes. Vide : rien a comparer."""
    if not (_num(v) and _num(w)):
        x, y = _ORDRE.get(v.val), _ORDRE.get(w.val); return _tours(x-y, 7 if v.nat == "jour" else 12) if x is not None and y is not None and v.nat == w.nat else set()
    if not (m := _mesures(v, w)): return set()
    x, y = m; d = x-y; S = {(d > 0)-(d < 0)}
    if v.nat == w.nat == "date" or temps and "date" in (v.nat, w.nat): return S | ({-1, 1} if abs(d) > (15 if v.val < 100 else 600) else set())
    if v.nat == w.nat == "heure" or temps and {v.nat, w.nat} <= {"heure", "nombre"}:
        if min(x, y) <= 6 and max(x, y) >= 18: S |= {-1, 1}
        if max(x, y) <= 12 and not re.search(r"[ap]\.?m|midi|noon", v.x+w.x): S |= _tours(d, 12)      # « 11, no 1 is too late »
    return S
_HORLOGE = re.compile(r"\b(?:tard|tot|late|early|soon)\b")
def _tient(r, v, w):
    """La raison r parle-t-elle bien de v, compare a w ? Vrai, faux, None quand le sens ne dit rien, « ? » quand on ne peut pas comparer ou que les deux lectures existent."""
    if not r.sens or not w or _pareille(v, w): return None
    if r.sens.islower() and (v.nat in _TEMPS or w.nat in _TEMPS): return None
    if not _num(v) and v.val not in _ORDRE and not _num(w): return None                      # une couleur n'a pas d'ordre
    S = _ecart(v, w, r.temps)
    return "?" if len(S) != 1 else S == {1 if r.sens in "Hh" else -1}
class Mention:
    __slots__ = ("s", "e", "fin", "nat", "u", "val", "obj", "q", "pre", "x")
_CONNUS = {w for w, n in FAMILLE.items() if n in ("prenom", "ville")}
def _mentions(z, P):
    L, D = [], []
    for p in P:
        if p.k != "V" or p.nat in ("numero",) or re.search(r"\b(?:trop|too|plus|moins|more|less|assez|si|so|tres|very) $", z[max(0, p.s-8):p.s]): continue
        v = Mention(); v.s, v.e, v.fin, v.nat, v.u, v.val, v.obj, v.q, v.pre, v.x = p.s, p.e, p.fin, p.nat, p.u, p.val, p.obj, p.q, p.pre, p.x
        if v.nat == "quantite" and ((m := _SEP.match(z, v.e)) and any(r.match(z, m.end()) for n, r in _T if n != "faible") or _DEQUOI.match(z, v.e)): v.nat, v.obj, v.fin = "nombre", frozenset(), v.e      # « 4 rentre pas » : « rentre » n'est pas compte
        if v.nat == "date" and v.pre in ("le", "the", "la") and any(q.nat in ("quantite", "argent", "duree") for q in L[-2:]) and not any(q.nat in ("date", "jour", "mois") for q in L[-2:]): v.nat = "nombre"      # « 12 personnes, non le 15 » reste une date ailleurs
        if v.nat == "nom" and v.x not in _CONNUS: continue                                   # une majuscule ne fait pas un nom
        if L and {v.nat, L[-1].nat} == {"date", "mois"} and re.fullmatch(r" (?:de |of )?", z[L[-1].e:v.s]) and v.e == v.fin: D.append(_dater(L[-1], v)); L[-1] = D[-1]; continue      # « 14 mai », « june 5th » : une seule valeur
        if L and L[-1].nat in ("heure", "duree") and v.nat in ("nombre", "heure") and not v.u and v.val < 60 and L[-1].val == int(L[-1].val) and re.fullmatch(r"(?: et)? ", z[L[-1].e:v.s]) and re.search(r"heures?$|midi$|minuit$|o'?clock$|\d ?h$", z[L[-1].s:L[-1].e]) and v.e == v.fin: h = L[-1]; h.val, h.e, h.fin, h.x = h.val+v.val/60, v.e, v.fin, h.x+" "+v.x; continue      # « quinze heures trente »
        L.append(v)
    if len({m for m, _ in _mois(D)}) > 1:
        for m, x in _mois(D): x.val += 100*m                                                    # plusieurs mois : le 28 mai vient avant le 3 juin
    return L
def _mois(D): return [(_ORDRE.get(x.u, 0)+1, x) for x in D]
def _dater(a, b):
    j, m = (a, b) if a.nat == "date" else (b, a); v = Mention()
    for n in Mention.__slots__: setattr(v, n, getattr(j, n))
    v.s, v.e, v.fin, v.u, v.pre, v.x = a.s, b.e, b.fin, m.val, a.pre, a.x+" "+b.x; return v

# ---------- les renvois : « la premiere idee », « comme j'avais dit » ----------
_NOMI = r"(?:idee|choix|version|option|one|idea|choice|plan|proposition|solution|date|heure|jour|couleur|nombre|chiffre|valeur|number|time|day|color|colour|thought|suggestion|truc|prix|price|horaire|montant)"
_TIENT = r"(?:(?:on |je |j'|let's |i'll |we'll )?(?:reste[sz]?|restons|garde[sz]?|gardons|reviens|revient|revenons|repars|repart|prends?|prenons|remets?|mets?|stick|stay|keep|go back|go|back|use|laisse[sz]?|leave it|fais|fait)(?: (?:sur|a|avec|to|with|on|at))? )"
_LANCE = rf"(?:[\s,;.!…-]*(?:{_HES}|{_NON}|{_COR}|(?:on )?oublie[sz]?(?: ca| tout ca)?|laisse(?: tomber)?|forget (?:it|that|about it)|never ?mind|nvm|annule)(?![\w']))"
_RENVOI = re.compile(rf"(?P<l>{_LANCE}*)[\s,;.!…-]*(?:(?P<t>{_TIENT})?(?:(?:la|le|a la|au|the|my|ma|mon|to the|with the|to my) )?(?:(?P<un>premiere?|1ere?|1er|first|original\w*|initiale?)|(?P<deux>deuxieme|2eme|2e|seconde?))(?:(?: {_NOMI})(?: (?:que j'avais|de depart|i had|again))?| (?=(?:etait|was|is|est)\b)|(?=\s*(?:$|[,.;!\n])))(?: (?:etait|c'etait|is|was|est) (?:mieux|better|bien|fine|good|la bonne|the best|parfait|perfect))?"
                      r"|(?P<t2>"+_TIENT+r")?(?P<dit>comme (?:(?:je |j'|on )(?:l')?(?:avais|avait|ai|a) (?:dit|mis|prevu)|(?:c')?(?:etait )?prevu|c'etait|au debut|au depart|avant)|(?:like|as|what) (?:i|we) (?:first |originally |already )?(?:said|had|planned)|as (?:planned|before|it was)|the way it was|(?:a )?ce que j'(?:avais|ai) (?:dit|mis)|(?:a )?ce qu'on avait dit)(?P<debut> (?:au debut|au depart|en premier|a la base|at first|first|originally|initially|at the start|in the first place))?(?: avant| before)?"
                      r"|(?P<t3>"+_TIENT+r")?(?P<av>(?:celui|celle|la valeur) d'avant|the (?:previous|earlier) one|the one before))(?![\w'])")
_ANNULE = re.compile(rf"[\s,;.!…-]*(?:(?:{_HES}|{_NON}|en fait|actually|wait|attends)[\s,.…]+)*(?:{_NON}|en fait|actually)[\s,]+(?:oublie(?: ca)?|laisse(?: tomber)?|forget (?:it|that)|never ?mind|nvm)(?=\s*(?:$|[,.;!\n]))")
_APRES = re.compile(r"\b(?:non|nan|nope|nah|plutot|rather|instead|finalement|scratch that|ah non|euh)\b")
_BORD = re.compile(r"\s*(?:$|[,.;:!…\n)]|(?:et|and|mais|but|car|because|pour|for|avec|with|please|stp|svp|merci|thanks|alors|du coup|max\w*|instead|plutot|finalement|chacun|each|pile)\b)")
_TRI = re.compile(rf"\b(?:{_NON}|{_COR}|trop|too|assez|enough|oublie|laisse|forget|never ?mind|nvm|pas|not|premiere?|first|1ere?|original\w*|initiale?|deuxieme|second\w*|comme|like|car|because|parce que|since)\b")      # sans l'un de ces mots, aucun lien possible : la plupart des messages s'arretent ici
class Verdict:
    """garde : la mention gardee ; rejets : les autres ; tous : toutes les mentions. neuf : (debut, fin, texte) pour eclaircir, ou None."""
    __slots__ = ("garde", "rejets", "tous", "sur", "debut", "fin", "motif", "neuf", "dit", "indice")

_NIE = re.compile(rf"\b{_PAS} (?:{_PETIT} ){{0,2}}$"); _NOUBLIE = re.compile(r"\b(?:oublie[sz]?|forget) (?:surtout )?(?:pas|not) (?:[\w']+ ){0,2}$|\b(?:don'?t|do not|n'oublie[sz]?(?: pas)?) (?:forget )?(?:[\w']+ ){0,2}$")
def _nie(avant): return bool(_NIE.search(avant) and not _NOUBLIE.search(avant))
_FINPH = re.compile(r"\n|[!?]|\.(?!\d)"); _NONHES = re.compile(rf"(?:{_NON}|{_HES})(?![\w'])")
_UN = re.compile(r" ones?\b")
_ORDRES = "|".join(sorted(ORDRES-set("utilise use laisse garde keep leave open show plan list book order set post print design draft turn put".split()), key=len, reverse=True))
_COUPE = re.compile(rf"(?<!\bje )(?<!\bi )(?<!\bon )(?<!\bto )(?<!\bde )\b(?:et|and|puis|then|{_ORDRES})\b")
_FAIBLE = re.compile(rf"(?:{_HES}|{_ADV}|{_PETIT}|car|parce que|pcq|because|since|vu que|puisque|donc|dc|du coup|alors|so|quoi|du tout|at all|la|ici|there|here|maintenant|now|anyway|de toute facon|en plus|stp|svp|ce|cette|this|that|next|pr|from|of|par|entre|depuis|tous|all|every|ce soir|tonight|today|bro|frr?|frero|wesh|mec|man|dude|chacun|each|per|niveau|cote|rapport|vraiment|completement|totally|deja)(?:(?<=')|(?![\w'-]))")
_SUJET = re.compile(rf"(?:j'|(?:je|on|il|elle|ils|elles|i|i'm|im|i've|i'd|we|we're|he|she|they|it|it's|its|he's|she's|y'?a|il y a|there|there's|nobody|personne|everyone|tout le monde|ca|c'est|cest|c'etait)\b|(?:{_GENS})\b|(?:(?:le|la|les|mon|ma|mes|son|sa|ses|notre|nos|the|my|our|his|her|their) |l')[a-z'-]{{2,}} )")
_CONCEDE = re.compile(r"[\s,;:.…!-]*(?:(?:mais|but|enfin|bon)\b[^.!?\n]*\b(?:tant pis|ok|ca ira|ca va|on fait|quand meme|va pour|fine|let's|on prend|whatever|il faut|better|mieux|bon|good|work|works|still|go with|garde|keep|prends|on part|on dit|pas grave|possible|can|peut|peux|preferes?|prefere|prefer|parfait|oblige|have to|must)\b|(?:sauf|except|unless|sinon|otherwise|quoique|although|though|tant pis|avant|before|plus tot|earlier|a moins|then again|that said|quand meme si|en meme temps)\b)")
_RAPPORTE = re.compile(r"\b(?:c'est|that's|it's|d'apres|selon|according to)\b[^.!?\n]{0,24}\b(?:dit|dis\w*|pense|trouve|says?|said|thinks?)\b|\b(?:selon|d'apres|according to)\b|(?:,|^) *(?:dit|says?|said|d'apres|selon) ")
def _acheve(z, p, f, bien=False):
    """Vrai si la raison, qui s'arrete en p, est comprise jusqu'a la fin de la phrase. « jeudi je peux pas AVANT », « y a personne avant », « trop tard mais tant pis » : non."""
    t = z[p:f]; c = re.match(r"(?:[^,;:.!?()\n]|(?<=\d)[.,:](?=\d))*", t)[0]; suite = t[len(c):]; m = _COUPE.search(c)
    if m: suite = ""; ordre = c[m.start():]; c = c[:m.start()]
    if m and re.search(r"\b(?:premiere?|first|comme|like|pareil|same|initiale?|original\w*|avant|before|tel quel|as is)\b", " ".join(ordre.split()[:5])): return False
    c = " ".join(c.split()[:9])
    if (x := _TOURNE.search(c)) and not (bien and x[0] in ("que", "qu", "than", "bien", "bon", "ok", "fine", "great")): return False
    if c and not _FAIBLE.match(c) and not _SUJET.match(c+" ") and not (bien and re.match(r"(?:que|than)\b", c)): return False
    return not _CONCEDE.match(suite) and not _RAPPORTE.search(suite[:80])
_DEMANDE = re.compile(r"(?:j'|je |i |i'd |on |we )?(?:jpense|jcrois|jveux|jvoudrais|jaimerais|(?:veux|voudrais|aimerais|pense|crois|think|guess|want|need|sais|know|dirais|would say|suppose|mean|prefere|prefer|prends|take|besoin|ai besoin|ai dit|ai envie|said|would like|like|hope|espere|suis sur\w*|suis serieu\w*|promise|jure|swear)\b)|(?:il |y )?(?:me |nous )?(?:faut|faudra|faudrait)\b|(?:on|we) (?:sera|seront|est|are|will be|sont|va etre)\b(?= *(?:$|[,.;!]|\d))|(?:tu|you|vous|t'|can|could|peux) ?")
_FINI = re.compile(r"(?:est|sont|a|ont|etait|sera|serait|is|are|was|were|has|have|had|will|would|can|can't|won't|doesn't|don't|isn't|didn't|va|vont|veut|peut|doit|fait|dit|vient|part|prend|finit|sort|tient|met|perd|ouvre|aime|passe|arrive|serre|ferme|commence|rentre|marche|bosse|says|does|starts|leaves|closes|opens|needs|wants|gets|hates|likes|comes|goes|ends)$")
def _fini(texte, w, s, e):
    """Le mot w est-il un verbe conjugue ?"""
    if _FINI.match(w): return True
    N = natures(w)
    if w in VIDES or len(w) < 4 or not any(n == "verb" and d for _, n, d in N) or re.search(r"(?:ing|er|ir|ant|ees?)$", w) or texte[s:e].lower().endswith(("é", "és")): return False
    fr = any(l == "fr" and n == "verb" and d for l, n, d in N); return (fr or bool(re.search(r"(?:s|ed)$", w))) and not any(n in ("adj", "noun") and not d for _, n, d in N)
_GROUPE = [re.compile(rf" (?P<d>(?:le|la|les|mon|ma|mes|son|sa|ses|notre|nos|ce|cette|the|my|our|his|her|their|this|that) |l')?(?P<n>[a-z][a-z'-]*){x} (?:(?:ne|se|me|te|nous|y|en|lui|just|always|also) |[nsm]')?(?P<v>[a-z']+)") for x in ("", r" [a-z'-]+", r" (?:de|du|des|of|a|au|et|and) (?:la |l')?[a-z'-]+")]
def _proposition(texte, z, p, f):
    """Une phrase entiere suit la valeur, sans virgule : « non 8 la table est pour 6 », « non 22 on etouffe », « non jeudi Nina passe son permis ». Pour ou contre, le code ne sait pas."""
    t = z[p:f]
    if not t.startswith(" ") or _DEMANDE.match(t[1:]): return False
    if re.match(r" (?:(?:j'|m'|n')|(?:je|on|il|elle|ils|elles|i|i'm|im|i've|i'll|i'd|we|we're|we'll|he|she|they|he's|she's|they're|nobody|personne|everyone|tout le monde|y'?a|y'en|ya|il y a|there's|there|(?:it|it's|its)(?! for\b)) )(?=\S+)", t): return not re.match(r" (?:il|elle|on|he|she|we|they) (?:s'agit|parle)\b", t)
    m = re.match(r" ([a-z']{2,})", t)
    if m and m[1] not in ORDRES and (_FINI.match(m[1]) or not any(n == "noun" for _, n, _ in natures(m[1])) and _fini(texte, m[1], p+m.start(1), p+m.end(1))) and not re.match(rf" (?:{_COR}|{_HES})\b", t): return True   # la valeur elle-meme est le sujet : « non 5 rentre pile dans le budget »
    for r in _GROUPE:                                                                        # « Karim a le docteur », puis « le train de Paul part a 8 h »
        m = r.match(t)
        if not m or m["n"].split("-")[0] in ORDRES and not m["d"]: continue
        if not m["d"] and not (re.fullmatch(_GENS, m["n"]) or m["n"] in _CONNUS or m["n"] not in VIDES and len(m["n"]) > 2 and (not natures(m["n"]) or texte[p+m.start("n")].isupper() and not texte[p+m.end("n")-1].isupper())): continue
        if _fini(texte, m["v"], p+m.start("v"), p+m.end("v")): return True
    return False
def _propos(texte, z, v, borne):
    """La phrase incomprise qui suit la valeur v, ou ""."""
    for p in dict.fromkeys((v.e, v.fin)):
        w = re.match(r" ([^\W\d_]+)", texte[p:])
        if w and w[1][0].isupper() and w[1] != "I" and cle(w[1]) in VIDES and re.search(r"[a-z]", texte[max(0, p-30):p]): continue      # « non 45 personnes Le fond est vert » : une autre phrase commence
        m = _FINPH.search(z, p); f = min(borne, m.start() if m else len(z))
        if _proposition(texte, z, p, f): return re.match(r"[^,;:]*", z[p:f])[0]
    return ""
def _queue(z, v, borne):
    """Ce qui suit la derniere valeur : (raison, renvoi, annule, fin, inconnu)."""
    f = _FINPH.search(z, v.e); f = f.start() if f else len(z); f = min(f, borne); ap = v.e
    for d in dict.fromkeys((v.e, v.fin, *([v.e+len(o[0])] if (o := _UN.match(z, v.e)) else ()))):      # « no the blue one is easier to read »
        p = d; lie = False
        while True:
            m = _SEP.match(z, p, f); q = m.end() if m else p
            x = next(((n, y) for n, r in _R if (y := r.match(z, q, f))), None) if q > d else None
            if x:
                r = _raison(x[0], x[1], 0); r.virgule = bool(re.search(r"[,;:]", z[d:q])); r.lie = lie
                if not _acheve(z, r.e, f, r.pol > 0): r.pol = 0
                return r, None, None, r.e
            y = _NONHES.match(z, q, f)
            if not y: break
            lie |= bool(re.fullmatch(_NON, y[0])); p = y.end()
    m = _RENVOI.search(z, v.e, min(len(z), max(f, v.e)+70, borne))
    if m and (m["l"].strip(" ,.;!…-") or m["t"] or m["t2"] or m["t3"]) and not re.search(r"[?\n]", z[v.e:m.start()]) and len(z[v.fin:m.start()]) < 40: return None, m, None, m.end()
    m = _ANNULE.match(z, v.fin) or _ANNULE.match(z, v.e)
    return None, None, m, m.end() if m else v.fin
_QUI = re.compile(rf" (?:(?:mon|ma|mes|my|le|la|the|son|sa|notre|our) )?(?:{_GENS}) (?:se |s'|me |m'|nous |ne |n')?(?P<v>[a-z']{{3,}})")
_CONTRE = re.compile(r" (?:j'|(?:je|on|il|elle|ils|elles|tu|vous|nous|i|we|he|she|they|you|ca|tout|everything|everyone|tout le monde|les gens|people) )(?!(?:ve\w*|vou\w*|want\w*|need\w*|aime\w*|like\w*|deteste\w*|hate\w*|mets|dit|dis|said|say|en|don'?t|dont)\b)(?:[a-z']+ ){0,1}(?:pas|jamais|plus|trop|never|not|too|[a-z]+n't)\b|"
                     r" (?:(?:je|on|il|elle|ils|elles|tu|vous|nous|ca|(?:les?|la|mes|mon|ma) [a-z]+) (?:(?:ne|se|me|nous|y|en|le|la|les) |[nsmjl]')?(?:[a-z]{2,}(?:rai|ras|ra|rons|rez|ront|rais|rait|raient)|vont)|(?:i|we|he|she|they|you|it)'d|(?:i|we|he|she|they|you|it|everyone|people|the [a-z]+) (?:would|might|could))\b(?! \d)")      # futur ou conditionnel : une consequence (« non 6 am i'd miss the train »)
_DEQUOI = re.compile(r" (?:ones? )?(?:(?:y ?'?a|il y a|there(?:'s| is| are)|nobody|no ?one|personne)(?= [a-z'])|(?:c ?'?est|cest|it's|that's) (?!(?:(?:mon|le|ma|la|my|the) )?(?:dernier\w*|final\w*|last|bon|bonne|right|best|meilleure?|premiere?|first|decide|tout|moi|pour|a|au|aux|en|que|qui|sur|chez|for|at|to|in|on|dit|ok|noted?)\b)[a-z']|ca (?!(?:fai\w*|ma?rche|fera|sera|va|commence|dure|finit|sort|part)\b)[a-z']{3,} |"
                     r"(?:fait(?! (?:chier|chi|suer))|est(?! (?:le|la|les|l'|il|elle|on|un|une|mon|ma|en)\b)|sera|serait|sont|seront|vaut|peut|peuvent|doit|prend|rend|coute|coutent|aura|aurait|devient|parait|semble|tombe|tient|convient|depasse|passe|is|was|are|were|will|would|could|should|might|has|had|does|seems?|looks?|feels?|sounds?|costs?|takes|makes|gives|needs|means|gets?|leaves|clashes|won't|can't|wouldn't|doesn't|isn't)\b(?= [a-z0-9'])|"      # B est le sujet : « no 9 is more than we need », « le violet fait vieux »
                     r"(?:me |m'|nous |te |us )[a-z]{3,})")
_AUSSI = re.compile(r"(?:(?! (?:et|and|mais|but|donc|so|or|ou)\b)[^.;\n,!?]){0,28}?\b(?:aussi(?! (?:trop|complet|pris|ferme|occupe|mal)\b)|egalement|as well|also|too(?=\s*(?:$|[,.;!?)\n]|(?:and|but|so|for|if)\b)))\b")
def _aussi(z, p):
    """Ce qui suit la derniere valeur la donne-t-il EN PLUS des autres ?"""
    m = _AUSSI.match(z, p); return bool(m) and not re.search(r"\b(?:trop|pas|plus|jamais|not|never|no|complet|complete|pris|prise|ferme|fermee?|ferie|occupe|moche|nul|mieux|better|busy|late|tard|tot|early|taken|full|closed|sold)\b|n't", m[0])
def _juger(texte, z, L, G, borne):
    """La machine : une valeur courante, remplacee ou rejetee a chaque lien. Rend (indice garde, sur, fin, raison finale, renvoi, motif) ou None."""
    if _aussi(z, L[-1].fin): return None                                                     # « a 15 h, en fait 16 h c'est bon aussi » : une possibilite de plus, rien n'est abandonne
    n = len(L); etat = ["vif"]*n; sur = True; motif = ""; relie = False; r, rv, an, fin = _queue(z, L[-1], borne)
    def meurt(k):
        for i in range(n):
            if _pareille(L[i], L[k]): etat[i] = "mort"
    nie0 = _nie(z[max(0, L[0].s-30):L[0].s]); cur = None if nie0 else 0; alt = causes = False; nies = nie0
    if nie0: meurt(0)
    for i in range(1, n):
        g = G[i-1]; k = i-1; w = g.raison
        if g.tiers: sur = False
        if g.conclu:                                                                         # « 300 ou 400, nah 400 is insane so 300 »
            j = next((x for x in range(k-1, -1, -1) if _pareille(L[x], L[i])), None)
            if j is None or _pareille(L[k], L[i]) or not any(_BORD.match(z, x) or re.match(r" (?:sur|about|on|in|at|a|au|dans|chez|de|du|of|tops?|quoi|hein|voila|then|per|par)\b", z[x:]) for x in (L[i].e, L[i].fin)): return None
            alt = False; meurt(k); etat[i] = etat[j] = "vif"; cur = i; relie = True; motif = "renvoi"; continue
        if g.flou:                                                                           # la raison n'est pas comprise : seule « pas la jaune ... , la grise » est sure
            if not (k and G[k-1].nie) and not (nie0 and not k): 
                if g.genre != "cor" or not (k and G[k-1].genre == "non"): return None
                sur = False
            if not _BORD.match(z, L[i].fin) or _pareille(L[k], L[i]): return None
            etat[k] = "quitte" if etat[k] == "vif" else etat[k]; cur = i; relie = True; motif = "raison"; continue
        if w and (w.apres or not w.lie and not w.virgule and not w.sens and g.genre == "" and not re.search(r"[,;.:!]", z[w.e:L[i].s]) and any(_pareille(L[i], L[x]) for x in range(k)) and not _pareille(L[i], L[k])):      # « samedi, non dimanche elle est fermee le samedi »
            if w.pol < 0:
                if not relie or cur is not None and _pareille(L[cur], L[i]): return None
                meurt(i); motif = "raison"; continue
            return None
        if w and w.pol < 0:
            a = next((x for x in range(k-1, -1, -1) if etat[x] == "quitte" and not _pareille(L[x], L[k])), None) if cur == k else cur if cur is not None and not _pareille(L[cur], L[k]) else None
            t = _tient(w, L[k], L[a]) if a is not None else None
            if t is None and not g.nie: t = _tient(w, L[k], L[i]) if a is None else None
            if t == "?": sur, t = False, None
            if t is False and a is not None and not g.nie and _tient(w, L[k], L[i]) is True: t = True      # « 14, non 15, non trop tot, 16 » : 15 aussi est trop tot
            if t is False and w.nue: sur = False; t = None
            if t is False and a is not None: meurt(a); cur = k; motif = "raison"                               # « 14, non 15, trop tot, 16 » : c'est 14 qui etait trop tot
            elif t is False: meurt(i); sur = False; motif = "sens"; continue                 # « 14, non trop tard 15 » : la raison vise peut-etre la suivante
            else:
                meurt(k); motif = "raison"
                if cur is not None and etat[cur] == "mort": cur = a if a is not None and etat[a] != "mort" else None
        elif w and w.pol > 0: motif = "raison"; cur = k; etat[k] = "vif"
        elif w: sur = False; motif = "raison"
        if w and w.pol < 0 and not g.nie and _tient(w, L[k], L[i]) in (False, "?"): sur = False      # « 15 h trop tard, 16 h » : la suite dit le contraire
        if g.nie:
            if cur is not None and _pareille(L[cur], L[i]): cur = None
            meurt(i); nies = True; continue
        if g.genre in ("non", "cor") or w and w.lie:
            if nies and not motif: motif = "pas"                                            # « 14, pas 15, plutot 16 »
            if cur is not None and not _pareille(L[cur], L[i]): etat[cur] = "quitte"
            cur = i; etat[i] = "vif"; relie = True
        elif i == n-1 and i > 1 and not r and not rv and g.genre == "" and etat[k] == "vif" and any(etat[x] == "quitte" and _pareille(L[x], L[i]) for x in range(k)) and not _pareille(L[k], L[i]) and (f := _propos(texte, z, L[i], borne)):      # « 38, non 40, 38 me serre » : A est redit pour etre juge
            motif = "redit"; sur = sur and bool(re.search(r"\b(?:pas|plus|jamais|rien|personne|not|never|no|nobody|trop|too|complet|ferme|[a-z]+n't|cannot)\b(?! (?:mal|grave|de probleme|problem|worries|de souci|bad)\b)", f))
            return cur, sur, fin, r, rv, motif
        elif cur is None: cur = i; etat[i] = "vif"; relie |= bool(w and w.seche or g.libre and w and w.pol < 0)        # « 15 h, trop tard, 14 »
        elif w and w.pol < 0:                                                                # « 14, non 15 c'est trop tard, 13 » : la correction continue
            if not _pareille(L[cur], L[i]): etat[cur] = "quitte"
            cur = i; relie = True
            if g.libre: continue
            if not _BORD.match(z, L[i].fin) or g.genre == "" and not w.sens and L[i].nat in _TEMPS and not re.search(r"[,;.:!]", z[w.e:L[i].s]): sur = False      # « saturday i'm busy sunday » : occupe samedi, ou dimanche ?
        else: alt = True; causes |= g.genre == "car"
    d = n-1
    if causes and n == 2 and r and r.pol < 0 and r.fort and g.genre == "car": relie = True      # « 14 h, car 15 h c'est trop tard » : deja clair
    if not relie and not rv:
        if n == 2 and G[0].nie and not nie0 and r and r.pol < 0 and r.fort and not _pareille(L[0], L[1]): return 0, sur and _tient(r, L[1], L[0]) not in (False, "?"), fin, r, rv, "pas"      # « mardi, pas lundi c'est ferie »
        return None
    if r and not (r.pol == 0 and not relie):
        A = [x for x in range(n) if x != d and etat[x] != "mort" and not _pareille(L[x], L[d])]; a = cur if cur in A else A[-1] if A else None
        if r.pol > 0:
            if etat[d] == "mort" and G and G[-1].nie: return None
            if r.fort or motif: motif = "confirme"; cur = d; alt = False
        elif r.pol == 0: motif, sur = "raison", False
        elif a is None: return (d, False, fin, r, rv, "tout rejete") if relie and n > 1 else None
        else:
            t = _tient(r, L[d], L[a]); motif = "raison"
            if t == "?" or t is False and r.nue: sur = False; t = None                       # « vendredi, non lundi c'est trop tard » : lundi est avant, ou apres ? « no 5 is too late » apres 7 : le contraire de ce qu'on sait
            if t is False: meurt(a); cur = d
            else:
                if etat[d] == "vif" and any(x in A and etat[x] == "vif" and x != a and not _pareille(L[x], L[a]) for x in A): return None
                meurt(d); cur = a; etat[a] = "vif"; alt = False
                if not r.fort or t is None and r.virgule: sur = False
    elif rv:
        U = [i for i in range(n) if not any(_pareille(L[j], L[i]) for j in range(i))]
        if len(U) < 2: return None
        motif = "renvoi"; alt = False
        if rv["deux"]: cur = U[1]
        elif rv["av"]: V = [i for i in U if cur is None or not _pareille(L[i], L[cur])]; cur = V[-1]; sur = sur and len(U) == 2
        else: cur = 0; sur = sur and (len(U) == 2 or bool(rv["un"] or rv["debut"]))
        if etat[cur] == "mort": sur = False
    elif an:
        A = [x for x in range(n) if etat[x] == "quitte"]
        if not relie or not A: return None
        motif, sur, cur = "annule", False, A[-1]
    elif relie and n > 1 and cur == d and G[-1].genre == "non" and not G[-1].nie and not motif:
        x = re.match(r" ([^\W\d_]+)", texte[L[d].fin:]); neuve = x and x[1][0].isupper() and x[1] != "I" and cle(x[1]) in VIDES and re.search(r"[a-z]", texte[max(0, L[d].fin-30):L[d].fin])
        if neuve: return None
        if any(_CONTRE.match(z, x, borne) for x in (L[d].e, L[d].fin)): motif, sur = "inconnu", False      # « non trente on sera jamais autant » : une phrase qui nie, sans qu'on sache quoi
        if G[-1].pur and _propos(texte, z, L[d], borne): motif, sur = "inconnu", False
        if _DEQUOI.match(z, L[d].e, borne) or _DEQUOI.match(z, L[d].fin, borne): motif, sur = "inconnu", False      # « non samedi c'est l'anniversaire de Lea » : une raison qu'on ne comprend pas
        m = L[d].nat in _TEMPS and _QUI.match(z, L[d].e, borne)                                                    # « non 15 h Paul arrive » : pour ou contre 15 h ? personne ne peut le savoir
        if m and m["v"] not in VIDES and m["v"] != "one" and any(n == "verb" for _, n, _ in natures(m["v"])): motif, sur = "inconnu", False
    if alt or not motif or cur is None: return None
    return cur, sur, fin, r, rv, motif
_SENS_FR = re.compile(r"[à-ÿ]|\b(?:le|la|les|un|une|de|est|je|c'est|cest|pour|trop|mets|fais|non|pas|heures?|euros?)\b"); _SENS_EN = re.compile(r"\b(?:the|a|is|it|it's|its|for|too|at|on|no|not|make|set|with|my|and|to|i|we)\b")
def _anglais(t): t = t.lower(); return len(_SENS_EN.findall(t)) > len(_SENS_FR.findall(t))
def _fondre(texte, z, a, b):
    """La valeur b, mise a la place de a : « 14 h » + « 13 » -> « 13 h ». (texte, prend le nom compte de b) ou None."""
    x, y = texte[a.s:a.e], texte[b.s:b.e]
    if a.nat != b.nat and "nombre" not in (a.nat, b.nat) and not (_num(a) and _num(b)): return None
    if _num(a) and _num(b):
        if (a.val <= 1) != (b.val <= 1) and (a.nat == "quantite" or a.nat == "duree"): return None      # « 1 page » -> « 2 pages » : l'accord change
        if a.nat == b.nat == "date" and a.u in _ORDRE and b.u not in _ORDRE and (m := re.search(r"\d+(?:er|st|nd|rd|th)?", x)): return x[:m.start()]+y+x[m.end():], False      # « 12 mai, non 14 » : le mois reste
        if b.obj and not a.obj: return texte[b.s:b.fin], True
        if b.nat != "nombre" and b.u and not re.fullmatch(r"[$€£].*", x) or b.nat == a.nat and a.nat in ("heure", "date"): return y, False
        m = re.match(r"([$€£]?)(\d+(?:[ .,]\d+)*)", z[a.s:a.e]); q = LETTRES.match(z, a.s) if not m else None
        if a.nat == "heure": u = re.search(r"[ap]\.?m\b|o'?clock|h(?:eures?|ours?)?", z[a.s:a.e]); return (y+(" " if re.search(r"\s", x) or q else "")+x[u.start():u.end()], False) if u else None
        if a.nat == "date": return (y, False) if re.fullmatch(r"\d+", x) else None
        if m: return m[1]+y+x[m.end():], False
        if q and q.end() <= a.e: return y+texte[q.end():a.e], False
        return None
    return y, False
def _recrire(texte, z, L, G, j, autour):
    """Le passage, sans rien d'ambigu : la valeur gardee a sa place, et la raison derriere « car ». None quand le recrire serait hasardeux : le verdict suffit."""
    cur, sur, fin, r, rv, motif = j; a, b, n = L[0], L[cur], len(L); deb = max([m.end() for m in re.finditer(r"[.!?\n]\s*", z[:a.s])] or [0]); avant = z[deb:a.s]
    if not sur or motif == "redit" or any(g.conclu for g in G) or not rv and all(g.genre in ("", "car", "ou") for g in G) and not any(g.raison and g.raison.seche for g in G) or any(g.milieu for g in G[1:]) or any(g.libre for g in G) or _nie(avant) or re.search(r"\b(?:entre|between)\b[^,.;]{0,12}$", avant): return None
    if not re.sub(rf"\b(?:{_HES}|{_PETIT}|{_NON})(?![\w'])", " ", avant).strip(" ,;:'-"): return None      # « 15 h c'est trop tard donc mets 14 h » : deja clair
    if G[0].raison and not G[0].raison.lie and re.match(r"\s*(?:est|sont|is|are|was|were|sera)\b", z[a.fin:G[0].raison.e]): return None      # « la seance de 20 h est complete » : un constat
    if any(m.s < a.s and re.fullmatch(rf"[\s,]*(?:(?:et|and|ou|or) )?(?:{_PETIT} ?)*", z[m.fin:a.s]) for m in [autour] if m): return None      # « mardi et samedi, ah non pas samedi » : une liste
    if rv and z[L[-1].fin:rv.start()].strip(): return None
    if not rv and any(_cote(g, L[k], L[k+1]) and not any(_pareille(L[k+1], y) for y in L[:k]) for k, g in enumerate(G)): return None      # « Paul, Marie, non, Sophie » : une liste, on ne sait pas ce qui tombe
    memes = _pareille(a, b); f = (texte[a.s:a.e], False) if memes else _fondre(texte, z, a, b)
    if not f: return None
    neuf, avec = f; en = _anglais(texte); milieu = texte[a.e:a.fin] if a.obj and not avec else ""
    if G[0].milieu: milieu = texte[a.e:G[0].milieu].rstrip(" ,;.…-!:")
    elif a.fin > a.e and not milieu and not avec and a.fin <= L[1].s: milieu = texte[a.e:a.fin]
    e = max(fin, L[-1].fin); reste = texte[e:]; net = not reste.strip() or bool(re.match(r"\s*(?:[,.;:!?…)\n]|(?:et|and)\b)", reste)); car = ", because " if en else ", car "; dire = ""
    m = re.match(r"\s*(?:finalement|en fait|du coup|instead|actually|alors|then)(?=\s*(?:$|[,.;!\n]))", z[e:])
    if m: e += m.end(); reste = texte[e:]; net = True
    if r and r.pol < 0 and cur != n-1 and r.fort: s = G[-1].article; dire = car+(texte[s:L[-1].fin if L[-1].fin <= r.s else L[-1].e]+" "+texte[r.s:r.e] if r.lie else texte[s:r.e])      # la raison suit la valeur rejetee : tout y est
    elif r and r.pol > 0 and cur == n-1:
        x = texte[r.s:r.e]; w = re.match(r"(est|is|looks?|feels?|sounds?|seems?|works?|fits?)\b ?", z[r.s:r.e]) if b.nat not in ("nom", "proche") else None
        dire = ", "+("c'est " if w[1] == "est" else "it is " if w[1] == "is" else "it "+w[1]+" ")+x[w.end():] if w else ", "+x if re.match(r"(?:c ?'?est|c'etait|cest|c|ca|ce|it|it's|that's|that|je|i|on|we)\b", z[r.s:r.e]) or not r.copule else car+texte[G[-1].article:L[-1].e]+" "+x
    elif net:                                                                               # la derniere valeur rejetee avec sa raison, dite avant : « 15 h c'est trop tard, disons 13 »
        for k in range(n-2, -1, -1):
            w = G[k].raison
            if w and w.pol < 0 and w.fort and not w.lie and w.copule and not _pareille(L[k], b): dire = car+texte[G[k-1].article if k else L[k].s:w.e]+_fin_raison(texte, z, w.e, L[k+1].s); break
    if dire and re.search(r"\b(?:non|nan|no)\b", cle(dire[5:])): dire = ""
    return a.s, e, neuf+milieu+dire.rstrip()
def _fin_raison(texte, z, p, borne):
    m = re.match(r" (?:pour|for) (?:(?:le|la|les|l'|mon|ma|mes|the|my) ?)?[\w'-]+(?=\s*[,.;!])", z[p:borne]); return texte[p:p+m.end()] if m else ""
_BLOC_CODE = re.compile(r"```.*?(?:```|$)", re.S); _PAUSE = re.compile(rf"[.!?\n]\s+(?!\s|{_NON}\b|{_COR}\b|{_HES}\b|trop|too|pas\b|not\b)"); PAS = 700
@lru_cache(64)
def verdicts(texte):
    """Tous les revirements motives du message, dans l'ordre. Un long message est lu par morceaux coupes entre deux phrases ; un bloc de code est saute, le reste est lu."""
    k = cle(texte)
    if len(k) != len(texte) or not _TRI.search(k): return ()
    x = masque(masquer(_BLOC_CODE.sub(lambda m: "¤"*len(m[0]), texte)))
    if len(x) != len(texte): x = _BLOC_CODE.sub(lambda m: "¤"*len(m[0]), texte)
    R = []; p = 0; n = len(texte)
    while p < n:
        e = n
        if n-p > 2*PAS: m = _PAUSE.search(x, p+PAS, p+5*PAS); e = m.end() if m else n if n-p <= 5*PAS else max(x.rfind(" ", p+4*PAS, p+5*PAS)+1, 0) or p+5*PAS
        if _TRI.search(k, p, e):
            for v in _verdicts(texte[p:e], x[p:e]):
                if p:
                    for m in {id(m): m for m in (v.garde, *v.rejets, *v.tous)}.values(): m.s += p; m.e += p; m.fin += p
                    v.debut += p; v.fin += p; v.indice = (v.indice[0]+p, v.indice[1]+p); v.neuf = v.neuf and (v.neuf[0]+p, v.neuf[1]+p, v.neuf[2])
                R.append(v)
        p = e
    return tuple(R)
_OUTIL = r"(?:au|aux|a|de|du|des|d'|pour|avec|chez|vers|jusqu'a|to|from|for|with|of|until)"; _OUTIL_AV = re.compile(rf"(?:^|(?<=[\s,;'(])){_OUTIL}(?=(?:(?<=')| )(?:(?:la |le |les |the |mon |ma |mes |my )|l')?$)")
_MEME = {"au": "a", "aux": "a", "du": "de", "des": "de", "d'": "de", "of": "de"}
def _outil(z, m):
    """Le mot-outil qui introduit la valeur : « a » dans « a Marie », « de » dans « de Paul ». Vide s'il n'y en a pas."""
    x = _OUTIL_AV.search(z[max(0, m.s-14):m.s]); return _MEME.get(x[0], x[0]) if x else ""
def _cote(l, a, b): return l.genre == "" and not (l.nie or l.raison or l.libre or l.flou or l.conclu or l.milieu) and not _pareille(a, b)      # rien n'oppose les deux valeurs : elles sont cote a cote
_ECRIT = re.compile(r"\d+(?:[.,:]\d+)*|(?<![.!?\n] )(?<!^)\b[A-ZÀ-Þ][\w'’-]+")
_MARQUES = re.compile(rf"(?<![\w'])(?:{_HES}|{_COR}|{_VERBE}|{_NON}|{_OU}|{_PAS}|{_PETIT})(?![\w'])")
def _perd(texte, a, b, y, tous):
    """Vrai si remplacer texte[a:b] par y efface un nom propre, un nombre ou un fait (« paul peut pas ») qui n'est pas une des valeurs dont on parle : alors on ne touche a rien."""
    dit = cle(y+" "+" ".join(texte[m.s:m.fin]+" "+m.x for m in tous)); return any(cle(m[0]) not in dit and cle(m[0]) not in VIDES for m in _ECRIT.finditer(texte, a, b)) or any(w not in dit and w not in VIDES for w in re.findall(r"[a-z]{4,}", _MARQUES.sub(" ", cle(texte[a:b]))))
def _detail(z, l, C, c):
    if l.genre or l.nie or not (l.raison and l.raison.pol < 0): return False
    if any(c.nat == y.nat and c.nat in _TEMPS for y in C): return False
    m = re.search(r"\b(avec|with|pour|for) (?:(?:un|une|des|le|la|les|l'|a|an|the|my|mon|ma) ?(?:[a-z-]+ )?)?$", z[l.raison.e:c.s])
    if m and not any(re.search(rf"\b{m[1]} (?:[\w']+ )?$", z[max(0, y.s-20):y.s]) for y in C): return True
    O = set().union(*(y.obj or () for y in C)); return bool(c.obj) and not O & set(c.obj) and (bool(O) or any(y.nat in ("argent", "duree", "heure") for y in C))
def _verdicts(texte, x):
    z, P = scanner(x); L = _mentions(z, P); R = []; i = 0
    while i < len(L):
        C, G, q, cotes = [L[i]], [], i, []
        while q+1 < len(L):
            v = next((j for j in range(q+1, min(len(L), q+5)) if L[j].s-C[-1].e < 170 and any(accord(y, L[j], True) >= 3 for y in (C[-1], C[0]))), None)
            if v is None or any(accord(y, L[v], True) >= 3 for y in L[q+1:v]): break       # une autre valeur, plus proche, lui convient aussi
            l = next((l for d in dict.fromkeys((C[-1].fin, C[-1].e)) if d <= L[v].s and (l := _lien(z, d, L[v].s))), None)
            if l is None: break
            if len(C) == 1 and _cote(l, C[0], L[v]) and "," not in z[C[0].e:L[v].s] and (o := _outil(z, L[v])) and o != _outil(z, C[0]): cotes.append((C[0], l)); C, q = [L[v]], v; continue      # « les cles de Paul a Marie » : deux complements, le premier n'est pas en jeu
            if len(C) == 1 and cotes and l.genre in ("non", "cor") and (o := _outil(z, L[v])) and o != _outil(z, C[0]) and (y := next((y for y, _ in cotes if _outil(z, y) == o), None)):      # « de Lyon a Paris, non, de Dijon » : le mot-outil repete designe celui qu'il remplace
                if (l := _lien(z, y.e, L[v].s)) is None: break
                C = [y]
            elif len(C) == 1 and cotes and l.genre in ("non", "cor") and _num(C[0]) and not _outil(z, L[v]) and not (v+1 < len(L) and _pareille(L[v+1], C[0])): C, G = [y for y, _ in cotes]+C, [k for _, k in cotes]      # « 10 a 12 personnes, non 15 » : les deux bornes tombent peut-etre
            if len(C) > 1 and _detail(z, l, C, L[v]): break
            C.append(L[v]); G.append(l); q = v
        if len(C) > 1 or G:
            f = re.compile(r"\?").search(z, C[-1].e); s = re.compile(r"[.!\n](?!\d)").search(z, C[-1].e); demande = bool(f and (not s or f.start() < s.start()))
            j = _juger(texte, z, C, G, next((y.s for y in L[q+1:] if accord(C[-1], y, True) >= 3), len(z)))
            if j is None and not demande and any(g.pur for g in G) and len({m.val for m in C}) > 1 and (any(g.raison for g in G) or _queue(z, C[-1], len(z))[0]): j = (len(C)-1, False, C[-1].fin, None, None, "embrouille")      # un « non B » et une raison, mais le compte n'y est pas : le dire vaut mieux que laisser les autres couches trancher seules
            if j and not (demande and not any(g.genre == "non" for g in G)):
                cur, sur, fin, r, rv, motif = j
                if sur and (demande or _APRES.search(re.split(r"[.!?\n]", z[fin:fin+45])[0]) and not re.match(r"\s*(?:finalement|plutot|instead|rather)\s*(?:$|[,.;!\n])", z[fin:])): sur = False
                w = Verdict(); w.garde = C[cur]; w.rejets = [y for t, y in enumerate(C) if not _pareille(y, C[cur]) and not any(_pareille(y, C[u]) for u in range(t))]; w.tous, w.sur, w.motif = C, sur, motif; w.debut, w.fin = C[0].s, max(fin, C[-1].fin); w.indice = (C[0].e, C[1].s)
                if w.rejets:
                    w.neuf = _recrire(texte, z, C, G, (cur, sur, fin, r, rv, motif), next((y for y in reversed(L[:i]) if y.nat == C[0].nat), None)); f_ = _fondre(texte, z, C[0], C[cur]) if cur else None; w.dit = f_[0] if f_ else texte[C[cur].s:C[cur].e]; R.append(w)
        i = max(q, i+1) if len(C) > 1 else i+1
    return R

# ---------- les noms sans nature connue : « au cafe, non le parc il est ferme » ----------
_X = r"(?:(?:a l'|a la |au |aux |le |la |les |l'|un |une |en |chez |the |at the |in the |a |an )?(?!(?:c|ca|ce|je|on|il|elle|tu|it|that|they|we|you|i|mais|car|parce|because|merci|thanks|en|attends?|wait|plutot|trop|too|really|vraiment|pas|not|actually|finalement|enfin|sorry|pardon|maybe|peut|still|even|she|jamais|never)\b)[a-z]{3,}(?: de [a-z]+)?)"
_NOMS = re.compile(rf"(?P<avant>[,;]?\s+|[,;]\s*)(?P<non>{_NON}|pas|not)(?P<v>,?\s+)(?P<x>{_X}) (?=\S)")
_ART = r"^(?:l'|(?:a la|at the|in the|au|aux|le|la|les|un|une|en|chez|the|at|a|an) )"
@lie
def _noms(texte):
    """« on se voit au cafe, non le parc il est ferme » : pas besoin de savoir ce qu'est un parc, il est rejete aussitot nomme."""
    k = cle(texte); R, p = [], 0
    if len(k) != len(texte) or not re.search(rf"\b(?:{_NON}|pas|not)\b", k): return texte
    if not _NOMS.search(k): return texte
    k = cle(masque(_BLOC_CODE.sub(lambda m: "¤"*len(m[0]), texte))); T = verdicts(texte)
    if len(k) != len(texte): return texte
    W = {p.x for p in scanner(k)[1] if p.k == "V"} if _NOMS.search(k) else ()
    for m in _NOMS.finditer(k):
        if any(v.debut < m.end() and m.start() < v.fin for v in T): continue
        if re.sub(_ART, "", m["x"]) in W: continue                                            # une valeur connue : verdicts() a deja juge
        r = next((_raison(n, y, 0) for n, q in _R[:5] if (y := q.match(k, m.end()))), None); debut = re.split(r"[.!?\n]", k[max(0, m.start()-300):m.start()])[-1]
        if re.search(rf"\b{re.escape(re.sub(_ART, '', m['x']))}\b", debut[-40:]): continue                      # « ou monthly, no, monthly is too slow » : redite pour etre jetee
        if not r or r.pol >= 0 or not r.fort or not _acheve(k, r.e, next((y.start() for y in _FINPH.finditer(k, r.e)), len(k))) or _tiers(debut) or len(debut.split()) < 2 or _DIT.search(debut+" "): continue
        if m["non"] in ("pas", "not") or "," in m["v"] or not re.search(r"[,;]", m["avant"]): continue       # seulement « , non le parc il est ferme » ; « la reponse est non, le budget... », « pas la chambre elle est trop petite » sont deja clairs
        if _APRES.search(re.split(r"[.!?\n]", k[r.e:])[0][:45]) or re.match(r"[^.!?\n]*\?", k[r.e:]): continue      # il change encore d'avis : a l'IA de lire
        R.append(texte[p:m.start("avant")]+(", because " if _anglais(texte) else ", car ")); p = m.start("x")
    return "".join(R)+texte[p:]
_DEUX = re.compile(rf"(?P<a>\b(?P<d>un|une|le|la|les|au|a la|en|avec|sur|dans|chez|a|an|the|with|in|on) (?:[a-z'-]+)(?: [a-z'-]+){{0,2}}?),? (?:(?:ou(?: alors| bien| plutot)?|or(?: maybe)?|{_NON}|en fait|actually|plutot|finalement),? )+(?P=d) [a-z'-]+(?: [a-z'-]+){{0,2}}?(?=[\s,;.!…-]+(?:{_NON}|{_COR}|{_HES}|oublie|laisse|forget|never))")
@lie
def _renvois(texte):
    """« un logo avec un lion, ou un aigle, non finalement la premiere idee » : les deux choses commencent pareil, la premiere revient."""
    k = cle(texte)
    if len(k) != len(texte) or not re.search(r"premiere?|1ere?|first|original|initial|debut", k): return texte
    m = _DEUX.search(k); r = m and _RENVOI.match(k, m.end())
    if not r or not r["l"].strip() or not (r["un"] or r["debut"]) or re.search(r"[?]", k[m.start():r.end()+2]): return texte
    return texte[:m.end("a")]+texte[r.end():]

# ---------- ce que le reste du code utilise ----------
_ORIGINE = {}                                                                               # message eclairci -> message d'origine : ce que nous avons enleve reste connu des notes
def eclaircir(texte):
    """Le message ou chaque revirement sur est dit clairement. Tout le reste ressort identique."""
    x = texte
    for v in reversed([v for v in verdicts(texte) if v.neuf and not _perd(texte, *v.neuf, v.tous)]): a, b, y = v.neuf; x = x[:a]+y+x[b:]
    x = _renvois(_noms(x))
    if x != texte:
        if len(_ORIGINE) > 64: _ORIGINE.clear()
        _ORIGINE[x] = _ORIGINE.get(texte, texte)
    return x
@lru_cache(128)
def _valeurs(x): z, P = scanner(x); return [(p.nat, p.val, p) for p in [*(p for p in P if p.k == "V"), *_mentions(z, P)] if p.nat != "nombre_de"]
def _egale(m, p): return _pareille(m, p) or m.nat == p.nat == "date" and m.val % 100 == p.val % 100
def _la(m, L): return any(_egale(m, p) for _, _, p in L)
def _reste(m, v, S, L, texte):
    """La valeur m du revirement v est-elle encore dite dans le texte, POUR CE REVIREMENT ? Dite ailleurs dans le message pour autre chose (« rappelle Julie jeudi »), elle doit y etre une fois de plus, ou tout pres de l'autre choix."""
    ici = {p.s: p for _, _, p in L if _egale(m, p)}
    if not ici: return False
    if len(ici) > len({p.s for _, _, p in S if _egale(m, p) and not v.debut <= p.s < v.fin}): return True
    return any(re.search(r"\b(?:ou|or|non|no|not|plutot|vs)\b", x := cle(texte[min(p.e, q.e):max(p.s, q.s)])) and len(x) < 50 or re.fullmatch(r"[\s,]*(?:et|and|puis|then|/|,|-)[\s,]*(?:(?:le|la|les|a|en|the|on|at|in) )?", x) for a in ici.values() for p in [a] for o in v.tous if not _pareille(o, m) for _, _, q in L if _egale(o, q))
def respecter(avant, apres):
    """Vrai si une regle qui a change le texte n'a perdu ni la valeur gardee d'un revirement sur, ni l'une des deux d'un revirement incertain."""
    if avant == apres: return True
    V = verdicts(avant)
    if not V: return True
    L = _valeurs(apres); M = sorted({p.s: p for _, _, p in L}.values(), key=lambda p: p.s)
    def suite(T): it = iter(M); return all(any(_egale(m, p) for p in it) for m in T)            # « friday no wait thursday friday... » : toutes, et dans l'ordre
    return all(_la(v.garde, L) if v.sur else suite(v.tous) for v in V)
def _cles(v): return {c for m in v.tous for c in (cle(m.x), re.sub(r"\.0$", "", str(m.val % 100 if m.nat == "date" else m.val)))}
def accorder(texte, D):
    """D : [(abandonne, garde)] trouves ailleurs. Ceux qui parlent des memes valeurs cedent la place au verdict ; un revirement incertain n'annonce rien."""
    V = verdicts(texte)
    if not V: return D
    def tete(x): x = cle(str(x)).strip(); m = re.search(r"\d+(?:[.,]\d+)?", x); return {x, m[0] if m else x}
    K = [_cles(v) for v in V]; R = [(a, b) for a, b in D if not any(tete(a) & k and (not str(b).strip() or tete(b) & k) for k in K)]
    return R+[(texte[m.s:m.e], v.dit) for v in V if v.sur for m in v.rejets]
def trancher(texte, D):
    """La meme chose pour avis.decisions : les decisions qui touchent les valeurs d'un verdict sont remplacees par la sienne."""
    V = verdicts(texte)
    if not V: return D
    S = [(m.s, m.fin) for v in V for m in v.tous]; touche = lambda z: z and any(z[0] < b and a < z[1] for a, b in S); R = [d for d in D if not touche(d["ou_ancien"]) and not touche(d["ou_nouveau"]) and not (d["nouveau"] == "" and any(d["debut"] < v.fin and v.debut < d["fin"] for v in V))]
    for v in V:
        g = v.garde
        for m in v.rejets: R.append({"ancien": texte[m.s:m.e], "nouveau": texte[g.s:g.e], "nature": g.nat if g.nat != "nombre" else m.nat, "sur": v.sur, "debut": v.debut, "fin": v.fin, "indice": texte[v.indice[0]:v.indice[1]].strip(" ,.;:!?…-\n"), "ou_ancien": (m.s, m.e), "ou_nouveau": (g.s, g.e), "objet": " ".join(sorted(g.obj or m.obj))})
    return sorted(R, key=lambda d: (d["debut"], d["fin"]))
def doute(source, texte, en=False):
    """Les revirements incertains dont le texte final ne garde qu'une valeur : [« 14 h ou 15 h »]. La personne tranche."""
    V = [v for v in verdicts(source) if not v.sur]; R = []
    if V:
        L = _valeurs(texte); S = _valeurs(source)
        for v in V:
            T = [m for i, m in enumerate(v.tous) if not any(_pareille(m, y) for y in v.tous[:i])]
            if not all(_reste(m, v, S, L, texte) for m in T): R.append((" or " if en else " ou ").join((source[m.s:m.e]+(source[m.e:m.fin] if m is T[-1] else "")).strip() for m in T))
    return R
def utiles(source, notes, texte="", dit=""):
    """Les notes sans celles qui reclament une valeur rejetee a coup sur (« 15 h c'est trop tard » n'a pas a etre dans la demande), ni celles que la note de doute dit deja. dit : le message d'origine."""
    if not notes: return notes
    dit = _ORIGINE.get(dit, dit); Q = set(doute(source, texte)+doute(source, texte, True)) if texte else set()
    W = [(x, v) for x in dict.fromkeys((source, dit)) if x for v in verdicts(x)]; V = [v for _, v in W if v.sur]; H = [v for x, v in W if not v.sur and Q and x == source]
    if not W: return notes
    z, P = scanner(source); T = _mentions(z, P); R = [m for v in V for m in v.rejets if sum(_la(m, [("", 0, y)]) for y in T) <= sum(_la(m, [("", 0, y)]) for w in V for y in w.tous)]      # la meme heure dite ailleurs pour autre chose : la note reste
    F = _valeurs(texte) if texte else []
    def dedans(q): M = re.findall(r"[a-z']{3,}", q); return bool(M) and any(all(re.search(rf"\b{re.escape(w)}\b", c[v.debut:v.fin]) and not re.search(rf"\b{re.escape(w)}\b", c[:v.debut]+" "+c[v.fin:]) for w in M) for x, v in W if v.sur and _la(v.garde, F) for c in [cle(x)])
    def inutile(n):
        n = str(n); c = cle(n); L = _valeurs(n.split(" : ", 1)[-1]); q = c.split(" : ", 1)[-1].strip()
        if (c.startswith("mot perdu") or not L and " : " not in c and len(c.split()) < 8) and dedans(q): return True      # les mots de la raison : « c'est ferie », « it looks nicer »
        if not L or n.startswith(("abandon", "chiffre invent", "sens")) or len(c.split()) > 16: return False
        if H and all(any(_la(m, [x]) for v in H for m in v.tous) for x in L): return True
        return len(c.split()) < 9 and not n.startswith(("ajout", "added")) and any(any(_la(m, [x]) for m in R) for x in L) and all(any(_la(m, [x]) for m in R) or any(_la(v.garde, [x]) and _la(v.garde, F) for v in V) for x in L)
    return [n for n in notes if n in Q or not inutile(n)]
def expliquer(dit, source, notes, texte, en=False):
    """Les alertes du controle, relues avec le message d'origine : ce que nous avons ecarte reste connu. « chiffre invente : 11 » alors que la personne a dit 11, ou une valeur ecartee que l'IA a gardee a la place de la bonne : les deux sont montrees."""
    D = _ORIGINE.get(dit, dit); N = utiles(source, notes, texte, dit); V = [v for v in verdicts(D) if v.sur]
    if not V: return N
    F = _valeurs(texte); S = _valeurs(D); R = []
    for v in V:
        m = next((m for m in v.rejets if _la(m, F) and sum(_egale(m, p) for _, _, p in S if not v.debut <= p.s < v.fin) == 0), None)
        if m and not _la(v.garde, F): R.append((m, (" or " if en else " ou ").join(D[x.s:x.e] for x in (v.garde, m))))
    return list(dict.fromkeys([x for _, x in R]+[n for n in N if not (str(n).startswith("chiffre invent") and any(_la(m, _valeurs(str(n).split(" : ", 1)[-1])) for m, _ in R))]))
def calmer(source, U, E):
    """La couture (carte, couverture, recoudre) ne tranche pas a la place du verdict : une idee dont il ne manque que des valeurs d'un revirement incertain, ou que la raison d'un rejet sur, est tenue pour dite. doute() montrera les deux valeurs."""
    V = verdicts(source)
    if not V: return E
    T = {u["id"]: u for u in U}; R = []
    for e in E:
        u = T.get(e["id"]); M = [str(x) for x in e.get("manque") or []]
        for v in V if u and M and e["etat"] in ("contredit", "partiel", "absent") else ():
            if not (u["debut"] < v.fin and v.debut < u["fin"]): continue
            K = v.rejets if v.sur else v.tous; L = [_valeurs(x) for x in M]
            if e["etat"] != "absent" and all(l and all(any(_la(m, [y]) for m in K) for y in l) for l in L) or e["etat"] == "absent" and u["type"] != "demande" and (_valeurs(u["texte"]) or v.sur and v.debut <= u["debut"] and u["fin"] <= v.fin) and all(any(_la(m, [x]) for m in K) for x in _valeurs(u["texte"])): e = {**e, "etat": "dit", "manque": []}; break
        R.append(e)
    return R
