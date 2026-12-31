"""La lettre « œ », et les controles qui comptent les lettres."""
import re, functools
_LIG = re.compile("[œŒæÆ]"); _DELIE = str.maketrans({"œ": "oe", "Œ": "OE", "æ": "ae", "Æ": "AE"})
def lie(f):
    """« œufs » compte une lettre de moins que « oeufs » : tout controle qui repere des places dans le texte se taisait des qu'un œ y passait, donc pour les œufs d'une allergie. Le controle travaille sans ligature, et les mots de la personne reviennent comme elle les a ecrits."""
    @functools.wraps(f)
    def g(*a, **k):
        L = [x for x in (*a, *k.values()) if isinstance(x, str) and _LIG.search(x)]+[y for x in a if isinstance(x, (list, tuple)) for y in x if isinstance(y, str) and _LIG.search(y)]
        if not L: return f(*a, **k)
        D = {}
        for x in L:
            for m in re.findall(r"[^\W\d_]+", x):
                if _LIG.search(m): y = m.translate(_DELIE); D[y] = m; D.setdefault(y.lower(), m.lower()); D.setdefault(y[:1].upper()+y[1:].lower(), m[:1].upper()+m[1:].lower())
        delie = lambda x: x.translate(_DELIE) if isinstance(x, str) else type(x)(map(delie, x)) if type(x) in (list, tuple) else x
        E = {delie(x): x for x in L}; rend = lambda x: E.get(x) or re.sub(r"[^\W\d_]+", lambda m: D.get(m[0], m[0]), x) if isinstance(x, str) else type(x)(map(rend, x)) if type(x) in (list, tuple) else x
        return rend(f(*[x if isinstance(x, list) and not any(isinstance(y, str) and _LIG.search(y) for y in x) else delie(x) for x in a], **{c: delie(x) for c, x in k.items()}))
    return g
