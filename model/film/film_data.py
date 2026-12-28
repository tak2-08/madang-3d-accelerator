"""Numbers for the film: every map, sweep and racing counter comes from the published models (cooling.py, classes.py, product.py).
Run: python3 film_data.py     -> film_data.npz"""
import os, sys, json
HERE=os.path.dirname(os.path.abspath(__file__)); M=os.environ.get("MADANG_MODEL",os.path.join(HERE,".."));
os.chdir(M); sys.path.insert(0,M)
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
import cooling, classes, product
from multiprocessing import Pool
B=dict(cooler="si_50",zones=5,man_h=3e-3)
fl=lambda d,q:dict(flow=q) if d=="base" else dict(flow=q*.6,flow_low=q*.4)
def one(a):
    d,T=a; P=cooling.Pack(d,T=T,**fl(d,5.),**B); w=classes.point(d,5.,T)["w"]; p=np.r_[1.,np.full(9,w)]
    hb=(P.hb@p).max(0)+T; co=max(((P.S[i]@p) for i,t in enumerate(P.tag) if t=="core"),key=lambda m:m.max())+T
    return hb,co,[x@p+T for x in P.W],w
def flow_point(q):
    P=cooling.Pack("new",T=40.,**fl("new",q),**B); p=P.peak(cooling.FULL); return 40+p["taken"][0]/sum(h["mcp"] for h in P.hyd),max(h["dp"] for h in P.hyd)/1e3,p["hbm"]
def converge():
    """the improved package at 40 C, solved slowly on purpose (plain Jacobi steps in a Krylov solver) so that the temperature map can be watched forming"""
    got={}; real=sla.bicgstab
    def spy(A,b,**k): got["A"]=A; return real(A,b,**k)
    sla.bicgstab=spy; P=cooling.Pack("new",T=40.,**fl("new",5.),**B); sla.bicgstab=real; A=got["A"]
    w=cooling.FULL; n=P.S.shape[0]*P.nx*P.ny
    U=np.concatenate([P.S.reshape(-1,10)]+[x.reshape(-1,10) for x in P.W])@np.r_[1.,np.full(9,w)]; b=A@U
    Dg=A.diagonal(); it=[]; hl=[i for i,t in enumerate(P.tag) if t=="hbm"]; nb=np.linalg.norm(b)
    def cb(x):
        S=x[:n].reshape(-1,P.nx,P.ny); it.append((S[hl].max(0).astype(np.float32)+40,np.linalg.norm(A@x-b)/nb))
    x,info=sla.bicgstab(A,b,rtol=1e-6,maxiter=3000,M=sp.diags(1/Dg),callback=cb)
    return np.array([i[0] for i in it]),np.array([i[1] for i in it])
if __name__=="__main__":
    Ts=np.array([17,20,22,25,28,32,35,37,40,42.5,45,47.5,50.]); J=[(d,T) for d in("base","new") for T in Ts]
    with Pool(4) as p: R=p.map(one,J,chunksize=1)
    k=len(Ts); out=dict(Ts=Ts)
    for a,d in enumerate(("base","new")):
        r=R[a*k:(a+1)*k]; out[d+"_map"]=np.array([x[0] for x in r]); out[d+"_core"]=np.array([x[1] for x in r]); out[d+"_w"]=np.array([x[3] for x in r])
    out["water_top"],out["water_low"]=R[k+8][2]
    F=np.linspace(17,50,133); 
    for d in("base","new"):
        q=[classes.point(d,5.,T) for T in F]
        for s in("sum","tok","hbm","chip","out"): out[f"{d}_{s}"]=np.array([x[s] for x in q])
    out["F"]=F; us=np.arange(1,65); s=[product.step(36.,product.OURS[2],u) for u in us]
    out["users"]=us; out["tok_u"]=np.array([x[2] for x in s]); out["mem_ms"]=np.array([x[0] for x in s])*1e3
    Q=np.array([1,1.5,2,2.5,3,3.5,4,4.5,5.])                                              # more water, 40 C in: how warm it leaves and the pressure it takes
    with Pool(4) as p: r=np.array(p.map(flow_point,Q,chunksize=1))
    out["Q"]=Q; out["q_out"],out["q_dp"],out["q_hbm"]=r.T
    out["conv"],out["res"]=converge()
    k=[i for i in range(len(out["conv"])) if i not in (9,14,15,33,35)]     # the solver swings wildly at these steps; on screen that is only a flash
    out["conv"],out["res"],out["step"]=out["conv"][k],out["res"][k],np.array(k)+1
    np.savez_compressed(os.path.join(HERE,"film_data.npz"),**out)
    print(out['Q'],out['q_out'],out['q_dp'],out['q_hbm']); print({k:v.shape for k,v in out.items()}); print(out["res"][::max(1,len(out["res"])//12)],out["conv"][-1].max(),[c.max() for c in out["conv"][::max(1,len(out["conv"])//12)]])
    print(out["base_map"].max((1,2)),out["new_map"].max((1,2)),out["water_top"].min(),out["water_top"].max(),out["water_low"].max(),out["tok_u"][[0,-1]],out["mem_ms"][[0,-1]])
    q=classes.point("new",5.,40.); print(q)
