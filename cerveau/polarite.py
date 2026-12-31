"""Le meme geste, demande d'un cote et refuse de l'autre (29/12). Rien ici ne touche au texte.
inverses(source, texte, lang) : [(debut, fin, certain)] dans le message : un verbe, son objet, et un refus perdu ou ajoute ; une condition dont les deux branches sont echangees, ou dont le signe a tourne.
Pour chaque verbe, on compte ce qui le retourne : pas, jamais, sans, aucun, « oublie de », « evite de », « refuse de ». Deux retournements s'annulent : « n'oublie pas d'eteindre » = « pense a eteindre » ; « n'hesite pas a ».
Le cote refuse doit retrouver TOUS ses mots de l'autre cote (« ne conduis pas vite » n'est pas « conduis lentement »). Au doute, rien."""
import re
from ligature import lie
from functools import lru_cache
S = lambda x: frozenset(x.split())
_TOK = re.compile(r"[a-z]+(?='(?:s|ll|re|ve|d|m)\b)|'(?:s|ll|re|ve|d|m)\b(?! ?[aeiouh]\w*\b(?<=er))|n't\b|[a-z]+?(?=n't\b)|(?:[a-z]{1,2}|qu|jusqu|lorsqu|puisqu|quoiqu)'|[^\W_]+|[^\w\s]")
_CONTR = {w+"nt": w for w in "do does did is are was were would could should has have had must need".split()} | {"cant": "can", "wont": "will", "aint": "is", "cannot": "can"}
_NEG = S("pas jamais not never nt pa jamai jamé") ; _APRES = S("pas jamais rien pa jamai point guere")
_PERS = S("je j' tu t' il elle on nous vous ils elles i you he she it we they me m' te se s' le la les l' lui leur y en them him her us moi toi c' ca ce ils that this")
_SUJET = S("c' je j' tu il elle on nous vous ils elles i he she we they jsuis jai jveux") 
_ADV = S("surtout vraiment absolument meme toujours encore tout bien deja aussi juste just really actually even still also ever always please stp svp simplement plutot certainly definitely totalement completement forcement tjrs tjs jamais encore trop personnellement franchement immediatement directement already yet surely now maintenant pls plz")
_AUX = S("""ai as a ont avons avez avait avais avaient aura aurai auras auront aurait auraient aie ait aient avoir eu est es suis sommes etes sont etait etais etaient sera serai seras seront serait soit sois soient etre ete
peux peut pouvez pouvons peuvent pouvait pouvais pourra pourrai pourrais pourrait pourront pourriez puisse puisses pouvoir pu dois doit devez devons doivent devait devra devrai devrais devrait devoir du faut faudra faudrait falloir faudrait veux veut voulez voulons veulent voulait voulais voudra voudrais voudrait vouloir voulu vas va vais vont allez allons allait aller irai
do does did is are was were am be been being have has had having can could will would shall should must may might need needs needed want wants wanted going gonna wanna gotta got get let lets let's ll 'll 're 've 'd 'm 's jveux jpeux jdois jvais jai jsuis im ive ill faire fais fait supposed able allowed oblige obligee obliges autorise autorisee cense censee pret prete ready better want""")
_LIEN = S("de d' a to que qu' ne n' and")
_FAIBLE = S("""dare dares ose oser oses pense penses penser pensez penserai essaie essaye essayer essayez try tries trying tried remember remembers rappelle rappeler rappelez remind reminds veille veiller veillez make makes sure demande demander demandes ask asked asks dis dire dites dit tell told tells propose proposer besoin envie temps time peine question assure assurer faites finir commence commencer start starts begin started continue continuer keep prefere prefer aimerais aimerait souhaite souhaiter permet permettre permets reussi reussir reussit arrive arriver arrives manage managed prevois prevu compte compter comptes plan plans planned decide decided intention libre feel free tiens tenir conseille recommande recommend happy like likes love loves aime aimes souviens souvenir important mieux idee temps occasion droit raison wish hope hopes espere hate""")
_RETOURNE = S("""oublie oublier oublies oubliez oubliera oublions oubliant evite eviter evites evitez evitons evitant bannissant omettant refusant abstenant arrete arreter arretes arretez cesse cesser cessez refuse refuser refuses refusez refusent refusait interdit interdite interdire interdis defense defendu omet omettre omets omettez hesite hesiter hesites hesitez manque manquer manquez abstiens abstenir abstiennent renonce renoncer inutile impossible sans deconseille
forget forgets forgetting forgot forgotten quit avoid avoids avoiding stop stops stopping stopped refuse refuses refused refusing hesitate hesitates omit fail fails failed failing without instead rather unable lieu forbidden prohibited unnecessary empeche empecher prevent prevents""")
_MOU = S("crois croit croire croyez pense penses pensons think believe thinks suppose guess doubt doute sur sure certain certaine semble seems seem veux veut want wants voudrais faudrait") 
_DETS = S("le la les l' un une des du au aux ce cet cette ces mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs the a an my your his her our their its this these those of quel quelle quels quelles which what chaque each every some any no aucun aucune")
_NOMNEG = S("pas non not no sans without aucun aucune ni nor neither nobody personne nothing rien none jamais never")
_BORD = re.compile(r"[.;:!?,()«»\"\n]")
_CONJ = S("mais but car because donc so sinon otherwise puis then et and pcq parce puisque since si if quand when lorsque lorsqu' whenever que qu' qui who that which where dont though although yet while pendant alors cuz cause unless ou or")
_LIMITE = dict(seul=S("seulement uniquement only just exclusivement seul seule seuls seules except sauf hormis unless solely"), temps=S("avant before until till jusqu' jusqu'a apres after tant long"), mesure=S("plus moins more less than trop too assez enough maximum minimum most least davantage presque almost peine hardly barely rarely rarement nearly failli autant peu little few"), autre=S("autre autres other others else another autrement different differente"), lieu=S("plutot instead rather lieu"))
_CLASSES = [S(x) for x in ("changer modifier toucher retoucher remanier editer change modify edit touch alter tweak", "donner communiquer transmettre filer fournir remettre give share provide hand", "supprimer effacer enlever retirer virer delete remove erase", "envoyer expedier send mail", "appeler telephoner contacter joindre rappeler call phone ring contact", "acheter commander buy order purchase", "dire prevenir avertir informer parler annoncer raconter reveler mentionner signaler tell inform mention reveal", "venir assister come attend", "utiliser employer use", "partir quitter leave go", "jeter balancer throw toss discard", "signer sign", "payer regler pay settle", "publier poster publish post", "repondre answer reply respond", "inviter convier invite", "deplacer bouger move shift", "nettoyer laver clean wash", "boire drink", "manger eat", "conduire drive", "terminer finir achever finish complete", "recevoir receive get", "attendre patienter wait")]
_CL = {}
for _n, _g in enumerate(_CLASSES):
    for _w in _g: _CL.setdefault(_w, _n)
