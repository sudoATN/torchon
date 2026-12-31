"""La plume : la derniere main sur le texte de l'IA, sans IA et sans jamais changer le sens.
polir(texte, msg, lang) -> texte. Quatre soins : le mot du metier redevient celui de la personne, les lourdeurs tombent, les accents graves vont par paires, la voix reste directe.
Regle de base : une tournure que la personne a dite elle-meme n'est jamais touchee, une citation ou un code non plus, et chaque soin est rejete s'il perd un nombre, un interdit, un nom ou un code."""
import re, sys
from ligature import lie
from collections import Counter
from functools import lru_cache
from pathlib import Path
_ICI = Path(__file__).resolve().parent
if not (_ICI/"soin.py").exists(): sys.path.insert(0, str(_ICI.parent/"patois"/"cerveau"))      # a l'atelier ; une fois installe, les modules sont a cote
from revision import cle
import soin

# ---------- ce qui ne se touche pas ----------
FIGE = re.compile(r"(```.*?```|`[^`\n]*`|«[^»]*»|“[^”]*”|\"[^\"\n]*\"|https?://\S+|(?<![\w.+-])[\w.+-]+@[\w-]+\.\w+|(?<!\w)(?:[A-Za-z]:)?[\\/][\w./\\-]+)", re.S)
def _hors(f, s): return "".join(x if i % 2 else f(x) for i, x in enumerate(FIGE.split(s)))
_NON = re.compile(r"\b(?:ne|n'|pas|jamais|sans|aucune?|rien|ni|not|no|never|without|nor|none|cannot)\b|n't\b|n'(?=\w)")
_CODE = re.compile(r"(?<!\w)\w*(?:[_./\\@#=<>{}$]|--|\w[A-Z])\w[\w./\\@-]*|\b[A-Z]{2,}\b")
def _faits(s): k = cle(s).replace("’", "'"); return Counter(re.findall(r"\d+(?:[.,:]\d+)*", k)), Counter(re.findall(r"(?<=[a-zà-ÿ,'’] )[A-ZÀ-Ý][\w-]+|"+_CODE.pattern, s))
def _sain(a, b, retire=False):
    """Un soin ne perd ni nombre, ni nom, ni code, ni interdit. « retire » : il a le droit d'enlever une phrase entiere, deja jugee inutile."""
    if not b.strip() or len(b) < len(a)*(.2 if retire else .4): return False
    (n, c), (n2, c2) = _faits(a), _faits(b)
    if n2 != n and not (retire and set(n) == set(n2)): return False
    if any(x.lower() not in b.lower() for x in c-c2): return False
    return retire or len(_NON.findall(cle(b).replace("’", "'"))) >= len(_NON.findall(cle(a).replace("’", "'"))) or "cannot" in a

# ---------- 1. le mot du metier ----------
METIERS = {k: re.compile(r"\b(?:"+v+r")\b") for k, v in {
    "code": r"code\w*|git\w*|repo\w*|registry|docker\w*|npm|node|python|javascript|js|ts|typescript|react|vue|next|nextjs|css|html|tailwind|api|json|sql|postgres\w*|redis|serveur|server|vercel|aws|cli|deploy\w*|commit\w*|merge\w*|push\w*|pipeline|ci|build\w*|lint\w*|tests?|debug\w*|bugs?|script\w*|backend|frontend|app|appli|site|web\w*|linux|kubernetes|k8s|terraform|rust|java|php|playwright|jest|query|login|staging|prod|unity|plugin|landing\w*|cta|header|footer|responsive|wordpress|shopify|branche?|ia|llm|gpt|claude|prompt\w*",
    "jeu": r"jeux?|games?|gameplay|roblox|unity|unreal|ue5|godot|fortnite|minecraft|valorant|joueurs?|players?|spawn\w*|respawn\w*|lobby|boss|loot\w*|craft\w*|mobs?|pvp|pve|rpg|fps|mmo|raids?|tank|sniper|snip|armes?|weapons?|buff\w*|nerf\w*|hitbox\w*|cooldowns?|maps?|skins?|xp|niveaux|serveur|server|steam|nanite|lumen",
    "reseaux": r"insta\w*|tiktok|youtube|yt|snap\w*|reels?|shorts?|stor(?:y|ies)|feeds?|abonnes|followers?|algo\w*|posts?|poster|linkedin|facebook|twitch|createurs?|influenc\w*|videos?|rushes|montage|thumbnails?|chaine|hashtags?|vues",
    "son": r"ableton|fl studio|logic|reaper|audacity|bpm|mix\w*|master\w*|lufs|limiteu?r|compress\w*|eq|kick|snare|basse|bass|synth\w*|track|beat\w*|house|techno|trap|drill|vst|reverb|podcast|micro|voix|son",
    "corps": r"muscu\w*|salle|sport|gym|reps?|series?|bench|squats?|deadlift|entrainement|programme|seance|kg"}.items()}
def _lire():
    L = []
    for x in (_ICI/"jargon.tsv").read_text(encoding="utf8").splitlines():
        k, *c = x.split("\t")
        if k == "N":
            lg, met, mot, autres, g, T = c; s, _, p = mot.partition("/"); p = p or s+"s"
            R = [(y[0], re.compile(r"(?<![\w-])"+y[2:].replace("(s)", "(?P<s>s)?", 1).replace("(x)", "(?P<s>x)?", 1).replace("(s)", "s?").replace(" ", r"\s")+r"(?![\w-])", re.I), cle(y[2:].split("(?")[0].replace("(s)", "").replace("(x)", ""))) for y in T.split("|") if y]
            L.append((k, lg, met, re.compile(r"(?<![\w-])(?:j|d'|l')?(?:"+"|".join(map(re.escape, sorted({cle(s), cle(p), *cle(autres).split()}, key=len, reverse=True)))+r")(?![\w-])"), s, p, g, R))
        else:
            lg, met, mot, formes, a, b = c; L.append((k, lg, met, re.compile(r"(?<![\w-])j?(?:"+"|".join(sorted({cle(mot), *cle(formes).split()}, key=len, reverse=True))+r")(?![\w-])"), mot, "", "", (a, b)))
    return L
