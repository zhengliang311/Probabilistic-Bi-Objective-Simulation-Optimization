"""Descriptive summary of five paired development IDs. No solver dependencies."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
def read(name):return json.loads((Path("r26data")/name).read_bytes())
q=read("audit.json")['part2']
s=read("synthesis.json")['pathA']
dark,mid,pale,red,blue,green='#152D43','#506479','#DFE7ED','#BD461C','#256399','#007565'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':dark,'axes.labelcolor':mid,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.spines.left':False,'axes.edgecolor':pale,'xtick.color':mid,'ytick.color':dark})
fig,(a,b)=plt.subplots(1,2,figsize=(13,6.3),gridspec_kw={'width_ratios':[1,1.06]})
fig.subplots_adjust(left=.074,right=.962,top=.715,bottom=.265,wspace=.37)
fig.text(.039,.929,'SCAP-HetKG    /    ROUND 26    /    300 CALLS',color=green,weight='bold',size=11)
fig.text(.039,.855,'Most lost coverage came from sites below the admission threshold',weight='bold',size=18)
fig.text(.039,.795,'Linux replay of ContQ on five development seeds per cell. The alternative was scored on the same states only.',color=mid,size=11)
for ax in (a,b):
    ax.tick_params(axis='both',length=0,pad=7)
    ax.grid(axis='x',color=pale,lw=.8)
    ax.set_axisbelow(True)
a.set_title('A    RZDT2 feasible hypervolume ratio',loc='left',weight='bold',size=12,pad=13)
for j,v in enumerate(q['RZ']['by_seed'].values()):
    a.plot([v['reported'],v['archive']],[j]*2,color='#b4c4cf',lw=3)
    for k,col,m in [('archive',green,'D'),('eligible',blue,'o'),('reported',red,'|')]:
        a.plot(v[k],j,marker=m,color=col,ls='',ms=15 if m=='|' else 7,mew=2 if m=='|' else 0)
a.set_yticks(range(5),[str(v) for v in range(100,105)])
a.set_ylim(4.55,-.52)
a.set_xlim(.930,.999)
a.set_xticks([.93,.94,.95,.96,.97,.98,.99])
a.legend(handles=[Line2D([0],[0],color=c,marker=m,ls='',label=k,ms=9 if m=='|' else 6,mew=2 if m=='|' else 0)
                  for k,c,m in [('Reported',red,'|'),('Eligible',blue,'o'),('Paid',green,'D')]],frameon=False,ncol=3,
         bbox_to_anchor=(.5,-.115),loc='upper center',columnspacing=1,handlelength=1,fontsize=10)
b.set_title('B    Share of first actions at a paid site',loc='left',weight='bold',size=12,pad=13)
b.set_yticks(range(4),['Greedy','Short KG','ContQ','Path A shadow'])
b.set_xlim(0,96)
b.set_ylim(3.55,-.52)
b.set_xticks(range(0,91,20),[str(i)+'%' for i in range(0,91,20)])
for name,color,y in [('RZ',blue,-.165),('ED',green,.165)]:
    data=s[name]['total']
    x=np.array([data[k+'_pay'] for k in ['greedy','short','original','alternative']])*100/data['states']
    b.barh(np.arange(4)+y,x,.27,color=color,label={'ED':'ED','RZ':'RZDT2'}[name])
    for j,val in enumerate(x):b.text(val+1.1,j+y,f'{val:.1f}%',va='center',ha='left',size=9.5)
b.legend(frameon=False,ncol=2,bbox_to_anchor=(.5,-.115),loc='upper center',fontsize=10)
fig.text(.039,.086,'A    Eligible and reported values coincide for four seeds. All three sets use true feasibility only after optimization.',size=10,color=mid)
fig.text(.039,.04,'B    Denominators are 763 RZDT2 decisions and 868 ED decisions. Path A has no realized utility estimate.',size=10,color=mid)
fig.savefig('SCAP_R26_Diagnostics.png',dpi=170)