_RIENDIT = S("yet encore deja already once fois chose thing things truc trucs stuff alone seul aussi too well all tout during")
_ADJ = S("blue red green black white yellow pink purple grey gray brown orange dark light new old big small good bad short long quick final first last next nice free full weekly daily monthly simple clean petit petite grand grande nouveau nouvelle bon bonne gros grosse vieux vieille dernier derniere premier premiere prochain")
_VIDEV = S("plus par pour sur sous dans avec chez vers entre main like while off out over down back math maths non fin max min one two des est please merci thanks lot bit way near")
_ETRE = S("est es suis sommes etes sont etait etaient etais sera seront serait soit soient etre ete been is are was were am be 's 're 'm c'est im"); _AVOIR = S("ai as a ont avons avez avait avaient avais aura auront aurait has have had having avoir")
_P_ = {False: (_PERS, _CONJ, _SUJET), True: (_PERS-S("on en tu la les ce se te"), _CONJ-S("car pendant alors ou si"), _SUJET-S("on tu c'"))}
_INTACT = re.compile(r"\b(?:comme (?:(?:il|elle|ils|elles)(?: est| sont| etait| etaient)?|c'est|ca)|tel(?:le)?s? quel(?:le)?s?|intact\w*|tranquilles?|en l'etat|as (?:it |they )?(?:is|are)|alone|unchanged|untouched|inchange\w*|the way (?:it|they)|exactly as)\b"); _LAISSE = S("laisse laisser laissez laisses garde garder gardez conserve conserver leave leaves leaving keep keeping")
_INDIRECT = re.compile(r"\b(?:dis|dites|dire|savoir|sais|sait|voir|vois|verifie[rz]?|demande[rz]?|tell|know|check|see|ask|wonder|confirme[rz]?|confirm|sure|sur)(?:[ -](?:moi|lui|leur|nous|me|him|her|them|us|pas))? (?:si |s'|if |whether )$|\bwhether $")
_PLEIN = S("arrive arriver arrives start starts begin commence finir commencer continue continuer like likes love loves aime aimes tell tells ask asks propose dis dit permet keep")
_CROIT = S("think thinks believe believes guess suppose crois croit pense penses pensez want wants wish veux veut")
_HORREUR = S("deteste detestes detester horreur marre peur interdit refuse refuses evite empeche faux impossible hate hates afraid scared")

@lru_cache(8192)
def _verbe(w):
    from relations import nature
    return len(w) > 2 and "verb" in nature(w)
@lru_cache(8192)
def _nat(w):
    from relations import nature
    return nature(w)
@lru_cache(8192)
def _lem(w):
    from relations import lemmes
    return frozenset(x for x in lemmes(w) if " " not in x and "-" not in x and len(x) > 2)
@lru_cache(8192)
def _cl(w): return frozenset(_CL[x] for x in _lem(w) if x in _CL)
@lru_cache(8192)
def _colle(w):
    """« deteindre », « jaime », « loublie » : tape sans apostrophe."""
    from relations import nature
    if len(w) > 4 and w[0] in "djlmnst" and w[1] in "aeiouh" and not nature(w) and nature(w[1:]): return w[1:]
    return ""
def _jetons(t, lang):
    """[(mot, debut, fin)] ; « don't », « dont », « cannot » : le verbe, puis nt."""
    R = []
    for m in _TOK.finditer(t):
        w = m[0]; i, j = m.span()
        if w == "n't": R.append(("nt", i, j)); continue
        if w in _CONTR and (lang == "en" or w not in ("dont", "cant")): R += [(_CONTR[w], i, i+2), ("nt", i+2, j)]; continue
        if w == "ca" and t[j:j+3] == "n't": w = "can"
        if w == "wo" and t[j:j+3] == "n't": w = "will"
        if w in ("theres", "thats", "whats") and lang == "en": R += [(w[:-1], i, j-1), ("'s", j-1, j)]; continue
        if w in ("ya", "yavait"): R += [("y", i, i+1), (w[1:], i+1, j)]; continue
        if w in ("quon", "quil", "quils", "kil", "kils", "kon"): q = 2 if w[0] == "q" else 1; R += [("qu'", i, i+q), (w[q:], i+q, j)]; continue
        if (z := _colle(w)): R += [(w[0]+"'", i, i+1), (z, i+1, j)]; continue
        if len(w) > 2 and w[0] == "j" and w[1] not in "aeiouh" and (w[1:] in _AUX or _verbe(w[1:])) : R += [("j'", i, i+1), (w[1:], i+1, j)]; continue
        R.append((w, i, j))
    return R
def _seul(J, k):
    """« si le colis arrive pas » : rien ne suit « arrive » qui en ferait un simple relais (« arrive a dormir »)."""
    k += 1; w = J[k-1][0]
    while k < len(J) and (J[k][0] in _NEG or J[k][0] in _ADV): k += 1
    if w in ("dit", "dis", "tell", "tells") and k < len(J) and J[k][0] in ("que", "qu'", "that"): return True
    return k >= len(J) or J[k][0] not in _LIEN and not (_verbe(J[k][0]) and re.search(r"(?:er|ir|re|oir)$", J[k][0]))
def _fin(J, b):
    while b < len(J) and not (_BORD.match(J[b][0]) or J[b][0] in _CONJ): b += 1
    return b
class Fait:
    """Un verbe : ses formes de base, combien de fois il est retourne, ses mots avant et apres, ce qui empeche d'en etre sur."""
    __slots__ = "k lem cl n mou g d a b lim i j sg pos w vb ana dt enc q U via p s peine aide but".split()
def _args(J, x, y, sauf=()):
    from sens import _mots
    return [w for k in range(x, y) if k not in sauf and J[k][0] not in _RETOURNE for w in _mots(J[k][0]) if w not in _ADV and w not in _RIENDIT and w not in _AUX and w not in _DETS]