JARGON = _lire()
_V = "aeiouyéèêàâîôûh"
_DM = {"le": "la", "un": "une", "du": "de la", "au": "à la", "ce": "cette", "cet": "cette", "mon": "ma", "ton": "ta", "son": "sa", "aucun": "aucune", "quel": "quelle", "tout": "toute", "premier": "première", "nouveau": "nouvelle", "nouvel": "nouvelle", "petit": "petite", "grand": "grande", "gros": "grosse", "bon": "bonne", "seul": "seule", "vrai": "vraie", "dernier": "dernière", "second": "seconde", "certain": "certaine", "tel": "telle", "derniers": "dernières", "premiers": "premières", "nouveaux": "nouvelles", "petits": "petites", "grands": "grandes", "bons": "bonnes", "tous": "toutes", "certains": "certaines", "seuls": "seules", "les": "les", "mes": "mes", "ces": "ces"}
_DF = {v: k for k, v in _DM.items() if k not in ("cet", "nouvel")}
_AV = re.compile(r"(?P<d>(?:\b(?:(?:de|à) (?:la )?(?:l['’])?|[dlnsmtDL]['’]|"+"|".join(sorted({*_DM, *_DF}-{"de la", "à la"}, key=len, reverse=True))+r"|la|de|à)\s?)+)$", re.I)
def _avant(x, vieux, neuf, mot):
    """Le determinant suit le nouveau mot : « la poussée » -> « le push », « l'enregistrement » -> « le save ». None si on n'est pas sur."""
    m = _AV.search(x)
    if not m: return x
    d = m["d"]; low = d.lower().replace("’", "'"); voy = mot[0].lower() in "aeiouéè"; f = neuf == "f"
    M = re.findall(r"de la |à la |de l'|à l'|[dlnsmt]'|\S+ ", low if low.endswith(("'", " ")) else low+" "); r = []
    for w in M:
        k = w.strip()
        if k in ("de l'", "à l'", "l'", "de la", "à la", "la", "le", "du", "au"):
            b = "de" if k in ("de l'", "de la", "du") else "à" if k in ("à l'", "à la", "au") else ""
            r.append((b+" l'" if b else "l'") if voy and w == M[-1] else {"": "la ", "de": "de la ", "à": "à la "}[b] if f else {"": "le ", "de": "du ", "à": "au "}[b])
        elif k in ("mon", "ma", "ton", "ta", "son", "sa"): r.append(k[0]+("a " if f and not (voy and w == M[-1]) else "on "))
        elif k in ("ce", "cet", "cette"): r.append("cette " if f else "cet " if voy and w == M[-1] else "ce ")
        elif k in ("d'", "de"): r.append("d'" if voy and w == M[-1] else "de ")
        elif k in ("n'", "s'", "m'", "t'"): return None
        elif f and k in _DM: r.append(_DM[k]+" ")
        elif not f and k in _DF: r.append(_DF[k]+" ")
        else: r.append(w)
    y = "".join(r).replace("de le ", "du ").replace("à le ", "au ")
    return x[:m.start()]+(y[0].upper()+y[1:] if d[0].isupper() else y)
_COPULE = r"(?:(?:a|ont|avait|avaient|aura|auront|aurait) été|n['’]a pas été|(?:s['’]est|s['’]était|se sont|s['’]étaient)(?: pas)?|(?:ne )?(?:sont|étaient|seront|soient|restent)(?: pas)?|est|était|sera|serait|soit|reste|devient|semble|paraît|doit être|peut être|n['’]est pas)"
_MOT1 = re.compile(r"^(?P<e>(?P<c> [^,.;:!?]{1,45}?(?= "+_COPULE+r" ))? (?:"+_COPULE+r" )?(?:(?:trop|très|plus|bien|pas|aussi|assez|entièrement|complètement) )?)(?P<w>[a-zà-ÿ]{3,})\b")
_NOUVEAU = {"le", "la", "les", "l", "un", "une", "mon", "ma", "mes", "ton", "ta", "tes", "son", "sa", "ses", "ce", "cet", "cette", "ces", "je", "tu", "il", "on", "nous", "vous", "notre", "nos", "votre", "vos", "leur", "leurs", "chaque", "aucun", "aucune"}
_LIEN = {"de", "d", "à", "sur", "dans", "avec", "pour", "par", "vers", "sans", "sous", "en", "chez", "entre", "après", "avant", "du", "des", "au", "aux"}
@lru_cache(4096)
def _genre(w):
    """« m » ou « f » si l'adjectif ou le participe change de forme avec le genre, vide sinon."""
    F = [(n, d) for n, l, d in soin.formes(w) if n in ("adj", "verb")]
    if any("féminin" in d for _, d in F): return "f"
    if w in ("tout", "tous", "seul", "seuls"): return "m"
    if w in ("toute", "toutes", "seule", "seules"): return "f"
    if not F or not any(n == "adj" or "participe passé" in d for n, d in F): return ""
    b = w[:-1] if w.endswith("s") else w; r = soin.accord_adj(b, "fs")
    return "m" if r and r != b else ""
def _reste(y, vieux):
    """Reste-t-il plus loin dans la phrase un mot accorde a l'ancien genre ? Un nouveau nom avec son article arrete la recherche."""
    W = re.findall(r"[a-zà-ÿœ0-9]+|[^\w\s'’-]", re.split(r"[.;:!?\n]", y)[0][:200].lower()); gere = True; av = ""
    for i, w in enumerate(W):
        if w in _LIEN: gere = False
        elif w in _NOUVEAU and av not in _LIEN: return False
        elif w in ("est", "sont", "été", "était", "étaient", "sera", "seront", "serait", "soit", "reste", "restent", "devient", "semble", "être"): gere = True
        elif gere and av not in ("a", "ont", "avait", "ai", "as", "aura") and len(w) > 2 and _genre(w) == vieux: return True
        av = w
    return False
def _apres(y, vieux, neuf, pl):
    """Tous les accords de la phrase suivent, ou le mot francais reste."""
    if vieux == neuf: return y
    d = re.match(r" ([a-zà-ÿ]{3,})(?= "+_COPULE+r" )", y)
    if d and d[1] not in HORS_ADJ and _genre(d[1]) == vieux:                      # « la poussée forcée est interdite » : l'adjectif colle au nom d'abord
        a = _apres1(d[0], vieux, neuf, pl); b = _apres(y[d.end():], vieux, neuf, pl) if a else None
        return a+b if b is not None else None
    n = _apres1(y, vieux, neuf, pl)
    if n is None: return n
    m = _MOT1.match(n); q = m.end() if m else 0
    if m and n != y and (z := re.match(r"(?= "+_COPULE+r" )", n[q:])):
        b = _apres1(n[q:], vieux, neuf, pl)
        if b is None: return None
        n = n[:q]+b
    return None if _reste(n, vieux) else n
