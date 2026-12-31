"""Les questions sur mesure. Mesure le 26/12 (banc/) : une IA forte connait deja le metier, lui reciter des conseils n'aide pas.
Ce qu'elle ne peut pas deviner, c'est ce que la personne a en tete et n'a pas ecrit. L'IA locale le repere dans CE message, et prepare l'etiquette ou la reponse ira (« Bois de la terrasse : du pin. ») : une phrase a completer donnait du mauvais francais."""
import re
from functools import lru_cache
from analyse import cle
from revision import FAMILLE
from metier import _PLANTE
N = 4
SYST = {"fr": """Une personne va envoyer une demande à une IA. Tu trouves ce qu'elle a oublié de dire et que l'IA ne peut pas deviner.
Écris 4 lignes, de la plus utile à la moins utile. Chaque ligne : une question courte, puis « | », puis une étiquette de 2 à 6 mots, sans verbe à compléter, qui annoncera la réponse.
Chaque question :
- porte sur un fait que seule la personne connaît : pour qui c'est, à quoi ça va servir, quand, où, avec quoi, combien, ce qui a déjà été essayé, un détail vrai ;
- change vraiment le résultat selon la réponse, et se répond en quelques mots ;
- peut réunir deux faits voisins : du quand au quand, le prix et ce qu'il comprend ;
- ne porte jamais sur ce que la demande dit déjà ;
- ne demande ni compétence technique, ni goût vague, ni le travail lui-même.
Tutoie la personne.""", "en": """A person is about to send a request to an AI. You find what they forgot to say and the AI cannot guess.
Write 4 lines, from most useful to least useful. Each line: a short question, then "|", then a label of 2 to 6 words, not an unfinished sentence, that will introduce the answer.
Each question:
- is about a fact only the person knows: who it is for, what it will be used for, when, where, with what, how much, what was already tried, a true detail;
- really changes the result depending on the answer, and can be answered in a few words;
- may join two related facts: from when to when, the price and what it includes;
- is never about something the request already says;
- never asks about technical skill, vague taste, or the work itself."""}
EX = {"fr": [
 ("Je voudrais une affiche pour la brocante du 14 juin, dans un style rétro, lisible de loin, sans photo.", "Où a lieu la brocante, et à quelle heure ? | Lieu et heure de la brocante\nL'affiche sera imprimée ou partagée en ligne ? | Usage de l'affiche\nQui vient d'habitude : des familles, des chineurs ? | Les visiteurs\nQuel contact faut-il afficher ? | Contact à afficher"),
 ("Mon chien aboie toute la nuit. Que faire ?", "Depuis quand, et qu'est-ce qui a changé à ce moment-là ? | Début des aboiements\nOù dort-il, et avec qui ? | Où il dort\nQu'as-tu déjà essayé ? | Ce que j'ai déjà essayé\nQuel âge et quelle taille a-t-il ? | Âge et taille du chien"),
 ("Fais-moi une petite application pour suivre mes dépenses.", "Qui va s'en servir : toi seul, ou d'autres personnes ? | Qui s'en servira\nTu l'ouvriras sur quoi : téléphone, ordinateur ? | Appareil utilisé\nComment suis-tu tes dépenses aujourd'hui ? | Ma méthode actuelle\nQuelle dépense veux-tu surveiller en premier ? | Dépense à surveiller d'abord"),
 ("Écris un discours pour le mariage de ma sœur, drôle mais pas lourd, 3 minutes.", "Quel souvenir avec elle fait toujours rire la famille ? | Souvenir qui fait rire la famille\nQui épouse-t-elle, et qu'en penses-tu vraiment ? | La personne qu'elle épouse\nDe quoi ne faut-il surtout pas parler ? | Sujets à éviter\nQui sera dans la salle ? | Dans la salle"),
 ("Trouve un nom pour mon groupe de musique.", "Vous jouez quoi, et pour quel public ? | Notre style et notre public\nD'où vient le groupe, y a-t-il une histoire ? | Histoire du groupe\nQuels noms avez-vous déjà rejetés ? | Noms déjà rejetés\nQuel groupe existant a un nom que tu aimes ? | Un nom que j'aime")],
"en": [
 ("I need a poster for the garage sale on June 14, retro but readable from far away, no photos.", "Where is the sale, and at what time? | Place and time of the sale\nWill the poster be printed or shared online? | Use of the poster\nWho usually comes: families, collectors? | The visitors\nWhich contact should appear? | Contact to show"),
 ("My dog barks all night. What can I do?", "Since when, and what changed at that time? | When the barking started\nWhere does it sleep, and with whom? | Where it sleeps\nWhat have you already tried? | What I already tried\nHow old and how big is it? | Age and size of the dog"),
 ("Make me a small app to track my expenses.", "Who will use it: only you, or other people? | Who will use it\nWhat will you open it on: phone, computer? | Device used\nHow do you track your expenses today? | My current method\nWhich expense do you want to watch first? | Expense to watch first"),
 ("Write a funny but not heavy speech for my sister's wedding, 3 minutes.", "Which memory of her always makes the family laugh? | A memory that makes everyone laugh\nWho is she marrying, and what do you really think of them? | The person she is marrying\nWhat must not be mentioned at all? | Topics to avoid\nWho will be in the room? | In the room")]}
DEM = {"fr": "Demande : ", "en": "Request: "}
FORME = {"fr": r'''root ::= l "\n" l "\n" l "\n" l
l ::= [A-ZÀÉÊÇŒ] [^\n?|]{6,110} " ? | " [A-ZÀÉÊÇŒ] [^\n?|.:]{2,48}''', "en": r'''root ::= l "\n" l "\n" l "\n" l
l ::= [A-Z] [^\n?|]{6,110} "? | " [A-Z] [^\n?|.:]{2,48}'''}
CREUX = re.compile(r"\b(?:niveau de (?:competence|difficulte)|style (?:visuel|graphique)|difficulty|visual style|competences? techniques?|langage de programmation|ton niveau(?! (?:d'(?:anglais|allemand|espagnol|italien)|(?:de|en) (?:maths?|francais|anglais|allemand|espagnol|italien|chinois))\b)|que tu preferes|tes? (?:\w+ )?prefere\w*|ton style|quelle? technique|skill level|programming language|your favou?rite|do you prefer|which technique)\b")
VIDES = set("quel quelle quels quelles est sont que qui quoi pour dans avec comment combien quand depuis cette votre notre leur leurs elle elles exactement exact exacte precis precise deja faut veux what which when where who how much many does will have your this that with".split())
# ---------- le filtre (27/12) ----------
# Une bonne question demande un fait que seule la personne connait. Une question creuse demande une idee (objectif, public, emotion) : on ne sait pas quoi repondre, et la reponse ne change rien.
_IDEE = set("""objectif but finalite public audience cible emotion sentiment impression ressenti ambiance atmosphere esthetique style tonalite aspiration ton structure vision attente preference priorite critere aspect enjeu defi preoccupation inquietude besoin benefice avantage approche strategie methode contexte intention caracteristique fonctionnalite contrainte exigence specification configuration architecture impact effet rendu gout motivation moyen nature essence esprit identite concept philosophie perimetre portee personnalite niveau degre solution etape resultat decideur commanditaire competence mission univers trait importance urgence bienfait qualite angle axe orientation positionnement morale perspective complexite difficulte simplicite opportunite consequence utilisation reussite point specificite particularite
purpose goal objective aim target tone emotion feeling mood vibe feel look atmosphere aesthetic expectation priority criteria criterion challenge concern need benefit approach strategy method context characteristic feature functionality constraint requirement specification outcome scope takeaway significance focus direction identity personality level degree solution step result stakeholder decision-maker decisionmaker skill mindset angle legacy philosophy importance motivation urgency quality complexity difficulty simplicity narrative storyline moral conflict opportunity implication perspective positioning persona belief objection success specific specificity particularity peculiarity""".split())
_ENVIE = set("couleur palette theme format police decor musique element experience detail message sujet aspect image contenu forme mot colour color font decor music experience detail topic subject element content shape value valeur histoire story energie energy idee idea information reaction role".split())      # creux seulement si l'on demande ce qu'on « veut » : « quelle couleur veux-tu ? », pas « de quelle couleur est ton mur ? »
# ces mots-la ont aussi un sens bien concret : « le niveau de tes eleves », « a quelle etape ca plante », « l'angle du toit ». Creux seulement si l'on demande ce qu'on souhaite, ou ce que doit etre le travail rendu.
_DOUBLE = set("niveau level resultat result angle structure methode method etape step competence skill effet effect solution".split())
_VAGUEUR = set("""ton tes ses les des une aux mon mes nos par sur est sont que qui avec pour dans quel quelle quels quelles ete cela faut avez as-tu es-tu the and for with her his its are was were does did you your any some what which kind type sort genre forme plus most main exactly exact exacte exactement vraiment really particulier particuliere particular specific specifique important importante importants importantes essentiel essentielle necessaire necessaires requis requise requises needed required essential necessary possible cle cles key next suivante premiere first want veux need comfort performance expertise detail formality energy service
projet project message texte text site website page scene modele model design image affiche poster logo application article video histoire story lettre letter mail email discours speech presentation document rapport report contenu content travail work chanson song poeme poem scenario script plan programme program""".split())
_SOUHAIT = re.compile(r"\b(?:attend\w*|esper\w*|recherch\w*|vise\w*|voulue?s?|souhait\w*|envisage\w*|doi(?:t|vent)|serai(?:t|ent)|satisf\w*|expect\w*|hop(?:e|ing)|target\w*|aim\w*|look\w*|should|would|ideale?s?|envision\w*)\b")
_CV = re.compile(r"\b(?:cv|resume|lettre de motiv\w*|cover letter|candidature|embauche|emploi|job|poste|linkedin|entretien|interview)\b")
def _concret(n, t, d):
    """« Quel est le resultat de la prise de sang ? » nomme une vraie chose ; « Quel est le resultat attendu ? » et « Quelles sont les etapes du projet ? », non."""
    if _SOUHAIT.search(n) or re.search(_VEUT, n) or re.search(r"\b(?:niveau|degre) (?:de |d')(?!t(?:on|a|es) |l(?:e |a |')|ce(?:tte)? )", n): return False
    if re.search(r"\b(?:comfort|performance|expertise|detail|skill|difficulty|energy) levels?\b", n): return False
    if t in ("competence", "skill") and _CV.search(d): return True
    return any(w not in _VAGUEUR and _seul(w) not in _IDEE | _ENVIE | _VAGUEUR for w in re.findall(r"[a-z]{3,}", n))
_VEUT = r"\b(?:(?:veux|voudrais|souhaites|souhaiterais|desires|preferes|aimerais|imagines|recherches|envisages)-tu|tu (?:veux|voudrais|souhaites|preferes|aimerais|imagines|recherches)|voulez-vous|souhaitez-vous|(?:esperes|attends)-tu|are you (?:hoping|expecting|aiming)|should [a-z]+ play|(?:do|would) you (?:want|like|prefer|envision|imagine|wish)|you (?:want|would like|prefer|are looking for|have in mind)|should (?:it|the|they|we)|doit-(?:il|elle|on)|doivent-|faire passer|reflect|refleter)\b"
_GRAS = r"(?:principa(?:le?s?|ux)|cles?|central(?:e|es)?|ideale?s?|ideaux|voulue?s?|souhaitee?s?|desiree?s?|attendue?s?|prefere(?:e|s|es)?|vise(?:e|es)?|general(?:e|es)?|globale?s?|primary|main|key|core|overall|central|ideal|intended|desired|preferred|favou?rite|ultimate|finale?)"
_CONCRET = set("raison activite plat produit matiere ingredient langue entree piece route rue porte personnage client ville couleur date heure salle adresse examen note facture score road entrance ingredient dish product language character customer room door street material reason exam grade date invoice recipient reader destinataire lecteur mot moteur carte defaut flaw defect".split())
_MESURE = set("prix date jour heure taille longueur largeur hauteur surface quantite nombre salaire montant ville pays quartier marque modele poste place chambre metier travail duree price day langue salle language time size length duration width height amount number salary city country area brand job room seat space".split())      # ce qu'on peut « vouloir » sans que la question soit creuse
_LIVRE = re.compile(r"^(?:souhaites|veux|voudrais|preferes|aimerais)-tu (?:plutot )?(?:une?|des|le|la|les|que) ?(?:correction|version|ton|style|format|texte|reponse|liste|explication|resume|melange|approche|exemples?|tableau|plan|mise en page|design|rendu|ambiance|contenu|langage)|^(?:do you want|would you like|do you prefer) (?:it |a |an |the |some )*(?:[a-z]+ )?(?:mix|version|list|table|summary|style|tone|format|design|focus|explanation|examples?|text|approach|layout|content|answer)\b|\bhow (?:formal|detailed|serious|funny|creative|technical|deep|complex|professional|casual)\b|\bhow [a-z]+ should (?:the|your) (?:tone|message|text|style|letter|email|speech)\b|\bmotiv(?:ates?|e|ent)\b|\b(?:inspires?|drives?) you\b|\bqui t'inspire\b")      # la forme du travail rendu : a l'IA de choisir
_AGIR = re.compile(r"\b(?:sport\w*|entrain\w*|muscu\w*|courir|(?<!liste de )(?<!de la )course(?! (?:en taxi|de taxi))|marathon|regime|maigrir|poids|abdos|natation|yoga|appren\w*|revis\w*|controle|examen?|bac|brevet|concours|lecons?|cours de|guitare|piano|epargn\w*|econom\w*|workouts?|training|(?:to|i|we|and) train(?= (?:for|my|hard|harder|a|every|\d|twice|more|better|like|at|with)\b| ?(?:[.,;!?]|$))|running|(?:to|i|we|can|and) run(?! (?:it|on|npm|the|my|an?) (?!marathon|half|race|\d))|gym|diet|lose weight|learn\w*|stud(?:y|ying)|revise|exams?|tests?|lessons?|guitar|saving|save (?:up|money)|practice)\b")
_CHOIX = re.compile(r"\b(?:hesit\w*|choisir|choix|dois-je|est-ce que je|mieux|plutot|comparer?|ou bien|choose|choice|should i|better|torn between|compare|which one)\b")
_OUVRE = re.compile(r"(?:^|[,:] |\b(?:et|and) )(?:(?:a|de|pour|dans|avec|sur|en|selon|for|in|on|with|at|to|from|by) )?(?P<o>quel(?:le)?s? (?:est|sont|serait|seraient|sera|etait)\b|quel(?:le)?s?\b|c'est quoi\b|qui (?:est|sont)\b|(?:as|aurais|cherches|vises)-tu\b|tu as\b|avez-vous\b|y a-t-il\b|existe-t-il\b|(?:what|who)(?:'s| is| are| was| were| would be| will be)\b|what\b|which\b|do you have\b|have you got\b|is there\b|are there\b|any\b) (?P<n>[^?,:]+)")
_DET = r"(?:deja |eu |already |(?:le|la|les|un|une|des|du|de|ton|ta|tes|votre|vos|son|sa|ses|leurs?|ce|cette|the|your|its|his|her|their|an?|any|some|this|these)\b ?|[ld]')"
_STOP = re.compile(r"\b(?:for|of|that|to|you|do|does|did|is|are|was|should|will|would|can|in|on|about|when|if|with|at|have|has|the|your|we|they|it|he|she|behind|from|and|or|need|nearby|here|there|now|yet)\b")
def _seul(m): return m[:-3]+"y" if m.endswith("ies") and len(m) > 5 else m[:-1] if m.endswith(("s", "x")) and m[:-1] in _IDEE | _ENVIE | _CONCRET else m
def _tete(q, en):
    """[(le nom sur lequel porte la question, tout son groupe)] : « Quel est ton principal objectif de l'annee ? » -> objectif. Le nom vient en premier en francais, en dernier en anglais."""
    L = []
    for m in _OUVRE.finditer(q):
        g = re.sub(r"^"+_DET+r"+", "", m["n"]); g = re.sub(r"^(?:(?:type|genre|sorte|forme|kind|sort|types|kinds) (?:de |d'|of ))"+_DET+r"?", "", g)
        if en: a = _STOP.split(g, maxsplit=1)[0].split(); L.append((_seul(a[-1]) if a else "", " ".join(a)))
        else: a = re.sub(r"^(?:"+_GRAS+r"|plus (?:grande?s?|grosse?s?|importante?s?)|premiere?s?|vraie?s?|exacte?s?|grande?s?|specifiques?|trois|deux) ", "", g).split(); L.append((_seul(re.sub(r"^[ld]'", "", a[0])) if a else "", " ".join(g.split()[:3])))
    return L
