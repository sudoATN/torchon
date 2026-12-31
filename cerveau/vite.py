"""La vitesse, sans changer un seul resultat. Il suffit d'un « import vite » tout en haut d'analyse.py et de parler.py : le reste du code ne le sait pas.
1. Les motifs (expressions regulieres) deja prepares ne sont plus oublies : Python n'en garde que 512, Torchon en utilise plus de 5 000.
2. Au premier message, ils sont relus tout prets dans motifs.dat au lieu d'etre prepares un par un (plus d'une seconde). installer.py fabrique ce fichier ; sans lui, ou s'il est vieux, tout marche pareil en plus lent.
3. Le dictionnaire est ouvert une seule fois, et une question deja posee n'est pas reposee au disque (il etait rouvert quarante fois par message).
Rien du message n'est ecrit sur le disque. TORCHON_LENT=1 coupe tout, pour comparer. TORCHON_PREUVE=1 refait chaque calcul retenu et note dans ECARTS toute difference : a passer apres chaque changement du code."""
import marshal, os, re, sqlite3, sys, threading, zlib, _sre
from array import array; from functools import lru_cache, wraps; from pathlib import Path
DAT = Path(__file__).with_name("motifs.dat"); SIGNE = (2, sys.version_info[:3], _sre.MAGIC, _sre.CODESIZE); LENT = bool(os.environ.get("TORCHON_LENT")); PREUVE = bool(os.environ.get("TORCHON_PREUVE")); ECARTS = []; MOTIFS = {}; NEUFS = None      # NEUFS : un dictionnaire pendant la construction seulement

# ---------- 1 et 2 : les motifs ----------
def _fabriquer(motif, drapeaux):
    """Ce que fait re._compiler.compile, en gardant le resultat sous une forme qui s'ecrit sur le disque."""
    P = RC._parser.parse(motif, drapeaux); code = RC._code(P, drapeaux); noms = P.state.groupdict; qui = [None]*P.state.groups
    for k, i in noms.items(): qui[i] = k
    try: b = _besoin(P) if not (drapeaux | P.state.flags) & re.I else None
    except Exception: b = None
    return drapeaux | P.state.flags, array("I", code).tobytes(), P.state.groups-1, dict(noms), tuple(qui), b
def _besoin(P):
    """Des bouts de texte dont l'un au moins est forcement dans tout ce que le motif trouve (« (?:c'est|ca) la dalle » -> « la dalle »). Aucun n'est la : inutile de chercher. None : on ne sait pas."""
    from re import _constants as K; B = []; mot = ""
    def pose():
        nonlocal mot
        if mot: B.append((mot,)); mot = ""
    for op, v in P:
        if op is K.LITERAL: mot += chr(v); continue
        if op is K.AT or op in (K.ASSERT, K.ASSERT_NOT): continue                      # ne prend aucune lettre : le mot continue
        pose(); x = None
        if op is K.SUBPATTERN: x = None if v[1] & re.I or v[2] & re.I else _besoin(v[3])
        elif op is K.ATOMIC_GROUP: x = _besoin(v)
        elif op is K.BRANCH: L = [_besoin(y) for y in v[1]]; x = None if any(y is None for y in L) else tuple(dict.fromkeys(z for y in L for z in y))
        elif op in (K.MAX_REPEAT, K.MIN_REPEAT, K.POSSESSIVE_REPEAT) and v[0] > 0: x = _besoin(v[2])
        if x and len(x) <= 12: B.append(x)
    pose(); return max(B, key=lambda x: (min(map(len, x)), -len(x))) if B else None
class Motif:
    """Un motif d'une longue liste, prepare seulement le jour ou il peut servir. Se lit comme un motif ordinaire."""
    __slots__ = ("m", "d", "b", "r")
    def __init__(s, m, d, b): s.m, s.d, s.b, s.r = m, d, b, None
    def _vrai(s): s.r = r = s.r or re.compile(s.m, s.d); return r
    def _peut(s, t):
        for x in s.b:
            if x in t: return True
        return False
    def finditer(s, t, *a): return (s.r or s._vrai()).finditer(t, *a) if s._peut(t) else iter(())
    def search(s, t, *a): return (s.r or s._vrai()).search(t, *a) if s._peut(t) else None
    def __getattr__(s, n): return getattr(s._vrai(), n)
