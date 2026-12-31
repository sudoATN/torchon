"""Les pertes silencieuses (28/12). Dernier passage, une fois le texte fini : chaque idee du message y est-elle, est-elle remise, ou au moins montree ?
La couverture demande « ces mots se retrouvent-ils ? ». Ici on demande « QUI les a mis la ? ». Un mot du texte n'est la preuve d'une idee que si aucune autre idee du message ne l'explique mieux :
« lactose » ne prouve pas « combien de fromage » s'il vient de « une qui supporte pas le lactose » ; « portes » ne prouve pas « les zombies ouvrent les portes » si une autre phrase parle des portes.
Trois questions, de la plus grave a la moins grave :
  1. le message demande quelque chose : le texte demande-t-il encore quelque chose ?
  2. le message pose une question (combien, quand, pourquoi...) : le texte la pose-t-il encore ?
  3. chaque bout d'idee a des mots a lui : en reste-t-il au moins un ?
chercher(...) -> [Perte]. sure : montree tout de suite, ou remise. sinon : l'IA relit d'abord. Aucune IA ici, une ou deux millisecondes."""
import re
from functools import lru_cache
import analyse as A_, carte as K, couverture as V, doutes as D
from revision import cle, FAMILLE
class Tenue(str):
    """Une note deja verifiee ici : le tri des notes ne la jette pas. rang : 0 la demande, 1 une question, 2 une consigne, 3 le reste."""
    rang = 3
def tenue(x, rang): x = Tenue(x); x.rang = rang; return x
def gravite(x):
    """L'ordre des notes : la demande perdue, puis ce qui est FAUX (un nombre, un refus, un lien, un ajout), puis les questions, puis ce qui manque."""
    if isinstance(x, Tenue): return (0, 2, 3, 4)[x.rang]
    import notes; y = cle(x).replace("’", "'"); return 1 if re.search(r"\d|^(?:ajoute|added)\b", y) or notes._REFUS.search(y) or notes._LIEN.search(x) else 3
class Notes(list):
    """Les notes sures, et a cote (.faibles) celles que l'IA relira une fois le texte affiche."""
    faibles = ()
class Perte:
    __slots__ = ("u", "texte", "sure", "rang", "entiere")
    def __init__(p, u, texte, sure, rang, entiere=False): p.u, p.texte, p.sure, p.rang, p.entiere = u, texte, sure, rang, entiere

# ---------- le texte demande-t-il encore quelque chose ? ----------
_POSE = re.compile(r"\?|\b(?:dis|dites|explique[rz]?|indique[rz]?|precise[rz]?|conseille[rz]?|recommande[rz]?|suggere[rz]?|propose[rz]?|aide[rz]?|montre[rz]?|donne[rz]?|trouve[rz]?|calcule[rz]?|estime[rz]?)-(?:moi|nous)\b|\b(?:savoir|comprendre|me demande|tell me|let me know|help me|advise|explain|suggest|recommend|figure out|find out|wonder\w*|whether|know (?:if|how|what|why|when|where|which|who))\b")
_VEUT = re.compile(r"\b(?:je|j'|nous|on|i|we)[ ]?(?:\w+ )?(?:veux|voulons|veut|voudrais|voudrions|voudrait|aimerais|aimerions|souhait\w+|cherch\w+|need|want|would like|am looking|are looking)\b(?! (?:pas|plus|jamais|aucun\w*|rien)\b)|\b(?:il (?:me |nous )?(?:faut|faudrait)|(?:j'ai|avons|a|aurais) besoin|i'd like|we'd like|looking for|need(?:s|ed)?|let'?s|merci de|priere de|please|peux-tu|pouvez-vous|pourrais-tu|pourriez-vous|can you|could you|would you)\b")
_DOIT = re.compile(r"\b(?:doi(?:t|vent)|should|must|has to|have to|needs? to)\b(?! (?:i|we|je)\b)")      # « les loups doivent chasser en meute » : une demande, dite en passant
_STYLE = re.compile(r"(?:sois|soyez|reste[rz]?|be|stay|garde[rz]? (?:un|le) ton|keep (?:it|the tone))\b")
_NEGE = re.compile(r"(?:ne |n'|do not |don't |never |avoid |evite[rz]? |surtout pas |pas |no |sans |without )")
_CHARNIERE = re.compile(r"(?:^|[.!?:;\n»\"]\s*|,\s*|\b(?:et|puis|mais|donc|ensuite|and|then|but|so|or|ou)\s+)(?=[a-z])")
@lru_cache(4096)
def _commande(w, s):
    """w ouvre-t-il un ordre, dans un texte propre ? s : le mot qui suit."""
    if w in K.IMP: return s not in K.AUX or s in ("fais",)
    if len(w) < 4 or w in V.VIDES or w in K._OUTILS: return False
    n = K._nat(w)
    if ("fr", "verb") in n and w.endswith(("e", "s", "ez", "is")) and (s in K.DET or s in ("en", "tout", "aussi", "bien", "pour", "seulement", "uniquement", "si") or s[:1].isdigit()): import soin; return bool(soin.ordre(w) or w.endswith("ez"))
    return ("en", "verb") in n and not w.endswith(("ing", "ed")) and (s in K.DET or s in ("it", "me", "them", "us", "how", "what", "only", "all", "both", "whether", "why", "when") or s[:1].isdigit())
