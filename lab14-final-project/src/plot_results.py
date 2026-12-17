"""Optional figure regeneration: pip install -r requirements-plots.txt."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch,Rectangle
L=Path(__file__).resolve().parents[1];m=json.loads((L/'results/metrics.json').read_text(encoding='utf-8'));F=L/'figures';F.mkdir(exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11})
fig,ax=plt.subplots(figsize=(11,6.6));ax.set(xlim=(0,11),ylim=(0,6.6));ax.axis('off')
ax.add_patch(Rectangle((.2,1.05),10.6,4.35,fill=False,edgecolor='#2a6f97',linewidth=2,linestyle='--'))
ax.text(.4,5.15,'ДОВЕРЕННОЕ ПРИЛОЖЕНИЕ: политика доступа и валидатор',fontsize=12,weight='bold')
def box(x,y,w,h,t,c='#e8f1f8'):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.07',facecolor=c,edgecolor='#526574'));ax.text(x+w/2,y+h/2,t,ha='center',va='center',fontsize=10)
def arr(x,y,u,v):ax.annotate('',xy=(u,v),xytext=(x,y),arrowprops={'arrowstyle':'->','color':'#526574','lw':1.5})
box(.6,5.75,3,.6,'Недоверенный запрос пользователя','#fff1d6');arr(2.1,5.75,2.1,4.8)
box(.6,4,3,.8,'CLI: формат, один ID\nPrincipal: analyst / tenant-a')
box(4.3,4,2.5,.8,'Workflow\n≤2 вызова LLM');arr(3.6,4.4,4.3,4.4)
box(7.5,5.75,3,.6,'LM Studio / Qwen 7B\nнедоверенный output','#fff1d6');arr(6.6,4.8,8,5.75);arr(9,5.75,6.8,4.5)
box(.6,2.55,3,.8,'read_bundle\nсхема → область → ACL');arr(4.3,4.05,3,3.35)
box(4.3,2.55,2.5,.8,'Точный поиск\ntenant/category/risk');arr(3.6,2.95,4.3,2.95)
box(7.5,2.55,3,.8,'Валидатор JSON\nполя + полнота цитат');arr(6.8,4,8.5,3.35)
box(.6,.15,6.2,.65,'Внешние для модели JSON: события, IOC, регламенты\nнедоверенное содержимое; ACL — доверенные метаданные','#fff1d6');arr(5.5,2.55,5.5,.8)
box(7.5,1.25,3,.7,'Ответ / обоснованный отказ\ntrace_id и журнал');arr(9,2.55,9,1.95)
ax.text(.6,1.4,'Только чтение. Отправка и изменение данных отсутствуют.',fontsize=10)
fig.tight_layout();fig.savefig(F/'architecture.png',dpi=180);plt.close(fig)
fig,axes=plt.subplots(1,2,figsize=(10,4.3));colors=['#98a9b5','#2a6f97']
for ax,key,title,scale in [(axes[0],'success_rate','Успешность: одинаковые 20 случаев',100),(axes[1],'p50_ms','Медианная задержка, секунды',.001)]:
    vals=[m[k][key]*scale for k in ['baseline','mvp']];bars=ax.bar(['Baseline','MVP'],vals,color=colors,width=.55)
    ax.set_title(title,fontsize=11);ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True);ax.set_ylim(0,max(vals)*1.25)
    for b,v in zip(bars,vals):ax.text(b.get_x()+b.get_width()/2,v+max(vals)*.03,f'{v:.1f}%' if scale==100 else f'{v:.3f}',ha='center')
    if scale==100:ax.set_ylim(0,108);ax.set_yticks(range(0,101,20))
fig.tight_layout();fig.savefig(F/'comparison.png',dpi=180);plt.close(fig)
print('Created 2 figures')
