"""Ce que Torchon comprend AVANT d'allumer une IA : mots rares, emotions, corrections, interdits, chiffres.
Du calcul simple et une lecture sur disque : presque pas de memoire, quelques millisecondes."""
import vite, re, sqlite3, threading, unicodedata
from ligature import lie
from functools import lru_cache, wraps
from pathlib import Path
R = Path(__file__).resolve().parent; DICO = R.parent/"dictionnaire"
import parler
from nombres import abrite, masquer
from abri import a_l_abri
RECENTS = dict(l.split("\t", 1) for l in (R/"recents.tsv").read_text(encoding="utf8").splitlines() if "\t" in l)

ABR = dict(l.split("\t", 1) for l in (R/"abreviations.tsv").read_text(encoding="utf8").splitlines() if "\t" in l)

class _Nu(dict):
    def __missing__(s, c): s[c] = "".join(k for k in unicodedata.normalize("NFD", chr(c)) if unicodedata.category(k) != "Mn"); return s[c]
_NU = _Nu({ord("’"): "'", ord("œ"): "oe", ord("æ"): "ae"})
@vite.garder(1024)
def cle(m): return m.lower().translate(_NU)                                              # sans accents ; une table apprise au fur et a mesure : cette fonction est appelee partout
FR = set("corrige traduis traduit fais mets ajoute ecris refais explique enleve repare montre aide comment pourquoi quoi c'etait t'as ces ses vous nous leur le la les un une des du de et est que qui pas pour dans je tu il elle on nous vous ils mon ma mes ton sur avec mais ou ca ce cette fait faire plus tout bien moi si en au aux c'est j'ai truc".split())
EN = set("fix write make explain please pls help translate add remove keep build how why does did about from at your our he she was will would could should finish the a an and is are to of in it that this for with my your you i not but on be do make want like just all can have get so if or me we they what when dont don't it's i'm".split())
@vite.retenir(256)
def langue(mots):
    e, f = sum(m in EN and m != "a" and not (m == "we" and i and mots[i-1] in ("ce", "le", "un", "du", "bon", "long", "par", "chaque", "pour")) for i, m in enumerate(mots)), sum(m in FR for m in mots)      # « a » est anglais, mais aussi « à » tape sans accent
    if abs(e-f) > 1 or len(mots) > 12 and e != f or not (DICO/"en.db").exists() or not (DICO/"fr.db").exists(): return "en" if e > f else "fr"
    b, c = (sqlite3.connect((DICO/x).as_uri()+"?mode=ro", uri=True) for x in ("en.db", "fr.db"))          # message tres court : les dictionnaires tranchent
    try: d = lambda q, m: q.execute("select 1 from m where cle=? limit 1", (m,)).fetchone() is not None; V = {m: (d(b, m), d(c, m)) for m in dict.fromkeys(mots) if len(m) > 1 and m not in ABR}; L = [V[m] for m in mots if m in V]
    finally: b.close(); c.close()
    n = sum(x and not y for x, y in L)-sum(y and not x for x, y in L)+(e-f)*.5; return "en" if n > 0 else "fr"
def melange(mots): return sum(m in EN for m in mots) >= 4 and sum(m in FR for m in mots) >= 4

FAMILLES = {  # mots normalises, sans accents
"colère": r"\b(enerve\w*|vener\w*|rage|saoul\w*|soul[ea]\w*|marre|ras le bol|insupportable|honteux|foutage|inadmissible|(?:pete|peter|pete[rz]) un (?:cable|plomb)|seum|plein le (?:cul|dos)|casse\w* les couilles|fait chier|mad|angry|pissed|furious|sick of|tired of|fed up|unacceptable|ridiculous)\b",
"déception": r"\b(nul\w*|decu\w*|dommage|bof|moche|degueu\w*|rate|flop|garbage|garbanzo|trash|awful|terrible|horrible|mid|disappoint\w*|pourri\w*)\b",
"urgence": r"\b(vite|urgent\w*|depech\w*|tout de suite|asap|hurry|right now|immediately|ce soir|demain matin|deadline|en retard)\b",
"inquiétude": r"\b(peur|stress\w*|angoiss\w*|inquiet\w*|panique\w*|help|scared|worried|afraid|j'espere)\b",
"tristesse": r"\b(triste|pleur\w*|deprim\w*|malheureu\w*|sad|crying|heartbroken)\b",
"doute": r"\b(je sais pas|jsp|jsais pas|peut[- ]etre|ptet|p'tet|pas sur|pas sure|j'hesite|maybe|not sure|idk|i guess)\b",
"enthousiasme": r"\b(genial\w*|incroyable\w*|j'adore|adore|kiff\w*|trop bien|magnifique|parfait|masterclass|love|amazing|awesome|insane|absolute cinema|lets go|let's go|hype)\b",
"humour": r"\b(mdr+|ptdr+|lol+|xd+|haha\w*|jpp|lmao|lmfao)\b",
"fatigue": r"\b(creve\w*|fatigu\w*|epuise\w*|flemme|exhausted|burn ?out|encore une fois|pour la (?:\d+|centieme|enieme)\w* fois|i already told|deja dit)\b"}
FAMILLES = {k: re.compile(v) for k, v in FAMILLES.items()}
APPUI = re.compile(r"\b(?:putains? d(?:e|es|u)|foutus?|foutue?s?|sacree?s?|fucking|fuckin|freaking|damn|goddamn|bloody)\b\s*(?:l[ae]s? |un[e]? |d'|the |a )?([\w'’-]+(?: [\w'’-]+){0,2})", re.I)
INTERDIT = re.compile(r"(?:\b(?:surtout pas|pas de|pas d'|sans|no (?=[a-z]{3,})(?!(?:jan|feb|mar|apr|may|jun|jul|aug|sept?|oct|nov|dec)[a-z]* \d|one\b|idea\b|problem\b|need\b|that\b|thats\b|this\b|actually\b|wait\b|its\b|they\b|you\b|the\b|and\b|but\b|just\b|not\b|make\b|matter\b|idk\b|yeah\b|really\b|clue\b|longer\b)|aucune?|jamais|arr[eê]te\w* de|don'?t|do not|never|without|no more|stop)\b[^.,;!?\n]{0,60}|\bn[e'’ ][^.,;!?\n]{1,25}?\b(?:pas|plus|jamais)\b[^.,;!?\n]{0,40}|(?<![\w'’])(?!(?:ou|marche|fonctionne|sais|crois|pense|pourquoi|c'est|est) pas\b)[\w'’]+ PAS\b[^.,;!?\n]{0,40}|\b(?:touche|change|met|mets|fait|fais|oublie|supprime|modifie|parle|previens|préviens)\w* pas\b[^.,;!?\n]{0,40})", re.I)
REVIREMENT = re.compile(r"\b(?:non (?:attends?|en fait|pardon)|enfin non|attends? non|en fait non|ou plut[oô]t|non plut[oô]t|finalement|laisse tomber|no wait|wait no|actually no|scratch that(?! (?:itch|surface|card|ticket)\b)|never ?mind|i mean)\b", re.I)
PRIORITE = re.compile(r"\b(?:surtout|le plus important|l'important|imp[ée]ratif\w*|absolument|ultra important|il faut absolument|especially|above all|most important|must)\b[^.;!?\n]{0,70}", re.I)
NOMBRE = re.compile(r"\d+(?:[.,:hH]\d+)*\s?(?:%|€|\$|[a-zA-Zµ°]{1,4}\b)?")
JAMAIS = set("beton a de des la le les du un une on en y ou et au ce se me te sa son sur si bien bon ben non oui ok site page texte photo video prix truc chose fait faire mets met pas plus tout mais moi toi gros grosse petit fort dur chaud frais lourd ca mega ultra and or the look like street streets game car cars app".split())
FORT = re.compile("argot|verlan|internet|vulgaire|insultant|onomatop")

def etirer(m):  # « ouaaaaa » -> « ouaa », « oua »
    return [m] + ([re.sub(r"(.)\1{2,}", r"\1\1", m), re.sub(r"(.)\1{2,}", r"\1", m)] if re.search(r"(.)\1\1", m) else [])

def definitions(texte, lang, maxi=6):
    M = re.findall(r"[a-z0-9]+(?:['-][a-z0-9]+)*", cle(texte)); S = []; pris = set()
    bases = [(l, sqlite3.connect((DICO/(l+'.db')).as_uri()+"?mode=ro", uri=True)) for l in (lang, "en" if lang == "fr" else "fr") if (DICO/(l+".db")).exists()]
    for _, b in bases: b.execute("pragma mmap_size=1073741824")                      # le fichier est lu en place, sans copie
    vu, debuts = {}, {}
    def lire(b, k):
        if (b, k) not in vu:                                                          # une expression : d'abord toutes celles qui commencent par ces deux mots, en une lecture ; presque toujours aucune
            d = " ".join(k.split(" ")[:2])
            if " " in k and (b, d) not in debuts: debuts[b, d] = {x for x, in b.execute("select cle from m where cle>=? and cle<?", (d, d+"\U0010ffff"))}
            vu[b, k] = [] if " " in k and k not in debuts[b, d] else b.execute("select mot,nature,registre,lemme,sens from m where cle=? limit 12", (k,)).fetchall()
        return vu[b, k]
    def lemme(b, m):
        for x in lire(b, m):
            if x[3]: return cle(x[3])
        return m
    try:
        for n in range(5, 0, -1):
            for i in range(len(M)-n+1):
                if pris & set(range(i, i+n)): continue
                g = M[i:i+n]; k = " ".join(g)
                if n == 1 and (k in JAMAIS or len(k) < 2 or k.isdigit()): continue
                trouve = RECENTS.get(k)
                if trouve: S.append((i, k, trouve)); pris |= set(range(i, i+n)); continue
                for j, (l, b) in enumerate(bases):
                    if n > 1:
                        essais = [k] + ([" ".join([lemme(b, g[0])]+g[1:])] +([p+k for p in ("en avoir ", "avoir ", "etre ", "faire ")]) if j == 0 else [])
                    else: essais = etirer(k)
                    L = next((r for e in essais for r in [lire(b, e)] if r), [])
                    if n == 1 and j == 1 and lire(bases[0][1], k): L = []       # mot deja connu dans la langue du message
                    if n == 1 and L and L[0][3]:                                  # forme conjuguee ou pluriel : voir le mot de base
                        L = lire(b, cle(L[0][3])) or L
                    if n == 1: L = [x for x in L if x[4].startswith("(") or "verlan" in x[2] or x[1] == "onomatopoeia"] if L and (L[0][4].startswith("(") or "verlan" in L[0][2] or L[0][1] in ("intj", "onomatopoeia") or any("verlan" in x[2] for x in L)) else []
                    else: L = [x for x in L if re.search("famil|argot|figur|express|vulg|ironi", x[2])]
                    if n == 1: L = [x for x in L if FORT.search(x[2])] if L and (FORT.search(L[0][2]) or any("verlan" in x[2] for x in L)) else []           # un mot seulement familier est deja connu de l'IA
                    elif n == 2: L = [x for x in L if re.search("argot|figur|express", x[2]) and "verb" in x[1]]
                    if n == 1 and j == 1: L = [x for x in L if len(k) > 3]
                    if L:
                        x = next((y for y in L if "verlan" in y[2]), L[0])
                        S.append((i, " ".join(M[i:i+n]), x[4].split(" ; ")[0].split(" — ")[0].split(" Note d")[0][:110] + (" [verlan]" if "verlan" in x[2] else ""))); pris |= set(range(i, i+n)); break
    finally:
        for _, b in bases: b.close()
    vus = {}; [vus.setdefault(k, d) for _, k, d in sorted(S)]
    return dict(list(vus.items())[:maxi])

@vite.garder(1024)
def cle1(x): return cle(x.replace("œ", "o").replace("Œ", "O").replace("æ", "a"))                # meme longueur que le texte, pour pouvoir y couper
ANG = {"pls", "plz", "thx", "u", "ur", "idk", "btw", "cuz", "bc", "rn", "gonna", "wanna", "gotta", "im", "ive", "dont", "doesnt", "cant", "wont", "isnt", "thats", "lemme", "gimme", "kinda", "tbh", "asap"}
_SMS = {"en": {**dict.fromkeys(("2nite", "2night", "2nyt"), "tonight"), **dict.fromkeys(("2moro", "2morow", "2morrow", "2mrw", "2mrow"), "tomorrow"), "2day": "today", "2gether": "together", **dict.fromkeys(("4ever", "4eva"), "forever"), "4got": "forgot", "4give": "forgive", "gr8": "great", "l8r": "later", "w8ing": "waiting", "str8": "straight"},
        "fr": {**dict.fromkeys(("2main", "2m1", "dem1"), "demain"), "a2main": "à demain", "a2m1": "à demain", "ri1": "rien", "bi1": "bien", "qq1": "quelqu'un", "kelk1": "quelqu'un"}}
_SMSR = {l: re.compile(r"(?i)(?<![\w./@#-])(?:"+"|".join(D)+r")(?![\w/@-]|\.\w)") for l, D in _SMS.items()}
def _sms(t, lang):
    """« 2nite », « 2main », « gr8 », « i want 2 learn », « b4 we go » : des mots, pas des nombres. Le controle y voyait un chiffre perdu. « grid b4 », « i need 2 drinks » restent."""
    if lang not in _SMS or not re.search(r"\d", t): return t
    t = _SMSR[lang].sub(lambda m: m[0] if parler.nomme(cle1(t), *m.span()) or parler.mot_montre(cle1(t), *m.span()) or re.search(r"(?i)\b(?:files?|fichiers?|folders?|dossiers?|branche?) $", t[:m.start()]) else _SMS[lang][m[0].lower()], t)
    if lang == "fr": return t
    t = re.sub(r"(?i)(?<=[a-z] )(?<!\bin )(?<!\bto )(?<!\bat )(?<!\bthe )(?<!\bcell )(?<!\bsize )(?<!\bgrid )(?<!\broom )(?<!\bgate )(?<!\bpaper )(?<!\bon )b4(?= (?:i|we|you|u|he|she|they|it|the|my|your|ur|our|his|her|their|going|leaving|bed|school|work|lunch|dinner|class|midnight|noon|xmas|christmas|\d)\b)", "before", t)
    t = re.sub(r"(?i)\b(wants?|wanna|need|needs|going|try|tries|trying|how|like|love|ready|able|supposed|easy|hard|way|time|used|excited|happy) 2 (?=(?:learn|know|go|get|make|be|do|buy|see|eat|find|write|ask|say|tell|speak|sleep|improve|understand|become|send|thank|apologi[sz]e|leave|stop|start|finish|meet|bring|wear)\b)", r"\1 to ", t)
    t = re.sub(r"(?i)\b(msg|message|text|email|letter|note|talk|talking|speak|write|say|sorry|goodbye|listen) 2 (?=(?:my|the|your|ur|his|her|our|their|him|them|me|us)\b)", r"\1 to ", t)
    return re.sub(r"(?i)\b(gift|present|card|poem|song|speech|nice|cute|funny|good|perfect|something|smth|sth|ideas?|thanks|thx|party|msg|message|recipe|cake|letter) 4 (?=(?:my|the|your|ur|his|her|our|their|him|them|me|us|mum|mom|dad|mum's|mom's|dad's|a|an)\b)", r"\1 for ", t)
def _verbe(m):
    from revision import natures
    return any(l == "fr" and n == "verb" for l, n, _ in natures(cle(m)))