_FLOU = re.compile(r"\bquel ton\b|\b(?:registre de langue|etat d'esprit|state of mind|frame of mind)\b|\b(?:tes|vos|your) (?:valeurs|values)\b|\bquel est le ton\b|\ble ton (?:recherche|voulu|souhaite|general|attendu)|\bressent\w*|\beprouv\w*|\bevoqu\w*|\btransmett\w*|\bvehicul\w*|\bincarn\w*|\bdegag\w*|\bevokes?\b|\bconveys?\b|\bfeel (?:when|about|after (?:reading|seeing|watching))\b|\b(?:should|want)\b.{0,30}\bfeel\b(?! like)|\bemotional\w*|\bniveau (?:de |d')(?:detail|difficulte|confort|competence|tolerance|formalite|langage|qualite|precision|complexite|exigence)|\blevel of (?!sugar|water|noise|oil|pain|charge)|\bpartie prenante|\bsymboli[sz]\w*|\bmeans? to you\b|\brepresente\w* pour toi\b|\bsuccess (?:look|mean)|\bbrand (?:voice|identity|values?|image|personality|message)\b|\btarget (?!wall|weight|heart|pace|time|price|temperature|date)|\bvaleurs (?:importantes?|de|du|que|a|fortes?|veux|souhaites)\b")      # demander une emotion ou un degre
_VAGUE = re.compile(r"\b(?:comment (?:decrirais|definirais|qualifierais|decririez|definiriez)-(?:tu|vous)|how would you (?:describe|define|characteri[sz]e))\b(?!.*\b(?:bruit|douleur|odeur|noise|sound|pain|smell)\b)|\bdoi(?:t|vent) (?:accomplir|provoquer|susciter|inspirer)\b|\b(?:want|should)\b.{0,30}\b(?:take away|achieve|inspire)\b|\b(?:hop(?:e|ing)|want|trying|wish) to (?:achieve|accomplish|gain|convey)\b|(?:^|\bet )(?:que (?:esperes|veux|souhaites|cherches)-tu|qu'(?:esperes|est-ce que tu (?:esperes|veux|souhaites|cherches))(?:-tu)?)(?: a)? (?:accomplir|atteindre|obtenir)(?:$| (?:avec|grace a|par|en|a travers) )|\b(?:learning|career|life) (?:goals?|objectives?)\b|\bobjectifs? (?:d'apprentissage|de carriere|de vie)\b|\b(?:peux|pourrais|veux)-tu (?:me |nous )?(?:precis|donner (?:plus|des|un)|detaill|clarifi|en dire plus|expliqu)|^(?:can|could|would) you (?:please )?(?:provide|clarif|specif|elaborat|give (?:me |us )?(?:more|some)|tell me more|share|explain)|\b(?:plus de|more) (?:details?|precisions?|informations?|context)\b|\bque (?:veux|recherches|cherches|souhaites|attends)-tu(?: exactement| vraiment)?$|\bwhat (?:exactly )?(?:do you want|are you looking for)(?: exactly)?$|\bdeja (?:pense|envisage|considere|reflechi)\b|\b(?:deja vu|ever seen|already seen|you seen|entendu parler d\w*) (?:de |des |d'|any |some |other |autres |similar )*(?:exemples?|modeles?|idees?|options?|autres?|examples?|alternatives?|choses?|things|ones|references?)\b|\b(?:have you|did you|you) (?:already |ever )?(?:considered?|thought (?:of|about)|think (?:of|about))\b|\bautre chose\b|\banything else\b|\bqu'est-ce qui (?:te |vous |le |la |les )?(?:rend|distingue|differencie)\b.{0,40}(?:\bunique|\bdifferent|\bspecial|\bspeciale|\bautres|\bconcurren\w*)|\bwhat (?:makes|sets)\b.{0,40}\b(?:unique|special|different|apart|stand out)\b")
_TACHE = re.compile(r"\b(?:dois|puis|peux|devrais|pourrais)-je\b|\b(?:should|can|could|may|do|must) i\b|\bque je\b|\b(?:want|like) me to\b|\bcomment (?:veux|voudrais|souhaites|aimerais|imagines|vois|envisages)-tu (?:que|la|le|les|l'|ton|ta|cette?|ce)\b|\bhow (?:do|would|should) (?:you|it|this) (?:want|like|envision|imagine|picture|look|feel|see)(?: (?:it|this|the|your)\b.*|$)|\b(?:pour quand|quand) (?:as-tu besoin|veux-tu|te faut-il|en as-tu besoin)(?: (?:de |d'|du )?(?:ce|cette|le|la|l')? ?(?:texte|mail|e-mail|message|lettre|mot|site|logo|image|affiche|resume|rapport|script|code|page|plan|reponse|discours|traduction))?$|\bwhen do you (?:need|want) (?:it|this|(?:the|this|your) (?:text|email|message|letter|site|website|logo|image|poster|summary|report|script|code|page|plan|answer|speech|translation))(?: by| done| finished)?$|^(?:what is|what's|quelle est) (?:the |your |ta |la )?(?:deadline|date limite|echeance)$")      # c'est a l'IA de decider ou de faire, et elle repond tout de suite
_SONNOM = re.compile(r"\b(?:quel(?:le)?s? (?:est|sont) (?:le|les|ton|tes|son|ses|leurs?|votre|vos) (?:nom|prenom)s?\b|quel (?:pre)?nom (?:a|porte)\b|comment (?:s'appelle\w*|se nomme\w*|t'appelles|vous appelez)|(?:what|which)(?:'s| is| are| was| were)? (?:the |your |his |her |its |their |our )?(?:[\w']+ ){0,2}names?\b(?! (?:look|do|have|did|are|were))|(?:called|named)$)")
_UTILE = re.compile(r"\b(?:jeux?|games?|medicaments?|medicines?|medications?|drugs?|pills?|traitement|logiciels?|software|programme?|colonnes?|columns?|tables?|feuilles?|sheets?|fichiers?|files?|champs?|fields?|variables?|fonctions?|functions?|livres?|books?|films?|movies?|series?|shows?|chansons?|songs?|morceaux?|auteurs?|authors?|entreprise|societe|company|employe(?:u)?r|magasin|shop|store|cafe|restaurant|hotel|ecole|school|plantes?|plants?|maladie|disease|produits?|products?|recettes?|recipes?|plugins?|mods?|serveur|server|hebergeur|banque|bank|assurance|airline|compagnie)\b")      # sans ce nom-la, l'IA repond a cote : le jeu, le medicament, la colonne du tableau
_NOMECRIT = re.compile(r"\b(?:avec|graver|broder|imprimer|peindre|ecrire|ecris|tatouer) (?:dessus )?(?:le |les |son |leurs? |mon |ton )(?:pre)?noms? (?:de |du |des |d'|dessus\b)|\b(?:with|engrave|embroider|print|paint|carve|write|tattoo) (?:(?:my|his|her|our|their) (?:[a-z]+'?s?'? ){0,2}names?|the names? of)\b")
_AFFICHE = re.compile(r"\b(?:site|page|logo|affiche|flyer|poster|menu|carte|invitation|faire-part|enseigne|annonce|bio|posts?|video|discours|toast|speech|eulogy|obituary|eloge|necrologie|exposes?|presentation|cv|poeme|poem|chanson|song|rap|couplets?|paroles|lyrics|verse|histoire|story|conte|lettre|letter|mail|e-?mail|message|sms|mot|note|appli\w*|app|website|sign|card|banner|brochure|diplome|certificate|ad|roman|novel)\b")
_BAPTISE = re.compile(r"\b(?:trouv\w*|cherche\w*|idees?|find|need|give me|propose\w*|suggest\w*)\b.{0,25}\b(?:noms?|names?|titres?|titles?|prenoms?|pseudos?|slogans?)\b|\bcomment (?:appeler|nommer)\b|\bs'appelle\w*|\b(?:nomme|appele)e?s?\b|\b(?:called|named)\b|\bname (?:it|my|our|the)\b|\bmy name is\b")
_ANNONCE = re.compile(r"\b(?:retard\w*|absen\w*|annul\w*|report\w*|ferm(?:e|es|er|eture)|late|delay\w*|cancel\w*|closed|closing|postpon\w*|absent)\b"); _ECRIT = re.compile(r"\b(?:ecri\w*|redig\w*|repond\w*|mail|message|lettre|mot|discours|carte|previens|annonce\w*|write|draft|reply|email|letter|note|speech|card|tell|announce\w*)\b")
_MOTQ = {"fr": re.compile(r"\b(?:(?:la|le|les|du|des|au|aux)?quel(?:le)?s?|qui|que|quoi|ou|quand|combien|comment|pourquoi|est-ce)\b|\bqu'|-(?:t-)?(?:tu|il|elle|on|ils|elles|vous|ce)\b|^(?:et )?(?:tu|vous|ca|c'est|ils?|elles?|on|ton|ta|tes)\b|^(?:(?:le|la|les|son|sa|ses) |l')[a-z-]+ (?:est|sont|a|ont|fait|font|va|vont|marche|plante|coupe|contient|sera|seront|s[e'] ?[a-z]+|n[e'] ?[a-z]+)\b"),
         "en": re.compile(r"\b(?:what|which|who|whom|whose|where|when|why|how|is|are|was|were|do|does|did|have|has|had|can|could|will|would|any)\b")}
