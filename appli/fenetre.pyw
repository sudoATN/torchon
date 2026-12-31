"""La fenetre de Torchon. Elle quitte la memoire des qu'on la ferme."""
import commun as c, ctypes, json, os, subprocess, sys, threading, time
from ctypes import wintypes as W
c.francais = lambda v=c.francais(): v                                             # la langue choisie dans le menu de l'icone attend la prochaine ouverture : jamais deux langues dans la meme fenetre
u = c.u; u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)); NOM = "Torchon"; T0 = time.time()
u.SetWindowPos.argtypes = [c.P, c.P]+[ctypes.c_int]*4+[W.UINT]; u.GetWindowRect.argtypes = [c.P, ctypes.POINTER(W.RECT)]; u.GetDpiForWindow.argtypes = [c.P]; u.SetForegroundWindow.argtypes = [c.P]; u.ShowWindow.argtypes = [c.P, ctypes.c_int]; u.IsIconic.argtypes = [c.P]
u.SendMessageW.argtypes = [c.P, W.UINT, ctypes.c_size_t, ctypes.c_ssize_t]; u.LoadImageW.restype = c.P; u.LoadImageW.argtypes = [c.P, W.LPCWSTR, W.UINT, ctypes.c_int, ctypes.c_int, W.UINT]; u.MonitorFromWindow.restype = c.P; u.MonitorFromWindow.argtypes = [c.P, W.DWORD]
class MI(ctypes.Structure): _fields_ = [("n", W.DWORD), ("ecran", W.RECT), ("libre", W.RECT), ("f", W.DWORD)]
subprocess.Popen([sys.executable, str(c.A/"veille.pyw")], creationflags=0x08000000)       # le raccourci clavier, lance avant toute sortie : il ne fait rien s'il tourne deja (fenetre-13)
if not c.seul("fenetre"):                                                         # deja ouvert : on le ramene devant
    h = c.fenetre(NOM, "WindowsForms10"); u.IsWindowVisible.argtypes = [c.P]
    if h and u.IsWindowVisible(h):
        u.ShowWindow(h, 9); r = W.RECT(); m = MI(); m.n = ctypes.sizeof(MI); u.GetWindowRect(h, ctypes.byref(r)); u.GetMonitorInfoW(c.P(u.MonitorFromWindow(h, 2)), ctypes.byref(m)); e = m.libre
        x, y = c.visible(r.left, r.top, r.right-r.left, r.bottom-r.top, (e.left, e.top, e.right, e.bottom))
        if (x, y) != (r.left, r.top): u.SetWindowPos(h, None, x, y, 0, 0, 0x15)            # un ecran a ete debranche : la fenetre etait restee dehors
        u.SetForegroundWindow(h)
    sys.exit()
import webview
def poignee(): return fen.native.Handle.ToInt64()
def cadre(h): r = W.RECT(); u.GetWindowRect(h, ctypes.byref(r)); return r.left, r.top, r.right-r.left, r.bottom-r.top
def suivre(f):
    """Bouge ou etire la fenetre tant que le bouton de la souris est tenu."""
    h = poignee(); x, y, w, l = cadre(h); d = W.POINT(); u.GetCursorPos(ctypes.byref(d)); vu = None; bouton = 2 if u.GetSystemMetrics(23) else 1
    while u.GetAsyncKeyState(bouton) & 0x8000:
        p = W.POINT(); u.GetCursorPos(ctypes.byref(p)); n = (p.x-d.x, p.y-d.y)
        if n != vu and vu is not None or n != (0, 0): u.SetWindowPos(h, None, *f(x, y, w, l, *n), 0x4014)
        vu = n; time.sleep(.008)
def ordre(x):
    if oreille and oreille.poll() is None:
        try: oreille.stdin.write(x+"\n"); oreille.stdin.flush()
        except OSError: pass
def tiedir():
    """Relit le moteur d'ecoute une fois, pour que Windows le garde a portee dans sa memoire libre. Rien n'est reserve."""
    try:
        for f in (c.A.parent/"modeles"/"oreille"/"rapide").glob("*.bin"):
            with open(f, "rb", buffering=0) as g:
                while g.read(1 << 22): pass
    except OSError: pass
def teinter():
    """L'ordre donne a la page pour retrouver la couleur de la derniere fois."""
    k, floue, givree = c.lire_teinte(); return f"rhabiller({k},{json.dumps(floue)},{json.dumps(givree)});"