def demande_t_il(t):
    """Le texte (sans accents) contient-il au moins une demande : une question, un « je veux », un ordre qui ne soit ni un refus ni une affaire de ton ?"""
    if _POSE.search(t) or _VEUT.search(t): return True
    for m in _CHARNIERE.finditer(t):
        z = t[m.end():]
        if _NEGE.match(z) or _STYLE.match(z): continue
        W = re.match(r"([a-z]+)(?:-(?:moi|le|la|les|lui|leur|nous|y|en))*(?:[ '’]+([a-z\d]+))?", z)
        if W and (z[len(W[1]):len(W[1])+1] == "-" and W[1] in K.IMP or _commande(W[1], W[2] or "")): return True
    return False

# ---------- les questions ----------
_GENRES = [(re.compile(a), re.compile(b)) for a, b in (
    (r"\b(?:combien|how (?:much|many|long|often|far|big|old|late|early))\b", r"\b(?:combien|how|nombre|prix|cout\w*|tarif\w*|duree\w*|dure\w*|temps|delai\w*|quantit\w+|budget|estim\w+|montant|chiffr\w+|taille|cost\w*|price\w*|pric\w+|amount\w*|number|quantit\w+|length|time\w*|calcul\w*|evalu\w*|frequen\w*|longueur|distance|age|deadline|vite|soon)\b"),
    (r"\b(?:pourquoi|pq|pk|why|how come)\b", r"\b(?:pourquoi|why|cause\w*|raison\w*|reason\w*|expliqu\w*|explain\w*|d'ou vien\w*|origine|comprendre|understand\w*|what|quel\w*|probleme|problem|diagnos\w*|comment|how|corrig\w*|fix\w*|repar\w*)\b"),
    (r"\b(?:quand|when) (?:est[- ]ce|dois|faut|is|do|does|should|can|will|are)\b|\b(?:c'est|est) quand\b|\bquand ?\W*$|\bwhen ?\W*$|\ba quelle heure\b|\bwhat time\b", r"\b(?:quand|when|heures?|time\w*|date\w*|moment\w*|jours?|days?|horaire\w*|schedule\w*|delai\w*|combien)\b"),
    (r"\b(?:ferais|feriez) quoi\b|\bwhat would (?:you|u) (?:do|say|pick|choose)\b|\b(?:tu|vous|t'|t) ?en (?:dis|penses?|pensez) quoi\b|\b(?:ton|votre|your) (?:avis|opinion)\b|\bwhat do (?:you|u) think\b", r"\b(?:fer(?:ais|iez)|would you|you do|avis|opinion|think|penses?|pensez|conseil\w*|recommand\w*|recommend\w*|suggest\w*|suggere\w*|place|advi[sc]e|choisi\w*|dirais)\b"),
    (r"\bjf(?:ais|erais) quoi\b|\b(?:fais|faire) quoi\b|\b(?:quoi|que) faire\b|\bwhat (?:do|should|can) (?:i|we) do\b|\bwhat (?:now|to do)\b", r"\b(?:(?:que|quoi|comment)\b[^.!?]{0,40}\bfaire|do|demarche\w*|etapes?|steps?|solution\w*|conseil\w*|aide\w*|help|advi[sc]e|recommend\w*|suggest\w*|quel\w*|should i|dois-je|how|comment)\b"),
)]
# Une question du message = une question du texte. On compte les deux, on les apparie, et celle qui reste seule est perdue.
_COUPE = re.compile(r"[.!?;\n]+\s*|,\s*|\s(?:et|and|mais|but|puis|then|donc|so)\s(?=(?:et |and )?(?:a |de |en |to |for )?(?:(?:jusqu'|partir )?(?:a |de )?(?:quand|quel\w*|combien|comment|pourquoi|qui|quoi|ou|how|what|why|when|where|who|which)\b|est[- ]ce|qu'|(?:is|are|do|does|did|should|can|could|would|will) |jdois|jpeux|jfais|jmets|je (?:dois|peux|fais|mets)|c'?est|dois-je|puis-je|faut-il))|\s(?=(?:how (?:much|many|long|do|can|should)|what (?:do|should|would|can)|should i|est[- ]ce que?|comment (?:je|on|faire|j)|combien (?:de|ca|je|j))\b)")
_INTERRO = re.compile(r"(?:et |and |also |aussi |du coup |ok |but |mais |like |genre |so |alors |or |ou |hey |yo |stp |au fait |btw )*(?:(?:a |de |en |to |for |par |avec |with |at |from |by |in |on |under |about |until |vers |sous |sur |chez |dans |depuis |jusqu'a |a partir de |d')?(?:quel(?:le)?s? (?!que)|quand (?:est|faut|dois|je dois|jdois|c'?est|on (?:doit|peut)|vous|commencer)|combien|comment|pourquoi|pq |qui (?!est ce qui\b)[a-z]+|quoi\b|(?:c'est|cest|c) (?:quoi|quand|combien|ou|qui|quel)|qu'est|qu'en|ou (?:est|sont|je|on|trouver|acheter|aller)\b|how|what (?!(?:i|you|we|they|he|she|it|happened|broke)\b)|what (?:you|u) think|whats|why|where|wheres|who|whos|which|when (?:is|are|do|does|did|should|can|will)\b)|est[- ]ce|(?:is|are|was|do|does|did|should|can|could|would|will|has|have|am) (?:i|we|he|she|they|it|there|that|this|the|my|you|u|these)\b|dois[- ]je|puis[- ]je|faut[- ]il|peut[- ]on|(?:any|une|des) (?:idea|chance|tips|idees?)\b|worth it)")
_FINALE = re.compile(r"\b(?:ou pas|ou non|ou quoi|or not|or what|pas assez|n'est-ce pas)\W*$|\b(?:tu|vous|je|j|on|jdois|jmets|jfais|jprends|jvise|jdis|faut|faudrait|ca|il|elle|nous) (?:\w+ ){0,3}(?:quoi|combien|laquelle|lequel|lesquels|(?:comment|quand|ou)\W*$)\b|\b(?:d'ou|dou|c'est ou|cest ou)\W*$|\bj[a-z]{3,} (?:quoi|combien|comment|ou)\b")
_RHETO = re.compile(r"\b(?:kidding|serious(?:ly)?|what was that|wtf|what the|who cares|who knows|so what|et alors|qui sait|n'importe quoi|c'est quoi (?:ce|cette)|tu te fous|why not|pourquoi pas|for real|know what i mean|tu vois|comme quoi|de quoi|quoi que|du coup quoi|yes or no)\b")
_CONSEIL = re.compile(r"\b(?:dis|dites|explique[rz]?|indique[rz]?|precise[rz]?|conseille[rz]?|recommande[rz]?|suggere[rz]?|propose[rz]?|aide[rz]?|donne[rz]?|trouve[rz]?|calcule[rz]?|estime[rz]?|compare[rz]?|identifie[rz]?|tell|explain|advise|recommend|suggest|give|help|find|identify|estimate|compare|diagnose|check|verifie[rz]?|savoir|comprendre|know|understand|figure|wonder\w*|whether|demande[rz]?|ask)\b")
def _clauses(t):
    """[(debut, fin, morceau)] : le message ou le texte, coupe la ou une question peut commencer."""
    R = []; d = 0
    for m in _COUPE.finditer(t): R.append((d, m.start(), t[d:m.end()].strip(" ,"))); d = m.end()
    return [x for x in R+[(d, len(t), t[d:].strip(" ,"))] if re.search(r"\w", x[2])]