@lru_cache(64)
def faits(t, lang):
    _PERS, _CONJ, _SUJET = _P_[lang == "en"]; _DET = _DETS if lang == "en" else _DETS-S("a the an"); J = _jetons(t, lang); R = []; N = len(J); pris = {}; phrase = []; p = 0
    for k, (w, i, j) in enumerate(J):
        if w in ".;!?" or k and "\n" in t[J[k-1][2]:i]: p += 1
        phrase.append(p)
    q_ = {phrase[k] for k, z in enumerate(J) if z[0] == "?" }
    if "?" in t: q_ |= {phrase[k-1] for k, z in enumerate(J) if z[0] == "?" and k}
    for k, (w, i, j) in enumerate(J):
        copule = w in _ETRE or w in _AVOIR and not (lang == "en" and w in ("a", "as", "ai", "avoir"))
        if not copule and (not _verbe(w) or w in _AUX or w in _FAIBLE and not (w in _PLEIN and _seul(J, k)) or w in _VIDEV or w in _CROIT or w in _RETOURNE or w in _ADV or w in _PERS or w in _CONJ or w in _NEG or re.search(r"[a-z]days?$", w) or k and (J[k-1][0] == "no" and lang == "en" and w[-3:] != "ing" or J[k-1][0] in ("de", "d'") and lang != "en" and not re.search(r"(?:er|ir|re|oir)$", w))): continue
        if copule:                                                                         # « a rendu », « is not broken » : l'auxiliaire laisse la place au verbe
            z = k+1
            while z < N and (J[z][0] in _ADV or J[z][0] in _NEG or J[z][0] == "du" and z+1 < N and J[z+1][0] == "tout"): z += 1
            if z < N and w in _AVOIR and _verbe(J[z][0]) and J[z][0] not in _DET or z < N and J[z][0] in _RETOURNE: continue
            if w == "a" and (not k or J[k-1][0] not in _SUJET and J[k-1][0] not in ("y", "y'", "n'", "ca", "c'", "l'", "qui", "ki")): continue      # « reponds pas a ce mail » : une preposition
            if z < N and _verbe(J[z][0]) and J[z][0] not in _AUX and J[z][0] not in _FAIBLE and J[z][0] not in _RETOURNE and J[z][0] not in _DET and J[z][0] not in _VIDEV and J[z][0] not in _CONJ: continue
        z = k-1
        while z >= 0 and J[z][0] in _ADV and J[z][0] != "jamais": z -= 2 if J[z][0] == "tout" and z and J[z-1][0] == "du" else 1
        if not copule and z >= 0 and J[z][0] in _DET and not (J[z][0] in _PERS and J[z][0] not in ("a", "ce", "that", "this", "her") and z and (J[z-1][0] in _PERS or J[z-1][0] in _LIEN or J[z-1][0] in _AUX or J[z-1][0] in _NEG or J[z-1][0] in ("sans", "pour", "without"))): continue      # « le code », « a call » : un nom
        if not copule and z > 0 and J[z-1][0] in _DET and J[z][0] not in _PERS and J[z][0] not in _AUX and J[z][0] not in _NEG and J[z][0] in _ADJ and "noun" in _nat(w): continue      # « a blue poster »
        if not copule and lang == "en" and k and (J[k-1][0] in ("like", "likes", "want", "wants", "need", "needs", "love", "loves", "enjoy", "hate") or J[k-1][0] in ("have", "has", "had", "got", "get") and not re.search(r"(?:ed|en|t|n|ne|ght|ade|ld)$", w)): continue      # « she likes surprises »
        if not copule and lang == "en" and (R and R[-1].k == k-1 and not R[-1].vb and w[-3:] != "ing" and not (k+1 < N and J[k+1][0] in ("it", "him", "her", "me", "them", "us")) or J[k-1][0] == "not" and k > 1 and J[k-2][0] not in _AUX and J[k-2][0] not in _ETRE): continue      # « eat pork », « but not pork » : un nom
        nom_ = not copule and k+1 < N and (J[k+1][0] in _ETRE or J[k+1][0] in ("c'", "can", "must", "should")) and (w[-3:] == "ing" or bool(re.search(r"(?:er|ir|re|oir)$", w)))      # « smoking isnt allowed », « fumer est interdit »
        # ce qui est devant
        n = 0; mou = False; ne = False; z = k-1; g = k; U = set(); vu = 0
        while z >= 0 and k-z < 14:
            v = J[z][0]
            if v == "s'" and J[z+1][0] in ("il", "ils"): break
            if z+1 < k and J[z+1][0] in _SUJET and not (v in _NEG or v in _ADV or v in _AUX or v in ("que", "qu'", "that")): break      # « si elle a pas le temps elle laisse » : le sujet ferme la marche
            if v in ("pas", "jamais", "pa") and z and lang != "en" and not re.search(r"(?:er|ir|re|oir)$", w) and _verbe(J[z-1][0]) and (J[z-1][0] not in _AVOIR and J[z-1][0] not in _ETRE and J[z-1][0] not in ("ne", "de") or J[z+1][0] in ("la", "le", "les", "l'", "lui")) and J[z+1][0] not in ("que", "qu'"): mou = True; break      # « s'il est pas la laisse le colis »
            if v in _NEG and z and J[z-1][0] in ("if", "si", "or", "ou"): break
            if v in ("pas", "jamais", "pa") and z and _verbe(J[z-1][0]) and not any(J[z-1][0] in L for L in (_AUX, _FAIBLE, _RETOURNE, _PERS, _ADV, _LIEN, _CONJ)): mou = True; break      # « il entend pas bien » : ce refus est a un autre verbe
            if v in _CONJ and v not in ("que", "qu'", "that", "unless"): break
            if v in _NEG: n += 1; U.add(z)
            elif v == "no" and not (z+1 < N and (J[z+1][0] in _PERS or J[z+1][0] in _SUJET)) and not (z and J[z-1][0] in ("say", "says", "said")): n += 1; U.add(z)      # « if she says no we dont push » : ce no est une reponse
            elif v == "plus" and z and J[z-1][0] in ("ne", "n'"): n += 1; U.add(z)
            elif v == "plus" and z and J[z-1][0] in ("veut", "veux", "veulent", "peut", "peux", "peuvent") and re.search(r"(?:er|ir|re|oir)$", w) and lang != "en": n += 1; U.add(z)      # « elle veut plus travailler »
            elif v == "plus": mou = True
            elif v == "du" and J[z+1][0] == "tout": pass
            elif v in ("ne", "n'"): ne = True; g = z
            elif v in _RETOURNE:
                y = z+1
                while y < k and (J[y][0] in _NEG or J[y][0] in _ADV): y += 1
                if J[y][0] in ("de", "d'", "a", "to", "of", "que", "qu'") or v in ("sans", "jamais") or v in ("without", "avoid", "avoiding", "stop", "stopping", "avoids", "instead", "stopped", "quit", "avoided") and w.endswith("ing"): n += 1; U.add(z)
                else: break
            elif v in ("que", "qu'", "that"):                                                  # « je ne veux pas qu'il vienne » : le refus passe, mais on n'en jure pas
                y = z-1
                while y >= 0 and (J[y][0] in _NEG or J[y][0] in _ADV): y -= 1
                if z and J[z-1][0] in _NEG and J[y][0] not in _MOU: mou = True; break        # « c'est pas que j'aime pas »
                if y >= 0 and J[y][0] in _MOU: mou = mou or J[y][0] not in ("veux", "veut", "want", "wants", "voudrais", "faudrait"); z = y; n += any(J[u][0] in _NEG for u in range(y, min(y+3, k))); U |= {u for u in range(y, min(y+3, k)) if J[u][0] in _NEG}; g = y; continue
                mou = mou or y >= 0 and J[y][0] in _HORREUR; break
            elif v in _MOU and v not in _AUX: mou = mou or J[z+1][0] not in ("a", "de", "d'", "to")
            elif v in _ADV or v in _PERS or v in _AUX or v in _LIEN and v != "and" or v in _FAIBLE: vu += v in _AUX
            elif v in ("avant", "before", "apres", "after", "pour", "than", "trop", "too", "hard", "difficile", "attend", "attends", "wait", "waiting", "attendre", "reste", "risque", "peur", "failli", "almost", "presque", "afraid", "tarde", "yet", "from", "than", "whether"): mou = True; break
            elif v == "longer" and z and J[z-1][0] == "no": n += 1; U |= {z, z-1}; z -= 1
            else:
                y = next((u for u in range(z, max(-1, z-4), -1) if J[u][0] in ("let", "lets", "letting", "laisse", "laissez", "laisser")), None)
                if y is not None and z-y < 4 and not any(_BORD.match(J[u][0]) for u in range(y, z)):      # « dont let the kids swim » : le refus passe par « let »
                    X_ = {u for u in range(max(0, y-2), min(k, y+3)) if J[u][0] in _NEG}
                    if X_: n += 1; U |= X_; g = min(y, *X_)
                    break
                if z+1 < k and J[z+1][0] in ("de", "d'", "a", "to") and (J[z+1][0] != "a" or re.search(r"(?:er|ir|re|oir)$", w)) and (_verbe(v) or v not in _DET) and not _BORD.match(v) and v not in _CONJ and not any(J[u][0] in ("demande", "demander", "demandez", "dis", "dire", "dites", "ask", "tell", "asked", "told", "rappelle", "rappeler", "remind", "conseille") for u in range(max(0, z-4), z)): mou = True      # un verbe inconnu gouverne celui-ci
                break
            if v not in ("a", "de", "d'", "to", "le", "la", "les", "l'"): g = z
            z -= 1
        # ce qui est derriere
        y = k+1; ap = 0
        while y < N and y-k < 6:
            v = J[y][0]
            if lang == "en" and v == "you" and y+1 < N and J[y+1][0] in _AUX: break
            if v == "-" or v in _PERS and v not in _SUJET or v in ("il", "elle", "on", "vous", "nous") and J[y-1][0] == "-" or v in _ADV and v not in ("jamais", "trop"): y += 1; continue
            if v in _APRES or v in ("no", "nothing", "nobody") or copule and v in ("not", "nt", "never") or v in ("aucun", "aucune", "personne"):
                if v in ("pas", "pa", "not") and y+1 < N and J[y+1][0] in ("que", "qu'", "seulement", "only", "just", "mal", "forcement", "necessairement", "toujours", "tout", "tous", "toutes", "tres", "so", "si", "trop", "vraiment", "all", "always", "really", "very") and not (y+2 < N and J[y+2][0] in ("seul", "seule", "seuls", "alone")): mou = True
                if not (v in ("aucun", "aucune", "rien", "personne") and n): ap = 1
                U.add(y); y += 1
            elif v == "plus" and ne: ap = 1; U.add(y); y += 1
            elif v == "plus" and (y+1 >= N or _BORD.match(J[y+1][0]) or J[y+1][0] in _CONJ) and lang != "en" and w[-2:] != "ez": ap = 1; U.add(y); y += 1      # « elle demarre plus »
            elif v == "plus": mou = True; y += 1
            break
        if ap and not (ne and n): n += 1
        # la proposition
        b = y
        while b < N and not (_BORD.match(J[b][0]) or phrase[b] != phrase[k] or J[b][0] in _CONJ and not (J[b][0] in ("que", "as") and J[b-1][0] in ("ainsi", "well", "as")) or lang == "en" and J[b][0] == "you" and b+1 < N and (J[b+1][0] in _AUX or _verbe(J[b+1][0])) or (b > y or lang == "en" or ap) and J[b][0] in _SUJET and J[b-1][0] != "-" or J[b][0] in ("pour", "afin") and b+1 < N): b += 1
        a = g
        while a > 0 and not any(J[x][0] in _SUJET for x in range(g, k)) and not (_BORD.match(J[a-1][0]) or phrase[a-1] != phrase[k] or J[a-1][0] in _CONJ): a -= 1
        if a and J[a-1][0] in ("si", "if", "s'", "quand", "when") and not copule or a and J[a-1][0] in ("si", "if", "s'") and n+ap:      # « si elle repond pas envoie lui un sms » : le second verbe est l'action
            for x in range(y, b):
                if J[x][0] not in _NEG and J[x][0] not in _PERS and (_verbe(J[x][0]) and J[x-1][0] not in _DET and J[x-1][0] not in _LIEN and J[x-1][0] not in _VIDEV and J[x-1][0] not in _NEG or x == y and _verbe(J[x][0]) and ap) and not re.search(r"(?:er|ir|re|oir|ing|ed)$", J[x][0]) and (not _nat(J[x][0]) & {"adj", "adv"} or x+1 < N and J[x+1][0] in ("it", "him", "her", "me", "them", "us", "the", "moi", "lui", "-", "le", "la", "les", "nous")): b = x; break
        if any((J[x][0] in _CROIT or J[x][0] in ("sure", "sur", "certain", "certaine", "convaincu", "convinced")) and any(J[u][0] in _NEG and u not in U for u in range(max(0, x-1), min(N, x+2))) or J[x][0] in ("doubt", "doute", "doutes", "unsure") for x in range(max(0, k-9), g) if phrase[x] == phrase[k]): mou = True      # « i dont think the shop opens »
        if any(J[x][0] in ("should", "would", "could", "might", "must", "du", "aurais", "aurait", "aurions") for x in range(z, k)) and any(J[x][0] in ("have", "ve", "'ve", "aurais", "aurait", "aurions") for x in range(z+1, k)) or lang == "en" and w.endswith("ing") and z >= 0 and _verbe(J[z][0]) and J[z][0] not in _AUX and J[z][0] not in _RETOURNE and z == k-1: mou = True      # « i shouldnt have sold it », « i regret selling it »
        if ne and not n:
            if any(J[x][0] in ("que", "qu'") for x in range(k, min(b+1, N))): mou = True
            elif any(J[x][0] in ("aucun", "aucune", "personne", "rien", "ni", "nul") for x in range(a, b)): n = 1
            else: mou = True
        elif not n and any(J[x][0] in ("aucun", "aucune", "no", "nobody", "nothing", "personne") for x in range(y, min(b, y+2))) : n = 1; U |= {x for x in range(y, min(b, y+2))}
        if not n and a <= g and any(J[x][0] in ("personne", "nobody", "aucun", "aucune", "none", "no") for x in range(a, k)): mou = True
        libre = [x for x in range(a, b) if J[x][0] in _NOMNEG and x not in U and not (x and J[x-1][0] in ("ou", "or", "et"))]      # « du lait, pas du pain » : un refus qui ne porte pas sur le verbe
        f = Fait(); f.k = k; f.lem = _lem(w) if not copule else frozenset(("ETRE",) if w in _ETRE else ("AVOIR",)); f.cl = _cl(w) if not copule else frozenset(); f.n = n; f.w = w; f.vb = copule
        f.mou = mou or nom_ or any(J[x][0] in ("ni", "nor", "neither") and phrase[x] == phrase[k] for x in range(max(0, k-9), min(N, b+1))) or bool(libre) or k > 0 and J[k-1][0] in "'\"«(" or b+1 < N and J[b][0] in ("ou", "or") and J[b+1][0] in ("non", "pas", "not") or bool(a and _INDIRECT.search(t[max(0, J[a][1]-26):J[a][1]])) or a > 1 and J[a-1][0] in ("qui", "ki", "who", "that", "que", "qu'") and any(J[x][0] in ("personne", "nobody", "aucun", "aucune", "no", "none", "rien", "nothing", "pas", "not") for x in range(max(0, a-4), a-1)); f.g = _args(J, a, g); q = {J[x][0] for x in range(g, k)}; f.s = 1 if q & {"je", "j'", "i", "im", "ive", "jsuis", "jai", "jveux", "jpeux", "jdois"} else 3 if q & {"il", "elle", "ils", "elles", "he", "she", "they"} or f.g and not q & _SUJET else 0; f.peine = any(re.match(r"arriv|reuss|parvien|pe(?:ux|ut|uvons|uvez|uvent)$|can$|cant$|cannot$|could|manage|able$|sai[st]$|struggl", J[x][0]) for x in range(max(0, g), k)); f.aide = any(J[x][0] in ("aide", "aider", "aidez", "aidez-moi", "help", "comment", "how", "conseils", "conseil", "advice", "tips", "astuces", "moyen", "way", "veux", "voudrais", "aimerais", "want", "like") for x in range(max(0, k-6), k) if phrase[x] == phrase[k]); f.but = any(J[x][0] in ("idee", "idees", "idea", "ideas", "astuce", "astuces", "trick", "tricks", "tips", "conseil", "conseils", "advice", "convaincre", "convince") or J[x][0] in ("pour", "so") and J[x+1][0] in ("que", "qu'", "that") for x in range(max(0, k-10), k) if phrase[x] == phrase[k]); f.U = frozenset(U); f.p = phrase[k]; f.via = {J[x][0] for x in range(max(z, 0), k) if J[x][0] in ("temps", "time", "envie", "droit", "besoin", "need", "raison", "reason", "idee", "peine", "question", "force", "courage", "moyen", "money", "argent")}; f.q = {J[x][0] for x in range(k+1, b)} & _COMBIEN; f.enc = any(J[x][0] in ("encore", "still", "reste", "restent", "remains") for x in range(a, k)); f.dt = _args(J, y, next((x for x in range(y, b) if J[x][0] in _LIMITE["temps"]), b)); f.d = _args(J, y, b)+(_args(J, b+1, _fin(J, b+1)) if not copule and b+1 < N and J[b][0] in ("que", "qu'", "that") else [])+(["ici"] if copule and any(J[x][0] in ("ici", "here", "there") or J[x][0] == "la" and x == b-1 for x in range(k+1, b)) else []); f.a, f.b = a, b; z_ = min([g, *(x for x in U if x < k)]); f.i, f.j = J[a if a <= z_ < a+5 else z_][1], J[max(b-1, k)][2]
        f.lim = {n_: tuple(J[x+1][0] if x+1 < N and not _BORD.match(J[x+1][0]) else "" for x in range(a, b) if J[x][0] in L and not (J[x][0][:4] == "seul" and x and J[x-1][0] in ("tout", "toute", "tous", "toutes")) and x not in U) for n_, L in _LIMITE.items() if any(J[x][0] in L and x not in U and not (J[x][0][:4] == "seul" and x and J[x-1][0] in ("tout", "toute", "tous", "toutes")) for x in range(a, b))}
        si, sj = J[a-1][0] if a else "", J[a-2][0] if a > 1 else ""
        f.sg = "sauf" if si in ("unless", "sauf") or sj in ("moins", "sauf", "unless", "except") and si in ("que", "qu'", "si", "s'", "if", "when", "quand") else "si" if si in ("si", "if", "s'", "quand", "when", "lorsque", "lorsqu'", "provided", "whenever") or sj == "condition" else "tant" if sj == "tant" or si in ("until", "till", "while") or t[max(0, J[a][1]-11):J[a][1]].endswith(("as long as ", "ce que ", "ce qu'")) else ""
        if b+1 < N and J[b][0] in ("que", "qu'") and J[b+1][0] in ("si", "s'", "quand"): f.lim["seul"] = ("",)
        f.ana = not f.d and any(J[x][0] in ("le", "la", "les", "l'", "it", "that", "them", "ca") for x in range(max(a, g-1), min(b+1, N)))
        s_ = {J[x+1][0] if x+1 < N else "" for x in range(max(0, k-40), min(N, k+40)) if phrase[x] == phrase[k] and x not in U and J[x][0] in ("sans", "without", "sauf", "except", "hormis", "tant", "until", "jusqu'")}
        if s_: f.lim["sans"] = tuple(s_)
        f.pos = phrase[k] in q_ or any(J[x][0] in ("pourquoi", "why", "comment", "how") for x in range(max(0, k-9), k)) or bool(re.match(r"(?:(?:slt|salut|coucou|hey|hi|yo|bonjour|stp),? )*(?:tu|vous) (?:peux|veux|pourrais|voudrais|aurais|pouvez|voulez|pourriez|as|sais) pas\b|(?:can|could|would|will) ?n't (?:you|we)\b", t[J[a][1] if a < N else 0:]))
        if f.sg == "si" and any(h.sg == "si" and h.a == a and h.k < k for h in R) and J[k-1][0] not in ("a", "de", "d'", "to", "pour") and not re.search(r"(?:er|ir|re|oir|[a-z]{3}ing)$", w): f.sg = ""; f.i = J[min(g, k)][1]      # « si le bebe dort sonne pas » : le second verbe est l'action
        if f.sg == "si": f.i = J[a-1][1]
        R.append(f)
        if w in _LAISSE and (m := _INTACT.search(t, j, J[min(b, N-1)][2]+14)):                    # « laisse la fonction comme elle est » : ne la change pas
            h = Fait(); [setattr(h, z, getattr(f, z)) for z in Fait.__slots__]; h.lem = frozenset(); h.cl = frozenset((0,)); h.n = n+1; h.d = _args([z for z in J if j <= z[1] < m.start()], 0, sum(j <= z[1] < m.start() for z in J)); h.mou = False; h.j = m.end(); h.lim = {}; h.vb = False; R.append(h)
    return R
