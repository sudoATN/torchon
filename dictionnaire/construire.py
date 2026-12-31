"""Wiktionnaire (kaikki.org, CC BY-SA) -> petite base sur disque, lue mot par mot, jamais chargee en memoire.
python construire.py fr source/fr.jsonl.gz   |   python construire.py en source/en.jsonl"""
import gzip,json,re,sqlite3,sys,time,unicodedata,os,collections
L,src=sys.argv[1:3]; t=time.time()
def cle(m): return "".join(c for c in unicodedata.normalize("NFD",m.lower().replace("’","'").replace("œ","oe").replace("æ","ae")) if unicodedata.category(c)!="Mn")
REG={"idiomatic":"expression","familiar":"familier","informal":"familier","colloquial":"familier","slang":"argot","vulgar":"vulgaire","pejorative":"péjoratif","derogatory":"péjoratif","offensive":"insultant","figuratively":"figuré","ironic":"ironique","Internet":"internet","euphemistic":"euphémisme","humorous":"humour","Québec":"Québec","Switzerland":"Suisse","Suisse":"Suisse","Belgium":"Belgique","Louisiana":"Louisiane","childish":"enfantin","Verlan":"verlan","Anglicism":"anglicisme"}
VIEUX={"obsolete","archaic","dated","rare","historical"}
CAT=[(re.compile(p,re.I),n) for p,n in((r"verlan","verlan"),(r"onomatop","onomatopée"),(r"argot|slang|leet","argot"),(r"insult|injur|swear","insultant"),(r"vulgar","vulgaire"),(r"familier|informal|colloquial","familier"),(r"internet|sms|texto|text messaging","internet"),(r"idiom","expression"))]
out=f"{L}.db"; tmp=out+".tmp"
if os.path.exists(tmp): os.remove(tmp)
b=sqlite3.connect(tmp); b.execute("pragma journal_mode=off"); b.execute("pragma synchronous=off")
b.execute("create table m(cle text,mot text,nature text,registre text,lemme text,sens text)")
o=gzip.open(src,"rt",encoding="utf8") if src.endswith(".gz") else open(src,encoding="utf8"); R=[];n=0;C=collections.Counter()
for l in o:
    if f'"lang_code": "{L}"' not in l: continue
    d=json.loads(l)
    if d.get("lang_code")!=L or not d.get("word"): continue
    pos=d.get("pos","")
    if pos in("name","surname","character"): continue
    reg=[];S=[];lem=""
    et=str(d.get("etymology_texts") or d.get("etymology_text") or "")[:200]
    if re.search(r"verlan",et,re.I): reg.append("verlan")
    cats=list(d.get("categories") or [])
    for s in d.get("senses",[]):
        g=s.get("glosses") or []
        if not g: continue
        tg=set(s.get("tags",[])+s.get("raw_tags",[])); r=[REG[x] for x in tg if x in REG]
        for c in list(s.get("categories") or []):
            c=c if isinstance(c,str) else c.get("name","")
            r+=[nm for p,nm in CAT if p.search(c)]
        r=list(dict.fromkeys(r)); fo=s.get("form_of") or s.get("alt_of")
        if fo and not lem: lem=fo[0].get("word","")
        reg+=r; S.append((bool(tg&VIEUX),("("+", ".join(r)+") " if r else "")+re.sub(r"\s+"," ",g[-1])[:150]))
    for c in cats:
        c=c if isinstance(c,str) else c.get("name",""); reg+=[nm for p,nm in CAT if p.search(c)]
    if pos in("intj","onomatopoeia") or "onomatop" in str(d.get("pos_title","")).lower(): reg.append("interjection" if pos=="intj" else "onomatopée")
    if not S: continue
    S.sort(key=lambda x:x[0]); reg=list(dict.fromkeys(reg)); n+=1
    for x in reg: C[x]+=1
    R.append((cle(d["word"]),d["word"],pos,",".join(reg),lem," ; ".join(x[1] for x in S[:3])))
    if len(R)>=20000: b.executemany("insert into m values(?,?,?,?,?,?)",R);R=[]
b.executemany("insert into m values(?,?,?,?,?,?)",R); b.execute("create index i on m(cle)")
b.commit(); d=b.execute("select count(distinct cle) from m").fetchone()[0]; b.close(); os.replace(tmp,out)
print(L,n,"entrées,",d,"mots différents,",os.path.getsize(out)>>20,"Mo sur le disque,",round(time.time()-t),"s"); print(C.most_common())
