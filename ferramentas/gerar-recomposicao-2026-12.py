#!/usr/bin/env python3
"""Recomposição corporal (dez/2026 a mar/2027): dias A, B e C.

Gera, a partir de uma base só de refeições:
  - dias A/B/C (A = base; B e C aumentam o carbo do item que já existe);
  - dezembro: os dias A/B/C entram ao lado da semana-tipo antiga (1–20/12
    seguem como estavam) e cada data de 21 a 31/12 aponta para um tipo;
  - janeiro: só A/B/C, com opções de rancho no almoço, e cada data aponta
    para um tipo;
  - alimentos novos (ricota, batata inglesa, wrap, skyr, melão);
  - troca de fruta: todo item de fruta traz as equivalentes em kcal.

Uso: python3 ferramentas/gerar-recomposicao-2026-12.py
Metas (macrociclo, aprovado 14/12/2026): A 2.700 · B 3.050 · C 3.450 kcal,
proteína ~210 g, carbo A ~330 · B ~410 · C ~505 g.
"""

import copy
import datetime as dt
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"

# ---------- alimentos ----------
NOVOS = {
    "ricota": {
        "nome": "Ricota",
        "kcal": 140,
        "p": 12.6,
        "c": 3.8,
        "g": 8.1,
        "fonte": "TACO",
    },
    "batata_inglesa": {
        "nome": "Batata inglesa cozida",
        "kcal": 52,
        "p": 1.2,
        "c": 11.9,
        "g": 0.0,
        "fonte": "TACO",
    },
    "wrap_integral": {
        "nome": "Wrap integral",
        "kcal": 283,
        "p": 8.5,
        "c": 50,
        "g": 5.5,
        "fonte": "Rótulo médio de wrap/rap integral — conferir a marca",
    },
    "skyr": {
        "nome": "Skyr natural",
        "kcal": 60,
        "p": 10,
        "c": 4,
        "g": 0.2,
        "fonte": "Rótulo médio de skyr natural — conferir a marca",
    },
    "melao": {
        "nome": "Melão",
        "kcal": 32,
        "p": 0.7,
        "c": 7.5,
        "g": 0.0,
        "fonte": "TACO (P e C); kcal por Atwater, a TACO dá 29",
    },
    "iogurte_caseiro_sem_coar": {
        "nome": "Iogurte caseiro sem coar",
        "kcal": 82,
        "p": 4.4,
        "c": 6.1,
        "g": 4.4,
        "fonte": "Lote de 24/12/2026: 1 L de leite Ninho integral + 3 colheres cheias de leite em pó integral (~40 g, estimado) + 170 g de iogurte natural integral Nestlé = 1.100 g sem coar",
    },
    "iogurte_caseiro_desn": {
        "nome": "Iogurte caseiro coado, leite desnatado",
        "kcal": 54,
        "p": 8.5,
        "c": 4.5,
        "g": 0.2,
        "fonte": "Estimativa (22/12/2026): 1 L de leite + 40 g de leite em pó, desnatados, rendendo 500 g coado. Recalcular com o peso do lote",
    },
    "iogurte_caseiro_int": {
        "nome": "Iogurte caseiro coado, leite integral",
        "kcal": 125,
        "p": 7.5,
        "c": 4.5,
        "g": 8.5,
        "fonte": "Estimativa (22/12/2026): 1 L de leite + 40 g de leite em pó, integrais, rendendo 500 g coado. Recalcular com o peso do lote",
    },
}

