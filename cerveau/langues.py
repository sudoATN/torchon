"""Deux gardes autour de Torchon, sans IA.
autre(texte) : le message est-il surement dans une autre langue que le francais ou l'anglais ? Alors aucune regle francaise ou anglaise ne doit le toucher.
proteger(texte) / rendre(sortie, coffre) : le code, les commandes, les liens et les messages d'erreur sortent du texte avant tout traitement, et reviennent a la lettre pres."""
import difflib, functools, re, unicodedata
# --- 1. les autres langues -------------------------------------------------------------------------------------------
NOMS = {"es": "Spanish", "pt": "Portuguese", "it": "Italian", "de": "German", "nl": "Dutch", "tr": "Turkish", "pl": "Polish", "ro": "Romanian", "ru": "Russian", "uk": "Ukrainian", "ar": "Arabic", "fa": "Persian", "he": "Hebrew", "el": "Greek", "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "hi": "Hindi", "th": "Thai"}
ECRITURES = (("CYRILLIC", "ru"), ("ARABIC", "ar"), ("HEBREW", "he"), ("GREEK", "el"), ("HIRAGANA", "ja"), ("KATAKANA", "ja"), ("CJK", "zh"), ("HANGUL", "ko"), ("DEVANAGARI", "hi"), ("THAI", "th"))
PETITS = {k: set(v.split()) for k, v in {      # les petits mots, ceux qu'on ne peut pas eviter en ecrivant une phrase
"es": "el la los las un una unos unas de del y o que en por para con sin pero no si es son esta este esto muy más mas mi mis tu tus me te se lo le les como cuando donde porque quiero quisiera necesito puedes puede hola gracias favor hacer haz hazme tengo tiene hay ser sea todo todos también tambien solo ya ahora mañana hoy yo él ella nosotros cómo qué cuál al está están estoy hagas ayuda ayúdame ayudame",
"pt": "o a os as um uma uns umas de do da dos das e ou que em no na nos nas por para pra com sem mas não nao sim é são sao está esta este isso isto muito mais meu minha meus minhas me te se como quando onde porque quero queria preciso você voce vocês pode olá ola oi obrigado obrigada favor fazer faça faz tenho tem ser seja tudo também tambem só já agora amanhã hoje eu ele ela nós qual ao à pelo pela estou ajuda",
"it": "il lo la i gli le un uno una di del della dei delle e o che in per con senza ma non sì è sono sta questo questa molto più mio mia miei mie mi ti si ci come quando dove perché perche voglio vorrei ho bisogno puoi può ciao grazie favore fare fammi hai ha essere sia tutto tutti anche solo già ora adesso domani oggi io lui lei noi quale al alla nel nella sul sulla da dal troppo aiuto aiutami",
"de": "der die das den dem des ein eine einen einem einer und oder dass in im für fur mit ohne aber nicht kein keine ist sind war sehr mehr mein meine meinen meinem meiner mich mir dich dir sich es wie wenn wo weil ich will möchte mochte brauche kannst kann hallo danke bitte machen mach habe hat haben sein alles auch nur schon jetzt morgen heute du er sie wir ihr was zu zum zur auf von vom bei nach aus um noch soll sollte können hilfe",
"nl": "de het een en of dat in voor met zonder maar niet geen is zijn was heel meer mijn me mij je jij jou jouw zich hoe wanneer waar omdat ik wil graag nodig kun kunt kan hallo hoi bedankt alsjeblieft maken maak heb heeft hebben alles ook alleen al nu morgen vandaag hij zij wij ze we wat te op van bij naar uit om nog moet er deze dit door over",
"tr": "bir ve veya ile için icin ama fakat değil degil çok cok daha bu şu o ne nasıl nasil neden niye ben sen biz siz benim bana beni seni var yok lütfen lutfen merhaba selam teşekkürler istiyorum istemiyorum olsun olmasın yap yapar mısın misin mı mi mu mü kadar gibi sonra önce şimdi simdi yarın bugün her hiç da de ki lazım gerek olarak en",
"pl": "i w na z do że ze nie jest są to się sie mnie mój moja moje mi dla bez ale lub czy jak kiedy gdzie bo chcę chce potrzebuję możesz mozesz cześć czesc dziękuję proszę prosze zrób mam ma być wszystko też tylko już teraz jutro dzisiaj ja ty on ona my co o od po przez bardzo więcej tego tym",
"ro": "și si în in pe cu fără fara dar nu este e sunt o un unei unui pentru că ca să sa mai foarte mea meu mei mele îmi mi te se cum când unde vreau doresc nevoie poți poti bună salut mulțumesc rog fă am are fi tot toate doar acum mâine azi eu tu el ea noi ce care la din de"}.items()}
FR_ = set("le la les un une des du de d et est que qui quoi pas pour dans je j tu il elle on nous vous ils mon ma mes ton ta tes son sa ses sur avec sans mais ou où ca ça c ce cette ces fait faire fais plus tout bien moi toi si en au aux se me te ne n y a à ai as été etre être comme aussi trop très tres donc car par veux veut peux peut faut suis sont était stp svp pk pr ds jsp ke ki koi slt salut bonjour merci juste mets met truc nan non oui quand comment pourquoi rien jamais leur lui".split())
EN_ = set("the a an and is are was were be to of in it that this for with my your you i not no but on do does make want like just all can could have has get so if or me we they he she what when how why where dont don't it's its i'm im from at by as there here please pls need should would will about into some any more very too then than out up one thing who u ur".split())
MOT = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*")
ORDRE = re.compile(r"(?i)^\W*(?:(?:stp|please|pls|tu peux|peux[- ]tu|can you|could you|hey|salut|ok)\W+)*(?:tradui\w*|corrige\w*|expliqu\w*|r[ée]sum\w*|r[ée]pon\w*|reformul\w*|r[ée][ée]cri\w*|am[ée]lior\w*|lis|dis|envoie|[ée]cris|translat\w*|correct|fix|explain|summari[sz]e|reply|answer|rewrite|improve|read|send|say|write)\b")
def _ecriture(texte):
    """Les alphabets : combien de lettres de chacun. Un caractere chinois vaut a peu pres une syllabe, donc trois lettres latines."""
    N = {}; latin = 0
    for c in texte:
        if not c.isalpha(): continue
        if c < "\u0250": latin += 1; continue
        n = unicodedata.name(c, ""); k = next((k for d, k in ECRITURES if n.startswith(d)), None)
        if k: N[k] = N.get(k, 0)+(3 if k in ("zh", "ja", "ko") else 1)
    if not N: return None, latin, 0
    if N.get("ja", 0)*8 > N.get("zh", 0): N["ja"] = N.get("ja", 0)+N.pop("zh", 0)      # le japonais melange les deux ecritures ; le chinois n'a jamais de kana
    k = max(N, key=N.get)
    if k == "ru" and re.search("[іїєґІЇЄҐ]", texte): k = "uk"
    if k == "ar" and len(re.findall("[پچژگیک]", texte)) > 1: k = "fa"
    return k, latin, sum(N.values())
def _points(M): return {k: sum(m in S for m in M) for k, S in {**PETITS, "fr": FR_, "en": EN_}.items()}
# 27/12 : langues de plus, et la demande en francais ou en anglais qui l'emporte sur les mots d'une autre langue (« que onda bro, can you fix el login »)
NOMS.update({"sv": "Swedish", "da": "Danish", "no": "Norwegian", "vi": "Vietnamese", "id": "Indonesian", "tl": "Filipino", "sw": "Swahili", "ht": "Haitian Creole", "sq": "Albanian", "hr": "Serbo-Croatian", "hil": "Hindi or Urdu in Latin letters", "arl": "Arabic in Latin letters"})
PETITS["es"] |= set("ayudas dame dime necesitas onda".split())
PETITS.update({k: set(v.split()) for k, v in {
"sv": "och att det som en på för med inte jag du vi ett är av till den har om kan min mitt mina din hej tack snälla vill ska men så mig dig skriva skriv gör göra behöver hjälp hjälpa hur vad från eller bara",
"da": "og at det som en et på for med ikke jeg du vi er af til den har om kan min mit mine din hej tak gerne vil skal men så mig dig skrive skriv lav lave brug hjælp hjælpe hvordan hvad fra eller bare",
"no": "og at det som en et på for med ikke jeg du vi er av til den har om kan min mitt mine din hei takk gjerne vil skal men så meg deg skrive skriv lag lage trenger hjelp hjelpe hvordan hva fra eller bare å",
"vi": "là một cho tôi bạn và không có được trong này với để người làm viết giúp gửi đến hãy xin cảm ơn muốn cần như thế nào của mình em anh nhé bài",
"id": "yang dan di ke dari untuk dengan ini itu saya aku kamu anda tidak nggak gak bisa tolong buat buatkan bikin mau ingin adalah akan sudah apa bagaimana gimana atau juga pada dalam ada terima kasih halo bantu tulis tuliskan lebih jangan",
"tl": "ang ng sa na ko mo ako ikaw ka ito yung po opo para at hindi wala gusto kailangan gawan gawin tulungan paano bakit salamat kami siya lang naman pa din rin kasi mga nang",
"sw": "na ya wa kwa ni za katika hii hiyo mimi wewe yangu yako wangu wako nataka naomba tafadhali nisaidie barua kuhusu jinsi gani habari asante kama lakini sana kuandika",
"ht": "mwen ou li nou yo pou nan ak pa se yon sa ki ke gen fè fe ede tanpri bezwen mesi kijan poukisa anpil te ap pral kapab vle konnen ekri bonjou sit let",
"sq": "dhe në një nje për per që qe nuk është eshte jam kam mund më të së ky kjo si çfarë cfare pse ju lutem faleminderit dua duhet shkruaj bëj bej ndihmo mua tim time me te mi",
"hr": "i u je da se na za ne što sto kako mi moj moja moje moju mog ti ja sam si su od do sa ali ili molim hvala možeš mozes napravi napiši napisi trebam treba želim zelim hoću hocu ovo ovaj pomozi mogu li samo nije",
"hil": "hai hain ka ki ke ko se mein main mera meri mere mujhe ek kya nahi nahin aur ye yeh wo woh kar karo karna karke raha rahi rahe tha thi bhai liye apne apna apni aap tum hum kaise kyu kyun bana banao do jo bhi par likhna likho chahiye accha acha batao samjhao kuch",
"arl": "bghit bghina dyal dial diali dyali dyalek f fi wach chno chnou chnowa kifach afak hadi hada ana nta nti rah rani raha kayn kayen makaynch walakin bezzaf bzaf bzef daba andi nakteb tekteb dir diri mochkil l men ma chi nheb brit abghi aktub ghedda wlidi khoya"}.items()})
DEMANDE = re.compile(r"(?i)(?<![\w'’-])(?:aidez?[- ]moi|m['’ ]aider?|(?:fais|fait|écris|ecris|dessine|explique|donne|trouve|montre)[- ](?:moi|un|une)|corrige (?:mon|ma|mes|ce|cette)|tradui[st](?:[- ]moi)? (?:en|ça|ca|ce|cette|le)|corriges? mon|refais|r[ée]pare|mets (?:moi|un|une|le|les|en)|tu peux|peux[- ]tu|(?:can|could|would) (?:you|u)|help me|fix (?:my|this|the|it)|make (?:me|my|it|a|the)|write (?:me|a|an|my)|(?:please|pls) (?:fix|make|write|help|translate|explain|correct|debug)|how (?:do|can) i|translate (?:this|to|it|into))(?![\w'’-])")
def autre(texte):
    """Le code de la langue si le message est surement ecrit, consigne comprise, dans une autre langue que le francais et l'anglais. Au moindre doute : None, Torchon fait comme d'habitude."""
    t = proteger(texte)[0] if re.search(r"[{}();=/\\@`$]", texte) else texte
    if ORDRE.match(t): return None                                                     # « traduis : hola ... » : la demande est francaise, seul le texte fourni est etranger
    k, latin, n = _ecriture(t)
    if n:
        dehors = [m.lower() for m in MOT.findall(t) if m[0] < "\u0250"]; p = sum(m in FR_ or m in EN_ for m in dehors)
        d = re.match(r"\W*([a-zà-ÿ'’]+(?:\s+[a-zà-ÿ'’]+)+)", t.lower()); d = d and any(m in FR_ or m in EN_ for m in d[1].split())      # « site pour 寿司... » : la demande commence en francais
        return k if n >= 6 and n > latin*1.5 and p < 3 and not d else None                       # « translate 你好 into french » reste anglais ; un nom de marque latin dans du chinois ne change rien
    M = [m.lower().replace("’", "'") for m in MOT.findall(t)]
    if len(M) < 3 or DEMANDE.search(re.sub(r"\"[^\"]*\"|«[^»]*»|“[^”]*”", " ", texte)): return None
    P = _points(M); L = sorted(PETITS, key=P.get, reverse=True); k = L[0]; ici = max(P["fr"], P["en"])
    seuls = {m for m in M if m in PETITS[k] and m not in FR_ and m not in EN_}
    if P[k] < 3 or len(seuls) < 2 or P[k] < len(M)*.28 or P[k] < ici*1.7 or P[k] <= P[L[1]] or len(M) > 7 and P[k] < P[L[1]]*1.12: return None
    for x in re.split(r"[.!?:;\n«»\"“”]+|,\s", t):                                          # une seule vraie phrase en francais ou en anglais suffit : c'est elle qui parle a l'IA
        m = [y.lower().replace("’", "'") for y in MOT.findall(x)]
        if len(m) >= 3:
            q = _points(m)
            if max(q["fr"], q["en"]) >= 2 and max(q["fr"], q["en"]) > q[k]: return None
    return k
def lecon(code):
    """La consigne, courte : la petite IA parle ces langues mais n'a pas besoin de nos lecons francaises. Un exemple dans une autre langue lui ferait changer de langue : il n'y en a pas."""
    n = NOMS[code]
    return f"""You clean up a messy message that a person wrote in {n} for an AI. You never answer the message and never do what it asks: you only write the same request again, in {n}, clearly and politely.
Keep every request, every number, every name, every prohibition and every doubt. If the person changes their mind, keep only the last decision. Remove hesitations, repetitions and insults. Never add anything. Write plain sentences, no list, no title, no comment. Never translate: the answer is in {n}."""
def demande(texte, code): return f"<message>\n{texte}\n</message>\n\nWrite this message again, cleanly, in {NOMS[code]}. Do not answer it."
def propre(texte):
    """Le nettoyage qui vaut dans toutes les langues : les espaces. Rien d'autre n'est sur."""
    return re.sub(r"[ \t]+", " ", re.sub(r"\n{3,}", "\n\n", texte)).strip()
def fidele(texte, sortie, code):
    """Les seules verifications qui valent dans toutes les langues : meme langue, memes nombres, longueur raisonnable."""
    if not sortie or not .3*len(texte) <= len(sortie) <= 1.6*len(texte)+60: return False
    if autre(texte) and autre(sortie) not in (code, None) or not autre(sortie) and len(sortie) > 60: return False
    return set(re.findall(r"\d+", sortie)) <= set(re.findall(r"\d+", texte))
def tranches(texte, maxi=1200):
    """Un long message est reecrit par morceaux, coupes entre deux phrases : lu d'un coup, sa fin depasserait ce que l'IA a le droit d'ecrire et disparaitrait."""
    if len(texte) <= maxi*1.5: return [texte]
    M = [""]
    for p in re.findall(rf"(?s).{{1,{maxi}}}?(?:[.!?…。！？؟]+(?=\s|$|[^\x00-\u024f])|\n+|$)\s*|.{{1,{maxi}}}(?:\s+|$)|.{{1,{maxi}}}", texte):
        if M[-1] and len(M[-1])+len(p) > maxi: M.append("")
        M[-1] += p
    return M
def reecrire(m, texte, code, flux=None, court=False):
    """m : le Moteur allume. Rend le message propre dans sa langue ; si l'IA s'egare sur un morceau, ce morceau revient d'origine, jamais autre chose."""
    t, coffre = proteger(texte); R = []; montrer = (lambda z: flux(rendre("\n\n".join(R+[z]), coffre, False))) if flux else None
    for x in tranches(t):
        s = m.dire(lecon(code), [], demande(x.strip(), code)+(" Make it as short as possible: every fact, number and prohibition stays." if court else ""), min(1600, 200+len(x)), .2, 7, flux=montrer)
        s = re.sub(r"</?message>", "", s).strip(); R.append(s if fidele(x, s, code) else propre(x))
    return rendre("\n\n".join(R), coffre)
def oublies(texte, sortie):
    """Un nombre ou un lien du message absent du resultat : oubli ou changement d'avis, le code ne peut pas trancher ici. On le montre sous le texte."""
    t, coffre = proteger(texte); vus = set(re.findall(r"\d+", sortie))
    return list(dict.fromkeys([x for x in re.findall(r"(?<![\w])\d+", t) if x not in vus]+[p for _, p in coffre["pieces"] if p not in sortie]))
# --- 2. le code ------------------------------------------------------------------------------------------------------
_P = r"\((?:[^()\n]|\((?:[^()\n]|\([^()\n]*\))*\))*\)"; _A = r"\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}"; _K = r"\[[^\[\]\n]*\]"; _Q = r"\"[^\"\n]*\"|'[^'\n]*'"
_ID = r"[A-Za-z_$@][\w$]*"; _AT = rf"(?:{_Q}|[-!&*~]?{_ID}(?:(?:\?\.|\.|::|->|:(?=\w+\())[\w$]+|{_P}|{_K}|<[\w:<>, ]+>(?=\())*|[a-z]\w*!(?:{_K}|{_P})|-?\d[\w.]*|{_P}|{_K}|{_A})"      # un « atome » : nom, appel, nombre, chaine
_OP = r"(?:===?|!==?|<=|>=|=>|->|&&|\|\||\?\?|<<|>>|[-+*/%.]=|[-+*/%<>&|^=]|\b(?:and|or|not in|in|is not|is)\b(?= [\w$\"']+(?:[(\[.]|\s*(?:[;:)]|$))))"
_EX = rf"{_AT}(?:\s*{_OP}\s*{_AT})*"
_MOTSQL = r"(?!(?:stp|svp|pls|please|marche|ca|ça|ne|est|is|bug|plante|mais|but|and|et|pour|it|trop|ram|help|aide)\b)"
_CMD = r"npm|npx|yarn|pnpm|pip3?|git|docker(?:-compose)?|kubectl|cargo|brew|apt(?:-get)?|winget|choco|conda|composer|gradle|dotnet|poetry|uv|gh|ffmpeg|curl|wget|ssh|scp|chmod|chown|mkdir|rm|cp|mv|ls|cd|grep|sed|awk|tar|python3?|py|node|deno|bun|java|javac|gcc|g\+\+|clang|make|cmake|psql|mysql|sqlite3|terraform|systemctl|adb|rojo|wally|ollama|bash|sh|powershell|pwsh|flutter|rustc|go|php|ruby"
_SOUS = {"git": "add|commit|push|pull|clone|checkout|switch|merge|rebase|reset|stash|status|log|diff|fetch|init|branch|tag|remote|revert|cherry-pick|config|restore", "npm": "install|i|run|start|test|ci|init|publish|uninstall|update|audit|exec", "pip": "install|uninstall|freeze|list|show", "docker": "run|build|compose|ps|exec|pull|push|logs|stop|images", "cargo": "build|run|test|add|new|check|install", "apt": "install|update|upgrade|remove", "go": "run|build|test|mod|get", "composer": "install|require|update", "kubectl": "get|apply|describe|logs|delete|exec", "terraform": "init|plan|apply|destroy", "dotnet": "build|run|test|new|add", "ollama": "run|pull|list|serve"}
_SOUS["yarn"] = _SOUS["pnpm"] = _SOUS["npm"]+"|add|dev|build"; _SOUS["pip3"] = _SOUS["pip"]; _SOUS["apt-get"] = _SOUS["brew"] = _SOUS["winget"] = _SOUS["conda"] = _SOUS["apt"]; _SOUS["docker-compose"] = "up|down|"+_SOUS["docker"]
FIN = set("et puis mais ou donc car stp svp pls please plz ca ça c cest marche marchait fonctionne plante plantait bug bugge bugue bloque rame dit affiche renvoie donne sort me te je tu il elle on ne n est pas pour dans avec sur sans qui que quoi pk pourquoi aide help and then but or so it it's says gives fails failed crashes hangs is does doesn't doesnt dont don't isn't not works working why how when because i my the a an with in on for to from merci thanks thx trop tout toujours sauf avant apres après apres-ca quand si le la les un une des du de au aux en comment what which j'ai jai fait rien".split())
ERREUR = re.compile(r"(?:(?:Uncaught |Unhandled |Fatal )?(?:[a-z]+\.)*[A-Z]\w*(?:Error|Exception|Warning)\b(?: \[\w+\])?:|npm ERR!|(?:fatal:|panic:|error(?: ?\[?[A-Z]+\d+\]?)?:|warning:|bash:|zsh:|ld:)(?=[^\n]*?(?:[;{}()/\\_`]|(?<!\w)'[^'\n]+'(?!\w))|[^\n]*?\b(?:not found|denied|repository|failed|undefined)\b)) ?[^\n]{2,220}")
QUEUE = re.compile(r"(?i)[.!?]\s+(?=[^\W\d_])|(?:[,.;!?]+\s+|\s+)(?=(?:pk|pourquoi|help|aidez?|stp|svp|pls|please|plz|j'\w+|je|tu peux|t'as|ça|ca|c'est|cest|mais|et (?:je|j'|ça|ca|du coup)|du coup|comment|que faire|quoi faire|why|how do|how can|what (?:do|does|is)|and (?:i|it)|but|can you|i (?:don't|dont|tried|have|get)|merci|thanks|when (?:i|my|the|it|we|you)|quand|lorsque|dès que|des que|alors|pourtant|donc|dis|dites|sauf que|parce que|tandis que|even (?:though|if|when)|although|though|whereas|because (?:i|my)|so (?:i|what|how|why|can|please)|tell me|explain|any idea|idk|jsp|explique)(?![\w']))")
CLE = re.compile(r"(?:[a-z]+\.)*KeyError: ?(?:'[^'\n]+'|\"[^\"\n]+\"|\d+)(?!\w)")      # KeyError ne dit jamais rien de plus que la cle : ce qui suit est la phrase de la personne
LIGNE = re.compile(r"^(?:\s+\S.*|\s*(?:(?:async )?def \w+\(.*|class \w+.*[:{]|(?:from [\w.]+ )?import [\w{*\"'].*|(?:if|for|while|elif|with|try|except|else)\b.*[:{]|@\w+.*|#include.*|return\b.*|\}.*|.*[;{]|.*\)\s*=>.*|[\w.\[\]]+ ?[-+*/]?= ?(?!\w+ \w+ \w+)\S.*|</?\w[^>]*>.*|(?:local |export |public |private |static )?(?:function|fn|func)\b.*\(.*|end\)?|.*\w\([^()]*\)))\s*$")
SURE = re.compile(r"[{}]\s*$|(?:\w\(|=|\.\w).*;\s*$|^\s*(?:break|continue|pass|end|\}\)?);?\s*$|^\s*(?:def|class|import|from \w+ import|return|const|let|var|local|function|fn|func|public|#include|</?\w)\b|\w\(.*\)|[=!<>]=|=>| = (?:[\"'\[{(\d]|\w+[(.\[]|new |True|False|None|null|true|false)")
_SEG = r"[^\s\\/,;:\"'<>|*?]+"; _PAS = r"(?!(?:et|puis|mais|ou|and|then|but|or|dans|pour|avec|sur|to|into|in|for|with|le|la|les|the|est|is|a|qui|that|not|pas|sans|without|from|depuis|vers|et|mets?|open|run|delete|remove|launch|start|read|check|fix|edit|change|rename|copy|move|use|find|send|add|write|make|create|put|show|keep|replace|convert|install|ouvrir|ouvre[sz]?|lance[rsz]?|supprime[rsz]?|efface[rsz]?|enleve[rz]?|enlève|vire|lire|lis|lisez|corrige[rz]?|modifie[rz]?|renomme[rz]?|copie[rz]?|deplace[rz]?|déplace[rz]?|utilise[rz]?|trouve[rz]?|envoie[rsz]?|ajoute[rz]?|ecris|écris|crée[rz]?|cree[rz]?|fais|montre[rz]?|garde[rz]?|remplace[rz]?|convertis|regarde[rz]?|vérifie[rz]?|verifie[rz]?|exécute[rz]?|execute[rz]?|demarre|démarre|imprime[rz]?)\b)"
CHEMIN = rf"(?<![^\s\"'«(])[A-Za-z]:\\(?:{_SEG}(?: {_PAS}{_SEG}){{0,3}}\\)*(?:{_SEG}\.\w{{1,5}}\b|{_SEG}(?: {_PAS}{_SEG}){{1,2}}\.\w{{2,5}}\b)"      # « C:\Mes documents\devis final.docx » : une espace dans un nom de dossier ou de fichier
FORMES = [(g, re.compile(r)) for g, r in (
    ("code", CHEMIN), ("code", rf"(?<![^\s\"'«(])[A-Za-z]:\\(?:{_SEG}(?: {_PAS}{_SEG}){{0,3}}\\)+{_SEG}(?<![.!?])"),
    ("code", r"(?s)```.*?(?:```|\Z)"), ("code", r"`[^`\n]+`"),
    ("page", r"(?i)\b(?:https?|ftp|wss?|file)://[^\s«»\"<>]*[^\s«»\"<>.,;:!?)'\]]|\bwww\.[\w-]+\.[^\s«»\"<>]*[^\s«»\"<>.,;:!?)'\]]|\blocalhost:\d+[\w/.?=&-]*\b|\b[\w-]{1,60}(?:\.[\w-]{1,60}){0,4}\.(?:com|fr|org|net|io|dev|ch|gg|tv|eu|edu|gov|uk)/[^\s«»\"<>]*[^\s«»\"<>.,;:!?)'\]]"),
    ("mail", r"(?i)\b[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}\b"),
    ("code", r"(?is)\bselect\s+(?:distinct\s+)?(?:\*|[\w.]+(?:\([^)\n]*\))?(?:\s+as\s+\w+)?(?:\s*,\s*(?:\*|[\w.]+(?:\([^)\n]*\))?(?:\s+as\s+\w+)?))*)\s+from\s+[\w.\"`]+(?:\s+(?:as\s+)?(?!where\b|left\b|right\b|inner\b|full\b|cross\b|outer\b)\w+(?=\s+(?:left|right|inner|outer|full|cross|join|where|group|order)\b))?"
             rf"(?:\s+(?:(?:left|right|inner|outer|full|cross)\s+)*join\s+[\w.]+(?:\s+(?!on\b)\w+)?\s+on\s+[\w.]+\s*=\s*[\w.]+|\s+(?:where|having|and|or)\s+(?:not\s+)?[\w.]+(?:\([^)\n]*\))?\s*(?:=|!=|<>|<=|>=|<|>|like|in|is(?: not)?)\s*(?:'[^']*'|\([^)]*\)|[\w.:$?]+)|\s+(?:group|order)\s+by\s+{_MOTSQL}[\w.]+(?:\s*,\s*[\w.]+)*(?:\s+(?:asc|desc))?|\s+limit\s+\d+)*;?"),
    ("code", r"(?is)\binsert\s+into\s+[\w.]+\s*(?:\([^)]*\))?\s*values\s*\([^)]*\)(?:\s*,\s*\([^)]*\))*;?|\bupdate\s+[\w.]+\s+set\s+[\w.]+\s*=\s*(?:'[^']*'|[\w.+*-]+)(?:\s*,\s*[\w.]+\s*=\s*(?:'[^']*'|[\w.+*-]+))*(?:\s+where\s+[\w.]+\s*(?:=|<|>|!=)\s*(?:'[^']*'|[\w.]+))?;?|\bdelete\s+from\s+[\w.]+\s+where\s+[\w.]+\s*(?:=|<|>|!=)\s*(?:'[^']*'|[\w.]+);?|\b(?:create|alter|drop)\s+table\s+(?:if (?:not )?exists\s+)?[\w.]+\s*(?:\((?:[^()]|\([^()]*\))*\);?|;)|(?-i:\b(?:DROP|ALTER) TABLE (?:IF EXISTS )?[\w.]+;?)"),
    ("code", r"<(\w[\w-]*)(?:\s[^<>\n]*)?>.*</\1>|<\w[\w-]*(?:\s+[\w:@-]+=(?:\"[^\"\n]*\"|'[^'\n]*'|\{[^{}\n]*\}))+\s*/?>|</?(?:div|span|p|br|hr|img|a|ul|li|h[1-6]|body|head|html|script|style|input|button|form|table|tr|td|section|nav|main|header|footer)\s*/?>"),
    ("code", rf"(?m)(?:(?<=\s)|^)(?:[.#@:]?[a-zA-Z][\w-]*[ ,>]*)?(?<![\w])[.#@]?[\w-]*\s*\{{\s*(?:[\w-]+\s*:\s*[^{{}};\n]+;\s*)+(?:[\w-]+\s*:\s*[^{{}};\n]+)?\}}"),      # css
    ("code", rf"\b(?:async )?def \w+{_P}(?: ?-> ?[\w\[\], .]+)?:(?: *(?:return\b|pass\b|yield\b|print(?=\())(?: *{_EX})?)?|\bfor \w+(?:, ?\w+)* in {_AT}: *(?:{_EX})?|\b(?:if|while|elif) {_AT}(?:\s*{_OP}\s*{_AT})+: *(?:(?:return |break|continue|pass)?(?:{_EX})?)|\blambda [\w, ]*: *{_EX}|\bfrom [\w.]+ import [\w*]+(?:, ?\w+)*|\bimport (?:[\w{{}}*, ]+ from (?:{_Q})|\w+ as \w+|\w+\.\w[\w.]*)"),
    ("code", rf"\b(?:(?:public|private|protected|static|final|async|export|default|inline|override|virtual|const) )*(?:function|func|fn|fun|void|int|bool|string|String)\b ?(?:\([\w *]+\) )?\w*{_P}(?: ?(?:->|:) ?[^{{}};\n]{{1,40}}?| ?[\w<>\[\]*&?]+)? ?{_A}"),
    ("code", rf"\b(?:for|if|while|switch|foreach) ?{_P} ?(?:{_A}|(?={_ID}[\w.]*\()(?:{_EX});?)"),
    ("code", rf"\b(?:const|let mut|let|var|val|local|auto|final|static|int|float|double|char|bool|boolean|string|String|long|unsigned|size_t|u32|i32|dim) [*&]?\w+(?:, ?\w+)*(?: ?: ?[\w<>\[\]?&:, |]+?)? ?:?= ?(?:new |await |not )?{_EX};?(?:(?<=;) ?(?={_ID}[^\s]*[(=;]){_EX};)*"),
    ("code", rf"\b[A-Za-z_]\w*(?:::\w+)+(?:<[^\n]*?>+)?(?:{_P})?(?: \w+(?:{_P})?;)?(?: ?{_AT};)*(?:\s*(?:<<|>>)\s*{_AT})*;?"),
    ("code", rf"(?:\becho |\bprint |\breturn |\bputs )?\$\w+(?:(?:->|::)\w+(?:{_P})?|{_K})+(?: ?={{1,3}} ?{_EX})?;?|\b\w+!(?:{_K}|{_P});?|\$\w+ ?={{1,3}} ?{_EX};?|\$[{{(][^\n}})]*[}})]|\$[A-Za-z_]\w*"),
    ("code", rf"\b[\w.$]{{0,60}}\w ?\{{ ?\|[\w, ]+\|[^{{}}\n]*\}}|\b\w{{1,40}}(?:\.\w{{1,40}}){{1,4}} do \|[\w, ]+\|.*?\bend\b"),
    ("code", rf"(?:\bawait |\breturn |\bnew |\bputs |\bexport )?(?:\b{_ID}|(?<=\s)\$)(?:(?:\?\.|\.|::|->|:)[\w$]+|{_K}|(?<=\w){_P})*(?:(?<=[a-z\d_$\]][\w$])|(?<=[\w$\]])){_P}(?:(?:\?\.|\.|::|->|:)[\w$]+(?:{_P})?|{_K})*(?: ?(?:===?|!==?|=>|<=|>=|&&|\|\||[-+*/%<>=]) ?{_AT})*;?"),
    ("code", rf"(?:\b\w+ ?= ?)?\[[^\[\]\n]* for [^\[\]\n]* in [^\[\]\n]*\]|\b(?:struct|enum|interface|union|class|type|trait|impl) \w[\w<>]*(?: ?=)? ?{_A};?|\b(?:export |set )?[A-Z_]{{3,}}=(?=\S*[$/\\])\S+"),
    ("code", r"\b(?:padding|margin|color|background|font|border|width|height|display|position|z-index|flex|grid|gap|opacity|transform|transition|overflow|text|line|max|min|align|justify)(?:-[a-z]+)*: ?[^;:\n]{1,40};"),
    ("code", rf"\{{\s*(?:[\"'][^\"'\n]*[\"']|[\w$]+)\s*:(?:[^{{}}]|{_A})*\}}|\[\s*(?:{_A}\s*,?\s*)+\]"),
    ("code", r"(?<!\S)(?:[A-Z][a-z]+-[A-Z]\w+)(?: (?:-\w+|\"[^\"\n]*\"|'[^'\n]*'|\{[^{}\n]*\}|\||[A-Z][a-z]+-[A-Z]\w+|[\w.:\\/*$]+(?= [-|{]|$|[,.;]| (?:et|and|marche|trop|mais|but)\b)))+"),
    ("code", r"(?<!\S)(?:[A-Za-z]:[\\/][^\s,;\"'<>|*?]*|\\\\[\w.-]+\\[^\s,;\"]+|(?:~|\.{1,2})?/(?:[\w.@-]+/)*[\w.@-]+(?:/|\b)(?<!/\d)|(?:[\w.@-]+[\\/]){1,}[\w@-]+\.(?!\d)\w{1,8}\b)"),
    ("code", r"(?<!\S)(?=\S*[\\\[^$])(?=\S*(?:\\[dwsbDWSB.]|\[[^\]\s]+\][+*?{]|\.\*|\)\?|\+\$|\$/))\S{3,}(?<![,.;!])"),      # expression reguliere : un mot sans espace avec ses signes
    ("code", r"\b0x[0-9A-Fa-f]{2,}\b"))]
CMD = re.compile(rf"(?:(?<=[\s:(>$])|^)(?:sudo )?(?P<c>{_CMD}) +(?=\S)", re.M)
LIENS = ("|", "&&", "||", ">", ">>", "<"); TOKEN = re.compile(r"\"[^\"\n]*\"\S*|'[^'\n]*'(?!\w)|\$\([^()\n]*\)\S*|\S+")
# Ce qui n'est pas abime par le code reste visible, pour que l'IA comprenne ; on surveille seulement qu'il revienne a la lettre.
VEILLE = re.compile(r"(?<![\w#&])#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{3,4})\b(?=.*)|\brgba?\([\d., %]+\)|%[A-Z_]{3,}%|\b[A-Z][A-Z0-9]*_[A-Z0-9_]+\b(?:=\S*[^\s,.;!?])?|\b[A-Z]{3,}=\S*[^\s,.;!?]|\b[a-z]\w*(?:_\w+)+\b|\b[a-z]{2,}(?:[A-Z][a-z0-9]+)+\b|\b[\w-]+[=~><]=[\d.]+\w*\b|\bv?\d+\.\d+\.\d+(?:[-.]\w+)*\b|(?<![\w.])\.[a-z]{2,}(?:\.[a-z]+)*\b")
def _commandes(t):
    """Une commande va jusqu'au premier mot de la phrase qui reprend. Sans option, chemin ni sous-commande connue, ce n'est qu'un mot : « docker c'est complique »."""
    for m in CMD.finditer(t):
        c = m["c"]; i = m.end(); S = _SOUS.get(c); fin = None; preuve = False; n = 0; avant = ["", ""]; ligne = t.find("\n", i); ligne = len(t) if ligne < 0 else ligne
        for x in TOKEN.finditer(t, i, ligne):
            w = x[0]; nu = w.rstrip(",.;!?:)"); signe = bool(re.match(r"-{1,2}\w|--$|[\"'$|>&<~]|\.?\.?/|\.$|\d+:\d+", w) or re.search(r"[/\\=@]|\w\.[a-z]\w{0,4}$|\w-\w", nu) and "'" not in w and not re.fullmatch(r"v?\d[\w.]*|\d+[/-]\d+(?:[/-]\d+)?|\w{1,3}/\w{1,3}", nu))      # « node v18.2.0 » est un numero, pas une commande
            if n == 0 and S: 
                if not re.fullmatch(S, nu): break
                preuve = nu not in ("push", "pull", "merge", "commit", "add", "log", "run", "build", "start", "test", "update", "i", "list", "show", "status", "check", "new", "stop", "tag", "branch", "switch", "install", "remove", "reset", "remote", "get", "mod", "serve", "plan", "apply", "require", "describe", "delete", "exec", "add")      # « git push ca bug » : deux mots deja intacts, rien a cacher
            elif avant[1] in LIENS or avant[0] == "|": signe = True                             # ce qui suit une barre ou un chevron est encore la commande
            elif not signe and (nu.lower() in FIN or n == 0 and not re.fullmatch(r"mkdir|rm|chmod|ssh|npx|[+]x", c)): break      # « composer un morceau », « make a list » : le premier mot apres doit avoir l'air d'un argument
            elif not signe and not re.fullmatch(r"[\w.:$-]+", nu): break
            preuve = preuve or signe or n == 1 and bool(S) and c != "go"; avant = [avant[1], w]; fin = x.start()+len(nu)+(w[len(nu):len(nu)+1] == ";"); n += 1
            if nu != w or n > 24: break
        if fin and preuve: yield m.start(), fin
def _blocs(t):
    """Du code colle sur plusieurs lignes : au moins deux lignes de suite, dont une qui ne trompe pas. Les lignes gardent leur retrait."""
    if t.count("\n") < 1: return
    L = t.split("\n"); pos = [0]
    for l in L: pos.append(pos[-1]+len(l)+1)
    i = 0
    while i < len(L):
        j = i
        while j < len(L) and (LIGNE.match(L[j]) or not L[j].strip() and j > i): j += 1
        while j > i and not L[j-1].strip(): j -= 1
        if j-i >= 2 and sum(bool(SURE.search(l)) for l in L[i:j]) >= max(1, (j-i)*.4): yield pos[i], pos[j]-1
        i = max(j, i+1)
def _erreurs(t):
    for m in ERREUR.finditer(t):
        if k := CLE.match(m[0]): yield m.start(), m.start()+k.end(); continue
        d = 5 if m[0].startswith("npm") else m[0].find(":")+2; q = QUEUE.search(m[0], d+5); s = m[0][:q.start()] if q else m[0]; yield m.start(), m.start()+len(s.rstrip(" ,.!?"))
PAROLE = re.compile(r"(?!(?:print|len|str|int|sqrt|abs|log|type|set|list|exp|sin|cos)\()[^\W\d_]{3,}\((?:(?:s|e|es|ne|nes|le|les|te|tes|ve|se|x|euse|rice|trice)|[\wà-ÿ'’-]+(?: [\wà-ÿ'’-]+)+)\)s?")
def faux(p):
    """« bon(ne) », « kart(mais en mieux) » : une parenthese collee a un mot n'est pas un appel de fonction."""
    return bool(PAROLE.fullmatch(p))
COLLE = re.compile(r"[A-Za-zÀ-ÿ\d_]")
def morceaux(t):
    """Les pieces a mettre a l'abri, de gauche a droite, sans chevauchement : la premiere forme trouvee gagne, une forme plus large avale les petites."""
    Z = [("code", *z) for z in _blocs(t)]+[("message", *z) for z in _erreurs(t)]+[("code", *z) for z in _commandes(t)]
    Z += [("code", *m.span()) for m in re.finditer(r"[!-~]{300,}", t)]; court = re.sub(r"[!-~]{300,}", lambda m: " "*len(m[0]), t)      # un pave sans espace (image en texte, code minifie) : garde tel quel, et jamais relu par les formes, trop lentes dessus
    for g, r in FORMES: Z += [(g, m.start(), m.end()) for m in r.finditer(court) if m.end() > m.start()]
    for i, (g, a, b) in enumerate(Z):                                                        # « df$pk » : une piece ne commence ni ne finit jamais au milieu d'un mot, sinon « dfcode_1 » ne serait plus reconnu
        while a and (COLLE.match(t[a-1]) and (t[a] == "$" or COLLE.match(t[a])) or t[a] in "`{(" and re.match(r"[A-Za-z\d_]", t[a-1])): a -= 1
        while b < len(t) and COLLE.match(t[b]) and COLLE.match(t[b-1]): b += 1
        while g == "page" and t[b:b+1] == ")" and t.count("(", a, b) > t.count(")", a, b): b += 1      # « .../wiki/Paris_(Texas) » : la parenthese est a l'adresse
        Z[i] = (g, a, b)
    R = []
    for g, a, b in sorted(Z, key=lambda z: (z[1]-z[2], z[1])):                               # les plus longues d'abord
        if g == "code" and faux(t[a:b]) or not t[a:b].strip() or any(a < d and b > c for _, c, d in R): continue
        a += len(t[a:b])-len(t[a:b].lstrip()) if "\n" not in t[a:b] else 0; R.append((g, a, a+len(t[a:b].rstrip())))
    return _grouper(t, sorted(R, key=lambda z: z[1]))
def _grouper(t, R):
    """Des lignes entieres de code qui se suivent sont un seul code : trois cents pieces noyaient l'IA et bloquaient l'affichage. Des chemins ou des noms, un par ligne, restent separes : ce peut etre une liste."""
    S = []
    for g, a, b in R:
        d = t.rfind("\n", 0, a)+1; f = t.find("\n", b); f = len(t) if f < 0 else f; signes = g == "code" and t[a] != "`" and len(SIGNES.findall(t[a:b])) > 1; seule = signes and not t[d:a].strip() and not t[b:f].strip()
        if S and (c := t[S[-1][2]:a]).isspace() and (seule and S[-1][3] or signes and S[-1][4] and "\n" not in c): S[-1][2:4] = b, not t[t.rfind("\n", 0, S[-1][1])+1:S[-1][1]].strip() and not t[b:f].strip()
        else: S.append([g, a, b, seule, signes])
    for z in S:                                                                              # le retrait de la premiere ligne fait partie du code
        if z[3] and "\n" in t[z[1]:z[2]]: z[1] = t.rfind("\n", 0, z[1])+1; z[2] = f if (f := t.find("\n", z[2])) >= 0 else len(t)
    return [(g, a, b) for g, a, b, *_ in S]
SIGNES = re.compile(r"[(){};=]")
def proteger(texte):
    """Rend (texte, coffre). Sans code, le texte revient strictement identique et le coffre est vide."""
    R = morceaux(texte); V = list(dict.fromkeys(m[0] for m in VEILLE.finditer(texte) if not any(a <= m.start() < b for _, a, b in R)))
    if not R: return texte, {"pieces": [], "veille": V}
    pris = lambda n: re.search(rf"(?i)\b{n}[ _-]?\d", texte); N = {g: next((n for n in L if not pris(n)), "zq") for g, L in (("code", ("code", "extrait", "bloc")), ("page", ("page", "adresse", "url")), ("mail", ("mail", "courriel", "contact")), ("message", ("message", "alerte", "journal")))}      # « la page 1 du pdf » : on change de nom
    s, i, P = "", 0, []
    for g, a, b in R:
        n = f"{N[g]}_{len(P)+1}"; P.append((n, texte[a:b])); s += texte[i:a]+n; i = b
    return s+texte[i:], {"pieces": P, "veille": V, "points": {n for (n, _), (_, _, b) in zip(P, R) if texte[b:b+1] == "."}, "signes": {n for (n, _), (_, a, b) in zip(P, R) if texte[max(0, a-1):a] in ("*", "`") or texte[b:b+1] in ("*", "`")}}      # le point que la personne a mis elle-meme apres une piece n'est pas un ajout de l'IA
_AVANT = r"(?:(?<![a-z\d_])|(?<=[a-z]_\d)|(?<=[a-z]_\d\d)|(?<=[a-z]_\d\d\d))"      # « code_3code_4 » : deux codes colles donnent deux reperes colles, le second sortait tel quel
@functools.lru_cache(4096)
def _re(n): a, b = n.split("_"); return re.compile(rf"(?i)[`*]*{_AVANT}{a}[ _\\-]*{b}(?!\d)[`*]*")      # colle a un caractere chinois ou japonais, « code_1 » reste reconnu
@functools.lru_cache(64)
def _reperes(P):
    """Tous les reperes en une seule expression, chaque nom avec ses numeros : le texte n'est lu qu'une fois, quel que soit le nombre de pieces."""
    N = {}
    for n in P: x, y = n.split("_"); N.setdefault(x, []).append(y)
    return re.compile(r"(?i)[`*]*"+_AVANT+"(?:"+"|".join(rf"{x}[ _\\-]*(?:{'|'.join(L)})" for x, L in N.items())+r")(?!\d)[`*]*") if N else None
_NOM = re.compile(r"([^\W\d_]+)[ _\\-]*(\d+)"); _BOUT = re.compile(r"\.(?=\s*(?:\n|$))"); _PT = re.compile(r"\.(?=\s)")
def _nom(m): x = _NOM.search(m[0]); return f"{x[1].lower()}_{x[2]}"
_JET = re.compile(r"\w+|[^\w\s]"); _GUIL = "'\"’‘“”«»"; PHRASE = re.compile(r"[^\W\d_]{2,}(?:,? [^\W\d_]+){4}")
def _recrit(n, p, s):
    """La meme piece ecrite avec d'autres espaces ou d'autres guillemets : « KeyError : « niveau » » est « KeyError: 'niveau' »."""
    J = _JET.findall(p) if len(p) < 3000 and not re.match(r"(?:page|adresse|url|mail|courriel|contact)_", n) else []
    if len(J) < 3 or not all(j.lower() in s for j in J if j[0].isalnum()): return None         # s en minuscules : presque toujours un mot manque, et rien n'est compile
    return re.compile(r"(?i)(?<!\w)"+"".join((r"\s+" if i and re.match(r"\w", j) and re.match(r"\w", J[i-1]) else r"\s*" if i else "")+(f"[{_GUIL}]" if j in _GUIL else re.escape(j)) for i, j in enumerate(J))+r"(?!\w)")
def _corrigee(p, s):
    """Une piece qui contient une vraie phrase, rendue en clair et a peine corrigee : presque tous ses mots, dans l'ordre, au meme endroit, et tous ses nombres. Du code sans phrase, lui, doit etre exact."""
    if not PHRASE.search(p): return False
    A, B = ([x.lower() for x in re.findall(r"\w+", z)] for z in (p, s)); E = set(B)
    if len(A) > 1500 or sum(x in E for x in A) < .85*len(A) or any(x.isdigit() and x not in E for x in A): return False
    M = [m for m in difflib.SequenceMatcher(None, A, B, False).get_matching_blocks() if m.size]
    return sum(m.size for m in M) >= .85*len(A) and M[-1].b+M[-1].size-M[0].b <= 1.3*len(A)+3
def _absentes(s, coffre): return _absentes_(s, tuple(map(tuple, coffre["pieces"])))
@functools.lru_cache(32)
def _absentes_(s, P):
    r = _reperes(tuple(n for n, _ in P)); V = {_nom(m) for m in r.finditer(s)} if r else ()
    return [(n, p) for n, p in P if n not in V and p not in s]
def manquants(sortie, coffre): return list(_manquants(sortie, tuple(map(tuple, coffre["pieces"]))))
@functools.lru_cache(32)
def _manquants(s, P): return [p for n, p in _absentes_(s, P) if not ((r := _recrit(n, p, s.lower())) and r.search(s)) and not _corrigee(p, s)]      # demande une fois par piece, pour le meme texte
def rendre(sortie, coffre, perdus=True):
    """Remet chaque piece a sa place, a la lettre pres. Un bloc de code de plusieurs lignes que l'IA a oublie est ajoute a la fin. Un mot de code, une commande, un lien absents peuvent etre un changement d'avis : manquants() les signale, une note le dit."""
    s = sortie; reste = []; D = dict(coffre["pieces"]); points = coffre.get("points", ())
    if not D: return _casse(s, coffre)
    for n, p in _absentes(s, coffre):                                                       # deja rendu (« plus court ») ou ecrit en clair par l'IA : ne pas le mettre deux fois
        r = _recrit(n, p, s.lower()); z = r.sub(lambda m: p, s) if r else s
        if z != s: s = z
        elif perdus and not _corrigee(p, s): reste.append((n, p))
    S, i = [], 0
    for m in _reperes(tuple(n for n, _ in coffre["pieces"])).finditer(s):
        n = _nom(m); p = D[n]; a, b = m.span()
        if n in coffre.get("signes", ()): a += len(m[0])-len(m[0].lstrip("*`")); b -= len(m[0])-len(m[0].rstrip("*`"))      # « 5*cos(x) » : l'etoile est de la personne, pas une decoration de l'IA
        S.append(s[i:a]); i = b
        if n not in points and (_BOUT.match(s, b) or p[-1] in ";}" and _PT.match(s, b)): i = b+1      # le point final ajoute par l'IA ferait partie de la commande
        S.append(p if "\n" not in p or p[0] == "`" else ("" if not a or s[a-1] == "\n" else "\n")+p+("" if i >= len(s) or s[i] == "\n" else "\n"))
    s = "".join(S)+s[i:]
    for n, p in reste:
        if "\n" in p.strip() and re.match(r"(?:code|extrait|bloc|message|alerte|journal|zq)_", n): s = s.rstrip()+"\n"+p
    return _casse(s, coffre)
def _casse(s, coffre):
    for v in coffre["veille"]:                                                              # « #1A2b3c », « Tmp_pk » : seule la casse a bouge, on remet l'original
        if v not in s: s = re.sub(r"(?<!\w)"+re.escape(v)+r"(?!\w)", lambda m: v, s, flags=re.I)
    return s
def rendre_tout(x, coffre):
    """Pour les cartes, les questions et les doutes : remet les pieces partout, sans rien ajouter."""
    if isinstance(x, str): return rendre(x, coffre, False)
    if isinstance(x, dict): return {k: rendre_tout(v, coffre) for k, v in x.items()}
    return type(x)(rendre_tout(v, coffre) for v in x) if isinstance(x, (list, tuple)) else x