_COUPE = re.compile(r"(?<![\w-])(?:de|du|des|d'|le|la|les|un|une|et|ou|a|au|aux|pour|dans|sur|que|ton|ta|tes|the|an|and|or|your|my|qu')\s*\?$"); _MOYEN = 14
# ---------- ce que les vraies reponses de l'IA ont laisse passer (27/12) ----------
_AMOI = r"(?:outils?|materiels?|budget|temps|espace|places?|dates?|jours?|creneaux?|horaires?|heures?|pieces?|chambres?|tailles?|photos?|images?|ingredients?|appareils?|machines?|sources?|donnees|langues?|voitures?|tools?|equipment|space|time|rooms?|slots?|days?|hours?|sizes?|devices?|machines?|ingredients?|data|languages?|seats?|cars?|money|staff|people|personnes?|gens)"
_OFFRE = re.compile(r"^(?:quel(?:le)?s?|what|which) (?:(?!(?:[a-z'-]+ ){0,3}"+_AMOI+r"\b)[a-z' -]{3,60}? (?:est|sont|is|are) (?:disponibles?|available)|(?!(?:dates?|jours?|creneaux?|horaires?|heures?|days?|times?|slots?)\b)[a-z' -]{3,60}? (?:est|sont|is|are|serai(?:t|ent)|would be) (?:[a-z]+ment )?(?:possibles?|adapte(?:e|es|s)?|recommande(?:e|es|s)?|conseille(?:e|es|s)?|appropriee?s?|possible|suitable|recommended|best|appropriate))\b(?!.*\b(?:chez (?:toi|vous)|(?:sur|dans|pres de) (?:ton|ta|tes|votre|vos)|(?:on|in|at|near|behind) your|near you|a la maison|at home)\b)|^(?:what|which) are the best (?!(?:times?|days?|ways?) )(?!.*\byou)[a-z' -]+$|^quel(?:le)?s sont les meilleure?s (?!(?:moments?|jours?|heures?|creneaux) )(?!.*\b(?:tu|ton|ta|tes)\b)[a-z' -]+$")      # « quels fromages sans lactose sont disponibles ? » : c'est ce que la personne demande a l'IA
_FAITACOPIER = r"(?:textes?|mots?|noms?|prenoms?|contacts?|adresses?|dates?|heures?|horaires?|prix|numeros?|logos?|titres?|photos?|canal|moyen|pieces?|chambres?|salles?|murs?|sols?|surfaces?|zones?|parties?|villes?|pays|quartiers?|jours?|semaines?|mois|moments?|creneaux?|tailles?|quantites?|budget|langues?|rooms?|walls?|surfaces?|areas?|parts?|days?|weeks?|months?|sizes?|amount|city|country|language|text|words?|names?|address|times?|prices?|number|title|channel)"
_VERBE = r"(?:prevoir|utiliser|choisir|mettre|proposer|preparer|acheter|servir|organiser|ajouter|inclure|privilegier|faire|suivre|offrir|visiter|manger|cuisiner|employer|prendre|creer|planter|aborder|traiter|to (?:plan|use|choose|pick|include|add|serve|buy|cook|visit|offer|suggest|cover|make|do|try|prepare|follow))"      # sans « eviter » : les sujets ou les aliments a eviter, la personne seule les connait
_AFAIRE = re.compile(r"(?:^|\b(?:et|and) )(?:quel(?:le)?s?|what|which) (?!(?:[a-z'-]+ )?"+_FAITACOPIER+r"\b)(?:(?!(?:faut|peux|dois|veux|tu|on|il|elle|ils|elles|vous|est|sont|as|a|ont|do|does|did|can|have|has|are|is|will|should|you)\b)[a-z']+ ){1,4}"+_VERBE+r"\b")      # « quelles activites prevoir ? » : un verbe a l'infinitif demande un conseil, pas un fait
_DEBASE = re.compile(r"^(?!.*(?:\b(?:as-tu|tu as|avez-vous|you (?:already )?(?:have|got))\b)).*(?:\b(?:ingredients?|elements?|etapes?|regles?|notions?|points?) (?:de base|essentiels?|necessaires?)\b|\b(?:basic|essential|necessary|main) (?:ingredients|elements|steps|rules|notions)\b|\b(?:erreurs?|pieges?) (?:a )?eviter\b|\b(?:mistakes|pitfalls) (?:to |should i |should you )?avoid\b)")
_MONDE = re.compile(r"\b(?:jeux?|games?|trailers?|bande-annonce|zombies?|boss|joueurs?|players?|lobby|respawn|spawn|histoire|story|conte|tale|roman|novel|films?|movies?|scene|animations?|dessin\w*|draw\w*|illustration|dnd|jdr|one[- ]shot|dungeons?|donjons?|roblox|unity|unreal|minecraft)\b"); _BATTRE = re.compile(r"\b(?:battre|gagner|finir|passer|coince\w*|beat|win|stuck|get past|finish)\b"); _OEUVRE = r"(?:jeux?|games?|trailers?|videos?|films?|movies?|histoires?|story|stories|contes?|romans?|novels?|scenes?|animations?|sites?|websites?|pages?|logos?|images?)"
_QUELTYPE = re.compile(r"\b(?:quels? (?:type|genre)s?|quelles? sortes?|what (?:kind|type|sort)s?) (?:de |d'|of )(?:l'|la |le |the )?(?!"+_OEUVRE+r"\b)(?P<x>[a-z]{3,})\b.{0,20}?(?:\b(?:est-ce|s'agit-il|c'est|sont-ce|(?:is|are) (?:it|this|that|these|those|they|the \w+)))$")
_REGLAGE = re.compile(r"^(?!.*\b(?:actuel\w*|current\w*|deja|already|now|alimentation|supply|pc|ordi\w*|computer|carte|card|console|batter\w*|processeur|[cg]pu|voiture|car|engine|health (?:problems?|issues?|conditions?|insurance))\b).*\b(?:strength|force|power|puissance|damage|degats|health|hp|points de vie|cooldown|(?:maximum |max |total )?number of (?:turns|lives|rounds|points|waves|levels|shots)|nombre (?:maximum |max |total )?(?:de |d')(?:tours|vies|manches|points|vagues|niveaux|tirs))\b")
_FABRIQUE = re.compile(r"\b(?:ajoute\w*|add|fais|make|fix|corrige\w*|repare\w*|cree\w*|create|build|code|script|bot|mods?|modd?\w*|lobby|respawn|spawn|joueurs|players|my game|mon jeu|update|mise a jour)\b"); _AMONTRER = re.compile(r"\b(?:site|page|logo|affiche|flyer|poster|invitation|enseigne|annonce|bio|trailer|bande-annonce|video|banner|banniere|description|website|sign|ad|miniature|thumbnail|cover|couverture|(?:un|le|a|the|mon|my|insta\w*) post|tweet|readme|steam|title screen|ecran titre)\b")
_DUJEU = re.compile(r"\b(?:jeu|game|serveur|server|bot|mod)\b")
_ADRESSE = re.compile(r"\b(?:adresse|address)\b(?! (?:mail|e-mail|email|web|ip|url))"); _SONCONTACT = re.compile(r"\b(?:son|sa|ses|leurs?|his|her|their|the (?:client|customer|recipient)'?s?) (?:contact|coordonnees|numero|adresse|email|e-mail|phone(?: number)?|address|contact (?:details|info\w*))\b|^(?:et )?comment (?:le|la|les) (?:joindre|contacter)\b|^(?:and )?how (?:can|do|should) (?:you|i|we) (?:reach|contact) (?:him|her|them)\b"); _VIENDRA = re.compile(r"\b(?:affiche|flyer|poster|invit\w*|site|page|website|annonce|ad|livr\w*|deliver\w*|itineraire|trajet|route|visite|courrier|recommandee?|resili\w*|formelle?|formal|demenag\w*|moving|rendez-vous|rdv|venir|come|party|fete|soiree|directions|sign|post)\b")
_ACQUI = re.compile(r"\b(?:ecri\w*|redig\w*|repond\w*|envoi\w*|mail|e-?mail|message|sms|lettre|mot|write|reply|send|text|letter|note)\b")
_MSGERR = re.compile(r"\b(?:message d'erreur|error message|(?:quelle|which|what) (?:est l')?(?:erreur|error))\b")
_SOUCI = re.compile(_PLANTE.pattern+r"|\b(?:message (?:bizarre|etrange|d'alerte|rouge)|(?:weird|strange|red|warning) message|(?:affiche|met|dit) (?:un|une) (?:message|alerte|code)|alerte?s?|warnings?|(?:can't|cannot|can not|cant|unable to|couldn't) (?:[a-z]+ )?(?:log|sign|connect|install|open|save|send|upload|download|access|pay|print|update|get in)|(?:peux|peut|veut|veulent|peuvent|arrive a) (?:pas|plus) (?:[a-z']+ )?(?:connect\w*|install\w*|ouvrir|enregistr\w*|envoyer|telecharg\w*|acceder|payer|imprimer|lancer|mettre a jour)|stuck|coince\w*|stop(?:s|ped)? (?!by\b)[a-z]+ing)\b")      # « i can't log in », « my printer shows a weird message » : il y a bien un message a recopier
_HORSLIMITE = re.compile(r"^(?:what is|what's|qu'est-ce qui est) (?:off|interdit|forbidden|not allowed)|\b(?:parts?|parties?|areas?|zones?|elements?|things?|choses?)\b.*\b(?:off[- ]limits|interdite?s?|forbidden|not allowed)\b"); _GARDE = re.compile(r"\b(?:touch\w*|interdit\w*|forbid\w*|droit|allowed|rules?|regle\w*|reglement|law|loi|visa|allerg\w*)\b")
_DISCOURS = re.compile(r"\b(?:discours|toast|speech)\b"); _TON = re.compile(r"^(?:sur )?(?:quel ton|what tone)\b.{0,40}\b(?:discours|toast|speech|veux-tu|want)\b"); _TONDIT = re.compile(r"\b(?:drole|marrant\w*|rigol\w*|rire|humour|emouvant\w*|emotion|touchante?|serieu\w*|leger|solennel\w*|sobre|simple|sincere|funny|humou?r|moving|touching|serious|light|heartfelt|solemn|sincere|laugh|formal|formel|ton|tone|cringe|lourd|heavy|boring|triste|sad|chial\w*|pleur\w*|larmes|cry(?:ing)?|tears?|tendre|roast)\b")
_CODER = re.compile(r"\b(?:code|scripts?|fonctions?|functions?|css|html|js|javascript|typescript|python|react|next\w*|vue|php|sql|lua|api|webhook|site|page|menu|plugin|tailwind|wordpress|appli\w*|app|website|button|bouton|formulaire|form|dropdown|navbar|header|footer|carrousel|carousel|slider|"+"|".join(re.escape(m) for m in ("java", "ruby", "rust", "go", "swift", "kotlin", "svelte", "angular", "unity", "unreal", "godot", "roblox", "luau", "arduino", "esp32", "raspberry", "excel", "sheets", "vba", "docker", "yaml", "bash", "shell", "terminal", "regex", "jupyter", "node", "django", "flask", "laravel", "firebase", "supabase", "minecraft", "discord"))+r"|macros?|programmes?|programs?|bots?|mods?|shaders?|requetes?|quer(?:y|ies)|formules?|formulas?|algorithmes?|algorithms?|boucles?|loops?|variables?|bases? de donnees|databases?|config\w*|extensions?|jeux?|games?|bugs?|bugu\w*|compil\w*|deploy\w*|backend|frontend|server|serveur)\b|\bc(?:#|\+\+)")
_SELECTEUR = r"(?:selecteurs?|selectors?|classes? css|css class(?:es)?|class names?|noms? de (?:la )?classe|identifiant html|element id|id de l'element)"
# ---------- ce qu'on remplit soi-meme, ce que l'IA sait deja (examen du 27/12) ----------
_COURRIER = re.compile(r"\b(?:e-?mails?|mails?|courriel|messages?|msg|sms|textos?|lettres?|letters?|courrier|mot (?:pour|a|de|d'|au)|note (?:to|for|pour|a)|thank.you|previens|prevenir|prevenez|repon(?:ds?|dre|se)|reply|remerci\w*|text (?:to|my)|tell (?:my|the|him|her|them))\b"); _POSTULE = re.compile(r"\b(?:cv|resume|motiv\w*|candidatures?|stage|internship|cover letter|postul\w*|appl(?:y|ying|ication)|linkedin)\b"); _AVOIR = re.compile(r"\b(?:site|page|logo|affiche|flyer|poster|invit\w*|faire-part|discours|toast|speech|appli|app|website|chanson|song|poeme|poem|scripts?|bots?|python|javascript|formulaires?|(?:contact|web|sign-?up) form|webhook|api|plugin|programme|program)\b"); _ACCUEIL = re.compile(r"\b(?:bienvenue|welcom\w*|accueill\w*|arrivee (?:de |d')(?:une? |notre |la |le )?(?:collegue|stagiaire|recrue|bebe)|nouve(?:au|l|lle) (?:collegue|employee?|recrue|stagiaire|membre)|new (?:hire|colleague|employee|member|starter|baby)|promotion|promue?|promoted|naissance|(?:annonc\w*|announc\w*|present\w*) .{0,25}\b(?:bebe|baby)|(?:was|is) born)\b")      # presenter quelqu'un : son nom et son poste sont le message
_CANAL = re.compile(r"\b(?:par|via|sur) (?:quel(?:le)?|ou|quoi)\b.{0,25}\b(?:envoi\w*|envoyer|previens|prevenir|contact\w*|ecri\w*|joindre|transmettre|communiqu\w*)|\b(?:envoi\w*|envoyer|previens|prevenir|contacter|ecrire)\b.{0,30}\b(?:par ou|par quoi|comment|sms|e-?mail)\b|^ou l'(?:envoi\w*|ecri\w*)|\bquel(?:le)? (?:est le |est ton )?(?:moyen|canal|mode|voie|appli\w*|messagerie)\b.{0,12}\b(?:de |d')?(?:communication|contact|envoi|messagerie)\b|\bcomment (?:vas-tu|comptes-tu|veux-tu) (?:l'|le |la |les |lui |leur )?(?:envoyer|prevenir|contacter|transmettre)|\b(?:contact|communication|sending) (?:method|channel|means)\b|\b(?:method|means|way|channel) of (?:contact|communication)\b|\b(?:how|where) (?:will|are|do|would) you (?:be )?(?:(?:send|contact|reach)\w*\b|deliver (?:it|this|the (?:message|news|letter|note))\b)|\b(?:what|which) (?:channel|app|platform|medium)\b.{0,30}\b(?:send|sending|contact|use|using)\b")
_NUMERO = re.compile(r"\b(?:numeros?|references?|coordonnees|matricule)\b(?! (?:de |d')?(?:version|page|modele|serie)| (?:exactes? )?(?:de |d'|du |des )(?:la |l'|ces |tes )?(?:pieces?|pneus?|produits?|articles?|modeles?)\b)|\b(?:order|customer|client|account|phone|contract|invoice|tracking|reference|booking|reservation|policy|case|employee|file) (?:number|no|id|reference)\b|\bcontact (?:details|info\w*)\b"); _TITRE = re.compile(r"\b(?:ton|votre|son|sa|ta|leur) (?:titre|poste|fonction|civilite|intitule de poste)\b|\bcivilite\b|\b(?:monsieur ou madame|madame ou monsieur|mr or mrs)\b|\b(?:your|his|her|their|[a-z]+'s) (?:exact |current |official |full )?(?:job title|title|position)\b(?! (?:on|about|in|regarding)\b)")
_METEO = re.compile(r"\b(?:temperatures?|meteo|climat\w*|weather|climate)\b|\bquel temps (?:fait|fera|va)"); _SEJOUR = re.compile(r"\b(?:voyag\w*|valise|bagages?|sejour|vacances|week-?end|randonn\w*|trek|camping|itineraire|packing|pack|luggage|suitcase|trip|travel\w*|holidays?|vacation|hik(?:e|ing)|itinerary)\b")
_LECTEUR = re.compile(r"\b(?:niveau|degre)\b.{0,30}\b(?:lect(?:eur|rice)s?|public|audience|utilisateurs?)\b|\b(?:reader|audience|user)s?'?s? (?:\w+ )?(?:level|knowledge|expertise)\b|\b(?:support|format|medium) de (?:lecture|diffusion|publication|consultation)\b|\breading (?:medium|format|device|support)\b")
_REFERENCE = re.compile(r"\b(?:glossaires?|glossary|lexiques?|listes?|list|checklist|definitions?|tableau|traduction|traduis|translat\w*|vocabulaire|vocabulary)\b"); _PARU = re.compile(r"\b(?:longueur|length|how long|publiee?s?|published|posted|mis en ligne|(?:sera|seront|be)(?:-t-(?:il|elle)|-ils|-elles)? (?:lue?s?|read))\b")
_GARDER = re.compile(r"\b(?:congel\w*|decongel\w*|rechauff\w*|conserv\w*|se gard\w*|perime\w*|freez\w*|defrost\w*|reheat\w*|leftovers?|keeps? in|go bad|expired?)\b"); _TABLE = re.compile(r"\b(?:serez combien|combien (?:de (?:personnes|gens|convives|parts|portions|invites)|serez|etes)|how many (?:people|guests|servings|portions))\b")
_GOUT = re.compile(r"\b(?:veux|voudrais|preferes|aimes|aimerais|cherches|want|prefer|would you like|looking for)\b"); _ENSEIGNER = re.compile(r"\b(?:(?<!au )(?<!en )cours|formations?|ateliers?|lecons?|courses?|class|workshops?|training|lessons?|appli\w*|apps?|jeux?|games?)\b"); _CUISINER = re.compile(r"\b(?:batch|meals|meal (?:plan|prep)\w*|repas|plats|recettes?|recipes?|menus?)\b")
def remplissage(n, d):
    """Une question dont la reponse se remplit a la fin (nom, numero, titre, canal d'envoi) ou que l'IA sait deja (la meteo) : elle ne change rien au resultat."""
    if _COURRIER.search(d) and not _AVOIR.search(d) and not _POSTULE.search(d) and (_CANAL.search(n) or _NUMERO.search(n) and not re.search(r"\b(?:appeler|afficher|call|doivent|should they)\b", n) or _TITRE.search(n) and not _ACCUEIL.search(d) or _SONNOM.search(n) and not _ACCUEIL.search(d) and not _UTILE.search(n) and not _NOMECRIT.search(d) and not re.search(r"\b(?:nom|name)s? (?:et|and) (?!comment|how|quel|what)", n)): return True      # « le prenom et la classe de ton fils » : la classe n'est pas qu'un nom
    return bool(_METEO.search(n) and _SEJOUR.search(d) and not _GOUT.search(n) or _LECTEUR.search(n) and not _ENSEIGNER.search(d) or _PARU.search(n) and _REFERENCE.search(d) and not re.search(r"\b(?:lue?s? par|read by)\b", n) or _TABLE.search(n) and _GARDER.search(d) and not _CUISINER.search(d))
