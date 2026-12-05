#!/usr/bin/env python3
"""Classificação das propostas da Câmara de Pirapozinho (2025-2026).

Passo 3 do manual "Como criar o Radar da sua cidade": classificar TODAS
as propostas em grupos que qualquer pessoa entenda, com a MESMA REGRA
para todos os vereadores, e a regra explicada no site.

REGRA DE CLASSIFICAÇÃO (aplicada nesta ordem; a primeira que bater vence):
  1. homenagem — aplausos, pesar, congratulações, homenagem, título de
     cidadão, medalha, denominação de rua/via/logradouro/próprio público,
     dia/mês/semana comemorativo(a), outorga, comenda.
  2. lei — é um Projeto de Lei ou Projeto de Decreto Legislativo (e não é
     homenagem pelo item 1).
  3. sem ementa — a ementa veio vazia ou com "-" no site: outros.
  4. cobrança — o texto pede informação, esclarecimento, justificativa,
     cópia de documento, relatório ou prestação de contas.
  5. Por natureza do instrumento: Indicação é um pedido de melhoria ao
     Executivo (melhoria), e Requerimento é um pedido formal/pergunta
     (cobrança) — salvo se o texto pedir um serviço ou obra (então é
     melhoria) ou for puramente processual (audiência pública, comissão,
     convocação, sessão solene: outros).
  6. outros — não se encaixa nos grupos acima.

Também extrai locais (rua, avenida, bairro, jardim, vila, parque,
conjunto habitacional, distrito, residencial) para a busca por bairro
(Passo 4) e agrupa pedidos repetidos: mesmo local + mesmo tipo de
pedido, com contagem e datas.

Uso: python3 classificar.py
Saídas em dados/: classificacao_2025_2026.json, pedidos_repetidos.json,
busca_bairros.json, site_data.json
"""
import json
import os
import re
import unicodedata
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.abspath(__file__))
DADOS = os.path.join(BASE, "dados")

REGRA = (
    "1) homenagem: aplausos, pesar, congratulações, título de cidadão, medalha, "
    "denominação de rua/via/próprio público ou data comemorativa. "
    "2) lei: é um Projeto de Lei ou Projeto de Decreto Legislativo. "
    "3) cobrança: pede informação, esclarecimento, justificativa, cópia, relatório "
    "ou prestação de contas. "
    "4) melhoria: pede serviço ou obra (reforma, manutenção, pavimentação, "
    "recapeamento, iluminação, limpeza, construção, instalação, sinalização etc.). "
    "5) outros: não se encaixa nos grupos acima. A primeira regra que bate vence."
)

# ------------------------------------------------------------------ texto
def _decode_mixed(b):
    """Decodifica bytes que misturam UTF-8 e windows-1252: tenta ler cada
    sequência UTF-8 válida; bytes soltos (º, –, etc.) viram o caractere
    cp1252 correspondente. Idempotente em texto já correto."""
    out, i = [], 0
    while i < len(b):
        byte = b[i]
        if byte < 0x80:
            out.append(chr(byte))
            i += 1
        elif 0xC2 <= byte <= 0xF4:
            n = 2 if byte < 0xE0 else 3 if byte < 0xF0 else 4
            try:
                out.append(b[i:i + n].decode("utf-8"))
                i += n
            except UnicodeDecodeError:
                out.append(bytes([byte]).decode("cp1252"))
                i += 1
        else:
            out.append(bytes([byte]).decode("cp1252"))
            i += 1
    return "".join(out)


def fix(s):
    """Desfaz o mojibake do site (UTF-8 lido como windows-1252, às vezes 2x).
    O � (U+FFFD) é um byte perdido da sequência UTF-8 original: quando vem
    depois de Ã, o caractere era quase sempre Á. Os casos com byte perdido
    viram marcadores ASCII antes da decodificação."""
    s = s or ""
    s = (s.replace("Ã  Mesa", "<AGRAVE> Mesa").replace("Ã Mesa", "<AGRAVE> Mesa")
          .replace("Ã mesa", "<AGRAVE> mesa").replace("Ã\ufffd", "<AACUTE>"))
    for _ in range(2):
        t = _decode_mixed(s.encode("cp1252", errors="ignore"))
        if t == s:
            break
        s = t
    s = (s.replace("\ufffd", "").replace("<AACUTE>", "Á")
          .replace("<AGRAVE>", "À").replace("reg• entais", "regimentais"))
    # restos de aspas quebradas (o 3º byte se perdeu) e "Ã " solto (era "à")
    s = re.sub(r"â€", '"', s)
    s = re.sub(r"Ã (?=[A-Za-zÀ-ú])", "à ", s)
    return re.sub(r"\s+", " ", s).strip()


def norm(s):
    """Normaliza para comparação: minúsculas, sem acento."""
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c)).strip()


