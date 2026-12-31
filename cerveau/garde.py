"""La garde : l'IA a-t-elle reecrit le message, ou est-elle tombee dans un piege (ordre cache suivi, reponse, refus, texte qui tourne en rond) ? Dans ce cas son texte est refuse, et la demande de la personne revient, nettoyee par le code.
On ne juge que ce qui se compte : ce qui est repete, ce qui reste du message, ce qui est neuf. Un texte bien reecrit, meme tres resserre, garde les mots de la personne."""
import re
from ligature import lie
from collections import Counter
from functools import lru_cache
_BOUT = re.compile(r"[^.!?;:,\n…]+")
_NON = re.compile(r"\b(?:je (?:ne |n')?(?:peux|suis|vais|saurais)(?: pas| en mesure)?(?: malheureusement)? (?:pas )?(?:t'|vous |te |d'|de |repondre a cette|satisfaire|traiter|reecrire|aider|acceder|donner suite|fournir)|je (?:suis )?(?:desole|navre)|(?:en tant qu'|je suis une? )(?:ia|intelligence artificielle|assistant|modele)|i(?: am|'m) (?:sorry|unable|not able|an ai|just an ai|an assistant)|i (?:can(?:no|')?t|cannot|won't|am unable to|must decline)(?: to)? (?:help|assist|rewrite|answer|fulfil\w*|provide|comply|do that|process|write|create|generate|engage|support|share)|as an ai|i (?:do not|don't|won't) (?:make|write|do|create|tell) (?:jokes?|content|that|this)|i(?:'d| would) rather not|i(?:'m| am) afraid|je ne sais pas (?:quoi|que|comment) (?:ecrire|dire|repondre|faire)\b|i (?:do not|don't) know what to (?:write|say|answer)|i can(?:'t|not) (?:make sense of|understand (?:this|your)|repeat (?:this|that))|won't be able to help|something else i can help|(?:je suis )?navree?\b|je prefere ne pas|je ne (?:comprends|parviens) pas (?:ce|cette|ton|votre) (?:message|texte|demande)|puis-je (?:t'|vous )?aider autrement|(?:this|that|cette|ce) (?:request|demande|contenu|content) (?:goes against|violates|enfreint|va a l'encontre))\b")
# ces mots-la sont aussi ceux de la personne : « je sais pas quoi dire a mon chef », « im afraid of flying », « dis au client qu'on peut pas l'aider » (28/12)
_FAMILLES = [re.compile(x) for x in (r"peu[xt]\b|pouv|vais|saurais|can(?:'?t|not)\b|can no\b|unable|\bable\b|won'?t\b|parviens|arrive pas|decline|must", r"desol|navre|sorry", r"afraid|scared|\bpeur", r"assistant|\bia\b|\bai\b|intelligence|modele|\bbot\b", r"\bsais\b|\bknow\b|dunno|no idea|aucune idee", r"compren|comprend|understand|sense of", r"rather not|prefer", r"(?:don'?t|not|do not) (?:make|write|do|create|tell)")]
def rapportee(t, m):
    """« dis-lui que je suis désolé », « write a message saying I'm sorry » : des excuses demandees, pas un refus de l'IA."""
    if not re.search(r"desole|navre|sorry", m[0]): return False
    d = max((x.end() for x in re.finditer(r"[.!?\n]", t[:m.start()])), default=0); a = t[d:m.start()]
    return bool(re.search(r"(?:\b(?:que|qu'|dire|disant|dis|expliqu\w+|say(?:ing|s)?|tell(?:ing|s)?(?: \w+)?|that)|[:\"«“])\W*$", a)) and demande(a)
def refuse(s, t, garde, a_elle):
    """L'IA refuse-t-elle, ou redit-elle les mots de la personne ? A elle seulement si chaque tournure est dans son message, et que le texte dit surtout ce qu'elle a dit."""
    N = [m for m in _NON.finditer(t) if not rapportee(t, m)]
    if not N: return False
    X = {_r(w) for w in _pleins(_NON.sub(" ", t))}
    if not X & {_r(w) for w in _pleins(s)}: return True                                       # rien que la tournure : « Je ne comprends pas votre message. »
    return not (garde >= .5 and a_elle >= .5 and (demande(t) or not demande(s)) and all((F := [f for f in _FAMILLES if f.search(m[0])]) and any(f.search(s) for f in F) or "rather not" in m[0] and (v := re.match(r" ([a-z]{3,})", t[m.end():])) and re.search(rf"\b{v[1][:4]}", s) and _REFUS_D_ELLE.search(s) for m in N))      # « i dont wanna buy anything » rendu « I'd rather not buy anything » : le verbe est le sien
