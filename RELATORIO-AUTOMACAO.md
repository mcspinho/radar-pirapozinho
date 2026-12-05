# Radar da cidade — Pirapozinho-SP: o que dá para automatizar

Investigação técnica do site da Câmara Municipal de Pirapozinho
(`https://www.camarapirapozinho.sp.gov.br/`), feita em 05/12/2026, só com
leitura pública, sem login, sem senha e sem sobrecarregar o servidor
(2 s entre requisições, até 6 tentativas — o servidor cai e volta com
frequência). Pasta de trabalho: `~/workspace/radar-pirapozinho/`.

## Resumo executivo

**Dá para automatizar — e já foi provado com um scraper funcionando.**
O site não tem SAPL, API, JSON, RSS nem exportação em CSV/Excel, mas
toda a matéria-prima do Radar está no HTML e é raspável: vereadores,
proposições por vereador, listas gerais com autor e ementa, e frequência
por sessão. O scraper `scraper.py` já levantou os números reais de 2026.

**O que NÃO dá:** "como votou" por vereador. O relatório de votação por
projeto existe, mas veio vazio nos 2 projetos testados, e a página
"Votações Nominais" só tem 1 arquivo em 2026. Não há voto nominal
sistemático no site.

## 1. O que É automatizável (com prova)

### 1.1 Vereadores — `dados/vereadores.json` (11 vereadores, idleg=25, 19ª Legislatura)

| idver | Vereador | Partido |
|---|---|---|
| 61 | Antonio Aparecido Escola junior | Solidariedade |
| 3 | Claudinei Dinello | União Brasil |
| 62 | Cristiano Oikawa Gregório dos Santos | Republicanos |
| 5 | Dulcemara Lúcio | PSD |
| 7 | Erika Carolina Dias | PP |
| 63 | Fábio Del Monte Sobrinho | Solidariedade |
| 1 | Lucas Fernando Vitale | PSD |
| 10 | Marlon Campos De Souza | MDB |
| 11 | Odilo Antônio Da Silva | PSD |
| 66 | Regina Alves da Silva Caetano | Republicanos |
| 65 | Tatiana Rosa Bernardo | PL |

Fonte: página `vereadores`. Atenção: no perfil de cada vereador, partido e
votos aparecem como "Não disponível" — o partido acima vem da lista, e
os votos precisam ser cruzados com o TSE (ver §4).

### 1.2 Proposições por vereador — via `tpBusca` (o achado principal)

O botão "Proposições" do perfil é só um parágrafo sem link (foi isso que
o teste no navegador concluiu), **mas logo abaixo dele há botões-imagem
que SÃO links** e listam as proposições daquele vereador:

```
?pag=<vereador>&idver=<id>&idleg=&tpBusca=indicacao
?pag=<vereador>&idver=<id>&idleg=&tpBusca=requerimento
?pag=<vereador>&idver=<id>&idleg=&tpBusca=leis            (+ &idtipolei=2 ou 4)
```

Prova — Odilo Antônio Da Silva (idver=11), `dados/proposicoes_por_vereador_2026.json`:

| Tipo | Total | Período |
|---|---|---|
| Indicações | **21** | 2017–2025 (2 em 2025, 0 em 2026) |
| Requerimentos | **16** | 2017–2025 (3 em 2025, 0 em 2026) |
| Leis (leis ordinárias + decretos legislativos) | **6** | Lei Ordinária 4763, 4300, 4280; Decretos Legislativos 005/2024, 002/2024, 2/2021 |

Ex.: Indicação 124-2025 e 123-2025 (04/08/2025, APROVADO); Requerimento
078-2025, 073-2025, 051-2025. Nas listas por vereador a ementa vem como
"-" (vazia) — a ementa completa está nas listas gerais (§1.3).

### 1.3 Listas gerais com autor e ementa — Indicações 2026: 119

`documentos` com `tp=1` (Indicações), `tp=2` (Moções), `tp=3`
(Requerimentos), `ano=2026`, paginação `pg=1..12`. Não há filtro por autor
na tela (só Número e Ementa) e o parâmetro `codAutor` não funciona com o
`idver` — mas cada linha traz o campo **Autor**, então o scraper conta por
autor lendo as páginas. **A ementa vem com o texto completo do pedido**
(ex.: Indicação 137-2026: reforma e manutenção na Academia do Idoso, no
Conjunto Habitacional Adélia Jorge de Oliveira) — é ela que permite a
classificação do Passo 3 do manual (pedido de melhoria × cobrança ×
homenagem × lei) e a busca por bairro/rua do Passo 4.

