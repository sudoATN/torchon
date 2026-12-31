"""Installe Torchon dans son propre dossier, avec une icone sur le bureau. Rien d'autre ailleurs, aucun droit administrateur.

    py -3.12 installer.py              installe (relancer reprend la ou ca s'etait arrete)
    py -3.12 installer.py --petite     sans la grande IA : 4 Go de moins, textes nettement moins bons ; le choix est retenu
    py -3.12 installer.py --grande     revient sur ce choix
    py -3.12 installer.py --sans-lecons   s'arrete avant la preparation de l'IA : le premier message sera beaucoup plus long
    py -3.12 installer.py --verifier   regarde tout, n'ecrit rien

A la fin, deux choses sont fabriquees sur ce PC, sans rien telecharger : les motifs de lecture (cerveau/motifs.dat) et les consignes deja lues par l'IA (cerveau/memoire).
Un souci dans cette partie n'empeche pas Torchon de marcher : il est seulement plus lent au debut, et relancer l'installation la reprend.
Seule exception : si le moteur de l'IA ne demarre pas, l'installation s'arrete et le dit.

Chaque fichier vient de sa source officielle, a une version fixe, et son empreinte SHA-256 est controlee.
Un fichier qui ne correspond pas n'est jamais utilise."""
import hashlib, http.client, io, json, locale, lzma, os, re, shutil, ssl, subprocess, sys, tarfile, time, urllib.error, urllib.request, zipfile
from pathlib import Path

ICI = Path(__file__).resolve().parent
LIB = ICI/"appli"/"lib"
MOTEUR = ICI/"moteur"/"signe"/"lib"/"ollama"
AGENT = {"User-Agent": "torchon-installer"}
MO = 1 << 20
PYTHON = "https://www.python.org/downloads/release/python-31210/"
VISUAL = "https://aka.ms/vc14/vc_redist.x64.exe"                                       # adresse permanente de Microsoft (learn.microsoft.com, « latest supported Visual C++ Redistributable »)

GEMMA = "https://huggingface.co/unsloth/gemma-4-E2B-it-qat-GGUF/resolve/66a399f68ddd113b06dff02fca9523e55465d11d/"
GEMMA_GRANDE = "https://huggingface.co/unsloth/gemma-4-E4B-it-qat-GGUF/resolve/8c5a9e4fd5482e2be20fe0bf013b4c262a8f4265/"
VOIX = "https://huggingface.co/istupakov/parakeet-tdt-0.6b-v3-onnx/resolve/14bad591109f9512ad41f964d38c55b3c5d4a67e/"
DICOS = "https://github.com/sudoATN/torchon/releases/download/dictionnaires-1/"
OLLAMA = "https://github.com/ollama/ollama/releases/download/v0.40.25/ollama-windows-amd64.zip"
OLLAMA_TAILLE = 1808745969
MEMOIRE = 3000*MO                                                                      # place des consignes deja lues : 120 Mo en moyenne par fichier, vingt-six au plus (13 par IA)
PROXY = ("https://files.pythonhosted.org/packages/source/p/proxy_tools/proxy_tools-0.1.0.tar.gz", 2978, "ccb3751f529c047e2d8a58440d86b205303cf0fe8146f784d1cbcd94f0a28010")

