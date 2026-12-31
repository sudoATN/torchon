"""La veille : elle attend le raccourci clavier, et c'est tout. L'icone pres de l'horloge permet de la voir et de la quitter."""
import commun as c, ctypes, lien, subprocess, sys, time
from ctypes import wintypes as W
if not c.seul("veille"): sys.exit()
u = c.u; s = ctypes.WinDLL("shell32"); P = c.P; LR = ctypes.c_ssize_t; PROC = ctypes.WINFUNCTYPE(LR, P, W.UINT, ctypes.c_size_t, LR); u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
class CL(ctypes.Structure): _fields_ = [("style", W.UINT), ("proc", PROC), ("a", ctypes.c_int), ("b", ctypes.c_int), ("inst", P), ("ico", P), ("cur", P), ("fond", P), ("menu", W.LPCWSTR), ("nom", W.LPCWSTR)]
class NI(ctypes.Structure): _fields_ = [("n", W.DWORD), ("h", P), ("id", W.UINT), ("f", W.UINT), ("msg", W.UINT), ("ico", P), ("bulle", W.WCHAR*128), ("e", W.DWORD), ("m", W.DWORD), ("info", W.WCHAR*256), ("v", W.UINT), ("titre", W.WCHAR*64), ("g", W.DWORD), ("guid", ctypes.c_byte*16), ("gros", P)]
u.DefWindowProcW.restype = LR; u.DefWindowProcW.argtypes = [P, W.UINT, ctypes.c_size_t, LR]; u.CreateWindowExW.restype = P; u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD]+[ctypes.c_int]*4+[P]*4
u.LoadImageW.restype = P; u.LoadImageW.argtypes = [P, W.LPCWSTR, W.UINT, ctypes.c_int, ctypes.c_int, W.UINT]; u.RegisterHotKey.argtypes = [P, ctypes.c_int, W.UINT, W.UINT]; u.CreatePopupMenu.restype = P; u.AppendMenuW.argtypes = [P, W.UINT, ctypes.c_size_t, W.LPCWSTR]
u.TrackPopupMenu.argtypes = [P, W.UINT, ctypes.c_int, ctypes.c_int, ctypes.c_int, P, P]; u.DestroyMenu.argtypes = [P]; u.SetForegroundWindow.argtypes = [P]; s.Shell_NotifyIconW.argtypes = [W.DWORD, ctypes.POINTER(NI)]; u.GetMessageW.argtypes = [P, P, W.UINT, W.UINT]
u.SetTimer.argtypes = [P, ctypes.c_size_t, W.UINT, P]; u.KillTimer.argtypes = [P, ctypes.c_size_t]; u.DestroyIcon.argtypes = [P]; u.PostMessageW.argtypes = [P, W.UINT, ctypes.c_size_t, LR]; u.MonitorFromPoint.restype = P; u.MonitorFromPoint.argtypes = [W.POINT, W.DWORD]; u.GetSystemMetricsForDpi.argtypes = [ctypes.c_int, W.UINT]
vu = {}
def double(q):
    """Deux appuis en moins d'une demi-seconde n'en font qu'un : sinon le second arretait ce que le premier venait de lancer."""
    t = time.monotonic(); d = t-vu.get(q, -9) < .5
    if not d: vu[q] = t
    return d
def lancer(f): subprocess.Popen([sys.executable, str(c.A/f)], creationflags=0x08000000)
TOUCHES = (("Ctrl + Alt + T", 0x54), ("Ctrl + Alt + R", 0x52), ("Ctrl + Alt + P", 0x50)); nom = ""; relance = u.RegisterWindowMessageW("TaskbarCreated")
def icone(ajout=0):
    n.f = 7; n.bulle = c.T(f"Torchon : sélectionne un texte, puis {nom}", f"Torchon: select some text, then {nom}") if nom else c.T("Torchon (aucun raccourci libre)", "Torchon (no free shortcut)")
    return bool(s.Shell_NotifyIconW(ajout, ctypes.byref(n)) or s.Shell_NotifyIconW(1-ajout, ctypes.byref(n)))      # deja la, ou pas encore : l'un des deux marche, sauf si la barre des taches n'est pas prete
def touches():
    """Prend le premier raccourci libre. Faux si un autre programme les tient tous."""
    global nom
    if not nom: nom = next((t for t, v in TOUCHES if u.RegisterHotKey(h, 1, 0x4003, v)), "")
    if vu.get("ecrit") != nom:
        try: (c.D/"raccourci.txt").write_text(nom, encoding="utf8"); vu["ecrit"] = nom
        except OSError: c.noter("veille")                                                 # disque plein : le raccourci marche quand meme
    return bool(nom)
