"""Le chef d'orchestre du sens (27/12). Quand l'IA a rendu son texte : la carte du message, les decisions, ce que le texte dit ou oublie, puis la couture.
Regle : on ne touche au texte que si c'est sur, et jamais s'il devient moins bon aux yeux du controle. Une panne ici rend le texte tel quel."""
import re, time
from analyse import cle
TAIRE = re.compile(r"\b(?:dis|dit|dire|parle|mentionne|sache|savoir|tell|mention|say|know|secret|entre nous|between us)\b", re.I)
def achever(brut, source, texte, lang, juger, ia=None, J=None, tape=""):
    """(texte, doutes). tape : le message tel que la personne l'a tape ; brut : une fois ses reprises resolues ; source : le message nettoye ; juger(texte) : les alertes du controle habituel."""
    J = J if J is not None else []; t0 = time.time(); lang = lang if lang in ("fr", "en") else "fr"
    if not texte or not texte.strip(): return texte, []
    if len(source) > 6000:
        try: from pertes import longues; return texte, longues(source, texte, lang, J)
        except Exception as x: J.append(f"sens : en panne sur un long message ({type(x).__name__}: {str(x)[:80]})"); return texte, []
    try:
        from avis import decisions, remettre; from carte import decouper; from couverture import couvrir as couvrir_; from recoudre import recoudre; from trier import delaisses, delaissee, tenue as omise; from pertes import verifier, coupe, tenue, Notes; from motif_refus import calmer
        couvrir = lambda U, s, lang: calmer(source, U, [{**e, "etat": "dit", "manque": []} if e["etat"] != "dit" and any(u["id"] == e["id"] and omise(u["texte"], s) for u in U) else e for e in couvrir_(U, s, lang)])      # « sans oublier les regles » rendu « mentionne les regles » passait pour contredit, et la couture ecrivait « ne mentionne pas les regles »
        avant = juger(texte); poids = lambda P: sum(1 if p.startswith("mot perdu") else 4 for p in P); s = texte; pas_pire = lambda x: x.strip() and poids(juger(x)) <= poids(avant)
        s2, C = remettre(brut, s, lang)                                                         # le texte dit encore l'ancienne valeur : la derniere decision de la personne revient
        if C and pas_pire(s2): s = s2; J.append("derniere decision remise : "+", ".join(f"{a} -> {b}" for a, b in C))
        dec = decisions(source, lang); U = decouper(source, lang, dec); E = couvrir(U, s, lang)
        Z = delaisses(source, lang, U, dec); non = {u["id"] for u in U if Z and delaissee(u, Z, cle(source))}      # une idee que la personne abandonne n'est pas un oubli : jamais recousue, le doute reste montre
        s2, G = recoudre(source, s, U, [e for e in E if e["id"] not in non] if non else E, lang, ia, tape or brut); chiffres = lambda x: {p for p in juger(x) if p.startswith("chiffre perdu")}
        if s2 != s:
            if pas_pire(s2) and chiffres(s2) <= chiffres(s): s = s2; J.append("couture : "+" ; ".join(f"{g['geste']} ({g['par']}) {g['phrase'] or ''}"[:90] for g in G if g["geste"] not in ("laisse", "refus")))
            else: J.append("couture refusee par le controle")
        if s != texte: E = couvrir(U, s, lang)
        T = {u["id"]: u for u in U}; D = []
        for e in E:                                                                             # ce qui manque encore surement : la personne le voit et tranche
            u = T.get(e["id"])
            if not u or not e.get("sur") or e["etat"] not in ("absent", "contredit", "partiel") or u["statut"] != "garde" or u["type"] in ("remplissage", "aparte", "secret") or u["type"] == "interdit" and TAIRE.search(u["texte"]) and not (e["etat"] == "contredit" and re.search(r"\bne (?:pas|jamais|rien) |\bnot to |\bne \w+ (?:pas|jamais)\b", u["texte"].lower())): continue
            m = [x for x in e.get("manque") or [] if len(str(x)) > 3 or re.search(r"\d", str(x))]
            if e["etat"] == "partiel" and not m: continue
            x = re.sub(r"\s+", " ", str(m[0]) if e["etat"] != "absent" and m else u["texte"]).strip(" ,;.!?")
            if len(x) > 90: x = x[:90].rsplit(" ", 1)[0]+"…"
            if len(x) > 1: D.append(({"interdit": 0, "demande": 1, "contrainte": 2}.get(u["type"], 3)+4*bool(u.get("passant")), x))
        for g in G:                                                                             # un secret encore dit, « saute le passage ou... » encore raconte : la couture n'a pas su l'oter, la personne le voit
            if g["note"] == "à montrer" and (x := coupe(re.sub(r"\s+", " ", g["phrase"]).strip(" ,;.!?"))) and not any(x in y or y in x for _, y in D): D.append((0, x))
        D = [x for _, x in sorted(D, key=lambda z: z[0])]; R = Notes(D[:2])
        try:                                                                                    # le dernier filet : ce que la couverture croit dit, mais que rien ne prouve
            P = verifier(source, U, E, s, lang, dec, non | {u["id"] for u in U if u.get("passant")})      # dit en passant : relu par l'IA
            dit = lambda x, L: any(x in y or y in x for y in L); a = [tenue(coupe(p.texte), p.rang) for p in P if p.sure]; b = [coupe(p.texte) for p in P if not p.sure]
            R = Notes([x for x in a if x.rang < 2]+[x for x in R if not dit(x, a)]+[x for x in a if x.rang > 1]); R.faibles = [x for x in [*b, *D[2:]] if not dit(x, R)]      # au dela de deux notes, l'IA relit : rien n'est jete en silence
            if P: J.append(f"pertes : {a[:3]} sures, {b[:3]} a relire")
        except Exception as x: J.append(f"pertes : en panne ({type(x).__name__}: {str(x)[:80]})"); R.faibles = D[2:]
        J.append(f"sens : {len(U)} idees, {len(D)} a verifier, {D[:2]} {1000*(time.time()-t0):.0f} ms")
        return s, R
    except Exception as x:
        J.append(f"sens : en panne ({type(x).__name__}: {str(x)[:80]}), texte garde"); return texte, []
def chauffer():
    """Les tables du disque, ouvertes pendant que l'IA lit."""
    try: import couverture, recoudre; couverture.prechauffer(); recoudre.chauffer()
    except Exception: pass