def _apres1(y, vieux, neuf, pl):
    """L'adjectif qui suit s'accorde au nouveau mot ; None des qu'un accord ou un pronom reste douteux."""
    if vieux == neuf: return y
    zone = re.split(r"\n", y)[0][:130]
    if re.search(r"\b(?:elles?|celles?|laquelle|lesquelles)\b" if vieux == "f" else r"\b(?:ils?(?! (?:faut|y a|est (?:im|né|es|in|po)|s'agit|suffit|me |m'))|celui|ceux|lequel|lesquels)\b", zone, re.I): return None
    m = _MOT1.match(y)
    if not m or m["w"] in HORS_ADJ: return y
    if m["c"] and re.search(r"\b(?:qu[ie]?|dont|où|et|ou|quand|si|car|mais)\b|qu['’]", m["c"]): return None if re.search(r"[a-zà-ÿ]e$", m["w"]) else y
    F = [(n, l, d) for n, l, d in soin.formes(m["w"]) if n in ("adj", "verb")]
    if not F or soin.natures_fr(m["w"]) & {"prep", "conj", "det", "pron", "adv"} and m["w"] != "nulle": return y
    w = m["w"]
    if neuf == "m":
        fem = next((l if l and l.islower() else re.search(r" d(?:e |['’])([a-zà-ÿ]+)", d.split("singulier")[-1].split("pluriel")[-1])[1] for n, l, d in F if n == "adj" and "féminin "+("pluriel" if pl else "singulier") in d and re.search(r" d(?:e |['’])[a-zà-ÿ]+", d.split("singulier")[-1].split("pluriel")[-1])), "") or next((w[:-2 if pl else -1] for n, l, d in F if n == "verb" and "participe passé féminin" in d), "")
        if not fem: return None if any("féminin" in d for *_, d in F) else y
        if re.match(r"(?:,| et| ou| mais) (?:trop |très |plus )?[a-zà-ÿ]+(?:ée?|elle|euse|ive|che|gue|ente|ante|ide|ette|nde|rte)s?\b", y[m.end():]): return None      # « lente et bruyante » : deux accords, on laisse
        return y[:m.start("w")]+(soin.accord_adj(fem, "mp") or fem+"s" if pl and not fem.endswith("s") else fem)+y[m.end("w"):]
    base = w[:-1] if pl and w.endswith("s") else w; r = soin.accord_adj(base, "fp" if pl else "fs")
    if not r and not re.search(r"es?$", w) and any(n == "adj" for n, _, _ in F): return None
    return y[:m.start("w")]+(r or w)+y[m.end("w"):]
HORS_ADJ = {"des", "les", "une", "que", "qui", "pour", "dans", "avec", "sur", "est", "fait"}
DEVANT = re.compile(r"(?:['’]|\b(?:l[ae]s?|une?|des?|du|aux?|à|ce|cet|cettes?|ces|[mts](?:on|a|es)|leurs?|nos|notre|vos|votre|en|par|sur|sans|avec|avant|après|pour|chaque|quel(?:le)?s?|plusieurs|quelques|aucune?|et|ou|deux|trois|quatre|cinq|six|dix|premi(?:er|ère)s?|nouve(?:au|lle)s?|petite?s?|grande?s?|derni(?:er|ère)s?|bon(?:ne)?s?|seule?s?|\d+)\s)$", re.I)
_TRADUIRE = re.compile(r"\btradu\w*|\btranslat\w*|\ben (?:bon |vrai |pur )?francais\b|\banglicism\w*|\bmots? anglais\b|\bin french\b|\bsans jargon\b|\bmots? simples?\b")
_VIDES = set("les des une que qui quoi dont pour pas par sur dans avec sans est sont ete etre mais plus tres tout tous toute mon mes ton tes son ses ces cet cette aux nos vos elle elles ils nous vous leur leurs fais fait faire mets met mettre faut faudrait veux veut peux peut stp svp aussi alors donc bien the and you your are was for with that this have has not but its his her our can could please want need make just like some all from into then".split())
_ALIAS = {"pr": "pull", "prs": "pull", "mr": "merge", "db": "base", "bdd": "base", "tel": "telep", "prod": "produ", "jeux": "jeu", "yt": "youtu"}
_COUPE = re.compile(r"[.,;:!?\n]|\b(?:puis|ensuite|mais|then|but)\b|\b(?:et|and) (?=[a-z]+)")
@lru_cache(64)
def _contenu(k): return [(m.start(), _ALIAS.get(m[0], m[0][:5])) for m in re.finditer(r"[a-z0-9]+", k) if m[0] in _ALIAS or m[0] not in _VIDES and (len(m[0]) > 2 or m[0].isdigit())]
def _autour(C, a, b, n):
    av = [w for p, w in C if p < a][-n:]; ap = [w for p, w in C if p >= b][:n]; return {*av, *ap}
def _meme(k, forme, s, a, b, n):
    """Le mot francais du texte est-il a la place du mot anglais du message ? Il faut un voisin en commun."""
    ks = cle(s)
    if len(ks) != len(s): return False
    C, D = _contenu(k), _contenu(ks)
    def bloc(t, L, x, y):
        """Les mots du meme bout de phrase ; tout le voisinage si le mot y est seul."""
        g = max([m.end() for m in _COUPE.finditer(t, max(0, x-200), x)], default=0); d = _COUPE.search(t, y); d = d.start() if d else len(t)
        z = [e for e in L if g <= e[0] < d]; return _autour(z, x, y, n) or _autour(L, x, y, n)
    ici = bloc(ks, D, a, b); return any(ici & bloc(k, C, m.start(), m.end()) for m in forme.finditer(k))
SEULS = {"depot", "depot de code", "jouabilite", "intergiciel", "cadriciel", "infolettre", "lisez-moi", "point de terminaison", "demande de tirage", "condition de course", "hote local", "volume nomme", "suiveur", "simulacre"}      # ne veulent rien dire d'autre quand le mot anglais a ete dit
@lie
def jargon(s, msg, lang):
    """« la poussée vers le registre » -> « le push vers le registry », quand la personne a dit push et registry, et rien qui ressemble a la traduction."""
    k = cle(msg).replace("’", "'"); k = k if len(k) == len(msg) else cle(k)
    if _TRADUIRE.search(k): return s
    ks = cle(s); metiers = None
    for g, lg, met, forme, mot, plur, gen, R in JARGON:
        if lg != ("en" if lang == "en" else "fr"): continue
        dits = len(forme.findall(k))
        if not dits: continue
        reste = dits-len(forme.findall(ks)); sans = forme.sub(" ", k)
        if reste < 1: continue                                                        # l'IA a garde le mot : rien a rendre
        if met:
            if metiers is None: metiers = {a: len({x for x in r.findall(k)}) for a, r in METIERS.items()}
            propre = len({x for x in METIERS[met].findall(k) if not forme.fullmatch(x)})
            if not propre: continue                                                   # « push » seul ne prouve pas qu'on parle de code
        if g == "N":
            dit = re.search(r"\b(un|le|ce|mon|du|au|ton|son|une|la|cette|ma|ta|sa) (?:\w+ )?(?=(?:"+re.escape(cle(mot))+r")\b)", k); neuf = ("f" if dit[1] in ("une", "la", "cette", "ma", "ta", "sa") else "m") if dit and dit[0].count(" ") == 1 else gen
            for vieux, r, sig in R:
                if re.search(r"\b"+re.escape(sig[:max(5, len(sig)-2)]), sans): break      # la personne emploie aussi le mot francais
                T = [m for m in r.finditer(s)]
                if not T or len(T) > reste+1: continue
                if mot == "map" and any(re.match(r"\s(?:grises?|bancaires?|bleues?|d['’]|de (?:crédit|visite|fidélité|séjour|restaurant)|cadeaux?|graphiques?|mères?|mentales?|sim)\b", s[m.end():], re.I) for m in T): continue
                n = s; sur = [sig in SEULS and not re.match(r" d(?:e|u|es)\b|-", s[m.end():]) or _meme(k, forme, s, m.start(), m.end(), 7 if " " in m[0] else 3) for m in T]
                for m, bon in zip(reversed(T), reversed(sur)):
                    if FIGE.search(n) and any(z.start() <= m.start() < z.end() for z in FIGE.finditer(n)): continue
                    if " " not in m[0] and not DEVANT.search(n[:m.start()]): continue      # « ferme », « fil » : un nom a toujours un petit mot devant
                    if not bon and not (any(sur) and re.search(r"(?:\bl['’]|\b(?:l[ae]s?|du|au|ce|cette|cet) )$", n[:m.start()], re.I) and not re.match(r" d(?:e|u|es)\b", n[m.end():])): continue      # « corrige l'analyse statique » : deja reconnue plus haut
                    pl = bool(m["s"]) if "s" in r.groupindex else sig == "journaux"; w = plur if pl else mot
                    a = _avant(n[:m.start()], vieux, neuf, w); b = _apres(n[m.end():], vieux, neuf, pl)
                    if a is None or b is None: continue
                    n = a+(w[0].upper()+w[1:] if m[0][0].isupper() and re.search(r"(?:^|[.!?] )$", n[:m.start()]) else w)+b
                if n != s: s = n; ks = cle(s); break
        elif g == "V":
            a, b = R
            if cle(a)[:5] in k: continue
            v = re.compile(r"(?<![\w'’-])"+a+r"(?P<f>er|e|es|ent|é|ée|és|ées|ez|ons|ait|aient|ais|era|eras|erai|eront|erait|ant)\b(?! à (?=\w+(?:er|ir|re)\b)|-les? à|-la à)", re.I)
            if len(v.findall(s)) <= reste+1: s = _hors(lambda x: v.sub(lambda m: (b[0].upper()+b[1:] if m[0][0].isupper() else b)+m["f"], x), s) if all(_meme(k, forme, s, m.start(), m.end(), 3) and not (m["f"][0] == "é" and re.search(r"\b(?:la|une|cette|le|un|ce|du|les|des)\s$", s[:m.start()], re.I)) for m in v.finditer(s)) else s; ks = cle(s)
        else:
            r, b = re.compile(R[0], re.I), R[1]; r_ = r.search(ks if lang == "en" else s)
            if r_ and cle(r_[0])[:6] not in k and len(r.findall(s)) <= reste+1 and (not met and mot != "flaky" or all(_meme(k, forme, s, m.start(), m.end(), 3) for m in r.finditer(s))): s = _hors(lambda x: r.sub(lambda m: (b[0].upper()+b[1:] if m[0][0].isupper() else b)+("s" if m.groupdict().get("s") else ""), x), s); s = re.sub(r"\b([Dd])['’](?=flaky)", r"\1e ", s); ks = cle(s)
    return s

