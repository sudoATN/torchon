"""Torchon, ce que partagent la fenetre, la veille et le raccourci : presse-papiers, historique, verrous. Aucun texte ne sort du PC."""
import ctypes, json, os, re, sys, time, traceback
from ctypes import wintypes as W
from pathlib import Path
A = Path(__file__).resolve().parent; D = A/"donnees"; D.mkdir(exist_ok=True); sys.path[:0] = [str(A/"lib"), str(A.parent/"cerveau")]
u = ctypes.WinDLL("user32", use_last_error=True); k = ctypes.WinDLL("kernel32", use_last_error=True); P = ctypes.c_void_p
for f, r, a in ((u.GetClipboardData, P, [W.UINT]), (u.SetClipboardData, P, [W.UINT, P]), (u.OpenClipboard, W.BOOL, [P]), (k.GlobalAlloc, P, [W.UINT, ctypes.c_size_t]), (k.GlobalLock, P, [P]), (k.GlobalUnlock, W.BOOL, [P]), (k.GlobalSize, ctypes.c_size_t, [P]), (k.GlobalFree, P, [P]),
                (k.CreateMutexW, P, [P, W.BOOL, W.LPCWSTR]), (k.CreateEventW, P, [P, W.BOOL, W.BOOL, W.LPCWSTR]), (k.WaitForSingleObject, W.DWORD, [P, W.DWORD]), (k.SetEvent, W.BOOL, [P]), (k.ResetEvent, W.BOOL, [P]), (k.CloseHandle, W.BOOL, [P]), (k.ReleaseMutex, W.BOOL, [P]), (u.FindWindowExW, P, [P, P, W.LPCWSTR, W.LPCWSTR]), (u.GetForegroundWindow, P, []), (u.FindWindowW, P, [W.LPCWSTR, W.LPCWSTR]), (u.GetClassNameW, ctypes.c_int, [P, W.LPWSTR, ctypes.c_int])):
    f.restype = r; f.argtypes = a
def francais():
    """La langue de la fenetre : le choix fait dans le menu de l'icone, sinon celle de Windows."""
    try: x = (D/"langue.txt").read_text().strip()
    except (OSError, UnicodeDecodeError): x = ""
    return x == "fr" if x in ("fr", "en") else k.GetUserDefaultUILanguage() & 0x3ff == 0x0c
def T(fr, en): return fr if francais() else en
TEINTES = ("sombre", "gemme", "glace")
def lire_teinte():
    """L'apparence de la derniere fois : (0 sombre, 1 emeraude ou 2 glace, emeraude floue, glace givree). Un reglage absent, abime ou inconnu rend le sombre."""
    try: t = (D/"teinte.txt").read_text(encoding="utf8").split()
    except (OSError, ValueError): t = []
    n = "gemme" if t[:1] == ["claire"] else t[0] if t else ""      # « claire » : le nom de l'emeraude dans les premieres versions
    return TEINTES.index(n) if n in TEINTES else 0, "brillante" not in t, "givree" in t
def garder_teinte(n, floue=True, givree=False):
    n = int(n) if n in (0, 1, 2) else 0
    try: (D/"teinte.txt").write_text(TEINTES[n]+("" if floue else " brillante")+(" givree" if givree else ""), encoding="utf8")
    except OSError: pass
def images_glace():
    """La photo et sa profondeur, donnees a la page seulement quand la glace est choisie. Rien si un fichier manque : la fenetre reste sombre."""
    import base64
    try: return [base64.b64encode(f.read_bytes()).decode() for f in (A/"glace_photo.webp", A/"glace_profondeur.webp")]
    except OSError: noter("images de la glace"); return None
def noter(quoi=""):
    """Les pannes vont dans un petit journal, sans jamais y mettre le texte de la personne."""
    panne = traceback.format_exc() if sys.exc_info()[0] else ""
    try:
        f = D/"journal.txt"; vieux = f.read_text(encoding="utf8", errors="replace")[-20000:] if f.exists() else ""
        f.write_text(vieux+time.strftime("%d/%m %H:%M:%S ")+quoi+"\n"+panne, encoding="utf8", errors="replace")
    except OSError: pass                                                                  # disque plein : un journal muet ne doit rien casser d'autre
