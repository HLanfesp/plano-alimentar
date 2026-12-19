// Resumo da semana: não lê nada do DOM, só soma o que o armazenamento
// já guardou dia a dia. `perfil` manda sobre o dia do calendário — se o
// atleta trocou o cardápio daquela data, é contra esse cardápio que o
// registro entra na conta, não contra o dia real da semana.
import { calcularItens, chaveIngrediente, estadoDa } from './nutricao.js';
import { perfilDoCalendario } from './porData.js';
import { aplicarTrocas } from './trocas.js';

// Janela do resumo: 'semana' = os 7 dias terminando em `hoje`; 'mes' = do
// dia 1 do mês de `hoje` até `hoje`. Datas locais em AAAA-MM-DD, sem fuso.
function isoLocal(dt) {
  const m = String(dt.getMonth() + 1).padStart(2, '0');
  const d = String(dt.getDate()).padStart(2, '0');
  return `${dt.getFullYear()}-${m}-${d}`;
}

export function janelaDoPeriodo(periodo, hoje) {
  const [ano, mes, dia] = hoje.split('-').map(Number);
  if (periodo === 'mes') return { inicio: `${hoje.slice(0, 7)}-01`, fim: hoje };
  return { inicio: isoLocal(new Date(ano, mes - 1, dia - 6)), fim: hoje };
}

const comestiveis = diaPlano => diaPlano.refeicoes.filter(r => r.tipo !== 'combustivel');

// Refeição `opcional: true` não entra na conta de aderência nem na lista de
// mais puladas. O plano do nutricionista é explícito: "Lanche da manhã =
// opcional. Só faça se o pós-treino das 7h não segurar até o almoço. (...)
// Não é para forçar essa refeição." Ela está marcada opcional em 6 dos 7
// dias; contá-la no denominador travava a aderência em 87,5% para quem
// segue o plano corretamente, e colava "Lanche da manhã" eternamente no
// topo dos mais pulados. O que o atleta de fato COMEU nela continua somando
// nas médias — subestimar o consumo é a direção grave.
const contaNaAderencia = refeicao => refeicao.opcional !== true;

const zero = () => ({ kcal: 0, p: 0, c: 0 });

function somar(acc, macros) {
  acc.kcal += macros.kcal; acc.p += macros.p; acc.c += macros.c;
  return acc;
}

export function resumoSemana(dias, plano, alimentos) {
  const perfisUsados = {};
  let totalRefeicoes = 0;
  let totalCompletas = 0;
  let diasContados = 0;
  const somaMacros = zero();
  const puladasPorRefeicao = new Map(); // id -> { nome, vezes }
  const opcionaisIgnoradas = new Set(); // nomes das refeições fora da conta

  for (const [data, registro] of Object.entries(dias)) {
    // `plano` pode ser o plano de um mês ou uma função data -> plano, para
    // a janela que cruza a virada do mês ler cada dia com o seu cardápio.
    const planoDia = typeof plano === 'function' ? plano(data) : plano;
    const perfilUsado = registro.perfil && planoDia.dias[registro.perfil]
      ? registro.perfil
      : perfilDoCalendario(planoDia, data);
    perfisUsados[data] = perfilUsado;

    const diaPlano = aplicarTrocas(planoDia.dias[perfilUsado], registro.trocas,
      (r, o, i) => chaveIngrediente(r.id, o.letra, i.chave || i.alimento));
    if (!diaPlano) continue;

    diasContados += 1;
    const marcados = new Set(registro.marcados || []);
    const refeicoes = comestiveis(diaPlano);

    for (const refeicao of refeicoes) {
      const estado = estadoDa(refeicao, marcados, alimentos);

      if (contaNaAderencia(refeicao)) {
        totalRefeicoes += 1;
        if (estado === 'completa') totalCompletas += 1;

        if (!puladasPorRefeicao.has(refeicao.id)) {
          puladasPorRefeicao.set(refeicao.id, { nome: refeicao.nome, vezes: 0 });
        }
        if (estado === 'vazia') puladasPorRefeicao.get(refeicao.id).vezes += 1;
      } else {
        opcionaisIgnoradas.add(refeicao.nome);
      }

      for (const opcao of refeicao.opcoes) {
        for (const item of opcao.itens) {
          if (!item.alimento || !alimentos[item.alimento]) continue;
          const chave = chaveIngrediente(refeicao.id, opcao.letra, item.chave || item.alimento);
          if (!marcados.has(chave)) continue;
          somar(somaMacros, calcularItens([item], alimentos));
        }
      }
    }
  }

  const aderencia = totalRefeicoes > 0 ? Math.round((totalCompletas / totalRefeicoes) * 100) : 0;
  const divisor = Math.max(diasContados, 1);

  const refeicoesMaisPuladas = [...puladasPorRefeicao.values()]
    .sort((a, b) => b.vezes - a.vezes);

  return {
    aderencia,
    mediaKcal: diasContados > 0 ? Math.round(somaMacros.kcal / divisor) : 0,
    mediaP: diasContados > 0 ? Math.round(somaMacros.p / divisor) : 0,
    mediaC: diasContados > 0 ? Math.round(somaMacros.c / divisor) : 0,
    refeicoesMaisPuladas,
    opcionaisIgnoradas: [...opcionaisIgnoradas],
    perfisUsados,
  };
}
