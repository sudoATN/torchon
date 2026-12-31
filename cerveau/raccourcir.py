"""« Plus court » : le texte deja ecrit est resserre, au lieu d'etre reecrit depuis le debut. Plus rapide, et vraiment plus court."""
import re
SYST = {"fr": """Tu resserres un message adressé à une IA. Tu rends le même message, avec environ deux fois moins de mots.
Reste obligatoirement : la demande, chaque chiffre, chaque nom, chaque interdit (« pas de », « sans », « ne »), chaque raison qui change le résultat.
Part : les répétitions, les politesses, les hésitations, les mots qui n'apprennent rien.
Des phrases complètes, pas de liste, pas de style télégraphique. Même personne : « je » reste « je ». N'ajoute rien, ne réponds pas au message.""",
"en": """You tighten a message written to an AI. You return the same message with about half as many words.
Must stay: the request, every number, every name, every prohibition ("no", "without", "do not"), every reason that changes the result.
Goes: repetitions, politeness, hesitation, words that teach nothing.
Full sentences, no list, no telegraphic style. Same person: "I" stays "I". Add nothing, do not answer the message."""}
EX = {"fr": [("Je voudrais que tu me fasses un site pour ma boulangerie. Il faudrait que ce soit un site simple, avec les horaires et une carte pour venir. Je ne veux surtout pas de musique, parce que je trouve que la musique sur les sites est vraiment agaçante. Il faut aussi que ça marche bien sur téléphone, car presque tous mes clients regardent sur leur téléphone.", "Fais un site simple pour ma boulangerie, avec les horaires et une carte pour venir. Pas de musique. Il doit bien marcher sur téléphone : presque tous mes clients l'utilisent."),
 ("Dans mon jeu, le personnage saute, mais quand il saute, le saut est beaucoup trop lent et ça gâche le plaisir. J'aimerais bien que tu rendes le saut plus rapide, environ 30 % plus rapide, mais sans changer la hauteur du saut, car les niveaux ont été construits avec cette hauteur-là. Ne touche pas au reste du code.", "Dans mon jeu, le saut est trop lent. Rends-le environ 30 % plus rapide sans changer sa hauteur, car les niveaux en dépendent. Ne touche pas au reste du code."),
 ("Aide-moi à écrire un message à ma voisine. Le problème, c'est qu'elle fait du bruit le soir, après 22 heures, et que je me lève à 5 heures pour aller travailler. Je ne veux pas me fâcher avec elle, car elle est gentille.", "Aide-moi à écrire à ma voisine : elle fait du bruit après 22 heures et je me lève à 5 heures. Je ne veux pas me fâcher avec elle.")],
"en": [("I would like you to make me a website for my bakery. It should be a simple website, with the opening hours and a map so people can find us. I really do not want any music, because I find that music on websites is really annoying. It also has to work well on phones, because almost all my customers look at it on their phone.", "Make a simple website for my bakery, with opening hours and a map. No music. It must work well on phones: almost all my customers use one."),
 ("In my game the character can jump, but when it jumps, the jump is much too slow and it ruins the fun. I would like you to make the jump faster, about 30% faster, but without changing the height of the jump, because the levels were built with that height. Do not touch the rest of the code.", "In my game the jump is too slow. Make it about 30% faster without changing its height, since the levels depend on it. Do not touch the rest of the code.")]}
DEM = {"fr": "Message : ", "en": "Message: "}
INTERDIT = re.compile(r"\b(?:pas (?:de |d')|sans (?:aucune? )?|aucune? |without (?:any )?|do not use (?:any )?|don't use (?:any )?|not want (?:any )?|(?<!say )no )(?!(?:aucune?\b|means\b|doute|probl|souci|faire|avoir|être|longer|matter|doubt|problem|need|more|one|idea|idée|autre|other|less|raison|reason|cesse)\w*)([a-zà-ÿ]{4,})")
def perdus(a, b):
    """Chiffres, noms et interdits qui manquent dans la version courte."""
    A, B = a.lower(), b.lower(); L = [n for n in set(re.findall(r"\d+(?:[.,]\d+)?", A)) if not re.search(r"(?<![\d.,])"+re.escape(n)+r"(?![.,]?\d)", B)]      # « 3 » n'est pas dit par « 30 »
    L += [n for n in set(re.findall(r"(?<=[a-zà-ÿ,;:] )[A-ZÀ-Ý][\wà-ÿ-]{2,}", a)) if n.lower() not in B and n.lower().rstrip("s") not in B]
    neg = r"\b(?:ne|n'|pas|sans|jamais|aucune?|interdit|no|not|never|without|don't)\b"; x, y = len(re.findall(neg, A)), len(re.findall(neg, B))
    if x and not y: L.append("interdit")
    L += ["citation" for x, y in re.findall(r"«\s*([^»]+?)\s*»|\"([^\"\n]+)\"", a) if (x or y) not in b]      # un texte cite est la matiere du travail : il ne se resume pas
    for m in INTERDIT.finditer(A):                                                          # deux interdits, un seul garde : l'objet de chacun doit rester
        if not re.search(r"(?<!\w)"+re.escape(m[1][:5] if len(m[1]) > 5 else m[1][:4]), B): L.append("interdit "+m[1])
    return L
def _lignes(p, y): return re.sub(r"\s*\n\s*", "\n", re.sub(r"[ \t]+", " ", y)).strip() if "\n" in p.strip() else re.sub(r"\s+", " ", y)      # une liste garde ses lignes
def raccourcir(m, ecrit, lang="fr", flux=None):
    """Le plus court des essais fideles ; le texte d'avant si aucun ne l'est. Un long texte est resserre paragraphe par paragraphe."""
    R = []; ecrit = re.sub(r"(?m)^[ \t]*(code_\d+)[ \t]*$", r"\n\n\1\n\n", ecrit)              # un bloc de code reste seul sur sa ligne
    for p in [x for x in ecrit.split("\n\n") if x.strip()]:
        n = len(p.split())
        if n < 14: R.append(p.strip()); continue
        bon = p
        for t, g in ((.2, 7), (.6, 11))[:1 if n < 45 else 2]:                                   # deja court : un seul essai, le second abimait la phrase (26/12)
            y = _lignes(p, m.dire(SYST[lang], [(DEM[lang]+a, b) for a, b in EX[lang]], DEM[lang]+p, 60+len(p)//3, t, g, flux=(lambda z: flux("\n\n".join(R+[z]))) if flux else None)).strip()
            if not getattr(m, "coupe", False) and not perdus(p, y) and 4 < len(y.split()) < (n if n < 45 else .9*n): bon = y; break
        R.append(bon)
    return "\n\n".join(R)