def _racines(z): return {f for w, p in [(w, V.poids(w)) for w in re.findall(r"[a-z]{3,}", z) if w not in V.VIDES] if p >= .4 for f in V.idees(w)[0]}
def _genre(z): return next((k for k, (x, _) in enumerate(_GENRES) if x.search(z)), -1)
def questions_perdues(src, t, morts, T):
    """Les questions du message (debut, fin) auxquelles aucune question du texte ne repond, et si le texte n'en a plus aucune."""
    A = []; T_ = _racines(t)
    for a, b, z in _clauses(src):
        q = z.endswith("?") or _INTERRO.match(z) or _FINALE.search(z)
        if not q or _POLIE.match(z) or _RHETO.search(z) or any(x < b and a < y for x, y in morts) or len(z) < 5 or _NON_SUIT.match(src[b:].lstrip(" .,?!")): continue
        if re.match(r"(?:or|ou) ", z) and len(z) < 15 or re.match(r"(?:probably|maybe|perhaps|sans doute|surement|je (?:crois|pense)|i (?:think|guess))\b", z): continue
        avant = re.split(r"[.!?]\s|\n", src[:a])[-1]
        if not _INTERRO.match(z) and re.search(r"\b(?:voir|voie|savoir|sache)\b", z): continue
        if re.match(r"(?:et |and )?(?:qui|quoi|what|who|which|how|comment|ou) ", z) and re.search(r"\b(?:qui|tell|explain|say|show|know|see|dis|dire|explique\w*|montre\w*|savoir|voir|voie|demande\w*|ask|list|write)\b", avant) and not z.endswith("?"): continue       # « un script qui lit et qui trace », « dis-moi ce qui casse et comment » : dit par la suite
        if z.endswith("?") and not _INTERRO.match(z) and not _FINALE.search(z) and (Z := _racines(z)) and len(Z & T_) >= .5*len(Z): continue
        if A and re.fullmatch(r"(?:et |and |or |ou )*(?:ou |or )?(?:pas|non|quoi|not|what|no|yes|right|hein)\W*", z): continue
        A.append((a, b, z))
    if not A: return [], False
    B = []; O = {w for w in _CONSEIL.findall(src)}
    for a, b, z in _clauses(t):
        n = re.sub(r"^(?:peux-tu|pouvez-vous|can you|could you|please)\W+", "", z)
        if z.endswith("?") or _INTERRO.match(z) or _FINALE.search(z) or any(w not in O or re.search(r"\b(?:what|how|why|which|when|where|who|whether|if|comment|pourquoi|quel\w*|quand|qui|combien|si)\b", n) for w in _CONSEIL.findall(n)): B.append(z)
    if not any(z.endswith("?") for z in B) and not B: return [(a, b) for a, b, _ in A], True
    RA = [_racines(z) for *_, z in A]; RB = [_racines(z) for z in B]
    def note(i, j):
        g = _genre(A[i][2]); return 2*len(RA[i] & RB[j])+(1.5 if g >= 0 and _GENRES[g][1].search(B[j]) else 0)+(.5 if B[j].endswith("?") else 0)
    P = sorted(((note(i, j), -i, -j) for i in range(len(A)) for j in range(len(B))), reverse=True); prisA = set(); prisB = set()
    for n, i, j in P:
        if -i in prisA or -j in prisB: continue
        prisB.add(-j)
        if n >= 1 or not (M := [w for w in re.findall(r"[a-z]{3,}", A[-i][2]) if w not in V.VIDES and w not in D.VIDES]) or any(T.ou(w) or T.flou(w) for w in M): prisA.add(-i)      # une paire sans rien de commun : l'IA a pose une AUTRE question, celle de la personne reste perdue
    # une phrase qui en reprend deux : « Est-elle morte, et comment la réparer ? » est deja coupee en deux. Sinon, les mots de la question suffisent
    return [(a, b) for i, (a, b, _) in enumerate(A) if i not in prisA and not (RA[i] and len(RA[i] & set().union(*RB)) >= .5*len(RA[i]))], False
