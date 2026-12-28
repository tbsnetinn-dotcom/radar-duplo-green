import re, json
from seq import g

def res(it):
    m = re.match(r'(\d+)-(\d+)', it.get('placar') or '')
    if not m: return None
    a, b = int(m[1]), int(m[2]); return 'V' if a > b else 'D' if a < b else 'E'

def side(seq):
    """quem abriu 2: 'T' (o time da linha / mandante no confronto) ou 'O'"""
    for p in (seq or '').split(','):
        m = re.match(r'\s*(\d+)-(\d+)', p)
        if m and abs(int(m[1]) - int(m[2])) >= 2: return 'T' if int(m[1]) > int(m[2]) else 'O'
    return None

def path(seq, maxn=5):
    pts = [re.match(r'\s*(\d+-\d+)', p) for p in (seq or '').split(',')]
    pts = [m[1] for m in pts if m]
    return ' → '.join(pts if len(pts) <= maxn else pts[:2] + ['…'] + pts[-2:])

def opp(it): return re.sub(r' \(.*\)$', '', it.get('adversario') or '')
def score(it): return it.get('placar') or ''
def goals(it):
    m = re.match(r'(\d+)-(\d+)', it.get('placar') or ''); return int(m[1]) + int(m[2]) if m else 0

def h(date, home, away, ev):
    """confronto: ev do ponto de vista do mandante (T/O) ou 'SCORE x-y'"""
    date = date if not re.search(r'-00', date or '') else ''
    if ev and ev.startswith('SCORE'):
        a, b = map(int, ev.split()[1].split('-'))
        return {"data": date, "jogo": f"{home} {a}-{b} {away}", "sequencia": "", "pa": abs(a-b) >= 2, "dg": False, "reacao": False}
    x = g(date, away, 'C', ev)
    a, b = x['placar'].split('-')
    return {"data": date, "jogo": f"{home} {a}-{b} {away}", "sequencia": x['sequencia'], "pa": x['pa'], "dg": x['dg'], "reacao": x['reacao']}

def gs(date, opp_, local, ev, comp=''):
    """jogo de um time; ev pode ser 'SCORE x-y' quando não há minutos"""
    if ev and ev.startswith('SCORE'):
        a, b = map(int, ev.split()[1].split('-'))
        adv = opp_ + (f' ({comp})' if comp else '')
        return {"data": date, "adversario": adv, "local": local, "placar": f"{a}-{b}", "sequencia": "", "pa": abs(a-b) >= 2, "dg": False, "reacao": False}
    return g(date, opp_, local, ev, comp)

def gf_(it):
    m = re.match(r'(\d+)-(\d+)', it.get('placar') or ''); return int(m[1]) if m else 0
def ga_(it):
    m = re.match(r'(\d+)-(\d+)', it.get('placar') or ''); return int(m[2]) if m else 0
import math
def p2(lam): return 1 - math.exp(-lam) * (1 + lam)
def direcao(a, b):
    # a abre 2 em cima de b, e b busca o empate/virada
    na, nb = max(1, a['n']), max(1, b['n'])
    abre = (a['abriu'] / na + b['sofreu'] / nb) / 2
    lam = 0.6 * (b['gf'] / nb + a['ga'] / na) / 2   # gols que b ainda faz no tempo que sobra
    emp_n = b['sofreu'] + a['abriu']
    emp = (b['buscou_dg'] + a['cedeu_dg']) / emp_n if emp_n else p2(lam)
    w = min(1, emp_n / 8)
    reage = (1 - w * .5) * p2(lam) + w * .5 * emp
    return abre, reage, b['gf'] / nb, lam

