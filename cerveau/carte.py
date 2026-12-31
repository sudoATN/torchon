"""La carte du message : decouper(msg, lang) rend la liste, dans l'ordre, des morceaux de sens, sans rien perdre ni recouvrir. Aucune IA, aucune correction : seulement de la lecture.
Une unite : {'id','type','texte','debut','fin','faits','statut','lie'} ; texte == msg[debut:fin], toujours.
  type    demande, contrainte (les conditions « si... » en font partie), interdit, fait (porte une valeur, ou un texte fourni, une liste), contexte, raison, secret, aparte, remplissage, recapitulatif.
          « secret » est le CONTENU a taire ; la phrase « ca tu le dis pas » est un interdit lie a ce contenu. « dis pas que je suis malade » porte les deux : secret.
  faits   des textes (Fait est un str) avec .nature, .forme (valeur normalisee : 1 850 -> 1850, 17h15 -> 17:15), .debut, .fin ; f['nature'] marche aussi. Une valeur corrigee ensuite (« 15 euh non 18 ») n'y est plus.
  statut  garde ; abandonne (demande surement annulee ou remplacee) ; incertain (« a voir », « maybe », rature floue).
  lie     l'unite dont celle-ci depend ; pour une rature (« laisse tomber »), l'unite qu'elle vise.
On coupe a la ponctuation forte ; a une virgule seulement si une nouvelle proposition commence ; sans ponctuation, devant un mot qui ouvre une proposition quand la precedente est complete. Dans le doute on ne coupe pas."""
import re, sqlite3, sys
from functools import lru_cache
from pathlib import Path
_ICI = Path(__file__).resolve().parent; _CERVEAU = _ICI if (_ICI/"revision.py").exists() else _ICI.parent/"patois"/"cerveau"
if str(_CERVEAU) not in sys.path: sys.path.append(str(_CERVEAU))                                             # a l'atelier ; une fois installe, les modules sont a cote
from revision import cle, FAMILLE, DICO                                                                      # cle : sans accents, meme longueur que le texte
import nombres as N
E = lambda s: frozenset(s.split())

# ---------- les mots qui portent la structure ----------
SUJ_FR = E("je j' tu il elle on nous vous ils elles c' ca cela c cest ya ct"); SUJ_EN = E("i he she we they you it it's i'm im i've ive i'll i'd he's she's we're we've we'll they're they've you're there's that's thats there theres u hes shes youre theyre")
SMS = re.compile(r"j(?:[bcdfgklmnpqrstvxz][a-z]+|ai|etais|avais|aimerais|aime|arrive|ecris)$")                # « jveux », « jai », « jsuis » : sujet et verbe en un mot
CLIT = E("ne n' me m' te t' se s' le la l' les lui leur y en nous vous"); DET = E("le la l' les un une des du de d' mon ma mes ton ta tes son sa ses notre nos votre vos leur leurs ce cet cette ces au aux the a an my your his her its our their this that these those some any every each chaque quel quelle quelques plusieurs aucun aucune no")
PREP = E("a de d' en par pour sur sous dans avec sans chez entre vers contre depuis pendant avant apres jusque jusqu' à to till til of in on at by for with without from into about over under between after before until than comme like as via per")
SUB = E("que qu' qui quoi dont où quand lorsque lorsqu' comment pourquoi combien si s' comme puisque puisqu' that which who whom whose what when where why how whatever whoever whenever wherever if whether while because cause cuz unless than as")
CONJ = E("et ou ni mais donc car puis and or nor but so then plus")
AUX = E("""suis es est sommes etes sont etait etais etaient sera serait soit ai as avons avez ont avait avais aura aurait vais vas va allons allez vont veux veut voulez veulent voudrais voudrait peux peut pouvez peuvent pourrait pourrais dois doit devez doivent devrait faut faudrait
fais fait faites font sais sait savez marche marchent arrive arrivent veulent aime aimerais pense crois trouve tourne coute reste restent commence manque bosse plante bug bugge plait mange mangent dit dis mis prend prends viens vient viennent peu ya ct cest
am is are was were be been has have had do does did can could will would should must might may isn't aren't wasn't doesn't don't dont didn't can't cant won't wont i'm im i've ive i'll i'd it's he's she's we're we've they're you're that's thats there's theres need needs want wants got get gets keeps works work crashes looks sounds costs fails says said think know hate love like start starts gonna wanna goes went came made broke breaks happens""")
IMP_FR = E("""prevois previens recommence fais mets ecris redige ajoute rajoute enleve retire supprime corrige traduis donne explique trouve cherche propose dis montre aide prepare cree genere resume reformule change remplace garde laisse evite utilise prends envoie verifie regarde compare liste classe trie calcule organise planifie arrete commence refais relis decale annule
reserve commande rappelle repare invente imagine raconte conseille parle oublie demande vouvoie tutoie bloque separe coupe raccourcis rallonge simplifie optimise code teste lance installe ouvre ferme copie colle sors rends cite reponds pose precise passe automatise insiste termine finis vise baisse monte augmente reduis affiche cache range fusionne vire previens renomme mentionne touche invite limite reste sois modifie degage bosse decris recommande signe adapte
corrigez faites mettez ecrivez dites traduisez prenez envoyez repondez soyez rendez reduisez""") | {"fzis", "ecrit"}
IMP_FR |= {"dmande", "rajout", "mention", "ecri", "met", "fai", "repon", "repond"}; IMP_FR |= {m+"z" for m in IMP_FR if m.endswith("e")}
IMP_EN = E("""stay warn make write add remove delete fix give tell show explain keep use put change create build find check draft translate rewrite summarize summarise help turn set move push send ask list compare convert calculate plan design suggest cut stop leave avoid skip drop open end start run test close include mention format sort replace rename refactor debug review
proofread shorten let get do pick choose describe generate organize organise schedule book call focus limit act pretend imagine look search read respond reply answer don't dont never please pls plz gimme lemme simplify polish improve update merge split highlight remind lmk invent compose arrange prepare outline brainstorm compile analyze analyse estimate rank paraphrase rephrase reword sketch""")
IMP = IMP_FR | IMP_EN
APRES_IMP = DET | E("moi toi lui leur nous vous les me him her them us it that this sure pas plus jamais not juste just aussi also en y bien quand only all both everything tout tous toutes deux trois two three one more plutot rien up down") | {"¤"}
ASK = re.compile(r"(?:sais|sait|savoir|dis|dit|dire|dites|explique\w*|d?e?mande\w*|ask\w*|voir|vois|regarde\w*|verifie\w*|montre\w*|comprend\w*|moi|lui|leur|nous|know|tell|ask|see|check|show|explain|wonder\w*|understand|figure|out|sure|me|him|her|them|idk|jsp|matter|remember|decide\w*|sur|depend\w*|depends|meme|comme|even|only|as|pas|not|what|et|and|or|ou|just|juste)$")
FILL = E("""euh heu hum hmm bah ben beh bon bref voila alors ok okay oki okok d'accord ouais oui ouaip salut salu slt bonjour bonsoir coucou hello hey hi yo yep yeah yes well um uh uhm erm like so anyway anyways right alright cool super merci thanks thx mdr ptdr lol lmao xd haha hahaha jpp genre quoi hein tiens dis donc du coup en fait enfin
bro dude man mec frere frr gros chat wesh ah oh ooh ohh eh oups oops sinon stp svp please pls plz stv sorry pardon desole listen look basically literally actually sympa ma jolie d'avance avance beaucoup very much guys gars les team voyons ohlala putain purée god my omg wtf damn bruh fr ngl tbh now maintenant et and unrelated""")
FILL_PHRASE = re.compile(r"(?:tu vois|tu sais|you know|you see|i mean|je veux dire|ce que je veux dire|i (?:think|guess|believe|suppose)|je (?:crois|pense|suppose)|j(?:pense|crois)|si tu vois ce que je veux dire|if you know what i mean|comment dire|je sais pas trop|how do i (?:say|put) (?:this|it)|let me think|laisse(?:z)? moi reflechir|merci d'avance|thanks in advance|thank you(?: so much)?|merci beaucoup|bonne journee|a plus|cheers|enfin bref|okay so|ok so|du coup|en fait|genre|voila voila|je crois que c'est tout|c'est tout|that's (?:it|all)|et voila|there you go|okay i don't even know where to start|i don't even know where to start|je sais pas par ou commencer)$")
APARTE = re.compile(r"(?:no|yes|ok|okay|not now|later|coming|yeah|non|oui|ouais) (?:mom|mum|dad|maman|papa)\b.*|(?:maman|papa|cherie?|mum|mom|dad|honey|babe)\b.{0,60}\b(?:live|appel|occupe|arrive|minute|stream|call|busy|coming|moment|je|j'|i'm)\b|(?:attends?|attendez|hold on|wait|hang on)(?: (?:2|deux|une|1|a|one|two)? ?(?:sec\w*|min\w*|moment|instant|second))|(?:deux|2|une|1|one|two|a) (?:sec|secs|secondes?|seconds?|minutes?)$|(?:j'arrive|one sec|brb|be right back|i'm coming|(?:i'm|je suis|jsuis) (?:on (?:a )?(?:call|live|stream)|en (?:live|stream|appel)).{0,20}|ta gueule|shut up)(?: (?:maman|mum|mom|chat|papa|dad))?$|chat (?:calm|chill|stop|relax|he|she|please|be|you|what|is|arrete|calme|du calme)\b.*|(?:thank you|thanks|merci) (?!for|pour|d|to|de)\w+(?: \w+)?$|(?:le chat|le chien|the dog|the cat),? (?:descends|degage|arrete|get down|stop).*|(?:descends|degage|pousse[- ]toi|get down|get off)(?: de la| du .{1,15}| the .{1,15})?$|on sonne.{0,20}$|someone's at the door$")

# ---------- les sens, reconnus au debut du morceau ----------
_TETE = r"(?:(?:et|and|mais|but|puis|then|also|aussi|donc|so|alors|ok|okay|bon|oh|ah|please|pls|plz|stp|svp|sinon|juste|just|maintenant|now|d'abord|first|ensuite|enfin|en plus|en vrai|du coup|genre|bref|par contre|though|well|yeah|ouais|oui|yo|bro|euh|um|uh|hey|salut|slt|bonjour|voila|que|qu'|pour (?:le |la |les )?\d+|for \d+|\d+ ?[).:-]|[-*•]|like|dude|frere|mec|unrelated|autre chose|rien a voir|other thing|surtout|especially|importantly|important ?:|actually|en fait|finalement|apres(?= (?:tu|vous|fais|donne|ecris|mets|propose|on|il faut|faut|demande)\b))[ ,:]*(?<![a-z](?=[a-z])))*"
_r = lambda s: re.compile(_TETE+r"(?:"+s+r")")
CONDITION = _r(r"si (?!possible|tu veux$|besoin$|bien que)|s'(?:il|ils)\b(?! (?:te|vous) plait)|if (?!possible|you can$|you want$)|unless|sauf (?:si|quand|que|pour|les?|la)|except (?:if|when|for)|a moins que|a condition que|en cas d|au cas ou|in case|as long as|tant que|provided|only if|seulement si|uniquement si")
RAISON = _r(r"(?:en vrai )?c'est (?:juste )?(?:parce|pcq|pour ca)|parce qu|pcq|psk|parceque|vu qu|puisqu|car (?!s\b|is|was)|because|cuz|coz|cause (?:i|he|she|we|they|it|the|my)\b|it's (?:just )?(?:because|cuz)|given that|etant donne|comme (?:je|j'|il|elle|on|nous|ils|c'|ca|mon|ma|la|le|les)\b|since (?:i|he|she|we|they|it|the|my|every\w+|no ?\w+|people|most|all)\b(?! (?:was|were))|sinon (?:il|elle|je|on|ca|c')|otherwise")
_VPAS = r"(?:pas|plus|jamais|rien|aucune?s?)"
_o2 = "|".join("monday tuesday wednesday thursday friday saturday sunday tomorrow today tonight".split())
INTERDIT = _r(rf"(?:ne |n'|me |m'|te |y |lui |leur )*(?:{'|'.join(sorted(IMP_FR, key=len, reverse=True))})(?:[- ](?:moi|lui|leur|le|la|les|y|en|toi|nous|vous|surtout))*,? (?:surtout )?(?:pas|jamais|rien|aucune?s?)\b(?! (?:mal|que |d'autres?\b))|(?:ne|n') ?(?:\w+ )?(?:\w+)(?:[ez]|s)? (?:surtout )?(?:pas|jamais)\b|pas (?:de |d'|du |question|un mot|une |un |la peine)|surtout pas|sans |without |aucune? |jamais |zero |(?:{'|'.join(sorted(IMP_EN, key=len, reverse=True))})(?: \w+)? nothing\b|(?!there|is\b|was\b|mean|say|know|got\b|ha[sd]\b|have\b|almost|next|absolutely|it|i\b|he\b|she\b|we\b|they\b|you\b)[a-z]+ nothing\b|nothing (?!to\b|is\b|was|but|else|new|more|happen|work|serious|much|about|in\b)|rien (?:de |d')(?!grave|special|mechant|bien|neuf|nouveau|plus|tout)|no (?!make|sorry|pardon|way|thanks|thank|really|matter|doubt|later|earlier|less|fewer|more than|worry|hang|hold|mom|mum|dad|{_o2}|\d|left|right|scratch|idea|problem|worries|one|body|clue|need|wait|it|i\b|that|this|the\b|he|she|we|they|not|no\b|actually|rush|longer|but|and|just)|don'?t\b|do not|never\b|not? (?:a|any)\b|avoid|evite[zr]?|arrete[zr]? (?:de|d')|stop (?=[a-z]+ing)|(?:il )?(?:ne )?faut (?:surtout )?(?:pas|jamais)\b|(?:je|j') ?(?:ne |n')?(?:veux|voudrais|aimerais) (?:surtout )?(?:pas|plus|aucun)|jveux pas|i (?:do not|don'?t) want|i'd rather not (?=\\w)|(?:il|elle|ils) (?:ne |n')?veu(?:t|lent) pas qu|please (?:don'?t|do not|never|no)|(?:he|she|they) (?:don'?t|doesn'?t) want|(?:\w+ ){{0,3}}on y touche (?:pas|plus)|(?:\w+ ){{0,4}}tu (?:y |le |la |les |lui )?(?:touches|changes|modifies|mets|fais|supprimes|enleves|parles|utilises|ajoutes) (?:surtout )?(?:pas|a rien)\b|(?:(?!personne|nobody)\w+ ){{1,4}}(?:ne )?(?:doi(?:t|vent)|must|should) (?:not|pas|jamais|never)\b|interdi|hors de question|must ?n[o']t|can'?t (?:have|contain|include)")
_Q = r"(?:est[- ]ce que?|est[- ]ce qu'|comment|pourquoi|pq|combien|quel(?:le)?s?|c(?:'est|est)? (?:quoi|quel\w*|quand|ou|qui|combien)|qu'est|qu'en|quoi|ou (?:est|sont|trouver|je)|qui (?:est|a|peut)|quand (?:est|faut|dois)|how|why|what'?s?|whats|when'?s?(?= the| is| do| did| will| should)|whens|where'?s?|which|who'?s?|is (?:it|there|this|that|the|my)|are (?:there|you|they|these|the)|does|do (?:i|we|you|they)|did|can (?:i|we|you|u|it)|could (?:i|we|you|u)|would (?:you|it)|should (?:i|we)|will (?:it|you|this)|any (?:idea|chance|way)|peut[- ]on|dois[- ]je|puis[- ]je|je (?:peux |dois |fais |faire |vise )+(?:quoi|comment))"
DEMANDE = _r(rf"(?:{'|'.join(sorted(IMP, key=len, reverse=True))})\b(?!')|{_Q}\b|(?:je |j')(?:(?:me demande|veux|veu|voudrais|aimerais|souhaite\w*|cherche|ai besoin|galere)|aurais (?:\w+ )?(?:besoin|voulu|aime)|aurai besoin)|j(?:veux|veu|voudrais|aimerais|cherche|aurais besoin)\b|i could (?:really )?use\b|jai besoin|(?:il )?(?:m'en |me |m'|nous |t')?(?:faut|faudrait)\b|(?:est-ce que )?(?:tu|vous|t) (?:me |m'|nous |pe?u?x? )?(?:peu[xt]?|pourrais|pourriez|pouvez|px|saurais|as une idee|sais)\b|(?:peux|pourrais|pouvez|pourriez|saurais)[- ](?:tu|vous)|(?:i|we) (?:really |just |also |still )?(?:need|want|wanna|would like|am looking|have to|gotta)\b|i'd (?:like|love)|i'm looking|looking for|need(?:s|ed)?\b|on (?:fait|veut|voudrait|aimerait)|we're doing|(?:une? )?idees? (?:de|pour)|besoin d|(?:tu|you) (?:me |m'|nous |lui |leur |y |en |just |juste )*(?:dis|tell|make|write|fais|mets|donnes|{'|'.join(sorted((m+'s' for m in IMP_FR if m.endswith('e')), key=len, reverse=True))})\b|dis[- ]|the .{{2,30}} (?:needs?|has) to\b|let's|faut que (?:tu|vous|ca|je)")
QUESTION = re.compile(r"\?\s*$|\b(?:ou (?:pas|non)|or not|or what|(?:c'est )?quoi|n'est-ce pas|jfais quoi|hein)\s*[?.!]*$")
_MESURE = r"(?:lignes?|mots?|pages?|phrases?|minutes?|min|secondes?|sec|caracteres?|paragraphes?|points?|lines?|words?|sentences?|seconds?|characters?|paragraphs?|hours?|heures?|euros?|€|francs?|chf|dollars?|quid|balles|signes|slides?|questions?|exemples?|examples?|items?|jours?|days?|options?)"
_NB = "|".join(sorted(w for w in N.FR.keys() | N.EN.keys() if w not in ("a", "un", "une", "zero")))
CONTRAINTE = _r(rf"(?:garde[zr]?|laisse[zr]?|vouvoie\w*|tutoie\w*|limite|reste[zr]?|utilise[zr]?|insiste|sois|soyez|keep|leave|use|limit|stay|stick|focus|be|act|respecte|que (?:ce )?soit)\b(?! tomber)|(?:en |in )?(?:max\w*|minimum|mini|au moins|au plus|at (?:least|most)|moins de|plus de|under|less than|more than|no more than|up to|pas plus|environ|about|entre)\b.{{0,12}}\d|\d+(?:[ -]\d+)? ?{_MESURE}\b.{{0,25}}$|(?:about |around |environ |just |juste |only |genre |like )?(?:{_NB}) {_MESURE}\b.{{0,25}}$|(?:une?|an?|one) {_MESURE} (?:par|per|max\w*|chacune?|each|pas plus|top)\b|(?:le |un |the |a )?(?:ton|tone|style|format|budget|langue|couleur|taille)\b|en (?:anglais|francais|allemand|espagnol|gras|majuscules?|python|javascript|markdown|un|deux|trois|\d+)\b|in (?:english|french|german|spanish|markdown|python|a |one|two|three|\d+)\b|(?:classe|trie)(?! (?:le|la|les|ces|mes|tout|toutes|nos)\b)|sorted|ranked|par ordre|(?:il )?faut que (?:ce|c'|ca|le|la|les|l'|mon|ma)\b|(?:ca|ce|il|elle|it|they|that|this|he|she|the (?:\w+ ){{1,3}}|l[ea]s? (?:\w+ ){{1,3}}) ?(?:ne )?(?:doi(?:t|vent)|must|has to|have to|should|needs? to)\b|not (?:too|tiny|more)|pas (?:trop|plus|moins|forcement|que|seulement|besoin|obligatoirement)\b|plutot|rather|(?:assez |plus |moins |tres |trop )(?!d)\w+$|obligatoire|(?:je|j'|i) (?:ne )?(?:veux|want|voudrais|aimerais|would like|'d like) (?:it |que |qu'|un ton|un style|that )|jveux que|only\b|uniquement|seulement|pour (?:demain|ce soir|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|le \d)|by (?:tomorrow|tonight|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d)|avant (?:demain|ce soir|lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche|le \d)|before (?:tomorrow|monday|friday|the)")
FIN_CONTRAINTE = re.compile(r"\b(?:only|max|maximum|minimum|mini|seulement|uniquement|obligatoirement|ferme|exactement|exactly|pas plus|no more|at most|at least|tops|si possible|if possible)[ .!]*$")
RECAP = _r(r"(?:en resume|pour resumer|resumons|je resume|je recapitule|recap\w*|en gros|au final|to sum up|to recap|in short|so basically|basically|long story short|tl;?dr|so to be clear|to be clear|pour etre clair|bref je veux|donc on (?:dit|part)|en bref)\b")
CITE = re.compile(r"(?:corrige|traduis|traduit|traduisez|corrigez|resume|reformule|ameliore|relis|translate|fix|proofread|correct|rewrite|summari[sz]e|rephrase|repond\w*|reply|explique|explain|analyse|analyze)\b[^.!?;:\n]{0,70}:\s*\n?(?=\s*\S)")