JAI = r" (?:pas (?!plus|moins|de plus|de moins)|envie|besoin|fait|essay|d[ée]j[àa]|rien|mon |ma |mes )"      # « rdv le 12 g besoin d'aide » : apres un nombre, « g » reste « j'ai » devant ces mots
# ---------- une abreviation n'a son sens courant qu'a sa place dans la phrase : « mon dps », « une pr », « prix en CAD » ne sont pas « depuis », « pour », « c'est-a-dire ». Dans le doute, le mot reste tel quel : l'IA le lira dans la phrase ----------
_POSS = r"(?:mon|ma|mes|ton|ta|tes|son|sa|ses|notre|nos|votre|vos|leurs?)"; _DET = r"(?:"+_POSS+r"|une?|du|des|au|aux|cet?|cette|ces|chaque|quel(?:le)?s?|d[e']|en|aucune?)"
_ADJ = r"(?:gros|grosse|petite?|bon|bonne|meilleure?|nouvelle|nouveau|derniere?|premiere?|prochaine?|autre|vraie?|mauvaise?|belle|beau|dit)"
APRES_UN = re.compile(r"(?:\b"+_DET+r"|\b(?:"+_POSS+r"|une?|cette|ces|des|aux?) "+_ADJ+r")$"); APRES_LE = re.compile(r"\b(?:l[ea]s?)(?: "+_ADJ+r")?$")
SUITE = re.compile(r" (?:l[ea]s?|l'|une?|"+_POSS+r"|cet?|cette|ces|ca|moi|toi|lui|eux|elles?|nous|vous|tou[ts]e?s?|demain|apres|midi|ce|que|pas|"+"lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche"+r"|\d)")      # « mets-le ds la boite » : la phrase continue, « ds » y est bien « dans »
OUTILS = {"ds", "dc", "pq", "pr", "pdt", "svt", "dps", "dep", "cad", "comm", "biz", "kiff", "avc", "vla"}      # leur sens courant est un petit mot ou un verbe : jamais apres « mon », « une », « de »
ECOLE = re.compile(r"\b(?:cours|profs?|bac|brevet|controles?|exos?|devoirs?|ds|examens?|exams?|matieres?|maths?|physique|chimie|histoire|specialite|spe|lycee|college|seconde|premiere|terminale|revis\w*|coef\w*)\b")
def propre(k, m):
    """Ce mot est-il ici autre chose que son abreviation la plus courante ? True : on n'y touche pas ; un texte : ce qu'il veut dire ici."""
    b = cle(m.string); d, q = b[:m.start()].rstrip(), b[m.end():]
    if len(b) != len(m.string): d, q = cle(m.string[:m.start()]).rstrip(), cle(m.string[m.end():])
    fin = re.match(r"\s*(?:$|[.,;:!?)])", q); D = lambda x: re.search(r"(?:"+x+r")$", d); Q = lambda x: re.match(r" ?(?:"+x+r")", q)
    if k in ("meuf", "meufs"): return ("copine" if k == "meuf" else "copines") if D(r"\b"+_POSS+r"(?: (?:ex|nouvelle|future|petite))?") or Q(r"(?:de|a) (?:mon|ton|son|notre|votre|leur|ma|ta|sa) (?:pote|frere|frangin|reuf|cousin|ami|fils|pere|daron|mec|gars|oncle|collegue|coloc|voisin|soeur|copain|patron|boss|coach|prof)") or re.match(r" (?:de |d'|à )[A-ZÀ-Ý][a-zà-ÿ]+\b(?! [A-Z])", m.string[m.end():]) and D(r"\bla") else None      # « leur meuf » : leur petite amie ; « leur fille » serait leur enfant
    if k == "ya": return "y a" if D(r"\bil") or Q(r"-?t[ '-]?ils?\b") else None                                       # « il ya un bug » devenait « il il y a un bug »
    if k in ("gosse", "gosses"): return bool(D(r"\b(?:beau|beaux|belle)"))
    if k in OUTILS:
        if m[0].isupper() and len(k) > 2 and re.search(r"[a-z]{3}", m.string): return True                   # « prix en CAD », « cours de SVT »
        if k == "biz": return bool(APRES_UN.search(d) and not D(r"\b(?:plein de|gros)") or APRES_LE.search(d))
        if k == "kiff": return not D(r"\b(?:je|j|tu|on|il|elle|qui|nous|vous|les gens)(?: (?:l[ea]s?|te|ne))?") and bool(APRES_UN.search(d) or APRES_LE.search(d) or D(r"\b(?:gros|pur|vrai)"))
        if k == "svt": return bool(APRES_UN.search(d) or APRES_LE.search(d) and not SUITE.match(q) or ECOLE.search(d+q) and (ECOLE.search(" ".join(d.replace(",", " ").replace("/", " ").split()[-2 if re.search(r"(?:\b(?:et|ou|puis|avec)|[,/&+])$", d) else -1:])) or re.match(r" ?(?:[:,/&+]|(?:et|ou|coef\w*) )", q)) or D(r"\b(?:j'?|j'?a|t'?a|on |nous )(?:ai|i|s|a|avons)|\bg") and (fin or Q(r"(?:et|demain|lundi|mardi|mercredi|jeudi|vendredi|a \d|en premiere)\b")))      # la matiere ; mais « mon prof est svt absent », « je rate svt mes cours » : souvent
        if k == "ds" and D(r"\b(?<!y )(?<!ya )(?:j?ai|g|as|a|avons|avez|ont|avais|avait)") and Q(r"(?:demain|lundi|mardi|mercredi|jeudi|vendredi|de |d'|en \w+|apres|bientot|surveille)"): return True      # « j'ai ds demain » ; « il y a ds le frigo » reste « dans »
        if k == "cad" and (D(r"\b(?:\d|logiciels?|fichiers?|modeles?|plans?|exports?|formats?|dollars?|en|vers|usd|eur|chf)|\d") or Q(r"(?:/|cam\b|software|files?|model)")): return True
        if k == "pdt" and D(r"\b(?:kilos?|kg|g|puree|gratin|salade|sac|filet) (?:de|d')?|\d ?kg"): return True
        if k in ("dps", "pr") and Q(r"(?:boss|heal\w*|tank|burst|ouverte|mergee?|review|github|request|draft)\b"): return True
        return bool(APRES_UN.search(d) or APRES_LE.search(d) and (k == "comm" or not SUITE.match(q)))
    if k == "ca": return bool(D(r"\b(?:mon|notre|votre|leur|du|au|un)") or D(r"\ble") and (fin or Q(r"(?:de|du|d'|annuel|mensuel|total|trimestriel|ht|ttc|previsionnel|est|a|\d)\b")))      # le chiffre d'affaires
    if k == "ct": return bool(D(r"\b(?:le|un|du|mon|ton|son|au|notre|prochain)"))
    if k in ("persos", "partiels"): w = d.split()[-1:]; return bool(w and re.search(r"[a-z]{2}[sx]$", w[0]) and not re.fullmatch(r"[lmts]es|des|deux|trois|nos|vos|aux|ces|leurs|plus|mais|dans|sans|tous|autres|prochains|derniers|premiers|nouveaux|vieux|petits|gros|bons|vrais|plusieurs|quelques|certains", w[0]))      # « mes fichiers persos », « des resultats partiels »
    if k == "maj": return ("majuscule" if D(r"\bune") else "majuscules") if D(r"\b(?:en|une|des|les|sans|avec)") and re.search(r"\b(?:ecri\w*|titres?|lettres?|mots?|phrases?|noms?|textes?|minuscules?|clavier|gras|debut|initiales?|police|slogan)\b", d+q) and not re.search(r"\b(?:windows|telephone|serveur|pc|ordi\w*|systeme|pilotes?|version)\b", d+q) else None
    if k == "baraque": return bool(Q(r"(?:a (?!cote|la|l')|foraine|de (?:foire|chantier))") or D(r"\b(?:est|es|suis|etre|hyper|trop|super|tres|ultra|bien|mec|homme|gars|type|plus|assez|cass\w*(?: pas)? la)"))
    if k == "taf": return "travailles" if D(r"\btu") else "travaille" if D(r"\b(?:je|j|il|elle|on|qui)") else None
    if k == "we": return not (D(r"\b(?:ce|le|un|du|bon|long|chaque|par|pour|de|en|l[ea]s|des|au|prochain|dernier|\d|"+_POSS+")") or fin or Q(r"(?:prochain|dernier|de|du|a|au|chez|on|je|j'|c'|et|il)\b"))      # « we need » dans un message mele
    if k == "b1": return bool(D(r"\b(?:niveau|level|en|le|du|test|delf|anglais|allemand|francais|vitamine|a2|terminal|salle|bat\w*)") or Q(r"(?:en |d'|de l')?(?:anglais|allemand|francais|espagnol|italien|portugais|chinois|goethe|delf|ielts|telc)\b"))
    if k in ("jen", "men", "sen", "ten"):
        prenom = m[0][0].isupper() and m.string[:m.start()].strip(" ") and not re.search(r"[.!?\n]\s*$", m.string[:m.start()])
        return bool(fin or prenom or D(r"\b(?:x|two|three|the|top|a|avec|pour|chez|et|de|par|sur|sans|l[ea]s|des|pokemon)") or Q(r"(?:est|et)\b(?! (?:marre|assez|ras))|(?:of|in|are|is|who|and|minutes?|days?|people|times?|m'a|t'a|nous|arrive|habite|dit|veut|peut|va|vient|aime|adore)\b"))
    if k == "dune": return bool(D(r"\b(?:la|une|cette|sa|petite|grande|grosse|haute|films?|livres?|romans?|sagas?|series?|regard\w*|voir|vu|lu|lire)") or fin or Q(r"(?:du|de|\d|part\w*|et|est)\b"))
    if k[:5] == "saoul" and re.search(r"\b(?:alcool\w*|boire|bu|boit|bourree?|ivre|cuites?|verres?|bieres?|vin|vodka|whisky|soiree|fete|mariage)\b", b): return True
    if k == "saoul": return not D(r"\ben (?:ai|a|as|ont|avais|avait)")
    if k == "saoule": return not D(r"\b(?:me|m|te|nous|vous|l[ea]s?|ca|qui)")
    if k == "saouler": return bool(D(r"\b(?:se|s)"))
    if k == "rn": return bool(D(r"\b(?:an?|the|my|your|her|his|as|registered|night|icu|former|new|travel|become|becoming)") or Q(r"(?:jobs?|shifts?|license|resume|programs?|degree|exam)\b"))
    if k == "bc": return bool(fin or D(r"\b(?:in|to|from|of|near|around|across|vancouver|victoria)") and not Q(r"(?:i|i'm|im|i've|you|he|she|it|its|it's|we|they|my|the|there|this|that|of|everyone|nobody|people)\b"))      # la province, ou avant notre ere ; sinon « because » a une suite
FINI = {"repare": "réparé", "arrete": "arrêté", "regle": "réglé", "precise": "précisé", "cree": "créé", "fete": "fêté", "prete": "prêté"}      # apres « j'ai », « il est » : c'est fait
def _debute(m):
    """« C la merde » veut dire « c'est » en tete de phrase, apres un petit mot ou dans un message tout en majuscules. « La vitamine C la plus forte », « le groupe C le samedi » : une lettre."""
    a = m.string[:m.start()]; return not a.strip() or bool(re.search(r"(?i)(?:[.!?…\n]\s*|\b(?:bon|mais|parce que|pcq|psk|que|car|non|oui|ouais|bref|mdr|lol|ptn|putain|franchement|alors|et|donc)[ ,]+)$", a)) or sum(c.isupper() for c in m.string) > .7*sum(c.isalpha() for c in m.string)
@a_l_abri()
def deplier(texte, lang):
    """Remplace les abreviations sures. Ne touche pas a ce qui est cite, ni aux adresses."""
    if lang == "en": texte = re.sub(r"(?i)\bfr[ ,]+fr\b", "seriously", texte)      # « no cap fr fr »
    if lang == "en": texte = re.sub(r"(?i)\bur(?= (?:so|too|very|not|just|gonna|going|being|welcome|wrong|the|a|an|such|always|never|all|my)\b)", "you're", texte)      # « ur so dumb », pas « your »
    def f(m):
        if re.search(r"([^\W\d_])\1\1", m.group(0)) and not m.group(0).isupper() and not re.fullmatch(r"(?i)(.)\1+|[ivxlcdm]+", m.group(0)) and not re.match(r"[-_@/]|\.\w", m.string[m.end():]):      # « nooon », « stpppp », « pleaseee » : la lettre qui traine, seulement si le mot sans elle existe
            w = next((x for x in sorted(etirer(m.group(0))[1:], key=lambda x: len(x) if lang == "fr" else cle(x) not in ("so", "no")) if cle(x) in ABR or parler.connu(cle(x), lang)), None)
            if w: return ABR[cle(w)] if cle(w) in ABR and (cle(w) in ANG) == (lang == "en") else w
        k = cle(m.group(0)); v = ABR.get(k)
        if v and (parler.mot_montre(cle(m.string), *m.span()) or parler.nomme(cle(m.string), *m.span())): return m[0]      # « que veut dire le mot relou ? »
        if k == "dps" and re.search(r"(?i)\b(?:l[ea]s?|[mts]on|[mts]es|du|des?|un|bon|gros|meilleur|en|au|quel|ce)\s*$", m.string[:m.start()]): return m.group(0)      # « mon dps est nul » : des degats, pas « depuis »
        if k == "pk" and re.match(r"\s*\d", m.string[m.end():]) and re.search(r"(?i)\b(?:au|du|le|ce)\s+$", m.string[:m.start()]): return m.group(0)      # « rendez-vous au pk 12 » : une borne de route
        if len(k) == 1 and re.search(r"\d $", m.string[:m.start()]) and not (k == "g" and re.match(JAI, m.string[m.end():])): return m.group(0)      # « 200 g de farine » : une unite, pas « j'ai »
        if not v and re.match(r"(?:qu|[ldjmtsnc])'\w", k): p, q = m.group(0).split("'", 1); w = ABR.get(cle(q)); return p+"'"+w if w and w[0].lower() in "aeiouéèê" else m.group(0)
        if k in ("bouffe", "bouffes") and re.match(r"\s+(?:mon|ma|le|la|mes|les|tout le|toute la) (?:kick|snare|mix|basse|voix|son|lead|melodie|m[ée]lodie|vocal)", m.string[m.end():]): return "couvre"
        if k == "bouffe" and re.search(r"(?:^|[,;:(\n+]|\d ?(?:€|euros?)?|\b(?:en|et|budget|pour))\s*$", m.string[:m.start()].lower()) and re.match(r"\s*(?:\d|$|[,.;:!?)\n=]|(?:au|aux|du|en|et|pour|chez|livree?|bio)\b)", m.string[m.end():].lower()): return "nourriture"      # « loyer 700, bouffe 250 » : une ligne de depenses
        if k in ("bouffe", "bouffes") and not re.search(r"\b(?:la|ma|ta|sa|de|une|cette|leur|notre|votre|bonne|grosse|petite|grande|vraie|quelle|et)\s+$", m.string[:m.start()].lower().replace("et ", "") if re.match(r"\s+(?:pas|trop|mes|tes|toute?|ma|mon)\b", m.string[m.end():]) else m.string[:m.start()].lower()) and (re.match(r"\s+(?:pas|trop|plus|beaucoup|[ée]norm\w+|autant|tout\w*|[mts]es|nos|mon|ma|ton|ta|son|sa|l[ea]s?|l'|de la|du|des|un|une|\d)\b", m.string[m.end():]) or re.search(r"(?i)\b(?:[çc]a|se|il|elle|qui|me|te|on|je|tu|y|m'|t'|s'|en)\s*$", m.string[:m.start()])): return "consomme"      # le verbe, pas la nourriture
        if k == "tel":                                                                          # « tel quel », « un tel projet », « rien de tel » : pas un telephone
            d, q = cle(m.string[:m.start()]), cle(m.string[m.end():]); seul = re.match(r"\s*(?:$|[.,;:!?\n)])|\s+(?:pas|et|ou|ni|qui|avec|pour|dans|sur|mais|est|sans|a|en|neuf|perso|portable|fixe|samsung|iphone|android)\b", q)
            if not re.match(r"\s*[:.]?\s*\+?\d", q) and (re.match(r"\s+(?:quel|qu|[a-z]\w*\s+tel\b)", q) or re.search(r"\brien de\s+$", d) or not re.search(r"\b(?:mon|ton|son|mes|tes|ses|les?|au|du|par|notre|votre|leur|ce|numero|num|sur)\s+$", d) and not (seul and re.search(r"(?:^|[,;:(\n/]|\b(?:un|de|en|et|ou|ni))\s*$", d))): return m.group(0)
        if v and (p := propre(k, m)): return m[0] if p is True else p
        if v and cle(v) == k:                                                                   # la meme lettre pour lettre, il ne manque que l'accent
            if k in FINI and re.search(r"(?:\b|')(?:"+(r"j?ai|as|(?<!y )a|avons|avez|ont|avais|avait|avaient|aurai\w*|avoir" if k in ("precise", "prete", "fete") else r"j?ai|as|(?<!y )a|avons|avez|ont|avais|avait|avaient|aurai\w*|avoir|est|es|suis|sont|etait|etre|ete|sera")+r")(?: (?:pas|plus|bien|mal|deja|tout|jamais|enfin|encore|vite|meme|presque|juste))? $", cle(m.string[:m.start()])): return FINI[k]
            if not m[0].isascii(): return m[0]                                                  # « j'ai réparé le velo » devenait « j'ai répare le vélo », un ordre
        return v if v and (k in ANG) == (lang == "en") and not (m.group(0).isupper() and len(k) < 3) else m.group(0)
    cite = re.search(r"\b(?:tradui|corrig|resum|reformul|recopi|reecri|ortho|fautes?|analys|expliqu|lis|translat|proofread|fix|correct|summar|rewrite|rephrase|texte|phrase|citation|paroles)", cle(texte.split(" : ")[0]))    # apres « : », le texte n'est garde tel quel que s'il est donne a traiter
    parts = re.split(r"(«[^»]*»|\"[^\"]*\"|https?://\S+"+("| : .*$" if cite else "")+")", texte)
    t = "".join(x if i % 2 else re.sub(r"[\w']+", f, _sms(x, lang)) for i, x in enumerate(parts))
    if lang == "fr": t = re.sub(r"\b([jmtJMT])e (?=énerv|ador)", r"\1'", t)      # « tu me saoule » -> « tu m'énerve », « je kiff » -> « j'adore »
    if lang == "fr": t = re.sub(r"(?i)\bune (?:(petite|bonne|grosse|grande) )?nourriture\b", lambda m: "un "+({"petite": "petit ", "bonne": "bon ", "grosse": "gros ", "grande": "grand "}[m[1].lower()] if m[1] else "")+"repas", t) if re.search(r"(?i)\bbouffe\b", texte) else t      # « on se fait une bouffe »
    if lang == "fr" and re.search(r"(?i)\b(?:thunes?|fric|poto)\b", texte):
        for a, b in ((r"(?:de la|des|du) argent", "de l'argent"), (r"(?:la|les|le) argent", "l'argent"), (r"([mts])a argent", r"\1on argent"), (r"de argent", "d'argent"), (r"du ami", "de l'ami"), (r"le ami", "l'ami")): t = re.sub(r"\b"+a+r"\b", b, t)      # le mot remis commence par une voyelle : « de la argent »
    if lang == "fr": t = re.sub(r"^(\s*)(marche|fonctionne|demarre|démarre) (pas|plus|toujours pas|jamais)\b", lambda m: f"{m.group(1)}ça ne {m.group(2)} {m.group(3)}", t, flags=re.I); t = re.sub(r"\b(un|des|ce|le|les) même(?=\s*(?:$|[.,;!?]|hein\b|mdr\b|lol\b))", r"\1 mème", t)
    if lang == "fr" and len(texte.split()) > 1:                                    # lettres seules : « c koi », « g 2 semaines »
        t = re.sub(r"\bpu\b", lambda m: "pu" if _a_pu(m) else "plus", t)
        t = re.sub(r"(?<!\b[LlDd][eu] )(?<!\b[Uu]n )(?<!\b[MmTtSs]on )(?<!\b[Aa]u )(?<!\bprochain )(?<!\bnotre )(?<![\w'’.-])[cC] ?[tT](?= )", "c'était", t); t = re.sub(r"(?<![\w'’-])[cC] mort\b", "c'est mort", t)
        t = re.sub(r"(?<!\ben )(?<!\ble )(?<!\bdu )(?<!langage )(?<![\w'’.°-])(?<!° )[cC](?= (?!'|\+|est\b|a\b|\d))", lambda m: "c'est" if m[0] == "c" or _debute(m) else m[0], t); t = re.sub(r"(?<![\w'’.-])(?:(?<!\d )|(?="+"[gG]"+JAI+r"))[gG](?= (?:pas|un|une|des|deux|trois|\d|le|la|les|mon|ma|mes|essay|fait|envie|besoin|deja|déjà|rien|tout)\b)", "j'ai", t)
        t = re.sub(r"\b([Ss])a (?=(?:marche|marchait|fait|faisait|va|allait|me|ne|se|sert|reste|doit|peut|vient|prend|suffit|change|bug|plante|rame|sera|serait)\b)", lambda m: ("Ç" if m.group(1) == "S" else "ç")+"a ", t); t = re.sub(r"\b([Tt])u peu(?= )", r"\1u peux", t); t = re.sub(r"\bje (?:ne )?sais pas (?:pk|pourquoi) (?=ca |ça |c'est |mais |et )", "je ne sais pas pourquoi. ", t)
    if lang == "fr": t = re.sub(r"(^|[,.;!:] ?|\b(?:et|mais|surtout|stp|puis),? )(lui|leur|me|m'en|lui en|leur en|en|y) ((?!est\b|a\b|ai\b|as\b)[a-zà-ÿ]{3,}) (pas|plus|jamais)\b", lambda m: f"{m.group(1)}{'n' if m.group(2) in ('en','y') else 'ne '}{chr(39) if m.group(2) in ('en','y') else ''}{m.group(2)} {m.group(3)} {m.group(4)}" if _verbe(m.group(3)) else m.group(0), t, flags=re.I)    # ordre sans « ne » : « mais lui donne pas a manger »
    if lang == "fr": t = re.sub(r"\b([Ll])aisse (l[ae]s? [\w ]{2,25}?),? c'est mort\b(?:,? (?:trop de (?:boulot|taf|taff|travail)))?", r"\1aisse tomber \2, trop de travail" if re.search(r"trop de (?:boulot|taff?|travail)", t) else r"\1aisse tomber \2", t); t = re.sub(r"\bc'est chaud,? (?=(?:il )?faut |a regler|à régler|ce soir|pour ce soir|répare|repare|corrige|règle|regle)", "c'est urgent, ", t)
    # interpellations en tete de message, et jurons courants : le sens reste, le bruit part
    t = re.sub(r"^\s*(?:(?:(?:ok |okay |so |hey |yo |alright )?guys|(?:ok |bon |allez )?les gars|ptn|putain|bordel|pfff*|merde|wesh|yo|eh|hey|frr|frere|frère|frérot|frerot|bro|bruh|dude|mec|gros|poto)\b[\s,!]*)+", "", t, flags=re.I) or t
    if lang == "fr": t = re.sub(r"(?i)\b(ne t['’]inqui[eè]te pas) pas\b(?! (?:de|d['’]\w+|du|besoin|grave|la peine|envie|question|un|une|encore|trop|mal|cher)\b)(?! ?d['’])", r"\1", t)      # « tkt pas » contient deja la negation
    t = re.sub(r"(?i)(?:^|(?<=[.,!?] ))(?:mais |putain |non mais |franchement )*(?:tu me (?:saoules?|soules?|gonfles?|fatigues?|rends fou)|tu m'(?:enerves?|énerves?)|t['’ ]?es (?:vraiment |trop |grave )?(?:nul|nulle|con|conne|debile|débile|a chier)|you suck|(?:you're|you are|ur) (?:so |such a |really |fucking )*(?:useless|dumb|stupid|trash|clown))(?: (?:sérieux|serieux|sérieusement|franchement|grave|la|là|bro|dude|man|sa mere|sa mère))*(?! (?:avec|a|à|de|en|quand|parce|car|pour|si|depuis|at|with|for|when|if)\b| d['’])[ ,.!?]+(?=\S)", "", t) or t
    for a, b in (("en ai plein le cul", "en ai vraiment marre"), ("en ai plein le dos", "en ai vraiment marre"), ("me casse les couilles", "m'énerve vraiment"), ("fait chier", "est vraiment agaçant"), (r"\bj['’]ai le seum", "je suis très frustré"), ("ai le seum", "suis très frustré"), ("rien a foutre", "aucune importance")):
        t = re.sub(a, b, t, flags=re.I)
    return re.sub(r"\bmarche(nt)? ap\b", r"ne marche\1 pas", t) if lang == "fr" else t

