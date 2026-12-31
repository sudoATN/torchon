"""Ce que la personne refuse, element par element : « allergique aux noix, au lait et au sesame », « no nuts, no milk », « interdits : ... autorises : ... », « tout sauf ».
Chaque element d'une liste refusee doit se retrouver refuse dans le texte rendu. perdus(message, texte) -> [extrait du message]. Au doute, rien."""
import re, functools
from ligature import lie
from analyse import cle
S = lambda s: frozenset(s.split())
_ART = r"(?:(?:any|the|an?|de la|du|des|de|les?|la|a la|aux?|to|une?|my|mes|mon|ma|raw|whole|either) |de l'|a l'|l'|d')"
_NU = r"(?:(?:sans|without) (?:using|utiliser|adding|ajouter|mettre)|no|sans|without|aucune?|zero|free (?:of|from))(?= )"
_PEUT = r"(?:can'?t|cannot|can not|must(?:n'?t| not)|(?:should|do|does|is|are|will|wo)(?:n'?t| not)(?: allowed to)?|dont|doesnt|never|not) (?:have|eat|take|drink|stand|tolerate|touch|use|include|add|contain|like|want|need|lose)|(?:peu\w+|supporte\w*|mange\w*|boi\w+|tolere\w*|doi\w+|veu\w+|voulons|aime\w*|met\w*|ajoute\w*|prend\w*) (?:surtout |absolument )?(?:pas|jamais|plus)(?: (?:manger|boire|prendre|avoir|supporter|toucher|utiliser|perdre|mettre|voir|de|d'|du|des))*"
_GRAVE = r"allerg\w+|intoleran\w+|(?:can'?t|cannot|cant|not allowed to|must not|mustn'?t) (?:have|eat|take|drink|tolerate)|(?:peu\w+|supporte\w*|doi\w+) (?:pas|jamais|plus) (?:manger|boire|prendre|avoir)"
_TITRE = r"(?:(?:choses? |aliments? |ingredients? |things? |foods? )?(?:interdits?|interdites?|a eviter|a bannir|bannis?|forbidden|banned|not allowed|off limits|avoid(?: at all costs?)?|evite[rsz]?|sans|no|without|allerg\w+|refuses?)) ?: ?"
_OUVRE = re.compile(rf"(?<![\w'-])(?:(?P<t>{_TITRE})|(?P<g>(?:{_GRAVE})(?: (?:a|aux?|to|de|d')(?= ))?)|(?P<s>tout sauf|sauf|(?:any|every|no)(?:thing|one|body)? but|(?:any|every) [a-z]+ but|except(?: for)?)|(?P<v>avoid(?:ing)?|evit(?:e[rsz]?|ant|ons)(?: absolument)?|{_PEUT})|(?P<n>{_NU}|pas d[eu']|pas des))")
_STOP = S("but mais ok autorise autorises autorisees allowed because car parce parceque cause so donc since puisque comme for pour if si when quand unless he she it i we they il elle on je tu nous vous ils elles that which who qui que qu please stp svp thanks merci instead plutot then puis nothing pls plz im whatever surtout uh um euh hein must requests whatsoever at fais jai tai obv lol mdr non instead carte donne make give write ecris trouve trouver trouvez cherche suggere conseille suggest find pick choose plan explain explique dis tell propose need besoin help aide except sauf only juste just y yes oui is are est sont was with avec at in on over under above near sur dans chez during pendant while avant before apres after until jusqu than par by from depuis mon she's he's it's i'm c'est autres")
_NIE = re.compile(r"\b(?:no|not|cannot|cant|never|without|avoid\w*|none|nothing|neither|nor|except|exclud\w*|forbid\w*|forbidden|banned|free|leave|leaving|skip\w*|omit\w*|off|allerg\w*|intoleran\w*|ne|n|pas|jamais|sans|aucune?|evit\w*|interdi\w*|sauf|exclu\w*|rien|ni|hors|bann\w*|proscri\w*|refus\w*|hate\w*|dislik\w*|deteste\w*|deconseill\w*|contre-indiqu\w*|zero|instead|rather|apart|but|supprim\w*|retir\w*|remov\w*|enlev\w*|remplac\w*|replac\w*|lieu|risk\w*|risque\w*|danger\w*|prevent\w*|keep|garde\w*|protect\w*|preserv\w*|stop\w*|arret\w*|limit\w*|moins|less|manqu\w*|lack\w*)\b|n't\b|\bn'|-free\b")
_COUL = S("lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday matin soir midi morning evening noon tonight tomorrow demain")
_CREUX = S("charge charges problem probleme problemes worries souci soucis way idea idee doute doubt matter rush hurry cap stress reponse need question questions one body thing longer more less plus moins later doubt pression chance clue sense bug wait thanks point sure peur mal other others chose choses truc trucs autre bla blabla bullshit fluff")
def _tete(w): return w[:-1] if len(w) > 3 and w[-1] in "sx" and w[-2:] != "ss" else w
_INTRO = re.compile(r"(aux?|a|de|d|du|des)(?:[ '])")
def graves_(t, p): return bool(re.search(r"(?:allerg|intoleran)[a-z]* (?:a |au |aux |to )?$|(?:manger|boire|prendre|avoir) (?:de |d')?$", t[max(0, p-30):p]))
def _items(t, p, chaine):
    """Les elements refuses a partir de p : [(debut, fin, mots)]."""
    R = []; q = p+(len(t[p:])-len(t[p:].lstrip()) if chaine else 0); lien = "r"
    while q < len(t):
        m = re.match(rf"[ \t]*(?:(?:[-*•] ?)|{_ART})*", t[q:]); q += m.end(); a = q; W = []
        while (w := re.match(r"((?:st|dr|mr)(?=\. )|[a-z][a-z'-]*)(?:(?<=\bst)\.)?(?= |$|[,;.:!?\n)/])", t[q:])) and len(W) < 4:
            x = w[1]
            if re.match(r"(?:j|c|qu|n|t|m|s|i|we|they|you|he|she|it)'", x) or x in _STOP or not W and re.match(r"[a-z']+ (?:des|du|some|any) ", t[a:]) and _verbe(x) or W and re.match("allerg|intoleran", x) or not W and re.match("allerg|intoleran", x) or x in ("et", "and", "or", "ou", "ni", "nor", "no", "not", "pas", "sans", "aucun", "aucune", "plus", "avoid", "never", "jamais") : break
            if x not in ("anywhere", "partout", "ever", "the", "my", "mes", "mon", "ma", "stuff", "things", "anything", "food", "foods", "trucs", "aliments", "de", "d", "of", "a", "au", "aux", "la", "le", "les", "du", "des"): W.append(x)
            q += w.end(); s = re.match(r" (?!$)", t[q:]); q += 1 if s else 0
            if not s: break
        q = max(q, a)
        b = len(t[:q].rstrip())
        if not W or not re.match(r"\s*(?:$|[,.;!?\n)/]|(?:et|and|ou|or|ni|nor|no|pas|sans|without|please|pls|stp|svp|either|non plus|it|them|ca|cela|over|on|in|at|sur|dans|under|above|for|pour|with|avec|during|pendant|before|avant|after|apres|near|because|but|mais|car)\b)", t[b:]): break      # coupe par autre chose qu'une fin d'element : une nouvelle phrase, pas une liste
        
        if R and re.match(r"\s*(?:alors|plutot|then|instead|rather)\b", t[b:]) or R and W[-1] in ("alors", "instead", "plutot"): break      # « pas le citron, au chocolat alors » : la suite est le bon choix
        R.append((a, b, tuple(W), lien)); 
        l = re.match(rf"\s*(?:,|/|;(?= ?(?:no|sans|pas)\b))?\s*(?:(?:(?P<e>et|and)|or|ou|ni|nor|&) )?(?:(?P<r>no\b|pas d[eu']|pas des\b|sans\b|without\b|aucune?\b|ni\b|nor\b|not\b) ?)?" if not chaine or "\n" not in t[b:b+3] else r"\s*\n\s*(?P<p>[-*•])(?P<e>)(?P<r>)", t[b:])
        if not l or not l[0].strip() or "\n" in l[0] and not chaine: break
        q = b+l.end(); g = l.groupdict(); lien = "r" if g.get("r") else "e" if re.search(r"[a-z&]", l[0]) else "a" if (x_ := _INTRO.match(t, q)) and (y_ := re.search(r"\b(aux?|a|de|d|du|des)[ '](?:la |l')?$", t[:a])) and x_[1][0] == y_[1][0] else ","
        pareil = "," not in l[0] and re.search(r"\b(?:la |les? |l'|the )$", t[:a]) and re.match(r"(?:la |les? |l'|the )[a-z'-]+(?: [a-z'-]+)?\s*(?:$|[,.;!?\n)])", t[q:])      # « en evitant les noix et les oeufs »
        if g.get("e") and not g.get("r") and not pareil and re.match(r"(?:an?|une?|the|some|plenty|lots?|beaucoup|du|des|la|le|les|my|mon|ma)\b", t[q:]): break      # « no nuts, and a cake » : la suite est voulue
        if re.match(r"[a-z']+ (?:an?|the|une?|le|la|les|me|moi|mon|ma|my|your|about|to) ", t[q:]) and not re.search(r"\b(?:ni|nor|or|ou)\b", l[0]): break      # « anything but shrimp, pick a restaurant »
        if g.get("e") and not g.get("r") and re.match(r"[a-z]+ (?:it|them|les?|la|[a-z]+ (?:to|a|vers|in|on|dans|sur))\b", t[q:]) and "verb" in _natures(re.match(r"[a-z']+", t[q:])[0]): break      # « dont touch the colors, and move it to the left »
        if not re.search(r"\b(?:ni|nor|or|ou|no)\b", l[0]) and not chaine and re.match(r"[a-z']+", t[q:]) and _verbe(re.match(r"[a-z']+", t[q:])[0]): break
    if not chaine and len(R) < 4: k = max((i for i, x in enumerate(R) if x[3] in "rea"), default=0) if len(R) > 2 or graves_(t, p) else max((i for i, x in enumerate(R) if x[3] in "re"), default=0); R = R[:k+1]      # « no beans, my dad hates them » : une virgule seule n'ouvre pas une liste
    return R
