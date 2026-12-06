"""Plano de dezembro/2026 e janeiro/2027 · Bloco 1 de hipertrofia pós-prova.

Calendário (o mesmo do TreinoApp `treino-hiallyson`, Bloco 1):
- 01–06/12: semana da prova (porData já gravado pelo gerador da S16; fica intacto).
- 07–10/12: transição. Seg 07 descanso, ter 08 exame, qua 09 e qui 10 academia
  livre e leve, sem planilha. Manutenção: ~2.650–2.750 kcal.
- 11–20/12: Argentina, fora do plano. Os dias que ele não registra não entram
  nas médias (semana.js só soma o que tem registro), então não há meta a cumprir.
- 21/12 → 17/01: Bloco 1. Musculação seg–sex (peito, costas e ombros em
  destaque, perna ter e sex) + endurance leve (natação seg/qua, bike qui
  opcional e sáb, corrida dom). Superávit pequeno (+200–300 kcal) sobre a
  manutenção estimada (~2.750), com o carbo seguindo o tipo de sessão.
  S4 (11–17/01) é deload: −150 kcal, tirados do carbo.

Regras herdadas e decisões dele:
- Proteína ~210–230 g (3 g/kg); o ajuste nunca troca proteína por carbo.
- Gordura saturada da revisão de 31/10 (ovo no azeite, menos bisteca).
- Hidratação como primeira medida para o ácido úrico.
- Cardápios partem dos de novembro (os que ele usa e conhece); só o amido das
  refeições principais escala para bater a meta do dia.

Rodar:  python3 ferramentas/gerar-dezembro-2026.py
"""
import copy
import json
import re
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
A = json.loads((RAIZ / "dados" / "alimentos.json").read_text())
NOV = json.loads((RAIZ / "dados" / "plano-2026-11.json").read_text())["dias"]
ARQ_DEZ = RAIZ / "dados" / "plano-2026-12.json"
ARQ_JAN = RAIZ / "dados" / "plano-2027-01.json"
dez = json.loads(ARQ_DEZ.read_text())

# Amidos que escalam (só itens sem rótulo de unidade, para o rótulo nunca mentir).
ESCALA = {"arroz_branco", "arroz_integral", "batata_doce", "mandioca", "aveia", "granola",
          "flocao_milho", "macarrao_integral", "macarrao_cozido", "inhame"}


def macros(dia):
    tot = dict(kcal=0.0, p=0.0, c=0.0, g=0.0)
    for r in dia["refeicoes"]:
        if r.get("tipo") == "combustivel" or r.get("opcional"):
            continue
        ops = r["opcoes"]
        for f in tot:
            tot[f] += sum(sum(A[i["alimento"]].get(f, 0) * i["g"] / 100 for i in o["itens"] if i.get("alimento")) for o in ops) / len(ops)
    return tot


def refazer_opcoes(dia):
    for r in dia["refeicoes"]:
        if r.get("tipo") == "combustivel":
            continue
        for o in r["opcoes"]:
            itens = [i for i in o["itens"] if i.get("alimento")]
            if not itens:
                continue
            o["kcal_plano"] = round(sum(A[i["alimento"]]["kcal"] * i["g"] / 100 for i in itens))
            o["p_plano"] = round(sum(A[i["alimento"]]["p"] * i["g"] / 100 for i in itens))


def escalar(dia, alvo):
    """Escala os amidos das refeições principais até a média do dia bater `alvo` (±25 kcal)."""
    base = copy.deepcopy(dia)
    lo, hi = 0.4, 2.2
    melhor = dia
    for _ in range(40):
        f = (lo + hi) / 2
        d = copy.deepcopy(base)
        for r in d["refeicoes"]:
            if r.get("tipo") == "combustivel":
                continue
            for o in r["opcoes"]:
                for i in o["itens"]:
                    if i.get("alimento") in ESCALA and "rotulo" not in i:
                        i["g"] = max(10, int(round(i["g"] * f / 5.0)) * 5)
        k = macros(d)["kcal"]
        melhor = d
        if abs(k - alvo) <= 25:
            break
        if k < alvo:
            lo = f
        else:
            hi = f
    refazer_opcoes(melhor)
    return melhor


KCAL_PEDAL_SAB = 180  # 1h30 Z2: ~45 g de carbo no pedal (gel/banana/Energy Kick)


def meta(dia):
    m = macros(dia)
    extra = KCAL_PEDAL_SAB if any(r.get("tipo") == "combustivel" for r in dia["refeicoes"]) else 0
    return {"kcal": int(round(m["kcal"] + extra, -1)), "p": int(round(m["p"]))}


def ref(dia, rid):
    return next(r for r in dia["refeicoes"] if r["id"] == rid)