def image():
    """L'icone a la finesse de l'ecran principal du moment. L'ancienne est rendue a Windows : rien ne s'accumule en une journee."""
    d = W.UINT(96); ctypes.WinDLL("shcore").GetDpiForMonitor(P(u.MonitorFromPoint(W.POINT(0, 0), 1)), 0, ctypes.byref(d), ctypes.byref(W.UINT())); g = u.GetSystemMetricsForDpi(49, d.value) or 16
    x = u.LoadImageW(None, str(c.A/"torchon.ico"), 1, g, g, 0x10) if g != vu.get("taille") else None
    if not x: return None
    vieux, n.ico, vu["taille"] = n.ico, x, g; return vieux
def verifier():
    """Au demarrage, apres une veille du PC, un changement d'ecran ou un redemarrage de la barre des taches : l'icone et le raccourci sont-ils bien la ? Sinon, nouvel essai toutes les cinq secondes, puis chaque minute ; quand tout y est, plus rien ne tourne."""
    vieux = image(); ok = touches(); ok = icone(1) and ok
    if vieux: u.DestroyIcon(vieux)
    vu["essais"] = 0 if ok else vu.get("essais", 0)+1
    if ok: u.KillTimer(h, 1)
    else: u.SetTimer(h, 1, 5000 if vu["essais"] < 13 else 60000, None)
def prevenir():
    """Une fenetre deja ouverte garde sa langue : la changer pendant un travail melangerait les deux. On le dit, sinon le reglage semble sans effet."""
    if not c.fenetre("Torchon", "WindowsForms10"): return
    n.f |= 0x10; n.titre = "Torchon"; n.info = c.T("Ferme puis rouvre la fenêtre pour changer sa langue", "Close and reopen the window to change its language"); s.Shell_NotifyIconW(1, ctypes.byref(n))
def menu(h):
    m = u.CreatePopupMenu(); aucun = c.T("aucun", "none")
    try: auto = lien.demarre()
    except OSError: auto = False                                                          # dossier de demarrage introuvable : le menu s'ouvre quand meme, sinon impossible de quitter
    for f, i, t in ((0, 1, c.T("Ouvrir Torchon", "Open Torchon")), (1, 0, c.T("Raccourci : ", "Shortcut: ")+(nom or aucun)), (0x800, 0, None), (8*auto, 3, c.T("Démarrer avec Windows", "Start with Windows")), (0, 4, c.T("English", "Français")), (0x800, 0, None), (0, 2, c.T("Quitter", "Quit"))): u.AppendMenuW(m, f, i, t)
    p = W.POINT(); u.GetCursorPos(ctypes.byref(p)); u.SetForegroundWindow(h); r = u.TrackPopupMenu(m, 0x182, p.x, p.y, 0, h, None); u.PostMessageW(h, 0, 0, 0); u.DestroyMenu(m)      # message vide : sans lui le menu suivant peut se refermer aussitot (documentation de Windows)
    if r == 1: lancer("fenetre.pyw")
    if r == 3: lien.demarrer(not auto)
    if r == 4: (c.D/"langue.txt").write_text(c.T("en", "fr")); icone(1); prevenir()
    if r == 2: s.Shell_NotifyIconW(2, ctypes.byref(n)); u.PostQuitMessage(0)
def recu(h, m, w, l):
    try:
        if m == 0x312: double("touches") or lancer("raccourci.pyw"); return 0
        if m == 0x8001 and l == 0x202: double("icone") or lancer("fenetre.pyw"); return 0
        if m == 0x8001 and l == 0x205: menu(h); return 0
        if m == relance or m == 0x113 or m == 0x7E: verifier(); return 0                  # barre des taches relancee, nouvel essai, changement d'ecran
        if m == 0x218 and w == 0x12: verifier(); return 1                                 # le PC se reveille
        if m == 0x10: s.Shell_NotifyIconW(2, ctypes.byref(n)); u.PostQuitMessage(0); return 0
    except Exception: c.noter("veille")
    return u.DefWindowProcW(h, m, w, l)
k = CL(); k.proc = PROC(recu); k.nom = "TorchonVeille"; u.RegisterClassW(ctypes.byref(k)); h = u.CreateWindowExW(0, "TorchonVeille", "Torchon, veille", 0, 0, 0, 0, 0, None, None, None, None)
n = NI(); n.n = ctypes.sizeof(NI); n.h = h; n.id = 1; n.msg = 0x8001; verifier()
m = W.MSG()
while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0: u.TranslateMessage(ctypes.byref(m)); u.DispatchMessageW(ctypes.byref(m))