def _eg(a, b):
    from sens import _meme
    return _meme(a, b)
def _dans(A, B): return [w for w in A if any(_eg(w, x) for x in B)]
_TROUBLE = re.compile(r"(?:^|[,.;!?] ?)(?:no|non|nan),|\b(?:non|nan|nope|enfin|finalement|en fait|pardon|oups|oops|actually|wait(?=,| no\b| actually)|attends?(?=[ ,]*(?:non|finalement|en fait|$|[.,]))|sorry|scratch|i mean|second thought|nah|hold on|(?:uh|um|euh|hmm+|ah|oh),? no|laisse tomber|au final|inverse|contraire|opposite|no \d+|no (?:i|i'm|im|don'?t|dont|not|no|it|its|it's|that|wait)|non (?:non|mais|c'est|je|pas ca))\b")
@lru_cache(64)
def refus(t, lang):
    """[(place, phrase)] : chaque refus du texte."""
    J = _jetons(t, lang); p = 0; R = []
    for k, (w, i, j) in enumerate(J):
        if w in ".;!?" or k and "\n" in t[J[k-1][2]:i]: p += 1
        if w in ("pas", "not", "nt", "never", "jamais", "sans", "without", "aucun", "aucune", "ni", "nor", "neither", "personne", "nobody", "none") + (("no",) if lang == "en" and not (k+1 < len(J) and (J[k+1][0] in _PERS or _BORD.match(J[k+1][0]))) else ()) and not (k and J[k-1][0] in ("ou", "or", "si")): R.append((k, p))
    return R