def montar(base, rotulo, sessao, alvo, ajustes=None):
    d = copy.deepcopy(NOV[base])
    d["rotulo"] = rotulo
    d["sessao"] = sessao
    if ajustes:
        ajustes(d)
    d = escalar(d, alvo)
    d["meta"] = meta(d)
    return d


# ---------- semana-tipo do Bloco 1 ----------
def seg_aj(d):
    ref(d, "pre_treino")["hora"] = "~1 h antes do treino"
    ref(d, "pre_natacao")["nome"] = "Pré-natação (lanche da tarde)"


def ter_aj(d):
    ref(d, "pre_treino")["hora"] = "~1 h antes do treino"
    ref(d, "lanche")["nome"] = "Lanche da tarde"


def qua_aj(d):
    ref(d, "pre_treino")["hora"] = "~1 h antes do treino"
    ref(d, "pre_natacao")["nome"] = "Pré-natação (lanche da tarde)"
    # o lanche das 10h (opcional) B ficava ~360 kcal e "sempre B" passava de 112% da meta
    for i in ref(d, "lanche_da_manha")["opcoes"][1]["itens"]:
        if i["alimento"] == "granola":
            i["g"] = 30
            i["rotulo"] = "granola (30 g)"


def qui_aj(d):
    ref(d, "pre_treino")["hora"] = "~1 h antes do treino"
    r = ref(d, "pre_corrida")
    r["nome"] = "Lanche da tarde (antes da bike, se for pedalar)"
    r = ref(d, "jantar_pos_corrida")
    r["nome"] = "Jantar"


def sex_aj(d):
    ref(d, "pre_treino")["hora"] = "~1 h antes do treino"
    r = ref(d, "pos_corrida")
    r["nome"] = "Café da manhã (pós-treino)"
    r["hora"] = "logo após o treino"


def sab_aj(d):
    r = ref(d, "durante_o_pedal")
    r["nome"] = "Durante o pedal (Z2 1h30: 30–45 g de carbo/h)"
    r["hora"] = "a partir de 45 min"
    for o, linhas in zip(r["opcoes"], [
        ["Saltz Z2 (1 dose)", "1 gel Z2+ aos 45 min"],
        ["1 banana aos 45 min", "Saltz Z2 (1 dose)"],
        ["DUX Energy Kick aos poucos", "água à vontade"],
    ]):
        o["itens"] = [{"raw": x} for x in linhas]
    ref(d, "pos_treino_imediato")["nome"] = "Pós-pedal"


def dom_aj(d):
    ref(d, "pos_corrida")["nome"] = "Café da manhã (pós-corrida)"


SEMANA = {
    "seg": montar("sex", "Segunda — 🏋️ Peito A & Tríceps + 🏊 Natação técnica", "🏋️🏊", 3050, seg_aj),
    "ter": montar("seg", "Terça — 🦵 Pernas A · Quadríceps (sem endurance)", "🏋️", 2900, ter_aj),
    "qua": montar("qua", "Quarta — 🏋️ Costas A & Bíceps + 🏊 Natação aeróbica", "🏋️🏊", 3050, qua_aj),
    "qui": montar("qui", "Quinta — 🏋️ Ombros 360° & Peito B + 🚴 Bike leve (opcional)", "🏋️🚴", 2950, qui_aj),
    "sex": montar("dom", "Sexta — 🦵 Pernas B & Costas B", "🏋️", 2950, sex_aj),
    "sab": montar("sab", "Sábado — 🚴 Bike Z2 · 1h30", "🚴", 3100, sab_aj),
    "dom": montar("dom", "Domingo — 🏃 Corrida leve Z2 · 40–50′", "🏃", 2850, dom_aj),
}

DOW = ["seg", "ter", "qua", "qui", "sex", "sab", "dom"]


def dia_de(iso):
    return DOW[date.fromisoformat(iso).weekday()]


def variante(iso, sufixo, alvo=None, aj=None, base=None):
    d = copy.deepcopy(base or SEMANA[dia_de(iso)])
    dd = date.fromisoformat(iso)
    nome = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"][dd.weekday()]
    d["rotulo"] = f"{nome} {dd.day:02d}/{dd.month:02d} — {sufixo}"
    if aj:
        aj(d)
    if alvo:
        d = escalar(d, alvo)
    d["meta"] = meta(d)
    return d


por_dez = {k: v for k, v in dez.get("porData", {}).items() if k <= "2026-12-06"}

# Transição (07–10/12): manutenção, sem endurance.
por_dez["2026-12-07"] = variante("2026-12-07", "Recuperação · sem treino", 2650, base=SEMANA["ter"])
def exame(d):
    r = ref(d, "pre_treino")
    r["opcional"] = True
    r["nome"] = "Pré-treino (só depois da coleta, se o exame pedir jejum)"
    r["hora"] = "depois do exame"
    ref(d, "pos_treino")["nome"] = "Café da manhã (depois da coleta)"
