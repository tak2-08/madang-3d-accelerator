"""Charts and the cooler detail drawing of the improvement text. Run: python3 charts.py (needs matplotlib, sweep3.json)"""
import os, numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle as Rc
from classes import point, CLASS
import matplotlib.font_manager as fm
for n in ("Regular","Bold"): fm.fontManager.addfont(f"/usr/share/fonts/opentype/noto/NotoSansCJK-{n}.ttc")   # the first face in the file is the JP one; it has all Hangul
plt.rcParams.update({"font.family":"Noto Sans CJK JP","axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#c3c2b7","axes.linewidth":1})
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),"..","images"); INK,SUB,GRID,BG="#0b0b0b","#52514e","#e1e0d9","#fcfcfb"; A,B="#2a78d6","#eb6834"
LANG=0; TAG=("ko","en","zh","ja")
WORDS={   # Korean: English, Chinese, Japanese
    "기존판": ('Original', '原版', '元の構造'),
    "개선판": ('Improved', '改进版', '改良版'),
    "36.0 (HBM4E 최고 속도)": ('36.0 (HBM4E full speed)', '36.0（HBM4E 全速）', '36.0(HBM4Eの最高速度)'),
    "칩에 들어가는 물 온도와 HBM 속도 합계 (TB/s)": ('Water temperature at the chip and total HBM speed (TB/s)', '进入芯片的水温与 HBM 总带宽（TB/s）', 'チップに入る水の温度とHBMの速度の合計(TB/s)'),
    "칩에 들어가는 물 온도 (°C). 등급 이름은 시설 물에 5°C를 더한 자리에 표시": ('Water entering the chip (°C). Class names stand at facility water + 5°C', '进入芯片的水温（°C）。等级名称标在设施水温加 5°C 处', 'チップに入る水の温度(°C)。等級名は施設水に5°Cを足した位置'),
    "전력 1W당 초당 토큰 (냉각 전력 포함, 64명 동시 사용)": ('Tokens per second per watt (cooling included, 64 users)', '每瓦每秒 token 数（含冷却功耗，64 人同时使用）', '1Wあたりの毎秒トークン数(冷却電力込み、64人同時)'),
    "찬 물": ('Cold', '冷水', '冷たい水'),
    "더운 물": ('Warm', '热水', '温かい水'),
    "물이 흐르는 거리 4mm": ('Flow length 4 mm', '水流距离 4mm', '水が流れる距離 4mm'),
    "나눔 통로 폭 3.6mm": ('Feed duct 3.6 mm wide', '分水通道宽 3.6mm', '分配路の幅 3.6mm'),
    "바닥 0.2mm": ('Base 0.2 mm', '底厚 0.2mm', '底 0.2mm'),
    "물길 0.3mm": ('Channel 0.3 mm', '水道 0.3mm', '水路 0.3mm'),
    "나눔 통로\n3mm": ('Duct\n3 mm', '分水通道\n3mm', '分配路\n3mm'),
    "코어, SRAM, HBM의 열": ('Heat of cores, SRAM, HBM', '核心、SRAM、HBM 的热', 'コア、SRAM、HBMの熱'),
    "가: 물이 도는 길 (높이는 늘려 그림)": ('a: Path of the water (height stretched)', 'a：水流路径（高度已拉伸）', 'a：水の通り道(高さは強調)'),
    "덮개 (융합 접합)": ('Fused lid', '盖板（熔融键合）', 'ふた(融着接合)'),
    "물길 50µm + 벽 50µm": ('Channel 50 µm + wall 50 µm', '水道 50µm + 壁 50µm', '水路 50µm + 壁 50µm'),
    "나: 물길의 단면 (실제 비율)": ('b: Channel section (to scale)', 'b：水道剖面（实际比例）', 'b：水路の断面(実際の比率)'),
}
def _(k): return k if LANG==0 else WORDS[k][LANG-1]
def save(f,n): f.savefig(os.path.join(OUT,n),dpi=150,facecolor=BG,metadata={"Software":None}); plt.close(f); print(n)
def chart():
    f,(p,q)=plt.subplots(2,1,figsize=(8,9.6),facecolor=BG,gridspec_kw=dict(height_ratios=[1.25,1],hspace=.42,left=.1,right=.95,top=.93,bottom=.08))
    T=np.linspace(20,60,81)
    for d,c,n in (("base",A,_("기존판")),("new",B,_("개선판"))): p.plot(T,[point(d,5.,t)["sum"] for t in T],color=c,lw=2.4,solid_capstyle="round",label=n)
    for c,t in CLASS.items():
        p.axvline(t+5,color="#c3c2b7",lw=1,zorder=0); p.text(t+5,40.4,c,ha="center",color=SUB,fontsize=11)
        for d,k in (("base",A),("new",B)): p.plot(t+5,point(d,5.,t+5)["sum"],"o",ms=9,color=k,mec=BG,mew=2)
        p.annotate(f"{point('base',5.,t+5)['sum']:.1f}",(t+5,point('base',5.,t+5)["sum"]),(7,7),textcoords="offset points",color=INK,fontsize=11)
    p.text(50.8,37.3,_("36.0 (HBM4E 최고 속도)"),color=INK,fontsize=11,va="center"); p.set(xlim=(19.5,60.5),ylim=(0,40)); p.set_facecolor(BG)
    p.set_title(_("칩에 들어가는 물 온도와 HBM 속도 합계 (TB/s)"),loc="left",fontsize=14,color=INK,pad=26); p.set_xlabel(_("칩에 들어가는 물 온도 (°C). 등급 이름은 시설 물에 5°C를 더한 자리에 표시"),color=SUB,fontsize=11)
    p.legend(loc="lower left",frameon=False,fontsize=12); q.set_facecolor(BG)
    for i,(d,c) in enumerate((("base",A),("new",B))):
        for j,(k,t) in enumerate(CLASS.items()):
            r=point(d,5.,t+5,k); x=j+(i-.5)*.36; q.bar(x,r["eff"],.33,color=c); q.text(x,r["eff"]+.2,f"{r['eff']:.1f}",ha="center",fontsize=11,color=INK)
    q.set_xticks(range(5),list(CLASS)); q.set_ylim(0,12.5); q.set_title(_("전력 1W당 초당 토큰 (냉각 전력 포함, 64명 동시 사용)"),loc="left",fontsize=14,color=INK,pad=12)
    for a in (p,q): a.grid(axis="y",color=GRID,lw=1); a.set_axisbelow(True); a.tick_params(colors=SUB,labelsize=11,length=0)
    save(f,f"imp-05-classes.{TAG[LANG]}.png")
