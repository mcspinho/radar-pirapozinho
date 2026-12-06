#!/usr/bin/env python3
"""Gera dados/site_data.json — o único arquivo de dados que o site lê.

Junta: vereadores (site da Câmara + TSE 2024), frequência 2025-2026,
totais por vereador por ano, classificação das propostas, pedidos
repetidos e índice por bairro/rua.

Uso: python3 gerar_site_data.py
"""
import json
import os
from collections import Counter

BASE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(BASE, "dados")
CAMARA = "https://www.camarapirapozinho.sp.gov.br"

PAG_VEREADORES = "T1RjPU9EZz1PVFU9T0dFPU9EWT1PR0k9T1RZPU9XST1PR1U9T1dVPQ=="
PAG_VEREADOR = "T1RjPU9EZz1PVFU9T0dFPU9EWT1PR0k9T1RZPU9XST0="
PAG_DOCUMENTOS = "T0RVPU9UST1PRFk9T1dFPU9UST1PR009T1RVPU9XUT1PVGc9T1dVPQ=="
PAG_FREQUENCIA = ("T0RjPU9UVT1PRGc9T1RZPU9XRT1PR009T1RVPU9HTT1PVEk9T0dNPU9HRT1ZVE09"
                  "T1RJPVlURT1PVFE9T1RJPU9UVT1ZVEk9WVRVPU9XRT1ZVGc9")
PAG_TRAMITADOS = ("T1RVPU9HTT1PVE09T1RRPU9UZz1PVGM9T1RrPU9UZz1PVE09T1RBPU9XWT1PV009"
                  "WVRBPVlUTT1ZVEU9T1RJPU9XVT1PV009WVRjPU9UWT1PVGs9WVRZPVlXRT0=")

# Nome de urna, partido e votos na eleição de 2024 (TSE, via Dadobruto).
# Conferido: Mara Enfermeira = Dulcemara Lúcio; Juninho Escola = Antonio
# Aparecido Escola junior; Pr. Fabio Bombeiro = Fábio Del Monte Sobrinho;
# O Palhaço Solidario = Cristiano Oikawa (autodenomina-se "palhaço solidário").
TSE_2024 = {
    "Marlon Campos De Souza": {"urna": "Dr. Marlon Campos", "partido": "MDB",
                               "votos": 844},
    "Odilo Antônio Da Silva": {"urna": "Odilo", "partido": "PSD", "votos": 693},
    "Claudinei Dinello": {"urna": "Claudinei Dinello", "partido": "UNIÃO",
                          "votos": 686},
    "Antonio Aparecido Escola junior": {"urna": "Juninho Escola",
                                        "partido": "SOLIDARIEDADE", "votos": 600},
    "Erika Carolina Dias": {"urna": "Erika do de", "partido": "PP", "votos": 494},
    "Dulcemara Lúcio": {"urna": "Mara Enfermeira", "partido": "PSD", "votos": 439},
    "Lucas Fernando Vitale": {"urna": "Professor Lucas Vitale", "partido": "PSD",
                              "votos": 421},
    "Severino Julio da Silva": {"urna": "Severino", "partido": "REPUBLICANOS",
                                "votos": 397},
    "Cristiano Oikawa Gregório dos Santos": {"urna": "O Palhaço Solidario",
                                            "partido": "REPUBLICANOS",
                                            "votos": 372},
    "Fábio Del Monte Sobrinho": {"urna": "Pr. Fabio Bombeiro",
                                 "partido": "SOLIDARIEDADE", "votos": 272},
    "Tatiana Rosa Bernardo": {"urna": "Tatiana Fisioterapeuta", "partido": "PL",
                              "votos": 226},
}


def carregar(nome, padrao=None):
    p = os.path.join(DADOS, nome)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else padrao