_EX = lambda L: [(vite.motif(r"(?<![\w'])(?:"+a+r")(?![\w'])"), b) for a, b in L]
EXPR = _EX((l.split("\t") for l in (R/"expressions.tsv").read_text(encoding="utf8").splitlines() if "\t" in l))
# avant les tournures toutes faites : celles dont le sens depend du reste de la phrase. {1} : les mots de la personne, repris tels quels
EXPR[1:1] = _EX((
    (r"((?:journees?|semaines?|mois|matinees?|apres-midi|annees?|rythme|periode|planning|horaires?|vie|boulot|travail)) de (?:fou|ouf|dingue|malade mental)(?! rire| furieu)", "{1} de folie"),      # une journee de fou est souvent trop chargee, pas « incroyable »
    (r"((?:une?|l[ea]|cet?|cette|mon|ma|ton|ta|quel(?:le)?) (?!(?:dalle|haine|rage|flemme|gerbe|trouille|honte|chance|peur|faim) )[a-z-]+(?: (?:de |d'|a la |au )?[a-z-]+)?) de (?:fou|ouf|dingue|malade mental)(?! rire| furieu)", "{1} incroyable"),                        # « une soiree de fou » devenait « une soiree enormement »
    (r"((?:me suis|m'suis|t'es|s'est|sest|s'etait|se sont|sommes) )pris(?:es?)? la tete(?: \w+)?(?= avec (?:lui|elles?|eux|toi|vous|quelqu'un|tout le monde|(?:mon|ma|mes|ton|ta|tes|son|sa|ses|notre|nos|votre|vos|leurs?|l[ea]s?|l'|une?|des|cet?|cette|ces) ?(?:petite? |grande? |vieux |vieille |jeune |ancien(?:ne)? )?(?:ex|pere|mere|parents?|freres?|soeurs?|fils|filles?|enfants?|oncle|tante|cousine?s?|beau|belle|mari|femme|copine?s?|petit|petite|amie?s?|potes?|mec|meuf|gars|gens|voisine?s?|colocs?|collegues?|chefs?|cheffe|patronne?|boss|manager|equipe|clients?|clientes?|proprio|proprietaire|locataires?|profs?|professeur|eleves?|coach|vendeu\w+|serveu(?:r|se)|caissi\w+|medecin|flics?|policiers?|livreur|facteur|garagiste|plombier|artisan|directeur|directrice|famille|groupe))\b)", "{1}disputé"), (r"(on s'est|on sest) pris(?:es?)? la tete(?! avec| sur)", "{1} disputés"),      # avec quelqu'un ; « avec excel », « sur ce bug » : ses mots restent
    (r"((?:(?:ne|n'|me|te|lui|nous) ?)*(?:dis|parle|reparle|propose|conseille|demande|redis|recommande|mets?|fais|touche|veux|veut)[a-z-]* (?:moi |me |que |surtout )*(?:pas|jamais|plus)\b[^.!?,;\n]{0,70}?),? (?:c'est|cest) mort(?! (?:l[ea]s?|l'\w*|mon|ma|mes|ton|ta|depuis|de|en|a|pour)\b)", "{1}, surtout pas")))      # apres un refus, « c'est mort » insiste ; « je veux pas attendre, samedi c'est mort » reste « impossible »
CLASSES = [set(x.split()) for x in ("lundi mardi mercredi jeudi vendredi samedi dimanche", "rouge bleu vert jaune noir blanc rose orange violet gris marron beige turquoise dore argente bordeaux creme kaki saumon lavande ivoire corail menthe olive", "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre", "matin midi soir nuit aprem", "aquarelle peinture dessin bd manga photo realiste cartoon crayon pixel collage gouache", "watercolor painting drawing cartoon photo sketch", "monday tuesday wednesday thursday friday saturday sunday", "red blue green yellow black white pink orange purple grey gray brown beige gold silver", "january february march april may june july august september october november december")]
MARQUE = re.compile(r"[\s,;.…-]*\b(?:(?:ah|euh|heu|oh|enfin|et|mais|bon|oups|oops)[\s,.…]+)*(?:non attends?|non en fait|en fait non|non pardon|enfin non|attends? non|non non|pardon non|ou plutot|non plutot|non attend|euh non|ah non|non mais plutot|nan en fait|nan plutot|nan non|nan attends?|non finalement|et puis non|je voulais dire|je veux dire|no wait|wait no|actually no|scratch that|i mean|or rather|sorry no)\b[\s,.:…]*(?:(?:en fait|plutot|finalement|pardon|attends?|actually|rather|make it|make that|mets?|mettez|fais|dis|disons|je prefere)[\s,]+)*")
STOP = re.compile(r"\s+(?:et|mais|donc|car|puis|parce|pour que|and|but|so|because)\b|[.,;!?\n]")

STOPM = set("que qui les des une est pas pour avec dans sur mais the and for with you this that".split())
JOURS = "lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|monday|tuesday|wednesday|thursday|friday|saturday|sunday"
JOUR_NON = re.compile(rf"\b({JOURS})\b[\s,;.…-]*(?:(?:ah|euh|oh|mince|enfin|zut|oups|wait)\s+)?(?:non|nan|no),?\s+\1\b[^.;!?\n]{{0,45}}?[,;]?\s+(?:mets?|plutot|donc|alors|disons|du coup|make it|so)\s+(?:le |plutot )?({JOURS})\b")
LAISSE = re.compile(r"[\s,]*\b(?:avec|et) (?:un|une|des|le|la|les) (\w{4,})\b[\s,;.…]*(?:(?:bon|non|euh|ah|et|mais|enfin|en fait|finalement)[\s,]+)*(?:laisse tomber|oublie|enleve) (?:le |la |les |l')(\1)\b")
HESITE = r"(?:(?:ah|euh|oh|bon|et|mais|enfin|en fait|finalement|oups|attends?)[\s,.…]+)*"
ANNULE = re.compile(r"(?:^|(?<=[.!?…]\s))(?:(?:ah|et|euh|puis|aussi)[\s,]+)*(?P<v>[a-z]{2,})\b[^.!?…]*[.!?…]+\s*"+HESITE+r"(?:non|nan)?[\s,.…]*(?:ne )?(?P=v)s? pas (?:ca|cela)\b[\s,.;:…]*")      # « dis-lui X. Enfin non, dis pas ca, dis juste Y » -> « dis juste Y »
RETABLI = re.compile(r"\b(?:ne )?(?P<v>[a-z]{3,}) pas (?P<o>(?:l'|les? |la )[a-z-]+)[\s,.;…]*"+HESITE+r"si[\s,]+(?P=v)[- ](?:les?|la)\b(?:[\s,]+(?:en fait|finalement|quand meme|plutot))?")                  # « compte pas l'essence. Ah si, compte-la » -> « compte l'essence »
ECARTE = re.compile(r"\b(?P<p>avec|en|pour|sur|dans|chez) (?P<n>(?:une?|des|du|la|les?|l') ?[a-z-]+)[\s,;.…]+"+HESITE+r"(?:non|nan)[\s,]+pas (?P=n)\b[^,.;!?…]{0,45}[,;.…]+\s*"+HESITE+r"(?=(?P=p)\b)")   # « avec une pizza, non pas une pizza, avec du chocolat » -> « avec du chocolat »
NB = "zero un deux trois quatre cinq six sept huit neuf dix onze douze quinze vingt trente one two three four five six seven eight nine ten twelve fifteen twenty thirty".split()
_C = "rouge|bleu|vert|jaune|noir|blanc|rose|orange|violet|gris|dore|red|blue|green|yellow|black|white|pink|purple|gr[ea]y|gold|silver"; _N = r"\d+(?:[.,:h]\d+)*|(?:"+"|".join(sorted(set(NB)-{"un", "one"}, key=len, reverse=True))+")"
_B = r"[\s,;.…-]+(?:(?:ah|euh|oh|mince|zut|oups|wait|attends?|ouais|enfin|et)[\s,.…]+)*"
CHAINE = [re.compile(rf"\b(?P<x>{k})\b(?P<m>(?:{_B}(?:pas|not) (?:le |the |en |in )?(?:{k})\b)?{_B}(?:(?:non|nan|no|nope)[\s,.]+)*(?:en fait|actually|finalement|plutot|make it|(?<=non )|(?<=nan )|(?<=no, )|(?<=no )|(?<=non, ))[\s,]*(?:non[\s,]+)?(?:le |c'est |it's |make it )?)(?P<y>{k})\b(?:[\s,]+(?:ouais|oui|yeah|yes|voila)[\s,]+(?P=y)\b)?") for k in (JOURS, _C, _N)]
PASMAIS = re.compile(r"\b(?P<x>[a-z]{3,}|\d+)\b(?P<e>[^\n]{0,25}?)[\s,;.…]+(?:(?:non|nan|no|nope)[\s,.…]+)+(?:not|pas) (?:en |in )?(?P=x)[\s,.]+(?:(?:mais|but|plutot|en|in|rather)[\s,]+)*(?P<y>[a-z]{3,}|\d+)\b")      # « gold. no, not gold, green » -> « green »
JOUR_ANNULE = re.compile(rf"\b(?P<x>{JOURS})\b(?:s)?[\s,;.…-]*(?:(?:ah|euh|oh|non|nan|no|attends?|wait|enfin|en fait|actually|mais|but)[\s,.…]+)*(?:le |the )?(?P=x)(?:'s|s)?,? (?:(?:c'|ce |il |is |was |it's |got |has been )?(?:est |ete )?(?:annule[es]?|mort|plus possible|cancell?ed|off))[\s,;.]*(?:(?:et|donc|du coup|so|and|maintenant|now)[\s,]+)*(?:c'est|ce sera|mets|it's|make it|plutot)[\s,]+(?:le |on |plutot )?(?P<y>{JOURS})\b(?:[\s,]+(?:maintenant|now|a la place|instead))?")
MEME_VERBE = re.compile(r"\b(?P<v>[a-z]{4,}) (?P<o>(?:le |la |les |l'|the |mon |ma |mes |my )[a-z-]+)(?: si tu veux| if you want)?[\s,;.…]+(?:(?:ah|euh|en fait|actually|wait|attends?)[\s,]+)*(?:non|nan|no)[\s,.…]+(?:en fait |actually )?(?P<n>(?:ne )?(?P=v) pas|(?:don't|do not) (?P=v)) (?P=o)\b")
LIEU = re.compile(r"\b(?P<x>a gauche|a droite|en haut|en bas|au milieu|au centre|on the left|on the right|at the top|at the bottom)\b"+_B+r"(?:(?:non|nan|no|nope|en fait|actually|plutot|mets|finalement|make it)[\s,.…]+)+(?P<y>a gauche|a droite|en haut|en bas|au milieu|au centre|on the left|on the right|at the top|at the bottom)\b")
UNITE = re.compile(rf"\b(?P<x>{_N}) (?P<u>[a-z]{{3,}})[\s,;.…]+(?:(?:ah|euh|en fait|actually|wait|attends?)[\s,.…]+)*(?:non|nan|no|nope)[\s,.…]+(?:(?:en fait|actually|plutot|make it|wait|attends?|mets)[\s,]+)*(?P<y>{_N})(?: (?P=u))?\b")
REDIT = re.compile(r"\b(?P<p>(?:le |la |les |the )[a-z]{3,} (?:en |in )?)(?P<x>[a-z]{3,})[\s,;.…]+(?:non|nan|no)[\s,.…]+(?:en fait |actually |plutot )?(?P=p)(?P<y>[a-z]{3,})\b")
RETRACTE = re.compile(r"(?:^|(?<=[.!?…] ))[^.!?…]*\b(?P<v>[a-z]{4})[a-z]*\b[^.!?…]*[.!?…]+\s*(?:(?:no|non|nan|wait|attends?|actually|en fait|hold on)[\s,.…]+)+(?:i don't want|i didn't mean|je (?:ne )?veux pas|j'ai pas dit)\b[^.,;!?]*\b(?P=v)[a-z]*\b[^.,;!?]*[,;.]\s*(?=(?:i |je |j'))")      # « stop them. no wait, I don't want them stopped, I want them to finish » : la premiere phrase ne compte plus
OUBLIE = re.compile(r"(?:(?<=[.!?] )|(?<=, )|^)(?:(?:one|two|three|four|first|second|third|un|deux|trois|quatre|\d)[\s,.:)]+)?(?:(?:and|et|aussi|also) )?(?:the|la|le|les) (?P<x>[a-z]{3,})[\s,.…]+(?:(?:no|non|nan|en fait|actually|wait)[\s,.]+)+(?:forget|skip|oublie|laisse tomber) (?:about )?(?:the |la |le |les )?(?P=x)[\s,.!]*")      # « deux la musique, non oublie la musique »
PAUSES = set("max maxi maximum minimum environ pile finalement please stp merci thanks tops top plutot instead actually".split())
@lie
@abrite
def enchainer(texte):
    """« vendredi, pas jeudi, en fait lundi » : la derniere decision remplace les autres. Le reste ne bouge pas."""
    from revision import nominal, NEUVE, meme_genre
    t = cle1(texte); m = RETRACTE.search(t) if len(t) == len(texte) else None
    if m and len(texte[m.end():].split()) > 4: texte = texte[:m.start()]+texte[m.end():m.end()+1].upper()+texte[m.end()+1:]
    t = cle1(texte); m = OUBLIE.search(t) if len(t) == len(texte) else None
    if m and len(texte)-(m.end()-m.start()) > 15: texte = texte[:m.start()]+texte[m.end():]
    for _ in range(4):
        avant = texte
        for r in (JOUR_ANNULE, *CHAINE, UNITE, REDIT, PASMAIS, MEME_VERBE, LIEU):
            t = cle1(texte); m = r.search(t) if len(t) == len(texte) else None
            if not m: continue
            if r in (PASMAIS, REDIT) and not meme_genre(t, *m.span("x"), *m.span("y")): continue
            if r is MEME_VERBE: texte = texte[:m.start()]+texte[m.start("n"):m.end("n")]+" "+texte[m.start("o"):m.end("o")]+texte[m.end():]; continue
            if r in (CHAINE[2], UNITE) and re.search(r"\d ?[x×/] ?$", t[:m.start("x")]) and re.match(r" ?[x×/] ?\d", t[m.end("y"):]): continue      # « 1920 x 1080, non 1280 x 720 » : les deux nombres vont ensemble
            y = texte[m.start("y"):m.end("y")]
            if r is CHAINE[2] and re.search(r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december) (?:the )?$", t[:m.start("x")]) and re.match(r" (?!(?:at|a|for|in|with|and|please|pls|final|at)\b)[a-z]{2,}", t[m.end():]): continue      # « on may 3 no wait 8 people » : des gens, pas une date
            if m.group("x") == m.group("y") or r is CHAINE[1] and re.fullmatch(r"[\s,;.…-]*no+\s+", m.group("m")): continue      # « all white, no black » : peut-etre un interdit
            if r in (CHAINE[0], UNITE) and NEUVE.match(t, m.end()): continue      # « lundi non, mardi oui », « 3 chats, non 2 sont morts »
            if r is UNITE:
                if (w := re.match(r" ([a-z]{3,})", t[m.end():])) and w[1] not in STOPM and w[1] not in m.group("u") and w[1] not in PAUSES and nominal(w[1]): break      # « wait 5 minutes, no 6 people showed up » : une autre chose est comptee
                if m.group("u") not in STOPM: texte = texte[:m.start("x")]+y+" "+texte[m.start("u"):m.end("u")]+texte[m.end():]
                continue
            if r is PASMAIS:
                if re.match(r" "+re.escape(m.group("y"))+r"\b", t[m.end("x"):]): continue           # « full caps, nan pas full caps » : l'expression a deux mots
                if m.group("x") in STOPM | FR | EN or m.group("y") in STOPM | FR | EN: continue
                e = texte[m.end("x"):m.end("e")]                                             # « peinture a l'huile non pas peinture photo » : le complement part avec son nom
                texte = texte[:m.start("x")]+y+("" if re.match(r"\s+(?:a l'|a la |au |aux |d'|de |du |of )", cle1(e)) else e)+texte[m.end():]
            else: texte = texte[:m.start("x")]+y+texte[m.end():]
        if texte == avant: break
    return texte
# « what if the cars could fly. no. no that's stupid, forget the flying. » : une idee lancee puis jetee, elle part en entier
JETEE = re.compile(r"(?:^|(?<=[.!?…,] ))(?:(?:okay|ok|so|new idea|nouvelle idee|bon|alors|et|and)[ ,]+)*(?:what if|et si|how about|imagine|pourquoi pas) [^.!?]{3,120}[.!?…]+ (?:(?:no|non|nah|nan|nope)[.,!]* ){1,3}(?:(?:actually|en fait|wait) )?(?:(?:that's|thats|it's|c'est|this is|trop) (?:\w+ )?(?:stupid|dumb|bad|lame|terrible|nul|con|debile|bete|idiot|pourri|moche|naze)|forget (?:it|that)|laisse tomber|oublie)(?:,? (?:forget|drop|oublie|laisse tomber) [^.,!?]{2,30})?[.,!]+ ")
UN_DEUX = re.compile(r"\b(?P<a>one|un|une|two|deux|three|trois) (?P<v>is|are|est|sont) (?P<q>[a-z-]+(?: [a-z-]+)?),? (?:euh |uh )?(?:no wait|wait no|no|non|enfin|ah non|non attends?|actually)[ ,]+(?:wait )?(?P<n>one|un|une|two|deux|three|trois|four|quatre) (?P<w>is|are|est|sont)(?=[,.!?]|$)")
AUCUN = re.compile(r"\b(?:no|pas de|pas d'|aucun|aucune|zero) (?P<x>[a-z]{4,})[.,…]+ (?:(?:ok|okay|bon|allez|enfin|well|euh|actually) )*(?:maybe|peut etre|peut-etre|ptet|a la limite) (?P<n>one|un|une|two|deux)(?=[.,!?]|$)")
@lie
def dedire(texte):
    """La personne se corrige d'une phrase a l'autre : seule la derniere decision reste. Uniquement les formes sans doute possible."""
    for R_, f in ((JETEE, lambda m, t: ""), (AUCUN, lambda m, t: (lambda x, n: f"{n} {x.rstrip('s') if n in ('one', 'un', 'une') else x} "+("maximum" if n in ("un", "une", "deux") else "at most"))(t[m.start("x"):m.end("x")], t[m.start("n"):m.end("n")].lower())), (ANNULE, lambda m, t: ""), (RETABLI, lambda m, t: t[m.start("v"):m.end("v")]+" "+t[m.start("o"):m.end("o")]), (ECARTE, lambda m, t: "")):
        t = cle1(texte); m = R_.search(t) if len(t) == len(texte) else None
        if m:
            neuf = texte[:m.start()]+f(m, texte)+texte[m.end():]; i = m.start()
            if i < len(neuf) and (i == 0 or re.search(r"[.!?…]\s*$", texte[:i])): neuf = neuf[:i]+neuf[i].upper()+neuf[i+1:]
            if len(neuf.split()) >= 3: texte = neuf
    return texte
NIER = re.compile(r"(?<![\w'’-])(?P<a>(?:(?:me|te|se|le|la|les|lui|leur|y|en) |[mtslj]['’])?)(?P<v>marche(?:nt|s|r)?|fonctionne(?:nt|s)?|demarre(?:nt)?|charge(?:nt)?|allume(?:nt)?|ouvre(?:nt)?|imprime(?:nt)?|repond(?:ent)?|connecte(?:nt)?|chauffe(?:nt)?|vidange|tourne(?:nt)?|bouge(?:nt)?)(?P<n> (?:plus|pas|jamais))\b(?! (?:vite|mal|trop|si|tres|super|que|qu'|fort|longtemps|souvent|lentement|loin|d'|de temps|facilement|ou moins|bien que|chaud))", re.I)
ORDRE = r"(?:touche|change|modifie|enleve|supprime|ajoute|invente|bouge|deplace|remplace|utilise|oublie|mets|fais|dis|parle|retire|coupe|reinstalle|efface|installe|envoie|publie|lance|relance|garde|corrige|repare|ecris|push|pushe|commit|merge|deploy|deploie|delete|fix|refactor|revert|reset)"
DEFENSE = re.compile(r"(?:^|(?<=[.,;:!?…] )|(?<=\bmais )|(?<=\bet )|(?<=\bsurtout )|(?<=\bstp )|(?<=\bmaintenant )|(?<=\bok )|(?<=\bdonc )|(?<=\bplait ))"+ORDRE+r" (?:(?:pas|rien|jamais)\b(?! mal)|plus\b(?=\s*(?:$|[.,;:!?…])|\s+(?:au|aux|a|les?|la|l'|ca|cela|cette?|ces|rien|jamais|personne|mon|ma|mes)\b))")
SEULEMENT = re.compile(r"(?<!\bne )(?<!\bn')\b(?:touche|change|modifie|corrige|garde|supprime|enleve|utilise|refais|traite|repare) que (?:les?|la|l'|ca|cette?|ces|mon|ma|mes|un|une|deux|trois|\d)")
@lie
def nier(texte):
    """« le chauffage marche plus » -> « le chauffage ne marche plus » : sans le « ne », l'IA comprenait parfois « marche a nouveau »."""
    t = cle1(texte)
    if len(t) != len(texte): return texte
    for m in reversed(list(DEFENSE.finditer(t))):                                  # « mais touche pas au reste » -> « mais ne touche pas au reste »
        d = m.start(); maj = texte[d].isupper(); texte = texte[:d]+(("N'" if maj else "n'") if t[d] in "aeiou" else ("Ne " if maj else "ne "))+texte[d].lower()+texte[d+1:]
    t = cle1(texte)
    if len(t) != len(texte): return texte
    for m in reversed(list(SEULEMENT.finditer(t))):                                # « change que la police » -> « ne change que la police »
        d = m.start(); maj = texte[d].isupper(); el = t[d] in "aeiou"; texte = texte[:d]+(("N'" if el else "Ne ") if maj else ("n'" if el else "ne "))+texte[d].lower()+texte[d+1:]
    t = cle1(texte)
    if len(t) != len(texte): return texte
    for m in reversed(list(NIER.finditer(t))):
        d = m.start()
        if re.search(r"(?:\bne|\bn'|\bn’)\s*$", t[:d]) or re.search(r"\bne (?:me|te|se|le|la|les|lui|leur|y|en)\s*$", t[:d]) or re.search(r"\b(?:une?|des|la|les|ma|ta|sa|mes|cette|de|pour|a)\s*$", t[:d]) and not m.group("a"): continue
        if t[d:d+2] == "j'": continue
        texte = texte[:d]+("n'" if re.match(r"[aeiouy]", t[d:]) else "ne ")+texte[d:]
    return texte