# ---------- 2. les lourdeurs, en francais ----------
T_ = r"(?P<t>^|(?<=[.!?:] )|(?<=[.!?:] )|(?<=\n))"
_maj = lambda x: x[:1].upper()+x[1:]
def _comme(m, x): return _maj(x) if m[0][:1].isupper() else x
_INSISTE = re.compile(r"\b(?:surtout|absolument|imperati\w*|obligatoire\w*|obliges?|jamais|important\w*|crucial|vital|a tout prix|sinon|faut)\b|!!")
def _ordre(i, neg="", c=""):
    """« garder » -> « Garde », « ne pas toucher » -> « Ne touche pas », « me dire » -> « Dis-moi » ; vide si le dictionnaire ne confirme pas."""
    v = soin.imperatif(i.lower())
    if not v: return ""
    c = c.strip().replace("’", "'"); c = "me" if c == "m'" else c
    if neg:
        n = neg.split()[1]; el = v[0] in "aeiouéèêy"
        return ("ne "+("m'" if c == "me" and el else c+" ") if c else "n'" if el else "ne ")+v+" "+n if not (c in ("le", "la") and el) else ""
    return v+("-"+{"me": "moi"}.get(c, c) if c else "")
_ADJ_TON = r"[a-zà-ÿ]{4,}(?:e|le|se|ve)"
def _ton(m):
    """« Il faut que ce soit formulé de manière professionnelle mais chaleureuse » -> « Reste professionnel mais chaleureux »."""
    r = []
    for w in re.split(r"(, | et | mais )", m["a"]):
        F = [l for n, l, d in soin.formes(w) if n == "adj"]
        if w not in (", ", " et ", " mais ") and not F: return m[0]
        r.append(next((l for l in F if l), w))
    return "Reste "+"".join(r)
