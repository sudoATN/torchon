"""La garantie generale (30/12) : le code ne perd rien de ce que la personne a dit. avant() : ce que l'IA lit ; apres() : chaque retouche du texte de l'IA. Dans le doute, le code se tait."""
import re, difflib
from revision import cle
MARQUE = re.compile(r"\b(?:non|nan|nn|no|nope|nah|wait|attends?|en fait|enfin|finalement|pardon|sorry|desolee?|plutot|actually|scratch|oups|oops|je (?:veux|voulais) dire|i mean|i meant|rather|make (?:it|that)|oublie|laisse tomber|forget|never ?mind|instead|correction|inverse|inversee?|swap|the other way|erreur|mistake|remplace|au lieu|pas|not|ou|or|drop|skip|annule|cancel|trompe|backwards|mixed)\b")
_JUR = re.compile(r"(?:putain|merde|bordel|fuck\w*|shit\w*|damn|ligne|virgule|point|comma|line|heu+|euh+|genre|voila|comment|please|really|basically|literally|vraiment|franchement|wesh|bruh|chat|abonnes?|merci|thanks?)$")
_MOT = re.compile(r"\d+(?:[.,:h]\d+)*|[a-z]+(?:'[a-z]+)?")
def _mots(t): return _MOT.findall(cle(t).replace("’", "'"))
def _jour(w): return bool(re.fullmatch(r"(?:lun|mar|mercre|jeu|vendre|same)di|dimanche|(?:mon|tues|wednes|thurs|fri|satur|sun)day|janvier|fevrier|avril|juillet|aout|septembre|octobre|novembre|decembre|january|february|april|june|july|august|september|october|november|december", w))
def perdus(avant, apres):
    """Les nombres, les jours et les mots pleins effaces sans rien a leur place. Un mot remplace par un autre (« bouffe » -> « nourriture ») n'est pas une perte."""
    a, b = _mots(avant), _mots(apres); la = set(b); R = []
    if a == b: return R
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, False).get_opcodes():
        if op == "equal" or op == "insert": continue
        for w in a[i:j]:
            if w in la or _JUR.match(w): continue
            if w[0].isdigit() or _jour(w): R.append(w)
            elif op == "delete" and len(w) > 4 and not difflib.get_close_matches(w, b[max(0, k-3):l+3], 1, .6): R.append(w)
    return R
def avant(message, lu):
    """Le message que l'IA va lire. S'il a perdu quelque chose sans qu'aucun mot du message n'annonce une correction, elle lit les mots de la personne."""
    try: return message if not MARQUE.search(cle(message)) and perdus(message, lu) else lu
    except Exception: return message
_NEG = re.compile(r"\b(?:pas|jamais|rien|aucune?|sans|ni|not|no|never|without|nothing|cannot|dont|cant|wont)\b|n't\b")
_FORT = re.compile(r"\b(?:euh+|heu+|uh+|um+|hmm+|non|nan|nn|nope|nah|no(?=,| (?:wait|make|actually|it|the|a|not)\b)|wait|attend[sz]?|en fait|enfin|finalement|pardon|sorry|desolee?|plutot|actually|scratch|oups|oops|(?:veux|voulais) dire|i mean(?:t)?|rather|instead|oublie[sz]?|laisse[sz]? tomber|forget|never ?mind|scrap)\b")
_LETTRES = {m: str(n) for n, M in enumerate("zero|deux two|trois three|quatre four|cinq five|six|sept seven|huit eight|neuf nine|dix ten|onze eleven|douze twelve".split("|")) for m in M.split()}; _LETTRES = {m: str(int(n)+(int(n) > 0)) for m, n in _LETTRES.items()}
def _nombres(t):
    t = re.sub(r"\b("+"|".join(_LETTRES)+r")\b", lambda m: _LETTRES[m[1]], cle(t))
    from echange import lire; from nombres import en_chiffres
    t = re.sub(r"(\d) ?h ?(\d\d)\b", r"\1h\2", en_chiffres(t)); t = re.sub(r"(\d)(px|kg|km|cm|mm|ml|cl|go|mo|gb|mb|min|sec|mn|g|l|m|k|e|€|%)(?![\w'])", r"\1 \2", t)      # « 12px » et « 12 px »
    return sorted(v for g, v, *_ in lire(t) if g in "njm")
def apres(x, y, message):
    """Une retouche a-t-elle le droit de passer ? Elle garde les nombres, les jours et les refus du texte, et tous les mots que la personne a ecrits."""
    if x == y: return True
    try:
        a, b = cle(x).replace("’", "'"), cle(y).replace("’", "'")
        if a == b: return True
        if len(_FORT.findall(b)) < len(_FORT.findall(a)): return True                     # « mardi, attends non, jeudi » : la personne s'est reprise, la retouche garde le dernier mot
        if _nombres(x) != _nombres(y) or len(_NEG.findall(b)) < len(_NEG.findall(a)): return False
        W, Z, M = set(_mots(a)), _mots(b), set(_mots(message)); z = set(Z)
        P = [w for w in W-z if len(w) > 4 and not w[0].isdigit() and w in M and not _JUR.match(w) and not difflib.get_close_matches(w, Z, 1, .7)]
        if not P: return True
        from analyse import finales; F = [(set(_mots(cle(v))), set(_mots(cle(n)))) for v, n in finales(message)]      # « du tresorier, ah non du secretaire » : le mot abandonne peut partir quand le mot choisi arrive a sa place
        return all(any(w in v and n & (z-W) for v, n in F) for w in P)
    except Exception: return False