CORRIGE = re.compile(r"(?i)\b(?:non|nan|no|wait|attends?|enfin|plut[oô]t|actually|en fait|finalement|sorry|pardon)\b")
MILLIERS = re.compile(r"(?i)(?:(?<=^)|(?<=\bde )|(?<=\bd')|(?<=\bà )|(?<=\ba )|(?<=\beu )|(?<=\bpaid )|(?<=\bsont )|(?<=\bavec )|(?<=\best )|(?<=\bfait )|(?<=\bcoute )|(?<=\bcoûte )|(?<=\bpour )|(?<=\bplus )|(?<=\bmoins )|(?<=\benviron )|(?<=\bmax )|(?<=\bbudget )|(?<=\bque )|(?<=\bof )|(?<=\bis )|(?<=\bfor )|(?<=\babout )|(?<=\bcosts )|(?<=\bpay )|(?<=\bpaye )|(?<=\bgagne )|(?<=\bou )|(?<=\bor )|(?<=\bto )|(?<=\bnon )|(?<=\bno )|(?<=\bnon, )|(?<=\bno, )|(?<=\bwait )|(?<=\bactually )|(?<=\bfait, )|(?<=\bont )|(?<=\bai )|(?<=\bhave ))[1-9]\d{0,2}(?: \d{3})+(?! ?\d)(?! ?(?:g|mg|ml|cl|m)\b)")
MEME_NOM = re.compile(r"(?<![\w.,:])(?P<x>\d+(?:[.,]\d+)?) (?P<u>(?:de |d'|of |for |pour |to |a )[a-z]{3,})[\s,;.…]+(?:(?:ah|euh|uh|enfin)[\s,]+)*(?:non|nan|no)[\s,]+(?:(?:en fait|actually|wait|attends?|plutot)[\s,]+)*(?P<y>\d+(?:[.,]\d+)?) (?P=u)\b")
@vite.garder(128)
def coller(x):
    if not CORRIGE.search(x): return x
    n = []      # « non 2 500 » ne se colle que si le premier nombre l'a ete
    def f(m):
        if not n and CORRIGE.search(x[max(0, m.start()-9):m.start()]): return m[0]
        n.append(1); return m[0].replace(" ", "")
    return MILLIERS.sub(f, x)      # « 1 200 euros » est un seul nombre : sinon une correction plus loin en remplacait la moitie. Seulement apres ces mots : « iphone 15 256 go » en compte deux
_DATE = re.compile(r"(?:\b(?:le|du|au|the|(?:on|by|until) the)|\b(?:"+JOURS+r"|january|february|march|april|may|june|july|august|september|october|november|december)) $"); _AN = re.compile(r"\b(?:en|in|depuis|since|de|of) $")
_NUMERO = re.compile(r"\b(?:pages?|chapitres?|chapters?|versions?|etapes?|steps?|niveaux?|levels?|numeros?|number|no|salles?|rooms?|tables?|lignes?|lines?|bus|train|tram|saisons?|seasons?|episodes?|exercices?|exos?|questions?|articles?|jours?|days?|semaines?|weeks?|etages?|floor|quai|gate|joueurs?|player|iphone|windows|galaxy|ps|top|python|java|php|node|ios|android|xbox|gta|fifa|django|angular|vue|react) $")
_RIRE = re.compile(r"(?i)\b(?:non|nan|no|nah),? (?:j(?:e |')?(?:d[ée]conne|rigole|plaisante)|(?:i'?m |just )?kidding|jk),? (?=(?:j'ai |c'est |i'?m |it'?s )?\d)")      # « 25 ans, nan jdeconne, 26 »
def sans_heures(x): return re.sub(r"(?<![\d.,])\d{1,2} ?(?:h|:|heures?) ?\d{2}(?!\d)", " ", x)      # le « 15 » de « 17 h 15 » n'est pas le prix de 15 euros abandonne
@lie
@abrite
def reviser(texte, trace=None):
    """revision.reviser vise le dernier nombre sans unite : « pour le tournoi du 22 il faut verser 15 euros, euh non 18 » changeait la date. Une date, une page, une version est mise a l'abri quand un autre nombre est plus pres de la correction ;
    si meme ce nombre-la ne va pas (« le 3 ca coute 150 euros, non 4 »), rien n'est declare abandonne."""
    from revision import reviser as R_, MARQUE, FIN, valeurs, valeur_en_tete, _TEL, _COLLE; texte = _RIRE.sub("non ", texte); t = cle1(texte); S = set(); tel = [x.span() for x in _TEL.finditer(t)]; hors = lambda x: not any(a <= x.i < b for a, b in tel)
    if len(t) != len(texte): return R_(texte, trace)
    for m in MARQUE.finditer(t):
        i = m.start(); p = re.match(r"(?:(?:a|at|de|pour|for|genre|environ|plus|juste?|le|the|on|du|au) ){0,2}", t[m.end():])[0]; v = valeur_en_tete(t, m.end()+len(p)); deb = max([x.end() for x in FIN.finditer(t, 0, i)] or [0]); A = [x for x in valeurs(t[:i]) if x.i >= deb and hors(x)]
        if not v or not hors(v) or len(A) < 2 or not v.n.isdigit(): continue
        nu = lambda x: not x.type and not x.suivant and x.n.isdigit(); av = lambda x: t[max(0, x.i-14):x.i]; jour = lambda x: not x.type and x.n.isdigit() and 0 < int(x.n) < 32 and bool(_DATE.search(av(x)))
        L = [x for x in A[:-1] if jour(x) or nu(x) and ( _NUMERO.search(av(x)) or x.n[:2] in ("19", "20") and len(x.n) == 4 and _AN.search(av(x)))]; d = A[-1]
        num = lambda x: int(x.n) if x.n.isdigit() else 0; lettres = lambda x: t[x.i].isalpha(); pres = lambda x, r=2: num(x) and 1/r <= num(v)/num(x) <= r; autres = [x for x in A[:-1] if x not in L]
        if (v.suivant or v.type and v.type not in ("heure", "argent") and any(x.type == v.type for x in autres)) and not (d.i == A[-2].k+1 and valeur_en_tete(t, v.k+1)) and not d.type and not d.suivant and pres(d) and d.k >= i-1 and not jour(d) and len(autres) > 0 and d.n != v.n: S |= {(x.i, x.j) for x in A[:-1]}; continue      # « 200 places, on attend 150, non 180 personnes »
        if autres and (jour(d) and (num(v) > 31 and not v.type or lettres(v) and not lettres(d) and any(map(lettres, autres))) or nu(d) and len(d.n) == 4 and d.n[:2] == "20" and not d.type and len(v.n) < 3 and num(v) < 20 and _AN.search(av(d))
            or nu(d) and num(v) <= num(d) and re.search(r"\d ?(?:sur|/|out of) ?$", av(d)) or nu(v) and num(d) and not pres(d, 4) and sum(bool(pres(x)) for x in autres) == 1): L.append(d); d = autres[-1]      # « 100 flyers pour le concert du 15, non 150 », « 12 sur 20, non 13 »
        elif (q := re.match(r"(?:pour|for) ", p)) and not ((c := _COLLE.match(t, v.j)) and valeur_en_tete(t, c.end())) and nu(v) and not av(d).endswith(q[0]) and len(M := [x for x in autres if av(x).endswith(q[0])]) == 1: L += [x for x in A if x is not M[0]]; d = M[0]      # « pour 4 personnes avec 200 g de farine, non pour 6 »
        if not v.type and int(v.n) < 32 and _DATE.search(p):                                                       # « le 22 a 15h, euh non le 23 » : c'est la date qui change, pas l'heure
            if any(map(jour, A)) and not any(x.type and x.type != "rang" for x in valeurs(t[v.j:v.j+16])): S |= {(x.i, x.j) for x in A if x.type and x.type != "rang"}
            continue
        if v.type and any(x.type == v.type for x in A) or v.suivant and (v.suivant in JOURS.split("|") or any(x.suivant[:4] == v.suivant[:4] for x in A)): continue
        proche = d.n.isdigit() and int(d.n) and .25 <= int(v.n)/int(d.n) <= 4
        if d.type == "argent" and nu(v) and proche: L += [x for x in A[:-1] if nu(x) and x not in L]        # « table pour 12, 25 euros par tete, non 28 »
        S |= {(x.i, x.j) for x in L}
        if L and nu(v) and not proche: S.add((v.i, v.j))
    if not S: return R_(texte, trace)
    k = lambda x: "".join(chr(ord(c)+0xE100) if ord(c) < 256 else c for c in x); rend = lambda x: re.sub("[\ue100-\ue1ff]", lambda m: chr(ord(m[0])-0xE100), x); T = []
    for i, j in S: texte = texte[:i]+k(texte[i:j])+texte[j:]
    y = rend(R_(texte, T))
    if trace is not None: trace += [(rend(a), rend(b)) for a, b in T]
    return y
def revirer(texte):
    """Les coupes de _revirer, sauf si elles contredisent motif_refus.py."""
    from motif_refus import respecter; y = _revirer(texte); return y if respecter(texte, y) else texte
@lie
@abrite
@a_l_abri()
def _revirer(texte):
    """« en bleu enfin non en vert » -> « en vert ». Seulement si l'ancien et le nouveau se ressemblent assez pour etre sur ; sinon l'IA s'en charge."""
    from revision import NEUVE, meme_genre, valeur_en_tete
    texte = enchainer(reviser(dedire(coller(texte))))
    m = LAISSE.search(cle1(texte))                                                  # « avec un rappel, en fait laisse tomber le rappel » -> « pas de rappel »
    if m and len(cle1(texte)) == len(texte): texte = texte[:m.start()]+", pas de "+texte[m.start(2):m.end(2)]+texte[m.end():]
    m = JOUR_NON.search(cle1(texte))                                                # « samedi... ah non samedi je bosse, mets dimanche »
    if m and len(cle1(texte)) == len(texte): texte = texte[:m.start()]+texte[m.start(2):]
    for _ in range(3):
        t = cle1(texte)
        if len(t) != len(texte): return texte
        fait = False
        for m in MARQUE.finditer(t):
            fin = STOP.search(t, m.end()); j = fin.start() if fin else len(t); neuf = t[m.end():j]; N = neuf.split()
            if not N or len(N) > 10: continue
            if re.search(r"\b(?:no|non|nan)\s*$", t[m.start():m.end()]) and re.search(r"\b(?:yes|oui)\b[^.!?\n]*$", t[:m.start()]): continue      # « yes for table 4, no for table 7 » : deux reponses
            q = re.search(r"\b(?:pas|not|plus)\s+$", t[m.start():m.end()])
            if q: N = [q[0].strip()]+N
            if N[0] in ("pas", "not", "plus") and len(N) > 1:                                      # « full caps, nan pas full caps ça fait boomer, juste un mot » : l'idee refusee part, l'interdit reste
                z = re.search(r"[, ]*\b"+re.escape(" ".join(N[1:3]))+r"[ ,]*$", t[:m.start()])
                y = re.match(r"[ ,]*(to|a|au|en|in|at|for|pour|le|la|the|with|avec|chez) ", t[(o := m.end()+len(N[1] if q else " ".join(N[:2]))):]) if z else None
                if y and (w := re.search(r"\b"+y[1]+r"$", t[:z.start()])):                              # « send it to marc, no wait not marc, to julie »
                    texte = texte[:w.start()]+texte[o+y.start(1):]; fait = True; break
                if z: texte = texte[:z.start()]+", "+texte[m.start()+q.start() if q else m.end():]; fait = True; break
                continue
            if N[0] in ("le", "la", "les") and (len(N) == 1 or N[1] in ("pas", "plus", "en", "a", "au", "moi", "plutot", "aussi", "sur", "dans")): continue    # « mets la pas » : pronom, pas article
            if re.match(r"\d", N[0]) and NEUVE.match(t, m.end()+len(N[0])): continue      # « 3 chats, non 2 sont morts »
            if re.search(r"\bno\s+$", t[m.start():m.end()]) and re.match(r"[a-z]{3,}$", N[0]) and re.search(rf"(?<![\w'-]){re.escape(N[0])}(?![\w-])", t[:m.start()]): continue      # « with prices and a map, actually no prices » : un refus, pas une valeur
            avant = list(re.finditer(r"[\w':/]+", t[:m.start()]))[-9:]; dep = None
            if re.match(r"\d", N[0]) or len(N) > 1 and re.match(r"\d", N[1]) and any(x.group(0) == N[0] for x in avant):
                a = [x for x in avant if re.match(r"\d", x.group(0))]
                if a: dep = a[-1].start(); k = [x for x in avant if x.group(0) == N[0] and x.end() < dep+1]; dep = k[-1].start() if k and not re.match(r"\d", N[0]) else dep
            if dep is None:
                for c in CLASSES:
                    a = [x for x in avant if x.group(0) in c]; b = [i for i, w in enumerate(N) if w in c]
                    if a and b:
                        dep = a[-1].start(); k = [x for x in avant if x.group(0) == N[0] and x.end() <= dep]
                        if b[0] > 0 and k: dep = k[-1].start()
                        elif b[0] > 0: dep = None
                        break
            if dep is None and N[0] in ("en", "a", "au", "aux", "le", "la", "les", "un", "une", "des", "pour", "avec", "chez", "sur", "dans", "mon", "ma", "in", "at", "for", "the", "with", "on", "to"):
                S = {"a", "au", "aux"} if N[0] in ("a", "au", "aux") else {"un", "une", "des"} if N[0] in ("un", "une", "des") else {"le", "la", "les"} if N[0] in ("le", "la", "les") else {N[0]}
                a = [x for x in avant if x.group(0) in S]
                if a and len(avant)-avant.index(a[-1]) <= len(N)+2: dep = a[-1].start()
            if dep is None and len(N[0]) > 2 and N[0] not in STOPM:                    # « dis que je suis malade, nan en fait dis la verite » : le meme verbe recommence
                a = [x for x in list(re.finditer(r"[\w':/]+", t[:m.start()]))[-9:] if x.group(0) == N[0] and not re.search(r"[.!?]", t[x.end():m.start()]) and (len(N) < 2 or N[1] not in ("is", "est", "c'est", "are", "was"))]
                if a: dep = a[-1].start()
            deb = m.end()
            if dep is None:                                                              # le verbe avale par la marque : « nan en fait dis ... » apres un premier « dis ... »
                v = re.search(r"\b(dis)[\s,]+$", t[m.start():m.end()])
                a = [x for x in list(re.finditer(r"[\w':/]+", t[:m.start()]))[-9:] if v and x.group(0) == v.group(1)]
                if a: dep = a[-1].start(); deb = m.start()+v.start()
            if dep is not None and not meme_genre(t, dep, m.start(), deb, j): continue
            if dep is not None:
                u = re.match(r"\d[\d.,]*\s+([a-z]{3,})\s*$", t[dep:m.start()]); suite = re.match(r"\d+(?:[.,]\d+)*(?=\s*(?:$|[.,;!?\n]|(?:et|and|mais|but)\b))", texte[deb:])
                ancien, neuve = (valeur_en_tete(t, k) for k in (dep, deb))
                if ancien and neuve and (ancien.type and ancien.type not in ("heure", "rang") or ancien.devant) and not neuve.type and not neuve.devant: texte = texte[:ancien.i]+texte[neuve.i:neuve.j]+texte[ancien.j:ancien.k]+texte[neuve.j:]; fait = True; break      # « 835 euros ah non pardon 840 mets... » : la monnaie reste
                texte = texte[:dep]+(suite.group(0)+" "+texte[dep+u.start(1):dep+u.end(1)]+texte[deb+suite.end():] if u and suite and u.group(1) not in STOPM else texte[deb:]); fait = True; break
        if not fait: break
    return texte

def connu(b, k): return b.execute("select 1 from m where cle=? limit 1", (k,)).fetchone() is not None
ANGLAIS_COURANT = set("jump jumps jail joke jokes join joystick jungle dark drop drops deep dash dodge draft debug deploy driver drivers damage damages demo dress dream drift dual dust loot load lock lobby leak leaks lead leads landing layout loop loops laptop launch layer layers level levels light lights line lines link links list live lore loading login logout look looks low lower lofi quest quests quick quote quiz".split())     # termes de jeu, de film et de code : « jump scare » n'est pas « j'ump »
def _colle(b, c, r):
    """Le reste est-il un mot qui suit vraiment cette lettre ? Apres j', m', t', s', n' : un verbe ; apres c' : « est », « était » ; apres l', d', qu' : un mot ecrit sans majuscule, et l' ne prend pas de pluriel."""
    L = b.execute("select mot,nature,sens from m where cle=?", (r,)).fetchall()
    if c == "c": return r in ("est", "etait", "etaient", "eut")
    if c in "jmtsn": return any(n == "verb" and not re.search(r"passé simple|imparfait du subjonctif|articipe passé", x or "") for w, n, x in L)
    return any(w[0].islower() and not (c == "l" and n == "noun" and (x or "").startswith("Pluriel")) for w, n, x in L)
from noms import PRENOMS, VILLES, PIEGES; NOMS = PRENOMS|VILLES
@vite.retenir()
def apostrophes(texte):
    """« lespace » -> « l'espace », « jfais » -> « je fais » : seulement si le mot colle n'existe pas et que le reste existe."""
    f = DICO/"fr.db"
    if not f.exists(): return texte
    b = sqlite3.connect(f.as_uri()+"?mode=ro", uri=True); an = sqlite3.connect((DICO/'en.db').as_uri()+"?mode=ro", uri=True) if (DICO/"en.db").exists() else None
    def g(m):
        w = m.group(0); k = cle(w)
        if k in NOMS and not (k[0] == "j" and re.match(r" (?:pas|plus|jamais|même|meme|\w+(?:er|ir|re)\b)", m.string[m.end():]) and _colle(b, "j", k[1:])): return w      # « lucas », « jonas » ; mais « jose pas lui dire »
        if len(k) < 4 or k in ANGLAIS_COURANT or k in parler.tous() or not w.islower() or connu(b, k) or an and k.isascii() and an.execute("select 1 from m where cle=? and lemme='' and nature in ('verb','noun','adj','adv','prep') limit 1", (k,)).fetchone() and not k.startswith(("l", "d", "j", "qu")): return w
        x = re.match(r"(qu|[ldjmtsnc])(?=[aeiouh])", k)
        if x and len(k)-x.end() > 2 and _colle(b, x[1], k[x.end():]): return w[:x.end()]+"'"+w[x.end():]
        if re.match(r"j[bcdfgklmnpqrstv]", k) and connu(b, k[1:]): return "je "+w[1:]
        return w
    try: return re.sub(r"(?<![\w'’@/.])[a-zà-ÿœ]+(?![\w'’@])", g, texte)
    finally: b.close(); an and an.close()