por_dez["2026-12-08"] = variante("2026-12-08", "🩸 Exame · sem treino", 2650, exame, base=SEMANA["ter"])
for iso in ("2026-12-09", "2026-12-10"):
    por_dez[iso] = variante(iso, "Academia livre e leve (sem planilha)", 2750, base=SEMANA["ter"])

# Viagem (11–20/12): fora do plano. O rótulo avisa; registrar é opcional.
dd = date(2026, 12, 11)
while dd <= date(2026, 12, 20):
    iso = dd.isoformat()
    por_dez[iso] = variante(iso, "✈️ Argentina · fora do plano (registre só se quiser)", base=SEMANA["dom"])
    dd += timedelta(days=1)

# Bloco 1 · S1 começa em 21/12 (vale a semana-tipo). Datas com nota:
por_dez["2026-12-24"] = variante("2026-12-24", "🏋️ Ombros 360° & Peito B · 🎄 véspera de Natal: ceia livre no lugar do jantar")
por_dez["2026-12-25"] = variante("2026-12-25", "🎄 Natal · Pernas B & Costas B opcional (ou troque de dia)")
por_dez["2026-12-31"] = variante("2026-12-31", "🏋️ Ombros 360° & Peito B · 🥂 Réveillon: ceia livre no lugar do jantar")

dez["titulo"] = "Dezembro 2026 · transição, viagem e Bloco 1"
dez["dias"] = SEMANA
dez["porData"] = dict(sorted(por_dez.items()))
# ícone do dia fora da semana-tipo (o da base não vale para viagem/transição)
for iso, icone in {"2026-12-07": "😴", "2026-12-08": "🩸", "2026-12-09": "🏋️", "2026-12-10": "🏋️"}.items():
    por_dez[iso]["sessao"] = icone
for iso in [f"2026-12-{x:02d}" for x in range(11, 21)]:
    por_dez[iso]["sessao"] = "✈️"
for iso in ["2026-12-24", "2026-12-25", "2026-12-31"]:
    por_dez[iso]["sessao"] = "🎄" if iso != "2026-12-31" else "🥂"


def texto(o):  # erro de digitação herdado do plano de novembro
    return json.dumps(o, ensure_ascii=False, indent=2).replace("pãoes francêses", "pães franceses") + "\n"


ARQ_DEZ.write_text(texto(dez))

# Janeiro: mesma semana-tipo. 01/01 feriado; S4 deload (11–17/01) com −150 kcal.
por_jan = {"2027-01-01": variante("2027-01-01", "🥂 Ano-novo · Pernas B & Costas B opcional (ou troque de dia)")}
dd = date(2027, 1, 11)
while dd <= date(2027, 1, 17):
    iso = dd.isoformat()
    base = SEMANA[dia_de(iso)]
    sufixo = base["rotulo"].split(" — ", 1)[1] + " · S4 deload"
    comida = round(macros(base)["kcal"])  # sem o carbo do pedal, que já entra na meta
    por_jan[iso] = variante(iso, sufixo, comida - 150)
    dd += timedelta(days=1)
jan = {"mes": "2027-01", "titulo": "Janeiro 2027 · Bloco 1 (S2–S4)", "dias": SEMANA, "porData": por_jan}
por_jan["2027-01-01"]["sessao"] = "🥂"
ARQ_JAN.write_text(texto(jan))

idx_arq = RAIZ / "dados" / "indice.json"
idx = json.loads(idx_arq.read_text())
if not any(p["mes"] == "2027-01" for p in idx["planos"]):
    idx["planos"].append({"mes": "2027-01", "arquivo": "dados/plano-2027-01.json"})
    idx_arq.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n")

PESO = 70.0
print("semana-tipo do Bloco 1:")
for k, d in SEMANA.items():
    m = macros(d)
    print(f"  {k}: {d['meta']['kcal']} kcal · P {m['p']:.0f} g · C {m['c']:.0f} g ({m['c']/PESO:.1f} g/kg) · G {m['g']:.0f} g ({m['g']*9/m['kcal']*100:.0f}%)  {d['rotulo']}")
media = sum(d["meta"]["kcal"] for d in SEMANA.values()) / 7
print(f"  média: {media:.0f} kcal")
for iso in ("2026-12-07", "2026-12-08", "2026-12-09"):
    print(" ", iso, por_dez[iso]["meta"], por_dez[iso]["rotulo"])
print("  S4:", {k: v["meta"]["kcal"] for k, v in por_jan.items()})
