"""Le bavardage lance en passant dans une demande : commentaire sur la reponse d'avant, parole a un proche, humeur du moment, phrase qui n'aboutit pas.
Ce qui distingue un fait d'un bavardage n'est pas une liste de tournures : c'est ce qui RESTE. On retire les facons de parler, on regarde les mots pleins qui restent ;
s'il y en a un seul (une chose, un jour, un nom, un defaut precis), ce n'est pas du bavardage. « Ton dernier texte etait trop long » garde « texte » et « long » ; « ton dernier truc etait genial » ne garde rien.
Jamais pour une consigne (« dis-lui que j'arrive »), ni quand la chose nommee sert ailleurs dans le message (« mon chien aboie, que faire ? »).
degre(x, message, couvert, large) -> 2 : ce morceau ne dit rien, ou une vraie interruption le sort du message ; il peut se taire partout.
.5 : un compliment qui peut etre le contenu du message a ecrire : rien ne change, sauf que l'IA relit avant de le montrer. 1 : sans doute dit en passant, mais il nomme une chose reelle : il n'est pas recousu, l'IA le relit, il ne disparait JAMAIS en silence. 0 : du contenu. vide(...) : degre 2. Aucune IA, aucun disque hors dictionnaire deja ouvert."""
import re
from functools import lru_cache
import filet2
from filet2 import cle, connu, PRENOMS, VILLES
S = lambda x: frozenset(x.split())
# parler de ce qu'on dit : ces mots ne portent rien par eux-memes
DIRE = S("""dire dis dit dites disais disait redis redire redit repete repeter repetes repeterai truc trucs machin chose idee principe histoire mot mots fil fois mille cent millier million voulais allais pensais penser pense reflechis reflechir demandais imaginais
pourrait pourrions faudrait aurait avait serait normalement normal quand meme vais va bien bon clair compris comprends comprend capte captes voir vois voit savoir sais raconte racontais explique parle parlais ecris tape reprends reprendre reprenons continue continuons commence commencer voila simple suite tour perdu paume embrouille
said say saying says told tell telling thing things idea point times thousand hundred million twice again fine okay thinking think thought wondering guess could might would supposed gotta gonna something smth anything basically mean meant know known see saw explain explaining lost track forgot forget start starting continue continuing resume where was been only just well way going repeat repeating myself everyone understand understood figure mind head words word sense""")
# jurons, interjections, mots d'appui : ils colorent, ils ne disent rien
AUXI = S("pis merde putain bordel zut mince punaise puree flute crotte jeez geez gosh damn dang crap heck shit fuck fucking freaking blimey crikey absolutely completely literally proper vrai gros grave adieu ciao hola hello helo holla aloha tchao tchuss etre est etait etaient etais suis sera serait soit ete avoir avais avait aurais ont wow waouh ouah wouah youre thats its ive theres dont didnt doesnt isnt cant wont wasnt was were been are being had has have did does like comme faut fallait donc sinon enfin bref voila")
# juger la reponse d'avant, ou celui qui la donne. Ne compte que si la phrase s'adresse a lui, ou parle d'avant.
JUGE = S("""top nickel impeccable impec genial geniale magnifique super parfait parfaite incroyable excellent excellente merveilleux merveille tuerie chef oeuvre oeuvres art gosse enfant bebe genie boss roi reine champion championne machine star dieu legende crack nul nulle horrible catastrophe degueu pourri mauvais ridicule honteux honte pro as amour ange tresor bravo merci felicitations chapeau dernier derniere derniers dernieres fois heure hier tantot avant tout casse pete gere assure dechire foire plante rate sauve bien mieux pire
boulot travail travaille coup essai resultat reponse reponses version vie jour journee bon bonne drole marrant rigolo rire ri compliment pareil depuis toujours jamais main mains
great amazing awesome perfect brilliant beautiful excellent wonderful incredible terrible awful horrible garbage trash rubbish masterpiece work piece art genius legend king queen goat best worst hero star lifesaver angel god job effort attempt answer answers reply result last time earlier before yesterday previous broke broken killed nailed smashed crushed saved ruined everything whole life day thanks thank good better worse nice funny hilarious laughing laughed proud nail nailing kill crush rock slay dechirait dechirais offense wrote written gave made did sent ecrit donne sorti pondu proud mint dope lit sick fire dingue ouf kid child toddler baby honestly really always never""")
JUGE_ANCRE = re.compile(r"\b(?:(?:ton|ta|tes|t'as|t'es|t'etais|tu|te|toi|your|you|you're|youre|ur|u)\b|(?:bravo|merci|thanks?|thx|gg|chapeau|felicitations|well done)\b|(?:la )?derniere fois|last (?:time|one)|(?:on )?aurait dit|earlier|tout a l'heure|tantot)")
JUGE_SUR = re.compile(r"\b(?:top|nickel|impec\w*|genial\w*|magnifique|parfaite?|incroyable|excellente?|merveill\w*|tuerie|chef d'? ?oeuvre|gosse|genie|boss|legende|nulle?|horrible|catastrophe|honteux|bravo|chapeau|felicitations|gere|assure|dechir\w*|(?:de |un )?(?:ouf|dingue)|fire|lit|trash|rubbish|slay\w*|nail\w*|(?:tout |tt )(?:pete|casse|foire|rate|gere)|sauve|amazing|awesome|perfect|brilliant|wonderful|incredible|terrible|awful|garbage|masterpiece|work of art|genius|legend|goat|hero|lifesaver|(?:great|good|nice|bad|terrible) (?:job|work|one)|well done|broke everything|killed it|nailed it|smashed it|crushed it|saved me|(?:the )?best|(?:merci|thanks|thank you|bravo) (?:\S+ ){0,4}(?:tout a l'heure|earlier|last time|derniere fois|hier|yesterday))\b")
_LUI = r"(?:mon|ma|mes|le|la|les|un|une|my|the|a|some)"
_GENS = r"(?:frere|frangin|soeur|frangine|mere|pere|daronne?|darone?|maman|papa|mamie|papi|oncle|tante|cousine?|coloc\w*|voisine?s?|copine?|femme|mari|fils|fille|petits?|gamins?|enfants?|bebe|collegue|pote|patron|cheffe?|brother|bro|sister|sis|mother|mom|mum|father|dad|grandma|roommate|flatmate|neighbou?rs?|girlfriend|boyfriend|gf|bf|wife|husband|son|daughter|kids?|baby|friend|mate|boss|gens|quelqu'un|someone|somebody)"
_BETE = r"(?:chien|chienne|chat|chatte|chaton|dog|puppy|cat|kitten|lapin|perroquet|parrot)"
_MAISON = r"(?:portes?|portail|fenetres?|volets?|rideaux?|lumieres?|lampes?|tele|radio|son|volume|musique|poubelles?|canape|lit|tables?|chaises?|fauteuil|four|frigo|robinet|eau|telephone|tel|clefs?|cles?|vaisselle|chaussures?|manteau|escaliers?|cuisine|chambre|salon|doors?|windows?|curtains?|lights?|lamp|tv|telly|radio|sound|volume|music|trash|garbage|rubbish|bins?|couch|sofa|bed|tables?|chairs?|oven|fridge|tap|water|phone|keys?|dishes|shoes|coat|stairs|floor|kitchen|room|there|here|la|ici)"
_VITE = r"(?: (?:s'il te plait|please|stp|vite|quick|now|maintenant|right now|tout de suite|de la|d'ici|dehors|outside|first|deux secondes|for me|un peu|avant|merci|thanks?))*"
_PUIS = r"(?: (?:apres|plus tard|tout de suite|tantot|bientot|dans (?:une|deux|cinq|dix|\d+) (?:sec\w*|min\w*)|later|after|soon|in a (?:sec\w*|min\w*|bit|moment)|in (?:one|two|five|ten|\d+) (?:sec\w*|min\w*)|right now|now|promis|promise|ca))*"
_GESTE = r"(?:ferme|ouvre|eteins|allume|baisse|sors|rentre|descends?|monte|bouge|degage|lache|pousse|chut|tais|close|shut|open|turn|take|move|shush|stop|drop)"
# faire faire quelque chose chez soi : aucune IA ne ferme une porte
MAISON = re.compile(rf"(?:^|(?<=[,.;!?] )|\b(?:attends|wait|hey|oh|non|no|please|stp|can you|could you|will you|tu peux|peux tu|you) )(?:(?:ferme|fermer|ouvre|ouvrir|claque|eteins|eteindre|allume|baisse|baisser|sors|sortir|rentre|descends|descendre|vide|range|nourris|promene|lache|laisse|pose|pousse|bouge|enleve|degage|arrete|surveille|attrape|chut|close|shut|open|lock|turn off|turn down|switch off|take out|take|walk|feed|move|shush|hush|stop|let|leave|put down|drop|watch|grab|get|bring in)(?: (?:toi|moi|vous|out|off|in|up|down|away|from))*(?: (?:de|du|of|off|from))?(?: (?:{_LUI}|ta|ton|tes|your|du|au|a la))? (?P<o>{_MAISON}|{_BETE})(?: (?:down|off|out|up|in|in there|from there))?|(?:pousse|bouge|degage|descends|casse|tire|tais|calme) ?-?(?:toi|vous)?(?: (?:de la|d'ici))?|(?:move|get|back|come) (?:off|over|down|away)(?: (?:from )?(?:there|here|me))?|(?:chut|shush|hush|shut up|quiet|silence|couche|assis|sit|down boy|good (?:boy|girl)|bad (?:dog|cat|boy|girl))(?: (?:{_LUI} )?(?P<o2>{_BETE}))?)\b"+_VITE)
# sa propre vie, a l'instant : manger, arriver, revenir, etre calme. Un complement (« je mange vegetarien ») reste, et ce n'en est plus.
MOI = re.compile(rf"\b(?:(?:je|j'|ch|j) ?(?:vais |dois |viens de |suis en train de |y )?(?:mange|manger|mangerai|bois|boire|arrive|arriver|arriverai|viens|venir|reviens|revenir|revoila|descends|descendre|monte|bouge|pisse|finis|repond\w*|decroche|raccroche|m'en occupe|m'en occuperai|la sortirai?|le sortirai?|(?:vais )?sortir{_LUI[:0]}|sors|sortirai|sortirais|ferai|fais ca)|(?:i|i'm|im|i'll|ill|i will|i am|i'd|imma|ima) (?:gonna |going to |will |just |have to |gotta |need to )?(?:eat|eating|drink|come|coming|be back|be right back|be there|be right there|back|here|busy|on my way|finish|pee|answer|do it|do that|get it|get that|go|leaving|cooking|take out|take|walk|feed)|(?:brb|omw|gtg|bbl|afk)|(?:c'est bon |ok )*(?:je|j') ?(?:suis|chui) (?:la|revenue?|de retour))\b(?: (?:{_LUI} (?P<o>{_MAISON}|{_BETE})(?: out)?))?{_PUIS}")
IA_ = re.compile(r"\b(?:(?:je |j'?)(?:suis en train d'|suis en train de )?(?:ecris|ecrire|parle|parler|tape|taper|dicte|cause)|(?:i'?m|i am|just|i'm just) (?:typing|talking|writing|speaking|dictating)) (?:juste |encore |just )?(?:a|au|to|with|avec) (?:l'|un |une |le |mon |the |an? |my )?(?:ia|ai|robot|bot|ordi\w*|computer|machine|chatgpt|claude|assistant|torchon|telephone|phone)\b(?: (?:la|now|right now|there))?")
# des tournures qui ne disent rien, dans les deux langues ; celles de doutes.PARLER s'y ajoutent
TOURNURE = re.compile(r"\b(?:c'est mon dernier mot|(?:that'?s )?(?:my )?final answer|(?:ya|you) (?:feel|get|hear|dig) me|say less|my guy|big up|on god|top moumoute|de la bombe|du tonnerre|au calme|(?:une |a |just a )?(?:petite?|quick|small|little|random|dumb|stupid|quick) (?:question|one)(?: existentielle| pour toi| for you)?(?: mate)?|sah quel plaisir|(?:ok|okay|k) (?:i'?m )?back|no offen[cs]e|quel plaisir|(?:la|sur la|de la) vie de (?:moi|ma mere)|sur ma vie|sur la tete de \w+|(?:the )?(?:dog'?s? ?'?s? bollocks|bee'?s knees|mutt'?s nuts|cat'?s (?:pyjamas|pajamas|whiskers))|bloody hell|holy (?:shit|cow|moly|smokes)|what the (?:hell|heck|fuck)|h[ao]ng on|hold on|hold up|for crying out loud|good lord|oh my (?:god|days|word)|au fait|d'ailleurs|soit dit en passant|by the way|at the end of the day|comme on dit|si je puis dire|entre guillemets|ou j'en etais|j'en etais ou|where was i|what was i saying|n'importe quoi|ca me gonfle|ca (?:roule|joue|gaze|marche|va)|no cap|nice one|there you go|here we go|c'est parti|allez hop|et hop|au passage|quoi que|un point c'est tout|point barre|full stop|end of story)\b")
HUMEUR = re.compile(r"\b(?:je suis|j'?suis|chui|chuis|i'?m|i am|suis|we're|on est) (?:(?:tellement|trop|super|si|vraiment|hyper|grave|carrement|juste|totalement|completement|so|very|really|totally|super|just|completely|absolutely|kinda|perfectly) )*(?:zen|calme|serein\w*|detendue?|relax\w*|tranquille|cool|chill\w*|calm|at peace|peaceful|fine|good|great|patient\w*|pas enervee?|not (?:mad|angry)|mort de rire|crying|dead|back|la|here|ready|prete?|ok|okay|vivante?|alive)\b(?: (?:la|maintenant|now|right now|today|aujourd'hui|hein|inside))*(?:,? (?:ca se (?:voit|sent)|you can tell|can you tell|as you can (?:tell|see)|u can tell|comme tu (?:vois|peux voir)|t'imagines|promis|i promise|i swear|je te jure))?")
# quelqu'un ou quelque chose interrompt
_NET = r"(?:attends?|attendez|attend|wait|hold (?:on|up)|hang on|bouge pas|quitte pas|(?:une|deux|2|1|one|two) sec\w*|brb|pas maintenant|not now|chut+|shush|shut up)"
COUPE = re.compile(rf"\b{_NET}[ ,.!]+(?:(?:y'a|ya|il y a|there's|on a|c'est) )?{_LUI} [a-z]+ (?:qui |is |vient de |just |encore )*(?:sonne|bipe|brule|deborde|ringing|rang|beeping|burning|boiling over)\b|(?:\b(?:attends?|attendez|bouge pas|quitte pas|hold on|hang on|wait|one sec\w*|two sec\w*|(?:une|deux|2|1) sec\w*|minute|moment|ah|oh|oops|merde|mince|pardon|sorry)[ ,.!]+)+(?:(?:on|ca|y'a|ya|il y a|there's|theres|it's|its|c'est) )?(?:{_LUI} )?(?:(?P<g>{_GENS})|telephone|tel|phone|sonnette|interphone|doorbell|livreur|facteur|delivery|{_BETE}|porte|door|sonne)(?: (?:is|est|qui|who's|at|a|the|la|me|m'|has|vient de|needs|veut|wants|just|encore|again|sonne|ringing|calling|appelle|parle|talking|crie|yelling|shouting|screaming|arrive|gueule|aboie|barking|miaule|porte|door|passe|frappe|knocking|here|la|to|speaking|pleure|crying|avec|me))*\b"
    rf"|\b{_LUI} {_GENS}(?: (?:qui|is|est|me|m'|n'arrete pas de|keeps?|vient de|just|encore|again))* (?:parle|parler|crie|hurle|appelle|gueule|talking|yelling|shouting|calling|screaming|speaking)\b(?: (?:me|moi|a moi|to me|encore|again|a cote|dans mes oreilles))*|\b(?:on sonne|ca sonne|quelqu'un (?:sonne|frappe)|(?:someone|somebody)(?:'s| is)? (?:at the door|knocking)|(?:my |the )?phone(?:'s| is)? ringing)\b(?: a la porte)?"
    rf"|\b(?:(?:oui|ouais|non|ok|yes|yeah|no|coming|attends?|wait|ah|oh)[ ,]+)*(?:maman|papa|mamie|papi|cherie?|mom|mum|dad|mommy|daddy|honey|babe|grandma)\b[ ,]*(?:(?:oui|ok|attends?|wait|hold on|yes|deux|une|two|one|a|\d|sec\w*|min\w*|j'arrive|j'arrives|je viens|i'm coming|im coming|coming|not now|pas maintenant|plus tard|later)[ ,]*)+")
