import csv,glob,numpy as np
T={r["night"]:r for r in csv.DictReader(open("/home/peter/tmp/delta-cep/t.csv"))}
for h,nm,v in ((109492,"Zeta",3.39),(109857,"Epsilon",4.18)):
  for ap in ("f4","f5","f8"):
    o=[]
    for n,r in sorted(T.items()):
        if not float(r["err"])<.08: continue
        f=glob.glob(f"aug/{n}.csv")+glob.glob(f"sep/{n}.csv")+glob.glob(f"f5/{n}.csv")
        if not f: continue
        d={}
        for q in csv.DictReader(open(f[0])):
            if int(q["hip"]) in (110991,h): d.setdefault(q["utc"],{})[int(q["hip"])]=float(q[ap])
        p=[(x[110991],x[h]) for x in d.values() if len(x)==2]
        if len(p)<8: continue
        a=np.array(p); g=a[:,1]>.65*np.percentile(a[:,1],90); o.append((a[g,0].sum()/a[g,1].sum(),float(r["V"]),n))
    a=np.array([x[:2] for x in o]); s=a[a[:,0].argsort()]
    lo=np.percentile(a[:,0],5); hi=np.percentile(a[:,0],95)
    print(nm,ap,len(a),"nights; direct Delta/%s min %.2f p5 %.2f p95 %.2f max %.2f"%(nm,s[0,0],lo,hi,s[-1,0]),"| catalogue V range %.2f..%.2f"%(10**(-.4*(4.37-v)),10**(-.4*(3.48-v))), "| scale vs our V: %.3f mag"%np.median(-2.5*np.log10(a[:,0])+v-a[:,1]))
