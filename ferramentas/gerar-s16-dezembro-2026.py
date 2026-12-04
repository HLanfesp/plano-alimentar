"""Cardápios por data da S16 (01–06/12/2026, semana da prova).

O plano de dezembro (gerado em 31/10) já tem a semana da prova por dia da
semana, mas foi escrito antes da S16 e do protocolo de prova fechado em
21–28/11. Este script grava `porData` de 01 a 06/12 em plano-2026-12.json,
partindo de `dias` e ajustando só o que mudou:

- Rótulos com os treinos reais da S16 (natação com roupa ter/qua, bike de
  teste pós-revisão na quinta, lago na sexta, ativação tripla no sábado).
- Qua 02: bioimpedância em jejum, antes do pré-treino (mesma condição de
  06/11: cedo, em jejum, bexiga vazia, sem treinar antes).
- Sex 04: carga 1 a ~7 g/kg (o plano de outubro mirava ~8; o protocolo
  fechado é 6–7): sai o suco do pré-natação e o carbo do jantar cai ~15%.
- Sáb 05: jantar cedo (19h) e pobre em fibra, igual à véspera do ensaio de
  27/11. Natação de ativação no rótulo.
- Dom 06: café de prova idêntico ao do ensaio de 28/11 (suco de morango, sem
  tapioca/geleia comum, que nunca foram testadas) e protocolo de prova no
  combustível.

`dias` fica como está (vale para depois de 6/12 até sair o plano de dezembro).
Proteína mantida ~205–240 g (decisão dele). Rodar:
    python3 ferramentas/gerar-s16-dezembro-2026.py
"""
import copy
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQ = RAIZ / "dados" / "plano-2026-12.json"
A = json.loads((RAIZ / "dados" / "alimentos.json").read_text())
C = json.loads((RAIZ / "dados" / "combustivel.json").read_text())
plano = json.loads(ARQ.read_text())
dias = plano["dias"]
PESO = 69.6


def it(alimento, g, rotulo=None):
    assert alimento in A, alimento
    d = {"alimento": alimento, "g": g}
    if rotulo:
        d["rotulo"] = rotulo
    return d


def opcao(letra, itens):
    kcal = sum(A[i["alimento"]]["kcal"] * i["g"] / 100 for i in itens if i.get("alimento"))
    p = sum(A[i["alimento"]]["p"] * i["g"] / 100 for i in itens if i.get("alimento"))
    return {"letra": letra, "kcal_plano": round(kcal), "p_plano": round(p), "itens": itens}


def refazer(o):
    o.update({k: v for k, v in opcao(o["letra"], o["itens"]).items() if k in ("kcal_plano", "p_plano")})


def ref(dia, rid):
    return next(r for r in dia["refeicoes"] if r["id"] == rid)


def macros(dia):
    tot = dict(kcal=0.0, p=0.0, c=0.0)
    for r in dia["refeicoes"]:
        if r.get("tipo") == "combustivel" or r.get("opcional"):
            continue
        ops = r["opcoes"]
        for f in tot:
            tot[f] += sum(sum(A[i["alimento"]][f] * i["g"] / 100 for i in o["itens"] if i.get("alimento")) for o in ops) / len(ops)
    return tot


def meta(dia, extra_kcal=0):
    m = macros(dia)
    return {"kcal": int(round(m["kcal"] + extra_kcal, -1)), "p": int(round(m["p"]))}


por = {}

# ---------- Ter 01 ----------
ter = copy.deepcopy(dias["ter"])
# A bike de terça foi adiantada para seg 30/11 (feriado, academia fechada
# até 8h): terça fica só com a natação. O pré-treino das 5h vira opcional e
# sai da meta; o café da manhã segue igual.
ter["rotulo"] = "Terça 1/12 — 🏊 Natação longa 1.800 com roupa · bike na revisão (a bike foi para segunda)"
ter["sessao"] = "🏊"
pre_ter = ref(ter, "pre_treino")
pre_ter["nome"] = "Café cedo (opcional: sem bike hoje)"
pre_ter["opcional"] = True
ref(ter, "pos_treino")["nome"] = "Café da manhã"
media_pre = sum(o["kcal_plano"] for o in pre_ter["opcoes"]) / len(pre_ter["opcoes"])
ter["meta"] = {"kcal": int(round(dias["ter"]["meta"]["kcal"] - media_pre, -1)), "p": dias["ter"]["meta"]["p"]}
por["2026-12-01"] = ter