# une phrase qui dit qu'on repete, avec son nombre de fois : ce nombre n'est pas un fait
REDIT = re.compile(r"\b(?:\d+|mille|cent|dix|vingt|thousand|hundred|million|ten|twenty) (?:fois|times)\b"); REDIT_VERBE = re.compile(r"\b(?:di[st]|redi[st]|repet\w*|said|told|say|repeat\w*|expliqu\w*|explain\w*|demand\w*|asked)\b")
ORDRE = re.compile(r"(?<!j')(?<!je )(?<!i )(?<!im )(?<!i'm )\b(?:dis|dites|ecris|ecri[st]?|precise|annonce|previens|explique|demande|raconte|tell|say|write|mention|let|ask|remind)[ -](?:lui|leur|a|au|aux|que|qu'|bien|juste|dans|him|her|them|my|the|that|it|in)\b")
DEMANDE = re.compile(r"(?:(?:et|puis|and|then|ok|bon|stp|please|also|aussi|just|juste) )*(?:ecris|explique|raconte|repete|continue|reprends|recommence|commence|redis|dis|parle|explain|repeat|start|resume|guess|write|say|tell|answer|reponds|perds|change|corrige|fix)\b(?! (?:what|whatever|donc|quoi|voir)\b)")      # un ordre donne a l'IA
FICTION = re.compile(r"\b(?:jeu|jeux|game|roblox|minecraft|histoire|conte|story|scene|scenario|dialogue|sketch|roman|novel|chapitre|chapter|personnage|character|joueur|player|npc|pnj|boss|domotique|smart home|alexa|google home|dressage|dressing|training|robot|maison connectee)\b")
_JOUR = S("lundi mardi mercredi jeudi vendredi samedi dimanche monday tuesday wednesday thursday friday saturday sunday demain tomorrow janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre january february march april june july august september october november december midi minuit noon midnight")
# ---------- ce qui echappe a la personne, meme avec des mots jamais vus : « my cat just knocked over my coffee », « jpp de ce clavier qui colle » ----------
# Aucun mot-cle ne suffit : on additionne des indices de SITUATION, et le moindre lien avec la demande annule tout.
_CRI = r"(?:ah+|oh+|ugh+|argh+|pf+|rah+|roh+|omg|ouch|aie|ouille|oops|oups|mince|merde|zut|putain|bordel|punaise|puree|damn|shit|fuck|crap|jeez|geez|attends?|attendez|wait|hold (?:on|up)|hang on|bouge pas|deux sec\w*|one sec\w*|brb|la la|wow|yikes|dude|bro|god)"
_AVANT = re.compile(rf"\b{_CRI}\W*$"); _TETE = re.compile(rf"(?:(?:et|mais|and|but|non|no|bon|ok|so|donc|pis|puis) )*{_CRI}\b")
_REPRISE = re.compile(r"\W*(?:(?:ah|oh|euh|uh) )?(?:ok+|okay|k|bon|bref|brf|pardon|sorry|desolee?|anyway\w*|voila|back|donc|alors|so|where was i|ou j'en etais|je disais|as i was saying|je reprends)\b")
_VIF = re.compile(rf"\b(?:ugh+|omg|argh+|pf+|jpp|brb|lol|lmao|mdr+|ptdr+|xd|again|smh|ffs|wtf|putain|merde|bordel|jure|serieux|seriously|la la|punaise|damn|jeez|god|just|fait chier|relou|chiant|soule|saoule)\b")
_ETAT = re.compile(r"\b(?:(?:j'ai|i have|i got|i've got|i'm|im|i am|je suis|j'?suis|chui|chuis|je|i|on)\b(?: (?:\w+ ){0,3}?)(?:faim|soif|sommeil|la dalle|la flemme|la creve|(?:au|a) bout(?: de)?|(?:la )?tete (?:comme|dans|qui|en)|(?:les )?(?:yeux|mains|doigts|jambes) (?:qui|en)|marre|ras le bol|plus de cerveau|creve[es]?|claquee?|naze|rincee?|ko|fatiguee?s?|epuisee?|morte?|mal reveillee?|pas reveillee?|hungry|starving|thirsty|tired|exhausted|knackered|sleepy|dead|dying|fried|wiped|bored|freezing|sweating|sick of|fed up|over it|losing it|crev\w+|gele|caille|need (?:a )?(?:coffee|nap|sleep|drink|holiday|vacation))|(?:on|ca) (?:se |me |nous )?(?:les )?(?:gele|caille|pele)|(?:jpp|j'en peux plus|je n'en peux plus|marre|ras le bol|sick|tired|fed up) (?:de|of|with)|my (?:head|brain|eyes|back|feet|hands) (?:is|are|hurts?|s)|^(?:\W|ugh|so|omg|god|pf+)* ?(?:hungry|starving|tired|exhausted|faim|soif|fatiguee?|bored))\b")
_CHRONIQUE = re.compile(r"\b(?:tout le temps|toujours|souvent|depuis|chaque|tous les|toutes les|la nuit|le matin|parfois|jamais|always|often|since|every|sometimes|usually|never|at night|in the morning|quand|when|car|parce|because|cuz|cause|donc|du coup|pour|que faire|help|aide|comment|how|why|pourquoi|allergi\w*|intoleran\w*|regime|diet|vegetari\w*|vegan|enceinte|pregnant|diabeti\w*)\b|\?")
_AUTRUI = re.compile(rf"\b(?:arrete[sz]?|stop|quit) (?:de |d'|it |with )?(?:me |te |the )?[a-z]+(?:er|ir|re|ing)\b|\b(?:toi|vous|you) la(?:[- ]bas)?\b|\b(?:lache|laisse|touche|mange|bouffe|mords|leve|assieds|viens|rends|depeche)[- ](?:toi|ca|moi|le|la|les|pas ca|ici)\b|\b(?:kiddo|buddy|sweetie|sweetheart|honey|darling|cheri|cherie|mon coeur|ma puce|mon grand|loulou|doudou),? [a-z]+")
_TU = re.compile(r"\b(?:t'(?:as|es|avais|etais|assures?)|tu (?:as|es|gere\w*|assure\w*|dechire\w*|avais|etais|m'as|m'avais)|(?:you|u|ya)(?:'ve| have| had|'re| are| were| r)? (?:always |really |never |literally |just |so |totally |still )*(?:nail|kill|crush|smash|rock|slay|rule|saved?|made|did|wrote|gave|got|are|were|broke|ruin|help|come through|the|a|an))\b")
_REQUETE = re.compile(r"\b(?:peux|pourrais|dois|devrais|veux|voudrais|faut|faudrait|can|could|should|must|need to|have to|gotta|want|please|stp|svp|s'il te plait)\b")
_ANAPHORE = re.compile(r"(?:(?:et|mais|and|but|car|because|cuz) )*(?:il|elle|ils|elles|he|she|they|his|her|their|son|sa|ses|leur|leurs|c'est|it's|its|it)\b")
def passant(y, m_):
    """0, 1 ou 2 (voir en tete). Un moment de vie echappe dans le message : une humeur, un incident dans la piece, un mot a quelqu'un, un compliment. Trois indices au moins, et aucun lien avec le reste (mot repris, « il », cause, chiffre, refus, consigne)."""
    W = [w for w in re.findall(r"[a-z]{4,}", y) if w not in _vides()[1] and w not in AUXI]; i = m_.find(y); autrui = bool(_AUTRUI.search(y))
    if _CORPS.search(y) or not W and not _ETAT.search(y) or len(y.split()) > 16 or re.search(r"\d|[\"«»:]", y) or _CHRONIQUE.search(y) or _ANAPHORE.match(y) or FICTION.search(m_) or any(w in _JOUR for w in W): return False
    C = _compte(m_)
    if any(C.get(w[:5], 0) > 1 for w in W): return False                       # le mot sert ailleurs : c'est le sujet
    tu = bool(_TU.search(y)) and not _REQUETE.search(y); etat = bool(_ETAT.search(y))
    if not autrui and (_REQUETE.search(y) or re.search(r"\b(?:pas|sans|not|no|without|don'?t|never|only|seulement)\b", re.sub(r"\b(?:j'?en peux|je n'en peux) plus|no offen[cs]e", "", y))): return False
    from carte import IMP
    t = re.sub(rf"^(?:(?:et|and|bon|ok|so|pis|puis|donc|also|aussi|mais|but|please|stp|{_CRI})\W+)+", "", y).split()[:1]
    if t and t[0] in IMP and not autrui: return False                                          # « wait make it blue », « ah et mets des pauses »
    a, b = (m_[max(0, i-14):i], m_[i+len(y):i+len(y)+22]) if i >= 0 else ("", "")
    if re.match(r"(?:de|of|with|d')\b", y) and re.search(r"\b(?:jpp|marre|ras le bol|j'en peux plus|sick|tired|fed up)\W*$", a): etat = 2      # « jpp | de ce clavier qui colle »
    n = 2*etat+2*bool(_TETE.match(y) or _AVANT.search(a) and not re.search(r"[.!?]\s+$", a))+bool(_VIF.search(y))+(i >= 0 and bool(_REPRISE.match(b)))+2*autrui+2*tu+bool(re.search(rf"\b(?:mon|ma|mes|my|le|la|les|the) (?:{_GENS}|{_BETE}) (?:\w+ )?(?:is |est |vient |just |\w+(?:e|ent|ed|s)\b)", y))+bool(tu and (JUGE_SUR.search(y) or re.search(r"\b(?:always|toujours|nail|kill|crush|rock|slay|ouf|dingue|fire)\b", y)))
    n += bool(etat and (len(W) < 2 or re.match(r"(?:(?:ah|oh|et|and|bon|ugh|pf+|god|jure|je te jure|j'?te jure) )*(?:jpp|j'en peux|je n'en peux|marre|sick|tired|fed|j'ai|j'en|i'm|je suis|chui|my )", y)))
    n += bool(autrui and (_VIF.search(m_[i:i+len(y)+8] if i >= 0 else y) or re.match(r"[a-z]+ (?:arrete|stop)", y) or re.search(r"\btoi\b|\bvous la\b", y) or "!!" in b))
    return 0 if n < 3 else 2 if tu and not etat and not autrui or _net(y, m_) else 1