# « explique-moi », « est-ce que je peux », « what does X do » : tout est deja dans la demande. Un cas a soi (mon mur, ma facture), un choix ou un travail a rendre garde ses questions.
_DEBUT = r"(?:^|[.!?;:] |, )(?:(?:et|and|mais|but|alors|dis(?:-moi)?|hey|salut|bonjour|please|stp|svp|ok|so|just|juste|(?:can|could) you|(?:peux|pourrais)-tu|(?:pouvez|pourriez)-vous|tu peux|je veux que tu|i want you to|dis-moi|tell me),? )*"
_EXPLIQ = re.compile(_DEBUT+r"(?:(?:me |m')?(?:expliqu\w*|explain|definis|define)\b(?!.{0,40}\b(?:comment (?:je|on|[a-z]+(?:er|ir|re)\b)|how (?:to|i|we|can)\b))(?! (?:a|aux|to) (?!me\b|moi\b|quoi\b|what\b|(?:une? |des |an? )?(?:enfants?|gamins?|gosses?|debutante?s?|kids?|child\w*|beginners?|\d+|five|six)\b))|c'est quoi\b|qu'est-ce qu(?:e c'est|'un)|(?:quelle est |what is |what's )(?:la |the )?difference|(?:what|how) (?:does|do) (?!i\b|we\b|you\b|it (?:cost|take)\b)|what (?:is|are) (?:an? )?[a-z-]+ ?[?.]?$|comment (?:fonctionne\w*|marche\w*)|a quoi (?:sert|servent)|que (?:veut dire|signifie))")
_PEUTON = re.compile(_DEBUT+r"(?:est-ce qu(?:e je|'on|e l'on) peu[tx]|(?:puis-je|peut-on|can (?:i|we))\b|(?:est-il|est-ce|c'est) possible|is it (?:ok|okay|safe|possible|bad|fine)\b)(?! (?:te |vous )?(?:demander|avoir|get|have|ask|fix|build|install\w*|re?par\w*|refaire|renov\w*|constru\w*|faire une?|make an?)\b)")
_ASOI = re.compile(r"\b(?:mon|ma|mes|notre|nos|my|our|controles?|examens?|exams?|interro|bac|brevet|medic\w*|bugs?|recettes?|recipes?|dois|should|exposes?|oral|eval\w*|presentation|slides?|quoi faire|what to do|chez (?:moi|nous)|(?:pourquoi|why) (?:je|j'[a-z]+|i|i'm|i've)|j'ai (?:mal|des?|une?)|i have an?|(?<!the )(?<!un )tests?)\b|\b(?:ce|cet|cette|this) (?!qu|genre|type|point|cas|mot|terme|sujet|case|way|word|term|mean|is|kind)[a-z]+"); _PREFERER = re.compile(r"\b(?:meilleure?s?|mieux|choisir|acheter|best|better|choose|buy|hesit\w*)\b|\b(?:c'est quoi|quel(?:le)? est|what(?: is|'s| are)) (?:une? |des |an? |some )?(?:bon(?:ne)?s?|good)\b")
_AVISE = re.compile(r"\d ?(?:euros?|eur|francs?|chf|dollars?|bucks|pounds?|balles|k|[€$£])(?!\w)|[$£€] ?\d|\b(?:courir|perdre|maigrir|apprendre|(?:marathon|10 ?k)|lose|learn|enceinte|pregnan\w*|allait\w*|breastfeed\w*|bebes?|bab(?:y|ies)|nourrisson|migraines?|douleurs?|pain|traitement|ibuprofen\w*|paracetamol|doliprane|aspirine?|antibio\w*|tylenol|advil|pills?|pilule|alcool|alcohol|diabet\w*|tension|malade|sick)\b")      # « est-ce que je peux » qui depend de soi : sa sante, ses forces, son budget
_RENDRE = re.compile(r"(?:^|[.!?;:,] |\b(?:et|and|puis|then|you|tu|qui|to) )(?:please |also |aussi )?(?:ecri[st]|redige|fai[st]|cree|prepare|trouve|propose|planifie|organise|corrige|repare|invente|write|make|create|build|draft|find|plan|fix|design|suggest|code|je (?:veux|voudrais) (?!que tu m'explique|savoir|comprendre)|i (?:want|need) (?!you to explain|to know|to understand))\b|\b(?:definis|define) .{0,25}\b(?:budget|plan\w*|strateg\w*|style|logo|objectifs?|goals?|regles|rules|schedule|roadmap|programme|charte|persona\w*)\b")
def explication(demande, forte=False):
    """La demande n'est qu'une explication ou un fait : aucune question ne l'ameliore. forte : la reponse depend du pays ou de la region, on la pose quand meme."""
    d = cle(demande).strip(); p = _PEUTON.search(d); return len(d.split()) <= 60 and not (_ASOI.search(d) or _PREFERER.search(d) or _RENDRE.search(d)) and bool(_EXPLIQ.search(d) or p and not forte and not _AVISE.search(d))
def creuse(q, demande="", lang=None):
    """Pourquoi cette question ne merite pas d'etre posee, ou rien si elle est bonne."""
    k = cle(q).strip(); n = k.rstrip(" ?"); d = cle(demande); en = lang == "en" if lang else not q.endswith(" ?"); W = re.findall(r"[a-z0-9'-]+", n)
    if not k.endswith("?") or re.search(r"[\[\](){}<>_*#;/\"\\]", k) or not _MOTQ["en" if en else "fr"].search(n) or not en and re.search(r"\bquel(?:le)? (?:est|sont) (?:les|des|tes|ses|mes|vos|leurs|ces)\b|\bquel(?:le)?s est\b|\bquel(?:le)? sont\b", n): return "forme"
    if len(W) > _MOYEN or len(W) < 2 or len(q) > 96: return "longueur"
    if _COUPE.search(k) and not q.lower().rstrip(" ?").endswith(("où", "là")): return "coupee"
    x, y = sum(w in _ANG for w in W), sum(w in _FRA for w in W)
    if len(W) > 3 and (y > x+1 if en else x > y+1): return "langue"
    if _TON.search(n) and _DISCOURS.search(d) and not _TONDIT.search(d): return ""              # drole ou emouvant : tout le discours en depend, et la reponse tient en un mot
    if remplissage(n, d): return "on le remplit soi-meme"
    if CREUX.search(k) or re.search(r"\b(?:quel(?:le)?s? langages?|(?:what|which) languages?)\b.*\b(?:principalement|surtout|le plus|mainly|mostly|primarily)$", n) and _CODER.search(d): return "creuse"
    if _OFFRE.search(n) or _AFAIRE.search(n) or _DEBASE.search(n): return "le travail lui-meme"
    if (m := _QUELTYPE.search(n)) and _MONDE.search(d) and m["x"][:-1] in d and not re.search(r"\b(?:mon|ma|mes|my|notre|our) (?:[a-z]+ )?"+m["x"][:-1], d) or _REGLAGE.search(n) and _MONDE.search(d) and not _BATTRE.search(d): return "un detail a inventer"      # dans un jeu ou un film, c'est a l'IA de proposer
    if d and (_MSGERR.search(n) and not _SOUCI.search(d) or re.search(r"\b(?:coller|paste)\b.*\bcode\b", n) and not _CODER.search(d)): return "ni erreur ni code"
    if re.search(r"\bressembl\w*|\blooks? like\b", n) and re.search(r"\b(?:vides?|blank|empty|null|manquante?s?|missing)\b", n): return "absurde"      # « a quoi ressemble une ligne vide ? »
    if _HORSLIMITE.search(n) and d and not _GARDE.search(d) or re.search(r"\b"+_SELECTEUR+r"\b", n): return "inutile"
    if d and _ACQUI.search(d) and not _VIENDRA.search(d) and (_ADRESSE.search(n) or _SONCONTACT.search(n)): return "inutile"      # ecrire a quelqu'un ne demande pas ou il habite
    if _VAGUE.search(n): return "vague"
    if _TACHE.search(n): return "le travail lui-meme"
    if _FLOU.search(n) and not re.search(r"\b(?:douleur|genou|dos|pain|knee|back)\b", n): return "impression"
    if _SONNOM.search(n) and _DUJEU.search(n) and _FABRIQUE.search(d) and not _AMONTRER.search(d): return "nom inutile"      # ajouter un delai dans son propre jeu ne demande pas comment il s'appelle
    if _SONNOM.search(n) and _NOMECRIT.search(d): return ""                                  # "un tatouage avec le prenom de ma fille" : le nom est le travail
    if _SONNOM.search(n): return "" if (_AFFICHE.search(d) or _AMONTRER.search(d) or _ACQUI.search(d) or _UTILE.search(n)) and not _BAPTISE.search(d) and not re.search(r"\b(?:four|frigo|voiture|appareil|ordinateur|car|oven|laptop)\b", n) else "nom inutile"
    if re.search(r"\b(?:(?:la|les|the|root) (?:[a-z]+ )?causes?|l'origine d(?:u|e la|e ce) (?:probleme|bug|bruit|souci|panne|lenteur|fuite))\b", n) and not _ANNONCE.search(d) or re.search(r"^(?:pourquoi|why)\b.{0,40}(?:-t-il|-t-elle|-il|-elle|\b(?:does|is|did|has|won't|isn't|doesn't) (?:it|the|he|she|your))\b|\braisons? d(?:e la|u|e l'|e ce|e cette|e cet|e ces) ?\b", n) and not _ECRIT.search(d): return "sans reponse"      # la personne demande justement pourquoi
    if re.search(r"\b(?:qu'est-ce qui (?:est|compte) (?:le )?plus|(?:what|which)(?: (?:part|parts|thing|things|points?))? matters? (?:the )?most|quelle partie compte le plus|le plus important|most important)\b", n) and not _CHOIX.search(d): return "vague"
    if _LIVRE.search(n): return "la forme du travail"
    choix = ":" in n; veut = re.search(r"\b(?:recherches|preferes|souhaites|desires|aimerais|voudrais|veux|vises)-tu$|\b(?:do|would) you (?:want|like|prefer)$|\bare you (?:looking|going|aiming) for$", n)
    if re.search(r"\bidea(?:le?s?|ux)\b", n): return "idee : ideal"                                          # c'est a l'IA de trouver l'ideal
    for t, g in _tete(n, en):
        if t in _DOUBLE and _concret(n, t, d) or t == "objectif" and (re.search(r"\b(?:reflex|hybride|canon|nikon|(?:appareil|materiel) photo)\b", d) or re.search(r"\bphoto\w*|\bcamera\b", d) and re.search(r"\bobjectifs? (?:photo|utilis\w+|as-tu|as tu|emploie\w*)", n)): continue      # l'objectif de l'appareil ; « mon studio photo » ne suffit pas
        if t in ("objectif", "but", "goal", "objective", "niveau", "level", "target") and _AGIR.search(d) and not re.search(r"\b(?:but|objectif) (?:du|des|de (?:la|l'|ce|cette|ton|ta)\b)|\b(?:goal|objective) of\b", n) or t in ("priorite", "critere", "priority", "criteria") and _CHOIX.search(d): continue
        if t in ("niveau", "level") and re.search(r"\bniveau (?:\d|de (?:batterie|bruit|carburant|liquide|langue|classe|sucre)|d'(?:huile|eau|essence|anglais|allemand|etudes))|\b(?:oil|water|noise|battery|sugar) level", n) or t == "point" and re.search(r"\bpoint (?:de |d')|\bat what point\b", n): continue
        if t in ("effet", "resultat", "result", "etape", "step", "besoin", "need", "solution", "effect", "competence", "skill", "moyen") and re.search(r"\b(?:deja|already)\b|-(?:tu|t-il|t-elle|ils) (?:eu|obtenu|vu|recu|fait|appris|essaye)|\b(?:did|have you|has it)\b|\bmoyens? de transport\b", n): continue      # un fait passe, pas un souhait
        if t in ("methode", "approche", "strategie", "solution", "structure", "style", "moyen", "method", "approach", "strategy", "tone") and re.search(r"\b(?:utilises|emploies|suis)-tu\b|\bdo you (?:already |currently )?use\b", n) or t == "besoin" and re.search(r"\b(?:as-tu|tu as|avez-vous|vous avez) (?:deja )?besoin d", n): continue      # ce que la personne fait deja
        if t in _IDEE or en and g.split(" ")[0] in ("aspect", "aspects", "tone", "style", "mood", "feeling", "emotion", "outcome", "purpose") or veut and not choix and t and t not in _MESURE: return "idee : "+t
        if t in _ENVIE and not choix and re.search(_VEUT, n) and not re.search(r"\b(?:garder|eviter|keep|avoid|leave out)\b", n): return "envie : "+t
        if re.search(r"\b"+_GRAS+r"\b(?!-)", g) and t not in _CONCRET and not (re.search(r"\b(?:son|sa|ses|leurs?|his|her|their)\b", n) and re.search(r"\bprefere|\bfavou?rite\b", n)):      # « son dessin anime prefere » : un fait sur quelqu'un d'autre
            return "idee : "+g
    return ""