FR = [  # (signe dans le message qui interdit la regle, motif, remplacement)
    ("formul", re.compile(T_+r"(?:Il faut que (?:ce|cela|ça) soit|(?:Ce|Cela|Ça|Le tout) (?:doit|devra) être) (?:formulé|rédigé|écrit|présenté)e? (?:de (?:manière|façon)|d['’]une (?:manière|façon)) (?P<a>"+_ADJ_TON+r"(?:(?:, | et | mais )"+_ADJ_TON+r")*)(?![\w-])(?! (?:que|à)\b|, \w+ (?:et|mais) )"), _ton),
    ("respect", re.compile(r"(?:, | )en respectant (?:une|la) limite (?:maximale |max |maximum )?de (?P<n>(?:\d|deux |trois |quatre |cinq |six |sept |huit |dix |quinze |vingt |trente |cent |mille )[^.,;]{0,28}?)(?P<x> (?:maximum|au maximum|max))?(?=[.,;]| et )(?P<e>, et (?=en \w+ant\b))?"), lambda m: f", {m['n']} maximum"+(", " if m["e"] else "")),
    ("dure", re.compile(r"(?P<a>\b(?:une?) [\wà-ÿ-]+(?P<v>,?)|,) d['’]une durée (?:maximale|maximum) de (?P<n>(?:\d+|une?|deux|trois|quatre|cinq|six|dix|quinze|vingt|trente) \w+)(?=[.,;]|$)"), lambda m: f", {m['n']} maximum" if m["a"] == "," else f"{m['a'].rstrip(',')} de {m['n']} maximum"),
    ("imperatif", re.compile(T_+r"[Ii]l est (?:impératif|essentiel|crucial|indispensable|primordial|capital|nécessaire|important) (?P<q>de (?P<n>ne (?:pas|jamais|plus|rien) )?|d['’]|qu)(?P<r>e |['’]|)(?P<i>[a-zà-ÿ]*)"), "falloir"),
    ("noter", re.compile(T_+r"[Ii]l (?:est (?:important|essentiel|utile) de|convient de|faut) (?:noter|souligner|préciser|rappeler) (?:que |(?P<v>qu['’]))(?![^.!?\n]*(?:\bet|\bmais|\bou|,) qu[e'’])(?P<i>\w)"), lambda m: m["i"].upper()),
    ("convient", re.compile(T_+r"[Ii]l convient (?P<q>de (?P<n>ne (?:pas|jamais|plus|rien) )?|d['’])(?P<r>)(?P<i>[a-zà-ÿ]+)"), "falloir"),
    ("veuillez", re.compile(T_+r"(?:[Vv]euillez|[Mm]erci (?:de|d['’])|[Jj]e (?:te|vous) (?:prie|demande) (?:de|d['’])|[Tt]u es priée? (?:de|d['’])|[Tt]âche (?:de|d['’])|[Vv]eille à) ?(?P<n>(?:bien |à )?(?:ne (?:pas|jamais|plus|rien) )?)(?:à |bien )?(?P<c>me |m['’]|les? |la |lui |leur )?(?P<i>[a-zà-ÿ]+(?:er|ir|re))\b"), "ordre"),
    ("assure", re.compile(T_+r"(?P<p>\(?)(?:[Aa]ssure-toi|[Aa]ssurez-vous|[Pp]rends soin|[Vv]eille bien) (?:de |d['’]|à )(?P<n>(?:bien )?(?:ne (?:pas|jamais|plus|rien) )?)(?P<c>me |m['’]|les? |la |lui |leur )?(?P<i>[a-zà-ÿ]+(?:er|ir|re))\b"), "ordre"),
    ("hesite", re.compile(T_+r"[Nn]['’]hésite(?:z)? (?:pas|surtout pas) (?:à |d['’])(?P<n>)(?P<c>me |m['’]|les? |la |lui |leur )?(?P<i>[a-zà-ÿ]+(?:er|ir|re))\b"), "ordre"),
    ("afin", re.compile(r"\b(?P<a>[Aa])fin (?P<q>d['’]|de |que |qu['’])"), lambda m: ("P" if m["a"] == "A" else "p")+"our "+(m["q"] if m["q"].startswith("qu") else "")),
    ("lorsqu", re.compile(r"\b(?P<l>[Ll])orsqu(?:e l['’](?=on\b)|e |['’])"), lambda m: ("Q" if m["l"] == "L" else "q")+"uand "),
    ("en ce qui", re.compile(T_+r"(?:[Ee]n ce qui concerne|[Pp]our ce qui est de) (?=l|m|t|c|d)"), lambda m: "Pour "),
    ("a l'aide", re.compile(r"\bà l['’]aide (?P<d>d['’]une? |de (?=\w)|des |du )(?!moi|toi|la\b|l['’])"), lambda m: "avec "+{"du": "le ", "de": ""}.get(m["d"].strip(), "des " if m["d"] == "des " else m["d"][2:] if m["d"][1] in "'’" else "")),
    ("au sein", re.compile(r"\bau sein (?P<d>d['’]|de l['’]|de |du |des )"), lambda m: "dans "+{"d": "", "de": ""}.get(m["d"].strip(" '’"), "l'" if "l" in m["d"] else "le " if m["d"] == "du " else "les ")),
    ("mesure", re.compile(r"(?:\b(?P<el>[DdNnSsMmTtJj]|[Qq]u)['’]|\b)(?P<v>est|es|sont|être|soit|sois) en mesure (?:de |d['’])(?=[a-zà-ÿ]+(?:er|ir|re)\b)"), lambda m: (m["el"]+"e " if m["el"] else "")+{"est": "peut", "es": "peux", "sont": "peuvent", "être": "pouvoir", "soit": "puisse", "sois": "puisses"}[m["v"]]+" "),
    ("effectu", re.compile(r"(?:\b(?P<el>[DdNnSsMmTtJj]|[Qq]u)['’]|\b)effectu(?P<f>er|é|ée|és|ées)(?= (?:une?|des|les?|la|deux|trois|\d+|ce|cette|ces|mes|mon|ma)\b)"), lambda m: (m["el"]+"e " if m["el"] else "")+{"er": "faire", "é": "fait", "ée": "faite", "és": "faits", "ées": "faites"}[m["f"]]),
    ("de telle", re.compile(r"\bet ce,? (?=(?:même|sans|avec|pour|dès|dans)\b)"), lambda m: ""),
    ("impossible", re.compile(r"\b(?P<l>[Ii]l) est possible de (?=(?:me|te|le|la)\b)"), lambda m: m[0]),
]
def _ainsi(s):
    """« des prix, des photos, ainsi que des horaires » -> « et » ; seulement devant un nom, et jamais s'il y a deja un « et » juste avant."""
    def f(m):
        av = re.split(r"[.!?;:\n]", s[:m.start()])[-1]
        if re.search(r"\bet\b[^,]*$", av) or re.search(r"\bet\b", re.split(r"[.!?;:\n,]", s[m.end():])[0]): return m[0]
        return (", et " if m[1] else " et ")
    return re.sub(r"(,)? ainsi qu(?:e |['’])(?=(?:de |du |des |les? |la |l['’]|une? |d['’]|mon |ma |mes |ton |ta |tes |son |sa |ses |ce |cette |ces |trois |deux |quelques |sur |dans |avec |\d))", f, s)
def _chacun(m, k): return m[0] if re.search(r"chacune? d", k) else m[1]
BAVARD = re.compile(T_+r"(?:"
    r"(?:[Jj]e (?:te|vous) remercie|[Mm]erci) (?:beaucoup )?(?:d['’]avance|par avance|pour (?:ton|votre) (?:aide|temps|retour|attention))[^.!?\n]*[.!]"
    r"|[Nn]['’]hésite[z]? pas à (?:me (?:poser|demander|contacter|dire|solliciter|faire)|poser|demander)[^.!?\n]*[.!]"
    r"|[Jj]['’]attends (?:ta|votre) réponse[^.!?\n]*[.!]|[Jj]e reste à (?:ta|votre) disposition[^.!?\n]*[.!]"
    r"|(?:[Tt]hank you|[Tt]hanks)(?: in advance| for your (?:help|time|assistance))[^.!?\n]*[.!]"
    r"|(?:[Pp]lease )?(?:[Ll]et me know|[Ff]eel free to (?:ask|reach|contact))(?: if you (?:have|need) any)?[^.!?\n]*(?:questions?|information|clarification|details|help)[^.!?\n]*[.!]"
    r"|[Ii] look forward to (?:your|hearing)[^.!?\n]*[.!])(?: |(?=\n|$))")
_BAV = {"merci": "merci|remerci", "remerci": "merci|remerci", "hésite": "hesit|question|demand|pose|dis[ -]?moi", "attends": "attend|reponse|repond", "disposition": "dispo", "thank": "thank|thx|ty\\b", "let me know": "let me know|lmk|tell me|question|ask|clear|unsure|not sure|more info", "feel free": "feel free|question|ask|contact|reach", "look forward": "forward|hear"}
_ANNONCE = re.compile(r"^(?:(?:Bien sûr|D'accord|Très bien|Sure|Certainly|Of course)\s?[,!.:]+\s+)?(?:(?:Voici|Voilà) (?:la|le|ta|votre|ton) (?:demande|message|texte|prompt|version)(?:(?! à | to )[^.:\n]){0,60}:\s+|(?:Here is|Here's) (?:the|your) (?:rewritten |cleaned[- ]up |clean |clear )?(?:request|message|text|prompt|version)(?:(?! à | to )[^.:\n]){0,60}:\s+)(?=[A-ZÀ-Ý])")
_AUTRUI = re.compile(r"\b(?:mails?|messages?|msg|lettres?|sms|textos?|letters?|emails?|e-mails?|notes?|posts?|affiches?|affichettes?|pancartes?|panneaux?|annonces?|invit\w*|faire-part|discours|courriers?|cartes? (?:de|pour|d')|commentaires?|avis|reponses? a|repon\w* (?:a|au|aux|leur|lui)|remerci\w*|voisine?s?|clients?|clientes?|benevoles|collegues|equipe|lequipe|parents d'eleves|signs?|posters?|flyers?|speech|neighbou?rs?|customers?|coworkers?|team|thank\w*|(?:un|petit|gentil|le) mot|mot (?:pour|pr|a|au|aux)|(?:dis|dire|ecris|annonce|demande)[ -]?(?:leur|lui|aux?))\b")
def bavardages(s, k):
    """Les remerciements, les « n'hésite pas » et les annonces que la personne n'a jamais dits."""
    if not _AUTRUI.search(k):
        s = BAVARD.sub(lambda m: m[0] if any(a in m[0].lower() and re.search(r"\b(?:"+b+")", k) for a, b in _BAV.items()) else "", s).strip()
    return _ANNONCE.sub("", s) if not re.match(r"(?:voici|voila|here)", k) else s
