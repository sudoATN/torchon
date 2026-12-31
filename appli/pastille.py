"""La petite pastille pres de la souris pendant que Torchon travaille. Elle ne prend jamais la main sur la fenetre en cours."""
import commun as c, ctypes, threading, time
from ctypes import wintypes as W
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from icone import tracer
u, P = c.u, c.P; g = ctypes.WinDLL("gdi32")
class BI(ctypes.Structure): _fields_ = [("n", W.DWORD), ("w", W.LONG), ("h", W.LONG), ("p", W.WORD), ("b", W.WORD), ("c", W.DWORD), ("t", W.DWORD), ("x", W.LONG), ("y", W.LONG), ("u", W.DWORD), ("i", W.DWORD)]
class BF(ctypes.Structure): _fields_ = [("o", ctypes.c_byte), ("f", ctypes.c_byte), ("a", ctypes.c_ubyte), ("m", ctypes.c_byte)]
class MI(ctypes.Structure): _fields_ = [("n", W.DWORD), ("ecran", W.RECT), ("libre", W.RECT), ("f", W.DWORD)]
g.CreateCompatibleDC.restype = P; g.CreateCompatibleDC.argtypes = [P]; g.CreateDIBSection.restype = P; g.CreateDIBSection.argtypes = [P, P, W.UINT, ctypes.POINTER(P), P, W.DWORD]; g.SelectObject.argtypes = [P, P]; g.SelectObject.restype = P; g.DeleteObject.argtypes = [P]; g.DeleteDC.argtypes = [P]
u.UpdateLayeredWindow.argtypes = [P, P, P, P, P, P, W.DWORD, P, W.DWORD]; u.CreateWindowExW.restype = P; u.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD]+[ctypes.c_int]*4+[P]*4; u.ShowWindow.argtypes = [P, ctypes.c_int]; u.DestroyWindow.argtypes = [P]
u.MonitorFromPoint.restype = P; u.MonitorFromPoint.argtypes = [W.POINT, W.DWORD]; u.PeekMessageW.argtypes = [P, P, W.UINT, W.UINT, W.UINT]
def dessiner(t, z, phase=None):
    """phase : ou en est la lumiere qui fait le tour (0 a 1), ou rien si c'est fini."""
    p = ImageFont.truetype("C:/Windows/Fonts/seguisb.ttf", round(14*z)); m = round(14*z); h = round(42*z); lt = p.getlength(t); w = round(16*z+18*z+10*z+lt+18*z); I = Image.new("RGBA", (w+2*m, h+2*m)); s = 3
    f = Image.new("L", (w*s, h*s)); ImageDraw.Draw(f).rounded_rectangle((0, 0, w*s-1, h*s-1), h*s/2, fill=255); forme = f.resize((w, h), Image.LANCZOS)
    o = Image.new("L", I.size); o.paste(forme, (m, m+round(3*z))); I.putalpha(o.filter(ImageFilter.GaussianBlur(6*z)).point(lambda v: v*.55))
    b = Image.new("RGBA", (1, h)); [b.putpixel((0, y), (int(16-9*y/h), int(20-12*y/h), int(40-22*y/h), 248)) for y in range(h)]; b = b.resize((w, h))
    if phase is not None:
        x = (phase*1.5-.25)*w; q = Image.new("L", (w, 1)); [q.putpixel((i, 0), int(74*max(0, 1-abs(i-x)/(62*z))**2)) for i in range(w)]; b = Image.composite(Image.new("RGBA", (w, h), (170, 192, 255, 248)), b, q.resize((w, h)))
    d = Image.new("L", (w*s, h*s)); ImageDraw.Draw(d).rounded_rectangle((0, 0, w*s-1, h*s-1), h*s/2, outline=78, width=round(1.1*z*s)); b = Image.composite(Image.new("RGBA", (w, h), (178, 196, 250, 255)), b, d.resize((w, h), Image.LANCZOS))
    n = round(18*z); b.paste((226, 232, 250, 255), (round(16*z), (h-n)//2), tracer(n)); ImageDraw.Draw(b).text((round(44*z), h/2), t, font=p, fill=(236, 240, 252, 255), anchor="lm")
    I.alpha_composite(Image.composite(b, Image.new("RGBA", (w, h)), forme), (m, m)); return I
class Pastille(threading.Thread):
    def __init__(s, t): super().__init__(daemon=True); s.t = t; s.fin = None; s.start()
    def changer(s, t): s.t = t                                                            # une autre phrase, sans cesser de tourner
    def finir(s, t="", duree=1.6, attendre=True):
        s.t2 = t; s.duree = duree; s.fin = True
        if attendre: s.join(6)
    def run(s):
        try: s._run()
        except Exception: c.noter("pastille")
    def _run(s):
        q = W.POINT(); u.GetCursorPos(ctypes.byref(q)); mo = u.MonitorFromPoint(q, 2); dx = W.UINT(96); ctypes.WinDLL("shcore").GetDpiForMonitor(P(mo), 0, ctypes.byref(dx), ctypes.byref(W.UINT())); z = dx.value/96
        i = MI(); i.n = ctypes.sizeof(MI); u.GetMonitorInfoW(P(mo), ctypes.byref(i)); R = i.libre; h = u.CreateWindowExW(0x080800A8, "STATIC", "Torchon travaille", 0x80000000, 0, 0, 0, 0, None, None, None, None); m = W.MSG()
        def poser(I, a=255):
            w, l = I.size; x = max(R.left, min(R.right-w, q.x+int(6*z))); y = max(R.top, min(R.bottom-l, q.y+int(14*z))); e = I.convert("RGBa").tobytes("raw", "BGRa"); dc = g.CreateCompatibleDC(None); b = BI(40, w, -l, 1, 32); v = P(); bm = g.CreateDIBSection(dc, ctypes.byref(b), 0, ctypes.byref(v), None, 0); ctypes.memmove(v, e, len(e)); av = g.SelectObject(dc, bm)
            u.UpdateLayeredWindow(h, None, ctypes.byref(W.POINT(x, y)), ctypes.byref(W.SIZE(w, l)), dc, ctypes.byref(W.POINT(0, 0)), 0, ctypes.byref(BF(0, 0, a, 1)), 2); g.SelectObject(dc, av); g.DeleteObject(bm); g.DeleteDC(dc)
            while u.PeekMessageW(ctypes.byref(m), None, 0, 0, 1): u.DispatchMessageW(ctypes.byref(m))
        N = 20; L = [None]*N; j = 0; t = t0 = s.t; poser(dessiner(t, z, 0), 0); u.ShowWindow(h, 8)
        while not s.fin:
            if s.t != t: t = s.t; L = [None]*N                                            # les images gardees portent l'ancienne phrase
            L[j] = L[j] or dessiner(t, z, j/N); poser(L[j], min(255, 60+j*40) if t is t0 and None in L else 255); j = (j+1) % N; time.sleep(.075)
        if s.t2:
            I = dessiner(s.t2, z); poser(I); time.sleep(s.duree); [(poser(I, a), time.sleep(.03)) for a in range(220, 0, -36)]
        u.DestroyWindow(h)
