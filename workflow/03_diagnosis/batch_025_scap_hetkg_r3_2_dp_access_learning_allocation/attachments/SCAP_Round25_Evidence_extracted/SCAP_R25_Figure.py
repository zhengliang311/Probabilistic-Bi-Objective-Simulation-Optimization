"""Generate the two-panel RZDT2 diagnostic using only local development ledgers."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
def read(path):
    return json.loads(Path(path).read_bytes())
orig,other=[[read('rows25/%s_1_Full_%d.json'%(policy,i)) for i in range(100,105)] for policy in ['c64','upside64']]
states=read('traceStats25.json')['states']
ink,gray,orange,teal,light='#162944','#526478','#BA4316','#007466','#e4e9f0'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,'axes.labelcolor':gray,
                     'xtick.color':gray,'ytick.color':ink,'axes.spines.top':False,'axes.spines.left':False,
                     'axes.spines.right':False,'axes.edgecolor':light,'axes.titlepad':16,'axes.titleweight':'bold'})
fig=plt.figure(figsize=(12,6.25),facecolor='white')
fig.text(.053,.937,'RZDT2  /  300 calls',fontsize=11,weight='bold',color=teal)
fig.text(.053,.865,'Finding both islands still leaves a reporting gap',fontsize=20,weight='bold')
fig.text(.053,.813,'Five Linux development runs per policy. The right panel re-scores one paid site on each of three fixed c64 histories.',fontsize=10.5,color=gray)
a=fig.add_axes([.094,.28,.395,.39])
b=fig.add_axes([.60,.28,.345,.39])
a.set_title('A    Reported feasible HV ratio',loc='left',fontsize=12)
b.set_title('B    One-site score intervention',loc='left',fontsize=12)
for ax in [a,b]:
    ax.set_xlim(.54,1.017)
    ax.set_xticks([.6,.7,.8,.9,1.])
    ax.tick_params(axis='both',length=0,pad=6)
    ax.grid(True,axis='x',color=light,linewidth=.7,zorder=0)
    ax.set_axisbelow(True)
    ax.set_xlabel('Feasible hypervolume ratio',labelpad=8,fontsize=10)
for ax,ids in [(a,[100,101,102,103,104]),(b,[100,102,104])]:
    ax.set_yticks(range(len(ids)),labels=[str(i) for i in ids])
    ax.set_ylim(len(ids)-.55,-.45)
    for j,i in enumerate(ids):
        old=orig[i-100]['hv_disp']
        new=other[i-100]['hv_disp'] if ax is a else states[str(i)]['sites'][0]['intervention']['hvr_if_one']
        ax.plot([old,new],[j,j],lw=2.8,color='#aebaca',solid_capstyle='round')
        ax.scatter(old,j,color=orange,s=50,edgecolors="white",linewidth=.8,zorder=4)
        ax.scatter(new,j,color=teal,s=58,marker='D' if ax is b else 's',edgecolors='white',linewidth=.8,zorder=5)
        if ax is b:
            ax.text((old+new)/2,j-.16,f'+{new-old:.3f}',ha='center',fontsize=10,weight='bold',color=teal)
    handles=[Line2D([],[],marker=m,linestyle="none",color=c,label=l,markersize=7)
             for m,c,l in [('o',orange,'c64'),('s' if ax is a else 'D',teal,'Upside endpoint' if ax is a else 'Frozen site score set to 1')]]
    ax.legend(handles=handles,loc='upper left',ncol=2,bbox_to_anchor=(-.035,-.25),frameon=False,handletextpad=.25,columnspacing=1.2,fontsize=10)
fig.text(.053,.068,'Panel A compares complete policies. Panel B uses perfect information after the run and keeps all other site scores fixed.',fontsize=10,color=gray)
fig.text(.053,.035,'The same efficient design appeared on all 341 late slates across those histories and reached zero direct comparison menus.',fontsize=10,color=gray)
fig.savefig('SCAP_R25_RZDT2.png',dpi=175)
fig.savefig('quick25.png',dpi=85)