# ---------- les garde-fous du degre (28/12) : ce qui a l'air dit en passant est souvent la RAISON de la demande ----------
# le corps qui souffre : programme de sport, chaise, chaussures, medecin... jamais une humeur
_CORPS = re.compile(r"\b(?:(?:mon|ma|mes|le|la|les|au|aux|un|une|my|the|a|one) (?:\w+ )?(?:dos|genoux?|jambes?|chevilles?|pieds?|bras|mains?|poignets?|epaules?|hanches?|cou|nuque|ventre|estomac|tete|yeux|oeil|dents?|gorge|poitrine|coeur|peau|doigts?|back|knees?|legs?|ankles?|foot|feet|arms?|hands?|wrists?|shoulders?|hips?|neck|stomach|belly|head|eyes?|tooth|teeth|throat|chest|heart|skin|fingers?)|hurt\w*|ach(?:e|es|ing|y)|pain\w*|sore|stiff|swollen|swell\w*|numb|bleed\w*|itch\w*|dizzy|nause\w*|vomit\w*|cramp\w*|fever|sprain\w*|injur\w*|mal (?:au|aux|a la|a l'|partout)|douleur\w*|douloureu\w*|gonfl\w*|engourdi\w*|saign\w*|vertiges?|vomi\w*|crampes?|fievre|migraines?|foulure|entorse|blesse\w*|courbatu\w*)\b")
# un arret net : la personne quitte sa demande, ou y revient. Un juron ou un soupir (« god », « pfff ») colore, il n'interrompt rien
_NET_ICI = re.compile(rf"\b{_NET}\b"); _NET_AVANT = re.compile(rf"\b{_NET}\W*$")
_NET_APRES = re.compile(r"\W*(?:(?:ah|oh|euh|uh|ok+|okay|k|bon|voila|pardon|sorry|desolee?)\W+)*(?:ou j'en etais|j'en etais ou|where was i|what was i saying|je disais|je reprends|as i was saying|i'?m back|back\b|bref\b|anyway\w*|c'est bon\b|(?:me )?revoila|de retour)")
def _net(y, m_):
    i = m_.find(y)
    return bool(_NET_ICI.search(y) or i >= 0 and (_NET_AVANT.search(m_[max(0, i-22):i]) or _NET_APRES.match(m_[i+len(y):i+len(y)+30])))