@functools.lru_cache(4096)
def _natures(w):
    from revision import natures; return frozenset(n for _, n, _ in natures(w))
@functools.lru_cache(4096)
def _verbe(w):
    from revision import natures; N = {n for _, n, _ in natures(w)}; return "verb" in N and not N & {"noun", "adj"}
@functools.lru_cache(256)
def refuses(t):
    """[(debut du refus, debut, fin, mots, genre)]"""
    R = []; vu = 0
    for m in _OUVRE.finditer(t):
        if m.start() < vu: continue
        g = m.lastgroup; I = _items(t, m.end()+(t[m.end():m.end()+1] == " "), g == "t" or t[m.end()-1:m.end()] == ":")
        if g == "g" and not re.search(r"\b(?:a|aux?|to)$|have|eat|take|drink|tolerat|manger|boire|prendre|avoir", m[0]) and not re.match(r" (?:a|aux?|to) ", t[m.end():]): continue
        if g == "n" and m[0] in ("no", "zero") and (re.search(r"\w $", t[:m.start()]) and not re.search(r"\b(?:and|so|but|with|please|pls|has|have|want|wants|need|is|are|theres|there's|there is) $", t[:m.start()]) or re.match(r" (?:the|not|no|i|my|wait|it|its|that|this|a|an|\d)\b", t[m.end():])): continue
        if re.search(r"\b(?:(?:jamais|pas) dit|never said|didnt say|didn't say)\b[^.;!?\n]{0,30}$", t[:m.start()]) or re.match(r" ?(?:nobody|noone|no one|nothing|personne|rien)\b", t[m.end():]): continue      # « j'ai jamais dit que je voulais pas de photo », « cant have nobody » : deux refus se defont, ou disent autre chose qu'une liste
        if re.match(r"sans|without", m[0]) and re.search(r"\b(?:pas|not|never|jamais|isnt|isn't|aint) $", t[:m.start()]): continue      # « not without mistakes » : il y en a
        if re.match(r"[^.;:!?\n]{0,60}?\b(?:sans (?:me |m'|nous |mon |ma |notre |avoir |l'avoir |prevenir|demander)|without (?:my |asking|telling|checking|me ))", t[m.start():]): continue      # interdit « sauf accord » : une condition, pas un refus
        L = [x for x in I if not set(x[2]) & (_COUL | _CREUX) and not any(re.search(r"\d", w) for w in x[2])]
        if L: vu = L[-1][1]; R += [(m.start(), a, b, W, g) for a, b, W, _ in L]
    return tuple(R)