_FRA = set("le la les l un une des du de d et est que qui quel quelle quels quelles tu ton ta tes as a au aux il elle on ce cette ça ca où ou quand combien comment dans pour avec sur en y vous pourquoi pas se ne une c'est qu'il est-ce c'est qu'est-ce as-tu veux-tu peux-tu sera sont deja".split())
_ANG = set("the a an is are was what which who where when how do does did you your it its of to in for on with have has will can many much old long be there any their they he she why this and not would should could or be them when".split())
_VPL = {"est": "sont", "a": "ont", "va": "vont", "fait": "font", "vient": "viennent", "part": "partent", "sort": "sortent", "dort": "dorment", "vit": "vivent", "doit": "doivent", "peut": "peuvent", "veut": "veulent", "sait": "savent", "prend": "prennent", "boit": "boivent", "tient": "tiennent", "lit": "lisent", "attend": "attendent", "finit": "finissent"}
_GENS = r"(?:personnes|gens|invités|convives|joueurs|participants|amis|enfants|clients|élèves|collègues|visiteurs|voisins|adultes|chiens|chats|animaux)"
def _pluriel(m):
    """« Combien de personnes mange à table ? » -> « mangent ». Pas « Combien de pages fait le livre ? » : la, le sujet vient apres."""
    from revision import natures
    v = m["v"]; k = cle(v); s = m.string[m.end():]
    if v == "à" or re.match(r"(?: [a-zà-ÿ]+(?:er|ir|oir|re))? (?:l['’]|(?:ton|ta|tes|le|la|les|un|une|son|sa|ses|votre|vos|notre|nos|leur|leurs|ce|cet|cette|chaque) )[a-zà-ÿœ'’ -]+\?$", s): return m[0]      # « combien de personnes compte ta famille » : le sujet est la famille
    if cle(m["n"]) in ("temps", "fois", "mois") or not re.fullmatch(_GENS, m["n"]) and not re.match(r"(?: (?:à|au|aux|dans|sur|en|chez|pour|avec|par|ce|cette|déjà|encore|habituellement|d['’]habitude)\b| ?\?)", s): return m[0]
    if k in _VPL: return m["d"]+_VPL[k]
    if not any(l == "fr" and x == "verb" for l, x, _ in natures(k)) or any(l == "fr" and x in ("prep", "conj", "arti", "pron", "adv") for l, x, _ in natures(k)): return m[0]
    return m["d"]+(v[:-1]+"ont" if re.search(r"[eiu]ra$", k) else v[:-3]+"aient" if k.endswith("ait") else v+"nt" if k.endswith("e") else v)
def redresser(q, en):
    """Les fautes que l'IA fait souvent dans une question courte, quand la correction est sure."""
    q = re.sub(r"\s+", " ", q).strip()
    if en:
        q = re.sub(r"\b([Hh])ow much (?=(?:people|guests|kids|children|friends|players|days|weeks|hours|times|pages|rooms|cats|dogs)\b)", r"\1ow many ", q); q = re.sub(r"\b([Hh]ow many (?:people|guests|kids|children|friends|players|pages|rooms|cats|dogs)) (is|was|has)\b(?! (?:s?he|it|the|your|my|our|their|his|her|this|that)\b)", lambda m: m[1]+" "+{"is": "are", "was": "were", "has": "have"}[m[2]], q)
        return q[:1].upper()+q[1:]
    q = q.replace("’", "'"); q = re.sub(r"^Quand (est|sont) (l[ae]s?) (dates?)\b", lambda m: f"Quelle{'s' if m[3][-1] == 's' else ''} {m[1]} {m[2]} {m[3]}", q); q = re.sub(r"\b([Cc]omment) t'appelle-t-(il|elle)\b", r"\1 s'appelle-t-\2", q); q = re.sub(r"(?i)((?:pr[ée])?nom), et comment (?:l'appelles-tu|tu l'appelles) ?\?$", r"\1 ?", q)
    q = re.sub(r"\b([Qq]u'est)[ -]ce (qu)", r"\1-ce \2", q); q = re.sub(r"\b([Ee]st) ce (qu)", r"\1-ce \2", q); q = re.sub(r"\b([Yy]) a[- ]t[-' ](il|elle|on)\b", r"\1 a-t-\2", q); q = re.sub(r"\b([Aa])[ -]t[ '](il|elle|on|ils|elles)\b", r"\1-t-\2", q)
    q = re.sub(r"(?i)(?<!\btu )\b(as|es|veux|peux|vas|fais|dois|pars|sais|vois|viens|vis|prends|mets|cherches|habites|utilises|travailles|vends|joues|souhaites|voudrais|pourrais|préfères|dors|comptes) tu\b", r"\1-tu", q)
    q = re.sub(r"(?i)\b(quel)(?:le)?(s?) (est|sont) (?=(l['ae]s?|une?|des|t(?:a|on|es)|s(?:a|on|es)|m(?:a|es)|vo(?:s|tre)|leurs?|cette|ce|ces)\b)", _accord, q)
    q = re.sub(r"(?P<d>\b[Cc]ombien (?:de |d')(?P<n>[a-zà-ÿ-]+[sx]|gens)(?: (?:y|en|se|ne))? )(?P<v>[a-zà-ÿ]+)\b(?![-'])", _pluriel, q)
    q = re.sub(r"(?i)^(combien de (?:personnes|gens)) mange(?:nt)?(?:-t-(?:ils?|elles?|on))?(?: (?:à table|en tout))? ?\?$", r"\1 vont manger ?", q)      # « Combien de personnes mange-t-il ? » (vraie IA, 27/12)
    from soin import grammaire
    q = grammaire(q); return q[:1].upper()+q[1:]
def _accord(m):
    """« Quel est la taille » -> « Quelle est la taille » : le petit mot qui suit dit le genre et le nombre ; sinon on garde ce qui est ecrit."""
    d = cle(m[4]); f = "le" if m[0].lower().startswith("quelle") else ""
    if d in ("les", "des", "tes", "ses", "mes", "vos", "leurs", "ces"): return f"{m[1]}les sont " if f else m[0]      # « Quel est les dates » : quel genre ? la question partira
    g = "le" if d in ("la", "une", "ta", "sa", "ma", "cette") else "" if d in ("le", "un", "ce") else f
    return f"{m[1]}{g} est "
_TUT = {"avez": "as", "etes": "es", "pouvez": "peux", "voulez": "veux", "allez": "vas", "faites": "fais", "devez": "dois", "savez": "sais", "prenez": "prends", "venez": "viens", "partez": "pars", "dormez": "dors", "vivez": "vis", "mettez": "mets", "preferez": "préfères", "vendez": "vends", "connaissez": "connais", "disposez": "disposes", "lisez": "lis", "ecrivez": "écris", "dites": "dis", "repondez": "réponds", "perdez": "perds", "attendez": "attends", "suivez": "suis", "conduisez": "conduis", "recevez": "reçois", "buvez": "bois", "offrez": "offres", "ouvrez": "ouvres", "choisissez": "choisis", "finissez": "finis", "courez": "cours", "voyez": "vois", "croyez": "crois", "envoyez": "envoies", "essayez": "essaies", "payez": "paies", "achetez": "achètes", "appelez": "appelles", "jetez": "jettes", "gerez": "gères", "possedez": "possèdes", "esperez": "espères", "emmenez": "emmènes", "amenez": "amènes", "levez": "lèves", "repetez": "répètes", "tenez": "tiens", "sortez": "sors"}
_FEM = set("chambre voiture maison famille ville cuisine boutique marque classe fille mere soeur femme taille surface salle rue piece cave terrasse moto carte facture lettre page region banque liste date machine recette langue societe boite peau tante cousine copine soiree fete vie sante".split()); _MASC = set("budget salon projet site jardin chien chat fils pere frere mari metier travail poste niveau logement balcon garage bureau nom prenom pays quartier fichier texte jeu magasin restaurant resto patron voisin loyer salaire contrat telephone modele velo four frigo mur sol materiel planning depart trajet but compte client public parcours cv numero message mail produit prix stock groupe canton village".split())
def au_singulier(q):
    """« Avez-vous une voiture ? » -> « As-tu une voiture ? » pour quelqu'un qui parle seul. Une moitie de phrase douteuse reste au « vous », et la question partira."""
    from revision import natures
    def v(x):
        k = cle(x); return _TUT.get(k) or (x[:-1]+"s" if k.endswith("ez") and not re.search(r"(?:e[bcdfglmnprstv]|y)ez$", k) and any(l == "fr" and n == "verb" for l, n, _ in natures(k[:-1]+"r")) else "")
    if re.search(r"(?i)\bvous vous\b", q): return q
    r = re.sub(r"\b([a-zà-ÿA-ZÀ-Ý]+)-vous\b", lambda m: ((y[0].upper()+y[1:] if m[1][0].isupper() else y)+"-tu") if (y := v(m[1].lower())) else m[0], q); r = re.sub(r"\b([Vv])ous ([a-zà-ÿ]+(?:ez|tes))\b", lambda m: ("T" if m[1] == "V" else "t")+"u "+y if (y := v(m[2])) else m[0], r)
    r = re.sub(r"\b([Vv])os\b", lambda m: "Tes" if m[1] == "V" else "tes", r)
    return re.sub(r"\b([Vv])otre (?=([^\W\d_]+))", lambda m: m[0] if not (g := "on" if re.match(r"[aeiouyh]", cle(m[2])) or cle(m[2]) in _MASC else "a" if cle(m[2]) in _FEM else "") else ("T" if m[1] == "V" else "t")+g+" ", r)
# ---------- l'exemple gris dans le champ ----------
_CHIFFRE = re.compile(r"\d|\b(?:une?|deux|trois|quatre|cinq|six|dix|dizaine|douzaine|vingt|aucune?s?|plusieurs|beaucoup|seule?|moi|personne|zero|one|two|three|four|five|six|ten|dozen|none|several|alone|just|me|half|demi)\b")
_PARTYPE = {"fr": {"date": "samedi prochain, fin mars", "depuis": "depuis hier, depuis des mois", "heure": "14 h, en soirée", "budget": "50, 200 au maximum", "foule": "2, une dizaine", "duree": "10 minutes, une heure", "essai": "rien encore", "age": "4 ans, 35 ans"}, "en": {"date": "next Saturday, late March", "depuis": "since yesterday, for months", "heure": "2 pm, in the evening", "budget": "50, 200 at most", "foule": "2, about ten", "duree": "10 minutes, one hour", "essai": "nothing yet", "age": "4, 35"}}
def ouinon(q):
    """Les moities de la question auxquelles « oui » repond vraiment."""
    from metier import moities
    if m := re.search(r"(?i), ((?:is|are|do|does|did|can|will|has|have) [^,?]+)\?$", q): return [m[1]]        # « Where you live, is it noisy? »
    net = lambda h: re.sub(r"(?i)(?<=\w )(?:quand|lorsque|comme|when|while|where|how|what|who|que|qui|où|comment) (?=(?:tu|il|elle|on|ils|elles|ça|c'est|vous|you|it|he|she|they|the|your)\b)", "", h) if re.match(r"(?i)(?:is|are|was|were|do|does|did|can|could|will|would|has|have|had|any)\b|(?:est-ce qu|ça |c'est |il |elle |y a-t-il|tu |[a-zà-ÿ']+-(?:t-)?(?:tu|il|elle|ils|elles|on|vous|ce)\b)", h) else h      # « As-tu mal quand tu cours ? » attend bien oui ou non
    return [h for h in moities(q) if not re.search(r"(?i)\b(?:quel(?:le)?s?|qui|que|quoi|où|quand|combien|comment|pourquoi|what|which|who|whom|where|when|why|how)\b|\bqu['’](?!il|elle|on\b)", re.sub(r"(?i)\best-ce qu(?:e|['’])", "", net(h)))]
