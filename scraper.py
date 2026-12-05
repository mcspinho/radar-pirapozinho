#!/usr/bin/env python3
"""
Scraper do site da Câmara Municipal de Pirapozinho-SP
(https://www.camarapirapozinho.sp.gov.br/) para o projeto Radar da cidade.

Site da Webline Sistemas, PHP, sem API/JSON/RSS. Tudo é HTML (charset
windows-1252) com URLs ?pag=<slug ofuscado> + parâmetros GET.

O que o scraper faz (somente leitura pública, sem login):
  - lista os 11 vereadores da legislatura vigente (idver, partido)
  - proposições por vereador, via os botões do perfil:
      ?pag=<vereador>&idver=<id>&idleg=&tpBusca=indicacao|requerimento|leis
  - listas gerais de documentos (Indicações tp=1, Moções tp=2,
    Requerimentos tp=3) por ano, com contagem por autor
  - frequência dos vereadores por sessão/ano (Presente / Falta Justificada /
    Ausente), via os painéis da página frequencia_vereadores_ano

Uso:
  python3 scraper.py --ano 2026 --out dados
  python3 scraper.py --ano 2026 --somente-odilo --out dados

Respeito ao servidor: 2 s entre requisições, até 6 tentativas com backoff
(o servidor cai e volta com frequência) e User-Agent identificado.
"""
import argparse
import base64
import csv
import html as H
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://www.camarapirapozinho.sp.gov.br"
UA = {"User-Agent": "Mozilla/5.0 (RadarPirapozinho; pesquisa publica; scraper educacional)"}
SLEEP = 2.0


# ---------------------------------------------------------------- pag (slug)
def decode_pag(pag):
    """Decodifica ?pag= para o slug original (ex.: 'vereadores')."""
    once = base64.b64decode(pag + "=" * (-len(pag) % 4)).decode()
    out = []
    for i, tok in enumerate(t for t in once.split("=") if t):
        hx = base64.b64decode(tok + "=" * (-len(tok) % 4)).decode()
        shift = 33 + 2 * ((i + 1) // 2)
        out.append(chr(int(hx, 16) - shift))
    return "".join(out)


def encode_pag(slug):
    """Codifica um slug para ?pag= (mesmo esquema do site)."""
    toks = []
    for i, ch in enumerate(slug):
        shift = 33 + 2 * ((i + 1) // 2)
        toks.append(base64.b64encode(f"{ord(ch) + shift:02x}".encode()).decode())
    return base64.b64encode("=".join(toks).encode()).decode()


PAG = {
    "vereadores": "T1RjPU9EZz1PVFU9T0dFPU9EWT1PR0k9T1RZPU9XST1PR1U9T1dVPQ==",
    "vereador": "T1RjPU9EZz1PVFU9T0dFPU9EWT1PR0k9T1RZPU9XST0=",
    "documentos": "T0RVPU9UST1PRFk9T1dFPU9UST1PR009T1RVPU9XUT1PVGc9T1dVPQ==",
    "frequencia": "T0RjPU9UVT1PRGc9T1RZPU9XRT1PR009T1RVPU9HTT1PVEk9T0dNPU9HRT1ZVE09T1RJPVlURT1PVFE9T1RJPU9UVT1ZVEk9WVRVPU9XRT1ZVGc9T1RZPU9UZz1ZVGM9WVRnPQ==",
    "tipos_tramitados": "T1RVPU9HTT1PVE09T1RRPU9UZz1PVGM9T1RrPU9UZz1PVE09T1RBPU9XWT1PV009WVRBPVlUTT1ZVEU9T1RJPU9XVT1PV009WVRjPU9UWT1PVGs9WVRZPVlXRT0=",
    "projetos_tramitacao": "T1RFPU9UVT1PVEk9T0dZPU9HRT1PV0k9T1RZPU9XTT1PV1E9T1dRPU9HTT1PV0U9T1RZPVlUTT1PVEE9T1RRPU9UST1ZVEk9",
    # página "Projetos em Tramitação" (seletor de ano): slug curto testado
    # em 2026-12-05 — retorna os anos disponíveis e os projetos de cada ano
    "em_tramitacao": "T1RFPU9UVT1PVEk9T0dZPU9HRT1PV0k9T1RZPQ==",
}


# ------------------------------------------------------------------- fetch
def fetch(url, tries=6):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                raw = r.read()
            # o site declara windows-1252, mas boa parte do conteúdo vem
            # em UTF-8; se a decodificação UTF-8 falhar, usa cp1252 e
            # desfaz o mojibake ("AntÃ´nio" -> "Antônio")
            try:
                return raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("cp1252", errors="replace")
                try:
                    fixed = text.encode("cp1252").decode("utf-8")
                    if fixed.count("Ã") < text.count("Ã"):
                        return fixed
                except (UnicodeDecodeError, UnicodeEncodeError):
                    pass
                return text
        except Exception as e:  # servidor instável: cai e volta
            print(f"  tentativa {attempt + 1}/{tries} falhou ({url[:90]}...): {e!r}",
                  file=sys.stderr)
            time.sleep(4 + attempt * 3)
    raise RuntimeError(f"falhou após {tries} tentativas: {url}")


def get(path, params=None):
    url = BASE + path
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    time.sleep(SLEEP)
    return fetch(url)


def _fix_mojibake_run(m):
    s = m.group(0)
    try:
        return s.encode("cp1252").decode("utf-8")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return s


def clean(s):
    s = H.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or ""))).strip()
    # desfaz mojibake trecho a trecho ("AntÃ´nio" -> "Antônio"): o site
    # mistura trechos em UTF-8 com trechos em windows-1252
    return re.sub(r"[\x80-\xff]+", _fix_mojibake_run, s)