def _verbes(M, T, lang):
    A, B = faits(M, lang), faits(T, lang); R = []; FL = []
    for x in A:
        for cl in ((False, True) if x.lem else (True,)):
            C = [y for y in B if (x.lem & y.lem if not cl else x.cl & y.cl and not x.vb)]
            if C: break
        if not C: continue
        X = [z for z in A if (z.lem & x.lem if not cl else z.cl & x.cl)]; ax = x.g+x.d
        P = [(len(_dans(ax, y.g+y.d)), y) for y in C]; h = max(p for p, _ in P); Y = [y for p, y in P if p == h]
        if any((y.n+x.n) % 2 == 0 for y in Y) or x.pos or any(y.pos for y in Y): continue
        if any((z.n+x.n) % 2 for z in X if z is not x and (not ax or _dans(ax, z.g+z.d))): continue      # le message dit deja les deux
        y = Y[0]; nie, dit = (x, y) if x.n % 2 else (y, x); mn, md = (M, T) if nie is x else (T, M)
        FL.append(x)
        if x.mou or y.mou or x.sg != y.sg or any(z.ana and z.n % 2 for z in (A if dit is x else B)): continue      # « surtout tu le dis pas » : le refus est la, sans son objet
        autre = B if dit is y else A; tn = refus(T if dit is y else M, lang); pris = set().union(*(z.U for z in autre))
        if {x.s, y.s} == {1, 3}: continue                                                      # « mon cousin a casse la vitre » : « je n'ai pas casse la vitre »
        if nie.peine and dit.aide and not nie.aide or dit.but and not nie.but: continue                                     # « j'arrive pas a dormir, aide moi » : « aide-moi a dormir »
        if nie.via and any(v in (T if dit is y else M) for v in nie.via) and tn: continue      # « j'ai pas le temps de lire » : « je lirai plus tard, je n'ai pas le temps »
        if any(p == dit.p and k not in pris for k, p in tn): continue                          # un refus de cette phrase ne porte sur aucun verbe connu : il porte peut-etre sur celui-ci
        if any((z.lem & nie.lem or z.cl & nie.cl) and z.n % 2 and (not z.g+z.d or not nie.g+nie.d or _dans(nie.g+nie.d, z.g+z.d)) for z in autre): continue      # le refus est la, avec un synonyme
        nd = nie.d
        if nie is x and "temps" in x.lim and "temps" not in y.lim and not _SUITE.search(T): nd = nie.dt
        if nie.q-dit.q: continue                                                              # « ferme pas bien » : « ferme mal »
        if dit.enc: continue                                                                 # « j'ai pas encore choisi » : « je dois encore choisir »
        tout = dit.g+dit.d; I = _dans(nd, tout); vide = not nd
        if len(I) < len(nd) or x.vb and not nd: continue
        if vide and not (_dans(nie.g, tout) or not dit.d): continue
        if any("sans" in z.lim for z in (x, y)) and ("sans" in x.lim) != ("sans" in y.lim): continue
        lx = {k: v for k, v in x.lim.items() if not (k == "seul" and x.sg and y.sg)}; ly = {k: v for k, v in y.lim.items() if not (k == "seul" and x.sg and y.sg)}
        if "temps" in lx and "temps" not in ly and x is nie and not _SUITE.search(T): lx.pop("temps")      # « ne la valide pas avant mon accord » rendu « valide-la » : plus rien ne dit d'attendre
        if any(len(w) > 5 and any(w.startswith(p) and w[len(p):len(p)+4] == dit.w[:4] for p in ("in", "im", "un", "ir", "mal", "dis")) for w in dit.g+dit.d): continue      # « trouves l'adresse introuvable »
        if lx.keys() != ly.keys() or any(not (set(lx[k]) & set(ly[k]) or not lx[k] or k == "temps" and _proche(lx[k], ly[k])) for k in lx): continue
        plus = [w for w in dit.d if not any(_eg(w, z) for z in nd+nie.g)]
        su = set().union(*(z.U for z in autre if any(z.lem & u.lem or z.cl & u.cl for u in (A if dit is y else B))))
        certain = all(k in su for k, _ in tn) and not cl and not x.vb and len(X) == len(C) == 1 and not plus and not x.lim and not y.lim and bool(nd or not dit.d) and not x.sg and not y.sg
        if (x.vb or cl) and not I: continue
        if x.vb and plus: continue
        R.append((x, y, certain))
    def change(x):                                                                         # « on annule s'il pleut » : « maintenu seulement s'il ne pleut pas ». L'action porte un autre verbe : elle est peut-etre retournee aussi, on ne sait pas
        Z = [z for z in A if not z.sg and z.p == x.p and z.lem]; z = min(Z, key=lambda z: abs(z.k-x.k), default=None)
        return z is not None and not any(z.lem & y.lem or z.cl & y.cl for y in B if not y.sg)
    R = [z for z in R if not (z[0].sg and change(z[0]))]
    return A, B, [z for z in R if not (z[0].sg and any(u is not z[0] and not u.sg for u in FL))]      # la condition et l'action retournees ensemble