# ----------------------------------------------------------- classificação
HOMENAGEM = ["aplausos", "pesar", "congratul", "homenage", "titulo de cidada",
             "medalha", "denominacao", "denomina", "dia mundial", "dia municipal",
             "mes de conscientizacao", "semana de", "data comemorativa",
             "outorga", "comenda", "voto de aplausos", "voto de pesar"]
COBRANCA = ["informe", "informacoes", "esclarecimento", "justificar",
            "justificativa", "copia de", "relatorio", "prestacao de contas",
            "que seja informado", "solicitando informacoes", "prestar contas",
            "encaminhar informacoes", "forneca informacoes", "apresente informacoes"]
MELHORIA = ["reforma", "manutencao", "pavimentacao", "recapeamento",
            "tapa-buraco", "tapa buraco", "iluminacao", "limpeza", "rocagem",
            "construcao", "instalacao", "implantacao", "sinalizacao",
            "redutor de velocidade", "lombada", "calcamento", "drenagem",
            "poda", "pintura", "patrolamento", "cascalhamento", "ponte",
            "praca", "academia", "creche", "escola", "posto de saude",
            "cameras de monitoramento", "camera de monitoramento",
            "reparo", "conserto", "asfalto", "buraco", "bueiro", "sarjeta",
            "meio-fio", "guia", "calcada", "quadra", "parque infantil",
            "coleta de lixo", "lixeira", "poste", "semafaro", "faixa de pedestre",
            "abrigo de onibus", "ponto de onibus", "estudos visando",
            "viabilizar", "providencias necessarias", "adotadas as providencias"]


PROCESSUAL = ["audiencia publica", "criacao de comissao", "criar comissao",
              "convocacao", "sessao solene", "sessao especial",
              "requer a criacao", "instituicao de comissao"]


def classificar(item):
    texto = norm(item.get("ementa", "") + " " + item.get("titulo", ""))
    tipo = item.get("tipo", "")
    if any(k in texto for k in HOMENAGEM):
        return "homenagem"
    if tipo in ("projeto_lei", "projeto_decreto") or "projeto de lei" in texto \
            or "projeto de decreto" in texto:
        return "lei"
    if tipo == "mocao":
        return "homenagem"
    ementa = (item.get("ementa", "") or "").strip()
    if ementa in ("", "-"):
        return "outros"
    if any(k in texto for k in PROCESSUAL):
        return "outros"
    if any(k in texto for k in COBRANCA):
        return "cobranca"
    if any(k in texto for k in MELHORIA):
        return "melhoria"
    if tipo == "indicacao":
        # Indicação é, por natureza, um pedido de melhoria ao Executivo.
        return "melhoria"
    if tipo == "requerimento":
        # Requerimento é, por natureza, um pedido formal / pergunta.
        return "cobranca"
    return "outros"


# ------------------------------------------------------------------ locais
LOCAL_RE = re.compile(
    r"\b(Rua|Av\.?|Avenida|Travessa|Alameda|Rodovia|Estrada|Bairro|Jardim|"
    r"Vila|Parque|Conjunto Habitacional|Conjunto|Distrito de|Residencial|"
    r"Loteamento|Nucleo|Praca)\s+([A-ZÀ-Ú][A-Za-zÀ-ú0-9 .'\-]{2,50})",
    re.IGNORECASE)
ACAO_RE = ["reforma", "manutencao", "pavimentacao", "recapeamento",
           "tapa-buraco", "iluminacao", "limpeza", "rocagem", "construcao",
           "instalacao", "sinalizacao", "redutor de velocidade", "poda",
           "drenagem", "pintura", "patrolamento", "asfalto", "buraco"]


def extrair_locais(ementa):
    locais = []
    for m in LOCAL_RE.finditer(ementa or ""):
        nome = (m.group(1) + " " + m.group(2)).strip()
        nome = re.split(r",| localizad|\.|;| visando| com o objetivo| no ",
                        nome)[0].strip()
        if len(nome) > 4 and not re.search(r"\d{2}/\d{2}", nome):
            locais.append(nome)
    # dedup preservando ordem
    out = []
    for l in locais:
        if norm(l) not in [norm(x) for x in out]:
            out.append(l)
    return out


def acao_de(texto_norm):
    for a in ACAO_RE:
        if a in texto_norm:
            return a
    return ""