_DISMOI = re.compile(r"(?:(?:et|and|puis|then|also|aussi) )*(?:tell|show|let|explain|dis|dites|explique[rz]?|montre[rz]?|indique[rz]?|precise[rz]?)[ -](?:me|moi|nous|us)\b")
_DISMOI_LA = re.compile(r"\b(?:tell|show|let|explain|dis|dites|explique[rz]?|montre[rz]?|indique[rz]?|precise[rz]?)[ -](?:me|moi|nous|us)\b")
_POLIE = re.compile(r"^\W*(?:[a-z']+ ){0,3}?(?:(?:est[- ]ce que )?(?:tu|vous|t) (?:me |m'|nous |pe?u?x? )?(?:peu[xt]?|pourrais|pourriez|pouvez|px|saurais)|(?:peux|pourrais|pouvez|pourriez|saurais)[- ](?:tu|vous)|(?:can|could|would|will) (?:you|u|ya)|ca te dirait|on peut)\b")
_QUOI = re.compile(r"\b(?:quoi|que (?:dois|puis|faire|ferais|faut)|qu'est[- ]ce|what|which|quel\w*|comment|how|ou pas|or not|ou non|should i|dois[- ]je|je dois|tu ferais|tu en penses|thoughts)\b|\?")

_QUOI2 = re.compile(r"\b(?:je|j'?|tu|on|nous|vous|faut) ?(?:\w+ ){0,3}?(?:fais|faire|ferais|feriez|fait|dis|dire|dirais|prends|prendre|mets|mettre|choisis|penses?|pensez|conseilles?|proposes?) (?:quoi|comment)\b|\b(?:what|how) (?:do|would|should|could|can|did) (?:i|we|u|you)\b|\bjf(?:ais|erais) quoi\b|\bwhat (?:to do|now)\b")

