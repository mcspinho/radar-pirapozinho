# Radar da Câmara Municipal de Pirapozinho-SP

O que cada vereador de Pirapozinho faz, só com dados oficiais: presença nas
sessões, propostas apresentadas e projetos. Sem nota e sem opinião: só o dado,
com link para a fonte oficial.

## O site

O site público do Radar é gerado a partir dos dados deste repositório
(`index.html` + `dados/site_data.json`) e publicado pelo GitHub Pages.
Endereço: **https://mcspinho.github.io/radar-pirapozinho/**

O site é compacto e dinâmico: atalhos no topo (bairro, vereadores,
custo, presença, propostas, repetidos, fontes), busca por bairro logo
no começo, fichas de vereadores que abrem e fecham, com busca por nome,
filtro por partido e ordenação. Modelo de apresentação: Radar PTlândia
(radarptlandia.org) — só a forma de apresentar; textos, nomes e dados
são todos de Pirapozinho.

Todo dia de madrugada um robô do GitHub Actions roda o scraper, classifica
as propostas e republica o site — mas só publica se a coleta vier completa
(`.github/workflows/atualizar.yml`). Se a coleta vier incompleta, a última
versão boa continua no ar.

## Fonte dos dados

Site da Câmara Municipal de Pirapozinho:
https://www.camarapirapozinho.sp.gov.br/

A Câmara não usa SAPL e não tem API, JSON, RSS nem exportação em CSV/Excel.
Os dados são lidos das páginas públicas do site (HTML) pelo robô
`scraper.py`, com 2 segundos entre as requisições (0,7 s nas coletas
manuais de fim de semana, com até 3 requisições em paralelo) e até
6 tentativas por página, porque o servidor cai e volta com frequência.

## O que tem aqui

- `index.html` — o site público (fundo branco, para celular, linguagem
  simples). Lê `dados/site_data.json`.
- `scraper.py` — robô de coleta (Python 3, só biblioteca padrão, sem
  dependências). Uso: `python3 -u scraper.py --ano 2026 --out dados`
- `coleta_completa.py` — coleta completa 2025–2026 (vereadores,
  proposições por vereador, listas gerais, projetos tramitados, projetos
  em tramitação e frequência). Valida a coleta no final e sai com erro se
  estiver incompleta. Uso: `python3 -u coleta_completa.py`
- `classificar.py` — classifica TODAS as propostas pela ementa, com uma
  regra única e documentada (no cabeçalho do arquivo e no site), e monta
  a busca por bairro/rua e os pedidos repetidos. Saídas:
  `dados/classificacao_2025_2026.json`, `dados/pedidos_repetidos.json`,
  `dados/busca_bairros.json`
- `gerar_site_data.py` — junta tudo em `dados/site_data.json`, o arquivo
  que o site lê. Inclui `dados/remuneracao.json` (subsídio, folha e
  totais de custo).
- `dados/remuneracao.json` — remuneração dos vereadores, levantada à
  mão em 05/12/2026: subsídio fixado pela Lei 4.691/2024 (vereador
  R$ 5.966,67; presidente R$ 7.374,52), folha de novembro de 2026 por
  vereador (bruto e líquido, do Portal da Transparência da Câmara),
  total bruto acumulado de jan/2025 a nov/2026 (R$ 1.541.948,06),
  despesa total da Câmara em 2025 (R$ 3.067.535,34) e de jan a ago/2026
  (R$ 1.991.793,32 empenhados), duodécimo (R$ 283.333,00/mês; 2025
  total R$ 3.400.000,00, com devolução de R$ 332.464,66), despesa com
  pessoal da Câmara (RGF set/2025–ago/2026: R$ 2.743.247,67), diárias
  (a Câmara não trabalha com diárias) e cota parlamentar (não há).
  Atenção: a Lei 4.691/2024 prevê 20% de desconto por falta sem
  justificativa, mas a remuneração paga informada pela Controladoria em
  2025 (R$ 804.494,64) é igual ao subsídio cheio — por isso o site
  mostra o valor cheio e registra as faltas. O robô diário NÃO atualiza
  este arquivo: o Portal da Transparência só mostra a folha mês a mês,
  sem exportação automática — para atualizar, baixar o CSV de
  Servidores do mês novo em
  http://186.227.40.108:8079/transparencia/ e refazer os totais.
- `dados/` — dados coletados em JSON: vereadores, proposições por
  vereador, indicações, moções e requerimentos por ano (com contagem por
  autor), projetos de lei e de decreto legislativo tramitados e em
  tramitação, e frequência por sessão/ano.
- `.github/workflows/atualizar.yml` — robô diário (04:00 em Brasília):
  coleta, classifica, gera o site e publica — só se a coleta vier completa.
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

- **Composição confirmada:** Regina Alves da Silva Caetano é suplente e
  assumiu a cadeira de Severino Julio da Silva em 2026 (ele foi titular
  em 2025 e só aparece na frequência de 23/02/2026; Regina tem 17/17
  presenças nas demais sessões de 2026). Nomes de urna e votos são da
  eleição de 2024 (TSE).
- **Nenhum projeto de lei em 2026:** o site não registra nenhum PL em
  2026 — nem tramitado (0), nem em tramitação (a lista de anos vai de
  2014 a 2025, sem 2026). Só há 1 Projeto de Decreto Legislativo
  tramitado em 2026.
- O site distingue "Falta Justificada" de "Ausente". Falta justificada
  não é falta simples: as duas são mostradas separadas.
- 2 indicações de 2026 não têm autor registrado — não são atribuídas a
  ninguém.
- No perfil de cada vereador, partido e votos aparecem como
  "Não disponível" no site. Partido vem da lista de vereadores; votos
  são da eleição de 2024 (TSE).
- Algumas ementas chegam do site com caracteres trocados (o site mistura
  UTF-8 e windows-1252). O robô corrige o que dá para corrigir; o que não
  dá para recuperar fica como está, e 9 propostas ficaram em "outros"
  porque a ementa veio vazia ou cortada.

## Números da coleta (verificados, 05/12/2026)

- Indicações: 2025 = 143, 2026 = 119
- Requerimentos: 2025 = 189, 2026 = 103
- Moções: 0 nos dois anos
- Projetos de lei tramitados: 2025 = 16, 2026 = 0
- Projetos de decreto tramitados: 2025 = 11, 2026 = 1
- Projetos de lei em tramitação: 29 (todos de 2014–2025, nenhum de 2026)
- Frequência: 2025 = 19 sessões, 2026 = 18 sessões
- Vereadores (19ª Legislatura): 11 em exercício + 1 titular de 2025
  (Severino, substituído pela suplente Regina em 2026)

Os totais completos por vereador e por tipo estão em
`coleta_completa_resumo.json`.
