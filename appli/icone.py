"""Dessine torchon.ico : le meme dessin que dans la fenetre."""
from PIL import Image, ImageDraw, ImageFilter
import math
def tracer(n, w=2.3):
    s = 4; N = n*s; g = N/30; o = 4*g; I = Image.new("L", (N, N)); d = ImageDraw.Draw(I); e = w*g
    def trait(L):
        d.line(L, fill=255, width=round(e), joint="curve")
        for x, y in L: d.ellipse((x-e/2, y-e/2, x+e/2, y+e/2), fill=255)
    B = lambda a, b, c, f, t: (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*f
    V = [(3, 7, 6, 3, 8, 10, 11, 7), (11, 7, 14, 4, 16, 5, 19, 7)]
    trait([(o+g*B(*q[::2], t/20), o+g*B(*q[1::2], t/20)) for q in V for t in range(21)]); trait([(o+3*g, o+12*g), (o+19*g, o+12*g)]); trait([(o+3*g, o+17*g), (o+13*g, o+17*g)])
    return I.resize((n, n), Image.LANCZOS)
def icone(n):
    s = 4; N = n*s; f = Image.new("RGBA", (N, N)); d = ImageDraw.Draw(f)
    for y in range(N): c = y/N; d.line((0, y, N, y), fill=(int(24-16*c), int(32-20*c), int(66-38*c), 255))
    m = Image.new("L", (N, N)); ImageDraw.Draw(m).rounded_rectangle((0, 0, N-1, N-1), N*.24, fill=255); f.putalpha(m); f = f.resize((n, n), Image.LANCZOS)
    f.alpha_composite(Image.merge("RGBA", [Image.new("L", (n, n), x) for x in (240, 244, 255)]+[tracer(n, 2.3 if n > 24 else 2.8)])); return f
if __name__ == "__main__":
    T = [16, 20, 24, 32, 40, 48, 64, 128, 256]; L = [icone(n) for n in T]; L[-1].save("torchon.ico", sizes=[(n, n) for n in T], append_images=L[:-1])
