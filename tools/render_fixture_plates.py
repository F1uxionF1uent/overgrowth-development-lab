"""Render four exact, original reference-model panels with an existing Matplotlib."""
import argparse
from pathlib import Path
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labs.ai import astar
from labs.physics import integrate
from labs.engine import frame_budget

DARK,NAVY,GRID,WHITE,SOFT,TEAL,AMBER,RED = (
    "#10171F","#16232D","#334552","#F5F8FB","#A6BCCB","#56DDD0","#F8B96A","#F28983")

def render(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    fig=plt.figure(figsize=(12,7.3),facecolor=DARK)
    fig.text(.068,.94,"WHITE RIM   /   REFERENCE MODEL",c=TEAL,size=11,weight="bold")
    fig.text(.068,.887,"Four traces from the development lab",c=WHITE,size=25,weight="bold")
    fig.text(.068,.049,"Offline reference fixtures · Phoenix and target hardware are measured separately",c=SOFT,size=10)
    g=fig.add_gridspec(2,2,left=.075,right=.94,top=.81,bottom=.15,hspace=.58,wspace=.27)
    ax=[fig.add_subplot(g[i,j]) for i,j in ((0,0),(0,1),(1,0),(1,1))]
    for plot in ax:
        plot.set_facecolor(NAVY)
        plot.tick_params(colors=SOFT,labelsize=9)
        for spine in plot.spines.values():
            spine.set_color(GRID)
        plot.grid(color=GRID,alpha=.6,linewidth=.6)
        plot.set_axisbelow(True)
    times=[0,.5,1]
    ax[0].set_title("C03.07   Euler integration",loc="left",color=WHITE,pad=10,weight="bold")
    for field,label,color in (("explicit","Explicit",TEAL),("analytic","Exact",WHITE),
                              ("semi_implicit","Semi-implicit",AMBER)):
        if field=="analytic":
            exact=[i/60 for i in range(61)]
            ax[0].plot(exact,[t*t for t in exact],label=label,c=color,lw=1.7)
        else:
            ax[0].plot(times,[integrate(0,0,2,.5,i)[field] for i in range(3)],label=label,c=color,marker="o",lw=2)
    ax[0].set_xlabel("Simulation time (s)",color=SOFT)
    ax[0].set_ylabel("Position (units)",color=SOFT)
    ax[0].legend(facecolor=NAVY,edgecolor=GRID,labelcolor=WHITE,fontsize=8,loc="upper left")

    ax[1].set_title("C07.05   A* route",loc="left",color=WHITE,pad=10,weight="bold")
    route=astar([4,3],[0,1],[3,1],[[1,1],[2,1]])["path"]
    for x in (1,2):
        ax[1].add_patch(Rectangle((x-.47,.53),.94,.94,facecolor=RED,alpha=.52))
    xs,ys=zip(*route,strict=True)
    ax[1].plot(xs,ys,c=TEAL,marker="o",lw=2)
    ax[1].scatter([xs[0],xs[-1]],[ys[0],ys[-1]],c=AMBER,s=70,zorder=5)
    ax[1].set(xticks=range(4),yticks=range(3),xlim=(-.5,3.5),ylim=(-.5,2.5))
    ax[1].set_xlabel("Grid cell X",color=SOFT)

    ax[2].set_title("C05.02   Attack window  [4, 6)",loc="left",color=WHITE,pad=10,weight="bold")
    ax[2].set(xlim=(0,12),ylim=(0,1.2),yticks=[],xticks=range(0,13,2))
    for start,duration,label,color in ((0,4,"Startup","#6C73CC"),(4,2,"Active","#AC732C"),(6,6,"Recovery","#26796F")):
        ax[2].add_patch(Rectangle((start,.2),duration,.68,color=color))
        ax[2].text(start+duration/2,.55,label,ha="center",va="center",color=WHITE,size=10,weight="bold")
    ax[2].set_xlabel("Simulation tick",color=SOFT)
    samples=[11,12,12,14,12,11,15,19,14,17]
    p95=frame_budget(samples,16.67)["p95_ms"]
    ax[3].set_title(f"C12.05   Tail spike · p95 = {p95:.0f} ms",loc="left",color=WHITE,pad=10,weight="bold")
    ax[3].axhline(16.67,color=RED,linestyle="--",lw=1.4)
    ax[3].plot(list(range(1,len(samples)+1)),samples,c=AMBER,marker="o",lw=2)
    ax[3].set(ylim=(9,21),xlim=(.7,len(samples)+.3))
    ax[3].set_xlabel("Fixture sample",color=SOFT)
    ax[3].set_ylabel("Frame time (ms)",color=SOFT)
    with path.open("xb") as output:
        fig.savefig(output,dpi=125,facecolor=DARK,format="png",metadata={"Creator":"White Rim local fixture lab"})
    plt.close(fig)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    render(p.parse_args().output)