def _la(W, T, s, dit):
    """L'element est-il nomme dans le texte ? Tous ses mots pleins, a l'accord pres ; ou un synonyme."""
    return all(re.search(r"(?<![a-z])"+re.escape(_tete(w)[:max(4, len(_tete(w))-1)] if len(w) > 5 else _tete(w)), T) or w in dit for w in W)
_GENRES = [(re.compile(r"\b"+a+r"\b"), S(b)) for a, b in ((r"(?:nuts?|noix|fruits? a coque|nut-free)", "peanut cashew almond walnut hazelnut pecan pistachio arachide cacahuete noisette amande pistache cajou nut noix macadamia"), (r"(?:dairy(?:-free)?|milk products?|laitages?|produits? laitiers?|lactose)", "milk cheese cream butter yogurt lait fromage creme beurre yaourt lactose dairy"),
    (r"(?:poultry|volailles?)", "chicken poulet turkey dinde duck canard"), (r"(?:peanuts?|arachides?|cacahuetes?)", "peanut arachide cacahuete"), (r"(?:seafood|shellfish|fruits? de mer|crustaces?|fish|poissons?)", "shrimp prawn crab lobster shellfish mussel oyster crevette crabe homard moule huitre mollusque poisson fish salmon tuna saumon thon"), (r"(?:vegan\w*|vegeta\w*|meat|viande)", "meat viande pork porc beef boeuf chicken poulet ham jambon bacon fish poisson egg oeuf milk lait honey miel lamb agneau turkey dinde gelatin gelatine"), (r"(?:alcoh?ol\w*|sober)", "wine vin beer biere rum rhum vodka alcohol alcool"), (r"(?:halal|kosher|casher)", "pork porc bacon ham jambon alcohol alcool"))]