def _suite(y, m_):
    """Cet ordre fait-il partie d'une suite d'etapes : apres un deux-points, ou a cote d'un autre ordre ? « routine du soir : ferme les volets, sors le chien, brosse les dents »"""
    from carte import IMP
    if len([m for m in MAISON.finditer(y)]) > 1: return True
    i = m_.find(y)
    if i < 0: return False
    a = re.split(r"[.!?] ", m_[:i])[-1]; b = re.split(r"[.!?](?: |$)", m_[i+len(y):])[0]
    if re.search(r":(?!\d)", a): return True
    def ordre(z):
        W = re.sub(r"^\W*(?:(?:et|puis|ensuite|apres|and|then|next|\d+ ?[.)h:]?\d*)\W+)*", "", z).split(); w = W[0].strip(".,;:") if W else ""
        return len(W) > 1 and not _NET_ICI.search(z) and (w in IMP or bool(re.fullmatch(_GESTE, w)) or bool(MAISON.match(" ".join(W))) or "verb" in filet2.natures(w, "fr") | filet2.natures(w, "en") and w not in _vides()[1])
    A = [z for z in re.split(r"[,;]", a) if z.strip()]; B = [z for z in re.split(r"[,;]", b) if z.strip()]
    return bool(A and re.search(r"[,;]\s*$", a) and len(A) > 1 and ordre(A[-1]) or B and re.match(r"\s*[,;]", b) and ordre(B[0]))