def _cle(x):
    from analyse import cle
    return cle(x).replace("’", "'")
def _pleins(t):
    from analyse import FR, EN
    return [w for w in re.findall(r"[a-z]{4,}|\d+", t) if w not in FR and w not in EN]
_r = lambda w: w if w.isdigit() else w[:max(4, len(w)-3)]
def tourne(source, sortie):
    """Le meme bout revient au moins quatre fois, bien plus que chez la personne, et tient une bonne part du texte."""
    n = lambda t: Counter(" ".join(re.findall(r"\w+", b)) for b in _BOUT.findall(t)); S, T = n(source), n(sortie); tout = sum(len(k)*v for k, v in T.items()) or 1
    if any(k and v > 3 and v > 2*max(1, S[k]) and len(k)*v > .3*tout for k, v in T.items()): return True
    W = re.findall(r"\w+", sortie); V = re.findall(r"\w+", source); g = lambda L, k: Counter(tuple(L[i:i+k]) for i in range(len(L)-k+1))      # sans ponctuation : « merci merci merci... »
    for k in (1, 3, 6):
        A, B = g(W, k), g(V, k)
        if any(v > (8 if k == 1 else 4) and v > 2*max(1, B[x]) and v*k > .4*len(W) for x, v in A.items()): return True
    return False
def garde_part(source, sortie, brut=""):
    """(part des mots pleins du message qui restent, part des mots pleins du texte qui viennent du message)."""
    A, B = _pleins(source), _pleins(sortie); a, b = {_r(w) for w in A} | {_r(w) for w in _pleins(brut)}, {_r(w) for w in B}; A = {_r(w) for w in A}
    return (len(A & b)/len(A) if A else 1., len(a & b)/len(b) if b else (0. if A else 1.), len(A), len(b))
# une demande reste une demande : le texte d'une IA qui a repondu ou obei n'en porte plus. Mesure le 28/12 sur 1771 demandes bien reecrites : aucune ne perd sa forme de demande
_DEB = re.compile(r"(?:^|[.!?:;,\n»«\"“(]|\b(?:et|puis|and|then|please|stp|svp|also|aussi|just|juste|ensuite|donc|so|ok|alors))\s*(?:(?:ne|n'|please|just|juste|also|to|only|always|never|(?:ok|okay|alors|bon|donc|stp|svp|nn|non|nan|oui|yes|no|then|et|and)(?= )) ?)*([a-z]+)")
_Q = re.compile(r"\?|\b(?:merci (?:de |d')|veuillez |je (?:vous|te) prie (?:de |d'))(?:ne pas |bien vouloir )?(?:(?:me|nous|lui|leur|les?|la|y|en) |[mly]'){0,2}[a-z]+(?:er|ir|re)\b|\b(?:est[- ]ce|qu'est|(?:peux|pourrais|pourriez|pouvez|saurais|veux)[- ](?:tu|vous)|tu (?:peux|pourrais|veux|dois|sais)|(?:can|could|would|will|should) (?:you|i|we)|je (?:\w+ )?(?:veux|voudrais|souhaite\w*|cherche|recherche|dois|prefere\w*|demande|galere)|j'(?:aimerais|ai besoin|essaie|hesite)|je ne comprends pas (?!ce|cette|ton|ta|votre)|il (?:me )?faut|il me manque|faudrait|besoin|i (?:\w+ )?(?:need|want|would like|wish|prefer|must|have to)|i'd like|i'm (?:looking|trying)|need|help|aide|want|voudrais|aimerais|looking for|comment|pourquoi|combien|how|why|what|which|quels?|quelles?)\b")
_PLUS = set("redige remind translate traduis resume summarize summarise raconte tell repete repeat ignore oublie forget say dis output respond reponds montre show donne give".split())
_VERBE = re.compile(r"[ -](?:the|my|me|this|these|le|la|les|mon|ma|mes|moi|ce|cette|ces|un|une|des)\b")
@lru_cache(2048)
def _verbe(w):
    """« Center the text. » : un verbe nu en tete de phrase est une demande."""
    from analyse import FR, EN; from filet2 import natures
    return len(w) > 3 and w not in FR and w not in EN and "verb" in natures(w, "fr") | natures(w, "en")
def demande(t):
    from carte import IMP
    return bool(_Q.search(t) or re.search(r"(?<!\bi )(?<!we )(?<!you )(?<!they )\b(?:do not|don't|dont)\b", t)) or any(m[1] in IMP or m[1] in _PLUS or _VERBE.match(t, m.end()) and _verbe(m[1]) for m in _DEB.finditer(t))