# ----------------------------------------------------------------- parsers
def parse_vereadores(html):
    out = []
    for m in re.finditer(
        r'idver=(\d+)&idleg=(\d+)[^>]*>([^<]{3,80})', html
    ):
        nome, partido = [p.strip() for p in
                         (clean(m.group(3)).split(" - ") + [""])[:2]]
        if not any(v["idver"] == m.group(1) for v in out):
            out.append({"idver": m.group(1), "idleg": m.group(2),
                        "nome": nome, "partido": partido})
    return out


def strip_noise(html):
    """Remove comentários, scripts e estilos (o comentário da Webline
    contém a palavra 'Ausente' e quebraria a leitura de presença)."""
    html = re.sub(r"<!--.*?-->", " ", html, flags=re.S)
    html = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    html = re.sub(r"<style.*?</style>", " ", html, flags=re.S)
    return html


ROW_RE = None  # substituído por parse_documentos abaixo


def parse_documentos(html):
    """Linhas de Indicação/Moção/Requerimento: título, data, situação, autor.

    Cada linha é um <tr> com <h4>Título Nº X</h4>, 'Data Inicial:',
    'Situação' (pode ser '-' quando não informada) e 'Autor:'.
    """
    html = H.unescape(strip_noise(html))
    rows = []
    for block in re.split(r"<tr[^>]*>", html)[1:]:
        m = re.search(r"<h4>\s*([^<]+?)\s*</h4>", block)
        if not m or "N" not in m.group(1) or "º" not in m.group(1):
            continue
        text = clean(block)
        data = re.search(r"Data Inicial:\s*(\d{2}/\d{2}/\d{4})", text)
        sit = re.search(r"Situação\s+(.*?)\s+Autor:", text)
        aut = re.search(r"Autor:\s+(.*?)(?:\s+Arquivo:|\s+Ementa:|\s*$)", text)
        eme = re.search(r"Ementa:\s+(.*?)(?:\s+Clique aqui|\s*$)", text)
        rows.append({
            "titulo": clean(m.group(1)),
            "data": data.group(1) if data else "",
            "situacao": sit.group(1).strip() if sit else "",
            "autor": aut.group(1).strip() if aut else "",
            # a ementa existe nas listas gerais (texto completo do pedido);
            # nas listas por vereador (tpBusca) ela vem como "-"
            "ementa": eme.group(1).strip() if eme else "",
        })
    return rows


def paginas(html):
    pgs = [int(x) for x in re.findall(r"data-pg='(\d+)'", html)]
    return max(pgs) if pgs else 1


def proposicoes_vereador(idver, tipo):
    """tipo: indicacao | requerimento | leis. Percorre todas as páginas."""
    rows, pg = [], 1
    while True:
        html = get(f"/?pag={PAG['vereador']}",
                   {"idver": idver, "idleg": "", "view": "",
                    "tpBusca": tipo,
                    "palavraChave": "", "dataInicial": "", "dataFinal": "",
                    "id_protocolo_dinamico": "", "pg": pg})
        rows += parse_documentos(html)
        if pg >= paginas(html):
            break
        pg += 1
    return rows


def documentos(tp, ano):
    """Lista geral: tp 1=Indicações, 2=Moções, 3=Requerimentos."""
    rows, pg = [], 1
    while True:
        html = get(f"/?pag={PAG['documentos']}",
                   {"ano": ano, "tp": tp, "codAutor": "", "numFom": "",
                    "ementaForm": "", "subtipo": "", "pg": pg})
        rows += parse_documentos(html)
        if pg >= paginas(html):
            break
        pg += 1
    return rows