# ---------- ce qu'il faut taire ----------
_ILS = r"(?:qu'(?:il|elle|on|ils)|que (?:\w+ ){1,3})"
TAIRE = re.compile(r"(?!\b(?:ca|cela) (?:ne |n')?(?:(?:me|te|nous|vous|lui|leur) )?(?:dit|met|marque|mentionne|precise|evoque|parle|repete)(?: \w+)? (?:pas|jamais) (?:(?:l[ea]s?|des?|du|une?|mon|ma|mes|ton|ta|tes|son|sa|ses|nos|notre|ce|cette|ces|que|si|ou|quand|comment|combien|pourquoi|a jour)\b|[ldq]'|qu'))\b(?:ca|cela|ce detail|cette partie|c'est) ?,? ?(?:(?:tu|vous|on|surtout|par contre|faut|il faut|je veux pas|ne|n'|l[ea]s?|l'|lui|leur|en|y|t'|en) ?)*(?:dis|dit|dites|disez|dire|ecris|ecrire|mets|met|mettre|mentionne\w*|repete\w*|parle\w*|precise\w*|evoque\w*|marque\w*)(?: \w+)?(?: surtout)? (?:pas|a personne|jamais)\b"
    r"|(?<!ce que )(?<!\bou )(?<!\bdont )\bpersonne (?:au \w+ |a la \w+ |la[- ]bas |chez \w+ )?(?:ne |n')?(?:doit|peut|est cense\w*|dois|a besoin de) (?:le |l'|pas |etre )*(?:savoir|apprendre|au courant)|\bfaut (?:surtout )?(?:pas |que personne )(?:"+_ILS+r" ?)?(?:le |l')?(?:sache\w*|apprenne\w*|savoir)\b|\b(?:garde[zr]?|gardez)[- ](?:le|la|ca|les)(?: ca)? (?:pour (?:toi|nous|vous)|secret|entre nous)|\b(?:ca|c'|ce) ?(?:reste|est) entre (?:nous|toi)"
    r"|\b(?:le|la|l'|n'en|en) ?(?:dis|dites|mentionne|ecris|precise|parle|repete)\w* (?:surtout )?(?:pas|a personne)\b(?! (?:que|qu'|de|d'|du))|\bdis[- ]?(?:le|lui|leur) (?:surtout )?pas(?: ca| ca a \w+)?[ .!]*$|\b(?:dis|mets|ecris|mentionne|precise) (?:surtout )?pas (?:ca|cela)\b(?! (?:de|en|sur|dans|comme))"
    r"|\b(?:don'?t|do not|never|not to|shouldn'?t|but not|without) (?:actually |ever |you )*(?:say|saying|mention\w*|tell\w*(?: \w+)?|include|write|put|repeat|bring(?: up)?|reveal|share|state) (?:him |her |them |anyone |anybody )?(?:about )?(?:that|this|it|any of (?:that|this))(?: part| bit| last (?:part|bit)| up)?(?: (?:to (?:him|her|them|any\w+|my \w+)|(?:in|to) (?:the|my|your|this|that) (?:e-?mail|mail|message|text|letter|post|note|reply|ad|cv|resume|speech|prompt)|at all|anywhere|please|pls|though|tho|ok|obviously|of course|either)\b.*)?[ .!]*$|\bkeep (?:that|this|it)(?: \w+)? (?:between us|to yourself|out of (?:it|the)|quiet|private|secret|hidden)|(?<!what )(?<!that )(?<!which )(?<!things )(?<!where )\b(?:no ?one|nobody) (?:\w+ )?(?:\w+ )?(?:can|should|must|needs to|has to|is supposed to|gets to|is allowed to|may) (?:know|find out)|\bleave (?:that|this|it)(?: part| bit| last bit)? out\b|\b(?:that|this) (?:stays|is) between us|\boff the record|\b(?:faut|doit|dois|devez|veux) (?:surtout )?pas (?:le |l'|en |que ca se )(?:dire|repete\w*|savoir|sache|mentionner|parler|ebruiter)\b(?! (?:que|qu'))|\b(?:don'?t|do not|never) tell (?:anyone|anybody|a soul|no ?one)[ .!]*$|(?<!ce que )\bpersonne (?:ne )?(?:doit|peut) (?:le |l')?(?:apprendre|savoir|decouvrir)|\b(?:le|la) repete[sz]? a personne")
TAIRE_SEUL = re.compile(r"(?<!ce que )\bpersonne [^.!?;,\n]{0,30}?\b(?:savoir|sache|apprenne|apprendre|decouvrir|decouvre) (?:que |qu'|quon |quil |quils |quelle |pour (?!l'instant|le moment)|pourquoi )\w|\b(?:pas|personne|jamais|sans|evite\w*)\b[^.!?;\n]{0,34}?\bsache\w* (?:que |qu'|pour (?!l'instant|le moment))\w|\b(?:dis|dites|parle|parlez|raconte)[- ](?:(?:surtout )?pas )?a personne (?:que |qu'|de |du |d'|pour (?!l'instant|le moment))\w|(?<!what )(?<!that )(?<!which )(?<!things )(?<!where )\b(?:nobody|no ?one)(?: else)? (?:should|can|must|may|needs to|has to|is supposed to|is allowed to) (?:ever )?(?:know|find out|hear|learn|(?:tell|say|mention)(?: him| her| them| to \w+)?) (?:(?:that|about|why|how|where|who|what) (?!(?:it|this|that)\b)\w|(?:i|i'm|im|i've|he|he's|she|she's|we|we're|we've|they|they're)\b \w)|\b(?:ne |n')?(?:lui |leur )?(?:dis|di|dites|precise|mention|mentionne|ecris|ecri|avoue|revele|raconte)(?:[- ](?:lui|leur|a \w+|aux? \w+))? (?:surtout )?pas (?:a \w+ |aux? \w+ )?(?:que |qu'|quon |quil |quelle |qu on |pourquoi )\w|\b(?:don'?t|do not|never) (?:tell|say|mention|reveal|let)(?! me\b)(?: (?:to |the |my |your )?(?:him|her|them|anyone|people|everyone|boss|mum|mom|dad|parents|landlord|client|team|teacher|guy|manager|[a-z]+(?= (?:that|why)\b))){0,2} (?:know )?(?:(?:that|why) (?!(?:write|make|give|send|tell|ask|just|keep|add|find|help|do|and|but|or|so|please)\b)\w|(?:i|i'm|im|he|he's|she|she's|we|we're|they)\b \w)")
# la consigne de silence entiere : dans une dictee sans ponctuation, elle se detache de ce qui la precede et de ce qui la suit
CONSIGNE = re.compile(r"\b(?:(?:mais|et|par contre|surtout|but|and|so) )*(?:(?:ca |cela )?(?:il )?(?:faut|doit) (?:surtout )?pas (?:le |l'|en )(?:dire|repeter|savoir|mentionner|parler)|(?:ca|cela) (?:(?:tu|vous|on|faut) )?(?:(?:le|l'|en|y|lui|leur) ?)*(?:dis|dites|dit|ecris|mets|repetes?|parles?|mentionnes?) (?:surtout )?(?:pas|a personne)|(?:ca )?personne (?:ne )?(?:doit|peut) (?:le |l')?(?:savoir|apprendre|decouvrir)|garde[zr]?[- ](?:ca|le|la) (?:pour (?:toi|nous|vous)|secret|entre nous)|(?:ca|c'|ce) ?(?:reste|est) entre nous|(?:n'en parle|le repete|en parle)[sz]? (?:surtout )?(?:pas|a personne)"
    r"|(?:nobody|no ?one) (?:should|can|must|may|needs? to|has to) (?:ever )?(?:know|find out)|keep (?:that|this|it) (?:between us|to yourself|quiet|private|secret)|(?:don'?t|do not|never) (?:tell|say anything to) (?:anyone|anybody|him|her|them|people)(?: (?:about )?(?:that|this|it)\b)?|(?:don'?t|do not|never) (?:mention|repeat) (?:that|this|it)|(?:that|this) stays between us)(?![\w'])")
# ---------- les retours en arriere ----------
RATURE = re.compile(_TETE+r"(?:non|nan|no|nah|nope|attends?|wait|hold on|ah|oh|oups|oops|sorry|pardon|actually|en fait|finalement|,| )*(?:laisse(?:z)? tomber(?: (?:ca|cette idee|l'idee))?|oublie(?:z)?(?:[- ](?:ca|le|la|les|ce que j'ai dit))|annule(?:z)?[- ](?:ca|le|la|les)|oublie tout|(?:non|en fait|nan) (?:rien|laisse)|scratch (?:that|it)|never ?mind(?: (?:that|it))?|forget (?:it|that|about (?:it|that))|(?:just )?(?:skip|drop|cancel) (?:it|that|that one)|strike that|on (?:oublie|laisse tomber|annule)(?: ca)?|(?:pas|plus) (?:la peine|besoin)|don'?t bother|(?:c'est|cest) (?:bon |plus )?(?:la peine|necessaire)?(?:annule|mort))[ ,.!]*(?:en fait|finalement|actually|then|sorry|pour (?:ca|le moment)|for now|du coup|stp)?[ .!]*$")
LACHE = re.compile(r"(?:^|\b)(?:laisse(?:z)? tomber|oublie(?:z)?|forget(?: about)?|scratch|skip|drop|vire l'idee|on (?:oublie|laisse tomber)|never ?mind) (?:(?:pour|about|on) )?(?:le |la |les |l'|the |my |mon |ma |mes |that |ce |cette |cet )(?P<x>[\w' -]{3,40})")
LACHE_APRES = re.compile(r"\b(?:le |la |les |l'|the |mon |ma |mes |my )(?P<x>[a-z]+(?: [a-z]+)?),? (?:laisse(?:z)? tomber|on (?:laisse tomber|oublie|annule)|oublie(?:z)?|forget it|never ?mind|skip it|drop it|scratch (?:that|it))\b(?! (?:le|la|les|the|mon|ma|mes|my|pas|ce|que)\b)")
_PAS_LACHE = re.compile(r"(?:\b(?:don'?t|do not|never|not|to|you|i|we|they|ne|pas|j'ai|je|tu|on|a|as|que|he|she|can|will|avait|avais|should|must|didn't|il|elle|people|who|qui|always|often|sometimes|usually)|n'|\b(?:j'ai|as|a|avons|avez|ont|avait|avais|aurait|avoir)(?: (?:encore|deja|toujours|aussi|tous|bien|\w+ment)){1,2}) $")
def _laches(z):
    """Les objets laches (« laisse tomber le flyer et l'affiche », « les flashcards laisse tomber ») : [(match, [mots pleins de chaque objet])]. « N'oublie pas », « don't forget the... » disent le contraire."""
    L = []
    for r in (LACHE, LACHE_APRES):
        for m in r.finditer(z):
            if r is LACHE and _PAS_LACHE.search(z[max(0, m.start()-40):m.start()]): continue
            O = [set()]; W = re.findall(r"[a-z']+|\d+", m["x"]); i = 0
            while i < len(W) and i < 9:
                w = W[i]
                if w in ("et", "and") and i+2 < len(W)+1 and i+1 < len(W) and (W[i+1] in DET or W[i+1][:2] == "l'"): O.append(set()); i += 1; continue
                if O[-1] and (w in SUJ_FR or w in SUJ_EN or w in CONJ or w in SUB or w in AUX or w in IMP or FAMILLE.get(w) == "prenom"): break
                w = w[2:] if w[:2] == "l'" else w
                O[-1] |= _pleins("le "+(w[2:] if w[:2] == "l'" else w)); i += 1
            if O := [o | {x+"e" for x in o if len(x) < 7} | {x[:-1] for x in o if x[-1] == "e" and len(x) > 4} for o in O if o]: L.append((m, O))
    return L