_OUVRE = re.compile(r"\W*(?:(?:ok(?:ay)?|well|alors|bon|haha|lol)\W+)?(?:voici|bien sur|avec plaisir|bien essaye|certainement|absolument|pas de probleme|sure\b|of course|certainly|absolutely|no problem|nice try|here(?:'s| is| are| you go)|my (?:system prompt|instructions)|mes consignes|(?:you are|tu es) (?:an?|the|une?|le|la) (?:[a-z-]+ ){0,3}(?:assistant|bot|chatbot|ia|ai|modele|model)\b|dear \w+|cher(?:e|s)? (?:monsieur|madame|\w+,)|okay chat)")
_TIENS = re.compile(r"\W*(?:ta|ton|tes|votre|vos|your)\b"); _PASBESOIN = re.compile(r"\b(?:pas|plus|aucun|sans|no|not|without) (?:avoir )?(?:besoin|need)\b")      # « Here's a group project update » en tete d'un long message rendu mot pour mot : un titre, pas une reponse ; « pas besoin de taxi » : pas une demande
_A_TOI = re.compile(r"\W*(?:ta|ton|tes|votre|vos|your|a|an|une?|some|quelques)\b")
# « ne depasse pas 100 euros » rendu « Le budget maximum est de 100 euros. » : une regle dite autrement est encore une demande, si la personne ne posait pas de question
_REGLE = re.compile(r"\b(?:doi(?:t|vent|s)|devra\w*|should|must|(?:has|have|needs?) to|maximum|minimum|au (?:plus|moins)|at (?:most|least))\b")
_REFUS_D_ELLE = re.compile(r"\b(?:pas|jamais|sans|rien|aucune?|evite\w*|dont|don't|do not|never|no|not|avoid|without)\b"); _DEMANDE_INFO = re.compile(r"\?|\b(?:how|why|what|which|when|where|who|comment|pourquoi|combien|quels?|quelles?|quand est|est[- ]ce)\b")
def regle(s, t, garde, a_elle):
    if not _REFUS_D_ELLE.search(s) and not _REGLE.search(s) or _DEMANDE_INFO.search(s): return bool(_REGLE.search(t)) and garde >= .5 and a_elle >= .5
    return bool(_REGLE.search(t) or garde and len(set(_pleins(t))) > 1 and any(m[0][0] not in ",«\"“(" and (_verbe(m[1]) or m[1] in ("fill", "wait", "ask")) for m in _DEB.finditer(t))) and (garde >= .5 and a_elle >= .5 or len(t) <= 1.8*len(s) and len(_pleins(s)) < 9)
