"""Les raccourcis Windows (.lnk) : l'icone du bureau et le demarrage avec Windows. Rien d'autre."""
import ctypes, sys, uuid
from ctypes import wintypes as W
from pathlib import Path
A = Path(__file__).resolve().parent; P = ctypes.c_void_p; ole = ctypes.WinDLL("ole32"); HR = ctypes.c_long
G = lambda s: (ctypes.c_byte*16).from_buffer_copy(uuid.UUID(s).bytes_le)
BUREAU, DEMARRAGE = "B4BFCC3A-DB2C-424C-B029-7FE99A87C641", "B97D20BB-F46A-4C97-BA10-5E3608430854"
def dossier(quoi):
    """L'adresse que Windows donne lui-meme : le bureau peut etre dans OneDrive."""
    f = ctypes.WinDLL("shell32").SHGetKnownFolderPath; f.argtypes = [P, W.DWORD, P, P]; f.restype = HR; r = ctypes.c_wchar_p()
    if f(ctypes.byref(G(quoi)), 0, None, ctypes.byref(r)): raise OSError("dossier introuvable")
    x = Path(r.value); ole.CoTaskMemFree.argtypes = [P]; ole.CoTaskMemFree(r); return x
def _appel(o, n, types, *a):
    v = ctypes.cast(ctypes.cast(o, ctypes.POINTER(P))[0], ctypes.POINTER(P)); r = ctypes.WINFUNCTYPE(HR, P, *types)(v[n])(o, *a)
    if r < 0: raise OSError(f"raccourci : {r & 0xffffffff:#x}")
def sans_console():
    """Le Python qui n'ouvre pas de fenetre noire."""
    x = Path(sys.executable)
    return next((y for y in (x.with_name("pythonw.exe"), x.with_name("pythonw3.12.exe")) if y.exists()), x)
def creer(lnk, fichier, texte):
    ole.CoInitialize(None); o, p = P(), P(); S = W.LPCWSTR; ole.CoCreateInstance.argtypes = [P, P, W.DWORD, P, P]; ole.CoCreateInstance.restype = HR
    if ole.CoCreateInstance(ctypes.byref(G("00021401-0000-0000-C000-000000000046")), None, 1, ctypes.byref(G("000214F9-0000-0000-C000-000000000046")), ctypes.byref(o)): raise OSError("raccourci impossible")
    try:
        for n, v in ((20, str(sans_console())), (11, f'"{A/fichier}"'), (9, str(A)), (7, texte)): _appel(o, n, (S,), v)
        _appel(o, 17, (S, ctypes.c_int), str(A/"torchon.ico"), 0); _appel(o, 0, (P, P), ctypes.byref(G("0000010B-0000-0000-C000-000000000046")), ctypes.byref(p))
        try: _appel(p, 6, (S, W.BOOL), str(lnk), True)
        finally: _appel(p, 2, ())
    finally: _appel(o, 2, ())
def bureau(): f = dossier(BUREAU)/"Torchon.lnk"; creer(f, "fenetre.pyw", "Torchon"); return f

NOMS = "Torchon.lnk", "Torchon raccourci.lnk"
def demarre(): return any((dossier(DEMARRAGE)/n).exists() for n in NOMS)
def demarrer(oui):
    d = dossier(DEMARRAGE)
    if oui: creer(d/NOMS[0], "veille.pyw", "Torchon")
    else: [(d/n).unlink(missing_ok=True) for n in NOMS]
