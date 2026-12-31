"""A ranger a cote de couverture.py (cerveau) pour s en servir. Fabrique une fois pour toutes les petits fichiers lus par couverture.py, a partir des gros dictionnaires. Jamais pendant un message.
python couverture_construire.py fr   (puis en) : travaille 40 secondes, garde sa place, et dit s'il faut relancer. A refaire quand couverture_mots.txt change : ajouter « neuf ».
  couverture.db        f = forme -> formes de base (pour les mots de la table), s = mot -> synonymes (definitions d'un seul mot)
  couverture.xx.bloom  « ce mot existe-t-il ? », sans ouvrir les 450 Mo du dictionnaire (1 % d'erreur, dans le sens « il existe »)"""
import re, sqlite3, sys, time
import couverture as C, doutes as D
from analyse import DICO
l = sys.argv[1]; t0 = time.time(); T = C.table().de; F, S = {}, {}
MORT = re.compile(r"personne du|participe|pluriel|feminin|masculin|plural|\bpast\b|tense|participle|conjugaison|indicatif|subjonctif|prenom|surname|commune|village|obsolete|variante?|spelling|abbrev|abrev")
NET = re.compile(r"^[a-z][a-z'-]{1,22}$")
c = sqlite3.connect(C._ICI/"couverture.db")
c.executescript("create table if not exists f(l text, mot text, v text, primary key(mot,l)) without rowid; create table if not exists s(l text, mot text, v text, primary key(mot,l)) without rowid; create table if not exists place(l text primary key, n int);")
p = C._ICI/f"couverture.{l}.bloom"
if "neuf" in sys.argv: [c.execute(f"delete from {n} where l=?", (l,)) for n in ("f", "s", "place")]; p.unlink(missing_ok=True)
n = (c.execute("select n from place where l=?", (l,)).fetchone() or (0,))[0]; B = bytearray(p.read_bytes()) if n and p.exists() else bytearray(C._TAILLE//8)
b = sqlite3.connect(f"file:{DICO/(l+'.db')}?mode=ro", uri=True); fini = True
for rang, cle_, mot, nature, lemme, sens in b.execute("select rowid,cle,mot,nature,lemme,substr(sens,1,260) from m where rowid>? order by rowid", (n,)):
    if not rang % 2000 and time.time()-t0 > 40: fini = False; break
    n = rang
    if not NET.match(cle_): continue
    a, d = C._empreinte(cle_)
    for i in range(5): q = (a+i*d) % C._TAILLE; B[q >> 3] |= 1 << (q & 7)
    if lemme:
        x = C.cle(lemme)
        if x in T and x != cle_: F.setdefault(cle_, set()).add(x)
        continue
    if mot[:1].isupper() or nature not in ("noun", "verb", "adj", "adv") or len(cle_) < 3: continue
    R = S.setdefault(cle_, [])
    for g in re.sub(r"\([^)]*\)?", " ", C.cle(sens or "")).split(" ; "):
        if len(R) > 7 or len(g) > 70 or len(g.split()) > 8 or MORT.search(g): continue
        for h in re.split(r"[,.:;]|\b(?:ou|or|et|and)\b", g):
            if len(h.split()) <= 3 and len(P := [w for w in re.findall(r"[a-z]{4,}", h) if w not in C.VIDES and w not in D.CREUX]) == 1 and P[0] != cle_ and P[0] not in R: R.append(P[0])
b.close()
for nom, X in (("f", F), ("s", S)):
    for k, v in X.items():
        if v and (o := c.execute(f"select v from {nom} where l=? and mot=?", (l, k)).fetchone()): v = list(dict.fromkeys(o[0].split()+list(v)))
        if v: c.execute(f"insert or replace into {nom} values(?,?,?)", (l, k, " ".join(v)))
c.execute("insert or replace into place values(?,?)", (l, n)); c.commit(); c.close(); p.write_bytes(B)
print(l, "fini" if fini else "A RELANCER", "place", n, round(time.time()-t0, 1), "s ; remplissage", round(sum(x.bit_count() for x in B)/C._TAILLE, 2))