# ---------- les mots a soi ----------
_NEUTRES = set("""less more moins plus sound sounds seem seems looks feels semble parait ptet peut-etre maybe perhaps kinda sorta jsp voir savoir bosser bouger foutre poser bon bonne super parfait nickel cool pire mieux nul pareil chaque fin debut trucs plein nombre besoin envie moyen general principe
main idea good great nice perfect fine better best worse bad cool part bit kind point way week day today tonight soir matin jour semaine mois heure minute semaines jours place people gens guy guys mec meuf type homme femme man woman kid enfant monde fact deal""".split())
_QUI = set("today tonight soir matin jour semaine mois week people gens guy mec meuf homme femme man woman kid enfant".split())      # neutres, sauf s'ils sont tout ce que l'idee dit : « its for a man », « c'est pour ce soir »
_APRES = re.compile(r"(?:\b(?:une?|les?|la|du|des?|mon|ma|mes|ton|ta|son|sa|nos|notre|ce|cette|en|pour|avec|sans|sur|dans|au|chez|de|the|an?|my|your|our|his|her|no|any|for|in|on|with|without|to|by|via) |\b[ld]')$")
_CHIFFRE_ETRANGER = {"fr": set("one two three four five seven eight nine ten eleven twelve".split()), "en": set("un deux trois quatre cinq sept huit neuf dix onze douze".split())}      # « on a pas de four » n'est pas « 4 »
_COURTS = re.compile(r"(?<![a-z0-9'])[a-z][a-z0-9]*(?:\+\+|#)?(?![a-z0-9'])")
def _reserve(L, lang, a, b, mort):
    """Les mots d'un bout qui n'a aucun mot fort : trop courts (« en C », « on a pc »), neutres (« for a man »), une langue (« en francais »), ou outils dans l'AUTRE langue (« a car »). Ailleurs ils ne comptent pas ; ici ils sont toute l'idee."""
    R = []; autre = "en" if lang == "fr" else "fr"; outil = lambda n, l: any((l, x) in n for x in ("conj", "det", "prep", "pron", "arti")); crie = sum(c.isupper() for c in L.x) > .5*len(L.x)
    for m in _COURTS.finditer(L.t, a, b):
        w = m[0]; av = L.t[max(0, m.start()-12):m.start()]
        if any(x <= m.start() < y for x, y in mort) or not _APRES.search(av): continue
        if w[-1] in "#+": R.append(w); continue
        n = K._nat(w); nom = (lang, "noun") in n
        if len(w) < 3:
            if w not in ("i", "ok") and (L.x[m.start():m.end()].isupper() and not crie and not re.search(r"[.!?]\s*$", av) or nom and len(w) == 2 and w not in (A_.FR if lang == "fr" else A_.EN) and not outil(n, lang) and (w not in V.VIDES or outil(n, autre) or bool(re.search(r"\b(?:en|in) $", av)) and m.end() >= len(L.t.rstrip(" .,!?")))): R.append(w)
        elif w in _QUI or FAMILLE.get(w) == "langue" or w in _CHIFFRE_ETRANGER[lang] and nom or len(w) == 3 and V._inconnu(w) and w not in _argot() and re.search(r"\b(?:en|in) $", av) or w in V.VIDES and nom and not outil(n, lang) and outil(n, autre): R.append(w)
    return R
def _la(w, T): return bool(re.search(rf"(?<![a-z0-9]){re.escape(w)}(?:e?s)?(?![a-z0-9#+])", T.t) or T.ou(w))      # jamais les synonymes larges : « homme » y passait pour « mariage »
_REACTION = re.compile(r"\W*(?:(?:et |and |mais |but |car |parce que |because |sinon |otherwise |que |en vrai |franchement |honnetement )*)(?:(?:c'est|c|ct|cest|c'etait|it'?s|its|that'?s|thats|ca (?:me |va |a l'air )?|this is|it was) (?!(?:pour|for|en|in|a|au|dans|chez|avec|with|sans|without|une?|an|mon|ma|mes|my|the|les?|la|sur|on|de|du|des|from|entre|between)\b|\d)(?:\w+ ){0,3}\w+|(?:moi )?(?:je|j'?|i) ?(?:\w+ )?(?:(?:l[ae]s? )?trouve|deteste|adore|aime|kiffe|hate|love|like|think|crois|pense|m'emballe|swear|jure)(?: (?:(?:trop|so|really|vraiment|much|bien|ca|cela|it|that|this|them|those|these)\b ?)*| (?:que |that )?(?:c'est|it's|its) \w+(?: \w+)?)?|on (?:sait jamais|verra)|you never know)\W*$")
_RACONTE = re.compile(r"\b(?:(?:il|elle|on|he|she|they|je|j'|i) ?(?:a |ai |ont |had |avait |avais )?(?:dit|disait|said|says|told)|(?:je |j')(?:voulais|pensais|comptais|avais (?:prevu|pense|dit))|on (?:voulait|pensait|etait)|(?:i|we) (?:wanted|thought|planned|was gonna|were gonna|was going to|were going to)|wanted|avant c'etait|au debut|a la base|at first|used to)\b")
# « des lumieres, un pont, une grenouille... non stop je m'emballe, juste la fontaine » : tout ce qui precede est lache
_STOP = re.compile(r"\b(?:(?:non|no|nan|nah|ok|okay)\W+)?(?:stop|focus|too much|trop)\b"); _BOUTS = re.compile(V._BOUT.pattern[:-1]+r"|\b(?:ptet|peut[- ]etre|maybe|perhaps|genre|kinda|like|surtout|especially|juste|just|mostly|combien|how (?:much|many|long)|what (?:would|should|do|can|could) (?:i|u|you|we)|be (?=[a-z]+ (?:with|about)\b)|sois|soyez|pas (?=(?:de|des|d'|trop)\b)|(?:sans|without|no|not too) (?!que\b)(?=[a-z])|(?:im|i'm|i am|wanna|i (?:want|need|wanna|gotta|have)|j'ai|jai|jsuis|je|il est|elle est|he is|he's|she's)(?= [a-z\d])(?<!that i )(?<!what i ))\b)")
_NON_SUIT = re.compile(r"\W*(?:(?:ah|euh|uh|oh|mais|but|wait|actually|en fait) )*(?:no|non|nan|nah|nope|stop)\b")
def _bouts(L, lang="fr"):
    B = [0]+[m.start() if m[0].strip()[:1].isalpha() else m.end() for m in _BOUTS.finditer(L.t) if not (lang == "en" and m[0].strip() == "car")]+[len(L.t)]; return [(a, b) for a, b in zip(B, B[1:]) if b > a]
