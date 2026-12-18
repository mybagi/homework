"""Reproduce figures 1-20 after running src.study and src.diagnose."""
from .diagnose import ROOT, ids, series, read, load, np, cv
from .study import Y, adjust, dct_filter
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

mpl.rcParams.update({'font.family':'sans-serif',
 'font.sans-serif':['DejaVu Sans'],
 'font.size':9.3,'axes.spines.right':False,'axes.spines.top':False,
 'axes.linewidth':.65,'axes.edgecolor':'#000000','axes.labelpad':4,
 'axes.unicode_minus':False,'xtick.major.size':3,'ytick.major.size':3,
 'xtick.labelsize':8.8,'ytick.labelsize':8.8,'xtick.color':'black',
 'ytick.color':'black','text.color':'black','axes.labelcolor':'black',
 'legend.frameon':False,'legend.labelcolor':'black','axes.titlecolor':'black',
 'pdf.fonttype':42,'svg.fonttype':'none',
 'lines.solid_capstyle':'round','axes.axisbelow':True})
blue='#25549B';green='#007F73';orange='#C24B21';grey='#70889C'
gold='#E7AB30';light='#DBE3E9';navy='#243856'
path=ROOT/'plots'
path.mkdir(exist_ok=True)
def output(f,n):
    f.canvas.draw()
    for text in f.findobj(mpl.text.Text):
        assert mpl.colors.to_hex(text.get_color()) == '#000000'
    f.savefig(path/f'F{n}.png',dpi=420)
    f.savefig(path/f'F{n}.pdf',dpi=320)
    f.savefig(path/f'F{n}.svg',dpi=320)
    plt.close(f)
def panel(a,s):
    a.set_title(s,fontsize=9.6,fontweight='bold',loc='left',pad=8)
def grid(a,side='y'):
    a.grid(axis=side,color=light,lw=.55)
def imshow(a,x):
    a.imshow(x,vmin=0,vmax=1,cmap='gray',interpolation='nearest')
    a.set_axis_off()
def montage(n,rows,heads,h=1.55,w=6.23):
    f,axs=plt.subplots(len(rows),len(heads),figsize=(w,h*len(rows)+.32),squeeze=False)
    f.subplots_adjust(.004,.012,.996,1-.285/(h*len(rows)+.32),hspace=.09,wspace=.035)
    for i,ar in enumerate(rows):
        for j,p in enumerate(ar):
            a=axs[i,j]
            imshow(a,p)
            if i==0:a.set_title(heads[j],fontsize=9.2,fontweight='bold',pad=6)
    output(f,n)
def picks(seq,modes):
    return [[load(i,m) for m in modes] for i in seq]
def together():
    montage(1,picks([665,780],['input','full','ref']),
            ['Low-light input','Full method','Paired reference'],1.40)
    montage(5,picks([179,493],['input','light','color','ref']),
            ['Input','Luma only','Chroma correction','Reference'],1.04)
    montage(9,picks([1,111,778],['input','ref']),['Low-light input','Paired reference'],2.07)
    montage(12,picks([55,669],['gamma','zero','full','ref']),
            ['Fixed gamma','Zero-DCE','Full method','Reference'],1.10)
    montage(13,picks([748,665],['light','color','ref']),
            ['Luma only','Chroma correction','Paired reference'],1.4)
    montage(15,[[load(i,m)[y:y+127,x:x+190] for m in ['color','full','ref']]
           for i,y,x in [(547,210,115),(179,140,200),(778,118,215)]],
           ['Before shrinkage','After shrinkage','Paired reference'],1.41)
    montage(20,picks([665,780,493],['zero','full','ref']),
            ['Zero-DCE','Full method','Paired reference'],1.4)