_SUITE = re.compile(r"\b(?:avant|apres|une fois|d'abord|des qu\w*|quand|lorsqu\w*|atten\w*|seulement|uniquement|puis|ensuite|jusqu\w*|tant|until|till|after|before|once|when|first|then|wait\w*|only|as soon|confirm\w*|accord|si|if|midi|minuit|noon|midnight|demain|tomorrow|tonight|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|\w+day)\b|\d")
def _proche(A, B): return any(a and b and _lem(a) & _lem(b) for a in A for b in B)

# ---------- les conditions a deux branches ----------
_SI = re.compile(r"(?<!\w)(?:(?:si|if|quand|when|lorsque|in case|au cas ou) |s'(?=ils? ))"); _SINON = re.compile(r"\b(?:sinon|otherwise|or else|if not|si non|dans le cas contraire|autrement|else)\b")
_SENSCOND = [(re.compile(rf"\b(?:{a})\b"), re.compile(rf"\b(?:{b})\b")) for a, b in (("gagn\\w*|win|wins|won|victoire", "perd\\w*|los[et]\\w*|defaite"), ("passe\\w*|pass|reuss\\w+|succeed\\w*|success\\w*|marche\\w*|works?|fonctionn\\w+|ok|valid\\w*|vert|green", "echou\\w*|echec|fail\\w*|plante\\w*|casse|bug\\w*|crash\\w*|rouge|red"), ("same|meme|pareil\\w*|identi\\w*|unchanged|inchang\\w*|egal\\w*|match\\w*", "diff\\w*|autre|chang(?:e|ed|es)"), ("avant|before|earlier|plus tot|moins de|less than|under|below", "apres|after|later|plus tard|plus de|more than|over|above"), ("oui|yes|accept\\w*|agree\\w*|d'accord", "non|no|refus\\w*|decline\\w*|disagree\\w*"), ("ouvert\\w*|open", "ferme\\w*|closed"), ("quelqu'un|someone|somebody|anyone|du monde", "personne|nobody|no one"), ("pleut|pluie|rain\\w*|raining|mauvais", "beau|soleil|sunny|sec|dry"), ("present\\w*|la|dispo\\w*|libre\\w*|available|free", "absent\\w*|occupe\\w*|busy|indispo\\w*|pris\\w*|taken"))]
def _signe(t):
    """[(paire, signe)] d'une condition, refus comptes."""
    n = len(re.findall(r"\b(?:pas|no(?= [a-z]{3})|(?<!^)(?<!si )jamais|not|never|aucune?|cannot|cant|dont|doesnt|didnt|isnt|wont|arent)\b|n't\b", t)); return {(k, (-1)**n*(1 if p.search(t) else -1)) for k, (p, q) in enumerate(_SENSCOND) if bool(p.search(t)) != bool(q.search(t))}, n % 2