def motif(m, d=0):
    """Comme re.compile, pour les longues listes. Un motif absent de motifs.dat est prepare tout de suite, comme avant."""
    x = MOTIFS.get((m, int(d))); return Motif(m, d, x[5]) if x and x[5] else re.compile(m, d)
def _preparer(motif, drapeaux=0):
    """Remplace re._compiler.compile. Un motif inconnu du fichier passe par le chemin normal de Python."""
    if type(motif) is not str: return _normal(motif, drapeaux)
    x = MOTIFS.pop((motif, int(drapeaux)), None)                                       # sert une fois : ensuite, c'est Python qui le garde
    if x is None:
        if NEUFS is None or drapeaux & re.DEBUG: return _normal(motif, drapeaux)
        x = NEUFS[motif, int(drapeaux)] = _fabriquer(motif, int(drapeaux))
    code = array("I"); code.frombytes(x[1]); return _sre.compile(motif, x[0], code.tolist(), x[2], x[3], x[4])
def ecrire(d): o = marshal.dumps((SIGNE, d)); p = DAT.with_suffix(".tmp"); p.write_bytes(zlib.crc32(o).to_bytes(4, "little")+o); os.replace(p, DAT)      # d'un seul coup : jamais un fichier a moitie ecrit
def _lire():
    """Le fichier porte sa somme de controle : un seul signe abime (coupure, disque) et il est ignore en entier. Python croit un motif sur parole ; un motif abime pouvait fermer Torchon d'un coup."""
    try:
        o = memoryview(DAT.read_bytes())
        if zlib.crc32(o[4:]) != int.from_bytes(o[:4], "little"): return {}
        s, d = marshal.loads(o[4:]); return d if s == SIGNE else {}
    except Exception: return {}                                                       # absent, coupe ou d'un autre Python : on prepare comme avant

# ---------- 3 : le dictionnaire ----------
class Reponse:
    """Les lignes d'une question, comme les rend sqlite3."""
    __slots__ = ("L", "i")
    def __init__(s, L): s.L, s.i = L, 0
    def fetchone(s):
        if s.i >= len(s.L): return None
        s.i += 1; return s.L[s.i-1]
    def fetchall(s): L = list(s.L[s.i:]) if s.i else list(s.L); s.i = len(s.L); return L
    def fetchmany(s, n=1): L = list(s.L[s.i:s.i+n]); s.i += len(L); return L
    def __iter__(s): return s
    def __next__(s):
        if s.i >= len(s.L): raise StopIteration
        s.i += 1; return s.L[s.i-1]
class Dico:
    """Un dictionnaire en lecture seule, ouvert une fois pour toutes, avec les reponses deja lues."""
    def __init__(s, chemin): s.f = chemin; s.v = threading.Lock(); s.b = _connect(chemin+"&immutable=1", uri=True, check_same_thread=False); s.lu = lru_cache(20000)(s._lire)      # immutable : personne n'ecrit dedans, inutile de poser un verrou a chaque mot
    def _lire(s, q, z):
        with s.v: L = s.b.execute(q, z).fetchmany(401)
        return tuple(L) if len(L) < 401 else None                                         # une question qui rend tout le dictionnaire n'est pas gardee en memoire