# destination, adresse, taille, SHA-256. Deux IA : la grande ecrit, la petite prend le relais quand le PC manque de memoire au moment du clic.
FICHIERS = [
    ("modeles/gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf", GEMMA_GRANDE+"gemma-4-E4B-it-qat-UD-Q4_K_XL.gguf", 4215695776, "df0fd4ee07072c607c29a0a1cb4f98918426cca12f45a2776bdd6ee6d09a4de3"),
    ("modeles/mtp-gemma-4-E4B-it-Q4_0.gguf", GEMMA_GRANDE+"MTP/mtp-gemma-4-E4B-it-Q4_0.gguf", 59678016, "423074e537504b4f9ec5eafed5c639fac82c96631626efccacdd3c4039b20605"),
    ("modeles/gemma-4-E2B-it-qat-UD-Q4_K_XL.gguf", GEMMA+"gemma-4-E2B-it-qat-UD-Q4_K_XL.gguf", 2620370976, "e531007218dfab990486a5de7676a6932d6ea8dea233d1f698d7c21cf8a16889"),
    ("modeles/mtp-gemma-4-E2B-it-Q4_0.gguf", GEMMA+"MTP/mtp-gemma-4-E2B-it-Q4_0.gguf", 59235648, "586f2460b909008640981ec34060aa864e03c144fbabfb3173c4335087e4aae0"),      # l'assistant : devine les mots suivants, l'IA ecrit environ un quart plus vite
    ("modeles/oreille/encoder-model.int8.onnx", VOIX+"encoder-model.int8.onnx", 636386400, "9aae7296cc0207f48dab8f983a8a359ec21cf7bdc224d0e70af1a817681cc441"),
    ("modeles/oreille/decoder_joint-model.int8.onnx", VOIX+"decoder_joint-model.int8.onnx", 23543873, "4a4a463225c6fb65618ce2d26b4a38e825a372a170b7dcbc1cd23a3e6d6dc5b0"),
    ("modeles/oreille/nemo128.onnx", VOIX+"nemo128.onnx", 138778, "52a876971ab68a567d3654ae5790234601146ca2808381204e00fdc5b99a3c07"),
    ("modeles/oreille/vocab.txt", VOIX+"vocab.txt", 93939, "d58544679ea4bc6ac563d1f545eb7d474bd6cfa467f0a6e2c1dc1c7d37e3c35d"),
    ("modeles/oreille/config.json", VOIX+"config.json", 221, "eaab520009b972fb278a2ecdadb80661031aac7d14cda8b23b6a89eefe1ddd1c"),
]
# destination, archive, taille et SHA-256 de l'archive, taille et SHA-256 une fois ouverte. Rempli par construire_depot.py.
DICTIONNAIRES = json.loads(r"""[
 {
  "fichier": "dictionnaire/fr.db",
  "archive": "fr.db.xz",
  "taille_archive": 57720516,
  "sha_archive": "85dbbb08287a514164d068eefc9c28b59ee84f4742e609908b93095279c7e7f8",
  "taille": 299470848,
  "sha": "fb8ea58af4bf080b9734ec650ed44be214bcfdc3f688a0edc2d010f1e3b2a08a"
 },
 {
  "fichier": "dictionnaire/en.db",
  "archive": "en.db.xz",
  "taille_archive": 50248132,
  "sha_archive": "1fab10e5717a7efb17c644b484c4eea1bf44e9fed23cb6957247d874a6b321c3",
  "taille": 151666688,
  "sha": "acaf9a9119f0f7e109e7ac328a426b377814630e3d777cbe0b27c0b79be4215b"
 }
]""")
# Le moteur : seulement les fichiers utiles du paquet Windows d'Ollama (environ 16 Mo sur 1,8 Go). Rempli par construire_depot.py.
FICHIERS_MOTEUR = json.loads(r"""{
 "CPP_HTTPLIB_LICENSE": [
  1097,
  "bb546eae5924d8ee842e0e567e6d533c5824bdebccf605f99a5b3429034e6697"
 ],
 "ggml-base.dll": [
  895368,
  "0e99d3f69071845dc00fd2c8179c4393a37ab016c948868b7e3697c0817fbc93"
 ],
 "ggml-cpu-alderlake.dll": [
  1862024,
  "9b07f3c4abc758c4e2e0e2ef5ba06b2a44766748f9fbb49a2c9ddec795489443"
 ],
 "ggml-cpu-cannonlake.dll": [
  2188680,
  "7a3aeb28e967121c7476d56e05b2d130592a111a1698c3b6a27a875078e1120d"
 ],
 "ggml-cpu-cascadelake.dll": [
  2159496,
  "0a2b6261ad82557914403683416c8b62160f49e8fd46af02bf3dad867e426017"
 ],
 "ggml-cpu-cooperlake.dll": [
  2157448,
  "f2e09123c29477c8bd4e17c01091f5707a8d7033ef4f7972a47f97a12b473d32"
 ],
 "ggml-cpu-haswell.dll": [
  1872264,
  "4c4f7c4e8e297f49d59b84b67b8bd5a420c082af037de3df13a1def3c312dca4"
 ],
 "ggml-cpu-icelake.dll": [
  2167176,
  "0caa5c638dc988073514491297f7fc9cb0de7fdf057a6f72417506e916bc8846"
 ],
 "ggml-cpu-ivybridge.dll": [
  1749384,
  "0474cb85546a6cdedf451940c34d10bd53c2e88f1e1add7f4f830b0d49e20550"
 ],
 "ggml-cpu-piledriver.dll": [
  1755016,
  "581b6385927f85b717102fabf882249be2d9942d7448ac370e46abfa7510696c"
 ],
 "ggml-cpu-sandybridge.dll": [
  1736584,
  "693fae0dd2c2ca0b08031d771abe364d2eef44afc897ef6f6593f67df97a449b"
 ],
 "ggml-cpu-sapphirerapids.dll": [
  2459016,
  "8d5e8f1a97124ddeabbf1c82caf2e44e2daac4134ef68a7281f8f2426886283a"
 ],
 "ggml-cpu-skylakex.dll": [
  2181512,
  "0667b58c292f6be25fc1109df33ebd7e34229dabded33d47593edca90bd0fd4a"
 ],
 "ggml-cpu-sse42.dll": [
  1361800,
  "d17f8404bb8e09436bd7238c582610749549a253635a21195c38b89995a0ef07"
 ],
 "ggml-cpu-x64.dll": [
  1341832,
  "1d4e5b17d5ab52b1d387bb585ee2c373a49e5ee7e3811a5271ddfa1dcc2c8def"
 ],
 "ggml-cpu-zen4.dll": [
  2165128,
  "80d4daff2c30cad559b71ead9ca74bdc224ee6363850f6b3bf359e3ec45d6872"
 ],
 "ggml.dll": [
  49032,
  "e5c5a8dbadfd9a811794b1505c888a454789d2a29724659dc2afced63fb6da0e"
 ],
 "GO_LICENSE": [
  182211,
  "4285a95875d7a3ae3790910d59ee88f82339d0ba37b1cbadde4124113bd04308"
 ],
 "libc++.dll": [
  1767816,
  "4530eec74948bd7bf9258c439ddd70c96087ebb30fbfdf68516936ff0a076025"
 ],
 "libllama-common.dll": [
  4792200,
  "50eb320adfc3316be84cb51b546e68afe8d5bdcdec8d3548bccf62704210389a"
 ],
 "libllama-quantize-impl.dll": [
  109960,
  "df9dece65600def8f2dfe6c2196d930c062d67321df296346b8b440eb80898b3"
 ],
 "libllama-server-impl.dll": [
  3683720,
  "88c41139c573444bd2086b65c366383684c0d082fac9e0a00704e9c626f1d8c1"
 ],
 "libllama.dll": [
  4907912,
  "8f80c8718d043a112e12764414fb029e28d07d851f153950bff930e780f393f6"
 ],
 "libmtmd.dll": [
  2742152,
  "d138051255abe0f02cac0af227b3b11ddef912a84a1a118d918a374269b8782d"
 ],
 "libomp.dll": [
  965000,
  "101f31a5301bab0c3a33ad345ed23d48e86f2991b2ada919d327bd260946952a"
 ],
 "libunwind.dll": [
  107912,
  "8488ad8f77ef70f7265028583efc963bd00ac7a4b340fa0307ad28a0b0665aa0"
 ],
 "libwinpthread-1.dll": [
  390024,
  "ea98bd71ab61b75938c9bf58a897236b225b5171747f144c4160c3a2b53cdc46"
 ],
 "llama-quantize.exe": [
  23944,
  "633dd6163b3f89d84654b9400f2cd33620e2a05b45b236c9e4aa67ec7433a44a"
 ],
 "llama-server.exe": [
  23944,
  "48a6e366bf5fa2012d947ca42cf7827378032b7066b34dcbf766353315597b93"
 ],
 "LLAMA_CPP_LICENSE": [
  1099,
  "bcd8ec749126d45cb06737d0690295d73df4b6e7e194205bcf91190368f27285"
 ],
 "LLAMA_CPP_VENDORS_LICENSE": [
  61887,
  "fb3bf482dbe983d37b0bcbd8b62aafbafdb2899b9a6193f34b59b83441ecd7ee"
 ]
}""")