alimentos = json.loads((DADOS / "alimentos.json").read_text(encoding="utf-8"))
alimentos.update(NOVOS)
(DADOS / "alimentos.json").write_text(
    json.dumps(alimentos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
)


def macros(itens):
    t = {"kcal": 0.0, "p": 0.0, "c": 0.0, "g": 0.0}
    for k, g in itens:
        a = alimentos[k]
        for x in t:
            t[x] += a[x] * g / 100
    return t


# ---------- frutas e trocas ----------
FRUTAS = ["banana", "mamao", "melao", "abacaxi", "morango", "maca"]


def arred(g, passo=10):
    return int(max(passo, round(g / passo) * passo))


def trocas_de(alimento, g):
    """Frutas equivalentes em kcal à porção do plano (a própria primeiro)."""
    kcal = alimentos[alimento]["kcal"] * g / 100
    out = [{"alimento": alimento, "g": g}]
    for f in FRUTAS:
        if f != alimento:
            out.append({"alimento": f, "g": arred(kcal / alimentos[f]["kcal"] * 100)})
    return out


# ---------- iogurte caseiro (pedido dele, 22/12/2026) ----------
# O coado entra no lugar do grego e do skyr a partir desta data; antes dela o
# cardápio fica como estava, para não mexer no que já foi marcado.
INICIO_CASEIRO = "2026-12-24"
G_CASEIRO = {
    "iogurte_caseiro_sem_coar": 170,
    "iogurte_caseiro_desn": 200,
    "iogurte_caseiro_int": 150,
}
# Ele ainda não coa (24/12): o sem coar é o padrão a partir do dia 25. No dia 24
# fica o coado como padrão, para não perder o que já foi marcado.
INICIO_SEM_COAR = "2026-12-25"
SEM_COAR = "iogurte_caseiro_sem_coar"
COADO = "iogurte_caseiro_desn"


def com_caseiro(onome, itens, padrao):
    for velho in ("Iogurte grego", "Skyr"):
        onome = onome.replace(velho, "Iogurte caseiro")
    return onome, [
        (padrao, G_CASEIRO[padrao])
        if k in ("iogurte_grego", "skyr")
        else (k, g)
        for k, g in itens
    ]


def trocas_iogurte(itens_antes, padrao):
    comprado = [
        {"alimento": k, "g": g} for k, g in itens_antes if k in ("iogurte_grego", "skyr")
    ]
    ordem = [padrao] + [k for k in G_CASEIRO if k != padrao]
    return [{"alimento": k, "g": G_CASEIRO[k]} for k in ordem] + comprado


# ---------- rótulos ----------
def nome_curto(k):
    return alimentos[k]["nome"].split(" (")[0].lower()


def rotulo(k, g):
    if k == "ovo":
        n = round(g / 50)
        return f"{n} ovo" + ("s" if n > 1 else "")
    if k == "banana":
        n = g / 100
        return (
            "1 banana" if n == 1 else (f"{int(n)} bananas" if n == int(n) else "banana")
        )
    if k == "pao_integral":
        return f"{round(g / 25)} fatias de pão integral"
    if k == "pao_frances":
        return "pão francês sem miolo"
    if k == "canela":
        return "canela a gosto"
    if k == "creatina":
        return "creatina"
    if k == "iogurte_caseiro_desn":
        return "iogurte caseiro coado"
    if k == SEM_COAR:
        return "iogurte caseiro sem coar"
    if k == "cafe":
        return "1 xícara de café (sem açúcar)"
    if k == "leite_desnatado":
        return "leite desnatado (ml)"
    if k == "suco_laranja":
        return "suco de laranja (ml)"
    if k == "farinha_funcional_nov":
        return "farinha funcional"
    return nome_curto(k)


# ---------- base (dia A) ----------
# (id, nome, hora, nota, [ (nome da opção, [(alimento, g)], ocasional) ])
BASE = [
    (
        "pre_treino",
        "Pré-treino",
        "antes",
        None,
        [
            (
                "Banana com aveia",
                [("banana", 100), ("aveia", 20), ("mel", 10), ("canela", 1), ("cafe", 50)],
                False,
            ),
            ("Pão integral com mel", [("pao_integral", 50), ("mel", 15), ("cafe", 50)], False),
            ("Tapioca com banana", [("goma_tapioca", 40), ("banana", 100), ("cafe", 50)], False),
            ("Granola com banana", [("granola", 30), ("banana", 100), ("cafe", 50)], False),
        ],
    ),
    (
        "pos_treino",
        "Café da manhã",
        "pós-treino",
        None,
        [
            (
                "Vitamina e pão francês com ovos",
                [
                    ("leite_desnatado", 250),
                    ("morango", 100),
                    ("whey", 25),
                    ("creatina", 5),
                    ("farinha_funcional_nov", 10),
                    ("pao_frances", 60),
                    ("ovo", 100),
                    ("geleia_diet", 20),
                ],
                False,
            ),
            (
                "Crepioca de cottage e vitamina de banana",
                [
                    ("goma_tapioca", 30),
                    ("ovo", 100),
                    ("queijo_cottage", 50),
                    ("leite_desnatado", 250),
                    ("whey", 25),
                    ("creatina", 5),
                    ("banana", 100),
                    ("farinha_funcional_nov", 10),
                ],
                False,
            ),
            (
                "Panqueca de aveia e banana com leite",
                [
                    ("aveia", 40),
                    ("banana", 100),
                    ("ovo", 100),
                    ("whey", 25),
                    ("creatina", 5),
                    ("mel", 10),
                    ("leite_desnatado", 200),
                ],
                False,
            ),
            (
                "Cuscuz com ovos e cottage",
                [
                    ("flocao_milho", 60),
                    ("ovo", 100),
                    ("queijo_cottage", 50),
                    ("leite_desnatado", 250),
                    ("whey", 25),
                    ("creatina", 5),
                ],
                False,
            ),
        ],
    ),
    (
        "lanche_da_manha",
        "Lanche da manhã",
        "10h00",
        None,
        [
            (
                "Iogurte grego com mamão e aveia",
                [
                    ("iogurte_grego", 150),
                    ("mamao", 150),
                    ("aveia", 10),
                    ("farinha_funcional_nov", 10),
                ],
                False,
            ),
            (
                "Wrap de frango com cottage",
                [
                    ("wrap_integral", 40),
                    ("frango_grelhado", 60),
                    ("queijo_cottage", 30),
                ],
                False,
            ),
            (
                "Skyr com banana e aveia",
                [("skyr", 160), ("banana", 100), ("aveia", 15)],
                False,
            ),
            (
                "Barrinha de proteína e maçã",
                [("barra_proteina", 40), ("maca", 130)],
                False,
            ),
        ],
    ),
    (
        "almoco",
        "Almoço",
        "12h30",
        "Salada e legumes à vontade, sem contar.",
        [
            (
                "Frango grelhado, arroz e feijão",
                [
                    ("frango_grelhado", 170),
                    ("arroz_branco", 250),
                    ("feijao", 100),
                    ("azeite", 5),
                ],
                False,
            ),
            (
                "Patinho moído, batata-doce e feijão",
                [
                    ("patinho_moido", 150),
                    ("batata_doce", 300),
                    ("feijao", 80),
                    ("arroz_branco", 60),
                ],
                False,
            ),
            (
                "Tilápia, mandioca e feijão",
                [("tilapia", 200), ("mandioca", 250), ("feijao", 100), ("azeite", 5)],
                False,
            ),
            (
                "Bisteca de porco, arroz e feijão",
                [("bisteca_porco", 130), ("arroz_branco", 250), ("feijao", 100)],
                True,
            ),
            (
                "Macarrão à bolonhesa (fim de semana)",
                [
                    ("macarrao_cozido", 200),
                    ("patinho_moido", 130),
                    ("molho_tomate", 80),
                    ("parmesao_ralado", 10),
                ],
                True,
            ),
        ],
    ),
    (
        "lanche_tarde",
        "Lanche da tarde",
        "17h30",
        None,
        [
            (
                "Frango grelhado e suco de laranja",
                [("frango_grelhado", 100), ("suco_laranja", 250)],
                False,
            ),
            (
                "Sobremesa de whey com banana",
                [
                    ("iogurte_natural", 170),
                    ("whey", 25),
                    ("coco_ralado", 5),
                    ("banana", 100),
                    ("canela", 1),
                ],
                False,
            ),
            (
                "Sanduíche de ovos mexidos com cottage",
                [("pao_integral", 50), ("ovo", 100), ("queijo_cottage", 50)],
                False,
            ),
            (
                "Crepioca de frango",
                [("goma_tapioca", 30), ("ovo", 50), ("frango_grelhado", 80)],
                False,
            ),
        ],
    ),
    (
        "jantar",
        "Jantar",
        "19h30",
        "Salada à vontade, sem contar.",
        [
            (
                "Omelete de frango com batata",
                [
                    ("ovo", 100),
                    ("frango_grelhado", 60),
                    ("queijo_cottage", 30),
                    ("batata_inglesa", 300),
                ],
                False,
            ),
            ("Salmão com batata", [("salmao", 120), ("batata_inglesa", 300)], False),
            (
                "Tapioca de frango e queijo",
                [("goma_tapioca", 55), ("frango_grelhado", 100), ("queijo_minas", 20)],
                False,
            ),
            (
                "Cuscuz com ovos e frango",
                [("flocao_milho", 60), ("ovo", 100), ("frango_grelhado", 60)],
                False,
            ),
        ],
    ),
    (
        "ceia",
        "Ceia",
        "21h00",
        None,
        [
            (
                "Iogurte grego com whey e morango",
                [("iogurte_grego", 120), ("whey", 15), ("morango", 100)],
                False,
            ),
            (
                "Overnight oats com whey",
                [("aveia", 20), ("leite_desnatado", 150), ("whey", 20), ("canela", 1)],
                False,
            ),
            (
                "Mingau de aveia com whey",
                [("leite_desnatado", 200), ("aveia", 20), ("whey", 20), ("canela", 1)],
                False,
            ),
            (
                "Ricota com torrada e geleia",
                [("ricota", 100), ("torrada_integral", 16), ("geleia_diet", 10)],
                False,
            ),
        ],
    ),
]

RANCHO = [
    (
        "Rancho: carne, arroz e feijão",
        [("carne_bovina_magra", 140), ("arroz_branco", 220), ("feijao", 100)],
        False,
    ),
    (
        "Rancho: frango, arroz e feijão",
        [("frango_grelhado", 170), ("arroz_branco", 250), ("feijao", 100)],
        False,
    ),
    (
        "Rancho: peixe, arroz e feijão",
        [("tilapia", 200), ("arroz_branco", 250), ("feijao", 100), ("azeite", 5)],
        False,
    ),
]

# Carbo a mais, em kcal por refeição, e o item que cresce (o 1º que existir na opção).
PRIORIDADE = {
    "pre_treino": ["banana", "pao_integral", "goma_tapioca", "granola"],
    "almoco": ["arroz_branco", "batata_doce", "mandioca", "macarrao_cozido"],
    "lanche_tarde": ["suco_laranja", "banana", "pao_integral", "goma_tapioca"],
    "jantar": ["batata_inglesa", "goma_tapioca", "flocao_milho"],
    "ceia": ["mel", "aveia"],
}
SE_FALTAR = {
    "pre_treino": "mel",
    "lanche_tarde": "suco_laranja",
    "ceia": "mel",
    "almoco": "arroz_branco",
    "jantar": "arroz_branco",
}
EXTRA_B = {"pre_treino": 100, "almoco": 130, "lanche_tarde": 90, "ceia": 30}
EXTRA_C = {
    "pre_treino": 100,
    "almoco": 260,
    "lanche_tarde": 90,
    "jantar": 130,
    "ceia": 30,
}

META = {
    "A": {"kcal": 2700, "p": 210, "c": 330},
    "B": {"kcal": 3050, "p": 210, "c": 410},
    "C": {"kcal": 3450, "p": 210, "c": 505},
}
NOME_TIPO = {"A": "Dia leve", "B": "Dia moderado", "C": "Dia longo"}


def crescer(itens, ref_id, kcal_extra):
    itens = [list(x) for x in itens]
    alvo = next((k for k in PRIORIDADE[ref_id] if any(i[0] == k for i in itens)), None)
    if alvo is None:
        alvo = SE_FALTAR[ref_id]
        itens.append([alvo, 0])
    for i in itens:
        if i[0] == alvo:
            passo = (
                50 if alvo == "banana" else (10 if alimentos[alvo]["kcal"] < 300 else 5)
            )
            i[1] = i[1] + arred(kcal_extra / alimentos[alvo]["kcal"] * 100, passo)
            break
    return [tuple(x) for x in itens]


def montar_refeicoes(extra, com_rancho, caseiro):
    refs = []
    for ref_id, nome, hora, nota, opcoes in BASE:
        ops = list(opcoes) + (RANCHO if (com_rancho and ref_id == "almoco") else [])
        lista = []
        for j, (onome, itens, ocasional) in enumerate(ops):
            itens_antes = itens
            if caseiro:
                onome, itens = com_caseiro(onome, itens, caseiro)
            if ref_id in extra:
                itens = crescer(itens, ref_id, extra[ref_id])
            m = macros(itens)
            its = []
            for k, g in itens:
                it = {"alimento": k, "g": g, "rotulo": rotulo(k, g)}
                if k in FRUTAS:
                    it["trocas"] = trocas_de(k, g)
                if k in G_CASEIRO:
                    it["trocas"] = trocas_iogurte(itens_antes, caseiro)
                its.append(it)
            op = {
                "letra": chr(65 + j),
                "nome": onome,
                "kcal_plano": round(m["kcal"]),
                "p_plano": round(m["p"]),
                "itens": its,
            }
            if ocasional:
                op["ocasional"] = True
            lista.append(op)
        r = {
            "id": ref_id,
            "nome": nome,
            "hora": hora,
            "opcional": False,
            "obrigatorio": False,
            "opcoes": lista,
        }
        if nota:
            r["nota"] = nota
        refs.append(r)
    return refs


def dia_tipo(tipo, com_rancho, caseiro=SEM_COAR):
    extra = {"A": {}, "B": EXTRA_B, "C": EXTRA_C}[tipo]
    d = {
        "tipo": tipo,
        "nomeTipo": NOME_TIPO[tipo],
        "rotulo": NOME_TIPO[tipo],
        "treino": "",
        "sessao": "",
        "meta": dict(META[tipo]),
        "refeicoes": montar_refeicoes(extra, com_rancho, caseiro),
    }
    if tipo == "C":
        d["notaDia"] = (
            "A meta inclui o Energy Kick do treino longo: marque em Combustível de treino."
        )
    return d


def media_dia(dia):
    t = {"kcal": 0, "p": 0, "c": 0}
    for r in dia["refeicoes"]:
        n = len(r["opcoes"])
        for o in r["opcoes"]:
            m = macros([(i["alimento"], i["g"]) for i in o["itens"]])
            for x in t:
                t[x] += m[x] / n
    return {x: round(v) for x, v in t.items()}


# ---------- calendário ----------
SEMANA_PADRAO = {0: "A", 1: "B", 2: "B", 3: "B", 4: "A", 5: "B", 6: "A"}  # seg=0
DIA_PT = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]
M1 = {
    "2026-12-21": ("A", "Pernas A"),
    "2026-12-22": ("B", "Bike 60', Peito A e natação"),
    "2026-12-23": ("B", "Costas A, corrida 30' e natação"),
    "2026-12-24": ("B", "Bike 80' e Ombros e Peito B"),
    "2026-12-25": ("A", "Pernas B (opcional)"),
    "2026-12-26": ("B", "Natação e bike 60' (C se fizer Pernas B)"),
    "2026-12-27": ("A", "Corrida 40'"),
}
LIVRES = {
    "2026-12-24": ("ceia", "Ceia de Natal"),
    "2026-12-25": ("almoco", "Almoço de Natal"),
    "2026-12-31": ("ceia", "Ceia de Ano-Novo"),
    "2027-01-01": ("almoco", "Almoço de Ano-Novo"),
}