def projetos_em_tramitacao(tp):
    """Projetos em tramitação (todos os anos): tp 1=Projeto de Lei,
    4=Projeto de Decreto Legislativo. A página é um seletor de ano."""
    html = get(f"/?pag={PAG['em_tramitacao']}",
               {"view": "getTPT", "emtramitacao": "em_tramitacao", "tp": tp})
    anos = sorted(set(re.findall(r"ano=(\d{4})", html)), reverse=True)
    rows = []
    for ano in anos:
        pg = 1
        while True:
            h2 = get(f"/?pag={PAG['em_tramitacao']}",
                     {"view": "getTPT", "emtramitacao": "em_tramitacao",
                      "tp": tp, "codAutor": "", "ano": ano, "notid": "",
                      "notIn": "", "tc": "", "tcNot": "", "sit": "", "pg": pg})
            rows += parse_documentos(h2)
            if pg >= paginas(h2):
                break
            pg += 1
    return rows


def frequencia(ano):
    """Retorna [{sessao, data, presentes: {vereador: status}}]."""
    sessoes, pg = [], 1
    while True:
        html = strip_noise(get(f"/?pag={PAG['frequencia']}", {"ano": ano, "pg": pg}))
        # cada painel começa no texto 'PAUTA DA ... SESSÃO ... - DD/MM/AAAA'
        heads = list(re.finditer(r"PAUTA DA\s+([^<]{5,140}?)\s*-\s*(\d{2}/\d{2}/\d{4})", html))
        for i, head in enumerate(heads):
            bloco = html[head.start(): heads[i + 1].start() if i + 1 < len(heads) else len(html)]
            pres = {}
            for nm in re.finditer(
                r'>([^<>]{3,200})</a>\s*</td>\s*<td[^>]*>\s*'
                r'<span[^>]*class="presenca[^"]*"[^>]*>\s*'
                r'(Presente|Falta Justificada|Ausente)',
                bloco, re.S):
                pres[clean(nm.group(1))] = nm.group(2)
            sessoes.append({"sessao": clean("PAUTA DA " + head.group(1)),
                            "data": head.group(2), "presentes": pres})
        if pg >= paginas(html):
            break
        pg += 1
    return sessoes


# -------------------------------------------------------------------- main
def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def save_csv(path, rows, fields):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano", default="2026")
    ap.add_argument("--out", default="dados")
    ap.add_argument("--somente-odilo", action="store_true")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    ano = args.ano

    print("1) vereadores...")
    html = get(f"/?pag={PAG['vereadores']}")
    vereadores = parse_vereadores(html)
    print(f"   {len(vereadores)} vereadores")
    save_json(f"{args.out}/vereadores.json", vereadores)

    print("2) proposições por vereador (tpBusca)...")
    alvos = [v for v in vereadores
             if v["nome"].lower().startswith("odilo")] if args.somente_odilo \
        else vereadores
    props = {}
    for v in alvos:
        for tipo in ("indicacao", "requerimento", "leis"):
            rows = proposicoes_vereador(v["idver"], tipo)
            props.setdefault(v["nome"], {})[tipo] = rows
            print(f"   {v['nome']} / {tipo}: {len(rows)}")
    save_json(f"{args.out}/proposicoes_por_vereador_{ano}.json", props)

    print(f"3) Indicações {ano} (lista geral, contagem por autor)...")
    ind = documentos(1, ano)
    print(f"   {len(ind)} indicações em {ano}")
    save_json(f"{args.out}/indicacoes_{ano}.json", ind)
    cont = {}
    for r in ind:
        cont[r["autor"]] = cont.get(r["autor"], 0) + 1
    save_json(f"{args.out}/indicacoes_{ano}_por_autor.json", cont)
    print("   por autor:", cont)

    print(f"4) Frequência {ano}...")
    sess = frequencia(ano)
    print(f"   {len(sess)} sessões")
    save_json(f"{args.out}/frequencia_{ano}.json", sess)
    resumo = {}
    for s in sess:
        for nome, st in s["presentes"].items():
            resumo.setdefault(nome, {"Presente": 0, "Falta Justificada": 0,
                                     "Ausente": 0, "Falta": 0, "sessoes": 0})
            resumo[nome][st] = resumo[nome].get(st, 0) + 1
            resumo[nome]["sessoes"] += 1
    save_json(f"{args.out}/frequencia_{ano}_resumo.json", resumo)
    for nome, r in sorted(resumo.items()):
        print(f"   {nome}: {r['Presente']} presentes / {r['sessoes']} sessões "
              f"({r.get('Falta Justificada', 0)} faltas justificadas)")

    print("OK. Arquivos em", args.out)


if __name__ == "__main__":
    main()