`dados/indicacoes_2026.json` (119 linhas) e `dados/indicacoes_2026_por_autor.json`:

| Autor | Indicações 2026 |
|---|---|
| Fábio Del Monte Sobrinho | 22 |
| Cristiano Oikawa Gregório dos Santos | 21 |
| Tatiana Rosa Bernardo | 16 |
| Regina Alves da Silva Caetano | 16 |
| Antonio Aparecido Escola junior | 13 |
| Dulcemara Lúcio | 10 |
| Erika Carolina Dias | 8 |
| Marlon Campos De Souza | 7 |
| Claudinei Dinello | 3 |
| Claudinei Dinello + Cristiano Oikawa (coautoria) | 1 |
| Sem autor registrado ("-") | 2 |
| Odilo Antônio Da Silva | 0 |
| Lucas Fernando Vitale | 0 |
| **Total** | **119** |

### 1.4 Frequência 2026 — 18 sessões ordinárias, `dados/frequencia_2026.json`

Página `frequencia_vereadores_ano`, painéis por sessão com a lista de
vereadores e `Presente` / `Falta Justificada` / `Ausente`. Os dados estão
no HTML — inclusive as sessões 10ª (22/06) e 15ª (02/10), que não abriram
no teste do navegador. **Isso corrige a contagem manual anterior, que
dava 16 presenças verificadas para o Odilo: na verdade são 18/18.**

| Vereador | Presente | Falta justificada | Ausente | Sessões |
|---|---|---|---|---|
| Antonio Aparecido Escola junior | 18 | 0 | 0 | 18 |
| Claudinei Dinello | 18 | 0 | 0 | 18 |
| Cristiano Oikawa Gregório dos Santos | 18 | 0 | 0 | 18 |
| Dulcemara Lúcio | 18 | 0 | 0 | 18 |
| Fábio Del Monte Sobrinho | 18 | 0 | 0 | 18 |
| Lucas Fernando Vitale | 18 | 0 | 0 | 18 |
| Odilo Antônio Da Silva | 18 | 0 | 0 | 18 |
| Tatiana Rosa Bernardo | 17 | 1 (02/10) | 0 | 18 |
| Erika Carolina Dias | 15 | 2 (23/02, 15/05) | 1 (06/04) | 18 |
| Marlon Campos De Souza | 13 | 5 (02/02, 02/03, 24/08, 02/10, 19/11) | 0 | 18 |
| Regina Alves da Silva Caetano (suplente) | 17 | 0 | 0 | 17 |
| Severino Julio da Silva | 1 | 0 | 0 | 1 (23/02) |

Sessões 2026: 02/02, 23/02, 02/03, 23/03, 06/04, 17/04, 30/04, 15/05,
01/06, 22/06, 03/08, 24/08, 04/09, 18/09, 02/10, 16/10, 29/10, 19/11.

### 1.5 PDFs de cada matéria — download direto confirmado

Cada linha tem um formulário POST para `indexAjax.php?pag=<arquivo>` com
`nome_arquivo`, `nome_tabela` (ex.: `pdf_indicacao`) e `id`. O POST devolve
um redirecionamento em JavaScript para um arquivo temporário
(`./temp/<timestamp>arquivo_124-2025.pdf`), que baixa como PDF real.
Prova: `indicacao_124-2025.pdf`, 784 KB, `%PDF-1.7`, da Indicação
124-2025 do Odilo.

### 1.6 O mapa do site — o parâmetro `?pag=` foi decodificado

O `?pag=` não é um ID opaco: é o **slug da página ofuscado** em duas
camadas de base64, com cada caractere somado a `33 + 2·teto(i/2)`.
O scraper tem `decode_pag()` e `encode_pag()` — dá para construir a URL
de qualquer página conhecida. Slugs mapeados a partir da home (311 links):