NOM = "Local\\Torchon."                                                                 # le debut du nom de tous nos verrous ; les essais en prennent un autre
def seul(nom):
    """Vrai si aucun autre Torchon de ce nom ne tourne. Le verrou disparait tout seul avec le programme."""
    h = k.CreateMutexW(None, False, NOM+nom); deja = ctypes.get_last_error() == 183
    if deja: k.CloseHandle(h)
    return not deja
def signal(nom): return k.CreateEventW(None, True, False, NOM+nom)
def allume(h): return k.WaitForSingleObject(h, 0) == 0
def ceder():
    """Le raccourci a deja rendu son texte et ne prepare plus que ses questions : on lui demande la place. Faux s'il ecrit encore, ou s'il n'y en a pas."""
    r, a = signal("rendu"), signal("arret")
    try: return allume(r) and bool(k.SetEvent(a))
    finally: k.CloseHandle(r); k.CloseHandle(a)
def visible(x, y, w, h, r):
    """Ou poser une fenetre pour qu'on puisse la saisir : la ou elle est si son haut depasse assez dans l'ecran r (gauche, haut, droite, bas), sinon en bas au milieu, comme a l'ouverture."""
    if r[0]+120-w <= x <= r[2]-120 and r[1]-40 <= y <= r[3]-120: return x, y
    return (r[0]+r[2]-w)//2, max(r[1], r[3]-h)
def fenetre(nom, classe):
    """La fenetre qui porte ce nom, et du bon genre : un dossier nomme « Torchon » ouvert dans l'explorateur n'est pas Torchon."""
    h = None; b = ctypes.create_unicode_buffer(256)
    while h := u.FindWindowExW(None, h, None, nom):
        u.GetClassNameW(h, b, 256)
        if b.value.startswith(classe): return h
class Verrou:
    """Un seul programme a la fois lit puis reecrit l'historique : la fenetre et le raccourci ne s'effacent plus l'un l'autre."""
    def __enter__(s): s.h = k.CreateMutexW(None, False, NOM+"historique"); s.pris = k.WaitForSingleObject(s.h, 5000) in (0, 0x80); return s
    def __exit__(s, *a):
        if s.pris: k.ReleaseMutex(s.h)
        k.CloseHandle(s.h)

# --- presse-papiers
UNI = 13; GDI = {2, 3, 9, 14, 0x80, 0x82, 0x83, 0x8E}; u.RegisterClipboardFormatW.argtypes = [W.LPCWSTR]; DISCRET = [u.RegisterClipboardFormatW(x) for x in ("ExcludeClipboardContentFromMonitorProcessing",)]
PNG, LIGNE, CHROMIUM = map(u.RegisterClipboardFormatW, ("PNG", "VisualStudioEditorOperationsLineCutCopyClipboardTag", "Chromium Web Custom MIME Data Format"))
class TropGros(OSError):
    """Ce que la personne a copie est trop gros pour etre garde puis rendu : on n'y touche pas."""
class Presse:
    def __init__(s, essais=40): s.n = essais
    def __enter__(s):
        for _ in range(s.n):
            if u.OpenClipboard(None): return s
            time.sleep(.025)
        raise OSError("presse-papiers occupe")
    def __exit__(s, *a): u.CloseClipboard()
def _octets(h):
    p = k.GlobalLock(h)
    if not p: return None
    try: return ctypes.string_at(p, k.GlobalSize(h))
    finally: k.GlobalUnlock(h)
def _poser(f, b):
    h = k.GlobalAlloc(2, max(1, len(b)))
    if not h: return False                                                                # plus de memoire
    p = k.GlobalLock(h); ctypes.memmove(p, b, len(b)); k.GlobalUnlock(h)
    if u.SetClipboardData(f, h): return True
    k.GlobalFree(h); return False