@lru_cache(64)
def branches(t):
    """[(mots de la condition, son texte, refusee ?, mots de l'action, debut, fin, action)]. « sinon » : la condition d'avant, retournee."""
    from sens import _mots
    E = [m for m in re.finditer(_SINON.pattern+"|"+_SI.pattern, t)]; R = []
    for n, m in enumerate(E):
        fin = E[n+1].start() if n+1 < len(E) else len(t); s = re.search(r"[.;!?\n]", t[m.end():fin]); z = m.end()+s.start() if s else fin
        if _SINON.match(t, m.start()):
            A = t[m.end():z]
            if R and _mots(A): R.append((R[-1][0], R[-1][1], not R[-1][2], tuple(_mots(A)), m.start(), z, A))
            continue
        d = max((x.end() for x in re.finditer(r"[.;:!?\n]", t[:m.start()])), default=0); d = max(d, E[n-1].end() if n else 0); av = t[d:m.start()]
        x = re.search(r",|\b(?:alors|then|you can|tu peux|vous pouvez|on|nous|call|appelle|tu|je|i'll|we)\b", t[m.end()+4:z]); c = m.end()+4+x.start() if x else z
        if x and x[0] == ",": C, A = t[m.end():c], t[c+1:z]
        elif not _mots(av) or len(av) < 6 or R and R[-1][5] > d+3: C, A = t[m.end():c], t[c:z]
        else: C, A = t[m.end():z], av
        if not _mots(A): A = C                                                               # « if the light is green press start » : pas de virgule, la phrase entiere sert des deux cotes
        if _mots(C) or _signe(C)[0]: R.append((tuple(_mots(C)), C, False, tuple(_mots(A)), m.start(), z, A))
    return R