`vereadores`, `vereador`, `documentos`, `projetostramitacao`,
`tiposprojetostramitados`, `projetot` (detalhe de projeto, com
`idprojeto=`), `frequencia_vereadores_ano`, `atasTipoSessao`,
`pautasAno`, `verifica` (páginas genéricas por `idmenu=`), `leis`,
`novo/LeisNew`, `buscaAvancadaLeis`, `moduloDocumentos`, `financeiro`
(`view=LIST-FIN`, `idtipo=`), `dadosAbertos`, `legislaturas`,
`mesa_diretora`, `comissoes`, `lei_organica`, `regimento_interno`,
`contratos_anos`, `licitacoes_separa`, `editais`, `portariasano`,
`expediente`, `AudienciaPublicaAnos`, `acesso_informacao`,
`buscasIntegradas` (busca do site), `arquivo` (download de PDF),
`imprimirRelatorioVotacao`, `salvaDadosCookies`, `politicaCoockies`.

Outros fatos técnicos: site da Webline Sistemas, PHP, sem API/JSON/RSS;
o único AJAX da home é o banner de cookies; `robots.txt` existe
(`Disallow: /wad`, sitemap apontando por engano para outra câmara);
não há `sitemap.xml`; charset declarado windows-1252 mas o conteúdo
mistura UTF-8 e windows-1252 (o scraper desfaz o mojibake campo a campo).

## 2. O que NÃO É automatizável (e por quê)

| Item | Motivo (provado) |
|---|---|
| **Como votou, por vereador** | O relatório de votação por projeto (`imprimirRelatorioVotacao`, via `indexAjax.php`, `idprojeto=` + `tipo=5`) existe, mas veio **vazio** nos 2 projetos testados (PL 4763-2025 do Odilo e PL 4765-2025 do Fábio: "Nomes das sessões: , ,"). A página "Votações Nominais" (transparência, `idtipo=32`) tem **só 1 arquivo em 2026** (PDF do Projeto de Decreto Legislativo 01/19/26). Não há voto nominal sistemático no site. |
| Exportar lista em CSV/Excel/PDF | Não existe botão de exportação em nenhuma lista. Só PDF por matéria (§1.5). |
| Filtrar lista geral por autor | Não há campo Autor no formulário; `codAutor=11` (idver) retorna "Nenhum registro". A contagem por autor só existe lendo o campo Autor página a página — que é o que o scraper faz. |
| Partido e votos no perfil do vereador | O site mostra "Não disponível". Cruzar com o TSE (§4). |
| Ementa nas listas por vereador | Vem como "-" no `tpBusca`. A ementa completa só está nas listas gerais. |
| FTP | Não testável: a ferramenta de FTP está desligada para este assistente ("File transfer (FTP) is turned off"). De todo modo, não há nenhuma indicação de FTP público no site (robots.txt, links ou documentação) — FTP seria acesso ao servidor, não via de dados públicos. Não foi tentado login, brute force nem nada com credencial. |
| SAPL | Não existe: nenhuma URL, link ou menção a SAPL no site da Câmara de Pirapozinho. |

## 3. O scraper — `scraper.py`

Biblioteca padrão do Python 3, sem dependências. Lê só páginas públicas,
com `User-Agent` identificado, 2 s entre requisições e até 6 tentativas
com espera crescente (o servidor devolve `RemoteDisconnected` com
frequência; nas execuções de prova, quase todas as páginas precisaram de
1–2 retentativas e nenhuma falhou no final).

```bash
cd ~/workspace/radar-pirapozinho
python3 -u scraper.py --ano 2026 --out dados            # todos os vereadores
python3 -u scraper.py --ano 2026 --somente-odilo --out dados   # prova com 1 vereador
```

Saídas em `dados/`: `vereadores.json`, `proposicoes_por_vereador_<ano>.json`,
`indicacoes_<ano>.json`, `indicacoes_<ano>_por_autor.json`,
`frequencia_<ano>.json`, `frequencia_<ano>_resumo.json`.
Arquivos HTML brutos baixados na prova estão na pasta (ex.:
`vereadores.html`, `odilo_indicacoes*.html`, `frequencia_2026_pg*.html`,
`indicacoes_2026_pg1.html`, `votacoes_nominais_2026.html`,
`pl4763_detalhe_real.html`, `relatorio_votacao_pl4763.html`,
`indicacao_124-2025.pdf`).

