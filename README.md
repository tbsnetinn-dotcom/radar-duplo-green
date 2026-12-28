# Radar Duplo Green

Site estático com o ranking diário dos jogos das 5 grandes ligas europeias com mais cara de duplo green (favorito abre 2 gols e o adversário busca o empate).

- `index.html`: a página.
- `radar.json`: os jogos e as notas. Atualizado todo dia às 6:42 (Brasília) por uma rotina do Claude.
- `netlify.toml`: configuração da Netlify (publica a raiz, sem build).

## historico.json

Todos os jogos da temporada 2026–27 de cada time das 4 ligas, do mais recente pro mais antigo, com placar e sequência dos gols. A rotina diária só acrescenta os resultados novos aqui e recalcula o `radar.json` a partir dele.