def exemple(q, x, lang):
    """Des reponses possibles qui vont avec la question : « combien » attend un nombre, « qui » n'attend pas « oui »."""
    from metier import type_fin, moities
    k = cle(q); n = type_fin(moities(q)[0]); W = set(re.findall(r"[a-z]{4,}", k)); L = []
    for a in re.split(r",(?!\d{3}(?!\d))", x):
        a = a.strip(" .…\"«»'"); c = cle(a)
        if not a or re.fullmatch(r"(?:j'ai|je l'ai) (?:perdu|casse|vendu|jete|oublie|rate|achete)", c) or c in [cle(b) for b in L] or c not in ("tu", "vous") and re.search(r"\b(?:toi|tu|ton|ta|tes|vous|votre|you|your|etc|exemples?|example|reponse|answer|autres?|other)\b|[?|]", c) or not ouinon(q) and c in ("oui", "non", "yes", "no") or (m := set(re.findall(r"[a-z]{4,}", c))-VIDES) and m <= W and not re.search(r"\d", c) and ":" not in q and " ou " not in q and " or " not in q: continue
        if len(", ".join(L+[a])) <= 54: L.append(a)
    if n in ("foule", "age", "budget", "somme", "distance", "rythme") or not n and re.search(r"\b(?:combien|how many)\b", k): L = L if any(_CHIFFRE.search(cle(a)) for a in L) else []
    elif n == "date" and not re.search(r"\bquel|\bdate|\b(?:what|which) ", k): n = "" if L or not re.search(r"\bc'est quand\b|\bpars|\bwhen (?:is|are|do you leave)\b", k) else n      # « Quand fait-il ce bruit ? » : au freinage, pas samedi
    elif n in ("date", "heure", "depuis"): L = L if any(re.search(r"\d", a) or any(FAMILLE.get(m) in ("jour", "mois", "moment", "saison") for m in re.findall(r"[a-z-]+", cle(a))) or re.search(r"\b(?:depuis|hier|avant|apres|semaine|mois|ans?|jamais|toujours|bientot|vacances|noel|weekend|week-end|since|ago|yesterday|before|after|weeks?|months?|years?|days?|never|always|soon|any|not yet|pas encore|tout\w*|christmas|holidays?)\b", cle(a)) for a in L) else []
    elif n == "lieu": L = [a for a in L if not re.fullmatch(r"[\d .,€$h]+", a)]
    return ", ".join(L) or _PARTYPE[lang].get(n, "")
def etiquette(p, q, demande=""):
    """L'etiquette devant la reponse, vue par la personne : « ton budget » devient « mon budget ». Vide quand elle ne tient pas debout."""
    p = re.sub(r"[\s.…_]+$", "", p); p = re.sub(r"(?<!\b[Ll]e )(?<!\b[Uu]n )(?<!\b[Dd]u )(?<!\b[Aa]u )\b([Tt]on(?!\s*$|\s+(?:du|de|des|d['’]|à|souhaité|voulu|employé|général|préféré|utilisé|recherché|adopté|et|ou|plutôt)\b)|[Tt]a|[Tt]es)\b", lambda x: ("M" if x[1][0] == "T" else "m")+x[1][1:], p); p = re.sub(r"\b([Yy])our\b", lambda m: "My" if m[1] == "Y" else "my", p); p = re.sub(r"\b([Vv])otre\b", lambda m: "Notre" if m[1] == "V" else "notre", p); p = re.sub(r"\b([Vv])os\b", lambda m: "Nos" if m[1] == "V" else "nos", p)
    p = re.sub(r"(?i)^(?:quel(?:le)?s? (?:(?:est|sont) (?:l['’]|(?:le|la|les) )?)?|which |what (?:is|are) (?:the )?)(?=\w)", "", p)
    if re.search(r"(?i)\b(?:who|what|where|when|how|why|that|it|he|she|they|qui|que|où|quand|comment|dont|il|elle|ils|elles)\b|\bqu['’]", p):      # « Who it is for » : la proposition reste entiere
        while not re.match(r"(?i)(?:who|what|where) (?:i|you)\b", p) and (x := re.sub(r"\s+(?:de|du|des|d'|the|le|la|les|un|une)$", "", p)) != p: p = x
    else:
      while (x := re.sub(r"\s+(?:est|sont|sera|seront|a|ont|de|du|des|d'|en|par|pour|avec|sur|depuis|que|is|are|will be|has been|of|by|for|on|with|the|le|la|les|un|une)$", "", p)) != p: p = x      # une phrase a completer redevient une etiquette
    if re.search(r"(?i)\b(?:tu|te|toi|you)\b|\bt['’]", p): p = a_moi(p, not re.search(r"(?i)\byou\b", p))                    # « Ce que tu as deja essaye » -> « Ce que j'ai deja essaye »
    if re.search(r"\b(?:tu|te|toi|vous|you)\b", re.sub(r"(?i)rendez-vous", "", p)) or re.match(r"(?:oui|non|yes|no|est-ce|is|are|do|does)\b", cle(p)) or set(re.findall(r"\d+", p))-set(re.findall(r"\d+", demande+" "+q)): return ""      # un chiffre que personne n'a dit
    return p[:1].upper()+p[1:]
_OUIADJ = re.compile(r"^(?:l[ea]s? |l'|ton |ta |tes |son |sa )[a-z' -]{3,40}(?:est|sont)-(?:ils?|elles?) [a-z]+$|^(?:is|are) (?:the|your|its|his|her) [a-z' -]{3,40}$"); _CODEDE = re.compile(r"^(?:quel est|c'est quoi|what is|what's) (?:le |the )?(?:(?P<c>code)|"+_SELECTEUR+r")(?: (?:html|css|source|actuel|exact|current))?(?: (?P<x>(?:du|de la|de l'|des|de|for the|of the|for|of) ?[a-z' -]{3,40}))?$"); _AUTRECODE = re.compile(r"\bcode (?:postal|promo|barre|d'acces|d'entree|d'erreur|erreur|wifi|couleur|pin|de (?:la )?(?:porte|route|parrainage|reduction|l'immeuble|l'erreur)|du (?:batiment|pays|client|produit|casier|coffre|cadenas|vol)|d'activation|of conduct)\b")
def accorder(q, p, x, demande, en):
    """La question, l'etiquette et les exemples parlent de la meme chose ; sinon on repare quand la reparation est sure (vraie IA, 27/12)."""
    n = cle(q).rstrip(" ?"); d = cle(demande); s = "?" if en else " ?"
    if (m := _CODEDE.search(n)) and _CODER.search(d) and not _AUTRECODE.search(n):                # « quel est le code de la page ? | HTML, CSS » : on ne le dit pas, on le colle
        w = [y for y in re.findall(r"[a-z]{3,}", m["x"] or "") if y not in ("des", "the", "for")]; su = w and all(re.search(r"\b"+y, d) for y in w)
        if not m["c"] and not su: return q, p, x                                                 # le selecteur d'un bouton dont personne n'a parle : la question partira
        c = (" "+q.rstrip(" ?")[len(q.rstrip(" ?"))-len(m["x"]):] if su else (" in question" if en else " en cause")); return (f"Can you paste the code{c}?", "The code"+c, "") if en else (f"Peux-tu coller le code{c} ?", "Le code"+c, "")
    if _OUIADJ.search(n) and not re.search(r"\b(?:ou|or)\b", n) and x and not re.search(r"\b(?:oui|non|yes|no|pas|not)\b", cle(x)):      # « le canape est-il lavable ? | Type de tissu | coton, velours »
        if re.match(r"(?:type|genre) (?:de |d')[a-z]+|(?:kind|type) of [a-z]+|[a-z]+ type$", cle(p)): return (f"What {p[0].lower()+p[1:]} is it?" if en else f"Quel {p[0].lower()+p[1:]} est-ce ?"), p, x
        if not re.search(r"\d", x) and not {y[:5] for y in re.findall(r"[a-z]{4,}", cle(x))} & {y[:5] for y in re.findall(r"[a-z]{4,}", n)}: return q, p, "yes, no" if en else "oui, non"
    if re.search(r"\b(?:coller|paste)\b", n): return q, p, ""                                   # ce qu'on colle ne s'invente pas
    if not en and re.search(r"\b(?:son|leur) prenom\b", n): return q, p, "Camille, Alex"          # « le revoir » disait un homme, l'IA proposait Sophie : un prenom qui va aux deux
    return q, p, "" if _MSGERR.search(n) else x                                                # un faux message d'erreur ne guide personne
def sauver(q, demande="", lang=None):
    """La question, ou sa bonne moitie quand l'autre est creuse (« Vous vous dites tu ou vous, et sur quel ton ? »), ou rien."""
    from metier import moities, seule
    if not creuse(q, demande, lang): return q
    H = moities(q)
    if len(H) < 2: return ""
    for i, h in enumerate(H):
        x = h[0].upper()+h[1:]+(" ?" if q.endswith(" ?") else "?")
        if (i == 0 or seule(h)) and len(h.split()) > 2 and not creuse(x, demande, lang): return x
    return ""
def trier(brut, demande, lang=None):
    """Garde les questions utiles : ni creuses, ni mal ecrites, ni deux fois la meme."""
    L = []
    for l in brut.split("\n"):
        if "|" not in l: continue
        q, p = (x.strip() for x in l.split("|", 1)); q = redresser(q, lang == "en" if lang else not q.endswith(" ?")); k = set(re.findall(r"[a-z]{4,}", cle(q)))-VIDES
        if not (q := sauver(q, demande, lang)) or any(len(k & set(re.findall(r"[a-z]{4,}", cle(x[0]))) - VIDES) >= max(2, .6*len(k)) for x in L): continue
        L.append((q, etiquette(p, q, demande)))
    return L
def questionner(m, demande, lang="fr", flux=None):
    """Quelques secondes, avec le moteur deja allume. [(question, debut de la phrase)]"""
    return trier(m.dire(SYST[lang], [(DEM[lang]+a, b) for a, b in EX[lang]], DEM[lang]+demande, 190, .2, 7, FORME[lang]), demande, lang)
LIBRE = {"fr": "Autre chose d'important ?", "en": "Anything else that matters?"}                     # la derniere question, toujours la meme : ce a quoi Torchon n'a pas pense
_NONS = r"(?:non|nan|nah|nope|nop|no|nn|rien|nothing|none|aucune?|ras|n/a|c ?'?est (?:tout|bon|ok|parfait|complet)|that ?'?s (?:all|it|everything|fine)|(?:pas|not) (?:vraiment|specialement|particulierement|really|particularly|that i (?:know|can think) of|pour l'instant|for now)|rien (?:d'autre|de (?:plus|special|particulier)|d'important|du tout|a (?:ajouter|signaler|dire|preciser))|nothing (?:else|more|special|important|to add)|tout est dit|i'?m good|all good|j'ai tout dit)"
RIEN = re.compile(r"(?:(?:euh|bah|ben|well|um|je (?:crois|pense) que|i think)[ ,]+)?"+_NONS+r"(?:[ ,.!]+(?:"+_NONS+r"|merci|thanks|thank you|thx|ty|pour l'instant|pour le moment|for now|je (?:crois|pense)|i think))*")      # une suite de « non » et de politesses, et rien d'autre : « non c'est bon merci », « nope thanks »
# une reponse qui n'est QUE une date, une duree ou une somme : elle ne peut pas annoncer une cause, une personne ou un lieu (26/12 : « Cause du retard : du 2 au 9 janvier »)
_JOUR = set("lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday demain hier tomorrow yesterday today tonight aujourd'hui janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre january february march april may june july august september october november december".split())
_AUTOUR = set("du de des le la les l au a avant apres depuis jusqu'au jusqu'a vers entre et en on from to until till by before after since between and the of at around fin debut mi early late mid matin soir midi apres-midi morning evening afternoon night noon prochain prochaine dernier derniere next last this ce cet cette ou or er st nd rd th".split())
_NB = r"(?:\d+(?:[.,' ]\d+)*|une?|deux|trois|quatre|cinq|six|sept|huit|dix|quinze|vingt|an?|one|two|three|four|five|six|seven|eight|ten|twenty)"; _ENV = r"(?:(?:environ|a peu pres|presque|about|around|roughly|max|maximum|au moins|at least|pendant|for) )?"
_DUREE = re.compile(_ENV+_NB+r"(?: (?:a|ou|to|or) "+_NB+r")? ?(?:minutes?|min|heures?|hours?|jours?|days?|nuits?|nights?|semaines?|weeks?|mois|months?|ans?|annees?|years?)"); _SOMME = re.compile(_ENV+r"(?:[$€£] ?"+_NB+r"|"+_NB+r" ?(?:€|[$]|£|francs?|chf|euros?|eur|balles|dollars?|usd|bucks|pounds?))")
_AUTRE = re.compile(r"\b(?:pourquoi|caus\w+|raisons?|why|reasons?|qui|who|whom|where|endroit|lieu|place|location|city|ville|probleme|problem|souci|passe|happen\w*|essaye|tried)\b")
_ATTEND = {"date": re.compile(r"\b(?:quand|quel(?:le)?s? (?:jour|heure|moment|periode|mois|annee|semaine|saison)\w*|a partir|dates?|jours?|heures?|horaires?|moments?|periodes?|depuis|limite|echeance|when|since|days?|time|deadline|hours?|months?|years?|weeks?|until)\b"),
           "duree": re.compile(r"\b(?:quand|combien|temps|duree|dure|depuis|age|delai|when|how (?:long|much|many|old|often)|time|duration|since|age|length)\b"),
           "somme": re.compile(r"\b(?:combien|prix|budget|couts?|coute|montant|argent|tarifs?|somme|payer?|paye|frais|perdre|perdu|how much|prices?|costs?|amount|money|pay|paid|fees?|lose|lost)\b")}