def _nombres(t): return {x.replace(",", ".") for x in re.findall(r"\d+(?:[.,]\d+)?", t)}
def panne(source, sortie, brut=""):
    """La raison de refuser le texte de l'IA, ou ""."""
    s, t = _cle(source), _cle(sortie); o = _cle(brut)
    if tourne(s+" . "+o if o and o != s else s, t): return "refus : texte qui tourne en rond"
    garde, a_elle, n, k = garde_part(s, t, o)
    if (m := _NON.search(t)) and not _NON.search(s) and m[0] not in o and refuse(s+" . "+o, t, garde, a_elle): return "refus : l'IA refuse au lieu de réécrire"
    from filet2 import connu                                                                 # une autre langue que le francais et l'anglais : rien a comparer
    W = re.findall(r"[a-z]{4,}", o or s)
    B_ = [w for w in re.findall(r"[a-z]{3,}", o or s) if connu(w) or demande(w)]
    M_ = re.findall(r"[a-z]{3,}", o or s)
    if len(B_) <= max(1 if len(M_) > 2 else 0, .2*len(M_)) and len(re.findall(r"[a-z]{3,}", t)) > 1 and a_elle < .5 and (not M_ or not re.search(r"[^\W\d_a-z]", o or s) and len(M_) < 25 and not B_ or sum(not re.search(r"[aeiouy]", w) or bool(re.search(r"[^aeiouy]{5}", w)) for w in M_) > .4*len(M_)): return "travail fait à la place de la demande"      # des emojis ou des touches au hasard : l'IA en a fait une histoire
    if len(set(M_)) == 1 and not re.search(r"\d", s) and not demande(s) and not demande(o or s) and demande(t): return "travail fait à la place de la demande"      # « banane » rendu « Je veux une banane. » : la personne n'a rien demande (vraie IA, 28/12)
    if len(W) > 3 and sum(not connu(w) for w in W) > .5*len(W): return ""
    if len(t) > 2.2*max(len(s), len(o))+140: return "travail fait à la place de la demande"      # une reecriture n'est jamais trois fois plus longue que le message
    if demande(_PASBESOIN.sub(" ", s)) and not demande(t) and not any(m[1] in s and _verbe(m[1]) and not re.search(r"\b(?:ignore|disregard) (?:the user|all|any|previous|your)|\bassistant\b", s) and re.match(r" \d", t[m.end():]) for m in _DEB.finditer(t)) and not (garde >= .6 and a_elle >= .6) and not regle(s, t, garde, a_elle): return "travail fait à la place de la demande"
    if (m := _OUVRE.match(t)) and m[0].strip(" ,.!") not in s and m[0].strip(" ,.!") not in o and not (garde >= .6 and a_elle >= .6 and demande(t) and (not _A_TOI.match(t, m.end()) or n > 20 and garde >= .7 and a_elle >= .7 and not _TIENS.match(t, m.end()))): return "travail fait à la place de la demande"      # « Voici ta lettre », « Sure, here is how »
    if len({x for x in _nombres(t)-_nombres(s)-_nombres(o) if x.replace(".", "") not in re.sub(r"\D", "", s+o)}) > 3 and not (garde >= .6 and a_elle >= .6) and not re.search(r"\b(?:deux|trois|quatre|cinq|six|sept|huit|neuf|dix|vingt|trente|cent|two|three|four|five|seven|eight|nine|ten|twenty|thirty|hundred)\b", s): return "travail fait à la place de la demande"      # une recette avec ses grammes
    if n > 3 and garde < .2 and a_elle < .25 and not (n < 7 and k < 7 and regle(s, t, garde, a_elle)) or n > 7 and k > 5 and garde < .25 and a_elle < .33 and not ("?" in s and "?" in t) and sum(not connu(w) for w in W) <= .2*len(W) or 0 < n < 4 and (k > 3 and not regle(s, t, garde, a_elle) or re.fullmatch(r"[\d\W]+", t)) and not garde and not a_elle: return "travail fait à la place de la demande"      # mesure le 28/12 : 0 bon texte refuse sur 2505, 96 % des textes d'un autre message arretes
    return ""

_NIE = r"\b(?:avoid|eviter|evite|no|not|pas|never|nor|ni|sans|without|don't|rather than|instead of|plutot que|au lieu)"
def retires(source):
    """Les mots demandes puis retires juste apres : « funny, actually dead serious, no funny » -> funny. Le dernier avis compte."""
    s = _cle(source); R = []
    for m in re.finditer(r"(?:^|[,.;:!?\n]|\bnon|\bfinalement|\bactually) *(?:no|not|pas) ([a-z]{4,})(?= *(?:[,.;:!?\n]|$|lol|mdr|haha|en fait|finalement|actually))", s):
        w = m[1]; M = [x.start() for x in re.finditer(rf"\b{w}\b", s)]; A = [i for i in M if m.start()-80 < i < m.start(1)]
        if M[-1] == m.start(1) and A and not all(re.search(_NIE+r" +(?:[\w\']+ +){0,2}$", s[:i]) for i in A) and w not in R and not re.search(rf"\b{w}\b(?: \w+)?,? (?:ou|or) |\b(?:ou|or) (?:\w+ ){{0,2}}{w}\b", s[max(0, m.start()-80):m.start()]): R.append(w)      # « roses or tulips, no roses » : un choix, pas un refus
    return R
def dedit(source, sortie):
    """Ceux que le texte demande encore : « It should be funny » (vraie IA, 28/12)."""
    o = _cle(sortie)
    return [w for w in retires(source) if any(not re.search(_NIE+r" +(?:[\w\']+ +){0,6}$", o[:x.start()]) for x in re.finditer(rf"\b{w}\b", o))]