# parler de la frappe du message lui-meme : « typing with one hand », « mon clavier deconne, desole », « ignore my typos »
_FRAPPE = re.compile(r"\b(?:(?:sorry|sry|dsl|desolee?|pardon|excuse\w*|ignore\w*|forgive|mind|because|cuz|so|si|if|for|pour|les|my|mes|i|im|i'm|je|j')\b[^,;]{0,24}\b(?:typos?|typing|spelling|autocorrect|j?'?ecris (?:tres |trop |super )?(?:mal|vite|d'une main)|fautes?(?: de frappe| d'orthographe)?|je tape|clavier|keyboard)|(?:typing|j'?ecris|je tape) (?:this |ca )?(?:w|with|avec|d'|on|sur|from|depuis|dans|in)\b)")
_FRAPPE_MOT = re.compile(r"\b(?:typ(?:o|ing|e)\w*|spell\w*|keyboard|clavier\w*|fautes?|orthograph\w*|autocorrect\w*|dactylo\w*|frappe|correct\w*|corrig\w*|proofread\w*)")
_SOUPIR = re.compile(r"\b(?:ugh+|argh+|pf+|rah+|omg|ffs|smh|jpp|je? ?te jure|putain|bordel|merde|fait chier|relou|saoule|soule|bloody|goddamn)\b")
_POUR = re.compile(r"(?:pour|for) (?:(?!(?:mais|but|et|and)\b)[a-z']+ ?){1,4}"); _MERCI = re.compile(r"(?:(?:ok|bon|et|and|ah|oh) )*(?:merci|thanks?|thank you|thx)(?: (?:beaucoup|encore|again|a lot|so much|vraiment))? "+_POUR.pattern)
def frappe(y, m_): return bool(_FRAPPE.search(y)) and not re.search(r"\d|\?", y) and not _FRAPPE_MOT.search(m_.replace(y, " ")) and not re.search(r"\b(?:help|aide|learn|appren\w*|want|veux|need|besoin)\b", y)
# la demande est d'ecrire a quelqu'un, de raconter ou de creer : « je suis dans le bus », « le bebe pleure » peuvent en etre le contenu, on ne les tait jamais
ADRESSE = re.compile(r"\b(?:mails?|e-?mails?|courriels?|sms|textos?|messages?|msg|lettres?|letters?|mot (?:a|pour|d')|note|carte|card|excuses?|post|tweet|legende|caption|poem\w*|poesie|chanson\w*|song\w*|lyrics|rap|histoire|story|conte|roman|novel|journal|diary|recit|discours|speech|toast|avis|review\w*|annonce\w*|listing|describe|decri\w+|description|text (?:my|to|for|him|her)|texte (?:a|pour)|(?:dis|dire|ecris|ecrire|reponds?|repondre|demande|explique|annonce|raconte|previens|prevenir)[- ](?:a|au|aux|lui|leur|ma|mon|mes)|(?:tell|write|reply|respond|answer|warn|inform|ask|text)(?: to| back to)? (?:my|him|her|them|the|mum|mom|dad|his)|it support|support|ticket)\b")
_LISTE = re.compile(r"\b(?:corvees?|chores?|menage|to[- ]?do|todo|reminders?|rappels?|rappelle|remind|courses|errands?|checklist|regles?|rules?|consignes?|instructions?|affiche|poster|sign|panneau|pancarte)\b")
@lru_cache(64)
def _adresse(m_): return bool(ADRESSE.search(m_) or _LISTE.search(m_))
def _coupure(y, m_, large):
    """La phrase est-elle entouree d'une vraie interruption : un cri, un rire, « attends », « brb », « ok je reprends » ?"""
    if large or _TETE.match(y) or _VIF.search(y): return True
    i = m_.find(y)
    return i >= 0 and bool(_AVANT.search(m_[max(0, i-14):i]) or re.match(rf"\W*(?:{_CRI}|lol|mdr+|ptdr+|xd|haha\w*|brb)\b", m_[i+len(y):i+len(y)+14]) or _REPRISE.match(m_[i+len(y):i+len(y)+22]))