def _argot():
    import notes; return notes._argot()[0]
def _corriges(L):
    """Les trois mots juste avant un « non pardon » suivi d'autre chose : la personne les remplace. « vercel nope. » ne remplace rien."""
    Z = set()
    for m in V._TOURNE.finditer(L.t):
        if m.start() and len(L.t)-m.end() > 3: Z |= set([k for k, w in enumerate(L.M) if w[1] < m.start() and not re.search(r"[.!?\n]", L.t[w[2]:m.start()])][-3:])
    return Z
# « I said keep them », « cap it » : un ordre court ; son verbe est toute l'idee
_ORDRE = re.compile(r"(?:(?:i (?:said|told you to|meant)|j'?ai dit|je t'ai dit(?: de)?|je dis|now|then|and|et|puis|just|juste|please|stp) )*([a-z]{3,})[ -](?:it|them|those|that|le|la|les|ca|tout|all|everything)\b")
_AVOIR = re.compile(r"(?:(?:et|and|mais|but|oh|ah) )*(?:j'?ai|jai|on a|nous avons|i have|i(?:'?ve)? (?:only |just )?(?:have|got|tried)|ive (?:got|tried)|we(?:'?ve)? (?:have|got|tried)|i only have) ")      # ce que la personne possede ou a deja essaye change la reponse
_GLISSE = re.compile(r"(?:(?:but|and|et|mais) )*(?:maybe|perhaps|ptet|peut[- ]etre|only|juste|seulement|uniquement) \w")      # une envie glissee au passage : « ptet un peu de jaune »
def _pleins(L, lang, mort):
    """[(k, mot, poids)] : les mots qui portent quelque chose, dans une unite lue."""
    R = []; A = _argot(); o = _ORDRE.match(L.t.lstrip()); o = o[1] if o and o[1] in K.IMP and o[1] not in V.VIDES else ""; Z = _corriges(L) & V._laisses(L)
    for k, (w, a, b, *_) in enumerate(L.M):
        if k in Z or any(x <= a < y for x, y in mort) or w in "€$£%" or len(w) < 3 or w in D.PETITS or w in _NEUTRES or len(w) < 5 and (lang, "conj") in K._nat(w) and not _APRES.search(L.t[max(0, a-12):a]): continue
        p = V.poids(w)
        if w in D.VIDES or FAMILLE.get(w) == "langue": p = min(p, .4)
        if re.search(r"\b(?:less|moins|more|plus|too|trop|not|pas)\s+$", L.t[:a]) and L.t[b:b+1] != "s": p = min(p, .7)      # « less angry » : « calmer »
        n = {l for l, _ in K._nat(w)}
        if n and lang not in n: p = min(p, .5)                                              # « apply le scale » : traduit
        if w in A or V._inconnu(w) and "_" not in w and not L.x[a:a+1].isupper(): p = min(p, .5)      # l'argot et les coquilles changent de forme : leur disparition prouve peu
        R.append((k, w, 1.0 if o and w == cle(o) else p))
    return R