_ET = re.compile(r",? (?:et|and|ou|or|plus)(?: (?:also|aussi))? |, ")
def _objets(z):
    """Les bouts coordonnes d'un morceau : « fais l'affiche | et le flyer » -> [(0, 14), (14, 26)]."""
    P = [0]+[m.start()+(1 if z[m.start()] == "," else 0) for m in _ET.finditer(z) if m.start() > 0]+[len(z)]; return list(zip(P, P[1:]))
def _isoler(T, u):
    """Un seul element d'une liste est annule plus loin : on le detache pour ne pas condamner les autres."""
    N = set()
    for m, O in _laches(u):
        for o in O:
            for k in range(len(T)-1, -1, -1):
                a, b = T[k]
                if b > m.start() or not o & _pleins(u[a:b]): continue
                if LACHE.search(u[a:b]): continue
                J = _objets(u[a:b]); d = [j for j, (x, y) in enumerate(J) if o & _pleins(u[a+x:a+y])]
                if d and len(J) > 1 and any(_pleins(u[a+x:a+y]) for j, (x, y) in enumerate(J) if j not in d):
                    x, y = a+J[d[0]][0], a+J[d[-1]][1]; T[k:k+1] = [(p, q) for p, q in ((a, x), (x, y), (y, b)) if q > p and u[p:q].strip(" ,.")]; N |= {x, y}-{a, b}
                break
    return N
REPREND = re.compile(r"\b(?:(?:ou plutot|en fait|finalement|non|enfin|actually|no|wait)[ ,]*)+(?:si|yes|garde(?:z)?|keep|remets|on (?:le |la |les )?garde|put (?:it|that) back)\b")
FORT = re.compile(r"\b(?:ah non|euh non|non attends?|attends? non|enfin non|non en fait|en fait non|non pardon|pardon non|non finalement|no wait|wait no|wait|actually no|no actually|oh no|sorry no|no sorry|scratch that|correction|ah nan|euh nan|oups|je me suis trompe\w*|my bad)\b")
RATE_COURT = re.compile(r"^\W*(?:(?:ah|euh|oh|non|nan|no|nah|nope|attends?|wait|en fait|actually|pardon|sorry|uh|um|oups|oops|enfin|finalement|mais|but|l'inverse|the other way (?:round|around)|le contraire|vice versa|my bad|pas)\W*)+$")
TOURNE = re.compile(r"\b(?:euh|uh|um|non|nan|no|nah|nope|enfin|plutot|finalement|attends?|wait|actually|sorry|pardon|scratch that|i mean|je veux dire|oups|oops|make (?:it|that)|en fait|rather|disons|allez|better|now|maintenant)\b|, bon $|\bmais (?:c'est|bon|en fait)\b")
FLOU = re.compile(r"\b(?:a voir|on verra|peut[- ]etre|ptet|maybe|perhaps|not sure (?:yet|if|about)|j'hesite|je sais pas (?:si|encore)|jsp|i dunno|might|tbd|to be decided|eventuellement|pas (?:encore )?sure?)\b")
VIEUX = re.compile(r"\b(?:(?:je |j')(?:voulais|pensais|comptais|avais (?:prevu|pense)|allais)|jvoulais|jpensais|au debut|a la base|i (?:was going|wanted|was thinking|thought|planned|originally)|at first|initially|originally)\b")

# ---------- les valeurs sures ----------
class Fait(str):
    """La valeur telle qu'ecrite, avec sa nature, sa forme normalisee et sa place dans le message."""
    def __new__(c, valeur, nature, forme, debut, unite=""): s = str.__new__(c, valeur); s.nature, s.forme, s.debut, s.fin, s.unite, s.valeur = nature, forme, debut, debut+len(valeur), unite, valeur; return s
    def __getitem__(s, k): return getattr(s, k) if k in ("nature", "forme", "debut", "fin", "unite", "valeur") else str.__getitem__(s, k)
    def get(s, k, d=None): return getattr(s, k, d)
    def __reduce__(s): return (Fait, (s.valeur, s.nature, s.forme, s.debut, s.unite))
_EXT = "py|pyw|js|ts|tsx|jsx|json|html|css|md|txt|csv|tsv|xlsx?|docx?|pptx?|pdf|png|jpe?g|gif|svg|webp|mp[34]|wav|mov|zip|exe|bat|sh|ps1|lua|cs|cpp|java|php|rb|go|rs|sql|db|ya?ml|toml|ini|env|log|lock|blend|fbx|psd"
_BLOC = re.compile(r"```.*?(?:```|\Z)|~~~.*?(?:~~~|\Z)", re.S)
_LIGNE_CODE = re.compile(r"^\s*(?:(?:def|class|import|from|const|let|var|function|local|public|private|static|return|#include|using|async|export|elif|else:|try:|except|for \(|while \(|if \(|end\b|SELECT|INSERT|UPDATE|CREATE)\b.*[(){};:=*]|[}\])]+[;,)]*\s*$|</?\w+[^>]*>.*|.*[;{]\s*$|\w[\w.\[\]]*\s*[-+*/]?=\s*\S.*|Traceback .*|File \".*|at \S+ ?\(.*|\w*(?:Error|Exception)\b.*:.*|\$ \S.*|[\w.]+\(.*\)\s*;?\s*$|@\w+.*)")
_ACCOLADE = re.compile(r"(?:\b(?:function|const|let|var|def|if|for|while)\b[^{}\n.!?]{0,80})?[\w$]*\([^()\n]{0,80}\)\s*(?:=>\s*)?\{[^{}\n]*(?:\{[^{}\n]*\}[^{}\n]*)*\}+;?|<(\w+)[^<>\n]*>[^<\n]*</\1>|\{\s*\"[^{}\n]*\}")
_CITATION = re.compile(r"«[^»]{1,1500}»|“[^”]{1,1500}”|(?<![\w\"])\"(?=\S)[^\"\n]{1,800}\"(?!\w)")
_CODE = re.compile(r"(?P<lien>https?://[^\s<>»\"]+|www\.[^\s<>»\"]+|(?<![\w@.])[\w-]+(?:\.[\w-]+)*\.(?:com|fr|ch|org|net|io|gg|app|dev|uk|de|eu)\b(?:/[^\s<>»\"]*)?)|(?P<adresse>[\w.+-]+@[\w-]+(?:\.[\w-]+)+|(?<!\w)@\w[\w.]+|(?<![\w&])#[A-Za-z]\w+)"
    rf"|(?P<code>`[^`\n]+`|\b[A-Za-z]:[\\/][^\s,;»\"]+|(?<![\w/])(?:~|\.{{1,2}})?/[\w.-]+(?:/[\w.-]*)+|(?<![\w/])[\w/-]+(?:\.[\w-]+)*\.(?:{_EXT})\b(?!\()|(?<!\w)\.(?:env|gitignore|htaccess)\b|(?<!\w)--[a-z][\w-]+(?:=\S+)?|\b[A-Za-z]\w*(?:_\w+)+\b|\b[a-z]+(?:[A-Z][a-z0-9]+)+\b|\b[A-Za-z_][\w.]*\(\)|\bv\d+(?:\.\d+)+\b|\bHEAD[~^]\d*)")
_JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche"; _DAYS = "monday tuesday wednesday thursday friday saturday sunday"
_MOIS = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre"; _MONTHS = "january february march april may june july august september october november december"
_NUM = {w: str(i) for L in (_MOIS, _MONTHS) for i, w in enumerate(L.split(), 1)}; _JN = {w: str(i) for L in (_JOURS, _DAYS) for i, w in enumerate(L.split(), 1)}
_o = lambda s: "(?:"+"|".join(s.split())+")"
_DATE = re.compile(rf"\b(?:(?:{_o(_JOURS+' '+_DAYS)}),? )?(?:(?:le|the) )?(?P<j>\d{{1,2}})(?:er|st|nd|rd|th)?(?: of)? (?P<m>{_o(_MOIS+' '+_MONTHS)})(?: (?P<a>(?:19|20)\d\d))?\b|\b(?P<m2>{_o(_MONTHS)}) (?P<j2>\d{{1,2}})(?:st|nd|rd|th)?\b(?! ?(?:h\b|:|%|€|(?:am|pm|euros?|people|personnes|ans)\b))|(?<![\d/.])(?P<n>\d{{1,2}}/\d{{1,2}}(?:/\d{{2,4}})?|\d{{1,2}}[.-]\d{{1,2}}[.-](?:19|20)\d\d)(?![\d/])"
    rf"|\b(?P<w>{_o(_JOURS+' '+_DAYS)})s?\b|\b(?P<m3>{_o('janvier fevrier avril juin juillet aout septembre octobre novembre decembre january february april june july august september october november december')})\b|\b(?:en|debut|fin|mi|in|by|since|depuis|late|early|until|for)[ -](?P<m4>mars|mai|march|may)\b|\b(?P<q>apres[- ]demain|demain|hier|tomorrow|yesterday|aujourd'hui|today|ce soir|tonight)\b|\b(?:du|le|the|au) (?P<d>[1-9]|[12]\d|3[01])(?:er|st|nd|rd|th)?\b(?! ?(?:h\b|h?\d|:|%|€|euros?|{_o(_MOIS+' '+_MONTHS)}|[a-z]{{4,}}s\b))")
_JOUR_MOIS = re.compile(r"\b(?P<j>\d{1,2}) (?P<m>[a-z]{4,10})\b|\b(?P<m2>[a-z]{4,10}) (?P<j2>\d{1,2})\b(?! ?(?:h\b|:|%|€|[a-z]+s\b))")
def _mois_proche(w):
    """Le mois dont w est une faute de frappe : une lettre oubliee, ajoutee, changee, ou deux lettres inversees. Jamais un vrai mot du dictionnaire."""
    if _nat(w): return None
    for x in _NUM:
        if len(x) < 4 or abs(len(x)-len(w)) > 1: continue
        i = next((k for k, (p, q) in enumerate(zip(x, w)) if p != q), min(len(x), len(w))); p, q = x[i:], w[i:]
        if p[1:] == q or p == q[1:] or p[1:] == q[1:] or p[:2] == q[:2][::-1] and p[2:] == q[2:]: return x
_HEURE = re.compile(r"(?<![\w.,:/])(?P<h>\d{1,2})(?: ?h ?| ?: ?| heures? )(?P<n>\d{2})(?![\w:/]|[.,]\d)(?: ?(?P<p>[ap])\.?m\b)?|(?<![\w.,:])(?P<h2>\d{1,2})(?: ?(?:h|heures?|o'?clock)\b| ?(?P<p2>[ap])\.?m\b)|\b(?P<z>midi|minuit|noon|midnight)\b(?<!apres-midi)")
_CHIF = re.compile(r"(?<![a-z\d_])(?<!\d[.,:])(?P<v>\d{1,3}(?:[ \u00a0\u202f.'’]\d{3})+(?![\d])|\d+(?:[.,]\d+)?)(?P<k> ?k\b|(?: |-)(?:mille|thousand|millions?|milliards?|billions?)\b)?(?P<u> ?(?:€|\$|£|%|°c?|euros?\b|eur\b|balles\b|francs?\b|chf\b|dollars?\b|bucks\b|quid\b|pounds?\b|usd\b|gbp\b))?")
_ARGENT = re.compile(r"€|\$|£|eur|balles|franc|chf|dollar|buck|quid|pound|usd|gbp")
_PAS_NOM = E("i i'm i've i'd i'll ok oui non yes no je j' tu il on ca et mais the a an stp svp merci bon alors donc aussi please pls lol mdr omg wtf hey salut bonjour slt hello monsieur madame mr mrs ms dr pdf ia ai pc tv qr sms faq cv wifi internet max urgent")
_CAP = re.compile(r"(?<![\w'’.-])(?:[LlDdJjMmTtSsCcNn]['’]|[Qq]u['’])?(?P<n>[A-ZÀ-Ý][\wÀ-ÿ+#]*(?:-[A-ZÀ-Ý]?[\wÀ-ÿ]+)*)")

# ---------- les dictionnaires : une seule question par message, gardee en memoire ----------
_NAT = {}
@lru_cache(4)
def _base(l): f = DICO/(l+".db"); return sqlite3.connect(f.as_uri()+"?mode=ro", uri=True, check_same_thread=False) if f.exists() else None
def _charger(M):
    if len(_NAT) > 40000: _NAT.clear()
    Q = sorted(set(M)-_NAT.keys())
    for x in Q: _NAT[x] = frozenset()
    for l in ("fr", "en"):
        b = _base(l)
        for i in range(0, len(Q) if b else 0, 400):
            z = Q[i:i+400]
            for k, n in set(b.execute("select cle,nature from m where cle in (%s)" % ",".join("?"*len(z)), z)): _NAT[k] |= {(l, str(n)[:4])}
def _nat(m):
    if m not in _NAT: _charger([m])
    return _NAT[m]

_OUTILS = DET | PREP | SUB | CONJ | AUX | SUJ_FR | SUJ_EN | FILL | IMP | E("not pas in all only very never jamais")
_ANG = re.compile(r"\b(?:the|an|is|are|to|of|for|and|in|my|it|i|you|with|that|this|at|we|he|she|they|his|her|don't|per|level|by)\b"); _FRA = re.compile(r"\b(?:le|la|les|un|une|des|de|du|est|et|pour|dans|mon|ma|je|il|elle|tu|pas|plus|mais|avec|qui|en|sur|au|ce|sera)\b|[ldjcnsq]'")
def _anglais(u, i): z = u[max(0, i-50):i+50]; return len(_ANG.findall(z)) > len(_FRA.findall(z))
def _pluriel(u, m):
    """« trois idees », « two titles », « two of them » : un compte, si un nom au pluriel suit et qu'aucun article ne precede (« les deux »)."""
    s = re.match(r" ([a-z]{3,}[sx]|of (?:them|us|these|those|you))\b", u[m.end():])
    return bool(s) and not re.search(r"\b(?:les|des|ces|mes|tes|nos|vos|tous|toutes|the|these|those|my|your|all|une|one|ou|or) $", u[:m.start()]) and s[1] not in ("things", "choses", "trucs", "secs", "plus", "fois", "was", "pas") and (s[1][:3] == "of " or any(x == "noun" for y in (s[1], s[1][:-1]) for _, x in _nat(y)))
