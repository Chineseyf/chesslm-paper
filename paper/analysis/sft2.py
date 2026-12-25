"""Recompute SFT2 games and opening-cluster intervals. Optional PGN replay with python-chess."""
from pathlib import Path
from collections import Counter
import sys,csv,numpy as np
D=Path(__file__).resolve().parent
def rows(name):
    with (D/name).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))
def replay(actual=None):
    import chess,chess.pgn
    opens={o['id']:o['uci'].split() for o in rows('openings.csv')}
    fallback={(int(k['round']),int(k['ply'])):k for k in rows('fallback.csv')}
    records=rows('sft2.csv')
    with (D/'SFT2.pgn').open(encoding='utf-8-sig') as f:
        for i,r in enumerate(records,1):
            game=chess.pgn.read_game(f)
            assert game and not game.errors and int(game.headers['Round'])==i==int(r['round'])
            for key,col in [('Result','result'),('Pair','pair'),('EndReason','end'),('Policy','method'),('OpeningId','opening')]:
                assert game.headers[key]==r[col],(i,key)
            white=r['model_color']=='W'
            assert 'SFT2' in game.headers['White' if white else 'Black']
            moves=list(game.mainline_moves())
            seq=[m.uci() for m in moves]
            assert seq[:8]==opens[r['opening']]
            if actual is not None:assert seq==actual[i]
            b=game.board()
            decisions=0
            for ply,m in enumerate(moves,1):
                assert m in b.legal_moves
                if ply>8 and white==b.turn:decisions+=1
                k=fallback.pop((i,ply),None)
                if k:assert k['pair']==r['pair'] and k['score_move']==m.uci() and white==b.turn
                b.push(m)
            assert decisions==int(r['decisions']) and len(moves)<=300
            reason=r['end']
            if reason=='THREEFOLD':assert b.is_repetition(3)
            elif reason=='PLY_CAP':assert len(moves)==300
            elif reason=='FIFTY_MOVES':assert b.is_fifty_moves()
            else:
                t=b.outcome()
                assert t and t.termination.name==reason and t.result()==r['result'],(i,reason,t)
            if reason!='CHECKMATE':assert r['result']=='1/2-1/2'
        assert chess.pgn.read_game(f) is None and not fallback
    print('PGN replay OK:',len(records),'games')
def summarize():
    R=rows('sft2.csv')
    A=rows('openings.csv')
    G='generate_with_score_fallback'
    S='score'
    K={(x['opening'],x['level'],x['model_color'],x['method']):x for x in R}
    assert len(A)==50 and len(K)==len(R)==400
    for r in R:
        assert r['pair']=='-'.join([r['opening'],r['level'],r['model_color']])
        points={'1-0':1,'1/2-1/2':0.5,'0-1':0}[r['result']]
        assert float(r['model_points'])==(points if r['model_color']=='W' else 1-points)
    fallback=rows('fallback.csv')
    assert len(fallback)==5 and len({u['round'] for u in fallback})==4
    assert Counter(u['reason'] for u in fallback)=={'illegal':4,'unparseable':1}
    for r in R:
        assert int(r['fallbacks'])==sum(f['round']==r['round'] for f in fallback)
    for level in ['1320','1600','all']:
        for pol in [G,S]:
            a=[r for r in R if r['method']==pol and level in (r['level'],'all')]
            w,d,l=[sum(float(t['model_points'])==k for t in a) for k in (1,.5,0)]
            print('SFT2',level,pol,'WDL',w,d,l,'score %',100*(w+d/2)/len(a),'fallback / decisions',sum(int(t['fallbacks']) for t in a),sum(int(t['decisions']) for t in a),'repetitions',sum(t['end']=='THREEFOLD' for t in a))
            if level=='all':
                assert (w,d,l)==((83,64,53) if pol==G else (112,47,41))
                assert sum(int(t['decisions']) for t in a)==(9411 if pol==G else 8779)
    for exclude in ['none','board','history']:
        a=[o['id'] for o in A if o.get(exclude,'0')=='0']
        n=len(a)
        idx=np.random.default_rng(20261225).integers(0,n,size=(100000,n))
        X=np.array([[[[float(K[o,e,c,m]['model_points']) for m in (G,S)] for c in 'WB'] for e in ['1320','1600']] for o in a])
        for j in (0,1,2):
            t=(X[:,j,:,:].mean(axis=1) if j<2 else X.mean(axis=(1,2)))*100
            d=t[:,1]-t[:,0]
            ci=np.percentile(d[idx].mean(axis=1),[2.5,97.5])
            print(exclude,n,['1320','1600','combined'][j],t.mean(axis=0).round(3),round(d.mean(),3),ci.round(3),'better/equal/worse',[(np.sign(d)==s).sum().item() for s in (1,0,-1)])
            if j==2 and n==50:assert d.mean()==10.25 and np.allclose(ci,[4,16.75])
if __name__=='__main__':
    summarize()
    if '--pgn' in sys.argv:replay()