# ---------- Seg 30/11 (plano de novembro): bike adiantada ----------
# Cardápio de segunda de novembro, com o pré-treino e o café da manhã de
# dia de bike (os da terça de dezembro), que dão os ~250 kcal a mais do pedal.
ARQ_NOV = RAIZ / "dados" / "plano-2026-11.json"
nov = json.loads(ARQ_NOV.read_text())
seg = copy.deepcopy(nov["dias"]["seg"])
seg["rotulo"] = "Segunda 30/11 (feriado) — 🚴 Bike 3×6 ritmo de prova + ponte e prancha em casa"
seg["sessao"] = "🚴"
seg["refeicoes"] = [copy.deepcopy(ref(dias["ter"], r["id"])) if r["id"] in ("pre_treino", "pos_treino") else r
                    for r in seg["refeicoes"]]
ref(seg, "pos_treino")["nome"] = "Café da manhã (pós-bike)"
ref(seg, "almoco")["nome"] = "Almoço (em casa, feriado)"
extra = sum(sum(o["kcal_plano"] for o in ref(seg, rid)["opcoes"]) / 3 - sum(o["kcal_plano"] for o in ref(nov["dias"]["seg"], rid)["opcoes"]) / 3
            for rid in ("pre_treino", "pos_treino"))
seg["meta"] = {"kcal": int(round(nov["dias"]["seg"]["meta"]["kcal"] + extra, -1)), "p": meta(seg)["p"] + (nov["dias"]["seg"]["meta"]["p"] - meta(nov["dias"]["seg"])["p"])}
nov.setdefault("porData", {})["2026-11-30"] = seg
ARQ_NOV.write_text(json.dumps(nov, ensure_ascii=False, indent=2) + "\n")
print("2026-11-30", seg["meta"], "|", seg["rotulo"])

# ---------- Qua 02: bioimpedância ----------
qua = copy.deepcopy(dias["qua"])
qua["rotulo"] = "Quarta 2/12 — 📏 Bioimpedância em jejum · 🏊 Natação com roupa 1.500"
qua["sessao"] = "📏🏊"
pre = ref(qua, "pre_treino")
# O app não mostra nota por refeição: a instrução vai no nome e na hora.
pre["nome"] = "Pré-treino — só DEPOIS da bio (jejum, bexiga vazia, sem café antes)"
pre["hora"] = "logo após a bio"
qua["meta"] = dict(dias["qua"]["meta"])
por["2026-12-02"] = qua

# ---------- Qui 03 ----------
qui = copy.deepcopy(dias["qui"])
qui["rotulo"] = "Quinta 3/12 — 🚴 Bike teste pós-revisão 40' + 🏃 Corrida 35' com 3×3 ritmo de prova"
# Jantar trocado a pedido dele (03/12): macarronada com frango vira a opção A.
# Mesma proteína e um pouco mais de carbo, bom na véspera da carga.
jq = ref(qui, "jantar_pos_corrida")
jq["opcoes"][0] = opcao("A", [it("frango_grelhado", 150, "frango em cubos ou desfiado (150 g)"),
                              it("macarrao_cozido", 200, "macarrão cozido (200 g ≈ 80 g cru)"),
                              it("molho_tomate", 100, "molho de tomate (100 g)"),
                              it("parmesao_ralado", 10, "parmesão ralado (1 c. sopa)")])
jq["nome"] = "Jantar pós-corrida (macarronada com frango)"
qui["meta"] = dict(dias["qui"]["meta"])
por["2026-12-03"] = qui

# ---------- Sex 04: carga 1 a ~7 g/kg ----------
sex = copy.deepcopy(dias["sex"])
sex["rotulo"] = "Sexta 4/12 — 🍚 Carga de carbo 1 · 🏊 Piscina 1.000 (o lago foi para sábado) · retirar o kit"
pn = ref(sex, "pre_natacao")
pn["nome"] = "Pré-natação (1–2 h antes)"
pn["hora"] = "1–2 h antes"
for o in pn["opcoes"]:
    o["itens"] = [i for i in o["itens"] if i.get("alimento") != "suco_laranja"]
    refazer(o)
for o in ref(sex, "jantar_pos_natacao")["opcoes"]:
    for i in o["itens"]:
        if i.get("alimento") in ("arroz_branco", "flocao_milho", "batata_doce"):
            i["g"] = int(round(i["g"] * 0.85 / 5) * 5)
            i.pop("rotulo", None)
    refazer(o)
ref(sex, "jantar_pos_natacao")["nome"] = "Jantar"
sex["meta"] = meta(sex)
por["2026-12-04"] = sex