def _etc(s, k):
    """« etc. » ajoute a une liste que la personne avait finie."""
    if re.search(r"\betc\b|et ?cetera|tout (?:ca|ce)\b|\bet tout\b|\bet compagnie|\bbref\b|\bgenre\b|par exemple|\bp(?:ar)?\.? ?ex\b|\bex\b|\be\.?g\b|\bstyle\b|\bidees?\b|\bideas?\b|\bcomme\b|\btrucs?\b|\.\.\.|…|\band (?:so on|stuff|such|all that|everything)\b|\blike\b|\bwhatever\b", k): return s
    return re.sub(r",? (?:etc|et cetera)\b(?:\.(?=\s*(?:[),;?!]|[a-zà-ÿ]))|(?=\s*[),;?!]))", "", re.sub(r",? (?:etc|et cetera)\.(?=\s*$|\s+(?:[A-ZÀ-Ý(]|\n))", ".", s))
def _liste(s, k):
    """Une longue enumeration ou l'IA tourne en rond : un terme deja donne ne revient pas, sauf si la personne l'a dit autant de fois."""
    def f(m):
        L = m[0].split(", "); vus = {}; r = []
        for x in L:
            c = cle(x).strip(); vus[c] = vus.get(c, 0)+1
            if vus[c] == 1 or len(c) < 3 or not re.search(r"[a-z]{3}", c) or vus[c] <= len(re.findall(r"(?<!\w)"+re.escape(c)+r"(?!\w)", k)): r.append(x)
        return ", ".join(r) if len(L)-len(r) >= 1 and len(set(vus)) >= 6 else m[0]
    return re.sub(r"(?:[\w'’ -]{2,40}, ){7,}[\w'’ -]{2,40}", f, s)
_REDIT = re.compile(r"repet|repeat|refrain|chorus|chanson|\bsongs?\b|paroles|lyrics|poeme|poem|comptine|\b(?:deux|2|trois|3|plusieurs) fois\b|\btwice\b|\btimes\b|\bbis\b|\bx ?\d")
def _doublons(s, k=""):
    """La meme phrase deux fois dans le texte : la seconde tombe."""
    if "\n" in s.strip() or ":" in s or _REDIT.search(k): return s
    P = re.split(r"(?<=[.!?]) (?=[A-ZÀ-Ý])", s); vus = set(); r = []
    for p in P:
        c = " ".join(re.findall(r"\w+", cle(p)))
        if c in vus and len(c.split()) >= 4: continue
        vus.add(c); r.append(p)
    return " ".join(r) if len(r) < len(P) else s
def _falloir(m, k):
    i, q = m["i"], m["q"]; fort = " absolument" if re.search(r"impératif|essentiel|crucial|indispensable|primordial|capital", m[0]) and _INSISTE.search(k) else ""
    if q.startswith("qu"): return _comme(m, "il faut"+fort+" qu"+m["r"]+i)
    n = m["n"] if "n" in m.re.groupindex else ""
    if not soin.infinitif(i) and i not in ("me", "te", "le", "la", "les", "lui", "leur", "bien", "tout", "toujours", "se", "y", "en"): return m[0]
    return _comme(m, "il ne faut"+fort+" "+n.split()[1]+" "+i if n else "il faut"+fort+" "+i)
_TOI = re.compile(r"\W*(?:assure-toi|prends|veille|tâche|n['’]hésite pas|n['’]hésite surtout|tu es)\b", re.I)
def _imper(m, k):
    """« Veuillez ajouter » -> « Ajoute » : seulement si la personne tutoie, sans formule de politesse dans son message, et si le texte ne dit « vous » nulle part. Et jamais la moitie d'une suite : « Merci d'ajouter un bouton et d'enlever le menu »."""
    if not _TOI.match(m[0]) and (not soin.tutoiement(k) or soin.poli(k) or soin.vouvoie(k) or re.search(r"\b(?:[Vv]ous|[Vv]otre|[Vv]os)\b", m.string.replace("vous prie", "").replace("vous demande", ""))): return m[0]
    if soin.coordonnes(m.string[m.end():]): return m[0]
    p = m.groupdict().get("p") or ""; n = (m["n"] or "").replace("bien ", "").replace("à ", ""); o = _ordre(m["i"], n, m["c"] or "")
    return p+_maj(o) if o else m[0]
def lourdeurs(s, k):
    autrui = _AUTRUI.search(k)                                                  # « veuillez fermer la porte » est pour les clients : on n'y touche pas
    for sig, r, f in FR:
        if sig in k or autrui and f == "ordre" or sig == "noter" and re.search(r"\b(?:precis(?:e[rsz]?)?|rappel\w+|soulign\w+|mentionn\w+|indiqu\w+|signal\w+|ajout\w+|(?<!veux )(?<!veut )(?:dire|dis|dites|dises))(?: (?:bien|leur|lui|aussi))* (?:que\b|qu['’]|qu(?:il|elle|on)s?\b)", k): continue      # « faut preciser que les animaux sont pas acceptes » : la personne demande que ce soit ecrit
        g = {"falloir": _falloir, "ordre": _imper}.get(f); s = r.sub((lambda m: g(m, k)) if g else f, s)
    return s

