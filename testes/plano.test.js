import { test, describe } from 'node:test';
import assert from 'node:assert';
import { readFileSync } from 'node:fs';

const DIAS = ['seg','ter','qua','qui','sex','sab','dom'];

// Os testes deste arquivo percorrem TODOS os planos registrados em
// dados/indice.json, não um arquivo fixo. Cada mês novo que entrar no
// índice passa a ser validado automaticamente, sem precisar tocar neste
// arquivo. As asserções aqui são estruturais — valem para qualquer mês
// (7 dias, 49 refeições, ingredientes resolvidos, combustível do sábado,
// etc). Valores numéricos específicos de um mês (as metas de kcal de
// setembro, por exemplo) ficam isolados no bloco rotulado no fim do
// arquivo, para não passar a impressão de que valeriam para outro mês.
const indice = JSON.parse(readFileSync('dados/indice.json', 'utf8'));
const alimentos = JSON.parse(readFileSync('dados/alimentos.json', 'utf8'));

for (const { mes, arquivo } of indice.planos) {
  const plano = JSON.parse(readFileSync(arquivo, 'utf8'));

  // Desde 21/12/2026 o plano é por tipo de dia (A, B, C), não por dia da
  // semana. Dezembro tem os dois (1–20 semana-tipo, 21–31 tipos); janeiro
  // em diante, só os tipos. As regras da semana-tipo valem onde ela existe.
  const temSemana = DIAS.every(d => plano.dias[d]);
  const temTipos = ['A', 'B', 'C'].every(t => plano.dias[t]);

  if (temTipos) describe(`plano ${mes} · dias A/B/C`, () => {
    test(`[${mes}] A, B e C: ingredientes resolvem e kcal_plano bate com a base`, () => {
      for (const t of ['A', 'B', 'C']) {
        for (const r of plano.dias[t].refeicoes) {
          for (const o of r.opcoes) {
            let kcal = 0;
            for (const i of o.itens) {
              assert.ok(alimentos[i.alimento], `${mes} ${t}: ${i.alimento} sem entrada na base`);
              assert.ok(i.g > 0);
              kcal += alimentos[i.alimento].kcal * i.g / 100;
              for (const tr of i.trocas || []) assert.ok(alimentos[tr.alimento] && tr.g > 0, `${mes} ${t}: troca ${tr.alimento}`);
            }
            assert.ok(Math.abs(kcal - o.kcal_plano) <= 2, `${mes} ${t} ${r.id} ${o.letra}`);
          }
        }
      }
    });
    test(`[${mes}] toda opção de pré-treino dos dias A/B/C traz o café`, () => {
      for (const t of ['A', 'B', 'C']) {
        const pre = plano.dias[t].refeicoes.find(r => r.id === 'pre_treino');
        for (const o of pre.opcoes) assert.ok(o.itens.some(i => i.alimento === 'cafe'), `${mes} ${t} ${o.letra}: sem café`);
      }
    });
    test(`[${mes}] a média das opções fica perto da meta de cada tipo e a proteína não muda`, () => {
      const media = t => plano.dias[t].refeicoes.reduce((s, r) =>
        s + r.opcoes.reduce((x, o) => x + o.kcal_plano, 0) / Math.max(r.opcoes.length, 1), 0);
      const p = t => plano.dias[t].refeicoes.reduce((s, r) =>
        s + r.opcoes.reduce((x, o) => x + o.p_plano, 0) / Math.max(r.opcoes.length, 1), 0);
      assert.ok(Math.abs(media('A') - 2700) <= 100, `A: ${media('A')}`);
      assert.ok(Math.abs(media('B') - 3050) <= 100, `B: ${media('B')}`);
      // C: a meta inclui o Energy Kick (~174 kcal), marcado no combustível.
      assert.ok(Math.abs(media('C') + 174 - 3450) <= 120, `C: ${media('C')}`);
      for (const t of ['A', 'B', 'C']) assert.ok(p(t) >= 200 && p(t) <= 235, `${t}: proteína ${p(t)}`);
    });
  });

  if (temSemana) describe(`plano ${mes}`, () => {
    test(`[${mes}] o plano tem 7 dias`, () => {
      assert.deepStrictEqual(Object.keys(plano.dias).filter(d => DIAS.includes(d)).sort(), [...DIAS].sort(), `${mes}: dias incompletos`);
    });

    test(`[${mes}] o plano tem 49 refeicoes e 147 opcoes`, () => {
      let refeicoes = 0, opcoes = 0;
      for (const dia of DIAS) {
        refeicoes += plano.dias[dia].refeicoes.length;
        for (const r of plano.dias[dia].refeicoes) opcoes += r.opcoes.length;
      }
      assert.strictEqual(refeicoes, 49, `${mes}: numero de refeicoes inesperado`);
      assert.strictEqual(opcoes, 147, `${mes}: numero de opcoes inesperado`);
    });

    test(`[${mes}] todo ingrediente resolve na base de alimentos`, () => {
      const orfaos = new Set();
      for (const dia of DIAS) {
        for (const r of plano.dias[dia].refeicoes) {
          if (r.tipo === 'combustivel') continue;
          for (const o of r.opcoes) {
            for (const item of o.itens) {
              if (!alimentos[item.alimento]) orfaos.add(item.alimento);
              assert.ok(item.g > 0, `${mes}: gramagem invalida em ${item.alimento}`);
            }
          }
        }
      }
      assert.deepStrictEqual([...orfaos], [], `${mes}: ingredientes sem entrada na base: ${[...orfaos]}`);
    });

    // A partir de dez/2026 (Bloco 1 pós-prova) a natação é seg e qua; antes, qua e sex.
    const DIAS_NATACAO = mes >= '2026-12' ? ['seg','qua'] : ['qua','sex'];
    test(`[${mes}] dias de natacao (${DIAS_NATACAO.join(' e ')}) tem pre-natacao obrigatorio`, () => {
      for (const dia of DIAS_NATACAO) {
        const r = plano.dias[dia].refeicoes.find(x => x.nome.includes('Pré-natação'));
        assert.ok(r, `${mes} ${dia}: sem pre-natacao`);
        assert.strictEqual(r.obrigatorio, true, `${mes} ${dia}: pre-natacao deveria ser obrigatoria`);
      }
    });

    test(`[${mes}] o lanche das 10h e opcional`, () => {
      const r = plano.dias.seg.refeicoes.find(x => x.nome.includes('Lanche da manhã'));
      assert.strictEqual(r.opcional, true, `${mes}: lanche da manha deveria ser opcional`);
    });

    test(`[${mes}] sabado tem a linha de combustivel, sem kcal`, () => {
      const r = plano.dias.sab.refeicoes.find(x => x.tipo === 'combustivel');
      assert.ok(r, `${mes}: sabado sem linha de combustivel`);
      assert.strictEqual(r.opcoes[0].kcal_plano, null, `${mes}: combustivel do sabado deveria ter kcal_plano nulo`);
    });

    // O plano usa "⚠️" como marca de obrigatoriedade e a linha do sábado traz o
    // símbolo sozinho, sem a palavra. O extrator precisa enxergar isso — era
    // por aqui que a interface acabava inventando a etiqueta.
    test(`[${mes}] o combustivel do sabado e obrigatorio no dado, nao na interface`, () => {
      const r = plano.dias.sab.refeicoes.find(x => x.tipo === 'combustivel');
      assert.strictEqual(r.obrigatorio, true, `${mes}: combustivel do sabado deveria ser obrigatorio`);
    });

    // A versão anterior deste teste nunca executava o assert: o corpo ficava
    // dentro de `if (r.tipo === 'combustivel' && dia !== 'sab')` e só o sábado
    // tem refeição de combustível, então a condição era sempre falsa. Um teste
    // que não pode falhar não é portão. Agora conta as refeições de
    // combustível do plano inteiro e afirma o que o plano diz: existe
    // exatamente uma, no sábado, obrigatória.
    test(`[${mes}] existe exatamente uma refeicao de combustivel, no sabado, obrigatoria`, () => {
      const achadas = [];
      for (const dia of DIAS) {
        for (const r of plano.dias[dia].refeicoes) {
          if (r.tipo === 'combustivel') achadas.push({ dia, obrigatorio: r.obrigatorio });
        }
      }
      assert.strictEqual(achadas.length, 1,
        `${mes}: esperava 1 refeicao de combustivel, achei ${achadas.length} (${achadas.map(a => a.dia).join(', ')})`);
      assert.strictEqual(achadas[0].dia, 'sab', `${mes}: combustivel caiu em ${achadas[0].dia}, nao no sabado`);
      assert.strictEqual(achadas[0].obrigatorio, true, `${mes}: o combustivel do sabado nao esta obrigatorio`);
    });
  });
}

