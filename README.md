# Radar da Câmara Municipal de Pirapozinho-SP

O que cada vereador de Pirapozinho faz, só com dados oficiais: presença nas
sessões, propostas apresentadas e projetos. Sem nota e sem opinião: só o dado,
com link para a fonte oficial.

## Fonte dos dados

Site da Câmara Municipal de Pirapozinho:
https://www.camarapirapozinho.sp.gov.br/

A Câmara não usa SAPL e não tem API, JSON, RSS nem exportação em CSV/Excel.
Os dados são lidos das páginas públicas do site (HTML) pelo robô
`scraper.py`, com 2 segundos entre as requisições (0,7 s nas coletas
manuais de fim de semana, com até 3 requisições em paralelo) e até
6 tentativas por página, porque o servidor cai e volta com frequência.

## O que tem aqui

- `scraper.py` — robô de coleta (Python 3, só biblioteca padrão, sem
  dependências). Uso: `python3 -u scraper.py --ano 2026 --out dados`
- `coleta_completa.py` — coleta completa 2025–2026 (vereadores,
  proposições por vereador, listas gerais, projetos tramitados e
  frequência). Uso: `python3 -u coleta_completa.py`
- `dados/` — dados coletados em JSON: vereadores, proposições por
  vereador, indicações, moções e requerimentos por ano (com contagem por
  autor), projetos de lei e de decreto legislativo tramitados, e
  frequência por sessão/ano.
- `RELATORIO-AUTOMACAO.md` — investigação técnica: o que dá para
  automatizar, o que não dá, e por quê.

## O que NÃO tem (ainda)

**Como votou, por vereador.** A Câmara não publica voto nominal por
vereador de forma sistemática no site: o relatório de votação por
projeto veio vazio nos projetos testados e a página "Votações Nominais"
só tem 1 arquivo em 2026. Por isso este Radar não mostra votação por
vereador — mostrar um número inventado ou parcial seria enganar o
morador. Se a Câmara passar a publicar, a aba entra.

## Atenção antes de usar os números

- A lista de vereadores do site não bate com a lista de eleitos de 2024
  do TSE, provavelmente por suplências ao longo do mandato (ex.: Severino
  só aparece na frequência de 23/02/2026 e a suplente Regina assume as
  demais sessões). Confirme a composição atual antes de publicar fichas.
- O site distingue "Falta Justificada" de "Ausente". Falta justificada
  não é falta simples: as duas são mostradas separadas.
- 2 indicações de 2026 não têm autor registrado — não são atribuídas a
  ninguém.
- No perfil de cada vereador, partido e votos aparecem como
  "Não disponível" no site. Partido vem da lista de vereadores; votos
  precisam ser cruzados com o TSE.

## Números da coleta (verificados)

- Indicações 2026: 119
- Frequência 2026: 18 sessões ordinárias
- Vereadores (19ª Legislatura): 11

Os totais completos por vereador e por tipo estão em
`coleta_completa_resumo.json`.