def stats(L):
    pa = [x for x in L if x['pa']]
    return dict(n=len(L), pa=len(pa), dg=sum(x['dg'] for x in L), rc=sum(bool(x['dg'] or x.get('reacao')) for x in L),
                g3=sum(goals(x) >= 3 for x in L), gols=sum(goals(x) for x in L),
                v=sum(res(x) == 'V' for x in L), e=sum(res(x) == 'E' for x in L), d=sum(res(x) == 'D' for x in L),
                abriu=sum(x['pa'] and side(x['sequencia']) == 'T' for x in L), sofreu=sum(x['pa'] and side(x['sequencia']) == 'O' for x in L),
                cedeu=sum(bool(x['dg'] or x.get('reacao')) and side(x['sequencia']) == 'T' for x in L),
                reagiu=sum(bool(x['dg'] or x.get('reacao')) and side(x['sequencia']) == 'O' for x in L),
                cedeu_dg=sum(bool(x['dg']) and side(x['sequencia']) == 'T' for x in L),
                buscou_dg=sum(bool(x['dg']) and side(x['sequencia']) == 'O' for x in L),
                gf=sum(gf_(x) for x in L), ga=sum(ga_(x) for x in L))

def cite_pa(name, L, k=3):
    ex = []
    for x in L:
        if not x['pa']: continue
        sd = side(x['sequencia'])
        if sd == 'T': ex.append(f"abriu 2 contra {opp(x)} ({score(x)})")
        elif sd == 'O': ex.append(f"levou 2 de {opp(x)} ({score(x)})")
        else: ex.append(f"{score(x)} com {opp(x)}")
        if len(ex) >= k: break
    return ex

def cite_rc(name, L, k=2):
    ex = []
    for x in L:
        if not (x['dg'] or x.get('reacao')): continue
        sd = side(x['sequencia']); p = path(x['sequencia'])
        verb = ('cedeu o empate' if x['dg'] and res(x) == 'E' else 'levou a virada' if x['dg'] else 'deixou diminuir') if sd == 'T' else \
               ('buscou o empate' if x['dg'] and res(x) == 'E' else 'virou' if x['dg'] else 'diminuiu')
        ex.append(f"{verb} contra {opp(x)} ({p})")
        if len(ex) >= k: break
    return ex

def join(xs):
    return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' e ' + xs[-1]