@lru_cache(1)
def _vides():
    import doutes as D; import notes
    A, _ = notes._argot(); return A-_JOUR, frozenset(D.VIDES | D.FR | D.EN | D.PETITS)-_JOUR
@lru_cache(1)
def _cadre():
    """Les mots des cadres, et chacun de leurs mots ampute d'une lettre : pour lire « repeye », « derniree », « jsuiS »."""
    M = {w for w in DIRE | JUGE | S("arrive attends seconde secondes minute minutes porte chien canape poubelle frere soeur maman telephone sonne calme zen later coming phone ringing brother sister talking door couch trash right back mange apres tellement voit") if len(w) > 3}; R = {}
    for w in sorted(M):
        for i in range(len(w)): R.setdefault(w[:i]+w[i+1:], w)
        R[w] = w
    return M, R
@lru_cache(8192)
def droit(w):
    """Le mot de cadre dont w est une faute de frappe : une lettre en trop, en moins, changee, ou deux voisines inversees. Seulement si w n'existe pas."""
    M, R = _cadre()
    if len(w) < 4 or w in M or connu(w) or w in PRENOMS or w in VILLES: return w
    return voisin(w, M, R) or w
def proche(a, b):
    """Une seule faute separe a et b (deux dans un mot de sept lettres ou plus) : lettre en trop, en moins, changee, ou deux voisines inversees."""
    if a == b: return True
    if abs(len(a)-len(b)) > 2 or min(len(a), len(b)) < 3: return False
    p, q = list(range(len(b)+1)), None
    for i, x in enumerate(a, 1):
        r = [i]
        for j, y in enumerate(b, 1):
            v = min(p[j]+1, r[j-1]+1, p[j-1]+(x != y))
            if q and i > 1 and j > 1 and x == b[j-2] and a[i-2] == y: v = min(v, q[j-2]+1)
            r.append(v)
        q, p = p, r
    return p[-1] <= (2 if min(len(a), len(b)) > 6 else 1)