def _dessous(W, s, T):
    """Un mot plus large, que seul le texte emploie, couvre-t-il cet element ? « no milk, no cheese » rendu « dairy-free »."""
    return any((_tete(w) in L and not r.search(s) or r.fullmatch(w)) and r.search(T) for r, L in _GENRES for w in W)
@lie
def perdus(source, texte):
    s, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'")
    if len(s) != len(source) or len(s) > 6000: return []
    T = re.sub(r"\n\s*(?:[-*•]|\d+[.)]) ", ", ", re.sub(r":\s*\n+\s*(?:[-*•]|\d+[.)]) ", ": ", T))      # « A exclure : » porte sur toutes ses puces
    if X := ferme_jour(s, T)+gardes(s, T): return [re.sub(r"\s+", " ", source[a:b]).strip() for a, b in X[:2]]
    R = refuses(s)
    if not R: return []
    from doutes import Dit, _voisins; from analyse import langue
    l = langue(re.findall(r"[a-z']+", T)); mots = {w for r in R for w in r[3]}
    if l != langue(re.findall(r"[a-z']+", s)): return []
    d = Dit(texte, l, _voisins(mots | set(re.findall(r"[a-z]{3,}", T)), l)); P = []; groupes = {}
    for r in R: groupes.setdefault(r[0], []).append(r)
    # une chaine « no a, no b, no c » fait un seul groupe
    G = []; 
    for k in sorted(groupes):
        g = groupes[k]
        if G and re.fullmatch(r"[\s,;]*(?:(?:and|et|or|ou) )?", s[G[-1][-1][2]:k]): G[-1] += g
        else: G.append(list(g))
    for g in G:
        if re.match(r"[ ,;.]*(?:(?:oh|euh|uh|um) )?(?:no wait|wait|non attends|attends|actually|en fait|finalement|i mean|enfin|plutot)\b", s[g[0][2]:]) or re.match(r"[ ,;.]*(?:no wait|wait|non attends|attends|actually|en fait|finalement|i mean|enfin|plutot)\b", s[g[-1][2]:]): continue      # « no olives, no wait no onions » : la personne se reprend
        la = [_la(r[3], T, s, d) for r in g]; fort = any(r[4] in "gt" for r in g)
        for r, y in zip(g, la):
            ailleurs = re.search(r"(?<![a-z])"+re.escape(_tete(r[3][-1])[:5]), s[:r[0]]+" "*(r[2]-r[0])+s[r[2]:])
            if not y:
                if (sum(la) >= 1 and len(g) > 1 or fort) and not _dessous(r[3], s, T) and not ailleurs and (not any(map(_verbe, r[3])) or re.search(r"\b(?:ni|nor) $", s[:r[1]])) and not (r[4] == "v" and re.match(r"(?:dont|don't|do not|never) (?:run|bump|touch|move|change|edit|delete|update|make|write|say|tell)\b", s[r[0]:r[2]])): P.append((r[1], r[2], r[0]))
                continue
            if ailleurs: continue
            F = [p for p in re.split(r"[.!?;\n]+", T) if _la(r[3], p, s, ())]
            if F and all(_voulu(p, r[3], R, r[4]) for p in F): P.append((r[1], r[2], r[0]))
    out = []
    for a, b, k in P:
        x = source[k:b] if b-k <= 46 else source[a:b]
        out.append(re.sub(r"\s+", " ", x).strip(" ,;.:"))
    return list(dict.fromkeys(out))[:2]