def garder():
    """Tout ce que contient le presse-papiers (texte, image, fichiers), pour le remettre ensuite."""
    L = []; f = 0; gros = set()
    with Presse():
        while f := u.EnumClipboardFormats(f):
            if f in GDI or 0x300 <= f <= 0x3FF: continue
            h = u.GetClipboardData(f)
            if h and k.GlobalSize(h) >= 80_000_000: gros.add(f); continue
            b = _octets(h) if h else None
            if b is not None: L.append((f, b))
    if gros and not (gros <= {8, 17} and any(f == PNG for f, _ in L)): raise TropGros("copie trop grosse")      # la meme image, plus legere, suffit
    return L
def a_nous(n, t):
    """Le presse-papiers porte encore notre texte t, pose au numero n. Certains programmes le reposent a l'identique sous leur nom : il est toujours a nous."""
    if u.GetClipboardSequenceNumber() == n: return True
    h = u.GetClipboardData(UNI) if u.IsClipboardFormatAvailable(UNI) else None; b = _octets(h) if h else b""
    return (b or b"").decode("utf-16-le", "replace").split("\0")[0] == _brut(t).decode("utf-16-le", "replace")[:-1]
def remettre(L, si=None):
    """si : la condition, verifiee presse-papiers en main. Ce que la personne a copie entre-temps n'est jamais ecrase."""
    with Presse(200):                                                                     # cinq secondes : abandonner ici perdrait ce que la personne avait copie
        if si and not si(): return
        u.EmptyClipboard()
        for f, b in L: _poser(f, b)
def lire():
    with Presse():
        h = u.GetClipboardData(UNI) if u.IsClipboardFormatAvailable(UNI) else None; b = _octets(h) if h else None
    return b.decode("utf-16-le", "replace").split("\0")[0] if b else ""
def sans_selection():
    """Rien n'etait selectionne : l'editeur a copie la ligne du curseur, et il le dit lui-meme. Une marque pour Visual Studio et Notepad++, un mot dans le format de Chromium pour VS Code."""
    with Presse():
        if u.IsClipboardFormatAvailable(LIGNE): return True
        h = u.GetClipboardData(CHROMIUM) if u.IsClipboardFormatAvailable(CHROMIUM) else None; b = _octets(h) if h else None
    return '"isFromEmptySelection":true'.encode("utf-16-le") in (b or b"")
def _brut(t): return (t.replace("\r\n", "\n").replace("\n", "\r\n")+"\0").encode("utf-16-le", "replace")
def copier(t, discret=False):
    """discret : le texte n'entre pas dans l'historique Windows (Win+V), il ne fait que passer."""
    with Presse():
        u.EmptyClipboard()
        if not _poser(UNI, _brut(t)): raise OSError("rien de copie")                      # sinon la page dirait « Copie » a tort
        if discret: [_poser(f, b"\0\0\0\0") for f in DISCRET]

# --- historique : les 10 derniers, sur ce PC seulement
H = D/"historique.json"; ABIME = D/"historique.abime.json"; EFFACE = D/"efface.txt"; GARDES = 10; ATTENTE = 3
def _efface_num():
    """Combien de fois « Tout effacer » a ete fait. Lu sous le Verrou : un travail commence avant le dernier effacement ne se range plus."""
    try: return int(EFFACE.read_text(encoding="utf8"))
    except (OSError, ValueError): return 0
def depart():
    """Le compteur d'effacements a l'instant ou un travail commence. A redonner a ranger/provisoire/repondre : si « Tout effacer » passe entre-temps, rien n'est reecrit."""
    with Verrou(): return _efface_num()
def _dix(L):
    """Dix textes finis, et a cote trois en attente au plus : commencer a taper un message ne doit jamais en effacer un fini."""
    n = [GARDES, ATTENTE]; R = []
    for e in L:
        i = bool(e.get("attente")); n[i] -= 1
        if n[i] >= 0: R.append(e)
    return R