def voisin(w, M, R):
    for i in range(-1, len(w)):
        z = R.get(w if i < 0 else w[:i]+w[i+1:])
        if z and proche(w, z): return z
    return None
@lru_cache(8192)
def _etranger(w): return "'" not in w and len(w) > 3 and not connu(w) and w not in PRENOMS and w not in VILLES and w not in _cadre()[0]
# « ca tu lui dis pas », « nobody should know », « faut pas le dire » : une consigne de silence n'est jamais un bavardage. « je te dis pas » (la fatigue que j'ai) reste une tournure
_TAIS = re.compile(r"\b(?:tu|vous|faut|on|surtout|ne|n'|ca|et|mais|by|personne|and|but|please) (?:(?:lui|leur|le|la|les|en|y|ne|surtout|pas|rien|jamais|doit|dois|devez|ca) )*(?:dis|dit|dites|dire|parle\w*|mentionne\w*|sache\w*|savoir|repete\w*|ecris\w*|raconte\w*)\b(?: (?:pas|rien|jamais|a personne|plus|que|le|la|ca)\b)?")
_TAIS_NIE = re.compile(r"\b(?:pas|rien|jamais|personne|surtout)\b")
_TAIS_EN = re.compile(r"\b(?:nobody|no one|no-one|don'?t|do not|never|not|cannot|can't|shouldn'?t|mustn'?t|must not|should not) (?:\w+ ){0,3}(?:know|knows|tell|say|mention|find out|reveal|repeat|hear)\b|\bbetween (?:us|you and me)\b|\bentre nous\b|\bkeep (?:it|that|this) (?:quiet|secret|private)\b|\bsecret\b")
_OUVRE = S("coucou salut bonjour bonsoir hello hey hi yo wesh wsh re moi aight alright right ok okay so listen look ecoute ecoutez ecoutes voyons bon alors donc euh hmm hum bref voila tiens allez magnifique genial super well now anyway anyways")
_SALUT = S("coucou salut bonjour bonsoir hello hey wesh wsh aight alright listen ecoute ecoutez ecoutes voyons voila tiens")      # « right », « now », « super » seuls peuvent etre une consigne
def _silence(y):
    return bool(_TAIS_EN.search(y) or (m := _TAIS.search(y)) and _TAIS_NIE.search(y[m.start():m.end()+12]))
_SMS = [(re.compile(a), b) for a, b in ((r"\bt(as|es|avais|etais|aurais)\b", r"t'\1"), (r"\bj(ai|en|avais|etais)\b", r"j'\1"), (r"\bd(hier|habitude|abord|accord|ailleurs)\b", r"d'\1"), (r"\b(?:jte|j'te)\b", "je te"), (r"\b(someone|somebody|what|that|it|there|he|she|who)s\b", r"\1's"), (r"\bur\b", "you're"), (r"\bu\b", "you"), (r"\bk?i\b(?= (?:pique|colle|sonne|parle|crie|bipe))", "qui"), (r"\bi?m (?=half|so|starv|tired|asleep|dying)", "i'm "), (r"\bya\b(?= (?:un|une|des|du|de))", "y'a"), (r"\bfait\b(?= chaud| froid)", "fait"), (r"\bits\b(?= (?:hot|cold|so|raining|pouring|freezing|boiling|snowing|windy|loud|dark))", "it's"), (r"\bj(ecris|entends|adore)\b", r"j'\1"), (r"\bl(aspirateur|orage|alarme|odeur)\b", r"l'\1"), (r"\bnan?\b", "non"), (r"\bjai\b", "j'ai"), (r"\bc(est|etait)\b", r"c'\1"))]
def _droit_sms(y):
    for r, z in _SMS: y = r.sub(z, y)
    return y
@lru_cache(64)
def _lisse(m): return " ".join(_droit_sms(cle(m)).replace("-", " ").split())
@lru_cache(64)
def _compte(m_):
    """Combien de mots du message commencent par ces cinq lettres."""
    C = {}
    for w in re.findall(r"[a-z]{3,}", m_): C[w[:5]] = C.get(w[:5], 0)+1
    return C
@lru_cache(4096)
def _vide(x, message): return _juger(x, message)
def vide(*a, **k): return degre(*a, **k) == 2
def degre(x, message="", couvert=None, large=False, trace=None, tenu=None):
    """Voir en tete. Sans texte rendu, la reponse ne depend que du morceau et du message : elle est gardee."""
    return _vide(x, message) if couvert is None and trace is None and not large else _juger(x, message, couvert, large, trace, tenu)