@vite.retenir()
def accents(texte):
    """Remet les accents quand une seule forme existe (« debut » -> « début »), et le h oublie (« des alteres »)."""
    import soin; f = DICO/"fr.db"
    if not f.exists(): return texte
    b = sqlite3.connect(f.as_uri()+"?mode=ro", uri=True)
    def g(m):
        w = m.group(0); bas = w.lower()
        if len(w) < 4 or not (w.islower() or w[0].isupper() and w[1:].islower() and re.search(r"(?:^|[.!?:\n«]\s*)$", m.string[:m.start()])): return w
        if (n := re.match(r" (\w+)", m.string[m.end():])) and f"{cle(bas)} {cle(n[1])}" in parler.argot("fr"): return w      # « une chase card »
        if (x := re.match(r"(?:-\w+)+", m.string[m.end():])) and not re.match(r"-(?:je|tu|il|elle|on|nous|vous|ils|elles|moi|toi|lui|leur|les?|la|y|en|ce|ci|t)\b", x[0]) or re.search(r"\w-$", m.string[:m.start()]):      # « le plugin reservation-salle » : un nom de projet se garde tel quel ; « apres-midi » est au dictionnaire
            t = re.search(r"[\w-]*$", m.string[:m.start()])[0]+w+(x[0] if x else "")
            if not re.fullmatch(r"(?:\w+-)?(?:meme|memes)", t) and not b.execute("select 1 from m where cle=? limit 1", (cle(t),)).fetchone(): return w
        L = b.execute("select mot,nature,lemme from m where cle=? limit 20", (cle(bas),)).fetchall(); F = {x[0] for x in L}
        if L and bas not in F and re.fullmatch(r"[a-z]+", bas):                         # « because I hate writing », au milieu d'une phrase francaise : c'est de l'anglais
            v = re.findall(r"[a-z']+", cle1(m.string[max(0, m.start()-40):m.start()]))[-2:]+re.findall(r"[a-z']+", cle1(m.string[m.end():m.end()+40]))[:2]
            if any(y in EN and y not in FR and len(y) > 2 or y == "i" for y in v) or cle1(m.string[max(0, m.start()-7):m.start()]) == "social ": return w
        if cle(bas) in ("coef", "coefs"): return w
        if L and bas not in F:
            K = {x[0] for x in L if x[1] in ("noun", "adv", "prep") and x[0].islower()} or {x[0] for x in L if x[0].islower() and not re.search("[âêîûô]", x[0])}
            if len(K) == 1 and "œ" not in "".join(K):
                n = K.pop(); V = {x[0] for x in L if x[1] == "verb" and x[0][-1] == "e" and x[0].islower()}
                if n[-1] == "é" and len(V) == 1 and re.search(r"(?:^|[.,;:!?\n(/]|\b(?:et|puis|ensuite|alors|stp|svp|donc|tu|je|il|elle|on|qui|me|te|pas|bon|ok|salut|yo|juste|vite|plutot))\s*$", cle1(m.string[:m.start()])) and re.match(r"[ -]+(?:(?:moi|nous|l[ea]s?|cet?|cette|ces|mon|ma|mes|ton|ta|tes|son|sa|ses|notre|nos|chaque|toute?s?|tous|un|une|en|ca|stp|svp)\b|l')", cle1(m.string[m.end():])): n = V.pop()      # « resume moi ces mails » devenait « résumé moi ces mails »
                if n.endswith("és") and re.search(r"\btu (?:(?:me|te|se|le|la|les|lui|leur|nous|en|y|ne) |[lnmt]')*$", cle1(m.string[:m.start()])):      # « que tu resumes mon cours » : le verbe, pas « resumés »
                    T_ = {x[0] for x in L if x[1] == "verb" and x[0].endswith("es") and not x[0].endswith("és")}; n = T_.pop() if len(T_) == 1 else re.sub(r"^(.*)e(?=[a-z]es$)", r"\1è", bas) if re.fullmatch(r"(?:prefer|esper|repet|prefer|gener|suger|complet|achet|enlev|promen|exager)es", cle(bas)) else w
                if re.match(r"[ -](?:vous|nous|tu|ils?|elles?|on)\b", m.string[m.end():]) and (V_ := {x[0] for x in L if x[1] == "verb" and x[0].islower() and soin.personnes(x[0])}) and n not in V_: n = V_.pop() if len(V_) == 1 else w      # « Etes vous ouvert » : le verbe, pas « étés »
                if any(cle(c) != c and cle(d) == d for c, d in zip(bas, n)) or cle(bas) in NOMS and (w[0].isupper() or cle(bas) not in PIEGES) or w[0].isupper() and {x[1] for x in L} == {"noun"} and parler.personne(m.string, m.start()): return w      # un accent tape reste (« Hervé »), un nom propre ne bouge pas (« Denis », « Peres a dit »)
                return n[0].upper()+n[1:] if w[0].isupper() else n
        return w
    try: return re.sub(r"(?<![\w@/.])[a-zA-Zà-ÿÀ-Ý]+(?![\w@]|\.[a-z]{2,6}\b)", g, texte)      # « legumes.bio » : une adresse, quelle que soit sa fin
    finally: b.close()

SONS = r"(?:euh+|heu+|uh+m*|um+|hum+|hm+|mmm+h*|mm+h+|m-m-h|pff+|bah|beh|hein)"
TICS = re.compile(rf"(?<!\bles )(?<!\bdes )(?<!\bun )(?<!\ble )(?<!\bmot )(?<!\bdire )(?<!\bthe )(?<!\bword )(?<![\w'’-])(?:{SONS}|tu vois,? quoi|voilà quoi|enfin bref|(?<=, )(?:tu vois|genre|you know|i mean)(?=,))(?![\w'’-])(?!,? *(?:non|nan|no|attends?|plutôt|plutot|pardon|wait)\b)(?!(?<=euh),? *\d)[ ,]*(?:\.\.\.|…)?", re.I)
BEGUE = re.compile(r"(?<![\w'’-])(?!(?-i:a A)\b)(?!(?<=got )a a (?:in|for|on)\b)(?!(?<=get )a a (?:in|for|on)\b)(?!(?<=need )a a (?:in|for|on)\b)(je|tu|il|elle|on|le|la|les|un|une|des|de|du|mon|ma|mes|ton|ta|tes|son|sa|ses|et|mais|que|qui|pour|avec|dans|sur|au|en|est|ça|c'est|the|an?|i|to|and|of|my|your|for|in|it|is|we)(?:[ ,]+\1)+(?![\w'’-])", re.I)
CHERCHE = re.compile(r"\b(je veux|je voudrais|j['’]aimerais|il me faut|il me faudrait|fais[- ]moi)\b(?:[\s,.…]+(?:enfin non|euh non|non|attends|attend|je (?:ne )?sais pas(?: trop)?|comment dire))+[\s,.…]+(?=(?:un|une|des|le|la|les|que|qu['’]|faire)\b)", re.I)   # la personne cherche son mot : rien n'a encore ete dit
DITE = ((r"point d'interrogation|question mark", "?"), (r"point d'exclamation|exclamation (?:mark|point)", "!"), (r"point virgule|semicolon", ";"), (r"(?<!\bce )(?<!\b[mts]on )point,? [aà] la ligne", ".\n"), (r"points de suspension", "..."), (r"nouveau paragraphe|new paragraph", "\n\n"), (r"(?<!p[eê]che )(?<!p[eê]cher )(?<!p[eê]ches )(?<!aller )(?<!va )(?<!vais )(?<!vas )(?<!vont )(?<!allez )(?<!jamais )(?<!paragraphe )(?<!revenir )(?<!texte )(?<!tout )(?<!pas )[aà] la ligne(?! *(?:\d|n°|numero|numéro|du |de |des |qui |que |ou |où ))|retour [aà] la ligne|new line(?! of\b)", "\n"), (r"virgule|comma", ","))
def dicter(texte):
    """« salut virgule tu peux m'aider point d'interrogation » : la ponctuation dite devient de la ponctuation. Pas quand on en parle (« enleve la virgule »), pas entre deux chiffres."""
    if not re.search(r"point d'interrogation|point d'exclamation|question mark|exclamation (?:mark|point)|[aà] la ligne|new line|nouveau paragraphe|new paragraph|\bvirgule\b|\bcomma\b", texte, re.I) or re.search(r"ponctuation|punctuation", texte, re.I): return texte
    dictee = len(re.findall(r"(?i)[aà] la ligne", texte)) > 1 or re.search(r"(?i)point d'(?:interrogation|exclamation)|\bvirgule\b|\bpoint\b|deux points|nouveau paragraphe|[aà] la ligne (?:l[ea]s?|une?|mon|ma|mes) ", texte)      # seule, « à la ligne » peut etre une peche, un prix ou une touche : la couper perdrait un mot
    clair = any(w not in "no use any using aucun aucune utilise point ni nor un une la le les des de chaque ma a the sans par avec comme with without by as per each every add insert split join between".split() for w in re.findall(r"([a-z']+)[ ,]+(?:question mark|exclamation (?:mark|point)|comma|virgule|point d'(?:interrogation|exclamation)|new line)\b(?! (?:separated|delimited|between))", cle(texte)))      # elle dicte sa ponctuation ailleurs : « i told him no comma but he keeps asking » aussi
    for r_, v in DITE:
        if "a la ligne" in r_.replace("[aà]", "a") and "new line" in r_ and not dictee and not re.search(r"(?i)new line", texte): continue
        reserve = r"(?<!\bpoint)" if clair else r"(?<!\bno)(?<!\buse)(?<!\bany)(?<!\busing)(?<!\baucun)(?<!\baucune)(?<!\butilise)(?<!\bpoint)(?<!\bni)(?<!\bnor)"
        texte = re.sub(reserve+r"(?<!\bun)(?<!\bune)(?<!\bla)(?<!\ble)(?<!\bles)(?<!\bdes)(?<!\bde)(?<!\bchaque)(?<!\bma)(?<!\ba)(?<!\bthe)(?<!\bsans)(?<!\bpar)(?<!\bavec)(?<!\bcomme)(?<!\bwith)(?<!\bwithout)(?<!\bby)(?<!\bas)(?<!\bper)(?<!\beach)(?<!\bevery)(?<!\badd)(?<!\binsert)(?<!\bsplit)(?<!\bjoin)(?:(?<!\d)|(?= (?:virgule|comma)\b(?! ?\d| separated| delimited)))[ ,]+(?:"+r_+r")(?![\w'’])(?![ -]*(?:separat|delimit|s[ée]par|charact))[ ,.]*", (v+" ").replace("\n ", "\n").replace("\\", ""), texte, flags=re.I)
    return texte.strip()
CITE_NON = re.compile(r"(?i)[\"«]\s*(?P<q>[^\"»\n]{4,90}?)\s*[\"»],?\s*(?P<r>(?:(?:lol|mdr|haha\w*|ptdr|euh|uh)[\s,]+)*(?:no|non|nan|nope)\b(?! need)[^.!?\n]{0,40}\b(?:not doing|never|no way|pas (?:faire|question|ca|ça)|(?:fait|fera|fais) pas|jamais)\b[^.!?\n]{0,20}[.!?]\s*)")      # une idee lue a voix haute puis refusee
JURE = re.compile(r"(?i)[,.]\s*(?:(?:i'm|im|i am|je vais|j'vais) (?:gonna |going to |about to |literally )*(?:lose (?:my mind|it)|losing (?:my mind|it)|go insane|cry|p[eé]ter un c[aâ]ble|devenir (?:fou|folle)|craquer|pleurer)|i can't even|i'm so done|i swear(?: to god)?|j(?:e )?te jure|je le jure|on god|sur ma vie|wallah)(?=\s*[,.!?]|\s*$)")
# « after 11, sorry, after midnight, no, after 11, final » : retour a la premiere idee
RETOUR = re.compile(r"(?i)\b(?P<a>(?:after|before|at|by|for|in|on|avant|après|apres|à|a|vers|pour|en) [\w:]+)\b[^.!?]{3,60}?[, ]+(?:no|non|nan)[, ]+(?P=a)\b(?! \d)(?:,? (?:final|for real|definitif|définitif|c'est bon|voila|voilà))?")
DECISIONS = []                                                                       # (abandonne, garde) : rempli par le dernier passage, utile aux essais
DOUX = False                                                                          # vrai : les changements d'avis restent dans le texte, c'est l'IA qui tranche
_FIL = threading.RLock()
def _seul(f):
    """DOUX et DECISIONS sont communs a tout le module : un seul fil a la fois, sinon l'un lit les reglages de l'autre."""
    @wraps(f)
    def g(*a, **k):
        with _FIL: return f(*a, **k)
    return g
@_seul
@a_l_abri()
def doucement(texte, lang):
    """Le message nettoye (bruits, abreviations, accents) mais sans couper aucun changement d'avis."""
    global DOUX; DOUX = True; n = len(DECISIONS)
    try: return preparer(parole(texte), lang)
    finally: DOUX = False; del DECISIONS[n:]
def _obeir(f):
    """Une coupe qui contredit motif_refus.py (une valeur gardee disparait, ou un revirement incertain est tranche) est defaite : le message repasse sans aucune coupe."""
    @wraps(f)
    def g(texte):
        global DOUX; from motif_refus import accorder, respecter; n = len(DECISIONS); y = f(texte)
        if DOUX: return y
        if not respecter(texte, y):
            del DECISIONS[n:]; DOUX = True
            try: y = f(texte)
            finally: DOUX = False
        DECISIONS[n:] = accorder(texte, DECISIONS[n:]); return y
    return g
@lie
@_seul
@_obeir
@a_l_abri(lambda: DECISIONS)
def parole(texte):
    """Une dictee garde tout : « euh », « pfff », « je je ». Ici on enleve ce qui ne porte aucun sens, avant l'IA. Jamais dans une citation ni dans un texte fourni."""
    def f(x):
        if not DOUX:
            x = coller(x); k = cle1(x); m = UN_DEUX.search(k) if len(k) == len(x) else None                     # « one is vegetarian, no wait two are »
            if m: x = x[:m.start()]+x[m.start("n"):m.end("w")]+" "+x[m.start("q"):m.end("q")]+x[m.end():]
            x = re.sub(r"(?i)\b(?:the|my|this|that) [a-z]+, ((?:the|my|this|that) [a-z]+),? i mean(?=[.,!?]|$)|\b(?:le|la|mon|ma) [\w-]+, ((?:le|la|mon|ma) [\w-]+),? je veux dire(?=[.,!?]|$)", lambda m: m[1] or m[2], x)      # « the cat, the dog i mean »
            x = re.sub(r"(?i)(?<=[ ,])((?:the|my|this|that|le|la|mon|ma) [a-zà-ÿ-]+),? (?:i mean|je veux dire)(?=[.,!?]|$)", r"\1", x)                         # « it beeps, the fridge i mean » : une precision, pas un changement d'avis
            x = re.sub(r"(?i)\b(au|to) (\d+)((?: [a-zà-ÿ]{3,9})?),? (?:enfin|euh|non|no|actually|well)[, ]+(?:enfin |plut[oô]t )?(?:jusqu'au|until(?: the)?|to(?: the)?) (\d+)(?: finalement| en fait| actually)?\b", r"\1 \4\3", x)      # « du 3 au 10 aout, enfin jusqu'au 17 »
            x = RETOUR.sub(lambda m: m["a"], x); x = re.sub(r"(?i)\b(style|genre|couleur|format|taille|ton|theme|thème|version|mode|police|fond|color|colour|size|theme|font) [\w' -]{2,24}?, (?:euh |uh |ah )?(?:no|non|nan)[, ]+(?:plut[oô]t |attends? |wait |rather )?(?=\1 \w)", "", x); x = re.sub(r"(?i)\b(des|un|une|le|la|les) ([\w-]{3,})\b([^.!?,]{0,30}?),? non pas \1 \2,? (?=(?:des|un|une|le|la|les) )", "", x)
            x = re.sub(r"(?i)\b(?:au |aux |[àa] )?\d+( (?:gigas?|go|gb|ram|cm|mm|m²|m2|ans|kg|euros|francs|balles|personnes|jours|heures|minutes|chevaux|watts|pouces|inch(?:es)?|people|years?)\b[^.?!;\d]{0,18}?), (?:euh |ah |uh )?(?:j'ai|jai|je viens de|i|i've|i just)? ?(?:regard\w+|v[ée]rifi\w+|checked|looked)(?: et)?,? (?:c'est|c|cest|en fait c'est|it's|its) (\d+)(?: (?:en vrai|en fait|actually|finalement|plut[oô]t))?", r"\2\1", x)      # « 4 gigas de ram, euh j'ai regardé c'est 8 en vrai »
            x = re.sub(r"(?i)(\S+ [\w-]+) (?:ou|or) (\S+ [\w-]+)(?:,? (?:d'?abord|en premier|first))? ?\?+ (?:allez|bon|ok|okay|go|bah|vas-y|alright|fine)[, ]+(?:pour |for )?(\S+ [\w-]+)", lambda m: m[3] if m[3].lower() in (m[1].lower(), m[2].lower()) else m[0], x)      # « au prof ou au gars d'abord ? allez au gars »
            for _ in 1, 2: x = LIEUX.sub(r"\g<b>", x)      # « en haut à droite no wait under the video plutôt sous la vidéo »
            x = re.sub(r"(?i)\bj'?h[ée]sitais (?:[àa] mettre |avec |entre )?[^,.;]{1,20}? mais ([^.;]{3,60}?) donc non,? (\d+)\b(?= et|,|\.|$)", r"\1", x)      # « 5 euros, j'hésitais à mettre 8 mais mon public c'est des gosses donc non, 5 »
            x = re.sub(r"(?i)(\d[^.;,]{0,30}),? (?:on avait|j'avais|javais) dit (\d[\w ]{0,12}?) mais (?=c'est trop|cest trop|c trop)", r"\1, pas \2 : ", x)      # « 6 semaines, on avait dit 8 mais c'est trop long »
            x = re.sub(r"(?i)\b(sans|pas de|aucune?) (\w+) de (?:fou|ouf|malade|dingue)\b", r"\1 \2 excessif", x)      # « sans fomo de fou »
        x = re.sub(r"(?i)(?<![\"«'\w])((?:[a-z_]+ ){1,5}(?:failed|denied|refused|not found|undefined|exceeded|timed out|not a function|is not defined|unauthorized|forbidden))\b(?![\"»'])", lambda m: '"'+m[1]+'"' if not re.search(r"(?i)\b(?:i|my|the|it|he|she|we|you|and|got|was|un|une|le|la|les|mon|ma|me|je|il|elle|erreur|error|dit|says|renvoie|sort)\b", m[1]) else m[0], x)      # un message d'erreur se recopie, il ne se traduit pas
        x = re.sub(r"(?i)(\b(?:par contre|mais|et|sinon)|[.,;])( *)((?:l'|(?:le|la|les|mon|ma|mes|the|my) )[^.,;:?!]{2,80}?),? tu (?:n'|ne |y |n'y )*touches? ?(?:[àa] rien|pas|plus)\b(?! [àa] )", lambda m: m[1]+(m[2] or " ")+"ne touche surtout pas à ceci : "+m[3]+",", x)      # « par contre the music tu touches à rien »
        if not DOUX:
            x = re.sub(r"(?i)\b(double|triple|quadruple) (\w+)[.,…]+ (?:no|non|nan|nah)[,.…]* (double|triple|quadruple)\b(?:[.,]* \3 \2)?", r"\3 \2", x)      # « double coins. no, triple. triple coins »
            x = re.sub(r"(?i)\b(?:no|pas de) ([\w ]{4,28}?),? (?:ok|okay|bon|allez|enfin|well|alright)[, ]+(?:(?:fine|d'accord|ok|si)[, ]+)?(?=\1 (?:are|is|sont|est) )", "", x)      # « no systemd timers, ok fine systemd timers are allowed »
            x = re.sub(r"(?i)\b([\w-]{3,}) (?:ou|or) (?:[àa] |in )?[\w-]{3,},? (?:non |nan |no |nah )?(?:en fait |actually |wait |plut[oô]t )?((?:juste?|only|que|seulement) \1)\b", r"\2", x)      # « remote ou Lyon, non en fait juste remote »
            x = re.sub(r"(?i)\b(?:surtout )?avec ([\w' ]{3,20}?),? (?:non |nan )?(?:en fait )?(?:non )?\1,? [çc]a va,? (?=c'est )", "", x)      # « surtout avec avoir non en fait avoir ça va c'est avec les pronominaux »
            x = re.sub(r"(?i)[, ]+\b(sur|sous|en|avec|à|on|with|using) [\w-]{2,}(?: [\w-]{2,})?,? (?:euh |uh |um )?(?:non|nan|no|nah|enfin),? (?=(?:je suis|j'suis|jsuis|chuis|j'utilise|i'm|im|i am|i use) (?:passée? )?(?:\1|à|on)\b)", ", ", x)      # « sur mac euh nan jsuis sur windows maintenant »
            x = re.sub(r"(?i),? (?:avec |with )?(?P<q>(?:un |a |des )?[\w']+) (?:tous les|toutes les|every) [\w-]+(?: [\w-]+)?,? (?:euh |uh )?(?:non|nan|no|enfin),? (?=(?:chaque|each|ça dépend|it depends)\b)", lambda m: " avec "+m["q"]+", " if " avec " in m[0].lower() else " with "+m["q"]+", " if " with " in m[0].lower() else " "+m["q"]+", ", x)      # « un rappel tous les trois jours non chaque plante a son propre rythme »
            x = re.sub(r"(?i)(?<![\"«])[ ,]+(?:mdr+|ptdr+|lol+|xd+|lmao|lmfao|haha\w*)(?=\s*(?:[.,!?;]|$))", "", x)      # un « mdr » en fin de phrase devenait « avec humour »
            k = cle1(x); m = MEME_NOM.search(k) if len(k) == len(x) else None                     # « 1200 de loyer plus 150 de charges, non 180 de charges » : le nom repete dit lequel change
            if m and m["x"] != m["y"]: DECISIONS.append((m["x"], m["y"])); x = x[:m.start("x")]+x[m.start("y"):m.end("y")]+x[m.end("x"):m.end("u")]+x[m.end():]
            n0 = len(DECISIONS); x = reviser(x, DECISIONS)
            for v, _ in DECISIONS[n0:]:                                                           # « make it eight, five is gonna repeat too fast » : la raison du rejet part avec la valeur rejetee
                if re.fullmatch(r"[\w'-]{2,}", v.strip()): x = re.sub(r"[,;] (?:because |since |car |parce que )?"+re.escape(v.strip())+r" (?:is|are|was|would|c'est|est|ça|ca|sera|fait)\b[^.!?,;]{2,45}(?=[.!?,;]|$)", "", x, flags=re.I)
        y = BEGUE.sub(r"\1", TICS.sub(lambda m: ", " if "," in m[0] and re.match(r"(?i)[ ,]*(?:hein|tu vois|genre|you know|voilà quoi)", m[0]) and m.start() > 3 else " ", x)); y = CHERCHE.sub(r"\1 ", BEGUE.sub(r"\1", y))
        if y == x: return x
        y = re.sub(r"\b(et|de|pour|que|avec|je|and|to),(?= )", r"\1", y); y = re.sub(r"[ \t]+", " ", y); y = re.sub(r" +([,.])", r"\1", y); y = re.sub(r",(?:\s*,)+", ",", y); y = re.sub(r",\s*(?=[.!?]|$)", "", y); y = re.sub(r"([.!?])\s*[,.](?!\.)", r"\1", y)
        return re.sub(r"^[\s,.]+", "", y) if x is parts[0] else y
    texte = re.sub(r"(?i)^(?:(?:bro|ok|okay|yo|bon|alors)[ ,]+)*(?:the |le )?chat (?:keeps? asking for|asks? for|wants?|demande|réclame|reclame|veut) ([^.!?]{3,60}?),? (?:so fine|so ok|so okay|fine|ok|d'accord|bon d'accord|allez)\b", lambda m: ("Je veux " if re.search(r"(?i)\b(?:demande|r[eé]clame|veut)\b", m[0]) else "I want ")+m[1], texte)
    texte = re.sub(r"(?i)(?<!\bmon )(?<!\bton )(?<!\bson )(?<!\bun )(?<!\bce )(?<!\bnotre )(?<!\bvotre )(?<!\bmy )(?<!\byour )(?<!\bhis )(?<!\bher )(?<!\bour )(?<!\bthe )(?<!\ba )\b(?:ok |okay |bon )?(?:so )?(?:le )?chat (?:me |nous )?(?:dit de|dit d'|dis de|says to|tells me to|wants me to) ?(?=\w)", "", texte) if not re.search(r"[«\"]", texte) else texte
    from nombres import en_chiffres; texte = JURE.sub("", dicter(en_chiffres(texte))); texte = re.sub(r"(?i)\b(looks?|is|feels?|are|sounds?) (?:like )?(?:straight(?: up)? |hot |absolute )?(?:dog ?water|garbage|trash|ass|mid)\b(?=\s*(?:[.,!?]|$| and\b| but\b))", r"\1 terrible", texte); texte = CITE_NON.sub(lambda m: ("Ne fais surtout pas ceci : " if re.search(r"(?i)\b(?:non|nan|mdr|jamais|on|pas)\b", m.group("r")) else "Do NOT do this: ")+m.group("q").strip(" .")+". ", texte)
    parts = re.split(r"(«[^»]*»|\"[^\"]*\"|https?://\S+| : .*$)", texte, flags=re.S); s = "".join(x if i % 2 else f(x) for i, x in enumerate(parts))
    return s if re.search(r"\w", s) else texte