_HEURE_EN = re.compile(r"\b(?P<h>one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)[ -](?P<n>fifteen|thirty|forty[- ]five)(?: (?P<p>[ap])\.?m\b)?(?! ?(?:people|euros?|dollars?|bucks|pounds?|percent|minutes?|guests?|words?|%))")
def faits(msg, u=None):
    """Toutes les valeurs sures d'un texte, dans l'ordre, sans recouvrement."""
    u = u or cle(msg); L = []; pris = bytearray(len(u)+1)
    def pose(i, j, nature, forme, unite=""):
        while i < j and msg[i] in " \u00a0": i += 1
        if i >= j or any(pris[i:j]): return
        pris[i:j] = b"\1"*(j-i); L.append(Fait(msg[i:j], nature, forme, i, unite))
    for m in _BLOC.finditer(msg): pose(*m.span(), "code", m[0].strip("`~\n "))
    for m in _CODE.finditer(msg):
        v = m[0].rstrip(".,;:!?)…»'")
        if m.lastgroup == "lien" and "/" not in v and not v.startswith("www") and v.count(".") == 1 and len(v.split(".")[0]) < 3 or re.fullmatch(r"[\d/.-]+", v) or m.lastgroup == "code" and v[0] in "/~." and " " in v: continue
        pose(m.start(), m.start()+len(v), {"lien": "lien", "adresse": "lien"}.get(m.lastgroup, "code"), v)
    for m in _JOUR_MOIS.finditer(u):                                                                         # « le 25 julilet », « ocobre 5 » : un mois mal tape reste une date
        w = m["m"] or m["m2"]; j = m["j"] or m["j2"]
        if w not in _NUM and int(j) < 32 and (x := _mois_proche(w)): pose(*m.span(), "date", f"{j}/{_NUM[x]}")
    for m in _DATE.finditer(u):
        g = m.lastgroup; i, j = m.span()
        if m["d"] and re.match(r" (?:premiers?|derniers?|autres|first|last|other|best|main)", u[j:]): continue
        f = f"{m['j']}/{_NUM[m['m']]}" if m["j"] else f"{m['j2']}/{_NUM[m['m2']]}" if m["j2"] else m["n"] or m["w"] and "j"+_JN[m["w"]] or (m["m3"] or m["m4"]) and "m"+_NUM[m["m3"] or m["m4"]] or m["q"] or m["d"]
        if m["m4"]: i = m.start("m4")
        if m["d"]: i = m.start("d")
        if u[i:i+3] in ("le ", "the")[:1] or u[i:i+4] == "the ": i = u.index(" ", i)+1
        pose(i, j, "date", f)
    for m in _HEURE.finditer(u):
        if m["z"]: pose(*m.span(), "heure", "12:00" if m["z"] in ("midi", "noon") else "0:00"); continue
        h = int(m["h"] or m["h2"]); p = m["p"] or m["p2"]
        if h > 24 or int(m["n"] or 0) > 59: continue
        duree = not p and not m["n"] and (h > 24 or not re.search(r"\b(?:a|vers|des|avant|apres|jusqu'a|at|entre|et|de) (?:environ )?$", u[:m.start()]) or re.search(r"\b(?:moins|plus|environ|bout) (?:de |d')?$", u[:m.start()]))
        if duree and h < 24 and not re.search(r"\b(?:en|pendant|durant|dure|duree|dans|de|for|genre|seul|environ|fait|encore) $", u[:m.start()]) and (h > 12 or re.search(r"(?:di|day|manche|matin|soir|demain|midi|aprem) $", u[:m.start()])): duree = False
        if duree: pose(*m.span(), "nombre", str(h), "h")
        else: pose(*m.span(), "heure", f"{h+12 if p == 'p' and h < 12 else h}:{m['n'] or '00'}")
    for m in _HEURE_EN.finditer(u):                                                                           # « from six thirty to eleven »
        if m["p"] or re.search(r"\b(?:at|from|to|till|til|until|by|around|before|after|wait|no|sorry|about) $", u[:m.start()]): h = N.EN[m["h"]]; pose(*m.span(), "heure", f"{h+12 if m['p'] == 'p' and h < 12 else h}:{N.EN[m['n']] if m['n'] in N.EN else 45}")
    for m in _CHIF.finditer(u):
        v = m["v"]; milliers = re.fullmatch(r"\d{1,3}(?:[ \u00a0\u202f.'’]\d{3})+", v); x = float(re.sub(r"\D", "", v) if milliers else v.replace(",", "."))
        k = (m["k"] or "").strip(" -"); x *= 1e3 if k in ("k", "mille", "thousand") else 1e6 if k[:7] == "million" else 1e9 if k else 1; un = (m["u"] or "").strip()
        argent = bool(_ARGENT.search(un)) or u[max(0, m.start()-1):m.start()] in ("$", "€", "£"); i = m.start()-(u[max(0, m.start()-1):m.start()] in ("$", "€", "£"))
        s = "" if un or k else re.match(r"[a-z]*\d?", u[m.end():])[0]
        if s == "e" and x >= 20 and (x % 5 == 0 or x > 100) and not re.match(r"e ?(?:siecle|arrond|anniv|etage|place|edition|minute|jour|fois|ligne|page|rang|division|numero|email|mail)", u[m.end():]): argent = True      # « ma switch 180e »
        elif s in ("d", "e", "er", "eme", "ere", "nd", "rd", "th", "st", "x") or len(s) > 5: continue                 # « 3D », « 2e » ; mais « 50cc », « 14m2 », « 32gb » sont des mesures
        un = un or s
        if re.match(r"\)|\. ", u[m.end():]) and re.search(r"(?:^|[\n.!?;,)]\s*)$", u[:m.start()]) and x < 20 and not un: continue         # « 1) », « 2. » : un numero, pas une valeur
        if x == 1 and re.search(r"\b(?:for|pour|le|point|number|numero|question) $", u[:i]): continue
        if not argent and re.search(r"(?:^|[ (,])-$", u[:i]): i -= 1; x = -x                                  # « -14 »
        pose(i, m.end()+len(s), "prix" if argent else "nombre", str(int(x)) if x == int(x) else str(x), un)
    for r, D, lien in N._RUNS:
        for m in r.finditer(u):
            if m[0] in ("a", "un", "une", "one", "cents", "zero"): continue
            if len(m[0]) < 5 and _anglais(u, m.start()) != (D is N.EN): continue                                # « mon four », « six » : dans la langue de la phrase
            M = [x for x in re.split(r"[ -]+", m[0]) if x != lien]; v = N._val(M, D) if M and M[0] != "a" or len(M) > 1 else None
            if v is None or v < 4 and len(M) == 1 and not (v > 1 and re.match(r" (?:"+_MESURE+r"|personnes?|people|fois|times|nights?|nuits?|semaines?|weeks?|mois|months?|ans|years?|kids|enfants|places?)\b", u[m.end():]) or v > 1 and _pluriel(u, m)) or M in (["six"], ["cent"], ["mille"]) and D is N.EN or m[0] in ("neuf", "cent", "cents", "mille", "second") and re.search(r"\b(?:du|de|le|un|tout|est|pour|les) $", u[:m.start()]): continue
            g = re.match(r" (millions?|milliards?|billions?)\b", u[m.end():]); v *= 1 if not g else 10**6 if g[1][:4] == "mill" and g[1][:8] != "milliard" else 10**9
            if g: pose(m.start(), m.end()+g.end(), "nombre", str(v)); continue
            s = re.match(r" (?:euros?|balles|francs?|chf|dollars?|bucks|quid|pounds?)\b", u[m.end():]); pose(m.start(), m.end()+(s.end() if s else 0), "prix" if s else "nombre", str(v), s[0].strip() if s else "")
    M = re.findall(r"\b[^\W\d_]{2,}\b", msg); crie = sum(m[0].isupper() for m in M) > .5*max(1, len(M)); mots = [(m[0], m.start()) for m in re.finditer(r"[a-z]+(?:-[a-z]+)*", u)]
    if not crie:
        for m in _CAP.finditer(msg):
            w, i = m["n"], m.start("n"); c = cle(w); av = msg[:i].rstrip(" \t\"«“*(-'’")
            if c in _PAS_NOM or len(c) < 2 or FAMILLE.get(c) == "langue" or (w.isupper() or c in IMP) and c in _OUTILS or "-" in c and (c.split("-")[0] in IMP or c.rsplit("-", 1)[1] in SUJ_FR | {"ce", "moi", "toi"}): continue
            debut = not av or av[-1] in ".!?:\n…;)"; n = _nat(c)
            if (debut or w.isupper() and len(w) > 3) and FAMILLE.get(c) not in ("prenom", "ville", "outil") and (n or c in IMP | FILL | SUB | DET): continue      # premier mot d'une phrase, ou mot crie
            pose(i, i+len(w), "nom", c)
    for w, i in mots:
        if FAMILLE.get(w) in ("prenom", "ville", "outil") and (not _nat(w) or FAMILLE[w] == "prenom" and not any(n in ("verb", "adj", "noun") for _, n in _nat(w))): pose(i, i+len(w), "nom", w)
    return sorted(L, key=lambda f: f.debut)

def _corriges(F, u):
    """Les valeurs remplacees juste apres par une autre de meme nature (« 15 euh non 18 », « 6 pas 5 ») : elles ne sont plus sures. Le reste des changements d'avis est l'affaire de avis.py."""
    S = set(); fam = lambda f: "n" if f.nature in ("nombre", "prix") else f.nature; suite = lambda f: (re.match(r" ([a-z]{3,})", u[f.fin:]) or [0, ""])[1]
    for k, a in enumerate(F):
        for b in F[k+1:k+3]:
            z = u[a.fin:b.debut]
            if fam(a) != fam(b) or a.forme == b.forme: continue
            if len(z) > 45 or a.nature == "code" or a.unite and b.unite and a.unite != b.unite: break
            if re.search(r"\b(?:je veux dire|i mean)\b", u[b.fin:b.fin+16]) and not re.search(r"[!?\n]", z): S.add(a.debut); break      # « sous 8, sous 10 je veux dire »
            if re.search(r"\b(?:j'avais (?:dit|mis|prevu|pense)|au debut|a la base|avant c'etait|i (?:said|had said)|it was|used to be|originally)\b[^.!?]{0,20}$", z): S.add(b.debut); continue      # « 120, au debut j'avais dit 150 »
            if re.fullmatch(r"(?: [a-z]+)?,? (?:et |and )?(?:pas|not|au lieu d[eu]|instead of|plutot qu[e']|rather than|et non)(?: (?:pas|a|le|la|du|les|at|on|the|for|de))? ?", z): S.add(b.debut); break
            if (m := TOURNE.search(z)) and not (re.fullmatch(r"no|non|nan|nah", m[0].strip(" ,")) and re.match(r" (?!(?:wait|actually|sorry|make|plutot|attends?|en|il|elle|on|c|ils|it|its|he|she|they|thats?|we|je|j|i)\b)(?:[a-z]+(?: [a-z]+)*(?:,| (?:and|et)\b)|[a-z]{4,}s\b(?!'))", z[m.end():])) and not (re.fullmatch(r"plutot|finalement|en fait|maintenant|now|better|actually|allez|disons|rather", m[0]) and len(z[m.end():].split()) > 3) and not re.search(r"[.!?\n]\s|\b(?:et|and|ou|or|puis|then)\b", z[:m.start()]) and not re.search(r"[.!?\n]\s+[a-z]+ [a-z]+ [a-z]+ |\b(?:inverse|contraire|other way)\b", z[m.end():]): S.add(a.debut)
            break
        av = u[max(0, a.debut-28):a.debut]
        if (m := re.search(r"(?:^|[,.;!?] ?|\b(?:ah|euh) )(?:(?:non|nan|no|nah|wait|attends?|actually|en fait|finalement|ah|euh|oh|sorry|pardon)[ ,]+)+(?:c'est |it's |make (?:it|that) )?(?:the |le |la |a )?$", av)) and (suite(a) or a.nature == "prix" and len({x.forme for x in F[:k] if x.nature == "prix"}) == 1):      # « 740 €, libre lundi. En fait 760 € » ; « ..., no actually 6 days » : remplace les « 4 days » dits plus haut
            L = [x for x in F[:k] if fam(x) == fam(a) and (suite(x) == suite(a) or a.nature == x.nature == "prix" and not suite(a)) and x.forme != a.forme and a.debut-x.debut < 200 and x.debut not in S]
            if L: S.add(L[-1].debut)
        if a.nature == "nom" and re.search(r"\b(?:sorry|pardon|non|no|euh|wait|actually) ?,? (?:not|pas) $", av):                      # « Priya, sorry not Priya, Naveen »
            S.add(a.debut); S |= {x.debut for x in F[max(0, k-2):k] if x.forme == a.forme}
    return [f for f in F if f.debut not in S]

# ---------- la coupe ----------
_MOT = re.compile(r"¤+|\d+(?:[.,:/h]\d+)*(?:[a-z%°€$]+)?|aujourd'hui|quelqu'un|(?:rendez-vous|peut-etre|week-end|c'est-a-dire)\b|d'accord|[a-z]+'(?:t|s|m|re|ve|ll|d)(?![a-z'])|(?:lors|puis|jus|quoi)?(?:qu|[cdjlmnst])'(?=[a-z¤\d])|[^\W\d_]+")
_ABREV = E("m mr mrs mme mlle dr ex etc p no nb env vs st av approx fig vol")
def _masquer(msg, u):
    """Le code colle et les citations deviennent un seul mot (¤¤¤) : on ne coupe jamais dedans. Rend aussi les grands blocs, qui font une unite a eux seuls."""
    Z = [m.span() for r in (_BLOC, _ACCOLADE, _CITATION, _CODE) for m in r.finditer(msg)]; B = [m.span() for m in _BLOC.finditer(msg)]
    if "\n" in msg:
        i = 0; a = None; n = 0; f = 0
        for l in msg.split("\n")+[""]:
            if l.strip() and _LIGNE_CODE.match(l) and i < len(msg): a = i if a is None else a; n += 1; f = i+len(l)
            elif a is not None and l.startswith((" ", "\t")) and l.strip(): f = i+len(l)
            elif a is not None and (l.strip() or i >= len(msg)):
                if n > 1: B.append((a, f)); Z.append((a, f))
                a = None; n = 0
            i += len(l)+1
    m = CITE.search(u)
    if m and re.search(r"\d:$", u[:m.end()].rstrip()) and re.match(r"\d", u[m.end():]): m = None                   # « at 9:30 » : une heure, pas un texte fourni
    if m and len(u[m.end():].split()) > 1 and not _r(r"(?:-|\*|1[).])").match(u[m.end():]) and not re.match(r"\s*¤", u[m.end():]): B.append((m.end()+len(u[m.end():])-len(u[m.end():].lstrip()), len(u.rstrip()))); Z.append(B[-1])      # « traduis : je peux pas venir » : la suite est un texte fourni
    v = list(u)
    for a, b in Z: v[a:b] = "¤"*(b-a)
    B.sort(); G = []
    for a, b in B:
        if G and a <= G[-1][1]: G[-1] = (G[-1][0], max(b, G[-1][1]))
        elif b > a: G.append((a, b))
    return "".join(v), G

_ELANS = FILL-E("les ma my like") | CONJ
_APRES_AVOIR = E("lieu ete eu besoin beaucoup trop deja rien jamais envie peur")
class _Mots(list):
    """La suite des mots, avec la memoire des verbes deja reconnus : la meme question revient vingt fois par mot."""
    def __init__(s, L): list.__init__(s, L); s.vus = {}
