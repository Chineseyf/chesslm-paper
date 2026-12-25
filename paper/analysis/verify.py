"""Recalculate the aggregate results in the Chinese draft. Python 3.10+ and NumPy."""
from collections import Counter,defaultdict
from pathlib import Path
import gzip,json,csv,math,statistics as st
import numpy as np
D=Path(__file__).resolve().parent
def read(f):
    with (gzip.open if f.endswith('.gz') else open)(D/f,'rt',encoding='utf8') as h:
        return list(csv.DictReader(h))
def categories(g,s):
    return 'invalid' if not g else 'same' if g==s else 'origin' if g[:2]!=s[:2] else 'destination'
def checks(r):
    m=r['candidates'].split()
    cp=list(map(int,r['cp'].split()))
    return m,cp
def static():
    rows=read('static.csv.gz')
    assert len(rows)==5000
    stats=Counter()
    groups=defaultdict(lambda:[0,0,0])
    changes=Counter()
    for r in rows:
        m,c=checks(r)
        g,s=r['generate'],r['score']
        typ=categories(g,s)
        changes[typ]+=1
        changes[typ+' net']+=int(s==m[0])-int(g==m[0])
        group=groups[r['game_group']]
        group[0]+=1
        group[1]+=int(s==m[0])-int(g==m[0])
        group[2]+=int(s in m)-int(g in m)
        stats['tied']+=int(c[0] in c[1:])
        for k,v in [('score',s),('generate',g)]:
            stats[k+' legal']+=bool(v)
            stats[k+' first']+=int(v==m[0])
            stats[k+' top5']+=int(v in m)
            stats[k+' tied']+=int(v in m and c[m.index(v)]==c[0])
            stats[k+' max']+=int(v in m and c[m.index(v)]==max(c))
            if v!= (s if k=='generate' else g) and v==m[0]:changes[typ+' '+k]+=1
    assert stats['score first']==2319 and stats['generate first']==2176 and len(groups)==4824
    assert [changes[x+' net'] for x in ('invalid','origin','destination')]==[2,117,24]
    print('SFT2 static',dict(stats),dict(changes))
    # Exact grouping of a cluster bootstrap by cluster size and net hits.
    n=len(groups)
    freq=Counter(map(tuple,groups.values()))
    b=np.random.default_rng(20261225).multinomial(n,np.array(list(freq.values()))/n,size=100000)@np.array(list(freq))
    print('N clusters, paired interval pp',n,np.percentile(b[:,1:]/b[:,0:1]*100,[2.5,97.5],axis=0))
    t=sorted(int(x['latency_ns'])/1e9 for x in rows)
    print('4090 D mean/median/p95/max in s, timeouts',st.mean(t),st.median(t),t[4749],max(t),sum(x>15 for x in t))
    print('peak GiB',*[max(int(x[k]) for x in rows)/2**30 for k in ['allocated','reserved']])
def tactics():
    rows=[{k:int(v) for k,v in r.items()} for r in read('tactics.csv.gz')]
    assert len(rows)==5004
    c=Counter((r['s_first']-r['g_first'],r['s_solved']-r['g_solved']) for r in rows)
    d=np.random.default_rng(20261225).multinomial(len(rows),np.array(list(c.values()))/len(rows),size=100000)@np.array(list(c))
    print('tactics CI',np.percentile(100*d/len(rows),[2.5,97.5],axis=0))
    for key in ['first','solved','strict','mate']:
        print(key,[sum(r[p+'_'+key] for r in rows) for p in ('g','s')])
    assert sum(r['mate1'] for r in rows)==698
    common=[r for r in rows if r['s_first'] and r['g_first'] and r['length']>1]
    print('common multi-step',len(common),[sum(r[k] for r in common) for k in ('g_solved','s_solved')])
    for name in ('first','solved'):
        print(name,'exclusive',Counter((r['g_'+name],r['s_'+name]) for r in rows))
def validation():
    v=read('validation.csv.gz')
    counts=Counter()
    for r in v:
        m,c=checks(r)
        s=r['s46875']
        a=c[0] in c[1:]
        b=c[0]<max(c)
        counts.update({'tied':int(a),'below max':int(b),'both':int(a and b),'first':int(s==m[0]),'tied first':int(s in m and c[m.index(s)]==c[0]),'max':int(s in m and c[m.index(s)]==max(c)),'first earlier':int(r['s15625']==m[0]),'top5':int(s in m)})
    print('Validation',dict(counts),v[172])
    assert [counts[k] for k in ['first','tied first','max']]==[171,177,175]
    train=read('train.csv')
    assert sum(int(r['n']) for r in train)==46863
    print('Training windows',train[0],train[-1])
    with gzip.open(D/'sample-cp.json.gz','rt') as h: sample=json.load(h)
    assert len(sample)==26504
    for T in (1,2,4):
        head=[]; buckets=defaultdict(list)
        for c in sample:
            v=[100/(1+math.exp(-0.00368208*t)) for t in c]
            ex=[math.exp((t-max(v))/T) for t in v]
            head.append(ex[0]/sum(ex))
            gap=max(c)-sorted(c)[-2]
            upper=next(t for t in [0,10,25,50,100,200000] if gap<=t)
            buckets[upper].append(max(ex)/sum(ex))
        print('T, mean first',T,st.mean(head))
        if T==2:print('Gap upper bounds, n, mean max',[(k,len(b),round(100*st.mean(b),2)) for k,b in sorted(buckets.items())])
def paired():
    a=read('positions.csv.gz')
    print('SFT1 static',len(a),*[sum(r[k]==r['first'] for r in a) for k in ['generate','score']])
    r=read('paired.csv')
    assert len(r)==len({(t['opening'],t['elo'],t['color'],t['method']) for t in r})==400
    for m in ('generate','score'):
        rr=[x for x in r if x['method']==m]
        print('SFT1',m,Counter(float(z['score']) for z in rr),'fallback',sum(int(z['fallback']) for z in rr))
    idx=np.random.default_rng(20261225).integers(0,50,size=(100000,50))
    for levels in [('1320',),('1600',),('1320','1600')]:
        d=np.zeros(50); first=np.zeros(50)
        for x in r:
            if x['elo'] not in levels:continue
            i=int(x['opening'])-1
            first[i]=int(x['match_row'])
            d[i]+=float(x['score'])*(1 if x['method']=='score' else -1)*100/(2*len(levels))
        print(levels,'delta pp, CI',d.mean(),np.percentile(d[idx].mean(axis=1),[2.5,97.5]))
        for cutoff in [5760000,26503765]:
            keep=(first==0)|(first>cutoff)
            print('excluding through row',cutoff,keep.sum(),d[keep].mean())
    data=json.loads((D/'release/aggregates.json').read_text(encoding='utf-8'))
    for key,items in dict(direct={'sft2':data['direct_score']['sft2_vs_sft1_WDL']},**data['sf19_score_0.2s_WDL']).items():
        for name,(w,h,l) in items.items():
            print(key,name,w,h,l,'win/score',100*w/(w+h+l),100*(w+.5*h)/(w+h+l))
if __name__=='__main__':
    static()
    tactics()
    validation()
    paired()
