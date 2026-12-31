"""Les moments de la journee : « lundi soir » rendu « lundi matin ». Tous les autres mots sont la, le tri des notes n'y voyait qu'un doute. Ici, la note est sure :
le texte dit un moment que la personne n'a dit nulle part, et le sien n'y est plus ; ou bien le meme jour a change de moment. Ne touche jamais au texte."""
import re
from revision import cle
M, D, A, S, N = "matin", "midi", "apres-midi", "soir", "nuit"
# (forme, moments possibles). « night » est aussi le soir : « tonight », « game night » ; « nuit » non.
DITS = [(re.compile(rf"(?<![\w'-])(?:{f})(?![\w-])"), frozenset(c)) for f, c in ((r"matins?|matinees?|mornings?", (M,)), (r"midi|noon|midday", (D,)), (r"apres[- ]?midis?|aprems?|afternoons?", (A,)), (r"soirs?|soirees?|evenings?", (S,)),
    (r"nuits?|minuit|midnight", (N,)), (r"nights?|tonight|overnight", (S, N)))]
# ce que la personne a pu dire autrement : assez pour se taire, jamais pour alerter
AUTRES = [(re.compile(rf"(?<![\w'-])(?:{f})(?![\w-])"), frozenset(c)) for f, c in ((r"mat|mat1|matin\w*|morn\w*|a\.?m\.?|\d+(?:[:.h]\d\d)? ?a\.?m\.?|breakfast|brunch|petit[- ]dej\w*|p'?tit dej\w*|aube|dawn|sunrise|reveil\w*|wake\w*|waking|lever|leve", (M,)),
    (r"12|12 ?h(?:eures?)?|12[:h.]\d\d|12 ?pm|lunch\w*|dej|dejeun\w*|noon\w*|midday|cantine", (D, A)), (r"ap(?:re?)?m|aprem\w*|apresm\w*|aft\w*|arvo|gouter|sieste|nap", (A,)), (r"\d+(?:[:.h]\d\d)? ?p\.?m\.?", (A, S, N)),
    (r"soi\w*|swar\w*|swr|eve|evenin\w*|dinn?er\w*|souper\w*|supper|apero\w*|after ?work|coucher|couche|bed\w*|dodo|2nite|2night|tonite|tnt|tn|nite\w*|party|fete\w*|boum|teuf|clubb?\w*", (S, N)), (r"insomni\w*|dor[mst]\w*|sleep\w*|nocturne\w*|nightt?\w*|nuit\w*", (N, S)),
    (r"(?:1[3-7]) ?h(?:eures?)?(?: ?\d\d)?|1[3-7][:.]\d\d", (A, S)), (r"(?:1[7-9]|2[0-3]) ?h(?:eures?)?(?: ?\d\d)?|(?:1[7-9]|2[0-3])[:.]\d\d", (S, N)))]
JOUR = r"(?:lundis?|mardis?|mercredis?|jeudis?|vendredis?|samedis?|dimanches?|(?:mon|tues|wednes|thurs|fri|satur|sun)days?|demain|hier|tomorrow|yesterday)"
_AVANT = re.compile(rf"(?:(?:{JOUR}|ce(?:t|tte)?|le|la|les|du|de la|chaque|tous les|this|the|every|each|last|next|in the|at|early|late) ?(?:l')?)+$")
_CHANGE = re.compile(r"\b(?:non|nan|enfin|plutot|en fait|finalement|pardon|euh|no|wait|actually|sorry|rather|instead|scratch|i mean|attends?|decal\w*|repouss\w*|avanc\w*|report\w*|deplac\w*|chang\w*|mov\w*|resched\w*|push\w*|postpon\w*|au lieu)\b")
_PETITE = re.compile(r"(?<![\d:.,])(?:[1-6]|0[0-6])(?: ?h ?(?:\d\d)?|[:.]\d\d| heures?| o'?clock)? (?:at night|in the night|du mat\w*|de la nuit|la nuit|in the morning)")      # « 4 at night » se dit aussi « 4 in the morning »
JM = re.compile(rf"(?<![\w-])({JOUR}) (?:au |in the |dans la |en )?(matin|midi|noon|apres[- ]?midi|aprem|soir|nuit|morning|afternoon|evening|night)(?![\w-])")
_U = {"lundi": 0, "mardi": 1, "mercredi": 2, "jeudi": 3, "vendredi": 4, "samedi": 5, "dimanche": 6, "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4, "saturday": 5, "sunday": 6, "demain": 7, "tomorrow": 7, "hier": 8, "yesterday": 8}
def _jour(w): return _U.get(w[:-1] if w.endswith("s") else w, w)
def _classe(w): return next((c for r, c in DITS if r.fullmatch(w)), frozenset())
def _net(x): return cle(x).replace("’", "'").replace("\u00a0", " ").replace("\u202f", " ")
def lire(t, R=DITS): return [(m.start(), m.end(), c) for r, c in R for m in r.finditer(t)]
def _extrait(source, s, i, j):
    """« lundi soir », « ce soir » : le moment avec le jour qui le precede, comme la personne l'a ecrit."""
    m = _AVANT.search(s[max(0, i-30):i]); a = max(0, i-30)+m.start() if m else i; return source[a:j].strip() if len(source) == len(s) else s[a:j].strip()
def moments(source, texte):
    """[passages du message dont le moment a change]. Au moindre doute, rien."""
    s, t = _net(source), _net(texte); T = lire(t); X = lire(s)
    if not T or not X: return []
    dit = frozenset().union(*(c for *_, c in X), *(c for *_, c in lire(s, AUTRES)), (M, N) if _PETITE.search(s) else ()); reste = frozenset().union(*(c for *_, c in T)); L = []
    if any(not c & dit for *_, c in T): L = [(i, j) for i, j, c in sorted(X) if not c & reste and not _CHANGE.search(s[j:j+40])]      # un moment tout neuf dans le texte, et un des siens parti
    P = {}; [P.setdefault(_jour(m[1]), []).append((_classe(m[2]) or frozenset((A,)), m)) for m in JM.finditer(s)]
    Q = {}; [Q.setdefault(_jour(m[1]), []).append(_classe(m[2]) or frozenset((A,))) for m in JM.finditer(t)]
    for d, V in P.items():                                                                 # le meme jour, un autre moment, meme si ce moment est dit ailleurs pour autre chose
        if len(V) == 1 and d in Q and not any(V[0][0] & c for c in Q[d]) and not _CHANGE.search(s[V[0][1].start():V[0][1].end()+40]) and len(re.findall(rf"(?<![\w-]){V[0][1][1]}(?![\w-])", s)) == 1: L.append(V[0][1].span(2))
    return list(dict.fromkeys(_extrait(source, s, i, j) for i, j in L))[:2]