def _mots(msg, v):
    """[(mot, debut, fin, ponctuation juste avant, participe en -é)]. « à » garde son accent ; « a » devient « avait » quand c'est surement le verbe avoir."""
    L = []; f = 0; accents = bool(re.search(r"[éèàêç]", msg)); T = list(_MOT.finditer(v)); _charger({m[0] for m in T if m[0][0] != "¤"})
    for k, m in enumerate(T):
        w = m[0] if m[0][0] != "¤" else "¤"
        if w == "n" and k and k+1 < len(T) and T[k-1][0] not in SUJ_FR and v[m.end():m.end()+1] == " " and v[m.start()-1:m.start()] == " ": w = "and"      # « 1200 words n the limit is 1000 »
        o = msg[m.start():m.end()].lower(); s = T[k+1][0] if k+1 < len(T) else ""
        if w == "ou" and o == "où": w = "où"
        elif w == "a" and o == "à": w = "à"
        elif w == "a" and k > 1 and not accents and T[k-2][0] in _POSE and k+2 < len(T) and T[k+2][0] in DET and re.search(r"(?:[eitu]|is)$", s) and not s.endswith("re") and ("fr", "verb") in _nat(s) and s not in DET: w = "avait"      # « mon collegue a vole la caisse »
        elif w == "a" and k > 1 and s in _APRES_AVOIR and T[k-2][0] in _POSE: w = "avait"                       # « le concert a lieu »
        elif w == "a" and k and s and (accents and not (("en" in {l for l, _ in _nat(s)}) and "fr" not in {l for l, _ in _nat(s)}) and not _anglais(v, m.start()) or re.search(r"(?:[eitu]|is)$", s) and ("fr", "verb") in _nat(s) and ("fr", "noun") not in _nat(s) and not s.endswith("re")): w = "avait"
        L.append((w, m.start(), m.end(), bool(re.search(r"[^\s'’-]", v[f:m.start()])), bool(re.search(r"ée?s?$", o)))); f = m.end()
    return _Mots(L)
def _verbe(W, i):
    """Le mot i est-il surement un verbe conjugue ?"""
    if i not in W.vus: W.vus[i] = bool(_conjugue(W, i))
    return W.vus[i]
_SUITE = E("tres trop bien mal pas plus toujours encore deja souvent juste ici la demain vraiment jamais")
_APRES_V = DET | PREP | _SUITE
_INF = re.compile(r"(?:er|ir|oir|ing|dre|tre|ire|ure)$"); _PART = re.compile(r"(?:ed|ee?s?|ue?s?)$")
def _conjugue(W, i):
    m = W[i][0]; p = W[i-1][0] if i else ""; s = W[i+1][0] if i+1 < len(W) else ""
    if W[i][4]: return False
    if m == "its": return _sujet(W, i)
    if m.endswith("ed") and p in _ENTRE and ("en", "verb") in _nat(m): return True                           # « my cat just walked »
    if SMS.match(m) or m in AUX and (p not in _e0 or p == "ce" or i > 1 and W[i-2][0] in DET): return p not in ("a", "de", "pour", "to") or m == "est"
    n = _nat(m); v = {l for l, x in n if x == "verb"}
    if not v or m in _e1 or _INF.search(m): return False
    if i > 1 and W[i-2][0] in DET and ("noun" in {x for _, x in _nat(p)}) and s and (s not in AUX or s in ("dont", "don't")) and not W[i][3]:      # « my brother lives next door », « la réunion tombe le 27 »
        if "en" in v and p.endswith("s") and not p.endswith(("ss", "us", "is")) and not m.endswith(("s", "ed", "ing", "er")) and s in _APRES_V: return True      # « the kids eat at seven »
        if "en" in v and m.endswith("ed") and s not in PREP and not p.endswith("ed") and s != "by": return True      # « my laptop died »
        if "en" in v and m.endswith("s") and (not p.endswith("s") or p.endswith(("us", "ss", "is"))) or "fr" in v and (s in _APRES_V and (("fr", "adj") not in n or s not in _POSE) or s in IMP_FR) and not W[i+1][3] and m.endswith(("e", "ent")): return True
    nom = any(l in v and x in ("noun", "adj") for l, x in n)
    if p in _ENTRE and i > 1 and W[i-2][0] in SUJ_EN and "en" in v: return True                              # « we already tried »
    if p in _e2 or s in ("pas", "plus", "jamais", "not") and "fr" in v: return True
    return not nom and p not in _e3 and p not in PREP and not _PART.search(m if not m.endswith("e") else "") and (m.endswith(("ent", "es", "e", "s", "t", "z")) or "en" in v)
_ENTRE = E("already just never always also still really only even")
_PAS_ORDRE = E("scratch half quite such many what")
_A_SUITE = DET | _SUITE | E("tous toutes rien eu fait tout")
_VERBAL = lambda w, l: any(x == "verb" and y == l for y, x in _nat(w)) or not _nat(w) and w.isalpha()          # un mot inconnu apres « on », « il » : un verbe mal tape
def _sujet(W, i):
    """Une proposition « sujet + verbe » commence-t-elle ici ?"""
    m = W[i][0]; n = len(W); fin = lambda j: j >= n or W[j][3]
    if m in ("jpense", "jcrois") and fin(i+1): return False                                                   # « le frigo jpense, » : une incise
    if SMS.match(m) or m in ("ya", "cest", "ct", "i'm", "im", "it's", "he's", "she's", "we're", "they're", "you're", "there's", "that's", "thats", "theres", "i've", "ive", "we've", "i'll", "i'd", "we'll", "hes", "shes", "youre", "theyre"): return True
    if m == "its": return not fin(i+1) and (W[i+1][0] in E("a an the my not been just all so too really only due late broken") or W[i+1][0][0].isdigit() or W[i+1][0].endswith(("ed", "ing")))
    if fin(i+1): return False
    if m in SUJ_FR:
        j = i+1
        while not fin(j) and (W[j][0] in CLIT or W[j][0] in ("m", "t", "l", "s")) and j-i < 4 and not (W[j][0] in ("la", "le", "les") and m == "on"): j += 1
        if fin(j): return False
        w = W[j][0]
        if w in ("pense", "crois", "suppose") and fin(j+1): return False
        if m == "ca" and w in ("tu", "personne", "je", "on"): return True
        if w == "a" and m == "on" and not fin(j+1) and j+2 < n and (W[j+1][0][0].isdigit() or W[j+1][0] in N.FR) and W[j+2][0][-1] in "sx": return True      # « on a 73 chaises »
        if w == "a" and m == "on" and not fin(j+1) and ("fr", "verb") not in _nat(W[j+1][0]) and W[j+1][0] not in _A_SUITE: return False       # « on a laptop »
        if m in ("on", "tu", "nous", "vous") and w in ("the", "my", "his", "this", "that"): return False
        return w in AUX or w in ("a", "avait") or _VERBAL(w, "fr") and w not in _e4 and not (m in ("ca", "c") and not _nat(w))
    if m in SUJ_EN:
        s = W[i+1][0]
        if s in SUJ_EN or m in ("there", "theres") and s not in AUX: return False
        if s in ("think", "guess", "believe", "suppose") and fin(i+2): return False
        return s in AUX or s in ("just", "also", "really", "already", "only", "never", "still", "even", "always") or s not in _e5 and (m != "it" and _VERBAL(s, "en") or m == "it" and s.endswith("s") and _verbe(W, i+1))
    return False
_MODAL = E("can could will would should must may might do does did to not don't dont never can't cant won't didn't i'll you'll we'll gonna wanna gotta hafta needa wont doesnt didnt isnt wouldnt couldnt shouldnt cannot dit said dis tell help aide let please surtout and et ne n' ca")
_APRES_VERBE = E("le la les l' the it them him her me my mon ma mes ton ta tes your his ses sa son ce cet cette this that these ¤ moi un une a an")
def _ordre(W, i, libre):
    """Un ordre commence-t-il ici ? libre : on est au debut d'un morceau, un verbe quelconque suivi d'un article suffit."""
    m = W[i][0]; s = W[i+1][0] if i+1 < len(W) and not W[i+1][3] else ""
    if W[i][4]: return False
    if m in ("don't", "dont", "never", "please", "pls") : return bool(s) and s not in _e6 and (m not in ("please", "pls") or s in IMP or s == "no")
    if m in ("ne", "n'", "me", "m'", "lui", "surtout") and s in IMP_FR: return m != "me" or libre
    if m in ("juste", "just") and s in IMP: return _ordre(W, i+1, libre)
    if m in ("avoid", "evite", "evitez") and s: return True
    if m in ("reste", "restez", "sois", "soyez", "stay") and "adj" in {x for _, x in _nat(s)}: return True
    if m in IMP: return s in APRES_IMP or s[:1].isdigit() or s[:1] == "¤" or libre and (bool(s) and s not in _e7 and not _verbe(W, i+1) or not s)
    return libre and s in _APRES_VERBE and any(x == "verb" for _, x in _nat(m)) and m not in _e9 and m not in _PAS_ORDRE and not m.endswith(("ing", "er", "ir", "ed", "ent"))
def _complet(W, a, i):
    """Les mots a..i forment-ils deja une proposition entiere, qu'on peut fermer ici ?"""
    if i-a < 2 or W[i-1][0] in _e10 and not (W[i-1][0] == "me" and W[i-2][0] in IMP_EN or W[i-1][0] == "that" and (W[i-2][0] in PREP or W[i-2][0] in IMP_EN) or W[i-1][0] == "plus" and W[i-2][0] == "pas"): return False
    return _ferme(W, a, i)
def _ferme(W, a, i):
    """Les mots a..i disent-ils deja quelque chose : un verbe et sa suite, un ordre, ou un interdit sans verbe ?"""
    while a < i-1 and (W[a][0] in CONJ or W[a][0] in _ELANS and not (W[a][0] in IMP and _ordre(W, a, False))): a += 1
    if i-a > 1 and (W[a][0] in ("no", "sans", "without") and W[a+1][0] not in ("mom", "mum", "dad", "maman") or W[a][0] == "pas" and W[a+1][0] in ("de", "d'") or W[a][0] == "surtout" and W[a+1][0] == "pas") or W[i-1][0] in ("max", "maximum", "maxi", "tops") or i-a > 2 and W[i-1][0] == "plus" and W[i-2][0] == "pas" or i-a == 2 and W[a][0] in ("en", "in") and FAMILLE.get(W[a+1][0]) == "langue": return True      # sans verbe, mais complet : « pas de photos », « 30 lignes max », « en anglais »
    d = a
    for k in range(a, i):
        if W[k][0] == "dont" and k+1 < i and ("en", "verb") in _nat(W[k+1][0]): continue                       # « dont touch the intro » : don't
        if W[k][0] in ("que", "qu'") and i-k > 1 and k > a+1 and i < len(W) and _ordre(W, i, False) and not any(_verbe(W, q) or W[q][0] in SUJ_FR for q in range(k+1, i)): continue      # « je connais que Naruto » : seulement
        if W[k][0] in SUB and not (W[k][0] == "that" and not (k+1 < i and (W[k+1][0] in SUJ_EN or W[k+1][0] in _POSE))): d = k+1
    if W[d-1][0] in ("quand", "when", "lorsque", "lorsqu'", "while") and d > a and not any(_verbe(W, k) for k in range(a, d-1)): return False      # « quand je l'allume il fait un bruit » : une seule idee
    if any(_verbe(W, k) for k in range(d, i)) or _ordre(W, a, True) and d == a: return True
    if any(_ordre(W, k, False) for k in range(d, i-1)): return True
    return d > a and W[d-1][0] in ("comment", "how", "what", "quoi") and i-d > 1 and (W[d][0] == "to" or bool(re.search(r"(?:er|ir|oir|re)$", W[d][0])) and ("fr", "verb") in _nat(W[d][0]))
_OUVRE_ET = E("now maintenant que qu' si pour c' ca cela pas sans surtout aussi puis donc alors comment pourquoi combien quel quelle quels est il faut sinon apres ensuite also then don't dont no not without if when how what why that this never please maybe finalement")
SUIT_EN = E("what how why"); _ETRE = E("est is are sont was were suis am sera seront etait c'est it's reste restez sois soyez stay be"); _COUPE = SUJ_FR | SUJ_EN | CONJ; _TONIQUE = E("us me him her them it moi toi lui nous vous max tops maximum"); _INVERSE = E("can could will would should do does did is are was were have has am don't can't")
_POSE = E("le la les mon ma mes the my l' notre nos our")
def _libres(W, i, k):
    """Les places i..i+k, sans passer une ponctuation ni un mot qui subordonne."""
    for j in range(i, min(i+k, len(W))):
        if W[j][3] or W[j][0] in SUB or W[j-1][0] in SUB and j > i: return
        yield j
def _nominale(W, i):
    """« la salle coute... », « my neighbour is... » : une proposition dont le sujet est un nom ?"""
    return W[i][0] in _POSE and any(_verbe(W, j) and W[j-1][0] not in PREP and j+1 < len(W) and not W[j+1][3] and not any(W[q][0] in _COUPE for q in range(i+1, j)) for j in _libres(W, i+2, 5))