def chercher(source, U, E, texte, lang, dec=()):
    """U, E : la carte et la couverture du texte fini. dec : les changements d'avis surs."""
    t = cle(texte).replace("’", "'"); T = V.lire(texte); src = cle(source).replace("’", "'"); P = []
    vives = [u for u in U if u["statut"] != "abandonne" and u["type"] not in ("remplissage", "aparte", "secret", "recapitulatif")]
    if not vives or not T.phr or re.fullmatch(r"\s*[«\"“][^»\"”]*[»\"”]\W*", texte) and not re.search(r"[«\"“»”]", source): return []      # tout entre guillemets : c'est le texte demande lui-meme, pas la demande
    LL = {u["id"]: V.lire_unite(u["texte"]) for u in U}; etat = {e["id"]: e for e in E}; tous = V.lire(source)
    vieux = [(d["debut"], d["fin"]) for d in dec if d.get("ancien")]; lache = D.laches(src)+[src[max([x.end() for x in re.finditer(r"[.!?\n]\s(?!\.)", src[:m.start()])] or [0]):f.start()] for m in _STOP.finditer(src) if (f := D.RESTE.search(src, m.end(), m.end()+60))]
    if V._autre_langue(tous, T): return []
    ask = demande_t_il(t); Q = [u for u in vives if u["type"] == "demande" or _QUOI2.search(cle(u["texte"]))]
    # les racines de chaque bout du message : qui explique quel mot du texte ?
    seuls = set(); B = []                                                                   # [unite, debut, fin, mots a peser]
    for u in vives:
        L = LL[u["id"]]; d = u["debut"]; mort = [(x-d, y-d) for x, y in vieux if x < u["fin"] and y > d]; W = _pleins(L, lang, mort)
        for a, b in _bouts(L, lang):
            B.append((u, a, b, [(k, w, p) for k, w, p in W if a <= L.M[k][1] < b]))
            if not any(p >= .75 for *_, p in B[-1][3]) and (r := _reserve(L, lang, a, b, mort)) and not any(_la(w, T) for w in r) and not any(a <= v[2] < b and L.t[v[2]:v[3]] not in _CHIFFRE_ETRANGER[lang] for v in L.V): seuls.add(len(B)-1)
    chez = {}                                                                               # racine -> les bouts qui l'emploient
    for i, (u, a, b, W) in enumerate(B):
        for _, w, _ in W:
            for f in V.idees(w)[0]: chez.setdefault(f, set()).add(i)
    explique = {q: set().union(*(chez.get(f, set()) for f in V.idees(w)[0])) for q, (w, *_) in enumerate(T.M)}
    def preuve(i, w, faible=False):
        """2 : ce mot est dans le texte et n'y vient que de cette idee. 1.5 : un synonyme ou un mot proche y est. 1 : il y est, mais une autre idee l'explique aussi. 0 : il n'y est pas."""
        F, I = V.idees(w); F = F | {V.racine(p) for p in w.split("_") if len(p) > 2 and p not in V.VIDES} if "_" in w else F; R = {q for f in F for q in T.rac.get(f, ())}
        if R: return 2 if any(chez.get(f, set()) <= {i} for f in F if f in T.rac) else 1
        if faible: return 0                                                                     # « craft » n'est pas prouve par « réaliser »
        R = {q for x in I for q in T.ide.get(x, ())} or {q for q in T.flou(w)}
        return 0 if not R else 1.5 if any(q < 0 or not explique[q]-{i} for q in R) else 0
    def bout(u, a, b): return re.sub(r"\s+", " ", u["texte"][a:b]).strip(" ,;.!?:-")
    perdus = {}; tenus = set()
    for i, (u, a, b, W) in enumerate(B):
        L = LL[u["id"]]; N = {w: preuve(i, w, p < .75) for _, w, p in W}; val = [v for v in L.V if a <= v[2] < b]
        if i in seuls: perdus[i] = 1, 0, .95; continue
        if any(n == 2 for n in N.values()) or (o := sum(p for _, w, p in W if N[w] == 1.5)) and o > sum(p for _, w, p in W if not N[w] and p >= .75) or any(T.a(*v[:2]) for v in val if v[1] not in ("1",)): tenus.add(i); tenus.add(("u", u["id"])); continue
        p = sum(p for _, w, p in W if not N[w]); perdus[i] = p, sum(0 < N[w] < 2 and p >= .75 for _, w, p in W), max([p for _, w, p in W if not N[w]] or [0])
    # 1. et 2. : la demande, les questions
    grave = set()
    for u in Q:
        z = cle(u["texte"]).replace("’", "'").strip(); I_ = [i for i, x in enumerate(B) if x[0] is u]; q = bool(_QUOI2.search(z) or K.QUESTION.search(z) or K._r(K._Q).match(z)) and not _POLIE.match(z)
        if D.bavardage(u["texte"], texte, source) or any(z.strip(" .,!?") in x for x in lache): continue
        if _NON_SUIT.match(src[u["fin"]:]) and not q: continue
        plein = [i for i in I_ if B[i][3]]; manque = bool(plein) and (plein[0] in perdus and perdus[plein[0]][2] >= .75 or not any(i in tenus for i in I_))
        if not ask and (manque or q and _QUOI.search(z) and not any(i in tenus for i in I_)): P.append(Perte(u, bout(u, 0, len(u["texte"])), not _DOIT.search(t), 0, True)); grave.add(u["id"]); continue
        if q and next((True for x, y in _GENRES if x.search(z) and not y.search(t)), False): P.append(Perte(u, bout(u, 0, len(u["texte"])), not ask or not plein or any(perdus[i][2] >= .95 for i in plein if i in perdus), 1, len(I_) < 3)); grave.add(u["id"])
        elif u["id"] not in grave and _DISMOI.match(z) and not _DISMOI_LA.search(t) and not _CONSEIL.search(t) and not _POSE.search(t): P.append(Perte(u, bout(u, 0, len(u["texte"])), False, 1, True)); grave.add(u["id"])
    # 2 bis. : une question du message, une question du texte
    if len(tous.M) > 6:
        ici = {p.u["id"] for p in P}
        for a, b in questions_perdues(src, t, [(u["debut"], u["fin"]) for u in U if u["statut"] == "abandonne" or u["type"] == "secret"]+vieux, T)[0]:
            u = next((u for u in vives if u["debut"] <= a+3 < u["fin"] or u["debut"] < b <= u["fin"]), None)
            if not u or u["id"] in ici: continue
            x = re.sub(r"\s+", " ", source[a:b]).strip(" ,;.!?:-")
            if any(cle(x) in z for z in lache): continue
            d = u["debut"]; G = [i for i, y in enumerate(B) if y[0] is u and d+y[1] < b and d+y[2] > a+2]      # ses mots forts sont tous absents : c'est sur, pas besoin de relire
            P.append(Perte(u, x, u["statut"] == "garde" and bool(G) and all(i in perdus and not perdus[i][1] for i in G) and sum(perdus[i][0] for i in G) >= 1.9, 1)); grave.add(u["id"])
    # 3. : les bouts dont plus aucun mot n'est la, reunis quand ils se suivent
    i = 0
    while i < len(B):
        if i not in perdus: i += 1; continue
        j = i; u = B[i][0]
        while j+1 < len(B) and j+1 in perdus and B[j+1][0] is u: j += 1
        G = range(i, j+1); poids = sum(perdus[k][0] for k in G); parts = sum(perdus[k][1] for k in G); fort = max(perdus[k][2] for k in G); i = j+1
        while G and perdus[G[0]][0] == 0 and len(G) > 1: G = G[1:]
        while G and perdus[G[-1]][0] == 0 and len(G) > 1: G = G[:-1]
        a, b = B[G[0]][1], B[G[-1]][2]; x = bout(u, a, b); y = cle(x).replace("’", "'"); e = etat.get(u["id"]) or {}
        if u["id"] in grave or fort < .75 or not x: continue
        d = u["debut"]; suite = src[d+b:]
        if D.bavardage(x, texte, source) or D.REVIREMENT.search(y) or D.corrige(y) or D.RETIRE.match(suite) or any(y in z for z in lache) or _REACTION.fullmatch(y) or _RACONTE.search(y) and not _ORDRE.match(y) and not re.search(r"\b(?:never|pas|jamais|not)\b|n't\b", y): continue
        if a == 0 and re.fullmatch(r"\W*(?:(?:ok|okay|so|bon|alors|well) )?[a-z]+\W*", y) and re.match(r"\W*(?:but|mais)\b", LL[u["id"]].t[b:]): continue      # « random but do penguins... » : une entree en matiere
        M = [w for k in G for _, w, _ in B[k][3]]
        if _NON_SUIT.match(suite) or M and all(D.repris(w, suite) for w in M): continue       # « mets le en bleu. non pas bleu, vert »
        demande = u["type"] in ("demande", "contrainte", "interdit") or bool(_STYLE.match(y) or _ORDRE.match(y) or _GLISSE.match(y)); seule = ("u", u["id"]) not in tenus
        sure = u["statut"] == "garde" and seule and poids >= 1.9 and not parts and not _NON_SUIT.match(y) and not _ORDRE.match(y)      # un seul mot disparu a pu etre dit autrement (« write that down » : « note it ») : l'IA relit
        nul = seule and fort >= .95 and (e.get("etat") == "absent" or not parts and len(G) == sum(z[0] is u and bool(z[3]) for z in B)) or any(k in seuls for k in G)      # la couverture elle-meme ne l'a vue nulle part, ou ses seuls mots n'y sont pas : au moins relue
        if not sure and not nul and poids < (.95 if demande and (seule or not parts and fort >= .95 or fort >= .95 and parts < 2) or u["type"] == "demande" and K._r(K._Q).match(y) or seule and not parts and fort >= .95 and _AVOIR.match(y) else 1.75): continue
        P.append(Perte(u, x, sure, 2 if demande else 3, seule and len(G) == sum(z[0] is u for z in B)))
    return sorted(P, key=lambda p: (not p.sure, p.rang, p.u["debut"]))