_AVEC = re.compile(r"\b(?:avec|with|using|use|utilise[rz]?|utilisant|incluant|including|include|inclus|inclue[rz]?|contenant|containing|ajoute[rz]?|add|adding)(?: (?:some|the|an?|any|du|de la|des|de l'|le|la|les|l'|un|une|plenty of|beaucoup de|surtout|mostly))?[ ']*$")
def _demande(p, W):
    """« sans oeufs ni lait » rendu « sans oeufs, avec du lait » : l'element est demande en toutes lettres, meme si la phrase refuse autre chose."""
    M = list(re.finditer(r"(?<![a-z])"+re.escape(_tete(W[0])[:5]), p))
    if not M: return False
    for m in M:
        av = re.split(r"[,;:(]| (?:mais|but) ", p[max(0, m.start()-60):m.start()])[-1]
        x = _AVEC.search(av)
        if x and not re.match(r"avec|with|contenant|containing|inclu", x[0]): av = p[max(0, m.start()-90):m.start()]; x = _AVEC.search(av)      # « do not add music, use photos » : le refus porte sur toute la suite d'ordres
        if not x or re.search(r"\b(?:not|never|no|cannot|cant|dont|without|sans|pas|jamais|ne|n|avoid\w*|evit\w*|stop\w*|arret\w*|interdi\w*|instead|rather|lieu|plutot|refus\w*|than|que)\b|n't\b", av[:x.start()]) or re.search(r"\bnon\b|\bn'", av) or re.match(r"[a-z]*[- ]free|[^,;.]{0,25}\b(?:interdit|exclu|banni|proscri|forbidden|banned|not |n't|pas )", p[m.start():]): return False
    return True