# ---------- Sáb 05: carga 2, jantar cedo e pobre em fibra ----------
sab = copy.deepcopy(dias["sab"])
sab["rotulo"] = "Sábado 5/12 — 🍚 Carga de carbo 2 · ativação 🏊 lago 15 + 🚴20 + 🏃10 · jantar cedo"
sab["sessao"] = "🍚🏊🚴🏃"
ref(sab, "durante_o_pedal")["nome"] = "Durante a ativação (lago 15 + bike 20 + correr 10)"
jan = ref(sab, "jantar")
jan["nome"] = "Jantar cedo e pobre em fibra (como na véspera do ensaio)"
jan["hora"] = "19h00"
for o in jan["opcoes"]:
    o["itens"] = [i for i in o["itens"] if i.get("alimento") not in ("salada_verde", "legumes_salteados", "azeite")]
    for i in o["itens"]:
        if i["alimento"] == "batata_doce":
            i.update(alimento="arroz_branco", g=250)
            i.pop("rotulo", None)
    refazer(o)
sab["meta"] = meta(sab, 90)  # ativação: Saltz + meio gel
por["2026-12-05"] = sab

# ---------- Dom 06: PROVA ----------
dom = copy.deepcopy(dias["dom"])
dom["rotulo"] = "Domingo 6/12 — 🏁 PROVA · Copa Brasília 1,5 / 40 / 10 (protocolo do ensaio)"
cafe = {
    "id": "pre_treino",
    "nome": "Café da manhã de prova (igual ao ensaio de 28/11)",
    "hora": "3–4 h antes da largada",
    "opcional": False,
    "obrigatorio": True,
    "opcoes": [
        opcao("A", [it("pao_frances", 90, "3 pães franceses sem miolo"), it("mel", 30, "mel (30 g)"),
                    it("banana", 100, "1 banana"), it("suco_morango", 200, "suco de morango coado e adoçado (200 ml)"),
                    it("cafe", 50, "1 xícara de café (sem açúcar)")]),
        opcao("B", [it("flocao_milho", 80, "cuscuz (80 g de flocão)"), it("mel", 20, "mel (20 g)"),
                    it("banana", 100, "1 banana"), it("suco_morango", 200, "suco de morango coado e adoçado (200 ml)"),
                    it("cafe", 50, "1 xícara de café (sem açúcar)")]),
        opcao("C", [it("pao_frances", 60, "2 pães franceses sem miolo"), it("geleia_diet", 20, "geleia diet (1 c. sopa)"),
                    it("mel", 20, "mel (20 g)"), it("banana", 150, "1½ banana"),
                    it("suco_morango", 300, "suco de morango coado e adoçado (300 ml)"), it("cafe", 50, "1 xícara de café (sem açúcar)")]),
    ],
}
protocolo = {
    "id": "durante_o_pedal",
    "nome": "Protocolo de prova: pré-largada, bike e corrida",
    "hora": "1h30 antes → fim da corrida",
    "opcional": False,
    "obrigatorio": True,
    "tipo": "combustivel",
    "opcoes": [
        {"letra": "A", "kcal_plano": None, "p_plano": None, "itens": [
            {"raw": "1h30 antes: 500 ml de água + 1 Saltz"},
            {"raw": "15 min antes da largada: 1 gel Iced Coffee"},
            {"raw": "Bike: garrafa 1 = Energy Kick · garrafa 2 = água + Saltz (separadas), goles a cada 10–15 min"},
            {"raw": "Bike: gel Iced Coffee aos ~20 min · gel sem cafeína aos ~50 min"},
            {"raw": "Bike: terminar as garrafas nos últimos 15 min · T2: só goles"},
            {"raw": "Corrida: 2 flasks de água + água em todo posto (beber e jogar na cabeça) · gel sem cafeína no km 3–4"}]},
        {"letra": "B", "kcal_plano": None, "p_plano": None, "itens": [
            {"raw": "Se o estômago pesar: as duas garrafas com água + Saltz e os géis mantidos"}]},
    ],
}
refs = []
for r in dom["refeicoes"]:
    if r["id"] == "pre_treino":
        refs.append(cafe)
        refs.append(protocolo)
    else:
        refs.append(r)
dom["refeicoes"] = refs
# Combustível: 4 géis (~400) + Energy Kick 137 + 2 Saltz 88 ≈ 625 kcal.
comb = 4 * C["gel_z2_cafe"]["kcal"] + C["energy_kick"]["kcal"] + 2 * C["saltz"]["kcal"]
dom["meta"] = meta(dom, comb)
por["2026-12-06"] = dom

plano["porData"] = por
ARQ.write_text(json.dumps(plano, ensure_ascii=False, indent=2) + "\n")

for iso, d in por.items():
    m = macros(d)
    print(iso, d["meta"], f"C {m['c']:.0f} g = {m['c']/PESO:.1f} g/kg (sem combustível)", "|", d["rotulo"])