def detail():
    W,S,L="#2a78d6","#8fa3b5","#b9c8d6"; f,(a,b)=plt.subplots(1,2,figsize=(10.6,5.6),facecolor=BG,gridspec_kw=dict(width_ratios=[1.75,1],left=.02,right=.98,top=.86,bottom=.05,wspace=.05))
    for x in (a,b): x.axis("off"); x.set_facecolor(BG)
    # left: one zone and a half, 12 mm wide; heights stretched
    a.set(xlim=(-3.2,13.2),ylim=(-3.1,8)); w="#d9705f"
    a.add_patch(Rc((0,0),12,.9,fc=S)); a.add_patch(Rc((0,.9),12,1.1,fc=W)); a.add_patch(Rc((0,2),12,4,fc=L)); a.add_patch(Rc((0,6),12,.7,fc=L))
    for i,c in enumerate((W,w,W)): a.add_patch(Rc((4*i+.2,2),3.6,4,fc=c)); a.text(4*i+2,4.6,(_("찬 물"),_("더운 물"),_("찬 물"))[i],ha="center",color="white",fontsize=13,weight="bold")
    for x0,x1 in ((2.4,5.6),(9.6,6.4)): a.annotate("",(x1,1.45),(x0,1.45),arrowprops=dict(arrowstyle="-|>",color="white",lw=2.4))
    for x in (2,10): a.annotate("",(x,1.7),(x,3.9),arrowprops=dict(arrowstyle="-|>",color="white",lw=2.4))
    a.annotate("",(6,3.9),(6,1.7),arrowprops=dict(arrowstyle="-|>",color="white",lw=2.4))
    def dim(x,y0,y1,x1,y,t,horizontal=True):
        a.annotate("",(x1,y0),(x,y0),arrowprops=dict(arrowstyle="<->",color=INK,lw=1.2)); a.text((x+x1)/2,y,t,ha="center",va="center",fontsize=12,color=INK)
    dim(2,-.45,0,6,-1.,_("물이 흐르는 거리 4mm")); dim(0.2,7.1,0,3.8,7.5,_("나눔 통로 폭 3.6mm"))
    for y0,y1,t in ((0,.9,_("바닥 0.2mm")),(.9,2,_("물길 0.3mm")),(2,6,_("나눔 통로\n3mm"))): a.annotate("",(-.25,y1),(-.25,y0),arrowprops=dict(arrowstyle="<->",color=INK,lw=1.2,shrinkA=0,shrinkB=0)); a.text(-.45,(y0+y1)/2,t,ha="right",va="center",fontsize=11.5,color=INK)
    a.annotate("",(6,-1.55),(6,-2.35),arrowprops=dict(arrowstyle="-|>",color="#ce261e",lw=4)); a.text(6.5,-2.1,_("코어, SRAM, HBM의 열"),color=INK,fontsize=12,va="center"); a.set_title(_("가: 물이 도는 길 (높이는 늘려 그림)"),fontsize=13,color=INK,loc="left",x=.05)
    b.set(xlim=(-190,480),ylim=(-250,1120)); b.set_aspect("equal"); b.add_patch(Rc((0,0),400,200,fc=S))
    for i in range(4): b.add_patch(Rc((100*i+25,200),50,300,fc=W))
    for i in range(5): b.add_patch(Rc((0 if i==0 else 100*i-25,200),25 if i in (0,4) else 50,300,fc=S))
    b.add_patch(Rc((0,500),400,170,fc=L)); b.text(200,585,_("덮개 (융합 접합)"),ha="center",va="center",fontsize=12,color=INK)
    for x0,x1,y,t in ((125,175,-35,""),(175,225,-35,"")): b.annotate("",(x1,y),(x0,y),arrowprops=dict(arrowstyle="|-|",color=INK,lw=1.2,shrinkA=0,shrinkB=0,mutation_scale=3))
    b.text(175,-100,_("물길 50µm + 벽 50µm"),ha="center",fontsize=12,color=INK)
    for y0,y1,t in ((0,200,"200µm"),(200,500,"300µm")): b.annotate("",(-25,y1),(-25,y0),arrowprops=dict(arrowstyle="<->",color=INK,lw=1.2,shrinkA=0,shrinkB=0)); b.text(-40,(y0+y1)/2,t,ha="right",va="center",fontsize=12,color=INK)
    b.set_title(_("나: 물길의 단면 (실제 비율)"),fontsize=13,color=INK,loc="left",x=.05); save(f,f"imp-06-cooler-detail.{TAG[LANG]}.png")
if __name__=="__main__":
    for LANG in range(4): chart(); detail()
