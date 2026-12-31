"""L'oreille de Torchon : ecoute le micro et ecrit au fil de la voix. Tout se passe sur ce PC, aucun son n'est enregistre sur le disque ni envoye.
Programme a part : quand la dictee s'arrete, il s'arrete, et toute sa memoire est rendue.
Il parle par lignes : {"pret": 1} micro ouvert, {"n": force de la voix}, {"fixe": mots qui ne bougeront plus, "essai": les tout derniers}, {"fin": raison, et parfois "cause"}.
Il ecoute par lignes : « go » ouvre le micro (avec --attendre), « stop » arrete."""
import ctypes, json, queue, re, sys, threading, time, wave
from pathlib import Path
A = Path(__file__).resolve().parent; sys.path.insert(0, str(A/"lib")); O = A.parent/"modeles"/"oreille"
HZ = 16000; PAS = 800; PLANCHER = .0015; PAUSE = .6; RECUL = 1.2; ACCORD = .7; OUIE = 3.; DEBUT = 2.; SUITE = 5.; ABANDON = 12; MAXI = 300; PATIENCE = 8; RIEN_ECRIT = 20; MUET = 5          # secondes ; un paquet de son = 50 ms
def bloque():
    """Windows dit lui-meme si les programmes du bureau ont droit au micro. Sans reponse claire, non : un casque qui coupe le bruit de fond envoie aussi du vide exact entre les phrases."""
    import winreg as w
    for r in (w.HKEY_CURRENT_USER, w.HKEY_LOCAL_MACHINE):
        for f in ("", "\\NonPackaged"):
            try:
                with w.OpenKey(r, r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\microphone"+f) as c:
                    if w.QueryValueEx(c, "Value")[0] == "Deny": return True
            except OSError: pass
    return False
def sans_visual():
    """Vrai si Microsoft Visual C++ manque : le moteur d'ecoute ne s'ouvre pas sans lui. Un fichier present mais bloque par Windows est autre chose."""
    for n in ("msvcp140.dll", "msvcp140_1.dll"):
        try: ctypes.WinDLL(n)
        except OSError as e:
            if isinstance(e, FileNotFoundError) or getattr(e, "winerror", 0) == 126: return True
    return False
def dire(**d): print(json.dumps(d, ensure_ascii=False), flush=True)
class Micro:
    """Le micro par defaut de Windows. Il enregistre des le clic, meme si le moteur n'est pas encore pret : aucun mot n'est perdu."""
    class F(ctypes.Structure): _pack_ = 1; _fields_ = [("a", ctypes.c_uint16), ("c", ctypes.c_uint16), ("hz", ctypes.c_uint32), ("o", ctypes.c_uint32), ("b", ctypes.c_uint16), ("bits", ctypes.c_uint16), ("x", ctypes.c_uint16)]
    class H(ctypes.Structure): _fields_ = [("p", ctypes.c_void_p), ("l", ctypes.c_uint32), ("lu", ctypes.c_uint32), ("u", ctypes.c_size_t), ("f", ctypes.c_uint32), ("n", ctypes.c_uint32), ("s", ctypes.c_void_p), ("r", ctypes.c_size_t)]
    def __init__(s, q):
        s.w = ctypes.WinDLL("winmm"); s.h = ctypes.c_void_p(); s.q = q; s.on = True
        if not s.w.waveInGetNumDevs(): raise OSError("aucun")
        n = s.w.waveInOpen(ctypes.byref(s.h), 0xFFFFFFFF, ctypes.byref(Micro.F(1, 1, HZ, HZ*2, 2, 16, 0)), None, None, 0)
        if n: raise OSError("refus" if bloque() else "pris" if n == 4 else "panne")          # 4 : deja ouvert par un autre programme. « Windows bloque le micro » seulement si Windows le dit
        s.B = []
        for _ in range(100):
            t = ctypes.create_string_buffer(PAS*2); h = Micro.H(); h.p = ctypes.cast(t, ctypes.c_void_p); h.l = PAS*2; s.B.append((h, t)); s.w.waveInPrepareHeader(s.h, ctypes.byref(h), ctypes.sizeof(h)); s.w.waveInAddBuffer(s.h, ctypes.byref(h), ctypes.sizeof(h))
        s.w.waveInStart(s.h); s.t = threading.Thread(target=s.tourner, daemon=True); s.t.start()
    def tourner(s):
        i = 0
        while s.on:
            h, t = s.B[i]
            if h.f & 1: s.q.put(t.raw[:h.lu]); h.f &= ~1; s.w.waveInAddBuffer(s.h, ctypes.byref(h), ctypes.sizeof(h)); i = (i+1) % len(s.B)
            else: time.sleep(.01)
    def fermer(s): s.on = False; s.t.join(1); s.w.waveInReset(s.h); [s.w.waveInUnprepareHeader(s.h, ctypes.byref(h), ctypes.sizeof(h)) for h, _ in s.B]; s.w.waveInClose(s.h)
class Fichier:
    """Pour les essais : un fichier son joue a la vitesse de la voix."""
    def __init__(s, q, f): s.q = q; s.on = True; w = wave.open(f); assert w.getframerate() == HZ and w.getsampwidth() == 2; s.a = w.readframes(w.getnframes())+bytes(HZ*2*60); threading.Thread(target=s.tourner, daemon=True).start()
    def tourner(s):
        t = time.time()
        for i in range(0, len(s.a), PAS*2):
            if not s.on: return
            s.q.put(s.a[i:i+PAS*2]); time.sleep(max(0, t+(i/2+PAS)/HZ-time.time()))
    def fermer(s): s.on = False

SOUFFLES = {"", "yeah", "mm", "mmm", "mhm", "hm", "hmm", "uh", "um", "euh", "heu", "uhhuh"}
PONCT = 1.                                                                                  # petit coup de pouce a la ponctuation
GARDE = 4.                                                                                  # la phrase est en francais : les petits mots anglais coutent plus cher, et l'inverse
MOTS_EN = "and the of you your that this with have they what is are was And The You But".split(); MOTS_FR = "et je que les une pour est pas dans vous le la des ce qui avec Et Je Les Pour".split()
norme = lambda m: re.sub(r"[^\w']", "", m.lower())
NOMS = [(re.compile(m, re.I), v) for m, v in ((r"\b(?:chat?|tchat)[ -]?(?:g|gé|j|j'ai|jé)[ .-]?p[ée]?[ .-]?t[ée]?\b", "ChatGPT"), (r"\b(?:g|git|gite|guit)[ -](?:t+ube|hub|eub|teub)\b", "GitHub"), (r"\bm(?:o[tck]|oque)[ -](?:coupe|up)\b", "mockup"), (r"\btik[ -]tok\b", "TikTok"), (r"\byoutube\b", "YouTube"),
    (r"\bjtube\b", "GitHub"), (r"\bt[iy]pe?[ -]?script\b", "TypeScript"), (r"\bjava[ -]?script\b", "JavaScript"), (r"\b(?:supa|super)base\b", "Supabase"), (r"\bvers[ae]l\b", "Vercel"), (r"\bcloud code\b", "Claude Code"), (r"\b(front|back)-end\b", r"\1end"), (r"\bdata store\b", "datastore"))]      # noms que le moteur ecrit comme il les entend
EN = re.compile(r"(?i)\b(?:the|and|of|to|is|it|that|this|you|my|we|with|have|for|was|are|can|want|i'm|i)\b")
QUESTION = re.compile(r"""(?i)^(?:(?:oui|non|ok|okay|bonjour|salut|et|mais|donc|alors|euh|du coup|sinon|hey|hi|so|and|but|well|um|uh|claude)[, ]+)*(?:(?:qu['’])?est-ce (?:que?\b|qu['’])|pourquoi\b|comment (?:on|je|tu|ça|est|faire|se|peut|puis)\b|combien (?:de|ça|coûte)\b|(?:peux|pourrais|veux|as|es|sais|penses|crois)-tu\b|(?:pouvez|pourriez|avez|êtes|savez|voulez)-vous\b|(?:peut|doit|a|est|y a)-(?:t-)?(?:on|il|elle)\b|quel(?:le)?s? (?:est|sont)\b|où (?:est|sont)\b|(?:can|could|would|will|do|did|have|are|should) (?:you|we|i|they)\b|(?:is|does|did|was|can|will) (?:it|there|this|that|he|she)\b|are there\b|why (?:is|are|do|does|did|not|can)|how (?:do|does|can|much|many|is|are|should|would)\b|what(?:'s| is| are| do| does| did| should| if)\b|where (?:is|are|do|can)\b)""")
DANS_LE_DOUTE = "0909070909"                                                                   # le temps de savant(), ces mots-la sont colles : ils ne se lisent plus comme un nom
VRAIS = [re.compile(m, re.I) for m in (r"(?<=\b(?:le|ce) )chat j['’]ai pété(?= (?:(?:sa|son|ses) (?:gamelle|bol|panier|cage|litière|griffoir|collier|croquettes)|un câble|les plombs)\b)", r"(?<=\bmon )chat j['’]ai pété(?= (?:(?:sa|son|ses) (?:gamelle|bol|panier|cage|litière|griffoir|collier|croquettes)|un câble|les plombs)\b)",
    r"\bmot coupe(?= (?:l[ea]s?|mon|ma|mes|ton|ta|tes|son|sa|ses|notre|votre|cette) (?!semaine|nuit|fois|plus)(?:[\w'’-]+ ){1,5}en (?:deux|trois|quatre|plusieurs)\b(?! (?:versions?|formats?|couleurs?|tailles?|jours?|heures?|langues?|exemplaires?)))", r"\bmot coupe(?= par le mot\b| est (?:mal|bien) (?:écrit|orthographié)\b)",
    r"(?<=\bour )cloud code(?= (?:runs? on|is (?:written|hosted))\b)", r"(?<=\b(?:their|notre) )cloud code(?= (?:runs? on|tourne sur|is (?:written|hosted)|est (?:écrit|hébergé))\b)", r"(?<=\bdeploy our )cloud code(?= (?:to|on)\b)", r"(?<=\bdéployer notre )cloud code(?= (?:sur|chez)\b)")]      # de vrais mots, sans aucun doute possible ; partout ailleurs, c'est la marque
FR = re.compile(r"(?i)\b(?:je|j'|le|la|les|un|une|des|et|que|qui|pour|c'est|est|pas|avec|mon|ma|dans|tu|il|on|oui|bonjour|en|fait)\b|j'")
SUJET = r"(?:(?:je|tu|il|elle|on|nous|vous|ils|elles) |j['’]|c['’](?:est|était) |(?:i|he|she|we|they|you) |i['’](?:m|ve|d|ll) )"
DEBUT_P = re.compile(rf"(?i)^(?:(?:oui|non|ok|bonjour|salut|alors|donc|euh|et|mais|en fait|du coup|hi|hey|so|and|but|well)[, ]+)*{SUJET}"); SUITE_P = re.compile("(?i)^"+SUJET)
LIEN = re.compile(r"(?i)\b(?:quand|lorsque|lorsqu|dès que|comme|puisque|pendant que|tant que|when|while|because|once|as)\b|(?<!savoir )(?<!demande )(?<!sais pas )(?<!know )(?<!wonder )\b(?:si|s'il|if)\b")
_SUITE = r"(?:(?!(?:that|which|who|whose|whom|if|when|whether|where|because|and|or|but|so|since|while|how|why|what|think|believe|know|say|says|said|feel|guess|sure|true|possible|normal|check|show|prove|make|mean|assume|explain|tell|claim|call|que|qui|dont|où|si|quand|comment|pourquoi|quel|quelle|lequel|laquelle|parce|et|ou|mais|car|sait|sais|savoir|dit|dis|dire|pense|penses|crois|croit|trouves|trouve|aussi|toujours|encore|nous|vous|lui|me|ne)\b)[\w'’-]+[ ])"
AFFIRME = re.compile(rf"""(?ix)^(?:
      (?:what(?:['’]s|[ ](?:is|are|do|does|did))|how[ ](?:do|does|can|are)|where[ ](?:is|are|do)|why[ ](?:is|are|do|does|did)|is[ ]there|is[ ]it(?=[ ]\w+[ ]is\b)|does[ ]it|will[ ]it)[ ]{_SUITE}{{1,6}}(?<!\bthis[ ])(?<!\bthat[ ])(?<!\bit[ ])(?<!\bthere[ ])(?<!\bhe[ ])(?<!\bshe[ ])(?<!\bi[ ])(?:is|was)[ ](?:the|a|an|my|her|his|their)[ ](?:\w+[ ])?(?:title|name|slogan|topic|song|poem|show|series|hit)\b(?![ ]of[.])
    | how[ ]are[ ]you[ ]is[ ]the[ ]first\b
    | what(?:['’]s|[ ]is|[ ]does[ ]not|[ ]doesn['’]t|[ ]should)[ ](?!(?:the|an?|it|this|that|these|those|he|she|there|they|we|you|i|wrong|my|your|his|her|our|their|one|every\w+|some\w+|any\w+)\b)\w+(?:[ ]to[ ]\w+|[ ]here)?[ ]is[ ](?:that|the|an?|not|patience)\b
    | what[ ]is[ ](?:written|said|shown|printed)[ ]{_SUITE}{{1,6}}(?:must[ ]stay|must[ ]be|should[ ]stay|stays[ ]in)\b
    | (?:quel(?:le)?s?[ ](?:est|sont)|où[ ](?:est|sont)|comment[ ](?:faire|on|je|tu)|pourquoi[ ](?:pas|tant|il|elle|on|tu|je)|combien[ ]ça(?=[ ]\w+[ ]est\b))[ ]{_SUITE}{{1,6}}(?:est|reste)[ ](?:le|la|un|une)[ ](?:titre|nom|sujet|thème|chanson|rubrique|mystère|(?:première|dernière)[ ](?:question|phrase))\b
    | pourquoi[ ](?:il|elle|on|tu|je)[ ]\w+[ ]n['’]est[ ]pas[ ]important\b
    | comment[ ](?:on|je|tu)[ ][\w'’]+[ ]dépend[ ]d
    | (?:pourquoi|comment|combien|quel(?:le)?s?|what|why|how|where)\b[^,]*,[ ](?:je[ ](?:le[ ]sais|l['’]explique|ne[ ]compte[ ]plus)|c['’]est[ ](?:ce[ ]que[ ]je|la[ ]question|à[ ]toi[ ]de[ ](?:me[ ])?(?:le[ ])?(?:dire|choisir|voir))|ça[ ](?:m['’]est[ ]égal|dépend[ ]de)|that[ ](?:is|was)[ ](?:the[ ](?:slogan|title)|my[ ]first[ ]thought))\b)""")      # commence comme une question, mais n'en est surement pas une : « What is missing is a button », « Pourquoi il plante, je le sais ». Au moindre doute, le « ? » reste
question = lambda p: bool(QUESTION.match(p)) and not AFFIRME.match(p)
def phrases(t):
    """Deux phrases completes collees par une virgule : « je pars bientot a l'etranger, j'aurais voulu savoir... ». La virgule devient un point."""
    M = re.split(r"(, |(?<=[.!?…]) )", t); r = cour = M[0]
    for sep, x in zip(M[1::2], M[2::2]):
        if sep == ", " and SUITE_P.match(x) and DEBUT_P.match(cour.strip()) and len(re.findall(r"[\w'’]+", cour)) >= 4 and len(x.split()) >= 4 and not LIEN.search(cour): r += ". "+x[0].upper()+x[1:]; cour = x
        elif sep == ", ": r += sep+x; cour += sep+x
        else: r += sep+x; cour = x
    return r
_P = None
def savant(t):
    """Les noms techniques que le moteur ecrit de travers (cerveau/parler.py). Un souci ici ne coupe jamais la dictee."""
    global _P
    try:
        if _P is None: sys.path.insert(1, str(A.parent/"cerveau")); import parler; _P = parler
        return _P.corriger(t)
    except Exception: return t
def propre(t):
    """Rien n'est retire : hesitations, repetitions et faux departs restent. Seules la mise en forme et l'orthographe du son « euh » changent."""
    if len(FR.findall(t)) >= 2: t = re.sub(r"\b([Uu])(?:h|m)\b", lambda m: "Euh" if m.group(1) == "U" else "euh", t)                      # le moteur l'ecrit parfois a l'anglaise
    t = re.sub(r"(^|[.!?…,] )([Ee])ux non(?=-attends?\b| attends, (?!(?:je|j['’]|tu|ils?|elles?|on|nous|vous|c['’]|laisse|demain)\b))", lambda m: m[1]+("Euh non" if m[2] == "E" else "euh non"), t); t = re.sub(r"\b([Nn])on-attends?\b", r"\1on attends", t)      # « euh non attends » : un changement d'avis, le cerveau doit le reconnaitre. « Eux non, attends ma reponse » ne bouge pas
    t = re.sub(r"(?<=[\w,]) (Qui|Que|Quand|Pendant|Avec|Pour|Dans|De|Des|Du|La|Le|Les|Un|Une|Si|Comme|Parce|Où|À|Sur|Sans|Ou|Ça) (?=[a-zà-ÿ])", lambda m: m.group(0).lower(), t)     # majuscule sans point avant : une respiration
    t = re.sub(r", (J'|J’|Je |Oui |Non |Bonjour |Et |Mais |Donc |Alors |Il |Elle |On |C'|Que |Qui |Pour |Avec |Dans )", lambda m: m.group(0).lower(), t)      # pas de majuscule apres une virgule
    t = re.sub(r"(\w) (?=(?:Il(?! (?!(?:Est|A|Y|Faut|Va|Doit|Fait|Me|Se|Ne|Veut|Peut)\b)[A-ZÀ-Ý])|Elle|On|Je|Et|Mais|Donc|Alors|Ensuite|Après|Puis|Merci) |J['’]|C['’]est )", r"\1. ", t)                       # une phrase commence : il manquait le point ; « Il Forno » est un nom
    fr = len(FR.findall(t)) >= 2
    t = phrases(t)
    if fr: t = re.sub(r"\b([Ii])n fact\b", lambda m: m[0] if re.search(r"(?i)\b(?:(?:le|du|au) mot|l['’]expression|comment on (?:dit|traduit)|entre) $", t[max(0, m.start()-22):m.start()]) or re.match(r"(?i) (?:et|ou) (?:actually|however|indeed)\b| est une expression\b| au lieu de\b", t[m.end():]) else ("E" if m[1] == "I" else "e")+"n fait", t)      # le moteur traduit parfois au lieu d'ecrire ; cite comme un mot, il reste
    for m in VRAIS: t = m.sub(lambda x: x[0].replace(" ", DANS_LE_DOUTE), t)
    for m, v in NOMS: t = m.sub(v, t)
    t = re.sub(rf"(?<=[^\W\d_]){DANS_LE_DOUTE}(?=[^\W\d_])", " ", savant(t))
    t = re.sub(r"[^.!?…]+\.(?!\w)", lambda m: m.group(0)[:-1]+"?" if question(m.group(0).strip()) else m.group(0), t)                 # une question se termine par « ? »
    t = re.sub(r"\s*[.…]*\s*\?", " ?" if fr else "?", t); t = re.sub(r"([.!?…])\s+(?:,|\.(?!\w))", r"\1", t)                      # une ponctuation toute seule apres une autre
    t = re.sub(r"\s+", " ", t).strip(" ,"); t = re.sub(r"\s+(,|\.(?!\w))|(?<=\d)\s+(\.)(?=\d)", lambda m: m[1] or m[2], t); return t[:1].upper()+t[1:] if t else ""
def preparer():
    """Une seule fois par PC : le moteur est range sur le disque deja optimise. Il s'ouvre ensuite en une demi-seconde au lieu de cinq."""
    import msvcrt, time; R = O/"rapide"
    with open(O/"rapide.cle", "a+b") as c:                                                 # un verrou que Windows rend quand le programme meurt : fermer puis rouvrir la fenetre pendant ce rangement ne casse plus la dictee
        while True:
            try: c.seek(0); msvcrt.locking(c.fileno(), msvcrt.LK_NBLCK, 1); break
            except OSError: time.sleep(.3)
        try: return _preparer(R)
        finally: c.seek(0); msvcrt.locking(c.fileno(), msvcrt.LK_UNLCK, 1)
def _preparer(R):
    if (R/"fait").exists() and all((R/n).exists() for n in ("encoder-model.int8.onnx", "decoder_joint-model.int8.onnx", "config.json", "vocab.txt", "nemo128.onnx")): return R
    import onnxruntime as rt, shutil; rt.set_default_logger_severity(4); rt.disable_telemetry_events(); shutil.rmtree(R, ignore_errors=True); R.mkdir(exist_ok=True)
    for n in ("encoder-model.int8", "decoder_joint-model.int8"):
        o = rt.SessionOptions(); o.optimized_model_filepath = str(R/(n+".onnx")); o.add_session_config_entry("session.optimized_model_external_initializers_file_name", n+".bin"); o.add_session_config_entry("session.optimized_model_external_initializers_min_size_in_bytes", "1024"); rt.InferenceSession(str(O/(n+".onnx")), o, providers=["CPUExecutionProvider"])
    for n in ("config.json", "vocab.txt", "nemo128.onnx"): shutil.copy(O/n, R/n)
    (R/"fait").write_text("ok"); return R
def appris():
    """Les noms que la personne ecrit elle-meme souvent (commun.apprendre)."""
    try: return [m for m, n in json.loads((A/"donnees"/"appris.json").read_text(encoding="utf8")).items() if n >= 2]
    except (OSError, ValueError): return []
def lexique(vocab, mots, debut=DEBUT, suite=SUITE):
    """Les mots a reconnaitre en priorite (mots.txt). Le moteur ecrit par morceaux : un morceau qui mene a l'un de ces mots recoit un petit coup de pouce, plus fort une fois le mot commence."""
    import numpy as np
    V = [(i, t.replace("▁", " ")) for i, t in vocab.items()]; M = {w.lower() for w in mots}; P = {w[:k] for w in M for k in range(1, len(w)+1)}; memoire = {}
    D = [(i, debut) for i, t in V if t[:1] == " " and len(t) > 3 and t[1:].lower() in P]
    def aide(prec):
        w = ""
        for i in reversed(prec[-12:]):
            t = vocab[i].replace("▁", " "); w = t+w
            if t[:1] == " ": break
        w = w.strip().lower()
        if w not in memoire:
            L = D+([(i, suite) for i, t in V if t[:1] != " " and t.strip() and w+t.lower() in P] if len(w) > 1 and w in P else []); memoire[w] = np.array([i for i, _ in L], int), np.array([b for _, b in L], "f4")
        return memoire[w]
    return aide
def moteur():
    """Rend une fonction : son -> [(mot, debut, fin)], en secondes."""
    import onnxruntime as rt, onnx_asr; rt.set_default_logger_severity(4); rt.disable_telemetry_events(); R = preparer()
    o = rt.SessionOptions(); o.intra_op_num_threads = 4; o.enable_cpu_mem_arena = False; o.graph_optimization_level = rt.GraphOptimizationLevel.ORT_DISABLE_ALL
    o.add_session_config_entry("session.prepack.enable_parallel", "1"); o.add_session_config_entry("session.intra_op.allow_spinning", "0")
    import numpy as np
    m = onnx_asr.load_model("nemo-parakeet-tdt-0.6b-v3", R, quantization="int8", sess_options=o, providers=["CPUExecutionProvider"]).with_timestamps()
    d0 = m.asr._decode; vide = m.asr._blank_idx; petits = [i for i, t in m.asr._vocab.items() if t.replace("▁", " ").lower() in (" euh", " uh", " um", " hm", " hum", " ah", " oh")]
    N = {t: i for i, t in m.asr._vocab.items()}; signes = np.array([N[t] for t in (",", ".", "?") if t in N], int); garde = {l: np.array([N[p+w] for w in L for p in ("▁", " ") if p+w in N], int) for l, L in (("fr", MOTS_EN), ("en", MOTS_FR))}
    aide = lexique(m.asr._vocab, [w for f in (A/"mots.txt", A/"donnees"/"mots.txt") if f.exists() for w in f.read_text(encoding="utf8").split()]+appris())
    def decode(*a):
        p, d, e = d0(*a); p = p.copy(); p[vide] -= OUIE; p[petits] += 2; p[signes] += PONCT
        i, b = aide(a[0]); p[i] += b
        if mots.langue: p[garde[mots.langue]] -= GARDE
        return p, d, e                                 # le moteur prefere se taire quand il hesite : on l'oblige a ecrire aussi les petits sons
    m.asr._decode = decode
    def mots(a):
        r = m.recognize(a, sample_rate=HZ); L = []
        mots.doute = {}
        for t, d, f, c in zip(r.tokens or [], r.timestamps or [], r.end_timestamps or r.timestamps or [], r.logprobs or [0.]*len(r.tokens or [])):
            t = t.replace("▁", " ")
            if t.startswith(" ") or not L: L.append([t.strip(), d, f]); mots.doute[d] = c
            else: mots.doute[L[-1][1]] += c; L[-1][0] += t; L[-1][2] = f if re.search(r"\w", t) else L[-1][2]
        return [tuple(x) for x in L if x[0]]
    mots.langue = None; return mots
def parle(a, seuil=.0015):
    """Vrai si le son a une hauteur quelque part, comme une voix. Un souffle dans le micro n'en a pas."""
    import numpy as np
    for i in range(0, len(a)-640, 640):
        f = a[i:i+640]-a[i:i+640].mean()
        if (f*f).mean() > seuil*seuil and np.correlate(f, f, "full")[679:906].max() > .5*(f*f).sum(): return True
    return False
ECART = 1.8; FORT = 3.2                                                                    # le niveleur, en logarithme : d'une phrase a l'autre, une voix normale varie de x5 au plus (mesure : 29 voix), un cri et un murmure de x55 ; rien ne change sous x6, correction complete a partir de x12, de x25 au plus
def hauteur(f):
    """Vrai si ce paquet de 50 ms a une hauteur de voix (70 a 400 Hz) : un ventilateur ou un souffle n'en a pas."""
    import numpy as np
    if len(f) < 640: return False
    f = f-f.mean(); X = np.fft.rfft(f, 2048); c = np.fft.irfft(X.real**2+X.imag**2)[:len(f)]; return bool(c[0] > 1e-9 and c[40:229].max() > .45*c[0])
class Fil:
    """Le texte au fil de la voix. Un mot est fige quand les lectures des dernieres 0,7 s sont d'accord et que la voix est plus loin d'une bonne seconde. A la premiere pause, seules les 4 dernieres secondes sont relues une fois ; plus vieux, un mot ne change plus jamais.
    Le son deja ecrit est jete, sauf un court passe qui sert de contexte : la lecture reste rapide, meme apres cinq minutes."""
    def __init__(s, mots):
        import numpy as np; s.np = np; s.mots = mots; s.S = np.zeros(0, "f4"); s.F = []; s.R = []; s.Q = []; s.H = []; s.b0 = 0.; s.fige = []; s.t = 0.; s.avant = []; s.essai = []; s.vu = s.mur = 0.; s.plein = 11.; s.contexte = 4.; s.seuil = PLANCHER; s.haut = 0.; s.clos = True; s.brut = 0.; s.cru = {}
    @property
    def now(s): return s.b0+len(s.S)/HZ
    def ajouter(s, L):
        np = s.np; x = np.concatenate(L); s.S = np.concatenate([s.S, x]); f = [float(np.sqrt(np.mean(y*y))) if len(y) else 0. for y in L]; s.F += f; h = [hauteur(y) for y in L]; s.H += h; s.haut = max(s.haut, *f)
        s.R = (s.R+[r for r, y in zip(f, h) if not y])[-120:]                          # le bruit de la piece se mesure entre les mots : pendant un cri, il montait avec la voix, et la phrase calme d'apres passait pour du silence
        s.Q = (s.Q+f)[-160:]; sol = min(float(np.percentile(s.Q, 15)), float(np.percentile(s.R, 20)) if len(s.R) > 9 else 0.)
        s.seuil = min(max(sol*3, PLANCHER if s.haut < PLANCHER else min(PLANCHER, max(.0004, s.haut*.1, sol*4))), .02)       # micro faible : le seuil descend une fois qu'une voix a ete entendue
        s.brut = max(s.brut, float(np.abs(x).max(initial=0)))                                # reste a zero si Windows ne donne que du vide : « micro muet »
        return max(f) > s.seuil, float(np.clip(np.log(max(f[-1], 1e-6)/s.seuil*1.4)/np.log(30), 0, 1))
    def couper(s, t):
        n = max(0, min(len(s.S), int((t-s.b0)*HZ)//PAS*PAS)); s.S = s.S[n:]; s.F = s.F[n//PAS:]; s.H = s.H[n//PAS:]; s.b0 += n/HZ
    def niveler(s):
        """Un cri, puis un murmure : tout est ramene au meme volume avant la lecture, comme un ingenieur du son qui suit la voix. Le moteur juge le volume sur tout le passage : a cote d'un cri, une phrase basse lui paraissait vide."""
        np = s.np; F = np.array(s.F, "f4"); n = len(F); H = np.array(s.H, bool) & (F > s.seuil*1.5)                                          # seuls comptent les sons qui ont une hauteur : un souffle ou le bruit de la ligne n'est pas une voix basse
        if H.sum() < 8 or len(s.S) < n*PAS//2: return s.S
        fort = lambda w: np.lib.stride_tricks.sliding_window_view(np.pad(F*H, w), 2*w+1).max(1)
        a, b = np.percentile(fort(16)[H], (10, 90)); k = min(1., max(0., float(np.log(b/a))-ECART)/.7)                                              # une voix qui varie normalement, meme en colere, n'est pas touchee ; au-dela, tout est ramene au meme volume
        if not k: return s.S
        E = fort(6); v = E > 0; i = np.arange(n); g = -np.log(np.maximum(E, 1e-6)); g = (g-np.median(g[v]))*k
        g = np.interp(i, i[v], np.clip(g[v], -FORT, FORT))                                                                              # dans les silences, l'aide passe doucement d'une voix a l'autre
        g = np.convolve(np.pad(g, 3, "edge"), np.ones(7)/7, "valid"); return (s.S*np.exp(np.interp(np.arange(len(s.S)), (i+.5)*PAS, g))).astype("f4")
    def lire(s, depuis=None):
        depuis = s.t if depuis is None else depuis; d = " ".join(x[0] for x in s.fige[-25:]); f, e = len(FR.findall(d)), len(EN.findall(d)); s.mots.langue = "fr" if f >= 3 and f > 2*e else "en" if e >= 3 and e > 2*f else None
        t = time.time(); L = [(m, d+s.b0, f+s.b0) for m, d, f in s.mots(s.niveler())]; n = len(s.S)/HZ
        if n > 3: s.plein += (min(14., max(7., n/max(.001, time.time()-t)))-s.plein)*.3; s.contexte = s.plein*.36               # une relecture dure au plus une seconde : le passage garde s'adapte a la vitesse du PC
        for j in range(len(s.fige)-1, -1, -1):                                                                        # les mots figes ne bougent plus, mais leur ponctuation profite de la suite de la phrase
            m, d, f = s.fige[j]
            if d < s.b0+1: break
            x = min((x for x in L if norme(x[0]) == norme(m) and abs(x[1]-d) < .25 and x[2] < s.now-.8), key=lambda x: abs(x[1]-d), default=None)
            if x: a, b = m.rstrip(".,?!…"), x[0].rstrip(".,?!…"); s.fige[j] = ((a if sum(map(str.isupper, a)) > sum(map(str.isupper, b)) else b)+x[0][len(b):], d, f)
        g = s.fige[-1] if s.fige else None; i = min((i for i, x in enumerate(L) if g and norme(x[0]) == norme(g[0]) and abs(x[1]-g[1]) < .35), key=lambda i: abs(L[i][1]-g[1]), default=None)
        N = L[i+1:] if i is not None else [x for x in L if (x[1]+x[2])/2 > depuis+.02]                              # on reprend juste apres le dernier mot fige : ni trou, ni doublon
        D = getattr(s.mots, "doute", {})
        if N and D and sum(D.get(min(D, key=lambda k: abs(k-d+s.b0)), 0) for _, d, _ in N)/len(N) < -.5 and not parle(s.S[max(0, int((depuis-s.b0)*HZ)):], s.seuil): N = []      # un souffle que le moteur prend pour des mots
        return N
    def figer(s, N):
        for m, d, f in N:
            if s.fige and s.fige[-1][0][-1] in ".?!" and m[0].islower() and not s.fige[-1][0].endswith("..."): s.fige[-1] = (s.fige[-1][0][:-1], *s.fige[-1][1:])     # la phrase continuait : le point etait une simple respiration
            s.fige.append((m, d, f)); s.t = max(s.t, f)
    def relire(s):
        """A la pause : les dernieres secondes (4 au plus) sont relues avec tout leur contexte. C'est la derniere fois qu'elle peut changer. Sur un PC lent, on remonte jusqu'au dernier mot fige : sinon le debut serait perdu."""
        d = min(max(s.mur, s.b0+1 if s.b0 else 0, s.now-4.5), s.t); g = [x for x in s.fige if (x[1]+x[2])/2 <= d+.02]; v = s.fige; s.fige = g; N = s.lire(d)
        P = [x for x in v if (x[1]+x[2])/2 > d+.02]                                       # deja figes a l'ecran, et relus
        if P and sum(s.cru.get(x[1], 0) for x in P)/len(P) < (-1.2 if len(P) <= 2 else -.8): P = []      # le moteur n'y croyait deja pas en les ecrivant : musique, ronflement. Seuls les mots auxquels il a cru sont gardes
        souffle = bool(N) and all(norme(x[0]) in SOUFFLES for x in N) and sum(f > s.seuil*2 for f in s.F[max(0, int((d-s.b0)/PAS*HZ)):]) < 5         # moins d'un quart de seconde, tres faible : un souffle, pas une voix
        D = getattr(s.mots, "doute", {})
        c = sum(D.get(min(D, key=lambda k: abs(k-x[1]+s.b0)), 0) for x in N)/len(N) if N and D else 0
        if not souffle and c >= (-1.2 if len(N) <= 2 else -.8) and N and len(N)*2 >= len(P): s.figer(N); return
        if not N: s.fige = v; return
        if not P: return                                                 # un bruit isole, et le moteur n'y croit pas lui-meme
        s.fige = g+P; a = P[-1]                                          # une relecture douteuse n'efface jamais un mot deja ecrit ; elle peut seulement ajouter la suite, si une voix s'y entend
        i = min((i for i, x in enumerate(N) if norme(x[0]) == norme(a[0]) and abs(x[1]-a[1]) < .35), key=lambda i: abs(N[i][1]-a[1]), default=None)
        N = [] if souffle else N[i+1:] if i is not None else [x for x in N if (x[1]+x[2])/2 > a[2]+.02]
        if N and parle(s.S[max(0, int((N[0][1]-s.b0)*HZ)):], s.seuil): s.figer(N)
    def tour(s, fin=False):
        """Relit si c'est utile. Vrai si le texte montre a change."""
        voix = [i for i, r in enumerate(s.F) if r > s.seuil and s.b0+i*PAS/HZ > s.t-.05]; n = len(s.F)
        if not voix:
            if not fin and s.now-s.t > 2: s.couper(s.now-.4); s.t = max(s.t, s.b0); s.avant = []                      # silence : on oublie le passe
            if s.essai: s.essai = []; return True
            return False
        calme = (n-1-voix[-1])*PAS/HZ
        if len(voix) < 4 and calme >= PAUSE and not s.avant:                                                         # un claquement, un souffle : pas une voix
            s.t = s.mur = s.now-calme+.1; return False
        if fin or calme >= PAUSE:
            if fin: s.S = s.np.concatenate([s.S, s.np.zeros(HZ*3//10, "f4")]); s.F += [0.]*6; s.H += [False]*6
            s.relire(); s.avant = []; s.essai = []; s.t = s.mur = max(s.t, s.now-calme+.1 if not fin else s.now); s.couper(s.t-s.contexte); s.vu = s.now
            return True
        if s.now-s.vu < .4: return False
        s.vu = s.now; N = s.lire(); ok = [x for x in s.avant if x[0] <= s.now-ACCORD][-1:]+[x for x in s.avant if x[0] > s.now-ACCORD]; k = 0
        if ok and ok[0][0] <= s.now-ACCORD and s.now-max(s.b0, s.b0+voix[0]*PAS/HZ-(s.contexte if s.fige else 0)) > 2:
            while k < len(N)-1 and N[k][2] < s.now-RECUL and all(k < len(h) and norme(N[k][0]) == norme(h[k]) for _, h in ok): k += 1
        if s.now-s.b0 > s.plein+4: k = max(k, sum(x[2] < s.now-1.2 for x in N))                                          # garde-fou : la lecture ne doit jamais s'allonger
        D = getattr(s.mots, "doute", {})
        for x in N[:k] if D else (): s.cru[x[1]] = D[min(D, key=lambda c: abs(c-x[1]+s.b0))]
        s.figer(N[:k]); s.avant = [(t, h[k:]) for t, h in ok]+[(s.now, [x[0] for x in N[k:]])]; s.essai = [x[0] for x in N[k:]]
        if s.now-s.b0 > s.plein and s.t-s.contexte > s.b0: s.couper(s.t-s.contexte)
        return True
    def texte(s, fin=False):
        a = " ".join(x[0] for x in s.fige)
        if fin and len(s.fige) > 2 and re.search(r"\w,?$", a): a = a.rstrip(",")+"."                                    # la derniere phrase se termine aussi
        a = propre(a); e = re.sub(r"[.…,]+$", "", " ".join(s.essai))
        if a and len(FR.findall(a)) >= 2: e = re.sub(r"\bu[hm]\b", "euh", e)
        if e and a and a[-1] in ".?!" and e[0].islower(): a = a[:-1]
        return a, e if a else e[:1].upper()+e[1:]
def ecrire():
    """Le moteur, dans son propre programme : le son arrive par l'entree, les lignes sortent. Fin de l'entree = on arrete."""
    q = queue.Queue(); stop = threading.Event(); lu = {}
    def son_recu():
        while b := sys.stdin.buffer.read(PAS*2): q.put(b)
        stop.set()
    threading.Thread(target=son_recu, daemon=True).start()
    try: f = Fil(moteur())
    except Exception as e: print(repr(e), file=sys.stderr); dire(fin="moteur", **({"cause": "visual"} if sans_visual() else {})); return
    import numpy as np
    parole = time.time(); recu = 0; raison = "stop"; dernier = 0; dit = ""; mot = 0.; ferme = None; son = lambda b: np.frombuffer(b[:len(b)//2*2], "<i2").astype("f4")/32768
    while True:
        try: L = [son(q.get(timeout=.1))]
        except queue.Empty: L = []
        while not q.empty(): L.append(son(q.get()))
        now = time.time()
        if L:
            recu += len(L); v, n = f.ajouter(L); parole = now if v or recu == len(L) else parole
            if now-dernier > .07: dernier = now; dire(n=round(n, 2))
        if stop.is_set():
            if q.empty(): break
            continue
        if not recu: parole = now; continue                                              # pret, mais le micro n'est pas encore ouvert
        if recu == len(L): mot = f.now                                                    # le moteur a pu mettre plus de vingt secondes a s'allumer : ce temps-la ne compte pas comme un silence
        if f.brut == 0 and recu*PAS/HZ > 2.5:
            if ferme is None: ferme = bloque()
            if ferme: raison = "micro muet"; break                                        # Windows donne du vide quand l'acces au micro est coupe
        if now-parole > ABANDON: raison = "silence" if f.brut else "micro vide"; break
        if recu*PAS/HZ > MAXI: raison = "long"; break
        if f.tour():
            a, e = f.texte(); dire(fixe=a, essai=e)
            if a+e != dit: dit = a+e; mot = f.now
        if f.now-mot > RIEN_ECRIT: raison = "silence"; break                              # piece bruyante : le bruit passe pour une voix, mais plus aucun mot n'arrive. Sinon le micro restait ouvert cinq minutes
    if recu: f.tour(True)
    a, e = f.texte(True); dire(fixe=a, essai=""); dire(fin=raison)
PANNES = {"aucun": {"fin": "aucun micro"}, "refus": {"fin": "micro refuse"}, "pris": {"fin": "micro refuse", "cause": "pris"}, "panne": {"fin": "micro refuse", "cause": "panne"}}      # la cause precise la raison, la page choisit ses mots
def main():
    """Le micro : tres leger, il s'ouvre tout de suite, meme pendant que le moteur se charge a cote."""
    import subprocess
    q = queue.Queue(); stop = threading.Event(); go = threading.Event()
    if "--attendre" not in sys.argv: go.set()
    p = subprocess.Popen([sys.executable, "-X", "utf8", __file__, "--moteur"], stdin=subprocess.PIPE, creationflags=0x08000000)
    def ordres():
        for l in sys.stdin:
            if l.strip() == "go": go.set()
            if l.strip() == "stop": break
        stop.set(); go.set()
    threading.Thread(target=ordres, daemon=True).start()
    if not go.wait(PATIENCE) or stop.is_set(): p.kill(); p.wait(); dire(fin="rien"); return
    try: src = Fichier(q, sys.argv[sys.argv.index("--fichier")+1]) if "--fichier" in sys.argv else Micro(q)
    except OSError as e: p.kill(); p.wait(); dire(**PANNES.get(str(e), PANNES["panne"])); return
    dire(pret=1); debut = time.time(); recu = vide = False
    try:
        while p.poll() is None and not stop.is_set():
            try: p.stdin.write(q.get(timeout=.05)); p.stdin.flush(); recu = True
            except queue.Empty:
                if not recu and time.time()-debut > MUET: vide = True; break              # le micro s'ouvre mais ne donne rien, pas meme du vide : la page attendrait pour toujours
        src.fermer()
        while not q.empty(): p.stdin.write(q.get())
        p.stdin.close()
    except OSError: src.fermer()
    p.wait()
    if vide: dire(fin="micro vide")                            # dit en dernier : c'est lui qui compte
if __name__ == "__main__":
    import os
    try: ecrire() if "--moteur" in sys.argv else main()
    finally: sys.stdout.flush(); sys.stderr.flush(); os._exit(0)                                                # sortie nette, sans attendre les fils de lecture