def reversal():
    f,aa=plt.subplots(1,2,figsize=(6.15,2.9))
    f.subplots_adjust(.103,.16,.955,.845,wspace=.32)
    for a,t,lab,seq in zip(aa,['a   Multinex comparison','b   CodeMTNet comparison'],
      [('CIDNet','Retinexformer'),('CodeMTNet','RQ-LLIE')],
      [[(23.81,28.20),(25.15,27.14)],[(23.400,26.842),(24.469,26.789)]]):
        panel(a,t)
        a.set(xticks=[0,1],xticklabels=['Direct','Mean-matched'],
              xlim=(-.33,1.32),ylim=(22.05,29.6),yticks=[23,25,27,29])
        for j,vals in enumerate(seq):
            a.plot([0,1],vals,marker=['o','s'][j],lw=1.8,c=[green,blue][j],ms=5.2,label=lab[j])
            for k,v in enumerate(vals):
                a.annotate(f'{v:.3f}' if a==aa[1] else f'{v:.2f}',(k,v),
                           xytext=(6 if k else -4,11 if k!=j else -12),textcoords='offset points',
                           ha='center',va='center',fontsize=8.4)
        a.legend(loc='upper left',borderaxespad=.12,fontsize=8.1,handlelength=1.2)
    aa[0].set_ylabel('PSNR (dB)')
    output(f,2)
def curves():
    f,a=plt.subplots(figsize=(6.12,2.85))
    f.subplots_adjust(.104,.202,.974,.946)
    x=np.linspace(0,1,501)
    for g,c in [(1,grey),(.4,orange),(.28,green),(.21,blue)]:
        a.plot(x,x**g,c=c,lw=1.7,ls='--' if g==1 else '-',label='Exponent '+str(g))
    a.set(xlabel='Normalized input luma',ylabel='Normalized output luma',xlim=(0,1),ylim=(0,1.03))
    a.legend(ncol=2,loc='lower right',fontsize=8.8)
    output(f,3)
def bases():
    f,aa=plt.subplots(1,2,figsize=(6.13,3.12))
    f.subplots_adjust(.025,.17,.979,.847,wspace=.255)
    c=cv.dct(np.eye(8,dtype='f'),flags=cv.DCT_ROWS).T
    v=np.full((71,71),.33)
    for i in range(8):
        for j in range(8):
            v[9*i:9*i+8,9*j:9*j+8]=np.outer(c[i],c[j])
    aa[0].imshow(v,cmap='gray',vmin=-.25,vmax=.25,interpolation='nearest')
    aa[0].axis('off')
    a=aa[1]
    t=np.linspace(-20,20,201)
    a.plot(t,t,'--',lw=1,c=grey,label='No shrinkage')
    a.plot(t,np.sign(t)*np.maximum(0,abs(t)-4),lw=2,c=green,label='Threshold = 4')
    a.set(xticks=[-20,-10,0,10,20],yticks=[-20,-10,0,10,20],xlim=(-21,21),ylim=(-21,21))
    a.legend(fontsize=8.5,loc='upper left')
    a.set_ylabel('Output coefficient',labelpad=1);a.set_xlabel('Input coefficient',labelpad=2)
    grid(a)
    panel(aa[0],'a   64 DCT basis functions')
    panel(aa[1],'b   Soft thresholding of AC terms')
    output(f,4)
def curve_net():
    f,aa=plt.subplots(1,2,figsize=(6.15,2.9));f.subplots_adjust(.095,.198,.973,.84,wspace=.225)
    for a in aa:
        a.set(xlim=(0,1),ylim=(0,1.03),xlabel='Input intensity')
        a.plot([0,1],[0,1],ls='--',color=grey,lw=1.)
    x=np.linspace(0,1,251)
    for r,c in [(-.8,green),(-.4,blue),(.4,orange)]:
        aa[0].plot(x,x+r*(x*x-x),lw=1.55,color=c,label=f'r = {r}')
    v=x
    for k in range(1,9):
        v=v-.4*(v*v-v)
        if k in (1,4,8):
            label = '1 iteration' if k == 1 else f'{k} iterations'
            aa[1].plot(x,v,lw=1.55,c={1:blue,4:green,8:orange}[k],label=label)
    for a in aa:a.legend(loc='lower right',fontsize=7.9,handlelength=1)
    panel(aa[0],'a   Single curve update');panel(aa[1],'b   Repeated updates at r = -0.4')
    aa[0].set_ylabel('Output intensity')
    output(f,6)