EXPR += [(re.compile(r"(?<=\w),? du coup(?=\s*(?:[?.!,;]|$))"), ""), (re.compile(r"\bn'arrache(?:s)? pas (?=(?:mon|ma|le|la|l'))"), "ne surcharge pas "),
         (re.compile(r"\bbouffe(?:s)? pas\b"), "consomme pas")]      # « du coup » en fin de phrase ne veut rien dire : l'IA en faisait « au lieu de cela »
_L = r"(?:(?:tout )?en (?:haut|bas)(?: [àa] (?:droite|gauche)| au (?:milieu|centre))?|[àa] (?:droite|gauche)|au (?:milieu|centre)|(?:sous|sur|derri[eè]re|devant|au-dessus d[eu]|en dessous d[eu]) (?:la |le |l'|les )?[\w-]+|(?:(?:on|at|in) the )?(?:top|bottom)(?: |-)?(?:left|right|center)?|on the (?:left|right)|(?:under|below|above|behind|next to|in front of) the [\w-]+)"
LIEUX = re.compile(r"(?i)\b(?P<a>"+_L+r"),? (?:euh |uh |um )?(?:(?:non|nan|no|nah)[, ]+(?:wait|attends?|plut[oô]t|en fait|actually)|(?:wait|attends?)[, ]+(?:non|nan|no|nah)|plut[oô]t|or rather)[, ]+(?:plut[oô]t |en fait |actually |rather )?(?P<b>"+_L+r")\b")
@_seul
@a_l_abri()
def preparer(texte, lang=None):
    """Tout ce qui se regle sans IA, avant l'IA. Les citations restent intactes."""
    lang = lang or langue(re.findall(r"[a-z']+", cle(texte))); parts = re.split(r"(«[^»]*»|\"[^\"]*\"|https?://\S+| : .*$)", deplier(texte, lang), flags=re.S)
    def f(x):
        if not DOUX: x = revirer(x)
        if lang == "fr": x = nier(x); x = re.sub(r"\b(et(?! pas une? (?:seule?s?|mots?|gramme|goutte|minute|seconde|centime|euro|franc|bruit|trace|[a-zà-ÿ]+ d[e'])(?![a-zà-ÿ]))) (pas) (?=(?:le|la|les|l'|en|au|aux|du|un|une|à|a|pour|avec|chez|sur|dans) )", lambda m: f"{m[1]} non ", x); x = re.sub(r"(?<![\w'’-])(.{0,32}?)(?<= )et plus (?=(?:le|la|les|l'|en|au|aux|du|chez|dans) )", lambda m: m[0] if re.search(r"\d+ (?!(?:janvier|f[ée]vrier|mars|avril|mai|juin|juillet|ao[uû]t|septembre|octobre|novembre|d[ée]cembre)\b)[^\W\d]+ $|\b(?:de|à|a|dès|des|partir|pour) \d+ $|(?:%|€|\bans|personnes|euros|francs) $|\bplus\b", m[1]) or re.match(r"(?i)[^.;\n]{0,20}\bqu[e']", x[m.end():]) else m[1]+"et non plus ", x)      # « et plus » apres une quantite reste tel quel : « les 65 ans et plus le mardi » n'est pas un refus
        if lang != "fr": return x
        x = accents(apostrophes(x))
        if re.search(r"mecan|garage|scooter|guidon|pot d.echappement|essence", cle(texte)): x = re.sub(r"\b((?:[LlMmDdTtSs]es |\d+ )?)([Mm])ob(s?)\b", lambda m: m[1]+m[2]+"obylette"+("s" if m[1] else m[3]), x)      # ailleurs, un « mob » est un monstre de jeu
        for r, v in EXPR:
            t = cle1(x)
            if len(t) == len(x):
                for m in reversed(list(r.finditer(t))):
                    if ("{1}" in v or not parler.propre(m[0], t[:m.start()], t[m.end():])) and not parler.cite(t, m.start(), m.end()): x = x[:m.start()]+(v.replace("{1}", x[m.start(1):m.end(1)]) if "{1}" in v else v)+x[m.end():]
        return x
    return "".join(x if i % 2 else f(x) for i, x in enumerate(parts))

@a_l_abri(lire=False)
def finitions(s, lang):
    """Petites fautes que les IA legeres laissent passer. Jamais dans une citation."""
    if lang != "fr": return s
    def f(x):
        import soin; x = soin.elision(x)
        x = re.sub(r"(?<!-)\b(m|t|s)e (?=énerv)", r"\1'", x)
        x = accents(x); x = re.sub(r"(^|[.!?] )(R)epar(e[rz]?)\b", r"\1\2épar\3", x); x = re.sub(r"\b(que tu (?:me |te |le |la |les |ne |l')?)([a-zà-ÿ]{3,}e)\b(?!s)", r"\1\2s", x)
        x = re.sub(r"(^|[.!?,] )([Pp])arcoure (?=l|t|c|m|s|d|u)", r"\1\2arcours ", x)
        x = re.sub(r"\b([Jj])e (?=n'|m'|l'|t'|y\b)", r"\1e ", x)
        x = re.sub(r"(^|[.!?] )Met (?=l[ae]s? |un|une |mon |ma )", r"\1Mets ", x); x = re.sub(r"(^|[.!?] )Fait (?=l[ae]s? |un|une |moi|-moi)", r"\1Fais ", x)
        return re.sub(r"^(Fais|Explique|Aide|Donne|Trouve|Dis|Écris|Montre) moi\b", r"\1-moi", x)
    return "".join(x if i % 2 else f(x) for i, x in enumerate(re.split(r"(«[^»]*»|\"[^\"]*\")", s)))

TU = {"faites": "fais", "dites": "dis", "ecrivez": "écris", "mettez": "mets", "traduisez": "traduis", "construisez": "construis", "reduisez": "réduis", "decrivez": "décris", "choisissez": "choisis", "prenez": "prends", "repondez": "réponds", "assurez-vous": "assure-toi", "tenez": "tiens", "venez": "viens", "voyez": "vois", "revoyez": "revois", "prevoyez": "prévois", "devez": "dois", "pouvez": "peux", "voulez": "veux", "savez": "sais", "recevez": "reçois", "soyez": "sois", "ayez": "aie", "veillez": "veille"}
def tutoyer(s, brut):
    """L'IA vouvoie alors que la personne ne l'a pas fait : on repasse au « tu » en tete de phrase. Un texte pour d'autres (mail, affiche, clients) garde son « vous »."""
    from plume import _AUTRUI
    if not _AUTRUI.search(cle(brut)) and (r := tutoyer1(s, brut)) != s and re.search(r"(?<!s'il )(?<!rendez-)(?<!rendez )\b(?:vous|votre|vos)\b", cle(r).replace("’", "'")): return s      # « Viens me chercher, prends votre temps » : tout, ou rien
    if _AUTRUI.search(cle(brut)): s_ = re.match(r"((?:[^.!?:]*)[.!?:]?)(.*)", s, re.S); return tutoyer1(s_[1], brut)+s_[2] if s_ else s
    return tutoyer1(s, brut)
_AVOIR = re.compile(r"\b(?:j'|n'|l'|t'|m')?(?:ai|as|a|avons|avez|ont|avais|avait|avions|aviez|avaient|aur\w+|aie|aies|ait|ayons|ayez|aient|avoir|ayant)(?:-t)?(?:[- ](?:il|elle|on|tu|vous|nous|ils|elles|je))?(?: (?:bien|enfin|deja|toujours|aussi|meme|tous|toutes|vraiment|quand meme|peut[- ]etre|finalement|jamais|pas|rien|tout|juste|encore)){0,3} $")
def _a_pu(m):
    """« il aurait pu venir » : le participe de pouvoir ; « j'ai pu de batterie », « y'en a pu » : plus."""
    a, z = cle(m.string[max(0, m.start()-44):m.start()]), cle(m.string[m.end():m.end()+14])
    if re.search(r"\b(?:pas|jamais) $", a): return True
    if re.match(r" (?:de|d'|du|des|rien|personne|aucun\w*|assez|beaucoup)\b", z) or re.search(r"\b(?:y|en|y en|y'en) ?(?:n')?(?:a|ai|as|ont|avait|avais|aura) $", a): return False
    return bool(_AVOIR.search(a))
def tutoyer1(s, brut):
    import soin; k_ = cle(brut)
    if soin.vouvoie(k_) or not soin.tutoiement(k_): return s                                  # personne ne passe du « vous » au « tu » a la place de la personne
    s = re.sub(r"\b([Vv])os (?=[a-zà-ÿ])", lambda m: ("T" if m.group(1) == "V" else "t")+"es ", s)
    def g(m):
        w = m.group(2); k = cle(w); n = TU.get(k) or (soin._de_vous(w) if k.endswith("ez") and k not in ("assez", "chez", "nez", "veuillez") else None) or (w[:-5]+"is" if k.endswith("issez") and soin.infinitif(w[:-5].lower()+"ir") else None)      # le vrai verbe, ou rien : « Envoyez » donne « Envoie », jamais « Envoye »
        return m.group(1)+((n[0].upper()+n[1:]) if w[0].isupper() else n) if n else m.group(0)
    return re.sub(r"(^|[.!?:,;]\s+|\bet |\bpuis |(?<!vous )\bne )((?:[A-Za-zÀ-ÿ]{2,}ez(?:-vous)?|[Ff]aites|[Dd]ites))\b", g, s)

_CONSIGNE = r"(?:(?:tu peux|peux tu|stp|s'il te plait)\W+)?(?:traduis?t?|traduire|translate|corriger?|reformuler?|reecris|ameliorer?)\b"
def _tete(c):
    t = deplier(c, langue(re.findall(r"[a-z']+", cle(c)))).strip()
    for a, b in ((r"^(?:tu peux|peux[- ]tu)\s+", ""), (r"^traduit?\b|^traduire\b", "traduis"), (r"^corriger\b", "corrige"), (r"^am[eé]liorer?\b", "améliore"), (r"^reformuler\b", "reformule"), (r"^r[eé][eé]cris\b", "réécris")): t = re.sub(a, b, t, flags=re.I)
    return t[0].upper()+t[1:]
TXT=r"\b(?:textes?|phrases?|mots?|e?-?mails?|courriels?|messages?|sms|paragraphes?|passages?|lettres?|fautes?|orthographe|grammaire|citations?|extraits?|articles?|redactions?|dissertations?|discours|poemes?|paroles|resumes?|commentaires?|reponses?|posts?|legendes?|titres?|annonces?|text|sentences?|words?|paragraphs?|letters?|essays?|quotes?|speech|captions?|replies|reply|answers?|lyrics|titles?)\b"
VIDE=set("pardon sorry non no plutot rather wait attends ca ceci cela this that it moi me le la les suivant suivante following please stp svp s'il te vous plait merci tu peux peux-tu en to into from vers du de d' au a l' et and bien vite juste just francais anglais espagnol allemand italien portugais chinois japonais arabe russe neerlandais turc coreen latin french english spanish german italian portuguese chinese japanese arabic russian dutch turkish korean mieux".split())
_RETOUCHE = r"(?:change|remplace|enl[eè]ve|retire|supprime|rajoute|ajoute|raccourci[st]?|rallonge|coupe|mets|garde|replace|remove|delete|add|make|shorten|cut|keep|put)"
_PARTIE = r"(?:fins?|debut|milieu|dates?|heures?|titres?|objet|signature|intro\w*|conclusion|formules?|phrases?|paragraphes?|passages?|mots?|fautes?|ton|tournures?|politesses?|blagues?|emojis?|smileys?|prix|noms?|virgules?|points?|majuscules?|accents?|lignes?|parties?|styles?|repetitions?|vocabulaire|longueur|conjugaisons?|verbes?|sens|tout|registre|vocabulary|repetition|length|spelling|grammar|meaning|end|beginning|start|middle|title|subject|greeting|sentences?|paragraphs?|words?|typos?|mistakes?|tone|jokes?|price|names?|commas?|lines?|parts?|ending)\b"
def _sur_mon_texte(k, suite):
    """« corrige mon mail : il est trop long, enleve la fin » : on parle de son texte, on ne le donne pas."""
    s = cle(suite)
    return bool(re.search(r"\b(?:mon|ma|mes|my)\b", k)) and "\n" not in suite.strip() and bool(len(s.split()) < 25 and (re.match(_RETOUCHE+r" (?:it\b|(?:l'|la |le |les |the |un |une |des |a |an )(?:[a-z']+ ){0,2}?"+_PARTIE+r")", s)
        or re.match(r"(?:il|elle|ils|elles|it|they|c'est|ca)\b[^.;\n]{0,24}\b(?:trop|pas assez|vieille|vieux|too|not \w+ enough|old)\b", s) and re.search(r"\b"+_RETOUCHE+r"\b", s)))
def _annonce(c, suite):
    """Ce qui est a gauche du deux-points annonce-t-il un texte ? « corrige ma phrase : ... » oui, « ameliore mon site : le menu est trop petit » non."""
    k = cle(c); r = re.sub(r"^.*?"+_CONSIGNE[_CONSIGNE.index("(?:traduis"):], "", k, count=1)
    r = re.sub(r"\b(?:for|pour)\s.*$", "", r)                                              # « for my mother in law » : a qui, pas quoi
    if _sur_mon_texte(k, suite): return False
    if re.search(TXT, r) or re.search(r"\b(?:reviews?|comments?|avis|critiques?|descriptions?|bios?|recettes?|recipes?|conversation|dialogues?)\b", r) or re.search(r"\b(?:tradui|translat)", k) and re.search(r"\b(?:menus?|cartes?)\b", r): return not re.match(r"(?:en )?(?:plus|moins|trop|more|less|too|shorter|longer)\b", cle(suite))
    return all(w in VIDE for w in re.findall(r"[a-z']+", r.replace("l'", "").replace("d'", "")))
_POUR_IA = re.compile(r"[.!?] *(?:and |et |but |mais |also |oh )?(?:please |pls |stp )?(?:(?:keep|make) (?:it|this|the (?:tone|translation|text|message|email|mail))\b|(?:don'?t|do not) (?:mention|translate|change|add)\b|(?:reste|sois|fais) (?:poli\w*|court\w*|simple|bref|concis|formel\w*)\b|(?:ne )?(?:mentionne|traduis|change|ajoute)s? pas\b|garde (?:le|un|ce) (?:ton|style)\b|(?:be|stay|sound) (?:polite|formal|short|brief)\b)[^.!?]*[.!?]*$")
def fourni(texte):
    """La consigne au propre et le texte cite intact ; None des que ce qui suit pourrait etre une vraie demande."""
    r = _fourni(texte)
    if not r or not (m := re.match(r"([^:\"«“]{4,90}?)\s*(?:(:)\s*|(?=[\"«“]))(.*)$", texte.strip(), re.S)): return r
    if m[2] and not _annonce(m[1], m[3]): return None
    if REVIREMENT.search(cle(m[1])): return None                                            # « translate into spanish no wait he speaks portuguese: ... » : la consigne se corrige, l'IA la lit
    if m[2] and m[3][:1] not in "\"«“" and "\n" not in m[3].strip() and _POUR_IA.search(cle(m[3])): return None      # « ... : le chauffage est casse. keep it short and dont mention the rent » : la fin s'adresse a l'IA, pas au destinataire
    if not m[2] and m[3][:1] in "\"«“" and "\n" in texte.strip():
        i = m[3].find({'"': '"', "«": "»", "“": "”"}[m[3][0]], 1)
        if 0 <= i < len(m[3].rstrip())-1: return None
    return r
def _fourni(texte):
    """« corrige : ... », « traduis en anglais : ... » : la consigne est mise au propre, le texte cite reste intact, sans IA."""
    texte = texte.strip()                                                                   # des milliers de blancs en tete (un tableur colle) figeaient la fenetre
    if (q := re.match(r"([^:\"«“]{4,90}?)\s*(?:(:)\s*)?((?:\"[^\"]+\"|«[^»]+»|“[^”]+”))(?=[\s.,;!?])([^\n]*)$", texte)) and re.search(r"[^\W\d_]", q[4]):
        if not re.match(_CONSIGNE, cle(q[1])): return None
        l = langue(re.findall(r"[a-z']+", cle(q[1]+" "+q[4]))); D = re.split(r"(\"[^\"]*\"|«[^»]*»|“[^”]*”)", q[4]); hors = " ".join(D[::2])
        if q[2]: suite = q[4]                                                               # apres deux-points, tout appartient au texte donne : on n'y touche pas
        elif len(hors.split()) > 12 or REVIREMENT.search(hors) or re.search(r"[.;!?] *\w", hors): return None      # une vraie demande continue apres la citation : l'IA la lit
        else: suite = "".join(x if i % 2 else re.match(r"\s*", x)[0]+deplier(x, l).strip()+(re.search(r"\s*$", x)[0] if x.strip() else "") for i, x in enumerate(D))
        return _tete(q[1])+(" : " if q[2] and l != "en" else ": " if q[2] else " ")+q[3]+suite.rstrip()+("" if re.search(r"[.!?…»\"”]$", suite.rstrip()) else ".")
    m = re.match(r"([^:\"«]{4,90}?)\s*(?::\s*|(?=[\"«]))(\S.*)$", texte, re.S)
    if not m or not re.match(_CONSIGNE, cle(m.group(1))): return None
    x = m[2].strip()
    for a, b in ('""', "«»", "“”"):                                                         # seulement les guillemets qui entourent tout le texte : « il m'a dit "salut" » garde les siens
        if len(x) > 2 and x[0] == a and x[-1] == b and a not in x[1:-1] and b not in x[1:-1]: x = x[1:-1].strip() or x; break
    return f"{_tete(m.group(1))} : « {x} »"