# ---------- 3. la voix de la personne ----------
_SVP = re.compile(r"\b([Ss])['’]il vous pla[iî]t\b")
def voix(s, k):
    """Ses mots a elle quand ils sont aussi corrects : « je veux », « ça », « aussi ». Et « tu » si elle ne dit jamais « vous »."""
    vous = re.search(r"\b(?:vous|votre|vos|svp|(?!assez|chez)[a-z]{3,}ez)\b", k)
    if not vous and not _AUTRUI.search(k):
        if re.search(r"\b(?:stp|te plait|tu|toi|t'es|fais|ecris|dis|donne|mets|explique)\b", k): s = _SVP.sub(r"\1'il te plaît", s)
        s = re.sub(r"\b([Dd]ans|[Dd]e|[Àà]|[Dd]onne|[Rr]efais|[Rr]evois|[Ee]xplique|[Dd]onne-moi|[Cc]orrige|[Rr]eprends) (votre|vos) (réponses?|explications?|propositions?|plans?|codes?|avis|analyses?|travail|conseils?|suggestions?|solutions?|version|calculs?)\b", lambda m: m[1]+" "+("tes" if m[2] == "vos" else "ton" if m[3][0] in _V or m[3] in ("plan", "code", "travail", "avis", "calcul", "conseil") else "ta")+" "+m[3], s)
    if not vous and (soin.tutoiement(k) or not soin.poli(k)) and re.search(r"\b(?:je|j)[ ']?veu[xt]?\b|\bjveu\w?\b|\bchui?s? veux\b", k) and "souhait" not in k: s = re.sub(r"(?<!que )\b([Jj]e (?:ne )?)souhait(?:e|erais)\b", r"\1veux", s)
    elif re.search(r"\bj'?(?:aimerais?|voudrais?)\b|\bje voudrais?\b", k) and "souhait" not in k: s = re.sub(r"\b([Jj])e souhaiterais\b", r"\1e voudrais", s)
    if re.search(r"\b(?:ca|sa|c'est|cest|c)\b", k) and "cela" not in k:
        s = re.sub(r"\b([Cc])ela est\b", r"\1'est", s); s = re.sub(r"\b([Cc])ela n['’]est\b", r"\1e n'est", s); s = re.sub(r"\b([Cc])ela(?= (?!étant|dit)\w|[.,;:!?]| [;:!?])(?![^.,;:!?\n]*-(?:t-)?il\b)", lambda m: "Ça" if m[1] == "C" else "ça", s)      # « combien cela coûte-t-il » : jamais « ça coûte-t-il »
    if not re.search(r"\begal|\bequi(?:t|l)|\bpareil|\bparts?\b", k) and not re.search(r"\b(?:[Rr]épart|[Pp]artag|[Dd]ivis|[Dd]istribu|[Cc]oup|[Ss]épar)\w* également", s):
        s = re.sub(r"(?<=[a-zà-ÿ]) également(?= (?:que|qu['’]|si|une?|les?|la|l['’]|des|du|de|à|y|mon|ma|mes|ce|cette|ces|pour|pas|comment|pourquoi|quand|où|sur|avec|dans|(?!entre\b|contre\b)[a-zà-ÿ]+(?:er|ir|re)\b))", " aussi", s)
        if re.search(r"\baussi\b", k): s = re.sub(r"(?<=[a-zà-ÿ]) également(?=[.,;!?]| [;!?])", " aussi", s)
    return s

# ---------- 4. l'anglais ----------
_VERBE_EN = r"(?:keep|make|use|add|remove|avoid|include|give|write|check|fix|change|leave|stay|focus|follow|explain|show|list|test|start|respect|preserve|provide|mention|address|consider|create|maintain|run|tell|put|set)"
EN = [
    ("in order", re.compile(r"\b([Ii])n order to\b"), lambda m: "To" if m[1] == "I" else "to"),
    ("utiliz", re.compile(r"\b([Uu])tiliz(e[sd]?|ing)\b"), lambda m: m[1]+("sing" if m[2] == "ing" else "s"+m[2])),
    ("due to", re.compile(r"\b([Dd])ue to the fact that\b"), lambda m: "Because" if m[1] == "D" else "because"),
    ("prior", re.compile(r"\bprior to\b"), lambda m: "before"),
    ("in the event", re.compile(r"\b([Ii])n the event that\b"), lambda m: m[1]+"f"),
    ("in a", re.compile(r"\bin a (timely|quick|fast) manner\b"), lambda m: {"timely": "in time", "quick": "quickly", "fast": "quickly"}[m[1]]),
    ("ensure", re.compile(r"\b([Ee])nsure that\b"), lambda m: ("M" if m[1] == "E" else "m")+"ake sure that"),
    ("ensure", re.compile(r"\b([Ee])nsure (?=(?:the|their|its|my|your|it|they|this|that|these|all|every|each|there|he|she|everything)\b[^.,;!?]{0,50}? (?:is|are|does|do|has|have|can|will|stays?|remains?|works?|looks?|gets?|feels?|fits?)\b)"), lambda m: ("M" if m[1] == "E" else "m")+"ake sure "),
    ("important", re.compile(T_+r"(?:[Ii]t is|[Ii]t's) (?:important|essential|crucial|imperative|necessary|vital) (?:to|that you) (?P<n>not |do not |don['’]t )?(?P<v>"+_VERBE_EN+r")\b"), lambda m: "Do not "+m["v"] if m["n"] else _maj(m["v"])),
    ("note", re.compile(T_+r"(?:[Ii]t is (?:important|worth) (?:to note|noting)|[Pp]lease note) that (\w)"), lambda m: m[2].upper()),
    ("kindly", re.compile(T_+r"[Kk]indly (\w)"), "kindly"),
    ("addition", re.compile(T_+r"(?:Additionally|Furthermore|Moreover|In addition), "), lambda m: "Also, "),
    ("regarding", re.compile(r"(?<=[a-z]) regarding (?=(?:the|their|my|your|this|these|its|his|her|our)\b)"), lambda m: " about "),
    ("would like", re.compile(r"\bI would like (?=(?:to|you to|the|an?|it|my|this)\b)"), "want"),
    ("require", re.compile(r"\bI require (?=(?:the|an?|some|your|help)\b)"), lambda m: "I need "),
    ("assist", re.compile(r"\b([Aa])ssist me with\b"), lambda m: ("H" if m[1] == "A" else "h")+"elp me with"),
]
# « is not » reste : les controles en place prennent « isn't chips » pour un sens inverse, et une reecriture coute dix secondes (4 fausses alertes sur 426 textes)
_CONTRAIT = [("do not|dont do", r"\b([Dd]o|[Dd]oes|[Dd]id) not\b", r"\1n't"), ("cannot|can not", r"\b([Cc])annot\b", r"\1an't"), ("should not", r"\b(should|would|could) not\b(?! only)", r"\1n't"), ("will not", r"\bwill not\b", "won't"),
    ("i am", r"\bI am\b(?= [a-z])(?<!as I am)(?<!what I am)(?<!who I am)(?<!where I am)(?<!than I am)(?<!how I am)(?<!way I am)(?<!like I am)", "I'm"), ("it is", r"(?<!as )(?<!than )(?<!what )(?<!where )(?<!how )(?<!way )(?<!like )\b([Ii])t is\b(?= [a-z])", r"\1t's"), ("i have|i've got", r"\bI have (?=(?:been|already|never|always|tried|made|just|got)\b)", "I've ")]
_INDIRECT = re.compile(r"\b(?:how|what|when|where|why|who|which|whatever|however|whether|than|as|like)\b", re.I)
def _contracte(a, b, s):
    """« how old I am », « what time it is » : ici la contraction est impossible, on la laisse des qu'un mot de question precede dans la phrase."""
    return re.sub(a, lambda m: m[0] if _INDIRECT.search(re.split(r"[.!?;:\n]", s[max(0, m.start()-160):m.start()])[-1]) else m.expand(b), s)
