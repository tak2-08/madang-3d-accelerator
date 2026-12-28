from cooling import *; import json
from multiprocessing import Pool
B=dict(cooler="si_50",zones=5,man_h=3e-3)
fl=lambda d,q:dict(flow=q) if d=="base" else dict(flow=q*.6,flow_low=q*.4)
J=[]
MET=(5e-5,30.)
for n,d,k in (("base","base",{}),("new","new",{}),("rim","base",dict(rim=True)),("contact","base",dict(tim=MET)),("rim+contact","base",dict(rim=True,tim=MET)),("no post","base",dict(post=False)),
  ("new no post","new",dict(post=False)),("new+contact","new",dict(tim=MET,lowtim=MET)),
  ("base share40","base",dict(share=.4)),("new share40","new",dict(share=.4)),("base kz4","base",dict(kz=4.)),("new kz4 share40 +60W","new",dict(kz=4.,share=.4,extra=60.)),
  ("base pg25","base",dict(pg=True)),("new pg25","new",dict(pg=True)),("base grid .25","base",dict(step=.25)),("new grid .25","new",dict(step=.25)),("base 12 layers","base",dict(hbm_layers=12)),("base once","base",dict(zones=0)),("base w_conv0 publ","base",dict(cooler="published",zones=10))):
    J.append((n,d,5.,40.,{**B,**k}))
J=[j for j in J if j[0] in ('new share40','base kz4','new kz4 share40 +60W','base 12 layers','base once','base w_conv0 publ')]
for T in (20.,40.,60.):
    for q in (1.,2.,3.,5.,8.,12.):
        for d in ("base","new"): J.append((d+" sweep",d,q,T,B))
def f(j):
    n,d,q,T,k=j; P=Pack(d,T=T,**{**fl(d,q),**k}); e=P.even(); o=P.own(); p=P.peak(e); a=P.peak(20.)
    r=dict(n=n,d=d,q=q,T=T,even=e,own=[float(x) for x in o],hbm=p["hbm"],stacks=p["stacks"],core=p["core"],sram=p["sram"],water=max(p["water"]),tot=p["total"],taken=p["taken"][0],p20=a["hbm"],
      full=P.peak(FULL)["hbm"],dp=max(h["dp"] for h in P.hyd)/1e3,pump=sum(h["pump"] for h in P.hyd),re=P.hyd[0]["re"],h=P.h_mean,hot=[float(max(P.lines[:,0])),0])
    r["Tmax_full"]=T+85-r["full"]; return r
J=[j for j in J if 'sweep' in j[0]]+[j for j in J if 'sweep' not in j[0]]
J+=[('new share40 T20','new',5.,20.,{**B,'share':.4}),('base grid .25','base',5.,40.,{**B,'step':.25})]
if __name__=="__main__":
    R=[]
    with Pool(4) as p:
        for r in p.imap(f,J):
            R.append(r); print(r["n"],r["q"],r["T"],"even %.1f own %.1f hbm %.1f core %.1f p20 %.1f full %.1f Tfull %.1f dp %.1f pump %.2f"%(r["even"],sum(r["own"])/9,r["hbm"],r["core"],r["p20"],r["full"],r["Tmax_full"],r["dp"],r["pump"]),flush=True); json.dump(R,open("sweep3.json","w"),default=float)