FR = (locale.getlocale()[0] or "").lower().startswith("fr")
def T(fr, en): return fr if FR else en
def dire(x=""): print(x, flush=True)
class Souci(Exception): pass

CONTEXTE = []
def contexte():
    """La verification des certificats, toujours active, faite par Windows comme pour pip : sur un Windows neuf il va chercher les racines qui lui manquent, ce que Python seul ne fait pas. Fabrique une fois ; sans pip recent, le contexte normal de Python."""
    if not CONTEXTE:
        try: from pip._vendor import truststore; c = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        except Exception: c = ssl.create_default_context()
        CONTEXTE.append(c)
    return CONTEXTE[0]
def ouvrir(url, debut=None, fin=None, methode="GET"):
    e = dict(AGENT)
    if debut is not None: e["Range"] = f"bytes={debut}-{'' if fin is None else fin}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=e, method=methode), timeout=60, context=contexte())

def empreinte(f, h=None):
    h = h or hashlib.sha256()
    with open(f, "rb") as g:
        while b := g.read(4*MO): h.update(b)
    return h

def bon(f, taille, sha): return f.exists() and f.stat().st_size == taille and empreinte(f).hexdigest() == sha

class Page(http.client.HTTPException):
    """La reponse n'est pas le fichier demande : souvent la page d'un filtre."""
def panne(e):
    """(combien de nouveaux essais ont un sens, la vraie cause). Attendre ne repare ni un disque plein ni un certificat refuse."""
    reprise = T(" Relance ensuite l'installation : elle reprendra ici.", " Then run the installer again: it will resume here.")
    if isinstance(e, urllib.error.HTTPError):
        n = e.url.split("?")[0].rsplit("/", 1)[-1]
        if e.code in (404, 410): return 0, T(f"{n} est introuvable ou refusé ({e.code}) : {e.url}", f"{n} not found or refused ({e.code}): {e.url}")
        if e.code in (401, 403, 407, 451, 511): return 0, T(f"{n} est refusé ({e.code}) : {e.url}\nUn filtre ou un proxy (école, entreprise, hôtel) le bloque peut-être. Essaie une autre connexion.", f"{n} is refused ({e.code}): {e.url}\nA filter or a proxy (school, company, hotel) may be blocking it. Try another connection.")+reprise
        return 6, T(f"Le serveur répond par une erreur ({e.code}). Attends un peu.", f"The server answers with an error ({e.code}). Wait a little.")+reprise
    if isinstance(e, Page): return 2, T("Le réseau rend autre chose que le fichier demandé : un filtre (école, entreprise, hôtel) le bloque sans doute. Essaie une autre connexion.", "The network returns something else than the requested file: a filter (school, company, hotel) is probably blocking it. Try another connection.")+reprise
    if isinstance(getattr(e, "reason", e), ssl.SSLCertVerificationError): return 0, T("Le certificat du site est refusé. L'heure du PC est peut-être fausse, ou un filtre (école, entreprise, antivirus) s'est mis sur la connexion.", "The site's certificate is refused. The PC clock may be wrong, or a filter (school, company, antivirus) sits on the connection.")+reprise
    w = getattr(e, "winerror", None) or 0
    if isinstance(e, (urllib.error.URLError, http.client.HTTPException, ConnectionError, TimeoutError, ssl.SSLError)) or w >= 10000: return 6, T(f"Connexion perdue ({getattr(e, 'reason', e)}).", f"Connection lost ({getattr(e, 'reason', e)}).")+reprise
    if getattr(e, "errno", 0) == 28 or w in (39, 112): return 0, T("Le disque est plein. Libère de la place.", "The disk is full. Free some space.")+reprise
    if isinstance(e, PermissionError): return 2, T(f"Windows refuse l'accès à {e.filename or 'un fichier'}. Ferme Torchon et toute autre installation en cours, et vérifie que ce dossier n'est pas protégé.", f"Windows denies access to {e.filename or 'a file'}. Close Torchon and any other running install, and check that this folder is not protected.")+reprise
    return 2, T(f"Arrêté par une erreur : {e}.", f"Stopped by an error: {e}.")+reprise
def attendre(e, essais):
    """Un essai rate : attend avant le suivant, ou s'arrete en disant la vraie cause."""
    n, cause = panne(e)
    if essais > n: raise Souci(cause)
    time.sleep(min(30, 2**essais))

def morceau(f, taille):
    """Ce qu'une coupure a laisse et qui resservira : ni a reprendre, ni a compter deux fois dans la place."""
    p = f.with_name(f.name+".part"); n = p.stat().st_size if p.exists() else 0; return n if n <= taille else 0

def page(b): return b.lstrip()[:9].lower().startswith((b"<!doctype", b"<html"))
def meme_debut(p, b):
    with open(p, "rb") as g: x = g.read(len(b))
    return x == b[:len(x)]

def telecharger(url, f, taille, sha):
    """Reprend un telechargement interrompu. Le fichier ne prend son vrai nom qu'une fois son empreinte verifiee."""
    f.parent.mkdir(parents=True, exist_ok=True); p = f.with_name(f.name+".part"); essais = 0; vu = 0; loin = morceau(f, taille)
    while (deja := morceau(f, taille)) < taille:
        try:
            with ouvrir(url, deja or None) as r:
                annonce = r.headers.get("Content-Length"); suite = r.headers.get("Content-Range") or ""; b = r.read(MO)      # la reponse est jugee avant de toucher au morceau deja pris
                if r.status == 206: juste = suite.startswith(f"bytes {deja}-") and suite.endswith((f"/{taille}", "/*"))
                else: juste = annonce == str(taille) or not annonce and not page(b) and (not deja or meme_debut(p, b)); deja = 0      # le serveur ne sait pas reprendre ; certains proxys enlevent aussi la taille
                if not juste: raise Page()
                with open(p, "ab" if deja else "wb") as g:
                    while b:
                        g.write(b); deja += len(b)
                        if deja > taille: raise Souci(T(f"{f.name} est plus gros que prévu.", f"{f.name} is larger than expected."))
                        if time.time()-vu > .5 or deja == taille: vu = time.time(); print(f"\r    {f.name}  {100*deja//taille:3d} %  {deja/MO:.0f} / {taille/MO:.0f} Mo", end="", flush=True)
                        b = r.read(MO)
            if deja < min(taille, MO) and not annonce and r.status != 206: p.unlink(); raise Page()     # finie sans erreur, minuscule et sans taille annoncee : ce n'etait pas le fichier
            if deja < taille: raise ConnectionError(T("coupée en route", "cut short"))
        except (OSError, http.client.HTTPException) as e:
            n = morceau(f, taille); avance = n-loin >= MO//16; loin = n if avance else loin
            essais = 1 if avance else essais+1; attendre(e, essais)                         # une coupure ne compte pas si on n'etait jamais alle aussi loin : la boucle a donc toujours une fin
    dire()
    if empreinte(p).hexdigest() != sha:
        p.unlink(); raise Souci(T(f"{f.name} ne correspond pas à l'original. Il a été effacé, relance l'installation.", f"{f.name} does not match the original. It was deleted, run the installer again."))
    os.replace(p, f)