def entrada_data(iso, dias):
    d = dt.date.fromisoformat(iso)
    if iso in M1:
        tipo, treino = M1[iso]
    else:
        tipo, treino = (
            SEMANA_PADRAO[d.weekday()],
            "Treino da semana: confirmado no domingo",
        )
    rot = f"{DIA_PT[d.weekday()]} {d.day:02d}/{d.month:02d}"
    if iso < INICIO_CASEIRO:
        dia = dia_tipo(tipo, com_rancho=False, caseiro=None)
        dia.update({"rotulo": rot, "treino": treino})
        return dia
    if iso not in LIVRES:
        return {"base": tipo, "tipo": tipo, "rotulo": rot, "treino": treino}
    # Refeição livre: sai da conta e da meta (registrar como "fora do plano").
    ref_id, nome = LIVRES[iso]
    dia = (
        dia_tipo(tipo, com_rancho=False, caseiro=COADO)
        if iso < INICIO_SEM_COAR
        else copy.deepcopy(dias[tipo])
    )
    dia.update({"tipo": tipo, "rotulo": rot, "treino": treino})
    alvo = next(r for r in dia["refeicoes"] if r["id"] == ref_id)
    n = len(alvo["opcoes"])
    tira = {"kcal": 0, "p": 0, "c": 0}
    for o in alvo["opcoes"]:
        m = macros([(i["alimento"], i["g"]) for i in o["itens"]])
        for x in tira:
            tira[x] += m[x] / n
    for x in tira:
        dia["meta"][x] = int(round((dia["meta"][x] - tira[x]) / 10) * 10)
    alvo.update(
        {
            "nome": f"{nome} (livre)",
            "opcional": True,
            "opcoes": [],
            "nota": "Refeição livre: não entra na conta nem na meta do dia.",
        }
    )
    return dia