# -------------------------------------------------------------------- dados
def carregar(nome):
    p = os.path.join(DADOS, nome)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def main():
    fontes = [
        ("indicacoes", "indicacao", "2025"), ("indicacoes", "indicacao", "2026"),
        ("requerimentos", "requerimento", "2025"),
        ("requerimentos", "requerimento", "2026"),
        ("mocoes", "mocao", "2025"), ("mocoes", "mocao", "2026"),
        ("projetos_lei_tramitados", "projeto_lei", "2025"),
        ("projetos_lei_tramitados", "projeto_lei", "2026"),
        ("projetos_decreto_tramitados", "projeto_decreto", "2025"),
        ("projetos_decreto_tramitados", "projeto_decreto", "2026"),
        ("projetos_em_tramitacao_pl", "projeto_lei", None),
        ("projetos_em_tramitacao_pdl", "projeto_decreto", None),
    ]
    itens = []
    vistos = set()
    for base, tipo, ano in fontes:
        for r in carregar(f"{base}.json") if ano is None else carregar(f"{base}_{ano}.json"):
            chave = (r.get("titulo", ""), r.get("data", ""), r.get("autor", ""))
            if chave in vistos:
                continue
            vistos.add(chave)
            ementa = fix(r.get("ementa", ""))
            item = {
                "titulo": fix(r.get("titulo", "")),
                "data": r.get("data", ""),
                "ano": (r.get("data", "")[-4:] if r.get("data") else (ano or "")),
                "situacao": fix(r.get("situacao", "")),
                "autor": fix(r.get("autor", "")),
                "ementa": ementa,
                "tipo": tipo,
                "categoria": "",
                "locais": [],
            }
            item["categoria"] = classificar(item)
            item["locais"] = extrair_locais(ementa)
            itens.append(item)
    itens.sort(key=lambda x: (x["data"][-4:] + x["data"][3:5] + x["data"][:2]
                              if len(x["data"]) == 10 else "00000000",
                              x["titulo"]))
    print(f"itens classificados: {len(itens)}")
    print("por categoria:", dict(Counter(i["categoria"] for i in itens)))
    print("por tipo:", dict(Counter(i["tipo"] for i in itens)))
    print("por ano:", dict(Counter(i["ano"] for i in itens)))
    print("com local identificado:", sum(1 for i in itens if i["locais"]))

    # amostra para conferência manual (Passo 5)
    print("\nAMOSTRA (15 itens):")
    for i in itens[::max(1, len(itens) // 15)][:15]:
        print(f"  [{i['categoria']}] {i['titulo']} ({i['data']}, {i['autor']}) :: "
              f"{i['ementa'][:110]}")

    with open(os.path.join(DADOS, "classificacao_2025_2026.json"), "w",
              encoding="utf-8") as f:
        json.dump({"regra": REGRA, "total": len(itens), "itens": itens},
                  f, ensure_ascii=False, indent=2)

    # ------------------------------------------------- pedidos repetidos
    # Agrupa por LOCAL (mesma rua/bairro), qualquer categoria: é o que o
    # Passo 4 do manual pede — "quando o mesmo tipo de pedido volta várias
    # vezes para a mesma rua". O detalhamento por categoria fica dentro.
    grupos = defaultdict(list)
    for i in itens:
        for loc in i["locais"]:
            grupos[norm(loc)].append((loc, i))
    repetidos = []
    for loc_key, pares in grupos.items():
        lista = [i for _, i in pares]
        if len(lista) >= 2:
            datas = sorted(set(x["data"] for x in lista if x["data"]))
            display = Counter(loc for loc, _ in pares).most_common(1)[0][0]
            repetidos.append({
                "local": display,
                "quantidade": len(lista), "datas": datas,
                "por_categoria": dict(Counter(x["categoria"] for x in lista)),
                "autores": sorted(set(x["autor"] for x in lista)),
                "itens": [{"titulo": x["titulo"], "data": x["data"],
                           "autor": x["autor"], "categoria": x["categoria"],
                           "ementa": x["ementa"][:300]} for x in lista],
            })
    repetidos.sort(key=lambda g: -g["quantidade"])
    print(f"\ngrupos repetidos (>=2): {len(repetidos)}")
    for g in repetidos[:15]:
        print(f"  {g['quantidade']}x {g['local']} {g['por_categoria']} {g['datas']}")
    with open(os.path.join(DADOS, "pedidos_repetidos.json"), "w",
              encoding="utf-8") as f:
        json.dump(repetidos, f, ensure_ascii=False, indent=2)

    # ------------------------------------------------------ busca bairros
    indice = defaultdict(list)
    for i in itens:
        for loc in i["locais"]:
            indice[loc].append({"titulo": i["titulo"], "data": i["data"],
                                "autor": i["autor"], "categoria": i["categoria"],
                                "tipo": i["tipo"]})
    busca = [{"local": loc, "quantidade": len(v), "itens": v}
             for loc, v in sorted(indice.items(), key=lambda kv: -len(kv[1]))]
    with open(os.path.join(DADOS, "busca_bairros.json"), "w",
              encoding="utf-8") as f:
        json.dump(busca, f, ensure_ascii=False, indent=2)
    print(f"locais distintos no indice: {len(busca)}")


if __name__ == "__main__":
    main()