_DIT_NON = re.compile(r"\b(?:et non|non|pas|jamais|sans|aucune?s?|ni|evit\w+|interdi\w+|exclu\w*|excepte|sauf|hormis|hors|ecart\w+|proscri\w+|bann\w+|en dehors|not|no|never|without|avoid\w*|exclud\w*|except|apart from|other than|nor|neither|cannot|forbid\w*|forbidden|banned|off[- ]limits|instead of|rather than|plutot que|au lieu)\b|n't\b|-free\b")
_CUE = re.compile(r"\b(?:(?:et |and |mais |but )?(?:surtout |especially )?(?:pas|sans|not|no|without|ni|nor|aucune?)(?: (?:de|d'|du|des|la|le|les|l'|en|a|au|aux|in|to|the|any|an?|with|avec|pour|for|sur|on))*)[ ']+")
_LIAISON = S("de d du des la le les l en a au aux in to the any an avec with pour for sur on et and mais but stp svp please pls surtout il elle on je tu it y un une")
def _refuse(w, T):
    """Partout ou le texte nomme ce mot, un seul refus porte sur lui : avant, dans la meme phrase, ou juste apres."""
    M = list(re.finditer(r"(?<![a-z])"+re.escape(_tete(w)[:max(4, len(_tete(w))-1)] if len(w) > 5 else _tete(w))+r"[a-z]*", T))
    for m in M:
        av = re.split(r"[.!?;\n]|, (?=(?:mais|but|et|and|avec|with)\b)| (?:mais|but|avec|with) ", re.sub(r"^\w*", "", T[max(0, m.start()-70):m.start()]) if m.start() > 70 else T[:m.start()])[-1]; ap = re.split(r"[.!?;:,\n]| (?:et|and|mais|but|car|because) ", re.sub(r"\w*$", "", T[m.end():m.end()+45]) if m.end()+45 < len(T) else T[m.end():])[0]      # jamais un mot coupe : « notre » coupe en « not » passait pour un refus
        P = av.split(","); av = P[-1]
        if not re.sub(r"\b(?:et|ou|ni|and|or|nor|le|la|les|l|the|du|de|d|des|en|a|au|aux|any)\b|[' ]", "", av):      # une suite de noms : le refus est devant le premier ; « pas trop complique, elle a internet » : deux idees
            for p in P[-2::-1]:
                av = p+" "+av
                if len(p.split()) > 3 or _DIT_NON.search(p): break
        if re.search(r"(?<!\w)(?:pas|no|sans|ni|not|without|nor) (?:de |d'|la |les? |l'|des |any |the )?$", av) and not re.search(r"\b(?:evit|interdi|exclu|refus|avoid|exclud|forbid|sauf|except|n[' ]?est)[a-z]* (?:pas|not) \S*\s?$", av): continue      # « pas l'Espagne pas l'Italie » : chacun a son refus
        if len(_DIT_NON.findall(av)) + len(_DIT_NON.findall(ap)) != 1: return False
    return bool(M)
@lie
def rendu(note, source, texte):
    """Un refus annonce comme perdu est-il dans le texte, dit autrement ? « pas a moi » rendu « et non a moi », « surtout pas de rose » rendu « le rose est a proscrire ». Rien d'autre dans la note, aucun chiffre ; au doute, la note reste."""
    y = cle(str(note)).replace("’", "'"); T = cle(texte).replace("’", "'"); ajout = re.match(r"(?:ajoute|added) ?: ", y); mots = lambda x: [w for w in re.findall(r"[a-z]+", x) if w not in _LIAISON]
    if re.search(r"\d", y) or len(y) > 90: return False
    if ajout:
        W = mots(y[ajout.end():]); s = cle(source).replace("’", "'")
        return bool(W) and all(len(w) > 2 and _refuse(w, s) and _refuse(w, T) for w in W)
    if not (m := _CUE.search(y)): return False
    A = mots(y[:m.start()]); B = [mots(x) for x in _CUE.split(y[m.start():]) if x.strip()]
    if not B or len(A) > 4 or any(not b or len(b) > 2 for b in B): return False
    return all(re.search(r"(?<![a-z])"+re.escape(w[:max(3, len(w)-2)]), T) and not _refuse(w, T) for w in A) and all(_refuse(w, T) for b in B for w in b)