def build(gid, liga, data, hora, m, v, Lm, Lv, H, tab, nteams, extra_ctx=''):
    sm, sv, sh = stats(Lm), stats(Lv), stats(H)
    pa = sm['pa'] + sv['pa']; rc = sm['rc'] + sv['rc']; dg = sm['dg'] + sv['dg']; g3 = sm['g3'] + sv['g3']
    pm, ptm = tab[m]; pv, ptv = tab[v]
    # nota: duas direções (A abre 2 e B busca; B abre 2 e A busca)
    N = max(1, sm['n'] + sv['n'])
    pr_s = pa / N; rr_s = rc / max(1, pa)
    r5m, r5v = stats(Lm[:5]), stats(Lv[:5])
    pa5 = r5m['pa'] + r5v['pa']; rc5 = r5m['rc'] + r5v['rc']; dg5 = r5m['dg'] + r5v['dg']
    am, rv, gfv, _ = direcao(sm, sv)   # mandante abre, visitante busca
    av, rm, gfm, _ = direcao(sv, sm)   # visitante abre, mandante busca
    P = am * rv + av * rm
    n = 12 + 330 * P
    n += min(8, 2 * sh['pa'] + 3 * sh['dg'] + 2 * sh['rc'])
    n += 0.8 * rc5 + 1.2 * dg5 - 2
    if sh['n'] >= 2 and sh['pa'] == 0: n -= 3
    DIR = (m, v, am, rv, gfv) if am * rv >= av * rm else (v, m, av, rm, gfm)
    FAV = (m, v, am, rv, gfv) if am >= av else (v, m, av, rm, gfm)
    zona = nteams - 2
    def need(p, pts, top_pts):
        if p >= zona: return 'rebaixamento'
        if p == 1 or (p <= 3 and top_pts - pts <= 4): return 'título'
        if p <= 7: return 'europa'
        if p >= zona - 3: return 'perto da zona'
        return 'meio'
    top = max(x[1] for x in tab.values())
    nm, nv = need(pm, ptm, top), need(pv, ptv, top)
    adj = 0
    if nm in ('rebaixamento', 'título'): adj += 4
    if nv in ('rebaixamento', 'título'): adj += 2
    if nm == 'meio' and nv == 'meio': adj -= 3
    n = 20 + (n + adj - 19) * 68 / 54
    n = int(round(max(12, min(92, n))))
    nivel = 'Forte' if n >= 72 else 'Bom' if n >= 55 else 'Médio' if n >= 41 else 'Fraco'
    # textos
    pr = pr_s; rr = rr_s
    lvl_pa = 'Sim' if pr >= .5 else 'Possível' if pr >= .3 else 'Difícil'
    lvl_rc = 'Sim' if rr >= .6 and rc >= 2 else 'Às vezes' if rr >= .35 else 'Pouco' if rc >= 1 else 'Quase nunca'
    X, Y, ox, ry, gy = DIR if DIR[2] >= .3 else FAV
    gtxt = str(round(gy, 1)).replace('.', ',')
    mo = max(am, av)
    if ox >= .3 and ry < .10: ver = f"{X} pode abrir 2, mas {Y} quase nunca reage depois de ficar 2 atrás (faz {gtxt} gol por jogo)."
    elif n >= 60: ver = "Os dois podem abrir 2 e quem fica atrás tem gol pra reagir: cara de DG."
    elif n >= 47 and mo >= .35: ver = "Alguém deve abrir 2 e quem fica atrás tem gol pra reagir: vale acompanhar."
    elif n >= 47: ver = "Jogo mais equilibrado, mas os dois já tiveram PA com reação: vale acompanhar."
    elif mo >= .35: ver = "Alguém deve abrir 2, mas quem fica atrás quase não reage."
    else: ver = "Jogo travado: pouca chance de PA e pouca reação."
    if dg + sh['dg'] >= 3 and n >= 47: ver = ver[:-1] + f", e os dois já somam {dg + sh['dg']} DG na temporada."
    if sh['n'] >= 2 and sh['pa'] == 0 and n >= 47: ver = ver[:-1] + "; o freio é o confronto direto travado."
    def pa_line(name, L, s):
        ex = cite_pa(name, L)
        return f"{name} teve PA em {s['pa']} dos {s['n']} jogos da temporada" + (f"; os mais recentes: {join(ex)}." if ex else ".")
    a1 = f"{lvl_pa}. {pa_line(m, Lm, sm)} {pa_line(v, Lv, sv)}"
    def rc_line(name, L, s):
        ex = cite_rc(name, L, 3)
        if not s['pa']: return f"{name} não teve PA nos {s['n']} jogos da temporada."
        if not ex: return f"Nos {s['pa']} PA de {name}, quem estava atrás não marcou depois."
        return f"{name}: {s['rc']} de {s['pa']} PA com reação na temporada, {s['dg']} {'virou' if s['dg']==1 else 'viraram'} DG ({join(ex)})."
    a2 = f"{lvl_rc}. {rc_line(m, Lm, sm)} {rc_line(v, Lv, sv)}"
    if not H: a3 = "Não há confrontos recentes."
    else:
        lst = ', '.join(x['jogo'] for x in H[:4])
        if sh['pa'] == 0: pat = f"Travados: nenhum PA nos últimos {sh['n']}"
        elif sh['rc']: pat = f"Abertos: {sh['pa']} PA e {sh['rc']} com reação nos últimos {sh['n']}"
        else: pat = f"{sh['pa']} PA nos últimos {sh['n']}, sem reação"
        a3 = f"{pat} ({lst})."
    def form(name, L, s):
        return f"{name}: {s['v']}V {s['e']}E {s['d']}D nos últimos {s['n']}, {s['gols']/max(1,s['n']):.1f} gols por jogo".replace('.', ',', 1) if False else \
               f"{name}: {s['v']}V {s['e']}E {s['d']}D nos últimos {s['n']}, média de {str(round(s['gols']/max(1,s['n']),1)).replace('.',',')} gols por jogo"
    a4 = f"{form(m, Lm[:5], r5m)}. {form(v, Lv[:5], r5v)}. Nos últimos 5: {pa5} PA e {rc5} com reação somando os dois."
    NEED = {'rebaixamento': 'está na zona de rebaixamento e precisa pontuar', 'título': 'briga pelo título', 'europa': 'briga por vaga europeia',
            'perto da zona': 'está perto da zona de baixo', 'meio': 'está no meio da tabela, sem urgência'}
    ctx = f"{m} é {pm}º ({ptm} pts) e {NEED[nm]}; {v} é {pv}º ({ptv} pts) e {NEED[nv]}. "
    if nm in ('rebaixamento', 'perto da zona') and pm > pv: ctx += f"Em casa, {m} tende a se lançar se ficar atrás."
    elif nv in ('rebaixamento', 'perto da zona'): ctx += f"{v} precisa do resultado e tende a ir pra cima se ficar atrás."
    elif nm == 'título' or nv == 'título': ctx += "Quem briga lá em cima não pode tropeçar: se abrir 2, tende a administrar, e é aí que a reação aparece."
    elif nm == 'meio' and nv == 'meio': ctx += "Sem pressão de tabela, a tendência é um jogo mais morno."
    else: ctx += "Os dois precisam do resultado, então ninguém se contenta cedo."
    if extra_ctx: ctx += ' ' + extra_ctx
    fav = m if pm <= pv else v
    abre = [x for x, s in ((m, sm), (v, sv)) if s['abriu'] >= 2] or [x for x, s in ((m, sm), (v, sv)) if s['pa']]
    reag = [x for x, s in ((m, sm), (v, sv)) if s['reagiu'] or s['cedeu']]
    def first_open(L):
        for x in L:
            if x['pa'] and side(x['sequencia']) == 'T': return f"abriu 2 contra {opp(x)} ({score(x)})"
        return ''
    ab = [(x, first_open(Lx)) for x, Lx in ((m, Lm), (v, Lv))]
    ab = [(x, t) for x, t in ab if t]
    abre2 = '; '.join(f"{x} {t}" for x, t in ab) or "Ninguém abriu 2 com frequência na temporada."
    reacao = '; '.join(f"{x}: " + cite_rc(x, Lx, 1)[0] for x, Lx in ((m, Lm), (v, Lv)) if cite_rc(x, Lx, 1)) or "Ninguém reagiu depois de ficar 2 atrás na temporada."
    contra = []
    if sh['n'] >= 2 and sh['pa'] == 0: contra.append(f"os últimos {sh['n']} confrontos foram travados")
    if pa >= 4 and max(rv, rm) < .12: contra.append("quando alguém abre 2, o outro quase nunca reage")
    if pr < .3: contra.append(f"só {pa} PA em {sm['n'] + sv['n']} jogos dos dois na temporada")
    if nm == 'meio' and nv == 'meio': contra.append("sem pressão de tabela")
    if FAV[2] >= .3 and FAV[3] < .12: contra.insert(0, f"se {FAV[0]} abrir 2, {FAV[1]} precisa de 2 gols e quase nunca reagiu quando ficou 2 atrás na temporada")
    contra = (contra[0][0].upper() + '; '.join(contra)[1:] + '.') if contra else "Nada forte contra; a dúvida é o placar se abrir cedo."
    resumo = f"Temporada. {m}: {sm['pa']} PA, {sm['dg']} DG e {sm['rc']} com reação em {sm['n']} jogos. {v}: {sv['pa']} PA, {sv['dg']} DG e {sv['rc']} com reação em {sv['n']} jogos. " + \
             (f"Confrontos: {sh['pa']} PA e {sh['dg']} DG nos últimos {sh['n']}." if H else "Sem confrontos recentes.")
    return {"id": gid, "rank": 0, "liga": liga, "data": data, "hora": hora, "mandante": m, "visitante": v,
            "pos_mandante": pm, "pts_mandante": ptm, "pos_visitante": pv, "pts_visitante": ptv,
            "favorito": fav, "odd_favorito": None, "nota": n, "nivel": nivel, "veredito": ver, "contexto": ctx,
            "analise": [{"titulo": "Alguém abre 2?", "texto": a1}, {"titulo": "Quem fica atrás reage?", "texto": a2},
                        {"titulo": "Confrontos diretos", "texto": a3}, {"titulo": "Momento", "texto": a4}],
            "abre2": abre2, "reacao": reacao, "contra": contra, "resumo_historico": resumo,
            "recentes_mandante": Lm, "recentes_visitante": Lv, "confrontos": H}