def _juger(x, message="", couvert=None, large=False, trace=None, tenu=None):
    """x ne porte aucun fait. message : tout le message, pour savoir si la chose nommee y sert ailleurs. couvert(mot) : deja dit par le texte rendu. large : message chaotique, un mot inconnu n'est pas un fait."""
    y = " ".join(cle(x).replace("-", " ").split()).strip(" ,.;:!?…"); A, V = _vides()
    if not y or len(y) > 220: return 0
    y = y0 = _droit_sms(y)
    if len(y.split()) > 1 or large: y = re.sub(r"[a-z]{4,}", lambda m: droit(m[0]), y)
    if ORDRE.search(y) or DEMANDE.match(y) or _silence(y): return 0
    m_ = _lisse(message) if message else y; vu = 0
    doute = bool(message) and _adresse(m_) and not _coupure(y0, m_, large)                     # peut-etre le contenu du message a ecrire : on ne tait que l'argot et les tournures
    if message and not doute and (p := passant(y0, m_)): return p
    if message and frappe(y0, m_): return 2 if re.search(r"\b(?:sorry|sry|dsl|desolee?|pardon|excuse\w*|ignore\w*|forgive|never ?mind|dont mind|don't mind)\b", y0) else 1
    if message and not doute and _SOUPIR.search(y0) and len(y0.split()) > 3 and not re.search(r"\d|\?|\b(?:pas|sans|not|no|without|don'?t|never|jamais)\b", y0) and not (_CORPS.search(y0) or _REQUETE.search(y0) or _CHRONIQUE.search(y0) or _ANAPHORE.match(y0)): peut_ = .5
    else: peut_ = 0                                                                        # un soupir dans la phrase meme : l'IA relit avant de montrer
    if message and not doute and len(y0.split()) < 7 and (_MERCI.fullmatch(y0) or _POUR.fullmatch(y0) and re.search(r"\b(?:merci|thanks?|thank you|thx)(?: \w+)?$", m_[:max(0, m_.find(y0))].rstrip())): return 2      # « merci pour hier ! » : le remerciement, dont la carte ne laisse que « pour hier »
    if y0 in ("back", "re", "im back", "i'm back", "me revoila", "de retour") and re.search(rf"\b{_NET}\b", m_[max(0, m_.rfind(y0)-40):max(0, m_.rfind(y0))]): return 2      # « brb door... back »
    if all(w in _OUVRE for w in y0.split()) and any(w in _SALUT for w in y0.split()): return 2
    reel = []                                                                              # une chose de la piece, un proche, un geste : cela existe, donc cela peut compter
    y = re.sub(r"[a-z]+(?:'[a-z]+)?", lambda m: m[0] if m[0] not in A and not (large and _etranger(m[0])) or m[0] in V or m[0] in DIRE or m[0] in JUGE or m[0] in ("bro", "sis", "ill", "mate", "coloc", "chut", "brb", "omw", "tel", "chui", "imma") else " ", y); y = " ".join(y.split())      # l'argot seme au milieu ne coupe plus les tournures
    if len(REDIT_VERBE.findall(y)) and REDIT.search(y): y = REDIT.sub(" fois ", y); vu += 1
    def ote(r, y):
        nonlocal vu
        def f(m):
            nonlocal vu
            G = m.groupdict(); o = G.get("o") or G.get("o2") or G.get("g")
            if o and len(o) > 2 and o not in ("there", "here", "ici") and (_compte(m_).get(o[:5], 0) > 1 or couvert and couvert(o)) or o and r is MAISON and FICTION.search(m_) or r is MAISON and _suite(y0, m_): return m[0]      # le chien sert ailleurs : c'est le sujet. « ferme les volets, sors le chien, brosse les dents » : une suite d'etapes
            vu += 1; r in (COUPE, MAISON, MOI) and reel.append(1); return " | "
        return r.sub(f, y)
    for r in (IA_, TOURNURE) if doute else (IA_, TOURNURE, COUPE, MAISON, MOI, HUMEUR): y = ote(r, y)
    if re.search(r"\d", y) or re.search(r"\b(?:pas d(?:e |')|sans|aucune?|no|without|zero|plus d(?:e |')|jamais de) ?(?!que\b|pouvoir\b)[a-z]{3,}", y) and not (large and couvert): return 0      # « pas de gros mots » : un refus dit toujours quelque chose
    if reel and _net(y0, m_): y = re.sub(r"(?<=\|) +([a-z]{3,})\W*$", lambda m: "" if m[1] in PRENOMS and _compte(m_).get(m[1][:5], 0) < 2 else m[0], y)      # « attends, ferme la porte Leo » : c'est a lui qu'on parle
    M = re.findall(r"[a-z]{3,}", y); juge = bool(JUGE_ANCRE.search(y) and (JUGE_SUR.search(y) or large and sum(w in JUGE for w in M) > 1)) and not re.search(r"\b(?:remerci\w*|felicit\w*|thank|congrat\w*|avis|review|critique)\b", m_.replace(y, " ")); peut = juge and doute                                                            # « hier t'as gere » dans une demande de sms : un compliment a l'IA, ou le contenu du sms ?
    reste = []
    for w in M:
        if w in DIRE or juge and w in JUGE: vu += 1; continue
        if w in V or w in A or w in AUXI or couvert and couvert(w): continue
        if w not in _JOUR and w not in PRENOMS and not connu(w) and (large or len(w) < 4) or large and len(w) < 4 and w not in _JOUR: continue
        reste.append(w)
    if trace is not None: trace.append((y, vu, juge, reste))
    sur = .5 if peut else 2 if not reel or _net(y0, m_) and not _CORPS.search(y0) else 1
    if not reste: return sur if vu > 0 else peut_
    if large and re.search(rf"\b(?:{_GESTE})\b", y) and any(re.fullmatch(rf"{_MAISON}|{_BETE}", w) for w in reste): vu += 1
    if large and vu and all(re.fullmatch(rf"{_MAISON}|{_BETE}|{_GENS}|{_GESTE}", w) and _compte(m_).get(w[:5], 0) < 2 for w in reste) and not FICTION.search(m_) and not _suite(y0, m_): return min(sur, 2 if _net(y0, m_) else 1)      # « je voulais te dire un truc, cut le chien »
    if large and len(reste) == 1 and vu > 1 and reste[0] not in _JOUR and reste[0] not in PRENOMS and tenu and not tenu(reste[0]): return min(sur, 1)      # un mot seme au milieu de rien
    if large and len(reste) == 1 and vu > 1 and len(M) > 4 and reste[0] not in _JOUR and any(proche(reste[0], z) for z in (JUGE if juge else ())or DIRE): return sur      # « ca fiat mille fois » : un mot qui existe, mais tape a la place d'un autre
    return peut_