def _voulu(p, W, R, g):
    """Dans cette phrase du texte, l'element est-il demande, donc l'inverse du message ? Aucun refus dans la phrase, ou des refus qui viennent apres et visent chacun un autre element refuse."""
    if _demande(p, W): return True
    N = [m for m in _NIE.finditer(p)]
    if not N: return g in "gt" or g == "s" and bool(re.search(r"\b(?:including|included?|includes|even|y compris|compris|inclus\w*|meme)\b", p))
    m = re.search(r"(?<![a-z])"+re.escape(_tete(W[0])[:5]), p); 
    if not m or N[0].start() < m.start(): return False
    return all(any(re.match(rf"[^,.;]{{0,30}}(?<![a-z]){re.escape(_tete(r[3][-1])[:4])}", p[n.end():]) for r in R if r[3] != W) for n in N)
_JOURS_F = {j: k for k, L in enumerate(("lundis?|mondays?|mon", "mardis?|tuesdays?|tues?", "mercredis?|wednesdays?|wed", "jeudis?|thursdays?|thurs?", "vendredis?|fridays?|fri", "samedis?|saturdays?|sat", "dimanches?|sundays?|sun")) for j in [L]}
_FERME = r"(?:fermee?s?|closed|shut|on ferme|we close|repos)"; _OUVRE_J = r"(?:ouver\w+|ouvr\w+|open(?:s|ed|ing)?)"
def ferme_jour(s, T):
    """« ferme le lundi et ouvert de 9h a 19h les autres jours » rendu « ouvert le lundi » : le jour change de camp. Un jour colle a « ferme » dans le message, colle a « ouvert » dans le texte, et plus jamais refuse."""
    P = []
    for j in _JOURS_F:
        m = re.search(rf"\b{_FERME} (?:(?:le|les|on|tous les|every) )?(?:{j})\b", s)
        if not m or re.search(rf"\b{_OUVRE_J}(?: [a-z]+){{0,2}} (?:{j})\b", s[:m.start()]+" . "+s[m.end():]): continue
        F = [p for p in re.split(r"[.!?;\n]", T) if re.search(rf"\b(?:{j})\b", p)]
        if F and any(re.search(rf"\b{_OUVRE_J}(?: (?:aussi|egalement|also))? (?:(?:le|les|on|tous les|every|du) )?(?:{j})\b", p) for p in F) and not any(re.search(rf"\b(?:{_FERME}|sauf|except|but|not|pas|hors|hormis|a part)\b", p) for p in F): P.append(m.span())
    return P
_OTE = r"(?:supprim\w*|effac\w*|delet\w*|remov\w*|jet\w{1,4}|throw\w*|vir(?:e|er|ez)|enlev\w*|retir\w*|trash|bin|ditch|toss|wipe|erase)"
_GARDE = re.compile(r"\b(?:gard(?:e|er|ez|ons)|keep|conserv\w+|laiss(?:e|er|ez)|leave|touche pas(?: a| au| aux)?) (?:(?:just|only|juste|seulement|bien) )?(?:(?:celles?|ceux|ones?) (?:de |d'|du |des |from )?|(?:the|les?|la|mes|mon|ma|my|tous les|toutes les|all the) )?([a-z]{4,})")
def gardes(s, T):
    """« supprime les photos mais garde celles de Rome » rendu « y compris celles de Rome » : ce qui devait rester part aussi."""
    P = []
    if not re.search(rf"\b{_OTE}\b", s): return P
    for m in _GARDE.finditer(s):
        w = _tete(m[1]); r = re.compile(r"(?<![a-z])"+re.escape(w[:max(4, len(w)-1)]))
        if m[1] in _STOP or len(r.findall(s)) != 1: continue
        F = [p for p in re.split(r"[.!?;\n]", T) if r.search(p)]
        if F and all((g := re.search(rf"\b{_OTE}\b", p)) and g.start() < r.search(p).start() and not re.search(r"\b(?:gard\w+|keep\w*|kept|conserv\w+|laiss\w+|leav\w+|sauf|except\w*|but|mais|not|pas|n't|hormis|a part|apart|sans|without|preserv\w+|touche\w*|only|seulement|uniquement|sav\w+)\b|n't", p) for p in F): P.append(m.span())
    return P
if __name__ == "__main__":
    import sys; sys.stdout.reconfigure(encoding="utf8"); print(refuses(cle(sys.argv[1])), perdus(*sys.argv[1:3]) if len(sys.argv) > 2 else "")
