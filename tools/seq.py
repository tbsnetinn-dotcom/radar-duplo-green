import re, json
def mins(m):
    a=m.split('+'); return int(a[0])+ (int(a[1])/100 if len(a)>1 else 0)
def g(date, opp, local, ev, comp=''):
    """ev: string of tokens like T4 O34 ...; '' for 0-0; None if unknown"""
    t=o=0; seq=[]; pa=False; lead2=set(); reac=False
    for tok in (ev or '').split():
        side, m = tok[0], tok[1:]
        if side=='T': t+=1
        else: o+=1
        seq.append(f"{t}-{o} {m}'")
        if lead2 and ((side=='T' and 'O' in lead2) or (side=='O' and 'T' in lead2)): reac=True
        if t-o>=2: pa=True; lead2.add('T')
        if o-t>=2: pa=True; lead2.add('O')
    # DG: quem abriu 2 não venceu (cedeu empate ou virada)
    dg = ('T' in lead2 and t<=o) or ('O' in lead2 and o<=t)
    adv = opp + (f' ({comp})' if comp else '')
    return {"data":date,"adversario":adv,"local":local,"placar":f"{t}-{o}","sequencia":", ".join(seq) if seq else ("sem gols" if ev=='' else ""),"pa":pa,"dg":dg,"reacao":reac}
def h(date, jogo, seq, pa, dg=False):
    return {"data":date,"jogo":jogo,"sequencia":seq,"pa":pa,"dg":dg}