_NOM = {"fr": {"date": "Date", "duree": "Durée", "somme": "Montant"}, "en": {"date": "Date", "duree": "Duration", "somme": "Amount"}}
_PRENOM = "(?:avril|april|may|june|august|juin|aout|janvier|mars)"
def nature(r):
    """« date », « duree », « somme » si la reponse n'est que cela, sinon rien."""
    t = cle(r).strip(" .!"); M = re.findall(r"[a-z][a-z'-]*|\d+(?:[/.:h]\d*)*|[^\s,-]", t)
    if _SOMME.fullmatch(t): return "somme"
    if _DUREE.fullmatch(t): return "duree"
    return "date" if M and all(x in _JOUR or x in _AUTOUR or x[0].isdigit() for x in M) and any(x in _JOUR or re.fullmatch(r"\d{1,2}[/.]\d{1,2}(?:[/.]\d{2,4})?|\d{1,2}h\d*|\d{1,2}:\d\d", x) for x in M) else ""
_DITOUI = re.compile(r"(?:oui|ouais|yes|yep|yeah|bien sur|of course)"); _DITNON = re.compile(r"(?:non|nan|nah|no|nope|pas du tout|not at all)"); _SAITPAS = re.compile(r"(?:(?:euh|bah|ben|heu|honnetement|franchement|desolee?|well|um|honestly|sorry)[ ,]+)?(?:(?:(?:je |j'|j ?)?(?:ne |n'en |en )?(?:sais|sait|sai) |ch(?:ais|e) ?|je (?:ne )?(?:me|m'en) (?:souviens|rappelle) )(?:vraiment |franchement )?(?:pas|plus)|j'en sais (?:vraiment |franchement )?rien|jsp|jspp|chepa|(?:j'ai )?(?:aucune|pas la moindre) idee|(?:je (?:ne )?suis )?pas sure?|idk|(?:i )?(?:really |honestly )?(?:don'?t|do not|can'?t|cannot) (?:really )?(?:know|remember)|(?:i )?dunno|(?:i(?:'?ve| have) )?(?:no|not a) (?:idea|clue)|(?:i'?m )?not sure)(?:[ ,]+(?:trop|encore|vraiment|du tout|exactement|pour l'instant|pour le moment|yet|really|exactly|at all|right now|desolee?|sorry|merci|thanks))*")
_JE = {"as": "ai", "es": "suis", "vas": "vais"}; _A_MOI = {"t'": "m'", "te": "me", "ton": "mon", "ta": "ma", "tes": "mes", "toi": "moi", "votre": "notre", "vos": "nos"}
_I = {"are you": "am I", "you are": "I am", "you're": "I'm", "were you": "was I", "you were": "I was", "your": "my", "yours": "mine", "yourself": "myself"}
_MOI = re.compile(r"(?:with|to|for|from|of|on|at|by|about|near|around|behind|like|t(?:ell|old|ake|akes|ook|each|aught)|g(?:ive|ives|ave|et|ets|ot)|ma(?:ke|kes|de)|lets?|ask(?:s|ed)?|costs?|help(?:s|ed)?|sen[dt]s?|show(?:s|ed)?|pa(?:y|ys|id)|offer(?:s|ed)?|owes?|hurts?|bothers?|answer(?:s|ed)?|call(?:s|ed)?|s(?:ee|aw)|kn(?:ow|ows|ew)|needs?|br(?:ing|ought)|keeps?|kept|wakes?|woke|stops?|left)$")
def _verbe(v):
    """Le verbe de « tu » a la premiere personne : « ranges » -> « range », « partiras » -> « partirai », « prends » reste."""
    v = k = v.lower(); return _JE.get(k) or (v[:-1]+"i" if k.endswith("ras") and len(k) > 3 else v[:-1] if k.endswith("es") else v)
def _sujet(je, c, v):
    c = re.sub(r"\bt(?='|e )", "m", c.lower()); v = _verbe(v); c = c.replace("m'", "me ") if v == "suis" else c
    return je[:-1].replace("je", "j'")+c+v if re.match(r"(?i)[aeiouyhàâéèêîô]", c+v) else je+c+v
def _inverse(m):
    if m[3].lower() in ("as", "es", "peux", "vas", "dois"): c = re.sub(r"(?i)\bt(?='|e )", "m", m[2]); v = {"peux": "puis"}.get(m[3].lower()) or _verbe(m[3]); r = (c.replace("m'", "me ") if v == "suis" else c)+v+"-je"; return (m[1]+" " if m[1] else "")+r      # « ai-je », « me suis-je »
    x = _sujet("est-ce que je ", m[2], m[3]); return ("Q" if m[1][0] == "Q" else "q")+"u'"+x if m[1] else x      # « Ou ranges-tu tes outils ? » -> « Ou est-ce que je range mes outils ? »
def _you(m):
    """« when you run » -> I, « who told you » et « with you now » -> me."""
    a = m.string[:m.start()].split(); b = re.match(r"\s*([a-z']+)", m.string[m.end():], re.I)
    return "me" if not b or a and _MOI.match(a[-1].lower()) or re.match(r"(?:with|to|for|from|of|on|at|in|by|about|up|down|out|off|again|now|today|yet|most|first|the|an?|this|that|and|or)$", b[1].lower()) else "I"
def _nous(m):
    k = m[2].lower(); v = {"êtes": "sommes", "faites": "faisons", "dites": "disons"}.get(k) or (k[:-2].replace("ç", "c")[:-1]+("ç" if k[-3] == "c" else k[-3])+("e" if k[-3] == "g" else "")+"ons" if k.endswith("ez") and len(k) > 3 and k not in ("chez", "assez") else "")
    return m[0] if not v or k == "rendez" and m[3] else v+"-nous" if m[3] else "nous "+(m[1] or "").replace("vous", "nous")+v
def a_moi(q, fr):
    """La question vue par la personne, car le prompt parle en son nom : « As-tu un jardin ? » -> « Ai-je un jardin ? ». Telle quelle si le verbe n'est pas sur."""
    if fr:
        r = re.sub(r"(?i)(?:\b(que) )?(?<![\w-])((?:(?:te|le|la|les|lui|y|en) |[tl]')?)([a-zà-ÿ]+[sx])-tu\b", _inverse, q)
        r = re.sub(r"(?i)\btu ((?:(?:ne|te|le|la|les|lui|leur|y|en) |[ntl]')*)([a-zà-ÿ]+[sx])\b", lambda m: _sujet("je ", m[1], m[2]), r)
        r = re.sub(r"(?i)\b(?:(t')|(te|(?<!\ble )(?<!\bdu )(?<!\bun )(?<!\bquel )ton|ta|tes|toi|votre|vos)(?![\w-]))", lambda m: _A_MOI[m[0].lower()], r)
        if re.search(r"(?i)\bvous\b", r): r = re.sub(r"(?i)()\b([a-zà-ÿ]+(?:ez|tes))(-vous)\b", _nous, r); r = re.sub(r"(?i)\bvous ((?:vous |en |y |le |la |les )?)([a-zà-ÿê]+(?:ez|tes))()\b", _nous, r); r = re.sub(r"(?i)(?<!rendez-)\bvous\b", "nous", r)      # « Avez-vous un jardin ? » -> « Avons-nous un jardin ? »
        if re.search(r"(?i)\btu\b", r): r = q
    else: r = re.sub(r"(?i)\b("+"|".join(sorted(_I, key=len, reverse=True))+r")\b", lambda m: _I[m[1].lower()], re.sub(r"(?i)\bof you\b", "of us", q)); r = re.sub(r"(?i)\b((?:do|did|have|can|could|will|would|should|had|if|that|what|which|than) )you\b", r"\1I", r); r = re.sub(r"(?i)\byou\b", _you, r)
    return r[:1].upper()+r[1:]
_SURES = set("ds pcq psk pck qd tjs tjrs bcp mtn mnt auj cest jai jsuis jvais jveux jpeux ya yaura qqch qqn qlq quil quon sil aujourdhui jusqua daccord koi pkoi ns tte ttes tlm lgtps dps dpuis parceque parske passque aprem ca".split())
_LIE = {"ds", "dps", "dpuis", "psk", "pck", "pcq", "qd", "ns", "mnt"}      # un petit mot de liaison annonce une suite : « wpa2 psk ou wpa3 », « ma ds » ne sont pas « parce que » ni « dans »
def _libre(a, i):
    """Ce mot peut-il etre une abreviation ? Jamais un sigle : « CT refuse hier », « WPA2 PSK », « vitamine A » restent tels quels."""
    w = a[i].strip(" ,;:.!?()"); k = cle(w)
    if w.isupper() and (len(w) > 1 or i and a[i-1][-1] not in ".!?"): return False
    if k not in _LIE: return True
    if i+1 == len(a) or not re.match(r"[^\W\d_]|\d", a[i+1]) or cle(a[i+1]).strip(" ,;.") in ("et", "ou", "and", "or"): return False
    return a[i][-1] not in ",;:.!?)" and not (i and re.fullmatch(r"(?:le|la|les|une?|des|du|au|aux|mon|ma|mes|ton|ta|tes|son|sa|ses|notre|nos|votre|vos|leurs?|cet?|cette|ces|\d+)", cle(a[i-1])))
_TEL = re.compile(r"\b(?:noms?|prenoms?|names?|called|texte exact|exact text|message d'erreur|error|adresse|address|lien|link|appell?\w*|marque|modele|contact|slogan|titre)\b")
@lru_cache(512)
def _net(r, q, p):
    """Les accents et les abreviations d'une reponse tapee vite (« ds le jardin chez ma mere »). Un nom, une adresse, un texte a recopier ne bougent jamais."""
    if len(r.split()) < 2 or len(r) > 400 or _TEL.search(cle(q+" "+p)) or re.search(r"[@/\\_=<>{}\"«`]|\w\.\w", r): return r
    try: from analyse import preparer; x = preparer(r, "fr"); x = re.sub(r"\bpeut être\b(?= |$)(?!=)", "peut-être", x) if re.search(r"\bpeut etre\b", r) else x
    except Exception: return r
    a, b = r.split(), x.split() if x else []; S = lambda i, w: _libre(a, i) and (cle(a[i]) == cle(w) or cle(a[i]).strip(" ,;.!?") in _SURES)      # accents : oui ; abreviations : seulement les sures, car « ac dc » et « Pr. Dupont » n'en sont pas
    from difflib import SequenceMatcher; x = " ".join(m for o, i, j, k, l in SequenceMatcher(None, a, b, False).get_opcodes() for m in (a[i:j] if o != "replace" else [w if S(n, w) else a[n] for n, w in zip(range(i, j), b[k:l])] if j-i == l-k else b[k:l] if j-i == 1 and S(i, "") else a[i:j]))
    return x if x and re.findall(r"\d+", x) == re.findall(r"\d+", r) and len(x) < 2*len(r)+12 else r
_LIGNECODE = re.compile(r"(?:[{}]|\S;)\s*$|^\s*(?:(?:local )?(?:def|class|function|func|fn)\s+\w+\s*[({:]|(?:const|let|var|local|public|private|static)\s[\w<>\[\] ]+[=(;{]|import\s+[\w{*\"'][\w.{}*, ]*(?:\s(?:from|as)\s.+|;|\s*)$|from\s+[\w.]+\s+import\b|return\b.*[;()=\[]|return\s*\w*$|</?[a-z]+|//|#include\b|SELECT\b)|=>|^\s*[\w.\[\]]+\s*[-+*/]?=(?!=)|^\s+\S.*(?:=|\w\(|:\s*$)|^\s*[\w.]+\(.*\)\s*$", re.M); _BOUTCODE = re.compile(r";\s*$|[<>{}]|=(?!=)|\w\([^)]*\)")
_AECRIRE = re.compile(r"\b(?:textes?|mots?|phrases?|paroles|text|words?|wording|lyrics) (?:exacts?|a (?:afficher|ecrire|mettre|copier|imprimer|graver)|to (?:show|write|print|put|copy|engrave))\b|\b(?:exact (?:text|words?|wording)|mot pour mot|word for word)\b|\b(?:texte|text)\b.*\b(?:figurer|apparaitre|afficher|appear)\b")
_ADR = re.compile(r"(?:https?://|www\.)\S+$|\S+@\S+\.[a-z]{2,}$|(?<![\w@])(?:[\w-]+\.)+(?:com|fr|ch|org|net|be|ca|io|dev|app|uk|eu|de|it|es)(?:/\S*)?$", re.I)      # un lien ou une adresse a la fin d'une ligne : y coller une virgule ou un point le casse
def lignes(q, r):
    """Un texte a recopier, un tableau ou des liens, sur plusieurs lignes : les lignes font partie de la reponse."""
    L = [l for l in r.strip().split("\n") if l.strip()]
    return len(L) > 1 and bool(_AECRIRE.search(cle(q)) or all("\t" in l.strip() or " | " in l for l in L) or any(_ADR.search(l.rstrip(" ,;")) for l in L[:-1]))
def colle(q, r):
    """Du code ou un message d'erreur colle sur plusieurs lignes : il garde ses lignes et ses retraits, sinon il est perdu."""
    r = r.strip("\r\n"); k = cle(q); u = bool(re.search(r"\b(?:coller|paste|code|erreur|error)\b", k)) and not _AUTRECODE.search(k)
    if "\n" not in r.strip(): return bool(re.search(r"\b(?:coller|paste)\b", k) and _BOUTCODE.search(r))      # « const a = 1; » perdait son point-virgule et gagnait un point
    return u or 2*sum(bool(_LIGNECODE.search(l)) for l in r.split("\n")) > len(r.split("\n"))
