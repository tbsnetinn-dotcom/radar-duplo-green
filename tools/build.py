"""Gera radar.json a partir de historico.json + tools/semana.json.
Uso: cd radar-site && python3 tools/build.py
semana.json: {"atualizado_em", "tabelas": {liga: {time: [pos, pts]}}, "jogos": [{liga, data, hora, mandante, visitante}], "meta": [...] opcional}
Nomes dos times iguais às chaves de historico.json["times"] e das tabelas."""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from gen import build
H = json.load(open('historico.json')); S = json.load(open('tools/semana.json'))
T, CA = H['times'], H.get('confrontos_anteriores', {})
NT = {'Premier League': 20, 'Serie A': 20, 'LaLiga': 20, 'Ligue 1': 18, 'Bundesliga': 18, 'Eredivisie': 18, 'Süper Lig': 18}
PFX = {'Premier League': 'pl', 'Serie A': 'sa', 'LaLiga': 'll', 'Ligue 1': 'l1', 'Bundesliga': 'bl', 'Eredivisie': 'ne', 'Süper Lig': 'tr'}
def slug(s): return re.sub(r'[^a-z]', '', s.lower().replace('á','a').replace('é','e').replace('í','i').replace('ó','o').replace('ú','u').replace('ñ','n').replace('ü','u').replace('ö','o').replace('ş','s').replace('ç','c').replace('ğ','g').replace('ı','i'))[:3]
def base(a): return re.sub(r' \(.*\)$', '', a)
def season_h2h(m, v):
    out = []
    for x in T.get(m, []):
        if base(x['adversario']) != v: continue
        a, b = x['placar'].split('-')
        if x['local'] == 'C': jogo, seq = f"{m} {a}-{b} {v}", x['sequencia']
        else:
            jogo = f"{v} {b}-{a} {m}"; seq = x['sequencia']
            if seq and seq != 'sem gols': seq = ', '.join(re.sub(r'^(\d+)-(\d+)', lambda q: f"{q[2]}-{q[1]}", s.strip()) for s in seq.split(','))
        out.append({"data": x['data'], "jogo": jogo, "sequencia": seq, "pa": x['pa'], "dg": x['dg'], "reacao": x['reacao']})
    return out
rows = []
for j in S['jogos']:
    liga, data, hora, m, v = j['liga'], j['data'], j['hora'], j['mandante'], j['visitante']
    TB = {k: tuple(x) for k, x in S['tabelas'][liga].items()}
    Lm, Lv = T.get(m, []), T.get(v, [])
    hh = CA.get(' x '.join(sorted((m, v))), []) + season_h2h(m, v)
    hh = sorted({x['data'] or x['jogo']: x for x in hh}.values(), key=lambda x: x['data'] or '0', reverse=True)[:3]
    extra = [f"{n} com histórico parcial ({len(L)} jogos com placar confirmado)" for n, L in ((m, Lm), (v, Lv)) if len(L) < 10]
    ctx = ('Atenção: ' + '; '.join(extra) + ', então a nota tem menos base.') if extra else ''
    r = build(f"{PFX[liga]}-{slug(m)}-{slug(v)}-{data[8:]}{data[5:7]}", liga, data, hora, m, v, Lm, Lv, hh, TB, NT[liga], ctx)
    if extra:
        r['nota'] = min(r['nota'], 60); r['nivel'] = 'Forte' if r['nota'] >= 72 else 'Bom' if r['nota'] >= 55 else 'Médio' if r['nota'] >= 41 else 'Fraco'
    rows.append(r)
rows.sort(key=lambda r: -r['nota'])
for i, r in enumerate(rows): r['rank'] = i + 1
old = json.load(open('radar.json')) if os.path.exists('radar.json') else {}
json.dump({"atualizado_em": S['atualizado_em'], "rows": rows, "meta": S.get('meta') or old.get('meta', [])}, open('radar.json', 'w'), ensure_ascii=False, indent=1)
print(len(rows), 'jogos;', ', '.join(f"{r['mandante']} x {r['visitante']} {r['nota']}" for r in rows[:5]))