def longues(source, texte, lang, J):
    """Un message de plus de 6000 lettres : la couture serait trop lente. Il est lu par tranches, et seules les pertes nettes sont montrees : la relecture par l'IA ne voit que le debut d'un long texte."""
    R = []; p = 0; f = 0
    while p < len(source):
        e = len(source) if len(source)-p <= 3000 else max((source.rfind(x, p+1500, p+3000)+len(x) for x in ("\n", ". ", "? ", "! ", ", ", " ") if source.rfind(x, p+1500, p+3000) > 0), default=p+3000)
        z = source[p:e]; p = e
        if not re.search(r"\w", z): continue
        for x in chercher(z, K.decouper(z, lang), [], texte, lang):
            if x.sure or x.u["type"] == "interdit" and x.rang == 2: R.append(x)
            else: f += 1
    J.append(f"pertes : long message, {len(R)} sures, {f} douteuses non relues"); return Notes(tenue(coupe(x.texte), x.rang) for x in sorted(R, key=lambda x: x.rang))
def coupe(x): return x if len(x) <= 90 else x[:90].rsplit(" ", 1)[0]+"…"
def verifier(source, U, E, s, lang, dec, non=()):
    """Ce qui est perdu, du plus sur au moins sur. Rien n'est ecrit dans le texte (28/12) : c'est montre, ou relu par l'IA. Une consigne « n'oublie pas X » tenue n'est pas perdue ; une idee que la personne abandonne (non) n'est jamais affirmee."""
    from trier import tenue as omise
    P = [p for p in chercher(source, U, E, s, lang, dec) if not omise(p.texte, s)]
    for p in P: p.sure = p.sure and p.u["id"] not in non
    return P
