"""From the heat runs (sweep3.json) to ASHRAE classes, speed and electricity, for both designs.
Heat runs: chip-loop water at 20, 40, 60 C and six flows; between them the solution is interpolated (it is almost a straight line)."""
import json, math, numpy as np, product as P
FULL=65.52; R=json.load(open("sweep3.json")); S={(r["d"],r["q"],r["T"]):r for r in R if "sweep" in r["n"]}
COP=lambda T:4.5*(1+.03*(T-10))                 # chiller, by the facility water it makes [a: 4.5 and 3 %/C from sources]
CLASS={"W17":17,"W27":27,"W32":32,"W40":40,"W45":45}
def cool_power(cls,heat):                       # W of electricity to get rid of `heat` W
    T=CLASS[cls]
    if T<=27: return heat/COP(T)+.02*(heat*(1+1/COP(T)))
    return heat*(.02 if T<=40 else .045)
def limit(d,q,T):
    """W per stack at 85 C (every stack alike), from the background and per-watt temperature at 20 W and at full"""
    ts=(20.,40.,60.); f=lambda k:np.polyval(np.polyfit(ts,[S[d,q,t][k]-t for t in ts],2),T)+T
    a,b=f("p20"),f("full"); g=(b-a)/(FULL-20); return min(FULL,20+(85-a)/g),lambda w:a+(w-20)*g
def lin(d,q,T,k): ts=(20.,40.,60.); return float(np.polyval(np.polyfit(ts,[S[d,q,t][k] for t in ts],2),T))
def point(d,q,T,cls=None,users=64):
    w,tp=limit(d,q,T); w=max(0.,w); bw=min(4.,2.19*w/35.8)
    chip=480+45+58+100+9*w*(1.11 if d=="new" else 1)     # HBM converter loss counted where the HBM is fed through the stack
    base=P.step(9*bw,P.OURS[2],users); one=P.step(9*bw,P.OURS[2],1)[2]
    pump=lin(d,q,T,"pump")/.63; heat=chip; out=T+(chip-100)/(q/60*4180*.99)
    r=dict(d=d,q=q,T=T,w=w,bw=bw,sum=9*bw,hbm=tp(w),chip=chip,tok=base[2],one=one,pump=pump,dp=lin(d,q,T,"dp"),out=out)
    if cls: c=cool_power(cls,heat); r.update(cls=cls,cool=c,total=chip+pump+c,eff=base[2]/(chip+pump+c))
    return r
if __name__=="__main__":
    fm=lambda r:f"{r['d']:4s} {r.get('cls',''):4s} loop {r['T']:4.0f} q {r['q']:4.1f} | HBM {r['w']:5.1f} W {r['bw']:.2f} TB/s sum {r['sum']:5.1f} peak {r['hbm']:.1f} | chip {r['chip']:5.0f} W | {r['tok']:6.0f} tok/s, 1 user {r['one']:4.0f} | pump {r['pump']:5.2f} dp {r['dp']:5.1f} out {r['out']:.1f}"+(f" cool {r['cool']:5.1f} all {r['total']:5.0f} | {r['eff']:.2f} tok/s/W" if 'cls' in r else "")
    for d in ("base","new"):
        for ap in (5.,3.,10.):
            for c,t in CLASS.items(): print("approach",ap,fm(point(d,5.,t+ap,c)))
        for s in (20,25,30,35,40,45,50): print("S%d"%s,fm(point(d,5.,s)))
    F=(1.,2.,3.,5.,8.,12.)
    for d in ("base","new"):
        A=[point(d,q,t+5,c) for c,t in CLASS.items() for q in F if q in F]
        print("fastest",fm(max(A,key=lambda r:(round(r["tok"]),r["eff"])))); print("best tok/W",fm(max(A,key=lambda r:r["eff"])))
        for q in F: print("  flow",fm(point(d,q,45.,"W40")))
    json.dump([point(d,q,t+5,c) for d in ("base","new") for c,t in CLASS.items() for q in F],open("classes.json","w"),default=float)