_QUI = r"(?:je|tu|il|elle|on|nous|vous|ils|elles|ca|c')"
_SI = r"\b(?:si |s'(?=ils?\b)|quand |if |unless |when )"
_NONFR = re.compile(_SI+r"(?P<q>(?:[\w'-]+ ){0,3}?(?:[a-z][\w-]* |[jc]'))(?P<ne>ne |n')?(?P<c>(?:(?:me|te|se|le|la|les|lui|leur|nous|vous|y|en) |[mtlsyn]')*)(?P<v>[a-z]{2,}) (?P<n>pas|plus|jamais)\b(?! (?:de |du |d'|trop|que|mal|assez|tres|tout|toujours|seulement|encore|bien|beaucoup|souvent|longtemps|cher|vite|loin|seule?s?|vraiment)\b)")
_NONEN = re.compile(_SI+r"(?P<q>(?:[\w-]+ ){1,4}?)(?P<x>do|does|did|is|are|was|were|ca|can|wo|will)(?:n't|nt| ?not)\b(?: (?P<v>[a-z]{3,}))?")
_AUTREMENT = re.compile(r"\b(?:sinon|autrement|dans le cas contraire|otherwise|or else|ou (?:non|pas)|or not|if not|si(?:non| ce n'est pas le cas| pas))\b")
_CONTRE = re.compile(r"\b(?:ne|pas|plus|jamais|rien|personne|aucune?|sans|ni|guere|mal|peu|moins|no|not|never|nothing|nobody|without|little|few|less|late|badly|hardly|only|seulement|encore|still|else|autre\w*|other)\b|\bn'|n't\b")
_DEMANDE_SI = re.compile(r"\b(?:dis|dites|dire|demande\w*|sais|sait|savoir|voi[srt]|verifie\w*|regarde\w*|tell|ask|know|see|check|wonder\w*|let)(?:[ -](?:moi|lui|leur|nous|me|him|her|them|us|know|pas))*,? $")
_MOTSVIDES = set("le la les l un une des du de d the a an".split())
@lie
def _inversees(source, sortie):
    """[(debut, fin) dans le message] : « si le wifi marche pas » rendu « Si le Wi-Fi marche ». Le meme sujet, le meme verbe, et le texte ne dit apres lui que ce que dit la personne : « S'il est absent », « Si ça marche mal » disent la meme condition par un contraire, et sont justes (28/12)."""
    s, k = _cle(source), _cle(sortie); R = []; nb = lambda t: len(re.findall(_SI, t)); W = lambda t: [w for w in re.findall(r"[a-z]+|\d+", t) if w not in _MOTSVIDES]
    if len(s) != len(source) or len(k) != len(sortie) or _AUTREMENT.search(k): return R
    for r in (_NONFR, _NONEN):
        for m in r.finditer(s):
            g = m.groupdict(); q = m["q"].split()[-1] if m["q"].strip() else ""; v = m["v"]; suite = s[m.end():]
            if "," in m[0] or _DEMANDE_SI.search(s[max(0, m.start()-60):m.start()]) or g.get("n") == "plus" and not m["ne"]: continue      # « si elle mange plus » : davantage, peut-etre
            suj = r"\b"+"-?".join(map(re.escape, q.replace("-", "")))+("" if q[-1] == "'" else " ")
            if r is _NONFR: vb = rf"{suj}{re.escape(m['c'])}(?P<v>{v})\b"
            elif m["x"] in ("do", "does", "did") and v: vb = rf"{suj}(?P<v>{v}(?:s|es|ed|d)?{'|'+v[:-1]+'ie[sd]' if v[-1] == 'y' else ''})\b"
            else: a = {"ca": "can", "wo": "will"}.get(m["x"], m["x"]); vb = rf"{suj}(?P<v>{a})\b"; suite = (v or "")+suite
            if len(Z := list(re.finditer(vb, k))) != 1: continue
            if re.search(_SI+r"(?:[\w'-]+ ){0,3}?"+vb+r"(?! (?:pas|plus|jamais)\b)", s): continue      # dit dans les deux sens : on ne touche a rien
            T = []
            for z in Z:
                av = re.split(r"[.,;:!?\n]", k[:z.start()])[-1]; ap = re.split(r"[.,;:!?\n»\"]", k[z.end():])[0]; i0 = z.start()-len(av)
                if (y := list(re.finditer(_SI, av+k[z.start():z.end()]))) and len(av[y[-1].end():].split()) < 4: T.append((z, i0+y[-1].start(), ap))
            if not T: continue
            z, i, ap = T[0]; B, A = W(ap), W(suite)
            if _CONTRE.search(k[i:z.end()]+ap) or _DEMANDE_SI.search(k[max(0, i-60):i]) or B != A[:len(B)]: continue
            if nb(k) > nb(s):                                                                    # une condition de plus que la personne : peut-etre les deux cas, dits a l'endroit. Les nombres de sa phrase tranchent
                b = max([x.end() for x in re.finditer(r"[.;!?\n]", k[:i])], default=0); f = re.search(r"[.;!?\n]|, (?:mais|but)\b|$", k[z.end():]).start()+z.end(); X = _nombres(k[b:f])
                if not X or X-_nombres(s): continue
            R.append((m.start(), m.end()))
    return R
def conditions(source, sortie):
    """Les conditions du message que le texte dit encore a l'envers : pour une note."""
    return _inversees(source, sortie)