def datas(inicio, fim):
    d = dt.date.fromisoformat(inicio)
    f = dt.date.fromisoformat(fim)
    while d <= f:
        yield d.isoformat()
        d += dt.timedelta(days=1)


def gerar():
    dez = json.loads((DADOS / "plano-2026-12.json").read_text(encoding="utf-8"))
    dias_dez = {t: dia_tipo(t, com_rancho=False) for t in "ABC"}
    dez["dias"].update(dias_dez)
    for iso in list(dez["porData"]):
        if iso >= "2026-12-21":
            del dez["porData"][iso]
    for iso in datas("2026-12-21", "2026-12-31"):
        dez["porData"][iso] = entrada_data(iso, dias_dez)
    (DADOS / "plano-2026-12.json").write_text(
        json.dumps(dez, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    dias_jan = {t: dia_tipo(t, com_rancho=True) for t in "ABC"}
    jan = {
        "mes": "2027-01",
        "titulo": "Janeiro 2027 — recomposição (dias A, B e C)",
        "dias": dias_jan,
        "porData": {},
    }
    for iso in datas("2027-01-01", "2027-01-31"):
        jan["porData"][iso] = entrada_data(iso, dias_jan)
    (DADOS / "plano-2027-01.json").write_text(
        json.dumps(jan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    for t in "ABC":
        print(
            t,
            "dez",
            media_dia(dias_dez[t]),
            "jan",
            media_dia(dias_jan[t]),
            "meta",
            META[t],
        )
    for iso in LIVRES:
        src = dez if iso.startswith("2026") else jan
        print(iso, src["porData"][iso]["meta"])


if __name__ == "__main__":
    gerar()
