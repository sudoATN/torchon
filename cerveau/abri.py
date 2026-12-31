"""Un nom de fichier, un site, un @pseudo ou un #mot-cle est un fait : aucune regle de langue ne doit le toucher (« config.json » devenait « configuration.json », « stp.py » « s'il te plait.py »).
Pendant le travail, un mot inconnu de tous les dictionnaires le remplace ; le nom revient ensuite a la lettre pres. L'IA, elle, lit toujours le vrai nom."""
import re, functools
EXT = ("jsonc?|ya?ml|toml|ini|cfg|conf|env|lock|xml|html?|css|scss|less|jsx?|tsx?|mjs|cjs|vue|svelte|pyw?|ipynb|rb|php|java|kts?|swift|rs|cpp|hpp|cs|luau?|gd|dart|sql|db|sqlite3?|sh|ps1|bat|cmd|exe|msi|dll|apk|ipa|dmg|iso|jar|bin|dat|bak|tmp|log|txt|mdx?|rst|csv|tsv|xlsx?|docx?|odt|ods|pptx?|pdf|epub|rtf|pages|"
       "png|jpe?g|gif|svg|webp|bmp|ico|heic|tiff?|psd|xcf|fig|blend|fbx|obj|stl|gltf|glb|rbxlx?|rbxmx?|unity|prefab|ttf|otf|woff2?|mp[34]|mkv|avi|mov|webm|wav|ogg|flac|m4a|aac|mid|flp|als|zip|rar|7z|tar|gz|tgz|srt|vtt|ics|vcf|eml|torrent|pem|key|crt|"
       "com|org|net|fr|ch|be|uk|eu|io|dev|app|gg|tv|ai|edu|gov|(?<!pas\\.)(?<!oui\\.)(?<!non\\.)(?<!moi\\.)(?<!toi\\.)(?<!bon\\.)(?<!fait\\.)(?<!bien\\.)(?:ca(?=\\s+(?!(?:m|t|s|l|n|y|ne|me|te|se|le|la|les|lui|nous|vous|marche\\w*|fait|va|vaut|veut|est|a|etait|sera|serait|donne|prend|coute|coûte|sert|suffit|change|depend|dépend|doit|peut|reste|tient|bloque|rate|plante|craint|pue|sent|passe|bouge|m'|t'|s'|n'|l')(?!\\w))\\w)|(?:ca|co|lu|bio|nl|es|it|de|us)(?=/\\w|[,;!?)]|\\.?(?:\\s*$|\\n)|\\.\\s|\\s+(?:et|ou|and|or|pour|for|puis|avec|with)\\b))")      # « meteo.ca » est un site, « je comprends pas.ca marche » non
NOM = re.compile(rf"(?i)(?<![\w@#./\\:-])(?:[\w-]+(?:\.[\w-]+)*\.(?:{EXT})(?![\w-]|\.\w)|[@#](?=[\w.-]*[^\W\d_])\w+(?:[.-]\w+)*)")
JETON = re.compile(r"(?i)zq([a-j]+)q(?![a-z])")
_LONGS = re.compile(r"\s{60}|(\W{1,3}?)\1{59}|([^\W\d_])\2{59}")
def serrer(t):
    """Pour LIRE un message, jamais pour ecrire : un tableur ou une page collee porte des milliers de blancs, de points ou « aaaa », les expressions y passaient des minutes et la fenetre se figeait. Un retrait de code ou un trait de tableau (moins de 60 signes) et un bloc ``` ne sont pas touches."""
    if not _LONGS.search(t): return t
    def f(x): return re.sub(r"([^\W\d_])\1{59,}", lambda m: m[1]*6, re.sub(r"(\W{1,3}?)\1{59,}", lambda m: m[1]*3, re.sub(r"\s{60,}", lambda m: "\n\n" if m[0].count("\n") > 1 else "\n" if "\n" in m[0] else " ", x)))
    return "".join(x if i % 2 else f(x) for i, x in enumerate(re.split(r"(```.*?(?:```|$))", t, flags=re.S)))
def _nom(i): return "zq"+"".join("abcdefghij"[int(c)] for c in str(i))+"q"
def cacher(t):
    """(texte, noms). Sans nom a proteger, le texte revient tel quel."""
    if "." not in t and "@" not in t and "#" not in t or JETON.search(t): return t, []
    N = []
    def f(m):
        if m[0] not in N: N.append(m[0])
        return _nom(N.index(m[0]))
    return NOM.sub(f, t), N
def remettre(x, N):
    if not N: return x
    if isinstance(x, (tuple, list)): return type(x)(remettre(y, N) for y in x)
    return JETON.sub(lambda m: N[i] if (i := int("".join(str("abcdefghij".index(c)) for c in m[1].lower()))) < len(N) else m[0], x) if isinstance(x, str) else x
def a_l_abri(decisions=None, lire=True):
    """Decorateur : f(texte, ...) travaille sur le texte masque. decisions : rend la liste ou f note les changements d'avis, a demasquer aussi. lire=False : f recoit le texte rendu a la personne, qui garde tous ses blancs."""
    def d(f):
        @functools.wraps(f)
        def g(texte, *a, **k):
            texte = serrer(texte) if lire else texte; t, N = cacher(texte)
            if not N: return f(texte, *a, **k)
            for i, z in enumerate(a):                                                        # une liste recue en argument recoit des decisions : elles aussi reviennent avec le vrai nom
                if isinstance(z, list): n = len(z); r = remettre(f(t, *a, **k), N); z[n:] = [remettre(x, N) for x in z[n:]]; return r
            r = remettre(f(t, *a, **k), N)
            if decisions is not None: L = decisions(); L[:] = [remettre(x, N) for x in L]
            return r
        return g
    return d