def _echangees(M, T):
    """Chaque branche du texte fait ce que le message demandait dans l'autre cas."""
    P, Q = branches(M), branches(T)
    if len(P) < 2 or not Q: return []
    def cas(p, q):
        """+1 : la meme condition ; -1 : la condition contraire ; 0 : on ne sait pas."""
        (a, u), (b, v) = _signe(p[1]), _signe(q[1]); f = -1 if p[2] != q[2] else 1
        for k, s in a:
            for l, r in b:
                if k == l: return f*s*r
        com = _dans(p[0], q[0])
        if len(com) >= max(1, (min(len(p[0]), len(q[0]))+1)//2): return f*(1 if u == v else -1)
        return 0
    if len(P)+len(Q) > 80: return []
    _c = {}; cas0 = cas
    def cas(p, q):
        k = (id(p), id(q))
        if k not in _c: _c[k] = cas0(p, q)
        return _c[k]
    for p in P:
        for r in P:
            if p[4] >= r[4] or cas(p, r) == 1: continue
            dit = lambda w: any(a.fullmatch(w) or b.fullmatch(w) for a, b in _SENSCOND)
            ap, ar = [w for w in p[3] if not dit(w) and not any(_eg(w, x) for x in r[3])], [w for w in r[3] if not dit(w) and not any(_eg(w, x) for x in p[3])]
            bon = mal = 0; contre = cas(p, r) == -1
            for q in Q:
                x, y = len(_dans(ap, q[3])), len(_dans(ar, q[3])); c, d = cas(p, q), cas(r, q)
                if not contre: c, d = max(c, 0), max(d, 0)                                    # deux conditions sans rapport : seule compte celle que le texte reprend
                elif not c: c = -d
                c = c if contre else c-d
                if x == y or not c: continue
                if (c > 0) == (x > y): bon += 1
                else: mal += 1
            if mal > (0 if contre else 1) and not bon: return [(p[4], p[5], contre and mal > 1)]      # les deux branches echangees, aucune a sa place : sur, l'IA recommence
    return []
_VIDEN = r"(?!(?:the|a|an|my|it|to|and|that|this|them|him|her|you|is|not|me|le|la|les|un|une|de|des|que|pas|ca|en|lui|moi|toi|qui)\b)"
_ACTIF = {False: (re.compile(rf"\b(?:j'ai|jai|moi (?:qui|ki) ai|je) (?:deja |bien |toujours |aussi )?([a-z]{{3,}}) (?:a |mon |ma |mes |le |la )?{_VIDEN}([a-z]{{3,}})"), re.compile(rf"\b{_VIDEN}([a-z]{{3,}}) (?:m'a|m'ont|m'avait|me|ma) (?:deja |bien |toujours |aussi )?([a-z]{{3,}})")),
          True: (re.compile(rf"\bi (?:have |had |just |also |really |once )?([a-z]{{3,}}) (?:my )?{_VIDEN}([a-z]{{3,}})"), re.compile(rf"\b{_VIDEN}([a-z]{{3,}}) (?:has |had |just |also |really |once )?([a-z]{{3,}}) me\b"))}
_DOIT = re.compile(r"\b([a-z]{3,}) (?:qui |ki |who )?(?:doit|owes?|owed|devait) (?:encore |toujours |still )?(?:[$€]? ?\d+ ?(?:euros?|balles|dollars|bucks|francs|€|\$)?|de l'argent|money) (?:a|to) (?:mon |ma |my )?([a-z]{3,})|\b([a-z]{3,}) (?:owes|owed) (?:my )?([a-z]{3,}) (?:[$€]|\d|money)")
_MOINON = re.compile(r"(?:^|[.;!?\n] ?)((?:mon|ma|my) [a-z]+|i|je|[a-z]{3,}) (?:really |just )?([a-z]{3,}) [^.;!?\n]*?(?:,| but| mais) (?:but |mais |and |et )?(?:(?P<b>(?:my [a-z]+|i|he|she|[a-z]{3,})) (?:do|does|did)n'?t\b(?= ?(?:[.,;!?\n]|$|but|and))|(?P<c>moi|pas moi|(?:mon|ma) [a-z]+)(?: non| pas)?(?= ?(?:[.,;!?\n]|$)))")
def _echange(M, T, lang):
    """Qui fait quoi a qui, quand les deux formes sont sans detour : « j'ai aide thomas » / « Thomas m'a aide », « paul doit 50 euros a marie »."""
    from relations import memeverbe, _MUTUEL; en = lang == "en"; X, Y = _ACTIF[en]; ok = lambda v, u: memeverbe(v, u) and not _lem(v) & _MUTUEL and _verbe(v)
    if "?" in M: return []
    def moi(t): return [(m[1], m[2], m) for m in X.finditer(t)]
    def lui(t): return [(m[2], m[1], m) for m in Y.finditer(t)]
    for P, Q, P2, Q2 in ((moi(M), lui(T), lui(M), moi(T)), (lui(M), moi(T), moi(M), lui(T))):
        for v, n, m in P:
            if any(ok(v, u) and _eg(n, z) for u, z, _ in Q) and not any(memeverbe(v, u) for u, *_ in P2+Q2): return [(*m.span(), False)]
    d = lambda t: [((m[1] or m[3]), (m[2] or m[4]), m) for m in _DOIT.finditer(t)]
    A, B = d(M), d(T)
    if len(A) == len(B) == 1 and _eg(A[0][0], B[0][1]) and _eg(A[0][1], B[0][0]) and not _eg(A[0][0], A[0][1]): return [(*A[0][2].span(), False)]
    A, B = _MOINON.search(M), _MOINON.search(T); p = lambda x: "1" if x in ("i", "je", "moi", "pas moi") else x.split()[-1]
    if A and B and memeverbe(A[2], B[2]):
        a, b, c, e = p(A[1]), p(A["b"] or A["c"]), p(B[1]), p(B["b"] or B["c"])
        if a != b and _eg(a, e) and _eg(b, c): return [(*A.span(), False)]
    return []
def inverses(source, texte, lang="fr"):
    """[(debut, fin, certain)] : au plus deux endroits du message que le texte dit a l'envers."""
    source, texte = (re.sub(r"[\"\u00ab\u201c]((?:its|it['\u2019]s|it is|c['\u2019]est) \w+)[\"\u00bb\u201d]", r" \1 ", t, flags=re.I) for t in (source, texte))      # la chaine cite parfois « "its forbidden" to feed » : memes places, sans guillemets
    try: return _inverses(source, texte, lang)
    except Exception:
        if DEBUG: raise
        return []
DEBUG = False
def notes(source, texte, lang="fr"):
    """Ce que la note cite : le verbe, son refus et son objet, dans les mots de la personne."""
    R = []
    for i, j, _ in inverses(source, texte, lang):
        if j-i > 64: j = i+source[i:i+60].rfind(" ")
        x = re.sub(r"\s+", " ", source[i:j]).strip(" ,;:.")
        if len(x) > 3 and x not in R: R.append(x)
    return R
_COMBIEN = S("bien mal correctement properly well right good fort beaucoup much longtemps long souvent often vite fast tot tard early late loin far")
def seule(P, L):
    """« dont send it » (la note du sens) et « don't send it » (l'alerte du controle) : une seule note, dans les mots tapes par la personne."""
    n = lambda z: re.sub(r"[^a-z0-9]", "", _cle(str(z))); K = [n(p) for p in P]
    return [z for z in L if not any(len(n(z)) > 5 and (n(z) in k or k in n(z)) for k in K)]
def _cle(x):
    from revision import cle
    return cle(x)
def certains(source, texte, lang="fr"):
    """Ce qui merite une seconde ecriture : le meme verbe, le meme objet, une fois de chaque cote, un refus perdu ou ajoute."""
    return [re.sub(r"\s+", " ", source[i:j]).strip(" ,;:.") for i, j, c in inverses(source, texte, lang) if c][:1]
@lie
@lru_cache(64)
def _inverses(source, texte, lang):
    from revision import cle
    M, T = cle(source).replace("’", "'"), cle(texte).replace("’", "'")
    if len(M) != len(source) or len(M) > 6000 or not M.strip() or not T.strip(): return []
    R = _echangees(M, T); A, B, V = _verbes(M, T, lang)
    if _TROUBLE.search(M): V = []; R = []
    if len(V) == 2 and V[0][0].n % 2 != V[1][0].n % 2 and (V[0][0].sg or V[1][0].sg): V = []      # la condition et l'action retournees ensemble : « viens pas si t'es malade » / « viens si tu n'es pas malade »
    if any(x.sg for x, *_ in V) and (len(branches(M)) > 1 or len(branches(T)) > 1): V = [z for z in V if not z[0].sg]      # « if it does cancel him » : deux branches se comparent ensemble, pas une a une
    if any(x.sg for x, *_ in V) and re.search(r"\b(?:sauf|unless|a moins|sinon|otherwise|except)\b", T+" "+M): V = [z for z in V if not z[0].sg]
    if not V and not R: R = _echange(M, T, lang)
    for x, y, c in V: R.append((x.i, x.j, c and len(V) < 3)) if not any(x.i < v and u < x.j for u, v, _ in R) else None
    return R[:2]