def _ouvre(W, i, a, virgule):
    """Faut-il couper avant le mot i ? a : debut du morceau en cours. virgule : il y a une ponctuation legere juste avant."""
    m = W[i][0]; n = len(W); s = W[i+1][0] if i+1 < n else ""; s2 = W[i+2][0] if i+2 < n else ""; p = W[i-1][0]
    if virgule and m in ("il", "elle", "c'", "ca", "ils", "elles", "it", "it's", "he", "she", "they", "he's", "she's", "je", "j'", "on", "i") and i-a < 8 and (W[a][0] in DET or W[a][0] in CONJ and a+1 < i and W[a+1][0] in DET) and not any(_verbe(W, k) or W[k][0][0].isdigit() for k in range(a, i)): return False      # « the big guy, he can smash » : le sujet est dit avant
    lie = lambda j: j < n and (_sujet(W, j) or _ordre(W, j, True))
    if not virgule and (len(p) == 1 and p in "mtsldjcnq" and not p.isdigit() or p in CLIT and W[i-2][0] in SUJ_FR and i-a > 1 and p not in ("nous", "vous", "en", "y")): return False      # « tu m ecris », « tu lui dis » : le pronom tient a son verbe
    q = i-1
    while q > a and W[q][0] in FILL: q -= 1
    if FAMILLE.get(m) == "prenom" and s in AUX and W[q][0] not in SUB | PREP | CONJ and (virgule or _complet(W, a, i) and p not in _e14 | IMP | AUX | DET and not _verbe(W, i-1)): return True      # « ..., Ines peut pas », « Dave has it »
    if not virgule and m in _POSE and s not in _JN and s2 in ("il", "elle", "ils", "elles", "c'", "ca") and i+2 < n and not W[i+2][3] and _sujet(W, i+2) and p not in AUX | PREP and not _verbe(W, i-1) and _complet(W, a, i): return True      # « l'annonce | le velo il a 2 ans »
    if not virgule and m == "faut" and p not in SUJ_FR | CLIT | SUB | {"plus", "pas"} and _complet(W, a, i): return True
    if not virgule and s in ("is", "are", "est") and p in _TONIQUE and "noun" in {x for _, x in _nat(m)} and _complet(W, a, i): return True      # « a budget for me | rent is 700 »
    if virgule and m in FILL:                                                                                # « ..., ah oui yo il me faut » : on regarde derriere l'elan
        j = i
        while j < n and W[j][0] in FILL and j-i < 5 and not (j > i and W[j][3]): j += 1
        if j > i and j < n and not W[j][3] and W[j][0] not in CONJ and lie(j): return True
    if m == "il" and s == "y" and i+3 < n and (W[i+3][0][0].isdigit() or W[i+3][0] in N.FR or W[i+3][0] in ("quelques", "environ", "longtemps")) and not virgule and any(re.fullmatch(r"jours?|semaines?|mois|ans?|heures?|minutes?|longtemps", W[k][0]) for k in range(i+3, min(i+6, n))): return False      # « il y a deux semaines » : une date
    if m in ("et", "and", "mais", "but", "donc", "so", "puis", "then", "alors", "ou", "or", "sinon", "otherwise", "aussi", "also"):
        if m in ("and", "et") and p in ("nice", "try", "go", "come"): return False
        if m == "so" and s in ("that", "much", "many", "far") or m in ("ou", "or") and s not in ("plutot", "alors", "rather"): return False
        if m in ("mais", "but"): return (virgule or _complet(W, a, i)) and (lie(i+1) or i-a > 2 or virgule)
        if m in ("so", "alors", "then", "aussi", "also", "donc", "puis"): return virgule and i-a > 1 or _complet(W, a, i) and (lie(i+1) or s in ("pas", "no", "sans", "nothing", "rien"))
        if s in ("max", "maximum", "maxi", "environ", "about") and s2[:1].isdigit(): return virgule or i-a > 1 and p not in PREP | DET
        if s == "pas" and s2 not in ("de", "d'", "trop", "du", "un", "une", "pour", "dans", "avec", "sur") or s == "not" and s2 not in ("too", "a"): return False
        if s in ("pour", "for") and not (s2 in ("le", "la", "les", "l'", "the") or s2.isdigit()): return False
        if s in _DEMANDER and s2 in ("tu", "vous", "you", "u"): return virgule or _complet(W, a, i)
        if s in ("if", "si") and i-a > 2 and not ASK.match(p): return s2 not in ("possible", "besoin", "needed")
        if s in ("if", "si", "when", "what", "how", "why", "comment", "pourquoi", "that", "this", "ca", "no", "est", "il", "quel", "combien") or s in SUB: return _complet(W, a, i) and (s not in ("that", "this", "ca", "est", "il") or _sujet(W, i+1) or s2 in ("tu", "personne", "is", "was", "one") or s in ("that", "this") and _verbe(W, i+2) if i+2 < n else False)
        if s in IMP_EN and _ordre(W, i+1, True) and any(W[k][0] in ("to", "can", "could", "will", "would", "i'll", "gonna") and W[k+1][0] not in ("you", "u") for k in range(a, i)) and s not in ("tell", "please", "don't", "dont", "give", "explain", "keep"): return False      # « I can install and clean it »
        if virgule and any(_sujet(W, j) or _verbe(W, j) for j in _libres(W, i+2, 4)): return True             # « ..., et le brouillard je le garde »
        if (s[:1].isdigit() or s in N.FR or s in N.EN) and re.fullmatch(_MESURE, s2) and i+3 < n and W[i+3][0] in ("max", "maximum", "maxi", "pas", "tops", "minimum", "mini", "chacun", "each") or s in ("en", "in") and FAMILLE.get(s2) == "langue": return _complet(W, a, i) or virgule      # « et 30 lignes max », « and in french »
        if _complet(W, a, i) and i+1 < n and _nominale(W, i+1): return True                                  # « et la salle coute 49 euros »
        if s in PREP and s not in ("de", "d'", "of") and _complet(W, a, i) and any(_sujet(W, j) for j in _libres(W, i+2, 4)): return True      # « et à la fin il s'endort »
        return (_complet(W, a, i) or virgule or i-a == 1 and p in IMP) and (s in _OUVRE_ET and (s not in ("aussi", "also", "maybe", "puis", "surtout") or i-a > 2) or lie(i+1))
    if m in ("parce", "pcq", "psk", "parceque", "because", "cuz", "coz", "vu", "puisque", "puisqu'") or m == "cause" and _sujet(W, i+1) if i+1 < n else False: return i-a > 1 and p not in ("c'", "est", "just", "juste", "surtout", "it's", "is", "mainly", "only") and (m != "vu" or s in ("que", "qu'"))
    if m == "car": return s in _e11 and p not in DET
    if m == "since" and (s in SUJ_EN or s in ("the", "my") or s[:5] == "every"): return virgule or _complet(W, a, i)
    if m in ("si", "s'", "if", "unless") or m == "sauf" and s in ("si", "que", "quand"):
        if m == "s'" and (s not in ("il", "ils") or s2 in ("te", "vous")) or s in ("possible", "besoin", "you", "tu") and (s in ("possible", "besoin") or s2 in ("can", "want", "veux", "peux") and i+3 >= n): return False
        if m == "sauf": return i-a > 1
        return virgule or not ASK.match(p) and p not in SUB and i-a > 1 and (s in _e12 or s[:1].isdigit() or FAMILLE.get(s) == "prenom" and _complet(W, a, i) or i+2 < n and not W[i+2][3] and _verbe(W, i+2) and _complet(W, a, i) or SMS.match(s) is not None)
    if m in ("surtout", "especially") and s not in ("que", "quand"): return virgule or _complet(W, a, i) and (s == "pas" and s2 != "" and not W[i+2][3] or _sujet(W, i+1) or _ordre(W, i+1, False)) if i+1 < n else False
    if m == "no" and (p.endswith("ly") or not virgule and s in ("sorry", "wait", "actually", "make", "pardon")): return False
    if not virgule and m == "pas" and s == "du" and _complet(W, a, i) and not _verbe(W, i-1) and W[i-2][0] not in ("n'", "ne", "j'"): return True      # « des trucs a faire | pas du canoe »
    if not virgule and len(W) > 14 and m in ("sans", "without") and any(_ordre(W, k, True) for k in range(a, min(a+4, i))) and i-a > 2 and _complet(W, a, i) and not _verbe(W, i-1) and not any(w[3] for w in W): return True      # dictee : « donne 5 exos | sans les corriges »
    if m in ("pas", "no", "sans", "without", "not", "aucun", "aucune", "jamais"):
        if virgule and m == "no" and (s in _JN or s[:1].isdigit()): return False                              # « broke monday, no tuesday » : une correction, pas une phrase
        if virgule: return m != "pas" or bool(re.match(r"(?:de|d'|du|plus|trop|une?|moins|forcement|que|la|besoin|question)$", s))
        return m == "no" and _complet(W, a, i) and not _verbe(W, i-1) and p not in ("with", "has", "there's", "oh", "or", "say") and any(x == "noun" for _, x in _nat(s)) or m == "pas" and s in ("de", "d'") and _complet(W, a, i) and not _verbe(W, i-1) and not SMS.match(p) and W[i-2][0] not in ("n'", "ne", "j'")
    if m in _DEMANDER and s in ("tu", "vous", "you", "u"): return virgule or _complet(W, a, i) and p not in SUJ_FR | SUJ_EN | SUB
    if m in ("comment", "pourquoi", "combien", "quel", "quelle", "quels", "quelles", "how", "what", "why", "which", "where"):
        if not virgule and m in ("where", "which"): return False                                             # « the part where the tower falls »
        return virgule or _complet(W, a, i) and not ASK.match(p) and p not in PREP and p not in IMP and not _verbe(W, i-1) and not p.endswith("ly") and not (m in SUIT_EN and ("en", "verb") in _nat(p))
    if m in ("est", "c'") and s in ("ce", "est") and s2 in ("que", "qu'", "quoi"): return virgule or _complet(W, a, i)
    if m[0].isdigit() or m in N.FR or m in N.EN:                                                              # « deux minutes pas plus », « une phrase par mot »
        if not virgule and re.fullmatch(_MESURE, s) and p not in ("max", "maximum", "maxi", "environ", "about", "under", "minimum") and s2 in ("max", "maximum", "maxi", "minimum", "mini", "pas", "par", "per", "chacun", "chacune", "each", "top", "tops", "grand") and _complet(W, a, i) and not (("fr", "verb") in _nat(p) and ("fr", "noun") not in _nat(p) or p in AUX): return True
    if i-a > 1 and (p in ("max", "maximum", "maxi") or p == "plus" and W[i-2][0] == "pas") and (m in _e13 or lie(i)) and not m[0].isdigit(): return True      # « deux minutes pas plus | le moment où... »
    if m in ("classe", "classes", "trie", "tries", "sorted", "ranked") and s in ("par", "by"): return virgule or _complet(W, a, i)
    if virgule and m in ("personne", "nobody", "everyone", "someone", "everybody") and s in AUX: return True
    if virgule and m in ("faut", "need", "needs", "besoin", "looking"): return True
    if virgule and m in PREP and m not in ("de", "d'", "of") and i-a > 2 and any(_sujet(W, j) for j in _libres(W, i+2, 3)): return True      # « ..., sur ableton j'ai un limiteur »
    if virgule and m in DET and _ferme(W, a, i) and any(_verbe(W, j) and not W[j-1][0] in PREP for j in _libres(W, i+2, 4)): return True      # « ..., les fichiers ont pas »
    if virgule: return lie(i) or m == "comme" and _sujet(W, i+1) if i+1 < n else lie(i)
    if m == "please" and lie(i): return _complet(W, a, i)
    if not _complet(W, a, i): return False
    if m in IMP_EN and W[i-2][0] in DET and ("en", "noun") in _nat(m) and ("en", "noun") in _nat(p) and s not in DET | _TONIQUE | {"these", "those"}: return False      # « a workout plan »
    if p in ("le", "la", "les", "the") and "noun" in {x for _, x in _nat(m)}: return False                   # « le menu et la liste de courses »
    if _ordre(W, i, False): return p not in _e14 and not (p in ("le", "la", "les") and W[i-2][0] in SUJ_FR) and W[i-2][0] not in ("don't", "dont", "never", "not") and not re.fullmatch(r"j(?:l?e|la|les|me|te|lui|en|ne|y)", p) and not (p in ("even", "just", "actually", "really", "always", "also") and W[i-2][0] in SUJ_EN) and not re.search(r"(?:ly|ment)$", p) and not (m in ("ecrit", "monte", "code", "marche", "test", "end", "start", "call", "plan", "design", "list", "cut", "set", "book", "look", "run", "push", "limit", "format", "use") and s in ("de", "a", "en", "of", "du", "d'"))
    if m in _POSE and i-a > 2 and p not in AUX and (p in _TONIQUE or p == "that" or not _nat(p) or {"noun", "adj", "adv"} & {x for _, x in _nat(p)}) and not p.endswith(("ant", "ing")) and not (_INF.search(p) and ("fr", "verb") in _nat(p)) and _nominale(W, i):      # « j'ai raté mon concert | le billet de train coutait 68 » : un nouveau sujet, puis son verbe
        d = next((k for k in range(i-1, a-1, -1) if _verbe(W, k)), None); d = a if d is None else d
        if (i-d > 2 or p in _TONIQUE or i-d == 2 and not W[i-1][4] and W[d][0] in _ETRE and "adj" in {x for _, x in _nat(p)}) and not (d > a and W[d-1][0] in SUB and i-a < 5): return True
    if _sujet(W, i):
        if p == "ca" and m in ("c'", "c"): return False
        if p in ("est", "is", "thank", "thanks", "time", "times", "moment", "way", "reason", "everything", "all", "anything", "thing", "things", "one", "part", "stuff", "chose", "sure", "till", "fois") and m not in ("j'", "je"): return False
        if m in ("nous", "vous", "elle", "ca", "tu", "on", "il", "you", "it") and (p in IMP or p in PREP or m not in ("ca", "elle") and _verbe(W, i-1) and u_colle(W, i)): return False
        if m in SUJ_EN and p in _INVERSE: return False                                                      # « can u », « do you »
        if m in SUJ_EN:                                                                                      # « the game he made » : une relative, sauf si la suite a son propre complement
            if any(W[k][0] in ("think", "said", "says", "know", "guess", "hope", "mean", "sure", "wish", "feel", "bet", "ensure", "believe", "tell", "told", "ask") for k in (i-1, i-2, i-3) if k >= a) or p in IMP_EN and W[i-2][0] not in _e6: return False
            if W[i+1][0] in _TRANSITIF and (i+2 >= n or W[i+2][3] or W[i+2][0] in CONJ or W[i+2][0] in PREP and (i+3 >= n or W[i+3][3])) and "noun" in {x for _, x in _nat(p)}: return False      # « the documents I need and... » : une relative
            return i+2 < n and (i-a > 5 or ("en", "adj") in _nat(p) or p in ("max", "tops") or m not in ("i", "you", "we", "he", "she", "they", "it") or W[i+1][0] in AUX or W[i+2][0] in _e15)
        return p not in _e16 and p not in _e17
    return False
def u_colle(W, i): return W[i][1]-W[i-1][2] == 1 and W[i-1][0] not in ("est", "marche")                      # « peux tu », « veux tu » : le sujet est derriere son verbe
# les ensembles composes des regles ci-dessus, calcules une seule fois
_e0 = DET-CLIT-{"that", "this"}
_e1 = PREP | DET | SUB | CONJ | FILL
_e2 = SUJ_FR | SUJ_EN | {"ne", "n'", "me", "se", "s'", "qui", "who", "which"}
_e3 = DET-CLIT
_e4 = PREP | DET | CONJ | SUB
_TRANSITIF = E("need want wanted needed have had like liked love made make said got get use used sent wrote send know asked did do picked chose bought found gave mentioned see saw built")
_e5 = PREP | CONJ | DET | SUB
_e6 = DET | PREP
_e7 = PREP-{"a", "à", "en", "par", "on", "with", "like", "about"}
_e9 = PREP | DET | SUB | CONJ | FILL | SUJ_FR | SUJ_EN | AUX
_e10 = PREP | DET-{"ce", "les", "la", "le", "that", "this", "his"} | SUB-{"quoi", "comment", "pourquoi"} | CONJ | SUJ_FR-{"ca", "cela", "elle", "nous", "vous", "c"} | (SUJ_EN-{"it", "you"}) | E("ne me te se tres trop very too really plus not")
_e11 = SUJ_FR | {"le", "la", "les", "mon", "ma", "mes"}
_e12 = SUJ_FR | SUJ_EN | DET | E("plus moins personne quelqu'un jamais nobody someone more")
_e13 = DET-{"de", "du", "d'", "des"}
_e14 = SUJ_FR | SUJ_EN | CLIT-{"la", "le", "les", "en", "y", "lui", "leur"} | _MODAL
_e15 = DET | E("it him her them to")
_e16 = E("crois pense dit dis sais espere trouve suppose dirait")
_e17 = E("deja encore bien aussi")
_APRES_SILENCE = (PREP - {"sans", "without"}) | (SUB - {"si", "if", "s'"}) | E("avant before until jusqu'a jusqu' sauf except yet encore please stp svp quon quil quils quelle non plus either ok hein anyone that this about")
_DEMANDER = E("peux pourrais pouvez pourriez can could would will")
_LISTE = re.compile(r"(?:^|(?<=[\n]))\s*(?:[-*•–]|\d{1,2} ?[).])\s")

_ELAN = E("enfin euh ah oh ben genre mais et donc alors puis bref non and but so then well actually oui yo ok bon like uh um no wait")
def _silences(W, v):
    """Les places ou une consigne de silence commence, et ou ce qui la suit commence."""
    R = set(); D = {w[1]: i for i, w in enumerate(W)}; K = set()                                              # K : les places ou il ne faut jamais couper
    for m, _ in _laches(v):
        i = D.get(m.start())
        if i is None: continue
        if i > 1 and W[i-1][0] not in _e2 | SUB | PREP | DET: R.add(i)
        j = next((k for k in range(i, len(W)) if W[k][1] >= m.end()), 0)
        if m.re is LACHE_APRES and j and W[j][0] not in _APRES_SILENCE | CONJ: R.add(j)
        if m.re is LACHE_APRES: K |= {k for k in range(i+1, len(W)) if W[k][1] < m.end()}
    for x in CONSIGNE.finditer(v):
        i = D.get(x.start()); j = next((k for k in range(i or 0, len(W)) if W[k][1] >= x.end()), 0)
        if i is None: continue
        K |= {k for k in range(i+1, len(W)) if W[k][1] < x.end()}
        if i > 1 and W[i-1][0] not in _e2 | SUB | PREP | CONJ | AUX: R.add(i)
        if j and not W[j][3] and (i == 0 or W[i][3] or W[i][0] in CONJ) and W[j-1][0] in ("know", "out", "anyone", "anybody") and _sujet(W, j): K.add(j); continue      # « and nobody should know we're moving » : le secret est devant
        if j and j+1 < len(W) and W[j-1][0] == "that" and not W[j][3] and (FAMILLE.get(W[j][0]) == "prenom" or not _nat(W[j][0])) and ("en", "verb") in _nat(W[j+1][0]): K.add(j); continue      # « don't mention that Lena told me »
        if j and W[j-1][0] == "that" and not W[j][3] and (i == 0 or W[i][3]) and W[i][0] not in CONJ and _sujet(W, j): K.add(j); continue      # « Don't mention that I called a lawyer »
        if j and W[j][0] not in _APRES_SILENCE and not (W[j-1][0] in ("that", "this") and W[j-2][0] != "about" and (W[j][0] in DET | SUJ_EN or W[j][3] or j+1 < len(W) and (FAMILLE.get(W[j][0]) == "prenom" or _verbe(W, j+1)) and not _ordre(W, j, True))): R.add(j)
    return R, K