def flow():
    f,a=plt.subplots(figsize=(6.17,3.38));f.subplots_adjust(0,0,1,1)
    a.axis('off');a.set(xlim=(0,100),ylim=(0,100))
    x=load(669,'input')
    g,u,q,c=adjust(x,.4585151166031041)
    v=dct_filter(u,4)
    def node(cx,cy,ar,txt):
        a.imshow(ar,extent=(cx-10,cx+10,cy-12,cy+12),cmap='gray',vmin=0,vmax=1,
                 aspect='auto',interpolation='bilinear')
        a.text(cx,cy+16.7,txt,ha='center',va='center',fontsize=8.8,weight='bold')
    def arr(coords,c=navy):
        a.plot(*zip(*coords[:-1]),color=c,lw=1.08)
        a.add_patch(FancyArrowPatch(coords[-2],coords[-1],color=c,lw=1.08,
                                  shrinkA=0,shrinkB=0,arrowstyle='-|>',mutation_scale=9))
    node(11,48,x,'Low-light input')
    node(37,77,u,'Luma mapping')
    node(63,77,v,'DCT shrinkage')
    node(37,23,.5+2*(x-Y(x)[...,None]),'Channel residuals')
    node(63,23,(.5+c*(q**.75)[...,None]).clip(0,1),'Chroma correction')
    node(89,48,load(669,'full'),'RGB output')
    for y,col in [(77,blue),(23,green)]:
        arr([(21,48),(24,48),(24,y),(26.6,y)],col)
        arr([(47.3,y),(52.6,y)],col)
        arr([(73.4,y),(76,y),(76,48),(78.6,48)],col)
    arr([(37,65),(37,52),(63,52),(63,44.3)],navy)
    a.text(50,55,'Local gain',ha='center',va='bottom',fontsize=8.7)
    a.set(xlim=(0,100),ylim=(0,100))
    output(f,7)
def development():
    d=read('development')
    f,a=plt.subplots(figsize=(6.08,3.08));f.subplots_adjust(.107,.188,.963,.965)
    a.scatter([float(r['input'])for r in d],[float(r['ref'])for r in d],s=10,marker='o',ec='none',color='#9BAFC1',label='Development (485 pairs)')
    a.scatter(series('input','mean'),series('input','ref'),marker='D',s=24,c=orange,edgecolors='white',lw=.4,label='Test (15 pairs)')
    a.axhline(.4585151166,lw=1.1,ls='--',c=green,label='Mean reference luma (development)')
    a.set(xlabel='Mean input luma',ylabel='Mean reference luma',xlim=(0,.35),ylim=(.15,.82))
    a.legend(loc='upper right',fontsize=8.1)
    output(f,8)
def tune():
    f,aa=plt.subplots(1,2,figsize=(6.18,2.95))
    f.subplots_adjust(.125,.20,.974,.842,wspace=.43)
    for j,(n,s) in enumerate([('threshold','Luma SSIM'),('power','PSNR (dB)')]):
        a=aa[j];rs=read(n)
        keys=[k for k in rs[0]if k!='id']
        v=np.mean([[float(r[k])for k in keys]for r in rs],0)
        t=np.array(list(map(float,keys)))
        a.plot(t,v,c=[blue,green][j],lw=1.5,marker='o',ms=4)
        i=np.argmax(v);a.scatter(t[i],v[i],s=48,facecolor='white',ec=orange,lw=1.7,zorder=4)
        a.set(xlabel=['Soft threshold','Chroma gain exponent'][j],ylabel=s,xticks=[0,8,16,24,32,48] if not j else t)
        a.margins(.07,.13);grid(a)
        panel(a,['a   Luma threshold selection','b   Chroma gain selection'][j])
    output(f,10)
def process():
    i=669;x=load(i,'input');g,u,q,c=adjust(x,.4585151166031041)
    v=dct_filter(u,4)
    row1=[Y(x),u,v]
    row2=[load(i,'light'),load(i,'color'),load(i,'full')]
    f,ax=plt.subplots(2,3,figsize=(6.2,3.46));f.subplots_adjust(.006,.01,.994,.904,hspace=.24,wspace=.045)
    for a,ar,lab in zip(ax.flat,row1+row2,['Input luma','Mapped luma','Filtered luma','Luma only','Chroma correction','Full method']):
        imshow(a,ar);a.set_title(lab,fontsize=9.2,pad=5)
    output(f,11)