class Distant(io.RawIOBase):
    """Une archive lue a distance, par morceaux : on ne prend que ce dont on a besoin."""
    def __init__(s, url, taille): s.url, s.n, s.p = url, taille, 0
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p+o if w == 1 else s.n+o; return s.p
    def readinto(s, b):
        k = min(len(b), s.n-s.p)
        if k <= 0: return 0
        for i in range(1, 99):
            try:
                with ouvrir(s.url, s.p, s.p+k-1) as r:
                    if r.status != 206: raise Page()
                    x = r.read()
                if len(x) == k: break
                raise ConnectionError(T("coupée en route", "cut short"))
            except (OSError, http.client.HTTPException) as e: attendre(e, i)
        b[:k] = x; s.p += k; return k

def archive_moteur(): return zipfile.ZipFile(io.BufferedReader(Distant(OLLAMA, OLLAMA_TAILLE), 1 << 18))
def manque_moteur(): return [n for n, (t, s) in FICHIERS_MOTEUR.items() if not bon(MOTEUR/n, t, s)]
def moteur():
    L = manque_moteur()
    if not L: return
    MOTEUR.mkdir(parents=True, exist_ok=True)
    with archive_moteur() as z:
        for i, n in enumerate(L, 1):
            print(f"\r    {i} / {len(L)}  {n:<40}", end="", flush=True); t, s = FICHIERS_MOTEUR[n]; b = z.read("lib/ollama/"+n)
            if len(b) != t or hashlib.sha256(b).hexdigest() != s: raise Souci(T(f"{n} ne correspond pas à l'original.", f"{n} does not match the original."))
            p = MOTEUR/(n+".part"); p.write_bytes(b); os.replace(p, MOTEUR/n)
    dire()

def dictionnaire(d):
    f = ICI/d["fichier"]; x = f.with_name(d["archive"]); telecharger(DICOS+d["archive"], x, d["taille_archive"], d["sha_archive"]) if not bon(x, d["taille_archive"], d["sha_archive"]) else None
    p = f.with_name(f.name+".part"); h = hashlib.sha256(); dire(T("    ouverture...", "    unpacking..."))
    with lzma.open(x) as a, open(p, "wb") as g:
        while b := a.read(4*MO): g.write(b); h.update(b)
    if h.hexdigest() != d["sha"]: p.unlink(); raise Souci(T(f"{f.name} est abîmé.", f"{f.name} is damaged."))
    os.replace(p, f); x.unlink()

BESOINS = ICI/"requirements.txt"
def marque(): return hashlib.sha256(BESOINS.read_bytes()).hexdigest()
def lib_prete():
    m = LIB/".torchon"; return m.exists() and m.read_text().strip() == marque()
def pip(*a): return subprocess.run([sys.executable, "-X", "utf8", "-m", "pip", "--disable-pip-version-check", "install", "--target", str(LIB), "--upgrade", "--no-deps", "--only-binary", ":all:", "--require-hashes", "-r", str(BESOINS), *a], capture_output="--dry-run" in a, text=True, encoding="utf8", errors="replace")
def outils():
    if subprocess.run([sys.executable, "-m", "pip", "--version"], capture_output=True).returncode: raise Souci(T("pip manque à ce Python. Réinstalle Python 3.12 depuis python.org.", "This Python has no pip. Reinstall Python 3.12 from python.org."))
    LIB.mkdir(parents=True, exist_ok=True)
    if pip("--quiet").returncode: raise Souci(T("pip n'a pas pu installer les outils (voir au-dessus).", "pip could not install the libraries (see above)."))
    u, t, s = PROXY                                                                    # publie seulement en source : un seul fichier Python, copie sans rien executer
    for i in range(1, 99):
        try:
            with ouvrir(u) as r: b = r.read()
            if hashlib.sha256(b).hexdigest() == s: break
            raise Page()
        except (OSError, http.client.HTTPException) as e: attendre(e, i)
    with tarfile.open(fileobj=io.BytesIO(b)) as a: x = a.extractfile("proxy_tools-0.1.0/proxy_tools/__init__.py").read()
    (LIB/"proxy_tools").mkdir(exist_ok=True); (LIB/"proxy_tools"/"__init__.py").write_bytes(x)
    (LIB/".torchon").write_text(marque())

def memoire():
    """La memoire de ce PC, puis ce qu'il en reste de libre, en octets."""
    import ctypes
    class M(ctypes.Structure): _fields_ = [("l", ctypes.c_ulong), ("p", ctypes.c_ulong)]+[(c, ctypes.c_ulonglong) for c in "abcdefg"]
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.a, m.b
def eveille(oui):
    """Windows ne s'endort pas tout seul pendant l'installation ; l'ecran, lui, peut s'eteindre. Aucun reglage n'est change, la demande meurt avec ce programme, et un refus ne gene rien."""
    try: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(ctypes.c_uint(0x80000001 if oui else 0x80000000))      # ES_CONTINUOUS | ES_SYSTEM_REQUIRED, puis ES_CONTINUOUS seul
    except Exception: pass