def main():
    vereadores = carregar("vereadores.json", [])
    props_2025 = carregar("proposicoes_por_vereador_2025.json", {})
    props_2026 = carregar("proposicoes_por_vereador_2026.json", {})
    freq_2025 = carregar("frequencia_2025_resumo.json", {})
    freq_2026 = carregar("frequencia_2026_resumo.json", {})
    freq_2026_sessoes = carregar("frequencia_2026.json", [])
    classificacao = carregar("classificacao_2025_2026.json", {})
    repetidos = carregar("pedidos_repetidos.json", [])
    busca = carregar("busca_bairros.json", [])
    remuneracao = carregar("remuneracao.json", {})

    def totais(props, nome):
        p = props.get(nome, {})
        return {"indicacoes": len(p.get("indicacao", [])),
                "requerimentos": len(p.get("requerimento", [])),
                "leis": len(p.get("leis", []))}

    def freq(resumo, nome):
        # A chave da Regina no resumo traz "(suplente do Severino Julio da Silva)"
        r = resumo.get(nome, {})
        if not r:
            for k, v in resumo.items():
                if k.startswith(nome):
                    r = v
                    break
        return {"presente": r.get("Presente", 0),
                "falta_justificada": r.get("Falta Justificada", 0),
                "ausente": r.get("Ausente", 0),
                "sessoes": r.get("sessoes", 0)}

    lista = []
    for v in vereadores:
        nome = v["nome"]
        tse = TSE_2024.get(nome, {})
        lista.append({
            "idver": v["idver"], "nome": nome,
            "nome_urna": tse.get("urna", ""), "partido": v.get("partido", ""),
            "votos_2024": tse.get("votos"),
            "suplente": nome == "Regina Alves da Silva Caetano",
            "perfil": f"{CAMARA}/?pag={PAG_VEREADOR}&view=&idver={v['idver']}&idleg=25",
            "totais_2025": totais(props_2025, nome),
            "totais_2026": totais(props_2026, nome),
            "frequencia_2025": freq(freq_2025, nome),
            "frequencia_2026": freq(freq_2026, nome),
        })
    # Severino: titular eleito em 2024, presente em 2025 e em 1 sessão de 2026.
    sev = {"idver": "", "nome": "Severino Julio da Silva",
           "nome_urna": "Severino", "partido": "REPUBLICANOS", "votos_2024": 397,
           "suplente": False, "titular_2025": True,
           "perfil": "",
           "totais_2025": totais(props_2025, "Severino Julio da Silva"),
           "totais_2026": totais(props_2026, "Severino Julio da Silva"),
           "frequencia_2025": freq(freq_2025, "Severino Julio da Silva"),
           "frequencia_2026": freq(freq_2026, "Severino Julio da Silva")}
    lista.append(sev)

    itens = classificacao.get("itens", [])
    por_ano_cat = {}
    for ano in ("2025", "2026"):
        por_ano_cat[ano] = dict(Counter(i["categoria"] for i in itens
                                       if i["ano"] == ano))
    projetos = {
        "lei_tramitados_2025": len(carregar("projetos_lei_tramitados_2025.json", [])),
        "lei_tramitados_2026": len(carregar("projetos_lei_tramitados_2026.json", [])),
        "decreto_tramitados_2025": len(carregar("projetos_decreto_tramitados_2025.json", [])),
        "decreto_tramitados_2026": len(carregar("projetos_decreto_tramitados_2026.json", [])),
        "lei_em_tramitacao": len(carregar("projetos_em_tramitacao_pl.json", [])),
        "decreto_em_tramitacao": len(carregar("projetos_em_tramitacao_pdl.json", [])),
    }

    data = {
        "gerado_em": "2026-12-05",
        "fonte": "Site oficial da Câmara Municipal de Pirapozinho-SP",
        "fonte_url": CAMARA,
        "legislatura": "19ª Legislatura (2025–2028)",
        "vereadores": lista,
        "sessoes_2025": len(carregar("frequencia_2025.json", [])),
        "sessoes_2026": len(freq_2026_sessoes),
        "listas_gerais": {
            "indicacoes_2025": len(carregar("indicacoes_2025.json", [])),
            "indicacoes_2026": len(carregar("indicacoes_2026.json", [])),
            "requerimentos_2025": len(carregar("requerimentos_2025.json", [])),
            "requerimentos_2026": len(carregar("requerimentos_2026.json", [])),
            "mocoes_2025": len(carregar("mocoes_2025.json", [])),
            "mocoes_2026": len(carregar("mocoes_2026.json", [])),
        },
        "projetos": projetos,
        "categorias_por_ano": por_ano_cat,
        "regra_classificacao": classificacao.get("regra", ""),
        "itens": itens,
        "pedidos_repetidos": repetidos,
        "busca_bairros": busca,
        "remuneracao": remuneracao,
        "fontes": {
            "vereadores": f"{CAMARA}/?pag={PAG_VEREADORES}",
            "indicacoes": f"{CAMARA}/?pag={PAG_DOCUMENTOS}&&tp=1",
            "mocoes": f"{CAMARA}/?pag={PAG_DOCUMENTOS}&&tp=2",
            "requerimentos": f"{CAMARA}/?pag={PAG_DOCUMENTOS}&&tp=3",
            "frequencia_2026": f"{CAMARA}/?pag={PAG_FREQUENCIA}&ano=2026&pg=1",
            "projetos_tramitados": f"{CAMARA}/?pag={PAG_TRAMITADOS}",
            "subsidio_lei": remuneracao.get("lei_url", ""),
            "subsidio_tabela": remuneracao.get("subsidio_pdf_2026", ""),
            "mesa_diretora": remuneracao.get("mesa_diretora_url", ""),
            "portal_transparencia": remuneracao.get("folha_fonte_url", ""),
            "rgf_pessoal": (remuneracao.get("rgf_pessoal") or {}).get("fonte_url", ""),
            "diarias_2026": (remuneracao.get("diarias") or {}).get("fonte_2026", ""),
            "cota_2026": (remuneracao.get("cota_atividade_parlamentar") or {}).get("fonte_2026", ""),
            "controle_interno_2025": ((remuneracao.get("despesa_total_camara") or {}).get("fonte_2025_url", "")),
            "controle_interno_2026": ((remuneracao.get("despesa_total_camara") or {}).get("fonte_2026_url", "")),
        },
        "avisos": [
            "A Câmara não publica o voto nominal de cada vereador no site: o relatório de votação por projeto veio vazio nos testes e a página 'Votações Nominais' só tem 1 arquivo em 2026. Por isso este Radar não mostra 'como votou'.",
            "Composição atual: Regina Alves da Silva Caetano é suplente e assumiu a cadeira de Severino Julio da Silva em 2026 — ele foi titular em 2025 e só aparece na sessão de 23/02/2026. Os nomes de urna são os da eleição de 2024 (TSE).",
            "Em 2026 o site da Câmara não registra nenhum projeto de lei — nem tramitado, nem em tramitação (a lista de anos 'em tramitação' vai de 2014 a 2025, sem 2026). Só há 1 Projeto de Decreto Legislativo tramitado em 2026.",
            "Pedido repetido não prova que a Prefeitura ignorou o pedido.",
            "Falta justificada não é falta: o site distingue 'Falta Justificada' de 'Ausente'.",
            "9 propostas ficaram em 'outros' porque a ementa publicada no site veio vazia ou cortada, sem texto suficiente para classificar.",
            "O subsídio mensal é fixado em lei: vereador R$ 5.966,67 e presidente da Câmara R$ 7.374,52 (Lei 4.691/2024, em vigor desde 01/01/2025). O valor líquido de novembro de 2026 é o que caiu na conta de cada um, depois de INSS, imposto de renda e descontos pessoais — por isso é diferente de um vereador para outro. O total acumulado é bruto, calculado a partir da lei e dos meses em exercício. A lei prevê desconto de 20% por falta sem justificativa, mas a remuneração paga informada pela Controladoria em 2025 (R$ 804.494,64) é igual ao subsídio cheio de 12 meses — o site mostra o valor cheio e registra as faltas.",
            "A Câmara não trabalha com diárias e não tem cota de atividade parlamentar/verba indenizatória, segundo os documentos oficiais de 2025 e 2026.",
            "Severino Julio da Silva foi titular em 2025; Regina Alves da Silva Caetano foi admitida em 09/01/2026, conforme o Portal da Transparência. O painel de frequência registra 1 presença de Severino na sessão de 23/02/2026, sem explicação no site.",
        ],
    }
    with open(os.path.join(DADOS, "site_data.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print("vereadores:", len(lista))
    print("itens:", len(itens))
    print("repetidos:", len(repetidos), "| locais:", len(busca))
    print("projetos:", projetos)
    print("OK -> dados/site_data.json")


if __name__ == "__main__":
    main()