def placer(q, p, r):
    """« Etiquette : reponse. » Toujours correct, quoi que la personne ecrive. Vide si la reponse ne dit rien (« ? », « je sais pas », « oui » a « Ou ? », ou « non » a « Autre chose ? »)."""
    if colle(q, r): return (p or ("Le code" if q.endswith(" ?") else "The code"))+(" :" if q.endswith(" ?") else ":")+"\n"+r.strip("\r\n").rstrip()
    if lignes(q, r): x = "\n".join(l.rstrip() for l in r.strip("\r\n").rstrip().split("\n")); s = " " if q.endswith(" ?") else ""; return x if q in LIBRE.values() else (p[0].upper()+p[1:]+s+":" if p else a_moi(q, bool(s))+s+"?")+"\n"+x
    r = re.sub(r"\s*\n\s*(?:[-*•]\s+)?", ", ", re.sub(r"^\s*[-*•]\s+"+("" if "\n" in r.strip() else r"(?!\d)"), "", r.strip())); r = re.sub(r"([.!?;:,]), ", r"\1 ", re.sub(r"(?:, )+", ", ", re.sub(r"\s+", " ", r))).rstrip(" ,;:")      # une liste tapee a la ligne devient une phrase
    if not re.search(r"\w", r) or _SAITPAS.fullmatch(cle(r).strip(" .!?")): return ""
    fr = re.search(r"[ ?]$", q[:-1]) is not None or q.endswith(" ?"); r = _net(r, q, p) if fr else r
    fin = "" if re.search(r"[.!?…][\s»\"”)]*$", r) or _ADR.search(r) else "."; tete = r[0].upper()+r[1:] if re.match(r"[^\W\d_]+(?:['’ ,;!?-]|[.…]*$)", r) and r.split()[0][1:].islower() or len(r.split()[0]) == 1 else r      # « iPhone » et une adresse web gardent leur ecriture
    if q in LIBRE.values(): return "" if RIEN.fullmatch(cle(r).strip(" .!")) else tete+fin
    c = cle(r).strip(" .!"); oui = _DITOUI.fullmatch(c)
    if oui or _DITNON.fullmatch(c):                                                       # « Mes outils : oui. » ne dit pas a quoi l'on repond
        H = ouinon(q)
        if not H and oui: return ""
        if H and not ({m[:5] for m in re.findall(r"[a-z]{4,}", cle(p))} & {m[:5] for m in re.findall(r"[a-z]{4,}", cle(H[0]))}):
            m = re.match(r"(?i)(?:as-tu|tu as|avez-vous|y a-t-il|il y a|do you have|have you got|is there|are there) (?:déjà )?((?:une?|des|du|de la|an?|any|some)\b[^,:]+|[a-z]+)$", H[0]); h = re.sub(r"(?i)^any ", "", m[1]) if m else ""
            return f"{h[0].upper()+h[1:]}{' :' if fr else ':'} {r}{fin}" if h else f"{a_moi(H[0], fr)}{' ?' if fr else '?'} {tete}{fin}"
    if not p: return f"{a_moi(q, fr)} {tete}{fin}"
    a = cle(p); b = cle(r); dp = " :" if fr else ":"
    if b.startswith(a) and len(b) > len(a) and len(cle(r)) == len(r) and len(a) == len(p):       # la personne a repris l'etiquette dans sa reponse
        if (m := re.match(r"\s*[:=]\s*(?=\S)", r[len(p):])): r = r[len(p)+m.end():]
        elif re.match(r" (?:est|sont|sera|c'est|is|are|was|will)\b", b[len(a):]): return tete+fin
    n = nature(r)
    if n == "date" and re.search(r"\b(?:qui|who|whom)\b", cle(q)) and not re.search(r"\d", r) and re.fullmatch(r"(?:"+_PRENOM+r"|et|and|ou|or|[ ,])+", b.strip(" .!")): n = ""      # April, May, June : aussi des prenoms
    if n and (_AUTRE.search(cle(q)) or "où " in q.lower()) and not _ATTEND[n].search(a) and (_AUTRE.search(a) or not _ATTEND[n].search(cle(q))): p = ("Heure" if fr else "Time") if n == "date" and not any(x in _JOUR or "/" in x for x in re.findall(r"[a-z'/-]+", cle(r))) else _NOM["fr" if fr else "en"][n]
    return f"{p[0].upper()+p[1:]}{dp} {r}{fin}"


# ---------- la lecon (refaite le 27/12) : l'ancienne montrait toujours quatre questions, l'IA en ecrivait donc toujours trois, creuses quand rien ne manquait ----------
SYST2 = {"fr": """Une personne va envoyer une demande à une IA. Tu cherches le fait qu'elle a oublié de dire, qu'elle seule connaît, et sans lequel le résultat serait faux ou à refaire.
On te donne sa demande, puis parfois des questions du métier : reprends seulement celles qui comptent ici, en plus simple.
Si rien ne manque (petite retouche, explication, demande déjà complète), réponds seulement 0. Sinon écris 1 à 3 lignes, la plus utile d'abord. Chaque ligne : une question, « | », une étiquette de 2 à 6 mots qui annoncera la réponse, « | », deux ou trois réponses possibles, courtes et très différentes.
Une bonne question :
- demande une chose précise : quel pays, quel modèle, quand, combien, avec quoi, le code ou le texte à coller, ce qui a été essayé ;
- tient en douze mots simples, dits à un ami, et se répond sans réfléchir ;
- ne porte jamais sur ce que la demande dit déjà, même en d'autres mots.
Jamais de question sur l'objectif, le public, l'émotion, le style, les préférences, ni sur ce que l'IA doit trouver ou inventer : produits, activités, idées, détails d'un décor. Ni noms, numéros ou moyen d'envoi.
Tutoie la personne.""", "en": """A person is about to send a request to an AI. You look for the fact they forgot to say, that only they know, and without which the result would be wrong or have to be redone.
You get the request, then sometimes questions from the trade: only reuse the ones that matter here, in simpler words.
If nothing is missing (small change, explanation, complete request), answer only 0. Otherwise write 1 to 3 lines, most useful first. Each line: a question, "|", a label of 2 to 6 words that will introduce the answer, "|", two or three possible answers, short and very different.
A good question:
- asks for one precise thing: country, model, when, how many, with what, the code or text to paste, what was tried;
- fits in twelve simple words, as said to a friend, and needs no thinking;
- is never about something the request already says, even in other words.
Never ask about the goal, audience, emotion, style, or what the AI must find or invent: products, activities, ideas, details of a scene. Nor names, numbers or how it is sent."""}
EX2 = {"fr": [
 ("Je veux poser une étagère dans ma chambre pour mes livres, sans me ruiner.", ["En quoi est le mur, le sol ou le support ?", "Quels outils as-tu déjà ?"], "En quoi est le mur ? | Mon mur | béton, plâtre, brique\nQuelle largeur as-tu, à peu près ? | Largeur disponible | 60 cm, 2 mètres"),
 ("Dans mon tableau, mets la colonne des prix en gras et ne touche à rien d'autre.", ["Quel volume doit-il traiter, et à quelle fréquence ?"], "0"),
 ("Le bouton de mon site n'envoie plus le formulaire. Corrige juste ça.", ["Peux-tu coller le bout de code en cause ?"], "Peux-tu coller le code du formulaire ? | Le code du formulaire | toute la page, juste le bouton\nQu'as-tu changé en dernier ? | Dernier changement | rien, un nouveau plugin"),
 ("Dans mon jeu, un coffre doit s'ouvrir quand on s'approche.", [], "Avec quel outil est fait ton jeu ? | L'outil de mon jeu | Roblox, Unity"),
 ("Mon chien aboie toute la nuit depuis le déménagement. Que faire ?", ["À quelle heure et à quel endroit ça coince ?"], "Où dort-il, et avec qui ? | Où il dort | dehors, dans la cuisine, avec moi\nQu'as-tu déjà essayé ? | Ce que j'ai déjà essayé | le gronder, le promener tard, rien"),
 ("Pourquoi la mer est salée ? Explique en cinq lignes.", [], "0"),
 ("Trouve-moi un vélo électrique pour aller au travail, 2 000 francs au maximum.", ["Combien veux-tu mettre au maximum ?", "Tu vas t'en servir pour quoi, et à quelle fréquence ?"], "Combien de kilomètres, et est-ce que ça monte ? | Mon trajet | 4 km à plat, 15 km avec une côte\nOù vas-tu le garer ? | Où je le gare | garage fermé, dans la rue"),
 ("Écris un discours drôle pour le mariage de ma sœur, 3 minutes.", ["Combien de temps veux-tu parler ?"], "Quel souvenir avec elle fait toujours rire la famille ? | Souvenir qui fait rire | une bêtise d'enfance, un voyage raté"),
 ("Écris à ma cheffe pour lui demander mon vendredi. Et trouve-moi un dessert pour 6.", ["À qui écris-tu, et c'est quoi votre relation ?"], "Quel vendredi, et lui dis-tu pourquoi ? | Le vendredi demandé | le 12 pour un mariage, celui-ci sans dire pourquoi\nY a-t-il une allergie à table ? | Allergies à table | aucune, noix")],
"en": [
 ("I want to put up a shelf in my bedroom for my books, on a budget.", ["What is the wall, floor or base made of?", "Which tools do you already have?"], "What is the wall made of? | My wall | concrete, plaster, brick\nHow wide is the space, roughly? | Space I have | 60 cm, 2 meters"),
 ("In my spreadsheet, make the price column bold and touch nothing else.", ["How much data does it handle, and how often?"], "0"),
 ("The button on my site no longer sends the form. Just fix that.", ["Can you paste the piece of code in question?"], "Can you paste the code of the form? | The code of the form | the whole page, just the button\nWhat did you change last? | Last change | nothing, a new plugin"),
 ("In my game, a chest must open when you get close.", [], "What is your game built with? | My game engine | Roblox, Unity"),
 ("My dog has barked all night since we moved. What can I do?", ["What time and place does it usually fall apart?"], "Where does it sleep, and with whom? | Where it sleeps | outside, in the kitchen, with me\nWhat have you already tried? | What I already tried | scolding, a late walk, nothing"),
 ("Why is the sea salty? Explain in five lines.", [], "0"),
 ("Find me an electric bike to get to work, 2,000 francs at most.", ["What is the most you want to spend?", "What will you use it for, and how often?"], "How far is it, and is it hilly? | My ride | 4 km and flat, 15 km with a hill\nWhere will you park it? | Where I park it | locked garage, in the street"),
 ("Write a funny speech for my sister's wedding, 3 minutes.", ["How long do you want to speak?"], "Which memory of her always makes the family laugh? | A memory that makes us laugh | a childhood prank, a trip gone wrong"),
 ("Write to my boss to ask for Friday off. And find me a dessert for 6.", ["Who are you writing to?"], "Which Friday, and will you say why? | The Friday I want | the 12th for a wedding, this one with no reason given\nAny allergies at the table? | Allergies at the table | none, nuts")]}
FORME2 = {"fr": r'''root ::= "0" | l ("\n" l)? ("\n" l)?
l ::= [A-ZÀÉÊÇŒ] [^\n?|]{6,84} " ? | " [A-ZÀÉÊÇŒ] [^\n?|.:]{2,44} " | " [^\n?|:]{2,64}''', "en": r'''root ::= "0" | l ("\n" l)? ("\n" l)?
l ::= [A-Z] [^\n?|]{6,84} "? | " [A-Z] [^\n?|.:]{2,44} " | " [^\n?|:]{2,64}'''}
def poser2(d, K, lang): return DEM[lang]+d+("\n"+("Questions du métier : " if lang == "fr" else "Questions from the trade: ")+" / ".join(K) if K else "")
def questionner2(m, demande, K, lang="fr", secours=None, forte=None):
    """[(question, etiquette, exemples de reponses)]. K : les questions du metier, l'IA choisit. Rien quand elle repond 0.
    secours : la question posee quand tout ce qu'elle a ecrit etait creux ; forte : celle qui passe devant, car sans elle la reponse serait fausse (le pays, pour une demarche)."""
    if explication(demande, forte): return []                                                 # rien a demander : l'IA n'est meme pas appelee
    if secours: K = [secours[0]]+[x for x in K if x != secours[0]]                            # la question la plus sure du metier, en tete de celles qu'on lui propose
    r = m.dire(SYST2[lang], [(poser2(a, k, lang), b) for a, k, b in EX2[lang]], poser2(demande, K[:6], lang), 220, .2, 7, FORME2[lang]); E = {}; B = []
    for l in r.split("\n"):
        x = [y.strip() for y in l.split("|")]
        if len(x) == 3: a, b, c = accorder(redresser(x[0], lang == "en"), x[1], re.sub(r"[^,]*$", "", x[2]) if len(x[2]) > 63 and "," in x[2] else x[2], demande, lang == "en"); E[cle(a)] = c; B.append(a+" | "+b)      # arrete en plein mot par la longueur permise : la derniere reponse saute
    L = trier("\n".join(B), demande, lang)
    if B and not L: return [x for x in (forte or secours,) if x]                              # une seule, et seulement si le metier en a une qui sert toujours : les deux premieres du metier tombaient a cote (27/12)
    R = [(q, p, exemple(q, E.get(cle(q), ""), lang)) for q, p in L]
    if forte and B: from metier import moities, type_fin; t = type_fin(moities(forte[0])[0]); R = [forte]+[x for x in R if (not t or type_fin(moities(x[0])[0]) != t) and cle(x[0]) != cle(forte[0])]
    return R
