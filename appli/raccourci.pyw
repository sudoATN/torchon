"""Le raccourci : prend le texte selectionne, le nettoie, le remet a sa place. Refaire le raccourci pendant l'ecriture arrete tout ; une fois le texte rendu, il en commence un autre."""
import commun as c, ctypes, os, sys, threading, time
DEPUIS = None
u, k = c.u, c.k; u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); TERMINAUX = {"ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "mintty", "PuTTY"}
# --- niveau administrateur : des poignees DLL a part, pour ne pas dependre de u/k que les essais remplacent
W = ctypes.wintypes; _u = ctypes.WinDLL("user32"); _k = ctypes.WinDLL("kernel32"); _a = ctypes.WinDLL("advapi32"); _s = ctypes.WinDLL("shell32")
for fn, rt, at in ((_u.GetWindowThreadProcessId, W.DWORD, [c.P, c.P]), (_k.OpenProcess, c.P, [W.DWORD, W.BOOL, W.DWORD]), (_k.CloseHandle, W.BOOL, [c.P]), (_a.OpenProcessToken, W.BOOL, [c.P, W.DWORD, c.P]), (_a.GetTokenInformation, W.BOOL, [c.P, ctypes.c_int, c.P, W.DWORD, c.P])): fn.restype = rt; fn.argtypes = at
def _haut(h):
    """Niveau d'un programme : vrai s'il tourne en administrateur. None si on ne peut pas savoir."""
    pid = W.DWORD(); _u.GetWindowThreadProcessId(h, ctypes.byref(pid))
    ph = _k.OpenProcess(0x1000, False, pid.value)                                         # QUERY_LIMITED_INFORMATION : 0x0400 est refuse justement quand le programme est en administrateur
    if not ph: return None
    try:
        jeton = c.P()
        if not _a.OpenProcessToken(ph, 8, ctypes.byref(jeton)): return None               # TOKEN_QUERY
        try:
            niv = W.DWORD(); lu = W.DWORD()
            if not _a.GetTokenInformation(jeton, 20, ctypes.byref(niv), 4, ctypes.byref(lu)): return None      # TokenElevation
            return bool(niv.value)
        finally: _k.CloseHandle(jeton)
    finally: _k.CloseHandle(ph)
def administrateur(h):
    """Vrai seulement si la fenetre visee est en administrateur et pas nous : Windows nous interdit alors d'y coller."""
    return _haut(h) is True and not _s.IsUserAnAdmin()
stop, prete, rendu = map(c.signal, ("arret", "prete", "rendu")); ici = u.GetForegroundWindow()      # prete : la phrase est ecrite, elle va a sa place ; rendu : il y est, ou il n'y avait rien a faire
if not c.seul("raccourci"):
    if c.allume(prete): k.WaitForSingleObject(rendu, 9000)                                # l'autre est en train de coller : deux ou trois secondes, un peu plus si le presse-papiers est tenu
    if not c.ceder(): k.SetEvent(stop); sys.exit()                                        # l'autre ecrit encore : refaire le raccourci l'arrete
    fin = time.time()+8
    while not c.seul("raccourci"):                                                        # il n'a plus que ses questions a chercher : il s'en va, et on prend le texte d'ici
        if time.time() > fin or not c.allume(rendu): sys.exit()
        time.sleep(.05)
[k.ResetEvent(x) for x in (stop, prete, rendu)]
from pastille import Pastille
def classe(h): b = ctypes.create_unicode_buffer(80); u.GetClassNameW(h, b, 80); return b.value
def ctrl(v):
    """Ctrl + une touche, quand la personne a relache les siennes."""
    t = time.time()
    while any(u.GetAsyncKeyState(x) & 0x8000 for x in (0x10, 0x11, 0x12, 0x5B, 0x5C, 0x54, 0x52, 0x50)):
        if time.time()-t > 2.5: return False
        time.sleep(.01)
    if u.GetForegroundWindow() != ici: return False
    for x, f in ((0x11, 0), (v, 0), (v, 2), (0x11, 2)): u.keybd_event(x, u.MapVirtualKeyW(x, 0), f, 0); time.sleep(.012)
    return True
E = {"attente": 2, "tard": False, "riche": False, "n": None, "copie": ""}; FILS = []; HTML = _u.RegisterClipboardFormatW("HTML Format")      # attente : secondes laissees a l'appli pour copier ; tard : elle ne l'a pas fait a temps ; riche : la selection porte une image ou un lien ; n, copie : le presse-papiers tel qu'on l'a laisse
def perdu(b, t):
    """Vrai si la selection (octets « HTML Format ») porte une image, ou un lien dont l'adresse n'est pas ecrite dans le texte t : coller du texte simple les ferait disparaitre. Les emojis en image et les adresses visibles ne comptent pas."""
    import re; from html import unescape; from urllib.parse import unquote
    i, j = b.find(b"<!--StartFragment"), b.rfind(b"<!--EndFragment")
    if i < 0: i, j = (int(m[1]) if (m := re.search(x+rb":(\d+)", b[:400])) else -1 for x in (b"StartFragment", b"EndFragment"))
    s = b[max(i, 0):j if j > i else None][:4_000_000].decode("utf8", "replace"); t = unquote(t).casefold()
    for nom, reste in re.findall(r"""<(img|a)\b((?:"[^"]*"|'[^']*'|[^'">]++)*+)""", s, re.I):
        A = {n.lower(): unescape(v.strip("\"'")).strip() for n, v in re.findall(r"""([\w:-]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'>]+))?""", reste)}
        if nom.lower() == "img":
            a = re.sub("[\ufe0f\u20e3\u200d\U0001f3fb-\U0001f3ff\U000e0020-\U000e007f]", "", A.get("alt", ""))
            if not (0 < len(a) <= 2 or 0 < len(a) <= 8 and all(0x2000 < ord(x) < 0x3000 or ord(x) > 0x1F000 for x in a) or any(n.startswith("data-") and n.endswith("emoji") for n in A)): return True
        elif m := re.match(r"(https?://(?:www\.)?|mailto:)(.*)", A.get("href", ""), re.I|re.S):
            a = m[2].split("?")[0] if m[1].lower() == "mailto:" else m[2]
            if unquote(a).casefold().rstrip("/") not in t: return True
    return False
def riche(t):
    """La question de perdu(), posee au presse-papiers. Une panne de lecture ne bloque rien : on colle comme d'habitude."""
    try:
        with c.Presse(8): h = u.GetClipboardData(HTML) if u.IsClipboardFormatAvailable(HTML) else None; b = c._octets(h) if h else None
        return bool(b) and perdu(b, t)
    except Exception: c.noter("mise en forme illisible"); return False
def retenir():
    """Le presse-papiers tel qu'on le laisse : son numero, et son texte."""
    E["n"] = u.GetClipboardSequenceNumber()
    try: E["copie"] = c.lire()
    except OSError: E["copie"] = None
def autre():
    """La personne a copie autre chose depuis retenir(). Le numero seul ne suffit pas : certains programmes reposent la meme copie sous leur nom. Sans texte : une image, des fichiers ; ou rien du tout, un gestionnaire de mots de passe a vide le presse-papiers, et il n'y a rien a proteger."""
    if E["n"] is None or u.GetClipboardSequenceNumber() == E["n"]: return False
    y = c.lire(); return y != E["copie"] if y else bool(u.CountClipboardFormats())
def veiller(t, x, rendre):
    """L'appli n'a pas copie a temps : si son brouillon t arrive maintenant, il remplacerait ce qu'on laisse (x : son texte, vide pour une image), le texte propre ou la copie de la personne. rendre() le repose. Pendant trois secondes."""
    n = None; fin = time.time()+3
    while time.time() < fin and not c.allume(stop):
        m = u.GetClipboardSequenceNumber()
        if m != n:
            try:
                y = c.lire().replace("\r\n", "\n")
                if y == t: rendre()
                if y != x: return                                                         # c'est repose, ou la personne a copie autre chose
                n = m
            except OSError: pass
        time.sleep(.05)
def selection():
    """Le texte selectionne, sans toucher a ce que la personne avait copie. Les retours a la ligne sont ramenes a \n, comme la page : sinon le meme texte apparaissait deux fois. Peut lever TropGros si la copie est trop lourde pour etre rendue."""
    avant = c.garder(); E["tard"] = False
    try:
        c.copier("", True); n = u.GetClipboardSequenceNumber()
        if not ctrl(0x43): return ""
        fin = time.time()+E["attente"]
        while time.time() < fin:
            if u.GetClipboardSequenceNumber() != n:
                time.sleep(.04)
                t = "" if c.sans_selection() else c.lire().replace("\r\n", "\n")          # rien n'etait selectionne : l'editeur a copie la ligne entiere, on ne colle pas au milieu
                if t and not fini: E["riche"] = riche(t)
                return t
            if fini and u.GetForegroundWindow() != ici: break                             # elle vient de changer de fenetre : ce qu'elle y copierait serait pris pour la reponse de l'appli
            time.sleep(.015)
        E["tard"] = True; return ""
    finally:
        try: c.remettre(avant)
        except OSError: c.noter("selection : presse-papiers non rendu")
        retenir()
def refuser(t, d): k.SetEvent(rendu); Pastille("Torchon").finir(t, d)                     # la personne corrige et recommence aussitot : ne pas la faire attendre la fin du message
fini = []; TROP_TOT = 1; VU = [float("inf")]                                              # VU : l'heure ou la pastille est apparue
def guet():
    """Attend le raccourci suivant. Avant le texte, il arrete tout ; apres, il prend la place."""
    while True:
        k.WaitForSingleObject(stop, 0xFFFFFFFF); m = getattr(sys.modules.get("cerveau"), "Moteur", None)
        if c.allume(rendu):
            if m and m.actif: m.arrete = True; m.actif.annuler(); time.sleep(6)           # l'IA rend sa memoire avant que le suivant choisisse la sienne
            os._exit(0)
        if fini: k.ResetEvent(stop)                                                       # en train de coller : trop tard pour arreter
        elif time.time()-VU[0] < TROP_TOT: k.ResetEvent(stop)                             # la pastille n'etait pas encore la, ou a peine : la personne croyait n'avoir rien lance, elle n'arrete rien
        elif m:
            m.arrete = True
            if m.actif: m.actif.annuler()
        time.sleep(.1)
def main():
    if "--essai" in sys.argv and str(ici) != sys.argv[-1]: c.noter("essai : mauvaise fenetre"); return
    threading.Thread(target=guet, daemon=True).start()
    if classe(ici) in TERMINAUX: refuser(c.T("Pas ici : Ctrl + C arrêterait ton programme", "Not here: Ctrl + C would stop your program"), 2.6); return
    if administrateur(ici): refuser(c.T("Pas ici : ce programme est en administrateur", "Not here: this program runs as administrator"), 2.8); return      # Windows interdit d'y envoyer des touches : ni copie ni collage
    global DEPUIS; DEPUIS = c.depart()                                                    # le compteur d'effacements au debut : si « Tout effacer » passe pendant le travail, rien n'est reecrit
    try: t = selection()
    except c.TropGros: refuser(c.T("Ta copie est trop lourde, Torchon n'y touche pas", "Your copy is too large, Torchon leaves it alone"), 2.8); return      # une tres grande image : on ne la detruit pas
    except OSError: refuser(c.T("Ça a coincé, réessaie", "Something went wrong, try again"), 2.4); return      # presse-papiers tenu par un autre programme
    if not t.strip(): refuser(c.T("Sélectionne d'abord un texte", "Select some text first"), 2); return
    if len(t) > 12000: refuser(c.T("Trop long : 12 000 signes au plus", "Too long: 12,000 characters at most"), 2.4); return
    p = Pastille(c.T("Torchon nettoie", "Torchon is cleaning")); VU[0] = time.time()       # avant l'import, qui prend deux ou trois secondes
    try: import cerveau
    except Exception: c.noter("raccourci : import"); k.SetEvent(rendu); p.finir(c.T("Ça a coincé, réessaie", "Something went wrong, try again"), 2.4); return
    cerveau.Moteur.lecture = lambda: p.changer(c.T("Première fois : l'IA lit ses consignes, quelques minutes", "First time: the AI is reading its instructions, a few minutes"))
    mis = []
    def pret(x):
        """La phrase est prete. On ne colle que si la personne est encore la, avec le meme texte selectionne."""
        fini.append(1); k.SetEvent(prete); y = x; g, d = t[:len(t)-len(t.lstrip())], t[len(t.rstrip()):]; x = g+x+d
        def garder(montre=False):
            """Garde des maintenant : le raccourci suivant peut couper les questions. montre : on envoie la personne dans les derniers textes, le nouveau doit y etre meme si ce message avait deja un resultat complet (ranger garde celui-ci a cote)."""
            if mis: return
            mis.append(1)
            try:
                r = c.provisoire(t, y, depuis=DEPUIS)
                if montre and not r["id"] and not any(e["texte"] == t and not e.get("ancien") and e["niveaux"][0]["texte"] == y for e in c.histoire()): c.ranger(t, r, DEPUIS)
            except Exception: c.noter("provisoire")
        def guetter(x, rendre): FILS.append(threading.Thread(target=veiller, args=(t, x, rendre), daemon=True)); FILS[0].start()
        try:
            pris = autre(); E["attente"] = 3                                              # l'IA occupe la memoire : l'appli peut etre plus lente qu'au debut
            if not E["riche"] and u.GetForegroundWindow() == ici and selection() == t:
                avant = c.garder(); colle = False
                try:
                    c.copier(x, True); n = u.GetClipboardSequenceNumber(); colle = ctrl(0x56)
                    if colle:                                                             # une appli lente lit le presse-papiers une ou deux secondes apres : remettre l'ancienne copie trop tot la lui ferait coller
                        time.sleep(.6); p.finir(*((c.T("C'est propre", "Clean"), 1.1) if not c.rappel(t) else (c.T("C'est propre : relis avant d'envoyer", "Clean: read it again before sending"), 2.6)), False); fin = time.time()+1.9
                        while time.time() < fin and u.GetClipboardSequenceNumber() == n: time.sleep(.05)
                        fin = time.time()
                        try:
                            with c.Presse(200): pass
                        except OSError: pass
                        if time.time()-fin > .1: time.sleep(.5)                           # un autre programme tenait le presse-papiers : l'appli n'a pas pu lire non plus, elle passe avant nous
                finally:
                    try: c.remettre(avant, colle and (lambda: c.a_nous(n, x)))
                    except OSError: c.noter("presse-papiers non rendu")
                if colle: return
                retenir()
            if pris or autre():                                                           # ce que la personne a copie pendant le travail n'est pas ecrase
                if E["tard"]: L = c.garder(); guetter(c.lire().replace("\r\n", "\n"), lambda: c.remettre(L))      # le brouillon tardif ne doit pas non plus remplacer sa copie
                garder(True); p.finir(c.T("C'est prêt : ouvre Torchon, Derniers textes", "Ready: open Torchon, Recent texts"), 3.4, False); return
            c.copier(x.strip())
            if E["tard"]: guetter(x.strip(), lambda: c.copier(x.strip()))
            if E["riche"]: p.finir(c.T("C'est prêt, mais ta sélection a une image ou un lien : colle toi-même", "Ready, but your selection has an image or a link: paste it yourself"), 4, False)
            else: p.finir(c.T("C'est prêt : colle avec Ctrl + V", "Ready: paste with Ctrl + V")+(c.T(", puis relis", ", then read it again") if c.rappel(t) else ""), 2.6, False)
        except OSError: c.noter("raccourci : presse-papiers"); p.finir(c.T("Ça a coincé, réessaie", "Something went wrong, try again"), 2.4, False)      # presse-papiers bloque : le texte propre reste dans les derniers textes
        finally:
            garder(); k.SetEvent(rendu)
    def dire(m, d): k.SetEvent(rendu); p.finir(m, d)
    def garde(r): (r["doutes"] or r.get("mots")) and c.provisoire(t, r["niveaux"][0]["texte"], r["doutes"], r.get("notes"), depuis=DEPUIS, mots=bool(r.get("mots")))      # le raccourci suivant peut couper les questions : les notes certaines sont deja rangees avec le texte
    try: c.ranger(t, cerveau.tout(t, pret, garde=garde), DEPUIS); k.SetEvent(rendu); p.join(6)
    except cerveau.Annule:
        if not fini: k.ResetEvent(stop); dire(c.T("Arrêté", "Stopped"), 1)
    except cerveau.Occupe: dire(c.T("Torchon finit un autre texte : réessaie dans une minute", "Torchon is finishing another text: try again in a minute"), 2.8)
    except Exception:
        c.noter("raccourci")
        if fini: p.join(6)                                                                # le texte est deja a sa place : ne pas annoncer une panne
        else: dire(c.T("Ça a coincé, réessaie", "Something went wrong, try again"), 2.4)
try: main()
except Exception: c.noter("raccourci")
[f.join(3.5) for f in FILS]                                                               # la veille du presse-papiers finit avant nous
for _ in range(5):                                                                        # le disque a refuse le resultat : quelques essais avant de quitter la memoire
    if not c.VIVE: break
    time.sleep(1); c._changer(lambda L: L, DEPUIS)
os._exit(0)
