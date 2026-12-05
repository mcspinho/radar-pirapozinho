#!/usr/bin/env python3
"""Coleta COMPLETA do Radar Pirapozinho (2025-2026).

Reusa as funções de scraper.py (fetch com retentativas, parsers).
Acelerado com autorização do usuário (sábado, sem expediente na Câmara):
intervalo de 0,7 s entre requisições e até 3 requisições em paralelo,
mantendo as 6 tentativas com backoff do scraper.py.

O que coleta:
  - vereadores (19ª Legislatura)
  - proposições por vereador (indicação, requerimento, leis) — lista
    completa, sem filtro de ano; depois derivamos os arquivos por ano
    a partir da data de cada item
  - listas gerais por ano: Indicações (tp=1), Moções (tp=2),
    Requerimentos (tp=3) — 2025 e 2026
  - Projetos Tramitados por ano: Projeto de Lei (tp=1) e Projeto de
    Decreto Legislativo (tp=4) — 2025 e 2026
  - Projetos em Tramitação (todos os anos): PL e PDL
  - Frequência por ano — 2025 e 2026

No final, valida a coleta contra os mínimos conhecidos (2026-12-05) e
sai com código 1 se estiver incompleta — o robô do GitHub Actions só
publica se a coleta vier completa.

Uso: python3 -u coleta_completa.py
Saída: dados/*.json + coleta_completa_resumo.json
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scraper as s

s.SLEEP = 0.7
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")
ANOS = ["2025", "2026"]
MAX_WORKERS = 3


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def por_autor(rows):
    cont = {}
    for r in rows:
        cont[r.get("autor", "")] = cont.get(r.get("autor", ""), 0) + 1
    return cont


def ano_de(data):
    # data no formato DD/MM/AAAA
    return data[-4:] if data and len(data) == 10 else ""


def projetos_tramitados(tp, ano):
    """Lista de Projetos Tramitados: tp 1=Projeto de Lei, 4=Decreto Leg."""
    rows, pg = [], 1
    while True:
        html = s.get(f"/?pag={s.PAG['tipos_tramitados']}",
                     {"view": "getTPT", "tp": tp, "codAutor": "",
                      "ano": ano, "notid": "", "notIn": "", "tc": "",
                      "tcNot": "", "sit": "", "pg": pg})
        rows += s.parse_documentos(html)
        if pg >= s.paginas(html):
            break
        pg += 1
    return rows


def resumo_frequencia(sess):
    resumo = {}
    for ss in sess:
        for nome, st in ss["presentes"].items():
            r = resumo.setdefault(nome, {"Presente": 0, "Falta Justificada": 0,
                                         "Ausente": 0, "Falta": 0, "sessoes": 0})
            r[st] = r.get(st, 0) + 1
            r["sessoes"] += 1
    return resumo


def main():
    os.makedirs(OUT, exist_ok=True)
    resumo = {"erros": []}

    print("1) vereadores...", flush=True)
    vereadores = s.parse_vereadores(s.get(f"/?pag={s.PAG['vereadores']}"))
    print(f"   {len(vereadores)} vereadores", flush=True)
    save_json(f"{OUT}/vereadores.json", vereadores)
    resumo["vereadores"] = len(vereadores)

    # 2) proposições por vereador — 33 unidades independentes, em paralelo
    print("2) proposições por vereador (11 x 3 tipos)...", flush=True)
    tarefas = [(v, t) for v in vereadores
               for t in ("indicacao", "requerimento", "leis")]
    props = {v["nome"]: {} for v in vereadores}

    def uma_prop(args):
        v, tipo = args
        rows = s.proposicoes_vereador(v["idver"], tipo)
        return v["nome"], tipo, rows

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = {ex.submit(uma_prop, a): a for a in tarefas}
        for fut in as_completed(futs):
            try:
                nome, tipo, rows = fut.result()
                props[nome][tipo] = rows
                print(f"   {nome} / {tipo}: {len(rows)}", flush=True)
            except Exception as e:
                resumo["erros"].append(f"proposicoes {futs[fut]}: {e!r}")
                print(f"   ERRO {futs[fut]}: {e!r}", flush=True)
    save_json(f"{OUT}/proposicoes_por_vereador.json", props)
    # arquivos por ano, derivados da data de cada item
    for ano in ANOS:
        filtrado = {}
        for nome, tipos in props.items():
            filtrado[nome] = {
                t: [r for r in rows if ano_de(r.get("data", "")) == ano]
                for t, rows in tipos.items()}
        save_json(f"{OUT}/proposicoes_por_vereador_{ano}.json", filtrado)
    resumo["proposicoes_por_vereador"] = {
        nome: {t: len(r) for t, r in tipos.items()}
        for nome, tipos in props.items()}

    # 3) listas gerais 2025-2026 (tp 1, 2, 3) — em paralelo
    print("3) listas gerais 2025-2026...", flush=True)
    nomes_tp = {1: "indicacoes", 2: "mocoes", 3: "requerimentos"}

    def uma_lista(args):
        tp, ano = args
        return tp, ano, s.documentos(tp, ano)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = {ex.submit(uma_lista, (tp, ano)): (tp, ano)
                for tp in (1, 2, 3) for ano in ANOS}
        for fut in as_completed(futs):
            tp, ano = futs[fut]
            try:
                rows = fut.result()[2]
                base = nomes_tp[tp]
                save_json(f"{OUT}/{base}_{ano}.json", rows)
                save_json(f"{OUT}/{base}_{ano}_por_autor.json", por_autor(rows))
                print(f"   {base} {ano}: {len(rows)}", flush=True)
                resumo.setdefault("listas_gerais", {})[f"{base}_{ano}"] = len(rows)
                resumo.setdefault("listas_gerais_por_autor", {})[f"{base}_{ano}"] = por_autor(rows)
            except Exception as e:
                resumo["erros"].append(f"lista tp={tp} ano={ano}: {e!r}")
                print(f"   ERRO lista tp={tp} ano={ano}: {e!r}", flush=True)

    # 4) Projetos Tramitados 2025-2026 (tp 1=PL, 4=PDL) — em paralelo
    print("4) projetos tramitados 2025-2026...", flush=True)
    nomes_pt = {1: "projetos_lei_tramitados", 4: "projetos_decreto_tramitados"}

    def um_proj(args):
        tp, ano = args
        return tp, ano, projetos_tramitados(tp, ano)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = {ex.submit(um_proj, (tp, ano)): (tp, ano)
                for tp in (1, 4) for ano in ANOS}
        for fut in as_completed(futs):
            tp, ano = futs[fut]
            try:
                rows = fut.result()[2]
                base = nomes_pt[tp]
                save_json(f"{OUT}/{base}_{ano}.json", rows)
                save_json(f"{OUT}/{base}_{ano}_por_autor.json", por_autor(rows))
                print(f"   {base} {ano}: {len(rows)}", flush=True)
                resumo.setdefault("projetos_tramitados", {})[f"{base}_{ano}"] = len(rows)
            except Exception as e:
                resumo["erros"].append(f"projetos tp={tp} ano={ano}: {e!r}")
                print(f"   ERRO projetos tp={tp} ano={ano}: {e!r}", flush=True)

    # 5) Frequência 2025-2026 — em paralelo
    print("5) frequência 2025-2026...", flush=True)

    def uma_freq(ano):
        return ano, s.frequencia(ano)

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futs = {ex.submit(uma_freq, ano): ano for ano in ANOS}
        for fut in as_completed(futs):
            ano = futs[fut]
            try:
                sess = fut.result()[1]
                save_json(f"{OUT}/frequencia_{ano}.json", sess)
                save_json(f"{OUT}/frequencia_{ano}_resumo.json",
                          resumo_frequencia(sess))
                print(f"   frequência {ano}: {len(sess)} sessões", flush=True)
                resumo.setdefault("frequencia", {})[ano] = {
                    "sessoes": len(sess),
                    "resumo": resumo_frequencia(sess)}
            except Exception as e:
                resumo["erros"].append(f"frequencia {ano}: {e!r}")
                print(f"   ERRO frequência {ano}: {e!r}", flush=True)

    # 6) Projetos em Tramitação (todos os anos) — PL e PDL
    print("6) projetos em tramitação...", flush=True)
    for tp, base in ((1, "projetos_em_tramitacao_pl"),
                     (4, "projetos_em_tramitacao_pdl")):
        try:
            rows = s.projetos_em_tramitacao(tp)
            save_json(f"{OUT}/{base}.json", rows)
            print(f"   {base}: {len(rows)}", flush=True)
            resumo.setdefault("projetos_em_tramitacao", {})[base] = len(rows)
        except Exception as e:
            resumo["erros"].append(f"em tramitacao tp={tp}: {e!r}")
            print(f"   ERRO em tramitacao tp={tp}: {e!r}", flush=True)

    save_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "coleta_completa_resumo.json"), resumo)
    print("OK. Erros:", len(resumo["erros"]), flush=True)
    for e in resumo["erros"]:
        print("  -", e, flush=True)

    # Validação: só publica se a coleta estiver completa.
    minimos = {
        "vereadores": 11,
        "listas_gerais/indicacoes_2025": 143,
        "listas_gerais/indicacoes_2026": 100,
        "listas_gerais/requerimentos_2025": 189,
        "listas_gerais/requerimentos_2026": 90,
        "projetos_tramitados/projetos_lei_tramitados_2025": 16,
        "projetos_tramitados/projetos_decreto_tramitados_2025": 11,
        "projetos_em_tramitacao/projetos_em_tramitacao_pl": 20,
        "frequencia/2025/sessoes": 19,
        "frequencia/2026/sessoes": 18,
    }

    def valor(chave):
        partes = chave.split("/")
        v = resumo
        for p in partes:
            v = v.get(p, {}) if isinstance(v, dict) else {}
        return v if isinstance(v, int) else 0

    falhas = [f"{k}: {valor(k)} < {m}" for k, m in minimos.items()
              if valor(k) < m]
    if resumo["erros"]:
        falhas.append(f"{len(resumo['erros'])} erro(s) na coleta")
    if falhas:
        print("COLETA INCOMPLETA — não publicar:", flush=True)
        for f in falhas:
            print("  -", f, flush=True)
        sys.exit(1)
    print("Coleta completa e validada.", flush=True)


if __name__ == "__main__":
    main()