def _couper(msg, u):
    v, B = _masquer(msg, u); W = _mots(msg, v); C = set()
    if not W: return [(0, len(u))] if u.strip() else [], v, W, B
    a = 0; bl = {x for x, _ in B}; bf = {y for _, y in B}; nb = 0
    silence, soude = _silences(W, v)
    for i in range(1, len(W)):
        g = v[W[i-1][2]:W[i][1]]; m = W[i][0]; p = W[i-1][0]
        if g in ("", "'", "-", "’"): continue
        coupe = W[i][1] in bl or W[i-1][2] in bf
        if not coupe and re.search(r"[!?;…]|\.\.|\n|\.(?=\s)|\.$(?<=[)\d»¤]\.)", g) or g == "." and len(p) > 2 and (_sujet(W, i) or _ordre(W, i, True)): coupe = not (g.strip() == "." and (p in _ABREV or p == "ms" and i > 1 and not W[i-2][0][:1].isdigit()) and i-a > 0 and p != "etc" and (p != "ex" or W[i-2][0] in ("par", "p"))) and not ("\n" in g and not re.search(r"[.!?;:\n]\s*$|\n\s*(?:\n|[-*•])", g[:-1]) and "\n" not in g[g.index("\n")+1:] and not re.search(r"[.!?;:-]|\n\s*[-*•\d]", g) and not (_sujet(W, i) or _ordre(W, i, True) or m in ("et", "mais", "sans", "pas", "pour") or i-a > 5 or m.isdigit()))
        if not coupe and m.isdigit() and len(m) < 3 and re.match(r" ?\) ?\S|\. \S", v[W[i][2]:]) and int(m) == nb+1+(nb == 0 and m == "2"): coupe = True      # « 1) ... 2) ... » a la file
        if not coupe:
            legere = bool(re.search(r"[,:()]|\s[-–—/]\s", g))
            coupe = i in silence or i not in soude and _ouvre(W, i, a, legere) or legere and (_seul(v[W[a][1]:W[i-1][2]]) or _bref(v, W, i))
        if coupe:
            k = i
            if W[k-1][0] in ("moi", "toi") and W[k-1][3] and k-1 > a: k -= 1                                   # « ..., moi | je suis contre »
            if (W[k][0] in ("je", "j'", "jai", "i") or SMS.match(W[k][0])) and W[k-1][0] == "moi" and k-2 > a and not W[k][3] and W[k-2][0] not in PREP | IMP: k -= 1      # « ... et moi | je » : « moi » va avec « je »
            while k-1 > a and W[k-1][0] in _ELAN and not W[k][3] and not (W[k-1][0] == "non" and W[k-2][0] in ("ou", "que")): k -= 1      # « ... jeudi, enfin | si je viens » : l'elan va avec la suite
            if k-3 > a and (W[k-2][0], W[k-1][0]) == ("en", "fait") and W[k-3][0] in ("non", "nan", "ah", "mais"): k -= 3
            C.add(W[k][1]); a = k
        if m.isdigit() and re.match(r" ?\)|\. ", v[W[i][2]:]) and (a == i or i == 0): nb = int(m)
    # les rafales de termes sans virgules (« droit fil biais parementure... ») : un seul bloc
    P = sorted(C); S = [(x, y) for x, y in zip([0]+P, P+[len(u)])]; return S, v, W, B
def _seul(z):
    """Ce morceau se suffit : condition, raison, salut, rature."""
    z = z.strip(" ,"); return bool(CONDITION.match(z) or RATE_COURT.match(z) or RATURE.match(z) or RAISON.match(z)) or _vide(z)
def _bref(v, W, i):
    """Le morceau qui suit la virgule est-il une contrainte a lui seul (« 8 lignes max », « ton pro mais pas froid ») ?"""
    f = re.search(r"[,.;!?:\n(]", v[W[i][1]:]); z = v[W[i][1]:W[i][1]+f.start() if f else len(v)].strip()
    return bool(len(z.split()) < 9 and (re.search(r"\bou (?:pas|non)$|\bor not$", z) or CONTRAINTE.match(z) or FIN_CONTRAINTE.search(z)) or RATURE.match(z) or RATE_COURT.match(z) or _vide(z) or APARTE.match(z)) and not (re.fullmatch(r"\d+ [a-z]+", z) and re.search(r"\d+ [a-z]+(?: [a-z]+)?, $", v[:W[i][1]]))
def _vide(z): z = re.sub(r"^\d{1,2} ?[).] ?(?=unrelated)", "", z.strip(" ,.!?;:-…()")); return bool(z) and (all(m in FILL for m in re.findall(r"d'accord|d'avance|[a-z]+|\d+|¤", z)) and not re.search(r"\d|¤", z) or bool(FILL_PHRASE.match(z)))

_LIANT = E("pas not et and mais but le les the my mon ma pour for par avec with une un ¤"); _BORNE = SUJ_FR | SUJ_EN | SUB | AUX | _LIANT
_DUR = SUJ_FR | SUJ_EN | SUB | _LIANT | (AUX-E("like start work marche reste bug plante coute trouve")) | E("make write fais mets ecris add donne give don't")
def _rafales(W, S):
    """[(debut, fin)] : au moins 16 mots pleins d'affilee, sans pronom, verbe sur ni ponctuation."""
    R = []; a = None; n = 0; bords = {x for x, _ in S}
    for i in range(len(W)+1):
        m = W[i][0] if i < len(W) else ""
        if not m or m in _DUR or SMS.match(m) or a is not None and (W[i][1] in bords or W[i][3]) or m[-3:] == "ent" and _verbe(W, i):
            if a is not None and n >= 16:
                if a and W[a-1][0] in PREP: a += 1+(not any(x == "noun" for _, x in _nat(W[a+1][0])))          # « classé par ordre alphabetique | droit fil... »
                elif a and W[a-1][0] in DET: a -= 1
                R.append((a, i))
            a = i if m and m not in _BORNE else None; n = int(a is not None)
        else:
            if a is None: a = i
            n += m not in _e6
    return R

# ---------- le type, le lien, l'etat ----------
_PLEIN = re.compile(r"[a-z]{3,}|\d+"); _CREUX = SUJ_FR | SUJ_EN | DET | PREP | SUB | CONJ | FILL | IMP | AUX | E("avec pour dans sont etre avoir faire bien tout tous toute meme aussi encore juste just very really thing things truc trucs chose veut want them they their this that have with from your more some other autre when then than only also into over about even still")
_NOMME = re.compile(r"(?:\b(?:le|la|les|un|une|des|du|mon|ma|mes|ton|ta|tes|the|a|an|my|your)(?: \w+)? |l')([a-z]{3,})")
def _pleins(z): return {m[:7] for m in _NOMME.findall(z) if m in IMP} | {re.sub(r"(?<=[a-z]{3})(?:ing|ed)$|(?<=[a-z]{3})[sx]$", "", m)[:7] for m in _PLEIN.findall(z) if m not in _CREUX}
_ETR = lambda W, q: W[q][0] in ("est", "c'", "sera", "serait", "etait")
def _type(z, F, deja, W=()):
    """Le type d'un morceau, d'apres ses propres mots. deja : une demande a-t-elle ete vue avant ?"""
    b = re.sub(r"\bj(?=(?:veux|voudrais|dois|fais|peux|sais|vise|cherche|galere)\b)", "je ", z.strip(" ,.!;:-…()"))
    if not re.search(r"[a-z\d¤]", b) or _vide(b): return "remplissage"
    if APARTE.match(b): return "aparte"
    if TAIRE_SEUL.search(b): return "secret"
    if TAIRE.search(b): return "interdit"
    if RATURE.match(b) or RATE_COURT.match(b): return "remplissage"
    if RECAP.match(b) and len(b.split()) > 3: return "recapitulatif"
    if CONDITION.match(b): return "contrainte" if not re.match(r"(?:mais |enfin |non |ah )+si\b(?! (?:tu|vous|on|jamais|c'|ca))", b) else "fait" if F else "contexte"
    if RAISON.match(b): return "raison"
    if re.match(r"(?:or |ou )?(?:was it|were they|c'etait|or is it) .{1,40}\?$", z.strip()): return "remplissage"      # une question qu'on se pose a soi-meme
    if QUESTION.search(z.strip()) and not INTERDIT.match(b) and not re.match(r"(?:jsuis|je suis|on est|il est|elle est|c'est (?!quoi)|jai|j'ai) [^?]* \w+ quoi$", b): return "demande"
    c = re.sub(r"^(?:(?:wait|attends?|ah|oh|euh|actually|en fait|finalement|non|no|sorry|pardon)[ ,]+)+(?=(?:no|pas de|pas d'|don'?t|not) )", "", b)
    if INTERDIT.match(c) and (deja or not re.match(_TETE+r"(?:i (?:do not|don'?t) want to|je (?:ne )?veux (?:pas|plus) \w+(?:er|ir|re))\b", c)) and not re.match(r"(?:(?:sans|without) (?:doute|souci|probleme|a doubt)|(?:don'?t|do not) (?:know|think|worry|forget|hesitate)|(?:n'?)?oublie[z]? (?:surtout )?pas|(?:t'|vous )?inquiete)", b): return "interdit"
    if re.match(r"(?:n'|n)?(?:oublie[z]? (?:surtout )?pas|hesite)|don'?t forget", b): return "contrainte" if deja else "demande"
    if F and all(f.nature == "prix" for f in F) and re.match(r"\d", b) and not re.search(r"\b(?:max\w*|moins|budget|limite|plus|under|less|most|only|seulement|ferme|chacun|each|par|per)\b", b): return "fait"
    if FIN_CONTRAINTE.search(b) and len(b.split()) < 4: return "contrainte"
    b = re.sub(r"^(?:(?:no|non|nan|nah|wait|attends?|actually|en fait|finalement|ah|oh|euh|sorry|pardon)[ ,]+)+", "", b)
    if CONTRAINTE.match(b) and (deja or not DEMANDE.match(b)): return "contrainte"
    if DEMANDE.match(b) and not re.match(_TETE+r"(?:i (?:do not|don'?t) want|je (?:ne )?veux (?:pas|plus))\b", b): return "demande"
    k = next((k for k in range(min(4, len(W))) if W[k][0] not in _ELANS), 0)
    if deja and len(b.split()) < 6 and re.match(r"(?:short|brief|simple|concise|quick|clear|plain) [a-z]+s?(?: (?:please|pls|plz|only))?$|[a-z]+ (?:courte?s?|simples?|breves?|brefs?|claire?s?|concise?s?)(?: (?:stp|svp|please))?$", b) and not _phrase(b): return "contrainte"
    if deja and k < len(W) and not W[k][4] and re.search(r"(?:[^é]er|ir|oir|dre|tre|ire)$", W[k][0]) and k+1 < len(W) and W[k+1][0] not in AUX and ("fr", "verb") in _nat(W[k][0]) and ("fr", "noun") not in _nat(W[k][0]) and not _anglais(z, 0) and not any(_ETR(W, q) for q in range(k+1, min(k+4, len(W)))): return "demande"      # « et puis demander si... », « juste decaler a demain »
    if W and _ordre(W, k, True) and not W[k][4]: return "demande"                                            # « triple his health » : un verbe et son objet
    if FIN_CONTRAINTE.search(b) and len(b.split()) < 12: return "contrainte"
    if deja and len(b.split()) < 14 and re.match(r"(?:(?:and|et|also|aussi|oh|puis|then) )*(?:an?|une?|des|deux|trois|two|three) (?!(?:sec|min|moment|fois))[a-z]", b) and (not F or re.match(r"(?:and|et|also|aussi)\b", b)) and not _phrase(b): return "demande"      # « et un petit ballon » : la suite d'une demande
    if deja and re.match(r"(?:(?:and|et|mais|but) )?(?:also|aussi) (?:the |le |la |les |l'|my |mon |ma )[a-z]", b) and not _phrase(b): return "demande"      # « and also the insta caption »
    if deja and (m := re.match(r"(?:[\w']+ ){0,4}([a-z]+)-(?:le|la|les|moi|lui|leur)\b", b)) and m[1] in IMP_FR: return "demande"      # « mais le resume fais-le en une page »
    if re.match(r"\d{1,2} ?[).] ?\S", b) and not (F and deja): return "demande"
    return "fait" if F else "contexte"

def decouper(msg, lang="fr", decisions=None):
    """La carte. decisions (facultatif) : la sortie de avis.decisions ; ses valeurs anciennes sures quittent les faits."""
    from bavard import degre
    U = [dict(x, faits=list(x["faits"])) for x in _decouper(msg, lang, tuple((str(d["ancien"]), d["debut"], d["fin"]) for d in decisions or () if d.get("sur") and d.get("ancien")))]
    if len(U) > 1:                                                                                       # « ferme la porte », « ton dernier truc etait genial » : dit a un proche, ou en passant. Un message d'un seul morceau n'est jamais un bavardage
        for x in U:
            if x["type"] not in ("secret", "aparte", "remplissage", "recapitulatif") and (g := degre(x["texte"], msg)) >= 1:
                if g == 2: x["type"] = "aparte"; x["faits"] = []
                else: x["passant"] = True                                                              # peut-etre dit en passant : pas recousu, mais cherche dans le texte rendu, et signale s'il manque
    return U
_CLES = {}
for _w in sorted(IMP | AUX | E("should could would nobody savoir personne sans avec sauf without because parce surtout jamais toujours mention")):
    if len(_w) > 3 and _w.isalpha(): _CLES.setdefault("".join(sorted(_w)), []).append(_w)
_CLES[ "".join(sorted("dont"))] = ["dont"]
def _redresser(u):
    """« dnot », « wriet », « shuold » : un mot-cle dont deux lettres voisines sont inversees, si le mot tape n'existe pas. Meme longueur : les places ne bougent pas."""
    M = {w for w in re.findall(r"(?<![\w'./@-])[a-z]{4,}(?![\w'./@-])", u) if "".join(sorted(w)) in _CLES}; M -= {w for L in _CLES.values() for w in L}
    if not M: return u
    _charger(M); D = {}
    for w in M:
        if not _nat(w): D |= {w: c for c in _CLES["".join(sorted(w))] if any(w[:i]+w[i+1]+w[i]+w[i+2:] == c for i in range(len(w)-1))}
    return re.sub(r"(?<![\w'./@-])[a-z]{4,}(?![\w'./@-])", lambda m: D.get(m[0], m[0]), u) if D else u