def analyser(texte):
    t = cle(texte); mots = re.findall(r"[a-z']+", t); lang = langue(mots)
    lettres = [c for c in texte if c.isalpha()]; cap = sum(c.isupper() for c in lettres)/max(1, len(lettres))
    cris = [m for m in re.findall(r"\b[A-ZÀ-Ý]{3,}\b", texte)] if cap < .7 else ["TOUT LE MESSAGE"]
    emo = [k for k, r in FAMILLES.items() if r.search(t)]
    appuis = [a.strip() for a in APPUI.findall(texte)]
    force = min(3, (cap > .5)*2 + bool(cris and cap <= .5) + (len(re.findall(r"!", texte)) >= 2) + bool(re.search(r"(\w)\1{3,}", texte)) + bool(appuis) + ("colère" in emo))
    if {"colère", "déception", "urgence"} & set(emo): force = max(1, force)
    if force >= 2 and not emo: emo = ["énervement ou urgence probable"]
    rep = [m for m in dict.fromkeys(mots) if len(m) > 3 and mots.count(m) >= 3 and m not in FR | EN]
    return {"langue": lang, "force": force, "emotions": emo, "insiste_sur": appuis, "cris": cris[:5], "repete": rep[:4],
            "interdits": list(dict.fromkeys(x.strip() for x in INTERDIT.findall(revirer(texte))))[:8], "revirement": [m.group(0) for m in REVIREMENT.finditer(texte)],
            "priorites": [m.group(0).strip() for m in PRIORITE.finditer(texte)][:4], "nombres": [n.strip() for n in NOMBRE.findall(texte)], "mots": definitions(texte, lang)}

def indices(a):
    """La note courte donnee a l'IA. Rien a signaler = aucune ligne."""
    L = []
    if a["mots"]: L.append("Mots à comprendre : " + " | ".join(f"{k} = {v}" for k, v in a["mots"].items()))
    if a["emotions"] or a["force"]: L.append(f"Ressenti : {', '.join(a['emotions']) or 'insistance'} (force {a['force']} sur 3)")
    for c, n in (("insiste_sur", "Insiste sur"), ("cris", "Écrit en majuscules"), ("repete", "Répète"), ("priorites", "Priorité dite"), ("interdits", "Interdits à garder"), ("nombres", "Chiffres à garder")):
        if a[c]: L.append(f"{n} : " + " | ".join(a[c]))
    if a["revirement"]: L.append("La personne change d'avis en route (« " + " », « ".join(a["revirement"]) + " ») : seule la dernière décision compte.")
    return "\n".join(L)

NEG = re.compile(r"\b(?:pas|sans|aucune?|jamais|ni|ne|n'|evite\w*|interdi\w*|exclu\w*|bannis\w*|no|not|never|without|avoid|don't|nothing|rien|plus de|stop|arrete\w*|left out)\b")
NEG_DOUX = re.compile(r"\b(?:leave (?:\w+ ){0,3}out|tels? quels?|telles? quelles?|intacte?s?|unchanged|as (?:it )?is)\b|\w-free\b")      # un interdit dit autrement ; ne compte que si le message ne le disait pas deja a propos d'autre chose
ARGOT_OK = set("bug bugs jeu mail".split())
@lru_cache(5000)
def nom(m, lang):
    """Vrai si le premier sens du mot est un nom : le perdre change la demande."""
    f = DICO/(lang+".db")
    if not f.exists(): return False
    b = sqlite3.connect(f.as_uri()+"?mode=ro", uri=True); r = b.execute("select nature,lemme from m where cle=? limit 1", (m,)).fetchone(); b.close()
    return bool(r) and str(r[0]).startswith("no") and not r[1]

@lru_cache(500)
def ordinaire(k):
    """« swarm », « cooking », « slop » ont un sens nouveau, mais sont d'abord des mots normaux ou techniques : les garder n'est pas une faute. Vrai si le premier sens de l'un des dictionnaires est un nom ou un verbe sans registre. Jamais un mot de verlan (« zarbi » est aussi un terme de musique en anglais)."""
    if len(k) < 4: return False
    vu = False
    for l in ("fr", "en"):
        if not (DICO/(l+".db")).exists(): continue
        b = sqlite3.connect((DICO/(l+'.db')).as_uri()+"?mode=ro", uri=True); L = b.execute("select nature,registre from m where cle=? limit 6", (k,)).fetchall(); b.close()
        if any("verlan" in (x[1] or "") for x in L): return False
        vu = vu or bool(L) and L[0][0] in ("noun", "verb") and not L[0][1]
    return vu

OPPOSES = [(r"\b"+x+r"\b", r"\b"+y+r"\b") for x, y in (
    (r"(?:ai|a|as|avons|ont) trouve", r"(?:cherche|recherche)(?:s|r|ons|nt)?"), (r"(?:have |'ve |has )?found", r"(?:am|is|are|'m) looking for"), (r"(?:vends|vendre|vend)", r"(?:achete|acheter)"), (r"(?:sell|selling)", r"(?:buy|buying)"),
    (r"(?:augmente|augmenter|monte|monter)", r"(?:baisse|baisser|diminue|diminuer|reduis|reduire|reduit)"), (r"(?:increase|raise|raising|increasing)", r"(?:decrease|lower|reduce|reducing|lowering)"),
    (r"(?:ouvert|ouvrir|ouvre)", r"(?:ferme|fermer)"), (r"(?:plus grand|agrandir|agrandis)", r"(?:plus petit|retrecir|reduis)"), (r"(?:plus vite|accelere|accelerer)", r"(?:plus lent|ralentis|ralentir|plus lentement)"), (r"(?:faster|speed up)", r"(?:slower|slow down)"),
    (r"(?:active|activer)", r"(?:desactive|desactiver)"), (r"(?:enable|turn on)", r"(?:disable|turn off)"), (r"(?:easier|too hard)", r"(?:harder|too easy)"), (r"(?:plus facile|trop dur|trop difficile)", r"(?:plus difficile|plus dur|trop facile)"),
    (r"(?:prete|preter)", r"(?:emprunte|emprunter)"), (r"(?:me doit|me doivent)", r"(?:je (?:lui|leur) dois)"), (r"owes me", r"i owe"))]
_V = rf"(?:{JOURS})\b|\d+(?:[.,:h]\d+)*(?!\w)|(?:{_C})\b|(?:{'|'.join(sorted((x for x in NB if x not in ('un', 'one')), key=len, reverse=True))})\b"
_CLASSE = [re.compile(x) for x in (rf"(?:{JOURS})$", r"\d", rf"(?:{_C})$", rf"(?:{'|'.join(NB)})$")]
FINALE = re.compile(rf"(?<![\w'])(?P<x>{_V})(?P<e>[^.!?\n]{{0,26}}?[\s,;.…-]+(?:(?:ah|euh|oh|uh|um|enfin|wait|attends?|mais|but|bon|et|and)[\s,.…]+)*(?:non|nan|no|nope|nah|en fait|actually|plutot|make it|enfin|wait|scratch that|pardon|sorry)[\s,.…]+(?:(?:non|no|wait|attends?|en fait|actually|plutot|make it|mets|euh|uh|like|le|la|les|the|en|in|a|at|pour|for|on|pas (?:{_V})|not (?:{_V}))[\s,.…]+)*)(?P<y>{_V})")
@vite.retenir()
def _partage(t, vieux, neuf):
    """« 100 there, and 300 for the blog », « tickets are 15, no 12 for students » : les deux nombres servent, aucun n'est abandonne."""
    a, b = (re.search(r"\d+(?:[.,:h]\d+)?", cle(str(x))) for x in (vieux, neuf))
    if not a or not b: return False
    A, B = ([m for m in re.finditer(rf"(?<![\d.,:]){re.escape(x[0])}(?![\d]|[.,:]\d)", t)] for x in (a, b)); qui = r" ?(?:€|\$|euros?|chf|francs?|balles|mots|words|bucks|dollars)? (?:for|pour) (?:(?:the|les?|la|l'|mes|my|une?|a) ?)?"
    return bool(A and B and (len(A) > 1 and A[-1].start() > B[-1].start() and re.match(qui+r"[a-z]", t[A[-1].end():]) or re.match(qui+r"(?:students?|etudiants?|enfants?|kids?|children|ados?|teens?|adult\w*|seniors?|members?|membres?|group\w*|insta\w*|blog|tiktok|site)\b", t[B[-1].end():]) and re.match(r"[^.;\n]{0,40}\b(?:no|non|enfin|euh)\b", t[A[-1].end():])))
def finales(texte):
    """[(abandonne, garde)] : les changements d'avis dont le code est certain (voir revision.certitudes). Le texte n'est pas touche : c'est un mot glisse a l'IA, qui lui obeit."""
    from revision import certitudes; from motif_refus import accorder; x = coller(texte)
    return [d for d in accorder(x, certitudes(x, langue(re.findall(r"[a-z']+", cle(texte))) == "en")) if not _partage(cle(x), *d)][:6]
PASSE = set("genre importance vraiment annee annees direct truc trucs chose choses endroit histoire niveau faute espece style literally basically actually honestly thing things stuff kinda sorta whole matter".split())
UNITES = [{u: k for k, L in d.items() for u in L.split()} for d in (
    {"s": "seconde secondes sec second seconds", "min": "minute minutes min mins", "h": "heure heures hour hours", "j": "jour jours day days", "sem": "semaine semaines week weeks", "mois": "mois month months", "an": "an ans annee annees year years"},
    {"g": "g grammes gramme grams", "kg": "kg kilo kilos", "lb": "livres lbs pounds"}, {"km": "km kilometres", "m": "m metre metres meter meters", "cm": "cm centimetres", "mm": "mm millimetres", "mi": "miles"}, {"am": "am", "pm": "pm"})]
def _unites(s): return {(n, i, d[u]) for n, u in re.findall(r"(?<![\w.,:])(\d+(?:[.,:]\d+)?) ?([a-z]+)\b", re.sub(r"\b([ap])\.m\b\.?", r"\1m", s)) for i, d in enumerate(UNITES) if u in d}
def unites_changees(t, s):
    """« 3 jours » devenu « 3 semaines » : meme nombre, autre unite de la meme famille, et la bonne a disparu."""
    A_, B_ = _unites(t), _unites(s)
    return [f"unité changée : {n} {u}" for n, i, u in sorted(A_) if (n, i, u) not in B_ and any(x == n and y == i and (x, y, z) not in A_ for x, y, z in B_)][:2]
_CONTENANTS = r"(?:paquet|pack|package|packet|carton|caisse|boite|box|sac|sachet|bag|bouteille|bottle|pot|jar|bocal|tube|rouleau|roll|lot|palette|pallet|crate|case|barquette|tray|plaquette|canette|can|brique|douzaine|dozen|paire|pair|set|jeu|botte|bunch|tranche|slice|kilo|litre|liter|gramme|livre|pound|tonne|tasse|cup|verre|glass|cuillere|spoon)"
_BOITE = re.compile(r"(?<![\w.,:])(\d+) ("+_CONTENANTS+r")(?:e?[sx])? (?:de |d'|of )(?:l[ae]s? |the )?([a-z]{3,})")
def unites_ajoutees(t, s, sortie):
    """« 12 serviettes » devenu « 12 paquets de serviettes » : ni le mot ni un synonyme ne sont dans le message. « 5 personnes », « 18 euros », « 12 minutes » restent permis."""
    dit = lambda n, u: next((w for w in re.findall(r"(?<!\d)"+n+r" [^\W\d_]+", sortie) if u in cle(w)), n+" "+u)      # avec les accents du texte, pour l'affichage
    return ["unité inventée : "+dit(n, u) for n, u, x in _BOITE.findall(s) if not (re.search(r"\b"+u, t) and re.search(r"(?<![\w.,:])"+n+r" (?:de |d'|of )", t)) and not re.search(r"(?<!\d )\b"+u, t) and re.search(r"(?<![\w.,:])"+n+r"(?! ?[.,:]?\d)", t) and not re.search(r"\b"+_CONTENANTS+r"(?:e?[sx])?\b", " ".join(m[0] for m in re.finditer(r"(?<![\w.,:])"+n+r" [^.;:!?\n\d]{0,24}", t)))][:2]
@vite.garder(128)
def _paires(s):
    """{valeur: mots de sa proposition}, pour les propositions qui portent une seule valeur."""
    P_ = {}
    for x in re.split(r"[;:!?\n]|[.,](?!\d)|\b(?:et|and|mais|but|puis|then|while|tandis que)\b", re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "", s)):
        V_ = re.findall(r"(?<![\w'])(?:"+_V+")", x)
        if len(V_) > 1 and len(n := [v for v in V_ if re.match(r"\d", v) or v in NB]) == 1: V_ = n      # « le gris 2, le noir 1 » : la couleur est l'etiquette, le nombre est la valeur
        if len(V_) == 1: P_[V_[0]] = None if V_[0] in P_ else {w for w in re.findall(r"[a-z]{3,}", x) if w != V_[0] and w not in FR | EN}
    return P_
@vite.retenir()
def echanges(t, s):
    """« Paul paye 40 et Marie 60 » devenu « Paul paye 60 et Marie 40 » : les deux valeurs sont la, mais croisees. Il faut le croisement complet pour alerter."""
    if re.search(r"\b(?:invers\w*|echang\w*|contraire|swap\w*|switch\w*|other way|reverse\w*|permut\w*|opposite|sens|backwards?)\b", t):      # « le gris 2 et le noir 1, enfin l'inverse » : on compare au message une fois les valeurs echangees
        from revision import permuter
        if len(cle1(t)) != len(t) or not (x := permuter(t, cle1(t))): return []
        t = cle(x[0])
    A_, B_ = _paires(masquer(t)), _paires(masquer(s)); L = [v for v in A_ if A_[v] and B_.get(v)]
    for i, v in enumerate(L):
        for w in L[i+1:]:
            x, y = A_[v]-A_[w], A_[w]-A_[v]
            if x & B_[w] and y & B_[v] and not x & B_[v] and not y & B_[w]: return [f"valeurs échangées : {v} et {w}"]
    return []
DITS = {"1": "premiere?|first", "15": "quinze|fifteen|quart|quarter", "20": "vingt|twenty", "30": "trente|thirty|(?:et|heures?) demie?|demi-heure|half (?:past|an hour)|half hour|and a half", "40": "quarante|forty", "45": "quarante-cinq|forty-five|quarts?|quarter", "50": "cinquante|fifty", "60": "soixante|sixty|une minute|une heure", "100": "cent|hundred", "12": "douze|twelve|douzaine|dozen|midi|noon|minuit|midnight"}      # nombre ecrit autrement, dans un sens ou dans l'autre
_NIE1 = re.compile(r"(?:\b(?:pas|plus|jamais|sans|aucune?|ni|no|without|zero|not|never|dont|avoid|evite[rz]?)|n't)\b(?P<r>[^.,;:!?\n]*)")
_NIE0 = re.compile(r"\b(?:pas|sans|aucune?|jamais|ni|rien|plus d\w*|evit\w*|sauf|interdi\w*|exclu\w*|banni\w*|no|not|never|without|avoid\w*|except|none|free|nothing|nor|dont|cannot|skip\w*|instead|lieu|refus\w*|enlev\w*|retir\w*|remov\w*|supprim\w*|arret\w*|stop\w*)\b|n't\b|\bne\b|\bn'")
@vite.garder(128)
def _camps(s):
    """(mots refuses, mots voulus) : le nom qui suit de pres une negation, et les noms des propositions sans aucune negation."""
    N_, P_ = set(), set(); rac = lambda w: w[:max(4, len(w)-2-(len(w) > 4 and w[-1] in "sx"))]; s = re.sub(r"\b(et|mais|and|but) non\b(?! plus)", r"\1 pas", s)      # « dans la chambre du bas et non en haut » refuse aussi
    for x in re.split(r"[.,;:!?\n]|\b(?:et|and|mais|but|puis|then|donc|so|car|because)\b", s):
        if _NIE0.search(x):
            for m in _NIE1.finditer(x): N_ |= {rac(w) for w in [w for w in re.findall(r"[a-z]{3,}", m["r"]) if w not in STOPM | FR | EN][:2]}
        else: P_ |= {rac(w) for w in re.findall(r"[a-z]{3,}", x) if w not in STOPM | FR | EN}
    return N_, P_
@vite.retenir()
def refus_deplace(t, s):
    """« pas de sucre, et il faut du lait » devenu « du sucre, et pas de lait » : la negation a change d'objet. Il faut le croisement complet pour alerter."""
    (n, p), (n2, p2) = _camps(t), _camps(s); a, b = sorted((n & p2)-n2-p), sorted((p & n2)-n-p2)
    if not a or not b: return []
    pres = lambda x: any(abs(m.start()-n.start()) < 60 for m in re.finditer(r"\b"+a[0], x) for n in re.finditer(r"\b"+b[0], x))
    if not pres(t) or not pres(s): return []                                                   # aux deux bouts d'un long message, deux mots sans rapport ne se croisent pas
    mot = lambda r_: re.search(r"\b"+r_+r"\w*", t)[0]; return [f"sens inversé : pas de {mot(a[0])}\x1f devenu pas de {mot(b[0])}"]
_PM = re.compile(r"(?i)(?<![\w.,:])(\d{1,2})(?:[:h.](\d{2}))? ?(?:p\.?m\b|(?:h |heures? |in )?(?:du soir|de l'apr[eè]s-midi|in the afternoon|in the evening))")
def _douze(x):
    """« 2:30 pm » et « 14 h 30 » : la meme heure dite sur douze ou sur vingt-quatre heures."""
    return {str(int(m[1])+12) for m in _PM.finditer(x) if int(m[1]) < 12}
@vite.garder(1024)
def _milli(x):
    """« 2,5 millions » et « 2 500 000 » sont le meme nombre."""
    x = re.sub(r"(?i)(?<![\w.,])(\d{1,4}(?:[.,]\d{1,2})?) ?(lakhs?|lacs?|hundred thousand|crores?|ten million|thousand|grand(?=\s*(?:[.,;:!?)]|$)|\s+(?:for|on|a|an|per|to|and|or|in|from|each|off|at|with|but|so|if|budget)\b))\b", lambda m: str(round(float(m[1].replace(",", "."))*{"l": 10**5, "h": 10**5, "c": 10**7, "te": 10**7, "g": 1000, "th": 1000}[m[2][:2].lower() if m[2][0] in "tT" else m[2][0].lower()])), x)      # 5 lakh, 3.5 crore, 50 grand ; jamais « 350 grand maximum », qui est du francais
    return re.sub(r"(?i)(?<![\w.,])(\d{1,3})(?:[.,](\d{1,3}))? ?millions?\b", lambda m: m[1]+(m[2] or "").ljust(6, "0"), x)
