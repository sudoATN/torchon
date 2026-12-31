"""Sens oppose sans negation : « sauf X » / « y compris X », et un mot remplace par son contraire devant le meme mot."""
import re, functools, unicodedata
SAUF = r"sauf|hormis|except(?: for)?|excepte|excluding|a l'exception d[eu]s?|a part|apart from"
AVEC = r"y compris|(?<!la )(?<!le )(?<!les )(?<!du )(?<!au )(?<!aux )(?<!une )(?<!un )(?<!de )(?<!en )(?<!des )meme(?! temps| chose)|including|even(?! if| though)"; SEUL = r"uniquement|seulement|only"
NEG = re.compile(r"\b(?:pas|plus aucun|jamais|rien|personne|aucune?|sans|ni|ne|n'|not?|never|nothing|nobody|none|without|cannot|(?:do|ca|wo|does|did|is|are|was|were|has|have|had|should|would|could|must|need|ai)nt|interdi\w*|evite\w*|avoid\w*|refus\w*|trop|too|stop|arrete\w*|au lieu|instead|rather|plutot|(?:un|in)able)\b|n't\b|\bn'")
# (un sens, son contraire) : toujours suivis du meme mot dans les deux textes
PAIRES = [tuple(re.compile(r"\b(?:%s)(?![\w-])" % c) for c in p) for p in (
    (r"(?<!en )plus de|more than|over", r"(?<!au )(?<!du )moins de|less than|fewer than|under"),
    (r"au moins|at least|minimum(?: de| of)?", r"au plus(?! tard| vite| tot)|au maximum|at most|max(?:imum)?(?: de| of)?"),
    (r"(?<!au )(?<!du )moins de|less than|fewer than", r"au moins|at least"),
    (r"(?<!-)top", r"(?<!-)bottom"), (r"en haut", r"en bas"))]
VIDE = set("le la les l un une des du de d ce cet cette ces mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs the a an of my your his her its our their this that these those pour for to sur on in en dans au aux avec with et and qui que who which si s il ils elle elles if it is are was were est sont ceux celles celui celle ones all tous toutes tout every j je i you tu we on nous vous".split())
MOT, PHRASE = re.compile(r"[a-z0-9]+"), re.compile(r"[.!?;:\n](?!\d)")
PORTE = frozenset("plus more over moin less fewe unde avan apre befo afte augm incr rais redu dimi bais decr lowe acce refu decl reje gard cons keep supp enle dele remo ouve open ferm clos mont desc recu repo top bott haut bas max mini maxi leas most sauf horm exce excl part apar comp meme incl even uniq seul only".split())
@functools.lru_cache(64)
def net(t):
    return re.sub("[\u0300-\u036f]+", "", unicodedata.normalize("NFD", t[:6000].lower().replace("’", "'").replace("œ", "oe")))
def suite(t, fin, n):  # Les n premiers mots pleins apres la position fin, dans la meme phrase.
    r = []
    for m in MOT.finditer(PHRASE.split(t[fin:fin + 90], maxsplit=1)[0]):
        if m[0] not in VIDE: r.append(m[0][:5].rstrip("sx") or m[0])
    return r[:n]
def debut(t, d):  # Les trois mots pleins juste avant la position d, dans la meme phrase.
    return [w[:4].rstrip("sx") or w for w in MOT.findall(re.split(r"[.!?;\n]", t[max(0, d - 90):d])[-1]) if w not in VIDE][-3:]
def nie(t, q, genre):
    """Une negation autour : dans la phrase, ou entre virgules pour deux mots contraires."""
    c = r"[.!?;\n,]" if genre == 2 else r"[.!?;\n]"
    return NEG.search(re.split(c, t[max(0, q.start() - 90):q.start()])[-1] + " | " + re.split(c, t[q.end():q.end() + 60], maxsplit=1)[0])
def oppose(a, b, m, t, genre):
    """Position de a dans le message si le texte dit b entre les memes mots, sans a ni negation autour."""
    x = list(a.finditer(m))[:4]
    if not x or a.search(t) or b.search(m): return None
    y = [(q, suite(t, q.end(), 2), debut(t, q.start())) for q in list(b.finditer(t))[:4]]
    for q in x:
        s, k = suite(m, q.end(), 2), debut(m, q.start())
        for r, u, v in y:
            if not s or not u or s[0] != u[0] or (genre == 2 and len(s) == len(u) == 2 and s[1] != u[1]): continue
            if k and not set(k) & set(v) or genre == 1 and not (k and v and k[-1] == v[-1] and set(k) <= set(v)): continue
            if r[0] in ("y compris", "including") or not nie(m, q, genre) and not nie(t, r, genre): return q
    return None
S, A, U = (re.compile(r"\b(?:%s)\b" % c) for c in (SAUF, AVEC, SEUL))
def ajouter(message, texte):
    m = net(message or "")
    if PORTE.isdisjoint([w[:4] for w in MOT.findall(m)]): return []
    t = net(texte or "")
    q = next((r for a, b, g in ((S, A, 0), (S, U, 1), (A, S, 0), (U, S, 1)) for r in [oppose(a, b, m, t, g)] if r), None)
    if not q and not S.search(m) and not S.search(t):
        q = next((r for p in PAIRES for a, b in ([p] if p[0].search(m) else [p[::-1]]) for r in [oppose(a, b, m, t, 2)] if r), None)
    e = PHRASE.split(m[q.start():q.start() + 45], maxsplit=1)[0].split(",")[0] if q else ""
    if not e: return []
    n, brut = len(e) if len(e) < 45 else e.rfind(" "), unicodedata.normalize("NFC", message)
    e = (brut[q.start():q.start() + n] if len(brut) == len(m) else e[:n]).strip()
    return [e] if len(e) >= 4 else []