Limites conhecidos do scraper atual: ele ainda não coleta Moções e
Requerimentos 2026 na lista geral (só Indicações 2026), nem Projetos
Tramitados/Em Tramitação por ano, nem Atas/Pautas/Calendário. As funções
`documentos(tp, ano)` e `proposicoes_vereador()` já servem para isso — é
só chamar com os outros `tp` e anos. A ementa já é extraída
(`parse_documentos`, campo `ementa`).

## 4. Fontes oficiais complementares (automatizáveis)

- **TSE — Portal de Dados Abertos** (`dadosabertos.tse.jus.br`): Resultados
  2024 em CSV (votação nominal por município) e API CKAN. Serve para
  partido e votos de cada vereador eleito — o dado que o site da Câmara
  não tem.
- **TCE-SP — Portal da Transparência Municipal**
  (`transparencia.tce.sp.gov.br/municipio/pirapozinho/2026/despesas`):
  empenhos da Câmara e da Prefeitura em tabelas HTML, com exportação de
  até 10.000 registros por vez. Serve para o custo da Câmara.
- **Diário Oficial** (`dosp.com.br`, `exibe_do.php?i=<id>`): edições em
  PDF com texto (leis publicadas). Não tem API; enumerar edições dá
  trabalho e só complementa as leis.
- **Prefeitura** (`pirapozinho.sp.gov.br`): só notícias e serviços — não
  tem dado legislativo, não serve para o Radar.
- **Página "Dados Abertos" da Câmara**: só texto institucional ("acesse
  pelos menus"), **nenhum arquivo CSV/JSON** — apesar do nome, não é
  fonte de dados.

## 5. Divergências que o Radar precisa tratar antes de publicar

1. **A lista de vereadores do site não bate com a lista de eleitos 2024
   do TSE** (a que circula em sites de dados): no site estão Antonio
   Aparecido, Cristiano Oikawa, Dulcemara Lúcio, Fábio Del Monte e
   Regina (suplente); na lista do TSE estavam Juninho Escola, Mara
   Enfermeira, Severino, Pr. Fabio Bombeiro e O Palhaço Solidario.
   Explicação provável: suplências e trocas ao longo do mandato —
   Severino só aparece na frequência de 23/02/2026 e Regina assume as
   demais sessões (17/17). **Confirmar a composição atual antes de
   publicar qualquer ficha.**
2. **Regina não estava na 1ª sessão (02/02)** e Severino estava só na
   2ª (23/02) — a frequência registra 11 nomes nessa sessão.
3. **2 indicações de 2026 sem autor** registrado ("-") — não atribuir a
   ninguém.
4. **Erika tem 1 "Ausente" (06/04)** e Marlon 5 faltas justificadas —
   o site distingue "Falta Justificada" de "Ausente"; o Radar deve
   mostrar as duas coisas separadas, sem tratar falta justificada como
   falta simples (regra do manual: dado ausente não é falta).

## 6. Próximos passos para o Radar (na ordem do manual)

1. **Rodar o scraper completo**: todos os 11 vereadores ×
   (indicações + requerimentos + leis), listas gerais 2025–2026
   (Indicações, Moções, Requerimentos) e Projetos Tramitados por ano.
   Estimativa: ~150 requisições a 2 s + retentativas ≈ 10–15 min.
2. **Passo 3 do manual**: classificar as propostas pela ementa
   (melhoria no bairro × cobrança × homenagem × lei × outros), com a
   mesma regra para todos e a regra explicada no site.
3. **Passo 4**: busca por bairro/rua nas ementas + contagem de pedidos
   repetidos para a mesma rua (com o aviso de que pedido repetido não
   prova que a Prefeitura ignorou).
4. **Passo 5**: conferir os números — comparar a presença do scraper
   com a frequência do site (ela já é a fonte) e abrir a ficha oficial
   de 2–3 vereadores para validar.
5. **Passo 6**: subir no GitHub (repositório público + GitHub Pages) e
   criar o robô em **GitHub Actions rodando o scraper todo dia de
   madrugada**, republicando só se a coleta vier completa; se vier
   incompleta ou estranha, manter a última versão boa. O scraper já
   está pronto para isso — basta o workflow chamar
   `python3 -u scraper.py --ano <ano> --out dados` e gerar o site a
   partir dos JSONs.
6. **"Como votou"**: sem fonte no site, deixar explícito no Radar que
   a Câmara não publica voto nominal por vereador — ou pedir os dados
   à Câmara (e-SIC/Ouvidoria) antes de prometer essa aba.