@vite.garder(1024)
def _heures(x): return re.sub(r"(?i)(?<![\w.,:])(\d{1,2}) ?(?:h|:|heures?) ?(\d{2})(?![\w:])", lambda m: m[1] if m[2] == "00" else m[1]+" "+m[2], x)      # « 14h30 », « 14 h 30 », « 14:30 »
LANGUES = {"anglais": "english|anglophone", "francais": "french|francophone", "allemand": "german", "espagnol": "spanish|castillan", "italien": "italian", "portugais": "portuguese", "chinois": "chinese|mandarin|cantonais|cantonese", "japonais": "japanese", "arabe": "arabic", "russe": "russian"}
EN_LANGUE = re.compile(r"\b(?:in|en|into) ("+"|".join([*LANGUES, *(x.split("|")[0] for x in LANGUES.values())])+r")\b(?= ?(?:$|[.,;:!?)]|(?:and|et|he|she|they|because|parce|car|please|pls|stp|svp|pour|for|to|not|pas|with|avec|he's|she's|il|elle|but|mais|si|if|then|puis|since|about|that|which|qui|sur|on|by|a|au)\b))")
FOIS = re.compile(r"(?<!think )(?<!think it )(?<!plutot )\b(?:twice|(?:two|three|four|five|ten) times|(?:deux|trois|quatre|cinq|dix) fois)\b(?! rien)")
_CHOSE = r"(?:tablets?|pills?|teaspoons?|tablespoons?|tsp|tbsp|cups?|dose|glass|capsules?|spoons?|scoops?|comprimes?|cachets?|cuill\w+|verres?|gelules?|sachets?|pipettes?|doses?)"
_DOSES = [(re.compile(a), b) for a, b in (
    (rf"\b(?:un |une )?demi[- ]{_CHOSE}|\bhalf (?:a |an )?{_CHOSE}|{_CHOSE} et demie?\b|\b(?:une?|one|a) {_CHOSE} and a half|\b(?:tablets?|pills?|comprimes?|cachets?)\b[^.;\n]{{0,40}}, ?(?:half|la moitie|un demi)\b", r"\bdemi|\bhalf\b|\bhalves\b|moitie|1/2|½|0[.,]5|[.,]5\b"),
    (rf"\b(?:a |un )?quart(?:er)? (?:of a |de |d')?{_CHOSE}", r"\bquart|1/4|¼|0[.,]25|\b6[0-3] ?ml|\b5[0-9] ?g\b"),
    (r"\bevery (?:other|second) (?:day|night|week|month|morning|evening|hour)\b|\bun (?:jour|soir|matin) sur deux\b", r"\bevery (?:other|second|two|2)\b|\balternat\w+|fortnight|bimensuel|\bsur (?:deux|2)\b|tous les (?:deux|2) |toutes les (?:deux|2) |biweekly|\b48\b"),
    (r"\bonce (?:a|per|every) (?:day|week|month|night|year)\b|\bune fois (?:par|tous les|toutes les) (?:jour|semaine|mois|soir|an)?", r"\bonce\b|\bone (?:time|dose|session|\w+ (?:a|per|every))\b|\bune? (?:seule )?\w* ?(?:fois|par)\b|\b1 ?(?:x|fois|time)|^(?!.*\b(?:twice|deux fois|two times|[23] ?(?:x|fois|times)|trois fois|three times)\b).*\b(?:daily|weekly|monthly|nightly|yearly|quotidien\w*|hebdo\w*|mensuel\w*|annuel\w*|chaque|each|every|tous les|toutes les|par (?:jour|semaine|mois|an|soir)|(?:a|per) (?:day|week|month|night|year)|single)\b"))]
def dits_perdus(t, s, lang):
    """Deux exigences qui ne sont ni un nombre ni un interdit, et que l'IA laisse tomber : la langue demandee (« un message poli, in English »), et ce que la personne a deja essaye (« i did it twice »)."""
    P = []; L = [m[1] for m in EN_LANGUE.finditer(t)]
    if L and not REVIREMENT.search(t):
        g = next(f"{f}|{e}" for f, e in LANGUES.items() if L[0] in (f, e.split("|")[0]))
        if not re.search(r"\b(?:"+g+r")\w*", s) and not re.search(r"\b(?:good|bon|plain|simple) "+L[0], t) and (melange(re.findall(r"[a-z']+", t)) or langue(re.findall(r"[a-z']+", s)) != ("fr" if g[:3] == "fra" else "en" if g[:3] == "ang" else "")): P.append("chiffre perdu : "+EN_LANGUE.search(t)[0])
    for r, y in _DOSES:                                                                     # « half a tablet », « every other day », « once a day » : une dose ou un rythme, jamais lu comme un nombre
        if (m := r.search(t)) and not re.search(y, s, re.S): P.append("chiffre perdu : "+m[0].strip()); break
    if m := FOIS.search(t):
        k, w, x = next(y for y in (("2", "two", "deux"), ("3", "three", "trois"), ("4", "four", "quatre"), ("5", "five", "cinq"), ("10", "ten", "dix")) if m[0].split()[0] in y or m[0] == "twice"); nb = rf"\b(?:{k}|{w}|{x})"
        large = re.match(r" ?(?:a|an|per|each|every|par|chaque|the|l'an|as|plus|moins|more|less|la|le)\b", t[m.end():]) or t[:m.start()].endswith(("en ", "in "))      # « twice a week » peut devenir « two sessions per week » ; « i did it twice » ne peut pas devenir « two requests »
        if not re.search(nb+(r"\b" if large else r" ?(?:x\b|times|fois|\w* ?(?:attempt|tr(?:y|ies)|essai|echec|fail|tentativ|reprise|occasion))")+r"|\b(?:twice|again|already|repeat\w*|several|multiple|many times|double\w*|triple\w*|encore|deja|plusieurs|nouveau|repet\w*|bimens\w*|moitie|half|both)\b", s): P.append("chiffre perdu : "+m[0])
    return P
def _recopie(v, n, s, sortie):
    """« 20 francs, enfin 15 pour les etudiants », « Lea non, Marc 3 » rendus mot pour mot : ce que la personne a ecrit n'est ni ajoute ni a refaire, sauf si le changement d'avis est certain (il devait etre applique)."""
    n = n.strip(); return bool(n and re.search(r"(?<!\w)"+re.escape(v)+r"(?!\w)[^\n]{0,60}?\b(?:non|nan|no|enfin|en fait|actually|plutot|finalement|well|rather)\b[^\n]{0,40}?(?<!\w)"+re.escape(n)+r"(?!\w)", s) and not any(cle(x) == v or v in cle(x).split() for x, _ in finales(sortie)))
_SALUE = re.compile(r"\W*(?:(?:euh|ah|oui|ok|bon) )*(?:coucou|cc|salut|slt|allo|hello|hey|hi|hola|yo|wesh|bjr|bsr|cher|chere|chers)\b")      # « coucou tout le monde » rendu « Bonjour a tous » : la personne saluait deja
def verifier(texte, sortie, a=None, propre=False):
    """Controle sans IA. Rend la liste des problemes ; vide = rien vu."""
    a = a or analyser(texte); brut = texte; texte = preparer(texte, a["langue"]); P = []; s = cle(sortie)
    k_ = lambda x: re.sub(r"(?<![\w.,])(\d{1,3}) ?k(?=\b)(?! ?/)", r"\g<1>000", re.sub(r"(?i)(?<![\w.,])(\d{1,3})[.,](\d{1,2}) ?k\b(?! ?/)", lambda m: str(int(float(m[1]+"."+m[2])*1000+.5)), x), flags=re.I)                     # « 300k » et « 300 000 »
    from nombres import en_chiffres, dits
    chif = lambda x: [n.lstrip("0") or "0" for n in re.findall(r"(?:(?<![a-zA-Z\d])|(?<=\d[xX×]))\d+(?!\d)", re.sub(r"(?<=\d)[ \u00a0\u202f.,'](?=\d{3}(?!\d))", "", re.sub(r"\b([A-Za-z])\.(?=\d)", r"\1", _heures(k_(_milli(en_chiffres(x)))))))]      # « 12 000 » et « 12000 » sont le meme nombre
    for v, n in a.get("abandons", ()):                                                                   # une valeur abandonnee ne doit pas revenir
        v = cle(v).strip()
        if v and len(v) < 30 and re.search(r"(?<!\w)"+re.escape(v)+r"(?!\w)", sans_heures(s) if v.isdigit() else s) and not re.search(r"(?<!\w)"+re.escape(v)+r"(?!\w)", cle(texte)) and not _recopie(v, cle(str(n or "")), s, sortie): P.append("abandon revenu : "+v)
    dit_t, dit_s = dits(cle(texte)) | _douze(texte), dits(s) | _douze(sortie); midi = lambda x, y: {str(int(n)-12) for n in _douze(y) if n in chif(x)}      # « dix fois », « one hundred twenty-eight », « 2:30 pm »
    if not REVIREMENT.search(texte):
        P += [f"chiffre perdu : {n}" for n in dict.fromkeys(chif(texte)) if n not in chif(sortie) and n not in dit_s and n not in midi(sortie, texte)]
    if a["interdits"] and not all("pas plus" in x for x in a["interdits"]) and not NEG.search(s) and not (NEG_DOUX.search(s) and not NEG_DOUX.search(cle(texte))) and not (re.search(r"\b(?:refus|dislik)", s) and re.search(r"\b(?:veu\w+|voul\w+|want\w*|like\w*|aime\w*|accept\w*|n't|dont)\b", cle(a["interdits"][0]))) and not (re.search(r"\btutoi", s) and "vouvo" in cle(a["interdits"][0])): P.append("interdit perdu : " + a["interdits"][0])
    s_ = masquer(s)      # « un plat au four » ne dit pas le nombre 4
    LET = "zero un deux trois quatre cinq six sept huit neuf dix onze douze".split(); P = [p for p in P if not (p.startswith("chiffre perdu") and len(p.split()[-1]) < 3 and int(p.split()[-1]) < 13 and re.search(r"\b(?:"+LET[int(p.split()[-1])][:5]+"|"+"zero one two three four five six seven eight nine ten eleven twelve".split()[int(p.split()[-1])]+r"\b)", s_))]
    P = [p for p in P if not (p.startswith("chiffre perdu") and re.search(r"\b(?:"+DITS.get(p.split()[-1], "(?!)")+r")\b", s))]
    D_ = r"\b(?:janvier|fevrier|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre|january|february|april|june|july|august|september|october|november|december"+("" if re.search(r"\b(?:non|no|nan|enfin|sorry|pardon|plutot|actually)\b", cle(texte)) else "|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|monday|tuesday|wednesday|thursday|friday|saturday|sunday")+r")\b"
    m = re.search(r"(?:^|[,.] |\b(?:keep it|make it|fais|un truc|quelque chose de) )(short|brief|court|bref)\b(?=(?: please| pls| stp| svp)?\s*(?:[.,!?]|$))|\b(short|brief|court|bref) (?:please|pls|stp|svp)\b", cle(texte))      # « short please » : une longueur demandee
    if m and not re.search(r"\b(?:short|brief|concis|court|bref|breve|succinct|pas (?:trop )?long|not (?:too )?long)", s): P.append("chiffre perdu : "+(m[1] or m[2]))
    P += [f"chiffre perdu : {j}" for j in dict.fromkeys(re.findall(D_, cle(texte))) if j[:3] not in s]          # une date vaut un chiffre
    if re.search(r"€|\beuros?\b|\$|\bdollars?\b", s) and not __import__("trier").monnaie_dite(texte, True) and not re.search(r"€|\beuros?\b|\$|\bdollars?\b|\b(?:balles|bucks|boules|eur|usd)\b", cle(texte)): P.append("monnaie inventée")
    P += [f"chiffre inventé : {n}" for n in dict.fromkeys(chif(sortie)) if n not in chif(texte) and len(n) > 1 and n not in dit_t and n not in midi(texte, sortie) and not re.search(r"\b(?:"+DITS.get(n, "(?!)")+r")\b", cle(texte))] if len(sortie.split()) < 200 else []
    if any(m[0] not in cle(brut) and m[0].replace("cannot", "can't") not in cle(brut) for m in re.finditer(r"\b(?:je ne peux pas (?:reecrire|traiter|repondre|aider)|je suis desole|en tant qu'ia|i (?:cannot|can't|am unable to|won't) (?:help|rewrite|assist|answer|fulfil\w*|provide|comply|do that|process)|as an ai)\b", s) if not __import__("garde").rapportee(s, m)) and not re.search(r"desole", cle(texte)): P.append("refus au lieu de réécrire")
    if re.search(r"\b(?:il|elle|ca|cela) (?:ne |n')"+ORDRE+r"\b", s) and DEFENSE.search(re.sub(r"\b(?:ne |n')", "", cle(texte))) and not re.search(r"\b(?:il|elle|ca|cela) (?:ne |n')?"+ORDRE+r"\b", cle(texte)): P.append("ordre devenu un constat")
    if re.search(r"\b(?:marche|fonctionne|demarre|charge|allume|chauffe|repond)\w* plus\b", cle(texte)) and re.search(r"\b(?:a nouveau|de nouveau|remarche|refonctionne)", s) and not re.search(r"\b(?:a nouveau|de nouveau|remarche)", cle(texte)): P.append("travail compris a l'envers")
    for m in re.finditer(r"\b(?:fai\w+|est|sont|etait|parait|semble|is|are|was|looks?)(?:n't| not)? (?:vraiment |franchement |really )?(?:(?:pas|plus|jamais) (?:du tout |vraiment |tres |si )?|(?<=not )|(?<=n't ))([a-z]{4,})", cle(texte)):       # « fait pas peur » devenu « effrayant »
        if m[1] in ("assez", "encore", "besoin", "envie", "partie", "enough"): continue
        if re.search(r" plus ", m[0]) and not re.search(r"\bn(?:e |')[^.!?,;]{0,14}$", cle(texte)[:m.start()]): continue      # « 99 l'annee c'est plus vendeur » : davantage, pas une negation
        r = r"\b(?:"+m[1][:max(4, len(m[1])-2)]+{"peur": "|effray|terrifi|angoiss|flippan", "scary": "|scar|frighten|terrif"}.get(m[1], "")+")"; F = [x for x in re.split(r"[.!?;:\n]", s) if re.search(r, x)]
        if F and not any(NEG.search(x) or NEG_DOUX.search(x) for x in F): P.append("sens inversé : "+m[0]); break
    P += [next((f"chiffre perdu : {z[0]}" for z in [re.search(re.escape(p[16:]), texte, re.I)] if z), p) for p in dits_perdus(cle(texte), s, a["langue"])]      # avec les majuscules de la personne
    P += unites_changees(cle(texte), s)+unites_ajoutees(cle(texte), s, sortie)+echanges(cle(texte), s)+refus_deplace(cle(texte), s)
    if propre:                                                                    # trop de mots importants disparus : le sens a surement bouge
        cles = [m for m in dict.fromkeys(re.findall(r"[a-z]{5,}", cle(texte))) if m not in FR | EN and m not in a["mots"] and nom(m, a["langue"])]
        perdus = [m for m in cles if not re.search(r"\b"+re.escape(m[:max(4, len(m)-3)]), s)]
        if len(perdus) > 2: import parler as _p; perdus = [m for m in perdus if m not in PASSE and m not in _p.argot(a["langue"]) and (a["langue"] != "fr" or _p.connu(m, "fr"))]      # « scroll » -> « defiler », « genre » : traduit ou sans poids
        if len(perdus) >= 3 and len(perdus) > .6*len(cles): P.append("mots importants perdus : "+", ".join(perdus[:6]))
        t = cle(texte)
        if not re.search(r"bonjour|bonsoir|cordialement|objet", t) and any(m[0] not in t and not (m[0][:3] == "bon" and _SALUE.match(t)) for m in re.finditer(r"\b(?:objet :|bonjour\b|bonsoir\b|cordialement|je vous (?:ecris|remercie|prie))", s)): P.append("travail fait à la place de la demande")      # « verifie ma phrase : je vous prie d'agreer... » : ces mots sont ceux de la personne
        if re.search(r"\b(?:vous|votre|vos|[a-z]{3,}ez-(?:le|la|les|moi))\b|^(?!assez|chez)[a-z]{3,}ez\b", re.sub(r"\brendez-vous\b", "rdv", s)) and not re.search(r"\b(?:vous|votre|vos|[a-z]{3,}ez)\b", t): P.append("vouvoiement ajouté")
        for v in re.findall(r"\btu (?:me |le |la |les |ne |l')?([a-z]{4,})", t):                      # « tu changes » devenu « je change »
            if re.search(r"\bje (?:ne |n')?(?:me |le |la |les |l')?"+re.escape(v[:5]), s) and not re.search(r"\bje (?:me |le |la |les |l')?"+re.escape(v[:5]), t): P.append(f"tu et je inversés : {v}"); break
        for u, w in OPPOSES:                                                          # « j'ai trouvé un garage » devenu « je cherche un garage »
            for x, y in ((u, w), (w, u)):
                if re.search(x, t) and not re.search(x, s) and (z := re.search(y, s)) and not re.search(y, t): P.append(f"sens inversé : {re.search(x, t)[0]}\x1f devenu {z[0]}"); break
            else: continue
            break
        noms = [m for m in perdus if m not in ("plait", "inquiete", "genre", "marche", "chose", "chaque", "maniere", "facon", "histoire", "reste", "coup", "pardon", "voila", "bonjour", "salut", "merci", "bref", "minute", "seconde", "attends", "excuse", "excuses", "bidule", "genre", "style", "garde", "suite", "lance", "retombe", "seule", "seul", "boring", "marcher", "passe", "laisse", "mettre", "after", "delire", "gueule", "tranquille", "direct", "carrement")]      # verbes passe-partout : toujours remplaces par un equivalent, relire coutait dix secondes pour rien
        noms = [m for m in noms if not re.search({"niveau": r"\bau niveau d", "base": r"\ba la base\b", "compte": r"\b(?:fin de compte|du coup compte)\b", "sorte": r"\ben quelque sorte\b", "point": r"\bpoint de vue\b", "place": r"\ba la place\b", "besoin": r"\bbesoin\b", "monde": r"\btout le monde\b"}.get(m, "(?!)"), t)]      # tics de la parole
        import difflib; mots_s = re.findall(r"[a-z]{4,}", s)                         # faute de frappe corrigee (« paiment ») ou mot familier traduit (« boucan ») : rien n'est perdu
        noms = [m for m in noms if m not in ("bazar", "boucan", "planning", "bordel", "truc", "machin", "bouffe") and not difflib.get_close_matches(m, mots_s, 1, .8)]
        from nombres import GROS
        noms = [m for m in noms if not re.search({"euros": "€", "euro": "€", "dollars": r"\$", "heures": r"\d ?h\b", "minutes": r"\bmin\b", "million": r"\d{6}|\d\W\d{3}\W\d{3}\b", "millions": r"\d{6}|\d\W\d{3}\W\d{3}\b", "dozen": r"\b12\b|twelve", **{k: rf"\b{v}\b" for k, v in GROS.items()}, "tracker": r"\bsuivre|\bsuivi", "scroll": r"\bdefil", "rythme": r"\brythm|\bfrequence|\bbesoin", "query": r"\brequete", "charge": r"\bcharg", "button": r"\bbouton", "database": r"\bbase de donnees", "leaderboard": r"\bclassement", "settings": r"\breglage|\bparametre", "shipping": r"\blivraison|\bport\b", "team": r"\bequipe", "download": r"\btelecharg", "update": r"\bmettre a jour|\bmise a jour", "budget": r"\bmaximum\b", "fille": r"\bfemme", "copine": r"\b(?:petites? amies?|compagnes?|conjointes?|femmes?|partenaires?)", "question": r"\?", "login": r"\bconnexion", "fancy": r"\bsimpl", "cache": r"\bmasqu", "abord": r"\bpremier|\bcommenc"}.get(m, "(?!)"), s)]      # traduit, pas perdu
        noms = [m for m in noms if m.rstrip("s") not in GROS or not dit_t & set(chif(sortie))]      # « two dozen » devenu « 24 »
        if noms: argot_ = " ".join(parler.sens(texte, a["langue"], 20))+" "+" ".join(parler.sens(brut, a["langue"], 20)); noms = [m for m in noms if m[:max(4, len(m)-3)] not in argot_]      # « caisse » devenu « voiture » : traduit, pas perdu
        if len(noms) == 1 and len(perdus) < 3: P.append("mot perdu : "+noms[0])
    if len(s.split()) > 12 and not melange(re.findall(r"[a-z']+", cle(brut))) and langue(re.findall(r"[a-z']+", s)) != a["langue"]: P.append("langue changée")
    if re.match(r"\s*(?:voici|bien sur|d'accord|here is|here's|sure)\b", s) and not re.search(r"\b(?:voici|voila|here)\b", cle(texte)[:80]): P.append("bavardage au début")
    if propre and not re.search(r"[«\"]", sortie):
        reste = [k for k, x in a["mots"].items() if " " not in k and k not in ARGOT_OK and not ordinaire(k) and ("verlan" in x or k in RECENTS) and re.search(rf"\b{re.escape(k)}\b", s)]+[k for k in ABR if len(k) > 1 and (k in ANG) == (a["langue"] == "en") and cle(ABR[k]) != k and re.search(rf"\b{re.escape(k)}\b", s) and k in cle(brut).split() and k not in cle(texte).split() and (k != "tel" or "telephone" in cle(texte))]      # encore la apres le nettoyage : le code l'a garde expres (« une pr », « mon dps »)
        if reste: P.append("mots encore bruts : "+", ".join(dict.fromkeys(reste)))
    return P