VIVE = []                                                                                 # ce que le disque a refuse (plein, fichier occupe) : garde en memoire, reecrit des que possible
def _lu():
    """Le fichier, ou None s'il existe mais qu'un autre programme le tient : le croire vide effacerait tout a la prochaine ecriture."""
    for _ in range(20):
        try: L = json.loads(H.read_text(encoding="utf8")); break
        except FileNotFoundError: return []
        except ValueError:                                                                # abime par une coupure ou retouche a la main : mis de cote, pas ecrase en silence
            try:
                if H.exists(): H.replace(ABIME); noter("historique illisible mis de cote")
            except OSError: pass
            return []
        except OSError: time.sleep(.05)
    else: return None
    return [e for e in L if isinstance(e, dict) and {"id", "quand", "texte", "langue", "niveaux", "reponses"} <= e.keys()] if isinstance(L, list) else []
def _meler(L): I = {e["id"] for e in VIVE}|{e["texte"] for e in VIVE}; return _dix(VIVE+[e for e in L if e["id"] not in I and e["texte"] not in I])
def histoire(): return _meler(_lu() or [])
def _ecrire(f, x):
    """A cote d'abord, puis a la place d'un coup : meme si le PC s'eteint au milieu, l'ancien fichier reste entier."""
    t = f.with_suffix(f".{os.getpid()}.tmp")
    try:
        with open(t, "w", encoding="utf8", errors="replace") as g: g.write(json.dumps(x, ensure_ascii=False)); g.flush(); os.fsync(g.fileno())
        for i in range(20):
            try: os.replace(t, f); return
            except PermissionError:                                                       # un antivirus ou l'autre Torchon le lit a cet instant
                if i == 19: raise
                time.sleep(.05)
    except OSError:
        try: t.unlink(missing_ok=True)
        except OSError: pass
        raise
def _changer(f, depuis=None):
    """Lit, change et reecrit l'historique d'un seul tenant. Une panne de disque ne fait jamais perdre le resultat.
    depuis : le compteur d'effacements au debut du travail. S'il a change, « Tout effacer » est passe : on n'ecrit rien, et ce qui attendait en memoire part aussi."""
    global VIVE
    with Verrou():
        if depuis is not None and _efface_num() != depuis: VIVE = []; return
        B = _lu(); L = f(_meler(B or []))
        if L is None: return
        try:
            if B is None: raise OSError("historique occupe")
            _ecrire(H, L); VIVE = []
        except OSError: VIVE = L; noter("historique")