def diffplot(n,base,met,txt,fmt):
    v=series('full',met)-series(base,met)
    order=np.argsort(v); x=v[order]; m=len(x)
    f,a=plt.subplots(figsize=(6.1,3.87))
    f.subplots_adjust(.126,.145,.936,.956)
    a.set_yticks(np.arange(m),labels=[str(ids[i])for i in order])
    a.tick_params(axis='y',length=0)
    a.axvline(0,lw=.9,color='black')
    for k,val in enumerate(x):
        c=green if val>=0 else orange
        a.plot([0,val],[k,k],lw=1.6,color=c)
        a.scatter([val],[k],c=c,s=20,marker='o' if val>0 else 'D',zorder=3)
        a.annotate(format(val,fmt),(val,k),xytext=(5 if val>0 else -5,0),textcoords='offset points',
                   ha='left' if val>0 else 'right',va='center',fontsize=8.05)
    a.margins(x=.22,y=.04);a.set_xlabel(txt);a.set_ylabel('Image ID')
    output(f,n)
def region():
    f,aa=plt.subplots(1,2,figsize=(6.17,2.89));f.subplots_adjust(.105,.204,.972,.84,wspace=.24)
    r=read('regions')
    for j,(k,lab) in enumerate([('flat','Low-gradient regions'),('edge','Strong edges')]):
        a=aa[j]
        for i in ids:
            v=[float(t[k]) for t in r if t['method'] in ('color','full') and int(t['id'])==i]
            a.plot([0,1],v,c=green if v[1]<v[0] else orange,marker='o',ms=3,lw=.85,alpha=.83)
        a.set(xticks=[0,1],xticklabels=['Before','After'],xlim=(-.22,1.22),xlabel='DCT shrinkage')
        a.set_ylim(bottom=0)
        panel(a,('ab'[j]+'   '+lab))
    aa[0].set_ylabel('Gradient magnitude MAE')
    output(f,16)
def brightness():
    x=series('full','ref')*255
    f,a=plt.subplots(figsize=(6.13,3.1));f.subplots_adjust(.105,.19,.96,.96)
    a.plot([45,170],[45,170],ls='--',lw=1,c=grey,label='Equal means')
    for k,c,m,t in [('zero',blue,'s','Zero-DCE'),('full',green,'o','Full method')]:
        y=series(k,'mean')*255
        a.scatter(x,y,c=c,s=27,marker=m,lw=.4,edgecolors='white',label=t,zorder=5)
    a.set(xlim=(52,168),ylim=(12,175),xlabel='Mean reference luma (0-255)',ylabel='Mean output luma (0-255)')
    a.legend(loc='upper left',fontsize=8.4)
    output(f,18)
def ranking():
    f,a=plt.subplots(figsize=(6.13,3.62));f.subplots_adjust(.25,.16,.96,.86)
    ks=['input','clahe','light','color','full','zero','gamma']
    t=['Low-light input','CLAHE','Luma only','Chroma correction','Full method','Zero-DCE','Fixed gamma']
    for i,k in enumerate(ks):
        x=series(k,'psnr').mean();y=series(k,'scaledPSNR').mean()
        a.plot([x,y],[i,i],c='#ADC1CE',lw=2.4,zorder=1)
        a.scatter(x,i,s=31,c=blue,zorder=3,label='Direct' if not i else None)
        a.scatter(y,i,s=25,c=orange,marker='D',zorder=3,label='After reference mean matching' if not i else None)
        a.text(x-.34,i,f'{x:.2f}',ha='right',va='center',fontsize=8.6)
        a.text(y+.34,i,f'{y:.2f}',ha='left',va='center',fontsize=8.6)
    a.set(yticks=np.arange(7),yticklabels=t,xlim=(5,25),ylim=(-.5,6.5),xlabel='Mean test PSNR (dB)')
    a.spines['left'].set_visible(False);a.tick_params(axis='y',length=0)
    a.legend(loc='upper center',bbox_to_anchor=(.48,1.185),ncol=2)
    output(f,19)
if __name__=='__main__':
    together();reversal();curves();bases();curve_net();flow()
    development();tune();process()
    diffplot(14,'color','ssim','Change in luma SSIM after DCT shrinkage','+.4f')
    region()
    diffplot(17,'zero','psnr','PSNR difference (full method minus Zero-DCE, dB)','+.2f')
    brightness();ranking()