class Api:
    """Ce que la page a le droit de demander. Rien d'autre."""
    _tour = 0; _cle = threading.Lock()                                                    # _tour : le numero du travail en cours, 0 sinon
    def transformer(s, texte, maniere="", dicte=False, i=0):
        s._tour = n = time.time_ns()
        try: return s._transformer(str(texte).encode("utf-16", "surrogatepass").decode("utf-16", "replace"), maniere, dicte, i)      # un emoji coupe en deux ne s'ecrit pas sur le disque
        finally:
            if s._tour == n:
                s._tour = 0; m = sys.modules.get("cerveau")
                if m: m.Moteur.lecture = None
    def _transformer(s, texte, maniere, dicte, i):
        import cerveau; cerveau.Moteur.arrete = False; depuis = c.depart()                # « Tout effacer » pendant ce travail : le resultat ne revient pas                                     # un arret arrive juste apres la fin du travail precedent ne coupe pas celui-ci ; un arret demande maintenant est repete, lui
        if oreille and oreille.poll() is None:                                            # l'oreille rend sa memoire avant que l'IA s'allume
            ordre("stop")
            try: oreille.wait(4)
            except subprocess.TimeoutExpired: oreille.kill()
        def couler(t):                                                                    # le texte arrive a l'ecran pendant que l'IA l'ecrit
            try: fen.evaluate_js(f"couler({json.dumps(t)})")
            except Exception: pass
        def lire(*_):                                                                     # l'IA lit ses consignes pour la premiere fois : la page le dit au lieu de promettre « moins d'une minute »
            try: fen.evaluate_js("lecture()")
            except Exception: pass
        cerveau.Moteur.lecture = lire
        if maniere == "":
            try: c.apprendre(str(texte), bool(dicte))
            except Exception: c.noter("apprendre")
        fini = []
        def pret(t):
            couler(t)
            try: fen.evaluate_js("chercher()")
            except Exception: pass
            try: fini[:] = [] if maniere else [c.provisoire(texte, t, depuis=depuis)]
            except Exception: c.noter("provisoire")
        def garde(r):                                                                     # les notes certaines rejoignent le brouillon : si l'IA tombe ou si la fenetre se ferme, le texte n'est pas rendu sans elles
            m = bool(r.get("mots")); g = c.rappel(texte)
            if not r["doutes"] and not m and not g: return
            try: fen.evaluate_js(f"prevenir({json.dumps(r['doutes'])},{json.dumps(m)}{','+json.dumps(g) if g else ''})")   # « Copier » est deja allume : la personne les voit avant de copier, aussi pour « refaire » et « plus court »
            except Exception: pass
            if fini: fini[:] = [c.provisoire(texte, r["niveaux"][0]["texte"], r["doutes"], r.get("notes"), depuis=depuis, mots=m)]
        maniere = maniere if maniere in ("refaire", "court") else ""; vieux = next((e for e in c.histoire() if e["id"] == i), None) if maniere else None; vu = vieux["id"] if vieux else 0
        meme = vieux or next((e for e in c.histoire() if e["texte"] == texte and e["reponses"] and not e.get("ancien")), None); place = getattr(cerveau, "libre", lambda: 9999)()
        def tout():
            """Le raccourci a rendu son texte mais cherche encore des questions : il cede la place, en quelques instants."""
            fin = 0
            while True:
                try: return cerveau.tout(texte, pret=pret, flux=couler, maniere=maniere, avant=c.avant(vieux), garde=garde)
                except cerveau.Occupe:
                    if not fin and not c.ceder() or fin and time.time() > fin: raise
                    fin = fin or time.time()+6; time.sleep(.1)
        try: return c.rendu(c.reprendre(c.ranger(texte, tout(), depuis, vu), meme, bool(vieux), depuis=depuis))
        except cerveau.Annule as x:
            r = getattr(x, "resultat", None)                                              # le texte etait deja fini quand la personne a arrete
            if not r: return {"erreur": ""}
            if fini and not fini[0]["id"]: return c.rendu(fini[0])                        # un ancien resultat complet de ce message existe : il reste dans l'historique
            e = c.ranger(str(texte), r, depuis, vu); return c.rendu(vieux and vieux["reponses"] and c.repondre(e["id"], vieux["reponses"], depuis) or e)
        except cerveau.Occupe: return {"erreur": c.T("Torchon travaille déjà ailleurs", "Torchon is already working elsewhere")}
        except Exception as x:
            if isinstance(x, ValueError) and len(texte) > cerveau.LONGUEUR: c.noter("texte refuse"); return {"erreur": c.T("Ce texte est trop long pour moi", "This text is too long for me")}
            c.noter("transformer")
            if fini: return c.rendu(fini[0])                                              # l'IA est tombee apres avoir fini le texte : on le garde, sans questions
            plein = isinstance(x, (RuntimeError, TimeoutError, OSError)) and place < min(getattr(cerveau, "BESOIN", {}).values(), default=0)      # la memoire n'est accusee que si c'est le moteur qui a lache
            return {"erreur": c.T("L'IA n'a pas démarré. Réessaie.", "The AI did not start. Try again."), "plein": plein}
    def ecouter(s):
        """Allume l'oreille. Ce qu'elle entend arrive au fil de l'eau dans la page, et sa memoire est rendue avant de dire « fin »."""
        global oreille
        if s.preparer(): ordre("go")
    def preparer(s):
        """Des que la souris arrive sur le micro, l'oreille se tient prete, micro ferme. Sans clic, elle s'eteint toute seule."""
        with s._cle: return s._preparer()                                                 # la souris arrive et clique aussitot : une seule oreille, pas deux
    def _preparer(s):
        global oreille
        if oreille and oreille.poll() is None: return True
        p = oreille = subprocess.Popen([sys.executable, "-X", "utf8", str(c.A/"oreille.py"), "--attendre", *ESSAI], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf8", creationflags=0x08000000)
        def suivre_voix():
            fin = {"fin": "moteur"}
            for l in p.stdout:
                try: d = json.loads(l)
                except ValueError: continue
                if "fin" in d: fin = d
                elif p is oreille: fen.evaluate_js(f"oreille({json.dumps(d)})")
            e = p.stderr.read(); p.wait()
            if fin["fin"] == "moteur": c.noter("oreille "+e[-600:])
            if p is oreille: fen.evaluate_js(f"oreille({json.dumps(fin)})")                 # une oreille abandonnee ne parle plus a la place de la suivante
        threading.Thread(target=suivre_voix, daemon=True).start(); return True
    def taire(s, patience=45):
        """L'oreille finit d'ecrire, puis s'arrete. Si elle reste coincee, la page ne doit pas attendre pour toujours : on l'abandonne, le texte deja ecrit reste."""
        global oreille
        ordre("stop"); p = oreille
        if not p or p.poll() is not None: return
        try: p.wait(patience)
        except subprocess.TimeoutExpired:
            if p is not oreille: return
            oreille = None; c.noter("oreille coincee"); p.kill(); fen.evaluate_js('oreille({"fin":"moteur"})')
    def garder(s, t, i=0, dicte=False): return c.garder_texte(str(t).encode("utf-16", "surrogatepass").decode("utf-16", "replace"), int(i or 0), dicte=bool(dicte))
    def annuler(s):
        """L'IA met quelques secondes a s'allumer : l'ordre est repete jusqu'a ce que ce travail-la s'arrete, sans toucher au suivant."""
        t = s._tour
        def guetter():
            import cerveau
            while t and s._tour == t:
                cerveau.Moteur.arrete = True; m = cerveau.Moteur.actif
                if m: m.annuler()
                time.sleep(.1)
        threading.Thread(target=guetter, daemon=True).start()
    def copier(s, t):
        try: c.copier(str(t)); return True
        except OSError: return False
    def teinte(s, k, floue=True, givree=False):
        """Version sombre (0), emeraude (1, brillante ou floue) ou glace (2, claire ou givree), retenue pour la prochaine ouverture."""
        c.garder_teinte(k, floue, givree)
    def glace(s): return c.images_glace()
    def histoire(s):
        L = []
        for e in c.histoire():
            try: L.append(c.rendu(e))
            except Exception: c.noter("entree illisible")                                 # une seule entree abimee ne cache pas les neuf autres
        return L
    def repondre(s, i, r): e = c.repondre(i, r); return c.rendu(e) if e else None
    def brouillonner(s, i, r): c.brouillonner(i, r)
    def reste(s): return c.reste()
    def effacer(s): c.effacer()
    def deplacer(s): suivre(lambda x, y, w, l, a, b: (x+a, y+b, w, l))
    def etirer(s, cote):
        z = u.GetDpiForWindow(poignee())/96; mini, maxw, maxh = int(392*z), int(912*z), int(872*z)
        def f(x, y, w, l, a, b):
            W2 = min(maxw, max(mini, w+(a if "e" in cote else -a if "o" in cote else 0))); H2 = min(maxh, max(mini, l+(b if "s" in cote else -b if "n" in cote else 0)))
            return x+w-W2 if "o" in cote else x, y+l-H2 if "n" in cote else y, W2, H2
        if cote in ("n", "s", "e", "o", "ne", "no", "se", "so"): suivre(f)
    def fermer(s):
        try:
            m = "cerveau" in sys.modules and getattr(sys.modules["cerveau"], "Moteur", None)     # pas charge : rien a arreter, on ferme sans attendre
            if oreille and oreille.poll() is None: oreille.kill()                         # d'abord le micro : une IA qui refuse de s'arreter ne le laisse pas ouvert
            if m and m.actif: m.actif.annuler()
        finally: fen.destroy()
oreille = None; ESSAI = []
fen = webview.create_window(NOM, html=(c.A/"page.html").read_text(encoding="utf8").replace('<html lang="fr">', c.T('<html lang="fr">', '<html lang="en">'), 1), js_api=Api(), width=492, height=512, frameless=True, on_top=True, transparent=True, easy_drag=False, hidden=True, text_select=True)
class FL(ctypes.Structure): _fields_ = [("f", W.DWORD), ("oui", W.BOOL), ("zone", c.P), ("t", W.BOOL)]
def sans_cadre(h):
    """Autour de Torchon, rien : Windows lit le noir du fond comme du vide, et l'ombre se pose sur ce qu'il y a derriere."""
    from System import Action; from System.Drawing import Color
    def f(): fen.native.BackColor = Color.Black
    fen.native.Invoke(Action(f)); d = ctypes.WinDLL("dwmapi"); g = ctypes.WinDLL("gdi32"); g.CreateRectRgn.restype = c.P; d.DwmSetWindowAttribute.argtypes = [c.P, W.DWORD, c.P, W.DWORD]; d.DwmEnableBlurBehindWindow.argtypes = [c.P, c.P]
    for a, v in ((38, 1), (33, 1), (34, 0xFFFFFFFE)): x = W.DWORD(v); d.DwmSetWindowAttribute(h, a, ctypes.byref(x), 4)       # ni matiere Windows, ni coins, ni filet
    r = g.CreateRectRgn(0, 0, -1, -1); d.DwmEnableBlurBehindWindow(h, ctypes.byref(FL(3, True, r, False)))
def veiller():
    """La page meurt parfois (memoire pleine, veille du PC). Sans elle il reste une fenetre vide, toujours devant, sans bouton pour la fermer : mieux vaut quitter, tout ce qui est fini est deja garde."""
    def morte(_, a):
        if str(a.ProcessFailedKind) in ("BrowserProcessExited", "RenderProcessExited", "0", "1"): c.noter("page morte"); c.VIVE and c._changer(lambda L: L); os._exit(1)
    def f(): fen.native.webview.CoreWebView2.ProcessFailed += morte
    try: from System import Action; fen.native.Invoke(Action(f))
    except Exception: c.noter("veiller")
def pret():
    try:
        fen.events.loaded.wait(40); h = poignee(); z = u.GetDpiForWindow(h)/96; m = MI(); m.n = ctypes.sizeof(MI); u.GetMonitorInfoW(c.P(u.MonitorFromWindow(h, 1)), ctypes.byref(m)); r = m.libre; w, l = int(492*z), min(int(512*z), r.bottom-r.top)
        for t, n in ((1, 32), (0, 16)): u.SendMessageW(h, 0x80, t, u.LoadImageW(None, str(c.A/"torchon.ico"), 1, int(n*z), int(n*z), 0x10) or 0)
        sans_cadre(h); veiller()
        u.SetWindowPos(h, None, (r.left+r.right-w)//2, r.bottom-l+int(10*z), w, l, 0x14); fen.show(); u.SetWindowPos(h, None, (r.left+r.right-w)//2, r.bottom-l+int(10*z), w, l, 0x14); u.SetForegroundWindow(h); fen.evaluate_js(teinter()+"ouvrir()"); threading.Thread(target=tiedir, daemon=True).start(); c.noter(f"ouverte en {time.time()-T0:.1f} s")
    except Exception: c.noter("ouverture"); fen.destroy()
try: webview.start(pret, gui="edgechromium")
except Exception: c.noter("fenetre")
if c.VIVE: c._changer(lambda L: L)                                                        # ce que le disque avait refuse : une derniere chance avant de quitter la memoire
os._exit(0)