// Valores fixos de setembro/2026 — dados daquele mês, não critério geral.
// Não generalize estas asserções para outros meses: elas existem para
// provar que o plano de setembro foi extraído com os números certos.
describe('valores fixos de setembro/2026 (nao generalizar para outros meses)', () => {
  const planoSetembro = JSON.parse(readFileSync('dados/plano-2026-09.json', 'utf8'));

  test('as metas por dia batem com o plano impresso de setembro', () => {
    assert.strictEqual(planoSetembro.dias.seg.meta.kcal, 2507);
    assert.strictEqual(planoSetembro.dias.seg.meta.p, 203);
    assert.strictEqual(planoSetembro.dias.sab.meta.kcal, 2952);
    assert.strictEqual(planoSetembro.dias.sab.meta.p, 218);
    assert.strictEqual(planoSetembro.dias.dom.meta.kcal, 2671);
  });
});

// Pedidos do atleta para outubro/2026 (revisão de 01/Out) — dados daquele mês.
describe('outubro/2026: pedidos do atleta (nao generalizar)', () => {
  const out = JSON.parse(readFileSync('dados/plano-2026-10.json', 'utf8'));

  test('a ceia e as 21h00 em todos os dias', () => {
    for (const dia of DIAS) {
      const ceia = out.dias[dia].refeicoes.find(r => r.id === 'ceia');
      assert.strictEqual(ceia.hora, '21h00', `${dia}: ceia as ${ceia.hora}`);
    }
  });

  test('o cafe aparece em uma opcao do pre-treino, nao nas tres', () => {
    for (const dia of DIAS) {
      const pre = out.dias[dia].refeicoes.find(r => r.id === 'pre_treino');
      const comCafe = pre.opcoes.filter(o => o.itens.some(i => i.alimento === 'cafe')).length;
      assert.strictEqual(comCafe, 1, `${dia}: cafe em ${comCafe} opcoes`);
    }
  });

  test('a pre-natacao de quarta (direto do trabalho) aceita Energy Kick ou barrinha', () => {
    const pre = out.dias.qua.refeicoes.find(r => r.id === 'pre_natacao');
    const itens = pre.opcoes.flatMap(o => o.itens.map(i => i.alimento));
    assert.ok(itens.includes('energy_kick') && itens.includes('barra_proteina'));
  });
});