_NUM = [0]
def ranger(texte, d, depuis=None, vu=0):
    _NUM[0] = max(time.time_ns()//1000000, _NUM[0]+1)                                      # l'horloge de Windows avance par pas de 15 ms : deux resultats de suite recevaient le meme numero, et l'un cachait l'autre
    e = {"id": _NUM[0], "quand": int(time.time()), "texte": texte, "langue": d["langue"], "niveaux": d["niveaux"], "doutes": d.get("doutes", []), "notes": d.get("notes", d.get("doutes", [])), "reponses": {}, "legere": bool(d.get("legere")), "mots": bool(d.get("mots"))}
    def f(L):                                                                             # « refaire » et « plus court » ne detruisent plus la version d'avant : une seule par message, celle qui etait ouverte (vu : son numero), sinon la derniere qui differe
        v = next((x for x in sorted(L, key=lambda x: x["id"] != vu) if x["texte"] == texte and not x.get("attente") and x["niveaux"] and not x["niveaux"][-1].get("brouillon") and x["niveaux"][0].get("texte") not in (None, d["niveaux"][0]["texte"])), None)
        return _dix([e]+([{**v, "ancien": True}] if v else [])+[x for x in L if x["texte"] != texte])
    _changer(f, depuis); return e
def provisoire(texte, t, doutes=(), notes=None, depuis=None, mots=False):
    """Le texte est pret mais l'IA cherche encore ses questions : il est deja garde, au cas ou la fenetre se ferme ou l'IA tombe. Le resultat complet prendra sa place.
    Un resultat complet plus ancien du meme message, avec ou sans questions, n'est jamais remplace par ce brouillon. doutes : les notes certaines, connues un instant apres le texte ; sans elles, un brouillon rouvert semblait sur. notes : toutes, meme celles qui ne tiennent pas a l'ecran."""
    from analyse import cle, langue                                                       # la langue seule : l'analyse complete d'un long message prendrait plus d'une minute
    d = {"langue": langue(re.findall(r"[a-z']+", cle(texte))), "niveaux": [{"texte": t, "ecrit": t, "carte": [], "questions": [], "amorces": [], "exemples": [], "brouillon": True} for _ in range(3)], "doutes": list(doutes), "notes": list(notes or doutes), "mots": bool(mots)}
    if not any(x["texte"] == texte and not (x["niveaux"] or [{}])[-1].get("brouillon") for x in histoire()): return ranger(texte, d, depuis)
    return {"id": 0, "quand": int(time.time()), "texte": texte, "reponses": {}, **d}
def garder_texte(t, i=0, depuis=None, dicte=False):
    """Un texte tape ou dicte, pas encore transforme : il attend parmi les derniers textes, au cas ou la fenetre se ferme. i : son numero s'il y est deja, il suit alors ce qui est tape.
    Rend son numero, 0 s'il n'y a rien a garder (vide, ou deja transforme). Trois au plus : ils ne chassent pas les textes finis."""
    n = [0]
    def f(L):
        R = [e for e in L if not (e.get("attente") and (e["id"] == i or e["texte"] == t))]
        if t.strip() and not any(e["texte"] == t for e in R):
            n[0] = i or time.time_ns()//1000000
            R = _dix([{"id": n[0], "quand": int(time.time()), "texte": t, "langue": "fr", "attente": True, "dicte": bool(dicte), "doutes": [], "reponses": {}, "niveaux": [{"texte": t, "ecrit": t, "carte": [], "questions": [], "amorces": [], "exemples": [], "brouillon": True} for _ in range(3)]}]+R)
        return R if [(e["id"], e["texte"]) for e in R] != [(e["id"], e["texte"]) for e in L] else None      # rien de neuf : on n'use pas le disque
    _changer(f, depuis); return n[0]
def reprendre(e, vieux, tout=False, depuis=None):
    """Le meme message transforme une nouvelle fois : les reponses deja donnees restent, pour les questions encore posees (toutes, si c'est « refaire » ou « plus court »)."""
    Q = {q for n in e["niveaux"] for q in n["questions"]}; r = {q: x for q, x in ((vieux or {}).get("reponses") or {}).items() if tout or q in Q}
    return r and repondre(e["id"], r, depuis) or e
def avant(e):
    """Ce que « refaire » et « plus court » reprennent du resultat precedent."""
    if not e or "amorces" not in e["niveaux"][2]: return None
    n = e["niveaux"][2]; return {"ecrit": e["niveaux"][0]["ecrit"], "doutes": list(e.get("notes") or e.get("doutes") or []), "questions": [(q, p, x) for q, p, x in zip(n["questions"], n["amorces"], n.get("exemples") or [""]*len(n["questions"])) if p or not q.startswith(("Autre chose", "Anything else"))]}
def repondre(i, r, depuis=None):
    vu = []
    def f(L):
        for e in L:
            if e["id"] == i:
                e["reponses"] = {str(q)[:400]: str(x)[:8000] for q, x in r.items() if str(x).strip()}; b = {q: x for q, x in (e.pop("tapees", 0) or {}).items() if q not in r}
                if b: e["tapees"] = b
                vu.append(e); return L
    for _ in range(4):                                                                    # un autre programme tient le fichier : on insiste, au lieu d'annoncer a tort que le texte a ete efface
        occupe = _lu() is None; _changer(f, depuis)
        if vu or not occupe: break
    return vu[0] if vu else None
def brouillonner(i, r):
    """Des reponses tapees mais pas encore ajoutees au prompt : elles attendent avec leur texte, au cas ou la fenetre se ferme. Seules celles qui different des reponses deja donnees sont gardees."""
    def f(L):
        for e in L:
            if e["id"] == i:
                b = {str(q)[:400]: str(x)[:8000] for q, x in r.items() if str(x).strip() != str(e["reponses"].get(q, "")).strip()}
                if b == e.get("tapees", {}): return None                                  # rien de neuf : on n'use pas le disque
                e["tapees"] = b; return L
    _changer(f)
def _traces(): return [f for f in (H, ABIME, D/"appris.json", *H.parent.glob(H.stem+".*.tmp"), *D.glob("appris.*.tmp")) if f.exists()]
def reste():
    """Vrai s'il y a quelque chose a effacer sur le disque, meme quand la liste est vide : des noms appris, un vieil historique abime."""
    return bool(histoire() or any(f != H for f in _traces()))
def effacer():
    global VIVE
    with Verrou():
        VIVE = []
        try: EFFACE.write_text(str(_efface_num()+1), encoding="utf8")                     # lu au debut de chaque travail : rien de ce qui a commence avant ne revient
        except OSError: noter("compteur d'effacements")
        for f in _traces():
            for i in range(40):
                try: f.unlink(missing_ok=True); break
                except PermissionError:                                                   # un antivirus le lit a cet instant : effacer doit vraiment effacer
                    if i == 39: raise
                    time.sleep(.05)
    getattr(sys.modules.get("cerveau"), "SUJETS", {}).clear()                                # les sujets retenus le temps d'une seance partent aussi
def apprendre(texte, dicte=False):
    """Les noms a toi (un projet, une ville, un prenom) que tu ecris souvent : la dictee les reconnaitra. Reste sur ce PC, efface avec l'historique.
    Un texte dicte n'apprend rien, sinon une erreur d'oreille deviendrait une habitude."""
    if dicte: return
    import sqlite3; from analyse import DICO, cle
    f = D/"appris.json"
    try: A = json.loads(f.read_text(encoding="utf8"))
    except (OSError, ValueError): A = {}
    M = {m for m in re.findall(r"(?<![\w@/.#])[A-ZÀ-Ý][a-zà-ÿ]{3,15}(?![\w@/])", re.sub(r"https?://\S+", " ", texte))}
    for d in ("fr", "en"):
        p = DICO/(d+".db")
        if not p.exists() or not M: continue
        b = sqlite3.connect(p.as_uri()+"?mode=ro", uri=True)
        try: M = {m for m in M if not b.execute("select 1 from m where cle=? limit 1", (cle(m),)).fetchone()}
        finally: b.close()
    if not M: return
    for m in M: A[m] = A.pop(m, 0)+1                                                      # le plus recent a la fin ; les plus vieux partent
    _ecrire(f, dict(list(A.items())[-120:]))
def rappel(texte):
    """« sante », « secret » ou rien : le sujet d'un message ou une ligne permanente s'affiche, meme quand tout est vert."""
    try: from prudence import genre; return genre(texte)
    except Exception: noter("prudence"); return ""
def rendu(e):
    """L'entree telle que la fenetre la montre : les reponses deja dans les consignes."""
    from maitre import remplir; from savoir import completer                                    # completer : les textes gardes d'avant le 26/12
    def texte(n):
        if "amorces" in n: return remplir(n, e["reponses"])
        return completer(n["texte"], n["questions"], [e["reponses"].get(q, "") for q in n["questions"]], e["langue"]) if n["questions"] else n["texte"]
    return {"id": e["id"], "quand": e["quand"], "texte": e["texte"], "reponses": e["reponses"], "dicte": bool(e.get("dicte")), "notes": dict(e.get("tapees") or {}), "doutes": e.get("doutes", []), "attente": bool(e.get("attente")), "legere": bool(e.get("legere")), "mots": bool(e.get("mots")), "ancien": bool(e.get("ancien")), "rappel": "" if e.get("attente") else rappel(e["texte"]), "niveaux": [{"texte": texte(n), "questions": n["questions"], "exemples": n.get("exemples", [])} for n in e["niveaux"]]}
