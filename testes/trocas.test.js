import { test } from 'node:test';
import assert from 'node:assert';
import { aplicarTrocas } from '../src/trocas.js';
import { estadoDa, chaveIngrediente, calcularItens } from '../src/nutricao.js';
import { criarArmazenamento } from '../src/armazenamento.js';

const alimentos = {
  banana: { nome: 'Banana', kcal: 98, p: 1.3, c: 24, g: 0.1 },
  mamao: { nome: 'Mamão', kcal: 40, p: 0.5, c: 9.4, g: 0.1 },
  aveia: { nome: 'Aveia', kcal: 394, p: 13.9, c: 67, g: 8.5 },
};
const chaveDe = (r, o, i) => chaveIngrediente(r.id, o.letra, i.chave || i.alimento);
const dia = {
  refeicoes: [{ id: 'pre_treino', opcoes: [{ letra: 'A', itens: [
    { alimento: 'banana', g: 100, trocas: [{ alimento: 'banana', g: 100 }, { alimento: 'mamao', g: 250 }] },
    { alimento: 'aveia', g: 20 },
  ] }] }],
};

test('sem troca gravada o dia passa intacto', () => {
  assert.strictEqual(aplicarTrocas(dia, {}, chaveDe), dia);
});

test('trocar banana por mamão muda o que soma, mas a chave de marcação continua a da banana', () => {
  const t = aplicarTrocas(dia, { 'pre_treino:A:banana': 'mamao' }, chaveDe);
  const item = t.refeicoes[0].opcoes[0].itens[0];
  assert.strictEqual(item.alimento, 'mamao');
  assert.strictEqual(item.g, 250);
  assert.strictEqual(chaveDe(t.refeicoes[0], t.refeicoes[0].opcoes[0], item), 'pre_treino:A:banana');
  assert.strictEqual(Math.round(calcularItens([item], alimentos).kcal), 100);
  const marcados = new Set(['pre_treino:A:banana', 'pre_treino:A:aveia']);
  assert.strictEqual(estadoDa(t.refeicoes[0], marcados, alimentos), 'completa');
});

test('a troca fica gravada no dia e some quando volta para a fruta do plano', () => {
  const mem = new Map();
  const storage = { getItem: k => mem.get(k) ?? null, setItem: (k, v) => mem.set(k, v), get length() { return mem.size; }, key: i => [...mem.keys()][i] };
  const a = criarArmazenamento(storage);
  a.trocar('2026-12-21', 'pre_treino:A:banana', 'mamao');
  assert.deepStrictEqual(a.lerDia('2026-12-21').trocas, { 'pre_treino:A:banana': 'mamao' });
  a.trocar('2026-12-21', 'pre_treino:A:banana', null);
  assert.deepStrictEqual(a.lerDia('2026-12-21').trocas, {});
});

test('anotação da busca guarda carbo e gramas', () => {
  const mem = new Map();
  const storage = { getItem: k => mem.get(k) ?? null, setItem: (k, v) => mem.set(k, v), get length() { return mem.size; }, key: i => [...mem.keys()][i] };
  const a = criarArmazenamento(storage);
  a.addLivre('2026-12-21', { texto: 'Abacaxi, 200 g', kcal: 100, p: 1.8, c: 22.6, alimento: 'abacaxi', g: 200 });
  const l = a.lerDia('2026-12-21').livres[0];
  assert.deepStrictEqual([l.kcal, l.p, l.c, l.alimento, l.g], [100, 2, 23, 'abacaxi', 200]);
});