// Um mesmo alimento duas vezes na mesma opção gera a mesma chave de marcação
// (refeicao:letra:alimento) — tocar em um marcaria os dois.
test('nenhuma opcao repete o mesmo alimento (chave de marcacao unica)', () => {
  for (const { mes, arquivo } of indice.planos) {
    const plano = JSON.parse(readFileSync(arquivo, 'utf8'));
    for (const [dia, d] of Object.entries(plano.dias)) {
      for (const r of d.refeicoes) {
        for (const o of r.opcoes) {
          const al = o.itens.map(i => i.alimento).filter(Boolean);
          assert.strictEqual(new Set(al).size, al.length, `${mes} ${dia} ${r.id} ${o.letra}: alimento repetido`);
        }
      }
    }
  }
});

// Decisões de novembro/2026 (exame de 16/Out e livro Biesek) — dados daquele mês.
describe('novembro/2026: LDL e vesperas com carbo (nao generalizar)', () => {
  const nov = JSON.parse(readFileSync('dados/plano-2026-11.json', 'utf8'));
  const itensDo = dia => nov.dias[dia].refeicoes.flatMap(r => r.opcoes.flatMap(o => o.itens.map(i => i.alimento)));

  test('bisteca so no sabado e nenhum coco ralado', () => {
    for (const dia of DIAS) {
      const itens = itensDo(dia);
      assert.ok(!itens.includes('coco_ralado'), `${dia}: coco ralado`);
      if (dia !== 'sab') assert.ok(!itens.includes('bisteca_porco'), `${dia}: bisteca`);
    }
  });

  test('segunda e sexta (vesperas das sessoes das 5h) tem jantar + ceia com ~100 g de carbo', () => {
    for (const dia of ['seg', 'sex']) {
      let c = 0;
      for (const r of nov.dias[dia].refeicoes.filter(r => r.id.startsWith('jantar') || r.id === 'ceia')) {
        const porOpcao = r.opcoes.map(o => o.itens.reduce((s, i) => s + alimentos[i.alimento].c * i.g / 100, 0));
        c += porOpcao.reduce((a, b) => a + b, 0) / porOpcao.length;
      }
      assert.ok(c >= 90, `${dia}: jantar + ceia com ${Math.round(c)} g de carbo`);
    }
  });
});