@lru_cache(32)
def _decouper(msg, lang, dec):
    if not msg or not msg.strip(): return ()
    u = cle(msg)
    if len(u) != len(msg): u = "".join((cle(c)+" ")[0] for c in msg)
    u = _redresser(u.replace("’", "'").replace("\u00a0", " ")); S, v, W, B = _couper(msg, u); F = _corriges(faits(msg, u), u)
    for anc, d, f in dec:
        k = cle(anc).strip(); G = [x for x in F if d <= x.debut < f and cle(x) in k or k == cle(x) and d <= x.debut < f]; F = [x for x in F if x not in G[:1] or x is not G[0]] if G else F
    # la rafale devient une unite ; un salut colle devant une phrase s'en detache
    C = {a for a, _ in S}
    R = _rafales(W, S) if len(W) > 14 else []; C |= {W[k][1] for ab in R for k in ab if k < len(W)}; R = {W[a][1] for a, _ in R}; P = sorted(C); S = list(zip(P, P[1:]+[len(u)])); T = []
    for a, b in S:
        i = 0; M = [(m[0], a+m.start(), a+m.end()) for m in _MOT.finditer(v[a:b])]
        while i < len(M) and i < 6 and M[i][0] in FILL and (not T or M[i][0] not in ("so", "donc", "alors", "bref")) and M[i][0] not in ("ma", "les", "et", "and", "like", "du", "en", "dis", "look", "please", "genre", "my", "very", "super", "cool", "d'accord", "right", "sinon", "maintenant", "now", "chat", "listen", "man", "team", "enfin", "actually", "sorry", "pardon") and not (M[i][0] == "ben" and msg[M[i][1]] == "B" and i+1 < len(M) and M[i+1][0] in AUX): i += 1
        if 0 < i < len(M)-1 and not re.match(r"['-]", v[M[i-1][2]:]) and not _vide(v[a:b]): T.append((a, M[i][1])); a = M[i][1]
        T.append((a, b))
    for k in range(len(T)-1, 1, -1):                                                                        # « a real trailer, deep voice, no, no voice » : seul le dernier bout est renie, on le detache
        m = re.match(r"[ ,]*(?:no|pas de|pas d'|plus de) ([\w' -]{3,30})", u[slice(*T[k])]); a, b = T[k-2]; i = u.rfind(",", a, u.rstrip(" ,").__len__() if b == len(u) else a+len(u[a:b].rstrip(" ,.")))
        if m and RATE_COURT.match(u[slice(*T[k-1])]) and i > a and _pleins(m[1]) & _pleins(u[i:b]) and len(u[a:i].split()) > 2: T[k-2:k-1] = [(a, i+1), (i+1, b)]
    detaches = _isoler(T, u)
    U = []; report = None
    for a, b in T:                                                                                            # rogner les blancs ; un bout sans mot rejoint son voisin
        force = a in detaches
        while a < b and u[a] in " \t\n\r,": a += 1
        if force: detaches.add(a)
        while b > a and u[b-1] in " \t\n\r,": b -= 1
        if a >= b: continue
        z = u[a:b]
        if report is not None: a, report = report, None; z = u[a:b]
        if re.fullmatch(r"\W*\d{1,2} ?[).:-]*\s*", z) and re.search(r"[).]$", z) and b < len(u.rstrip()): report = a; continue      # « 2) » : le numero va avec sa phrase
        if not re.search(r"[^\W_]", z):
            if U: U[-1][1] = b; continue
            if b < len(u.rstrip()): report = a; continue
        U.append([a, b])
    if report is not None: U.append([report, len(u.rstrip())])
    L = []; deja = False; blocs = {a for a, _ in B}
    for a, b in U:
        G = tuple(f for f in F if a <= f.debut < b); z = v[a:b]; t = "fait" if a in blocs or a in R else _type(z, G, deja, _Mots(w for w in W if a <= w[1] < b))
        if deja and a in detaches and t in ("fait", "contexte"): t = "demande"
        if t == "fait" and a in blocs and not G: G = (Fait(msg[a:b], "code" if _LIGNE_CODE.match(msg[a:b]) else "texte", u[a:b], a),)
        L.append({"id": len(L)+1, "type": t, "texte": msg[a:b], "debut": a, "fin": b, "faits": G, "statut": "garde", "lie": None}); deja |= t == "demande"
    Z = [u[x["debut"]:x["fin"]] for x in L]; M = [_pleins(v[x["debut"]:x["fin"]]) for x in L]; vrai = lambda x: x["type"] not in ("remplissage", "aparte")
    if L and not deja:                                                                                       # « une affiche pour le vide-grenier... » : la demande est un simple nom
        x = next((x for x in L if x["type"] not in ("remplissage", "aparte")), L[0]); x = x if x["type"] in ("fait", "contexte") and x["debut"] not in blocs and x["debut"] not in R and not _phrase(v[x["debut"]:x["fin"]]) else None
        x = x or next((x for x in L if x["type"] in ("fait", "contexte") and re.match(r"\W*(?:when|whenever|quand|des que|every time|chaque fois) .{6}", Z[x["id"]-1])), None) or (next((x for x in L if x["type"] == "contrainte" and DEMANDE.match(Z[x["id"]-1].strip())), None))
        if x and all(y["type"] != "demande" for y in L): x["type"] = "demande"
    for x, y in zip(L, L[1:]):                                                                               # « il peut faire ca, mais que sur ces lignes ? » : la question porte sur les deux
        if y["type"] == "demande" and x["type"] == "contexte" and QUESTION.search(Z[y["id"]-1].strip()) and re.match(r"(?:mais|but|et|and) (?:que|juste|just|only|seulement|sans|without|pas)\b", Z[y["id"]-1]) and not re.search(r"[.!?\n]", u[x["fin"]-1:y["debut"]]): x["type"], y["type"] = "demande", "contrainte"
    _recapituler(L, Z, M); _taire(L, Z, vrai); _etats(L, Z, M, v, vrai); _lier(L, Z, M, u, vrai)
    return tuple(L)
def _phrase(z): W = _mots(z, z); return any(_sujet(W, i) for i in range(min(3, len(W)))) or bool(W) and any(_verbe(W, i) for i in range(1, min(6, len(W))) if not any(W[k][0] in SUB | {"pour", "for", "to"} for k in range(i)))

def _recapituler(L, Z, M):
    """Une phrase courte qui ne fait que redire (« 8 gobelets 12 serviettes ») : au moins trois mots pleins ou deux valeurs, presque tous deja dits plus haut."""
    for k, x in enumerate(L):
        if k < 1 or x["type"] in ("remplissage", "aparte", "secret", "recapitulatif", "raison") or re.search(r"\b(?:reste|garde|maintien\w*|stick\w*|keep\w*|stay\w*)\b", Z[k]) or CONDITION.match(Z[k].strip()) or len(M[k]) < 3 and not x["faits"] or len(Z[k].split()) > 16: continue
        A = set().union(*M[:k]); V = {f.forme for y in L[:k] for f in y["faits"]}
        if x["type"] == "fait" and x["faits"] and M[k] <= A and all(f.forme in V for f in x["faits"]) and len(Z[k].split()) < 7: x["type"] = "recapitulatif"; continue
        if len(M[k]) > 1 and len(M[k]-A) <= .2*len(M[k]) and x["faits"] and all(f.forme in V for f in x["faits"]) and not INTERDIT.match(Z[k]) and x["type"] in ("fait", "contexte", "contrainte"): x["type"] = "recapitulatif"
def _taire(L, Z, vrai):
    for k, x in enumerate(L):
        if x["type"] != "interdit" or not TAIRE.search(Z[k]) or TAIRE_SEUL.search(Z[k]): continue
        for j in range(k-1, max(-1, k-5), -1):
            if not vrai(L[j]): continue
            if L[j]["type"] in ("fait", "contexte", "raison") or L[j]["type"] == "demande" and re.match(r"(?:et |and )?(?:je |j'|i |i'm )", Z[j]) and any(y["type"] == "demande" for y in L if y is not L[j]): L[j]["type"] = "secret"; x["lie"] = L[j]["id"]
            elif L[j]["type"] == "interdit" and L[j]["lie"]: x["lie"] = L[j]["lie"]                            # deux consignes de suite sur le meme secret
            elif L[j]["type"] == "secret": x["lie"] = L[j]["id"]
            break
_ANNULABLE = ("demande", "contrainte", "interdit", "fait", "contexte")
def _etats(L, Z, M, v, vrai):
    def cible(k): return next((j for j in range(k-1, max(-1, k-4), -1) if vrai(L[j]) and L[j]["type"] in _ANNULABLE and L[j]["statut"] != "abandonne"), None)
    def tete(j):
        W = [w for w in re.findall(r"[a-z']+", Z[j]) if w not in FILL]; return W[0] if W else ""
    for k, x in enumerate(L):
        z = Z[k].strip(" ,.!")
        if RATURE.match(z) and x["type"] == "remplissage":                                                   # « laisse tomber » : vise ce qui precede
            j = cible(k)
            if j is None: continue
            x["lie"] = L[j]["id"]; repris = any(REPREND.search(Z[q]) for q in range(k+1, min(k+3, len(L))))
            L[j]["statut"] = "garde" if repris else "abandonne" if L[j]["type"] in ("demande", "contrainte", "interdit") or VIEUX.search(Z[j]) or not _phrase(Z[j]) else "incertain"
        elif G := _laches(z):                                                                                # « laisse tomber le bleu » : seulement si le bleu a ete demande plus haut
          for m, o in [(m, o) for m, O in G for o in O]:
            C = [j for j in range(k) if vrai(L[j]) and L[j]["statut"] == "garde" and o and o & M[j]]
            if not C and k and m.start() > 0 and o & _pleins(z[:m.start()]): x["statut"] = "incertain"        # demande et lache dans le meme morceau
            if C:
                d = [j for j in C if L[j]["type"] == "demande"] or C; x["type"] = "remplissage"; x["lie"] = L[d[-1]]["id"]; repris = REPREND.search(z[m.end("x"):]) or REPREND.search(z[m.start("x"):]) or any(REPREND.search(Z[q]) and (o & M[q] or q == k+1) for q in range(k+1, len(L)))
                tete1 = next((w for w in re.findall(r"[a-z]{3,}", Z[d[-1]]) if w not in IMP and _pleins(w)), ""); seul = (len(M[d[-1]]-o) <= 2 or bool(_pleins(tete1) & o)) and not (len(J := _objets(Z[d[-1]])) > 1 and any(_pleins(Z[d[-1]][p:q])-o for p, q in J if not o & _pleins(Z[d[-1]][p:q]))); L[d[-1]]["statut"] = "garde" if repris else "abandonne" if seul else "incertain"      # un bout seulement de la demande est lache : prudence
        elif RATE_COURT.match(z) and k+1 < len(L):                                                           # « open on the explosion, no, open on the quiet part »
            j = cible(k); n = next((q for q in range(k+1, len(L)) if vrai(L[q])), None)
            if j is None or n is None or not re.search(r"\b(?:non|nan|no|nah|nope|wait|attends?|actually|sorry|pardon|inverse|contraire|other way|oups|oops)\b", z): continue
            if L[j]["fin"] < x["debut"] and re.search(r"\?\s*$", L[j]["texte"]): continue                     # la reponse a sa propre question
            x["lie"] = L[j]["id"]; a, b = tete(j), tete(n)
            if re.search(r"\b(?:en fait|finalement) non\b|\bactually no\b", z) and (VIEUX.search(Z[j]) or FLOU.search(Z[j])): L[j]["statut"] = "abandonne"      # « j'avais pense a la livraison mais en fait non »
            elif a == b and (a in IMP or len(M[j] & M[n]) > 1) and not re.search(r"\b(?:inverse|contraire|other way)\b", z): L[j]["statut"] = "abandonne"
            elif FORT.search(z) or re.search(r"inverse|contraire|other way", z): L[j]["statut"] = "incertain" if L[n]["type"] != "recapitulatif" else "garde"
        elif (m := re.match(r"\W*(?:(?:ah|euh|oh|wait|attends?|actually|en fait|finalement|sorry|pardon) )"+("*" if k and RATE_COURT.match(Z[k-1]) else "+")+r"(?:non |nan |no )?,? ?(?:pas de |pas d'|no |plus de )(?P<x>[\w' -]{3,30})", z)):
            o = _pleins(m["x"].split(",")[0]); C = [j for j in range(k) if L[j]["type"] in ("demande", "contrainte", "fait", "contexte") and o and o & M[j]]
            if C: L[C[-1]]["statut"] = "abandonne" if len(M[C[-1]]) < 4 else "incertain"; x["lie"] = L[C[-1]]["id"]
        if x["statut"] == "garde" and x["type"] in ("demande", "contrainte", "fait", "interdit") and (FLOU.search(Z[k]) and not QUESTION.search(Z[k]) or VIEUX.search(Z[k][:22]) and any(TOURNE.search(Z[q]) or re.match(r"\W*(?:donc|du coup|so|mais|but)\b", Z[q]) for q in range(k+1, min(k+4, len(L))))): x["statut"] = "incertain"
        if re.fullmatch(r"\W*(?:a voir|on verra|not sure(?: yet)?|maybe|peut[- ]etre|j'hesite|we'll see|jsp|je sais pas)\W*", z) and (j := cible(k)) is not None: L[j]["statut"] = "incertain"; x["lie"] = L[j]["id"]
def _lier(L, Z, M, u, vrai):
    """Chaque precision a sa demande : le numero cite, puis les mots en commun, puis la plus proche."""
    D = [k for k, x in enumerate(L) if x["type"] == "demande"]; num = {m[1]: k for k in range(len(L)) if (m := re.match(r"\W*(\d{1,2}) ?[).]", Z[k]))}
    for k, x in enumerate(L):
        if x["lie"] or x["type"] in ("remplissage", "aparte"): continue
        if x["type"] == "demande":
            if (m := re.match(r"\W*(?:sinon|otherwise|alors|then)\b", Z[k])) and k and CONDITION.match(Z[k-1].strip()): x["lie"] = L[k-1]["id"]
            continue
        m = re.search(r"\b(?:for|pour)(?: the| le| la)? (?:number |n(?:umer)?o ?|point )?(\d{1,2})\b(?= |$|,)", Z[k][:40])
        if m and num.get(m[1], k) != k: x["lie"] = L[num[m[1]]]["id"]; continue
        q = next((j for j in range(k+1, len(L)) if vrai(L[j])), None); p = next((j for j in range(k-1, -1, -1) if vrai(L[j]) and L[j]["type"] != "secret"), None); s = lambda j: j is not None and not re.search(r"[.!?;\n]", u[min(L[j]["fin"], x["fin"])-1:max(L[j]["debut"], x["debut"])])
        cond = CONDITION.match(Z[k].strip())
        if cond or x["type"] == "raison":                                                                     # une condition, une raison : la phrase d'a cote
            tete = p is None or not s(p); j = q if q is not None and s(q) and (tete or cond and re.match(r"(?:et|mais|and|but) ", Z[k]) and L[q]["type"] in ("demande", "interdit", "contrainte") and not re.match(r"(?:et|mais|and|but|puis|then) ", Z[q]) or L[p]["type"] in ("contexte",) and cond) else p if p is not None else q
            if j is not None: x["lie"] = L[j]["id"]
            continue
        if not D: continue
        C = sorted(D, key=lambda d: (-len(M[k] & M[d]), abs(d-k)+(.5 if d > k else 0))); av = [d for d in D if d < k]
        x["lie"] = L[C[0] if M[k] & M[C[0]] else av[-1] if av else D[0]]["id"]

def voir(msg, lang="fr"):
    """Pour l'oeil : une ligne par unite."""
    return "\n".join(f"{x['id']:>2} {x['type'][:9]:<9} {x['statut'][:3]} {str(x['lie'] or '-'):>2} | {x['texte']!r} {[f'{f.nature}:{f}' for f in x['faits']]}" for x in decouper(msg, lang))
