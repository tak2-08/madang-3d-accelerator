"""Everything of the improved design that is not heat: feed current, columns, routes, size, cost."""
import power, columns, congestion as g, product as P, math
from congestion import Net, CENTRE, CORES
def feed(load, volt, n=26, sides=2):
    amp=load/volt; each=amp/(n/2); r=power.RHO*columns.TALL/columns.COL**2+2*columns.JOINT*columns.RHO_S/columns.COL**2
    col=2*each*r; shelf=2*power.RS*(amp/sides)*columns.OVER/36e-3; tier=power.drop(volt,True,p_core=load/9,sides=sides)
    return f"{load:.0f} W {volt:.0f} V {amp:.0f} A, {each:.1f} A/col, col {col*1e3:.2f} shelf {shelf*1e3:.1f} tier {tier*1e3:.1f} mV total {(col+shelf+tier)/volt:.2%}, lost {(col+shelf+tier)*amp:.1f} W max"
if __name__=="__main__":
    print("base 2 sides", columns.path(2))
    for v in (6.,12.): print("new", feed(480+45+58+9*65.52*1.11,v))
    b=Net(centre=2.17); print("base centre 2.17: full",b.full(),"busy",b.busiest_base(),"base idle",Net().full())
    old=g.cap
    g.cap=lambda u,v:(None if u[0]!=v[0] else g.BW if u[0]=="s" and (1,1) in (u[2],v[2]) else g.BW)
    n=Net(centre=4.0); print("new centre 4.0, centre links doubled: full",n.full(),"busy",n.busiest_base()); print([round(n.delay(x*n.full()),2) for x in (.01,.5,.8)])
    g.cap=old; n=Net(centre=4.0); print("new centre 4.0 undoubled busy",n.busiest_base(),n.full())
    # cost: SRAM tier with ledge on four sides, one more cooler, frame, one more bond
    area=43.5*39; print("SRAM tier",area)
    for k,c in P.CASES.items():
        for top in (False,True):
            a=P.cost(c,tested_top=top); t0=P.TILE; P.TILE=area/4; extra=c["cool"]+.15*c["pack"]
            b=P.cost({**c,"cool":2*c["cool"],"pack":c["pack"]*1.15},tested_top=top); P.TILE=t0; tot=b["total"]/c["bond"]
            print(k,"tested top" if top else "",round(a["total"]),"->",round(tot),"sram",round(a["sram"]),round(b["sram"]),"loss",round(a["loss"]),round(tot-b["total"]+b["loss"]))
    pf=P.OURS[2]; print("PF",pf)
    for bw in (P.BW_STACK,4.0):
        for u in (1,64,128): print(bw,u,[round(x*1e3,2) for x in P.step(9*bw,pf,u)[:2]],round(P.step(9*bw,pf,u)[2]))