_COURTOIS = re.compile(r"\b(?:please|pls|plz|thanks?|thx|sorry|dear|hi|hello|good (?:morning|afternoon|evening)|sir|madam|mrs?|ms|miss|whom|whoever|appreciate|grateful|(?:could|would) you)\b")
def en_naturel(s, k):
    for sig, r, f in EN:
        if sig in k: continue
        if f == "want":
            if not re.search(r"\bi (?:just |really )?(?:want|wanna)\b", k) or _COURTOIS.search(k): continue      # « I want » est son mot, mais une lettre polie reste polie
            f = lambda m: "I want "
        if f == "kindly": f = lambda m: "Please "+m[2] if soin.poli(k) else m[2].upper()
        s = r.sub(f, s)
    if re.search(r"\b(?:\w+n't|dont|doesnt|didnt|cant|wont|isnt|arent|im|i'm|its|it's|ive|i've|that's|thats|he's|she's|there's|whats|what's|u|gonna|wanna|lol|yo|hey|okay|ok|bro|pls|whens|theres|let's)\b", k):      # elle parle, elle ne redige pas un contrat
        for sig, a, b in _CONTRAIT:
            if not re.search(r"\b(?:"+sig+r")\b", k): s = _contracte(a, b, s) if sig in ("i am", "it is") else re.sub(a, b, s)
    return s

# ---------- 5. les accents graves par paires ----------
_COMMANDE = re.compile(r"^(?:git|npm|npx|yarn|pnpm|pip3?|python3?|node|docker|docker-compose|kubectl|cargo|go|cd|ls|rm|cp|mv|cat|grep|sed|awk|curl|wget|ssh|scp|sudo|apt|brew|make|cmake|systemctl|chmod|chown|terraform|helm|psql|mysql|echo|export|find|tar|ffmpeg|code|dotnet|java|javac|gcc|rustc|deno|bun|uv|gh|winget|powershell)\b|^[^\s\w]*\w*[_./\\=<>{}()$~#@*|-]\S*")
def graves(s, msg):
    """Un accent grave tout seul casse tout l'affichage qui suit. La moitie perdue est remise si le message montre ou commence le code ; sinon l'orphelin part."""
    if s.count("```") % 2: s = s.rstrip()+"\n```" if s.rstrip().rfind("```") < len(s.rstrip())-3 else s.rstrip()[:-3].rstrip()
    L = re.split(r"(```.*?```)", s, flags=re.S)
    return "".join(x if i % 2 else "\n".join(_ligne(y, msg) for y in x.split("\n")) for i, x in enumerate(L))
def _ligne(y, msg):
    if y.count("`") % 2 == 0: return y
    P = [m.start() for m in re.finditer("`", y)]; bon = []
    for p in P:
        av, ap = y[:p].split("`")[-1], y[p+1:].split("`")[0]
        M = [m.start() for m in re.finditer(r"(?<!\S)\S", av)]                    # le debut perdu : le plus long morceau du message qui finit ici et commence par du code
        d = next((i for i in M if av[i:] in msg and _COMMANDE.match(av[i:])), None) if p == P[-1] and av[-1:].strip() else None
        if d is not None: bon.append((p, "avant", d)); break
        E = [m.end() for m in re.finditer(r"\S(?=\s|[.,;:!?)]|$)", ap)]
        f = next((e for e in reversed(E) if ap[:e] in msg and _COMMANDE.match(ap[:e])), None) if p == P[-1] and ap[:1].strip() else None
        if f is not None: bon.append((p, "apres", f)); break
    if not bon: p = P[-1]; return y[:p]+y[p+1:]
    p, ou, n = bon[0]; deb = y.rfind("`", 0, p)+1
    return y[:deb+n]+"`"+y[deb+n:] if ou == "avant" else y[:p+1+n]+"`"+y[p+1+n:]

# ---------- la derniere main ----------
def _net(s, avant):
    """Nettoie les coutures laissees par un soin ; ce qui etait deja ainsi dans le texte (tableau, code, colonne vide) ne bouge pas."""
    for r, f in ((r"(?<=\S)[ \t]{2,}(?=\S)", " "), (r"([,;]) ?,", None), (r"\(\s+|\s+\)", None)):
        s = re.sub(r, lambda m: m[0] if s[max(0, m.start()-3):m.end()+3] in avant else f or (m[1] if m.lastindex else m[0].strip()), s)
    return s.strip()
def _ses_mots(avant, apres, k):
    """Ce que la personne a ecrit elle-meme n'est jamais reecrit : un changement qui touche une suite de mots du message est defait, les autres restent. « Verifie ma phrase : je vous prie d'agreer... » garde sa phrase."""
    from difflib import SequenceMatcher
    A, B = re.findall(r"\s+|[^\s]+", avant), re.findall(r"\s+|[^\s]+", apres); nu = lambda x: " ".join(re.findall(r"[\w']+", cle(x).replace("’", "'"))); K = f" {nu(k)} "; R = []
    for o, i, j, m, n in SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        v = nu("".join(A[i:j])); R += A[i:j] if o != "equal" and len(v.split()) >= 2 and f" {v} " in K else B[m:n]
    return "".join(R)
def polir(texte, msg, lang="fr", trace=None):
    """Le texte de l'IA, a peine retouche. Un soin qui echoue ou qui perd un fait est simplement oublie : le texte d'avant reste."""
    if not texte or not texte.strip() or not msg or len(texte) > 60000: return texte
    k = cle(msg).replace("’", "'"); en = lang == "en"; s = texte
    soins = [("graves", lambda x: graves(x, msg), False), ("bavard", lambda x: bavardages(x, k), True), ("doublon", lambda x: _doublons(x, k), True), ("liste", lambda x: _hors(lambda y: _liste(y, k), x), True), ("etc", lambda x: _hors(lambda y: _etc(y, k), x), False), ("jargon", lambda x: jargon(x, msg, lang), False)]
    soins += [("naturel", lambda x: _hors(lambda y: en_naturel(y, k), x), False)] if en else [("lourd", lambda x: _hors(lambda y: lourdeurs(y, k), x), False), ("ainsi", lambda x: x if "ainsi" in k else _hors(_ainsi, x), False), ("chacun", lambda x: re.sub(r"\b([Cc]hacune?) de ces (?:deux |trois |quatre )?[a-zà-ÿ]+(?=[.,;?!]|$)", lambda m: _chacun(m, k), x) if re.search(r"\bchacune?\b", k) else x, False), ("voix", lambda x: _hors(lambda y: voix(y, k), x), False)]
    for nom, f, retire in soins:
        try: n = f(s)
        except (ValueError, IndexError, KeyError, TypeError, AttributeError): continue
        if n != s: n = _net(n, s)
        if n != s and nom in ("lourd", "ainsi", "voix", "naturel", "etc", "chacun"): n = _ses_mots(s, n, k)
        if n != s and (nom == "graves" or _sain(s, n, retire)):
            if trace is not None: trace.append((nom, s, n))
            s = n
        elif n != s and trace is not None: trace.append(("REFUS "+nom, s, n))
    return s