class Prise:
    """Ce que recoit celui qui ouvre le dictionnaire. « execute » et « close » passent par le Dico partage ; tout le reste (cursor, row_factory, with...) ouvre une vraie connexion a lui, comme sans vite.py."""
    __slots__ = ("d", "p")
    def __init__(s, d): object.__setattr__(s, "d", d); object.__setattr__(s, "p", None)
    def _seul(s):
        if s.p is None: object.__setattr__(s, "p", _connect(s.d.f, uri=True, check_same_thread=False))
        return s.p
    def execute(s, q, z=()):
        if s.p is None and type(z) in (tuple, list):
            if q.startswith("pragma mmap"): return Reponse(())
            if (L := s.d.lu(q, tuple(z))) is not None: return Reponse(L)
        return s._seul().execute(q, z)
    def close(s):
        if s.p is not None: s.p.close(); object.__setattr__(s, "p", None)
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def __getattr__(s, n): return getattr(s._seul(), n)
    def __setattr__(s, n, v): setattr(s._seul(), n, v)
_OUVERTS = {}; _VERROU = threading.Lock()
def _ouvrir(f, *a, **k):
    if not (type(f) is str and f.startswith("file:") and f.endswith("?mode=ro") and re.search(r"[\\/]dictionnaire[\\/](?:fr|en)\.db\?", f) and k.get("uri")): return _connect(f, *a, **k)
    f = f.replace("\\", "/")
    with _VERROU:
        if f not in _OUVERTS: _OUVERTS[f] = Dico(f)
        return Prise(_OUVERTS[f])

if not LENT and not hasattr(re, "_torchon"):
    re._torchon = True; _connect = sqlite3.connect; sqlite3.connect = _ouvrir
    try:
        import re._compiler as RC
        _normal = RC.compile; re._MAXCACHE = 12000; re._MAXCACHE2 = 4096
        if sys.version_info[:2] == (3, 12): MOTIFS = _lire(); RC.compile = _preparer      # l'interieur de « re » change d'une version a l'autre : ailleurs, seulement le grand cache
    except Exception: pass

# ---------- les textes deja lus ----------
def jumeaux(L):
    """Une copie de chaque objet d'une liste : l'original garde en memoire ne peut pas etre modifie par celui qui s'en sert."""
    R = []
    for x in L:
        y = object.__new__(type(x)); R.append(y)
        for n in x.__slots__: setattr(y, n, getattr(x, n))
    return R
def _pareil(a, b):
    if type(a) is not type(b): return False
    if type(a) in (list, tuple): return len(a) == len(b) and all(map(_pareil, a, b))
    return all(getattr(a, n) == getattr(b, n) for n in a.__slots__) if hasattr(a, "__slots__") and type(a).__module__ != "builtins" else a == b
def retenir(n=64, cle=None, trace=None, copie=None):
    """Garde les n derniers resultats d'une fonction qui ne depend que de ses arguments (et de cle(), un reglage global). Une liste, un dictionnaire ou un ensemble rendu est recopie : le modifier ne salit pas la memoire. copie : la facon de recopier, quand la liste contient des objets modifiables.
    trace() : une liste que la fonction allonge au passage ; ce qu'elle y avait ajoute y est remis. Une liste donnee en argument est lue comme une suite fixe."""
    def deco(f):
        if LENT: return f
        @lru_cache(n)
        def g(c, a, k):
            T = trace() if trace else None
            if T is None: return f(*a, **dict(k)), ()
            i = len(T); r = f(*a, **dict(k)); z = tuple(T[i:]); del T[i:]; return r, z
        @wraps(f)
        def h(*a, **k):
            if list in map(type, a): a = tuple(tuple(x) if type(x) is list else x for x in a)
            c = cle() if cle else None; q = tuple(k.items()) if k else (); r, z = g(c, a, q)
            if PREUVE and not (_pareil((v := g.__wrapped__(c, a, q))[0], r) and _pareil(v[1], z)): ECARTS.append((f.__module__+"."+f.__name__, a))
            if z: trace().extend(z)
            return copie(r) if copie and r else r.copy() if type(r) in (list, dict, set) else r
        h.cache_clear = g.cache_clear; return h
    return deco
def garder(n=1024): return retenir(n) if PREUVE else (lambda f: f) if LENT else lru_cache(n)      # la version la plus rapide, pour ce qui rend un texte, un nombre ou une suite fixe