def entree(texte):
    """Attend la touche Entree s'il y a quelqu'un. Une entree absente ou fermee vaut une reponse."""
    try: sys.stdin.isatty() and input(texte)
    except (AttributeError, EOFError, OSError, RuntimeError, ValueError): dire()

def ordinateur():
    """Ce PC peut-il faire tourner Torchon ? Renvoie les soucis bloquants, puis les simples avis."""
    import winreg; B, A = [], []
    ici = "ARM64" if "ARM" in sys.version.upper() else "32 bits" if sys.maxsize < 2**32 else "64 bits"
    if sys.version_info[:2] != (3, 12) or ici != "64 bits": B.append(T(f"Il faut Python 3.12 en 64 bits pour processeur Intel ou AMD (« Windows installer (64-bit) ») : {PYTHON}\nIci : Python {sys.version.split()[0]}, {ici}.", f"Torchon needs Python 3.12, 64-bit, for Intel or AMD processors (\"Windows installer (64-bit)\"): {PYTHON}\nFound: Python {sys.version.split()[0]}, {ici.replace(' bits', '-bit')}.")+(T(" Torchon n'a jamais été essayé sur un PC ARM.", " Torchon has never been tried on an ARM PC.") if ici == "ARM64" else ""))
    if any("windowsapps" in x.lower() for x in (sys.base_prefix, sys.executable)): A.append(T(f"Ce Python vient du Microsoft Store. Torchon peut s'installer avec, mais « Démarrer avec Windows » risque de ne pas marcher. Mieux vaut celui de python.org : {PYTHON}", f"This Python comes from the Microsoft Store. Torchon can be installed with it, but \"Start with Windows\" may not work. The one from python.org is a better choice: {PYTHON}"))      # Windows range a part les raccourcis qu'il cree
    a = memoire()[0]
    if a < 7*1024*MO: A.append(T(f"Ce PC a {a/1024/MO:.0f} Go de mémoire. Torchon a été essayé avec 8 Go : ici, il risque d'être très lent.", f"This PC has {a/1024/MO:.0f} GB of memory. Torchon was tested with 8 GB and may be very slow here."))
    def cle(r, c):
        try:
            with winreg.OpenKey(r, c) as k: return winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0")
        except OSError: return False
    g = r"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
    if not any((cle(winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\WOW6432Node\\"+g), cle(winreg.HKEY_LOCAL_MACHINE, "SOFTWARE\\"+g), cle(winreg.HKEY_CURRENT_USER, "Software\\"+g))): A.append(T("Microsoft Edge WebView2 n'a pas été trouvé. Il est normalement déjà dans Windows 11 ; sinon : https://developer.microsoft.com/microsoft-edge/webview2/", "Microsoft Edge WebView2 was not found. It normally ships with Windows 11; if not: https://developer.microsoft.com/microsoft-edge/webview2/"))
    if sans_visual(): A.append(T(f"Il manque Microsoft Visual C++ : la dictée en a besoin, la fenêtre et l'IA non. L'installation peut continuer sans. À installer avant ou après, depuis Microsoft : {VISUAL}", f"Microsoft Visual C++ is missing: dictation needs it, the window and the AI do not. The install can go on without it. Install it before or after, from Microsoft: {VISUAL}"))
    if any(ICI.is_relative_to(Path(d).resolve()) for d in map(os.environ.get, ("OneDrive", "OneDriveConsumer", "OneDriveCommercial")) if d): A.append(T("Ce dossier est dans OneDrive. Torchon y gardera tes derniers messages en clair, et OneDrive peut les envoyer chez Microsoft avec plus de 10 Go de fichiers. Pour l'éviter : Ctrl+C, déplace le dossier hors de OneDrive, puis relance.", "This folder is inside OneDrive. Torchon will keep your last messages here in plain text, and OneDrive may send them to Microsoft with more than 10 GB of files. To avoid it: press Ctrl+C, move the folder out of OneDrive, then run the installer again."))
    return B, A
def sans_visual():
    """Vrai seulement si Windows ne trouve pas ces deux fichiers, que la dictee demande et que Python n'apporte pas. Presents mais refuses, c'est une autre panne."""
    import ctypes
    try: [ctypes.WinDLL(n) for n in ("msvcp140.dll", "msvcp140_1.dll")]
    except FileNotFoundError: return True
    except OSError: pass
    return False

# ---------- ce qui se fabrique ici ----------
CERVEAU = ICI/"cerveau"
def enfant(*a):
    """Un petit programme a part : sa memoire est rendue des qu'il a fini. Les reglages d'essai (TORCHON_...) de ce PC ne le suivent pas."""
    e = {k: v for k, v in os.environ.items() if not k.startswith("TORCHON_")}
    e["ORT_DISABLE_TELEMETRY"] = "1"                                                   # simple precaution pour une version future : sans effet sur l'onnxruntime epingle, ou c'est disable_telemetry_events() qui coupe
    return subprocess.Popen([sys.executable, "-X", "utf8", "-u", *a], cwd=CERVEAU, env=e, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace")

# Python prepare plusieurs milliers de motifs au premier message. Les garder tout prets depend de la version exacte de Python : ce fichier ne peut donc pas etre livre, il est fait ici.
# Seuls les motifs du code et des listes y entrent ; aucun message, aucun mot de la personne.
FAIRE_MOTIFS = r"""
import importlib, sys
from pathlib import Path
D = Path(sys.argv[1]); sys.path.insert(0, str(D))
import vite
if sys.version_info[:2] != (3, 12) or vite.LENT: sys.exit("autre Python")
vite.MOTIFS.clear(); vite.NEUFS = {}
for f in sorted(D.glob("*.py")): importlib.import_module(f.stem)
import cerveau, metier, parler
for l in ("fr", "en"): parler.tournures(l); metier.mots(l)
parler.propres(); cerveau.consignes()
vite.ecrire(vite.NEUFS); print("motifs", len(vite.NEUFS), len(vite._lire()))
"""
def marque_motifs():
    """Change avec Python, le code ou les listes : les motifs sont alors refaits."""
    h = hashlib.sha256(sys.version.encode())
    for f in sorted([*CERVEAU.glob("*.py"), *CERVEAU.glob("*.t*"), *(ICI/"savoir").rglob("*.t*")]): h.update(f.name.encode()+f.read_bytes())
    return h.hexdigest()
def motifs():
    if not (CERVEAU/"vite.py").exists(): return
    m = LIB/".motifs"; x = marque_motifs()
    if (CERVEAU/"motifs.dat").exists() and m.exists() and m.read_text().strip() == x: return
    dire(T("Préparation de la lecture...", "Preparing the reader..."))
    with enfant("-c", FAIRE_MOTIFS, str(CERVEAU)) as p: r = p.stdout.read()
    v = re.search(r"motifs (\d+) (\d+)", r)
    if p.returncode or not v or v[1] != v[2] or v[1] == "0":
        (CERVEAU/"motifs.dat").unlink(missing_ok=True); dire(T("    sauté : Torchon marchera pareil, avec une seconde de plus au premier message.", "    skipped: Torchon works the same, with one more second on the first message."))
    else: m.write_text(x)

# L'IA lit d'abord ses consignes : plusieurs milliers de mots, plusieurs minutes. Lues une fois, elles sont gardees dans cerveau/memoire et reprises en un instant.
VOIR_LECONS = "import sys; sys.path.insert(0, sys.argv[1]); import cerveau as C; print('lecons', len(C.consignes()), len(C.manquantes()), C.libre(), C.BESOIN.get(C.GEMMA, 0))"
def lecons_a_lire():
    """(combien en tout, combien manquent pour l'IA principale, memoire libre, memoire qu'il faut), sans allumer l'IA. None : impossible a dire."""
    with enfant("-c", VOIR_LECONS, str(CERVEAU)) as p: r = p.stdout.read()
    v = re.search(r"lecons (\d+) (\d+) (\d+) (\d+)", r); return tuple(map(int, v.groups())) if v and not p.returncode else None
PLUS_TARD = (" Relance l'installation quand tu veux : elle ne fera que cela.", " Run the installer again whenever you like: it will only do this part.")
def besoin(): return 1600 if petite() and not (ICI/FICHIERS[0][0]).exists() else 2200      # les Mo libres que demande cerveau.py (BESOIN), connus ici avant que rien ne soit installe
def demander_place():
    """Posee au debut, tant que quelqu'un est la : plus tard, l'installation ne demande plus rien."""
    libre = memoire()[1]//MO
    if libre >= besoin(): return
    dire(T(f"Il reste {libre} Mo de mémoire. La dernière étape, qui prépare l'IA, en demande {besoin()} : ferme tes autres programmes maintenant.", f"{libre} MB of memory left. The last step, which prepares the AI, needs {besoin()}: close your other programs now."))
    entree(T("Puis appuie sur Entrée. Ensuite, l'installation ne te demandera plus rien. ", "Then press Enter. After that, the installer will not ask you anything else. "))
def place_libre(libre, il_faut):
    """Vrai des qu'il y a assez de memoire. Personne n'est peut-etre devant : l'attente a une fin, cinq minutes."""
    if libre >= il_faut: return True
    dire(T(f"Il reste {libre} Mo de mémoire, il en faut {il_faut} pour préparer l'IA. Ferme tes autres programmes : l'installation regarde encore pendant 5 minutes, puis finit sans cette étape.", f"{libre} MB of memory left, {il_faut} needed to prepare the AI. Close your other programs: the installer keeps checking for 5 minutes, then finishes without this step."))
    for _ in range(20):
        time.sleep(15); libre = max(0, memoire()[1]//MO-60); print(f"\r    {libre} / {il_faut} "+T("Mo", "MB")+" "*8, end="", flush=True)      # cerveau.py prend lui-meme une quarantaine de Mo avant de mesurer : juste au seuil, il allumerait la petite IA
        if libre >= il_faut: break
    dire(); return libre >= il_faut
def moteur_mort(fin):
    """L'IA n'a pas pu s'allumer sur ce PC : son programme s'est arrete tout seul, ou Windows a refuse de le lancer. Le manque de memoire, Torchon ouvert ou un moteur trop long n'en sont pas : Torchon peut encore marcher."""
    d = fin[-1] if fin else ""; w = re.search(r"\[WinError (\d+)\]", d)
    return "le moteur n'a pas demarre" in d or bool(w) and int(w[1]) not in (8, 14, 1450, 1455) and any("CreateProcess" in x for x in fin)      # 8, 14, 1450, 1455 : Windows manque de memoire
def sans_ia(fin):
    """Ce qu'il faut en dire, avec les dernieres lignes du journal du moteur."""
    j = CERVEAU/"moteur.log"
    try: L = [x.strip()[:300] for x in j.read_bytes().decode("utf8", "replace").splitlines() if x.strip()][-5:]
    except OSError: L = []
    return T("L'IA n'a pas pu démarrer sur ce PC : Torchon est installé, mais il risque de ne rien pouvoir réécrire. Redémarre le PC, puis relance l'installation : elle ne refera que cette partie. Si Windows ou ton antivirus dit avoir bloqué un fichier, n'enlève pas ta protection.\nSi cela recommence, signale-le, avec les lignes ci-dessous : https://github.com/sudoATN/torchon/issues\nRelis-les avant : elles peuvent contenir ton nom d'utilisateur Windows.", "The AI could not start on this PC: Torchon is installed, but it may not be able to rewrite anything. Restart the PC, then run the installer again: it will only redo this part. If Windows or your antivirus says it blocked a file, do not turn your protection off.\nIf it happens again, please report it with the lines below: https://github.com/sudoATN/torchon/issues\nRead them first: they may contain your Windows user name.")+f"\n\n{j}\n"+"\n".join("    "+x for x in [*L, fin[-1][:300]])
def lecons():
    """Rend vrai si le premier message n'aura rien a relire."""
    x = lecons_a_lire()
    if not x: dire(T("L'IA n'a pas pu être préparée (Torchon est peut-être ouvert). Le premier message sera long."+PLUS_TARD[0], "The AI could not be prepared (is Torchon open?). The first message will take long."+PLUS_TARD[1])); return False
    if not x[1]: return True
    if not place_libre(x[2], x[3]):                                                      # sans assez de place, c'est la petite IA qui s'allumerait, et la grande resterait a preparer
        dire(T("Toujours pas assez de mémoire. Torchon est installé, mais la dernière étape reste à faire : ferme tes autres programmes, puis relance Installer.bat. Il ne fera que cela. D'ici là, les premiers messages seront plus longs.", "Still not enough memory. Torchon is installed, but the last step remains to be done: close your other programs, then run Installer.bat again. It will only do this part. Until then, the first messages will take longer.")); return False
    dire(T("L'IA lit ses consignes, une seule fois. C'est long : laisse le PC branché, sans rien lancer de lourd.\nTorchon est déjà installé : tu peux arrêter ici avec Ctrl+C. Le premier message sera alors plus long.", "The AI reads its instructions, once only. This takes a while: keep the PC plugged in and avoid heavy programs.\nTorchon is already installed: you can stop here with Ctrl+C. The first message will then take longer.")); k = 0; fin = []; durees = []
    p = enfant(str(CERVEAU/"cerveau.py"), "consignes"); print(f"\r    0 / {x[0]}", end="", flush=True)
    try:
        for l in p.stdout:
            if v := re.match(r"\s*(\d+) s  ", l):
                k += 1; durees += [int(v[1])] if int(v[1]) > 5 else []                    # une consigne deja lue revient en un instant : elle ne compte pas dans la moyenne
                n = max(0, x[1]-len(durees)) if durees else 0; mn = round(n*sum(durees)/max(1, len(durees))/60)
                print(f"\r    {k} / {x[0]}"+(T(f"   encore {mn} min environ", f"   about {mn} min left") if mn and k < x[0] else "")+" "*12, end="", flush=True)
            else: fin = (fin+[l.strip()])[-8:]
        p.wait()
    finally:
        if p.poll() is None: p.kill()                                                    # Ctrl+C : l'IA s'eteint avec lui, et ce qui est deja lu reste
    dire(); y = lecons_a_lire()
    if y and not y[1]: return True
    if p.returncode and moteur_mort(fin): raise Souci(sans_ia(fin))
    dire(T("Une partie n'a pas pu être préparée : le premier message sera plus long."+PLUS_TARD[0], "Part of it could not be prepared: the first message will take longer."+PLUS_TARD[1])); p.returncode and fin and dire("    "+fin[-1][:200]); return False

PETITE = ICI/"modeles"/"petite.txt"                                                   # le choix « --petite », garde d'une fois sur l'autre : sinon Installer.bat reprendrait la grande IA
def petite(): return "--petite" in sys.argv or "--grande" not in sys.argv and PETITE.exists()
def reste():
    """Ce qu'il manque ici, avec la place necessaire sur le disque."""
    L = []
    if not lib_prete(): L.append(("outils", T("Outils Python", "Python libraries"), 40*MO, 160*MO, outils))
    if manque_moteur(): L.append(("moteur", T("Moteur (llama.cpp, signé par Ollama)", "Engine (llama.cpp, signed by Ollama)"), 16*MO, 48*MO, moteur))
    for d in DICTIONNAIRES:
        if not bon(ICI/d["fichier"], d["taille"], d["sha"]):
            x = (ICI/d["fichier"]).with_name(d["archive"]); a = d["taille_archive"]; a -= a if x.exists() and x.stat().st_size == a else morceau(x, a)
            L.append((d["fichier"], T("Dictionnaire ", "Dictionary ")+d["fichier"][-5:-3], a, d["taille"]+a, lambda d=d: dictionnaire(d)))
    for n, u, t, s in FICHIERS:
        if petite() and "E4B" in n: continue
        if not bon(ICI/n, t, s): m = t-morceau(ICI/n, t); L.append((n, n.split("/")[-1], m, m, lambda n=n, u=u, t=t, s=s: telecharger(u, ICI/n, t, s)))
    if not (ICI/"modeles/oreille/rapide/fait").exists(): L.append(("", T("Dictée préparée au premier usage", "Dictation cache, built on first use"), 0, 690*MO, None))
    if "--sans-lecons" not in sys.argv and not any((CERVEAU/"memoire").glob("*.bin")): L.append(("", T("Consignes lues par l'IA", "Instructions read by the AI"), 0, MEMOIRE, None))      # Torchon en garde vingt-six au plus (13 par IA)
    return L

def refus(noms):
    """Windows accepte-t-il ces outils ? On les ouvre une fois, a part, sans rien afficher. Rend la fin de l'erreur, ou rien."""
    with enfant("-c", "import sys; sys.path.insert(0, sys.argv[1]); "+noms, str(LIB)) as p: r = p.stdout.read()
    return (r.strip()[-600:] or f"code {p.returncode & 0xffffffff:#010x}") if p.returncode else ""
def essai_outils():
    """La fenetre est indispensable : sans elle, on s'arrete. La dictee ne l'est pas : rend ce qu'il faut en dire a la fin."""
    if r := refus("import webview, clr; from PIL import Image, ImageFont"): raise Souci(T("Un outil refuse de s'ouvrir. Si Windows dit l'avoir bloqué, n'enlève pas ta protection : signale-le sur la page du projet.\n", "A library refuses to load. If Windows says it was blocked, do not turn your protection off: please open an issue.\n")+r)
    # onnxruntime note des evenements d'usage que Windows peut transmettre a Microsoft : coupe aussi pendant cet essai
    if not (r := refus("import numpy, onnxruntime; onnxruntime.disable_telemetry_events(); import onnx_asr")): return ""
    if sans_visual(): return T(f"Il reste la dictée : elle attend Microsoft Visual C++, qui n'est pas sur ce PC. Installe-le ({VISUAL}), puis rouvre Torchon. Rien d'autre à refaire.", f"Dictation is still waiting for Microsoft Visual C++, which is not on this PC. Install it ({VISUAL}), then open Torchon again. Nothing else to redo.")
    return T(f"Il reste la dictée : un de ses outils refuse de s'ouvrir. Si Windows dit l'avoir bloqué, n'enlève pas ta protection : signale-le sur la page du projet. Sinon, installe la dernière version de Microsoft Visual C++ : {VISUAL}\n", f"Dictation does not work yet, the rest does: one of its libraries refuses to load. If Windows says it was blocked, do not turn your protection off: please open an issue. Otherwise, install the latest Microsoft Visual C++: {VISUAL}\n")+r

def verifier():
    """Tout regarder, ne rien ecrire."""
    faux = 0
    def v(nom, ok, d=""): nonlocal faux; faux += not ok; dire(f"  {'ok ' if ok else 'NON'}  {nom}  {d}")
    B, A = ordinateur(); v("Python 3.12, 64 bits", not B, " ".join(B)); [dire("  ..   "+a) for a in A]
    for n, u, t, s in FICHIERS+[(d["fichier"], DICOS+d["archive"], d["taille_archive"], None) for d in DICTIONNAIRES]:
        try:
            with ouvrir(u, 0, 0) as r:
                if r.status != 206: raise Page(T("ce n'est pas le fichier demandé : un filtre ?", "not the requested file: a filter?"))
                vu = int(r.headers["Content-Range"].split("/")[1])
            v(n, vu == t, f"{vu} octets")
        except Exception as e: v(n, False, f"{e} {u}")
    try:
        with archive_moteur() as z:
            N = {i.filename: i.file_size for i in z.infolist()}; v(T("moteur", "engine"), all(N.get("lib/ollama/"+n) == t for n, (t, s) in FICHIERS_MOTEUR.items()), T(f"{len(FICHIERS_MOTEUR)} fichiers dans le paquet officiel", f"{len(FICHIERS_MOTEUR)} files in the official package"))
            n = "LLAMA_CPP_LICENSE"; v(T("lecture d'un fichier du paquet", "reading one file from the package"), hashlib.sha256(z.read("lib/ollama/"+n)).hexdigest() == FICHIERS_MOTEUR[n][1])
    except Exception as e: v("moteur", False, str(e))
    r = pip("--dry-run", "--ignore-installed"); v(T("outils Python, versions et empreintes", "Python libraries, versions and hashes"), r.returncode == 0, (r.stdout.strip().splitlines() or [""])[-1] if r.returncode == 0 else r.stderr[-400:])
    try: v("proxy_tools", hashlib.sha256(ouvrir(PROXY[0]).read()).hexdigest() == PROXY[2])
    except Exception as e: v("proxy_tools", False, str(e))
    L = reste(); dire(); dire(T(f"À télécharger ici : {sum(x[2] for x in L)//MO} Mo. Place nécessaire : {sum(x[3] for x in L)//MO} Mo. Libre : {shutil.disk_usage(ICI).free//MO} Mo.", f"To download: {sum(x[2] for x in L)//MO} MB. Space needed: {sum(x[3] for x in L)//MO} MB. Free: {shutil.disk_usage(ICI).free//MO} MB."))
    return faux

def installer():
    try: etapes()
    finally: eveille(False)
def etapes():
    B, A = ordinateur()
    if B: raise Souci("\n".join(B))
    [dire(a+"\n") for a in A]
    if petite():
        PETITE.parent.mkdir(exist_ok=True); PETITE.write_text("--petite"); g = FICHIERS[0][0]
        if (ICI/g).exists(): dire(T(f"La grande IA est déjà là, et Torchon s'en sert. Pour t'en passer, supprime {g}", f"The larger model is already here, and Torchon uses it. To do without it, delete {g}"))      # cerveau.py prend la grande des qu'elle existe
        else: dire(T("Sans la grande IA : c'est le choix --petite, retenu. Pour la prendre : py -3.12 installer.py --grande", "Without the larger model: your --petite choice is remembered. To get it: py -3.12 installer.py --grande"))
    else: PETITE.unlink(missing_ok=True)
    dire(T("Vérification de ce qui est déjà là...", "Checking what is already here...")); L = reste(); place = sum(x[3] for x in L)+500*MO; libre = shutil.disk_usage(ICI).free
    if libre < place: raise Souci(T(f"Il manque de la place : {place//MO} Mo nécessaires, {libre//MO} Mo libres.", f"Not enough disk space: {place//MO} MB needed, {libre//MO} MB free."))
    L = [x for x in L if x[4]]; dire(T(f"{sum(x[2] for x in L)//MO} Mo à télécharger. Tu peux arrêter et relancer quand tu veux.", f"{sum(x[2] for x in L)//MO} MB to download. You can stop and restart at any time."))
    dictee = essai_outils() if lib_prete() else None                                   # Windows accepte-t-il les outils ? Su avant les gros telechargements
    if L and "--sans-lecons" not in sys.argv: demander_place()                         # rien a telecharger : la derniere etape vient tout de suite, et regarde elle-meme
    eveille(True)
    for i, (_, nom, _, _, faire) in enumerate(L, 1):
        dire(f"[{i}/{len(L)}] {nom}"); faire()
        if dictee is None: dictee = essai_outils()                                     # les outils manquaient : ils sont toujours la premiere etape
    sys.path.insert(0, str(ICI/"appli"))
    try: import lien; lien.bureau(); ou = T("l'icône Torchon de ton bureau", "the Torchon icon on your desktop")
    except Exception: ou = "Torchon.bat"                                               # pas d'icone possible : le fichier fait la meme chose
    motifs()                                                                           # l'icone est deja la : arreter ici laisse un Torchon qui marche
    if "--sans-lecons" not in sys.argv: lecons()
    if dictee: dictee = essai_outils()                                                 # Visual C++ a pu etre installe pendant ce temps : on ne le reclame plus
    dire(); dire(T(f"C'est prêt. Double-clique sur {ou}.", f"Ready. Double-click {ou}.")); dictee and dire("\n"+dictee)

if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): s.reconfigure(errors="replace")                     # un accent que cette console ne sait pas ecrire n'arrete pas l'installation
    try:
        if sys.platform != "win32": raise Souci("Torchon : Windows only.")
        if "--verifier" in sys.argv: sys.exit(1 if verifier() else 0)
        installer()
    except Souci as e: dire(); dire(str(e)); sys.exit(1)
    except (OSError, http.client.HTTPException, zipfile.BadZipFile) as e: dire(); dire(panne(e)[1]); sys.exit(1)
    except KeyboardInterrupt: dire(); dire(T("Arrêté. Relance pour reprendre.", "Stopped. Run again to resume.")); sys.exit(1)
