// Troca de fruta: um item de fruta do plano traz `trocas` (frutas
// equivalentes em kcal, a do plano primeiro). O atleta escolhe a fruta que
// comeu e a escolha fica gravada no dia, em `trocas[chave] = alimento`.
//
// A chave de marcação continua sendo a do item do plano (`item.chave`):
// trocar banana por mamão não desmarca nada, só muda o que é somado.

export function aplicarTrocas(diaPlano, trocas, chaveDe) {
  if (!diaPlano || !trocas || Object.keys(trocas).length === 0) return diaPlano;
  const refeicoes = diaPlano.refeicoes.map(refeicao => ({
    ...refeicao,
    opcoes: refeicao.opcoes.map(opcao => ({
      ...opcao,
      itens: opcao.itens.map(item => {
        if (!item.trocas) return item;
        const escolhido = trocas[chaveDe(refeicao, opcao, item)];
        const troca = escolhido && item.trocas.find(t => t.alimento === escolhido);
        if (!troca || troca.alimento === item.alimento) return item;
        return { ...item, chave: item.alimento, alimento: troca.alimento, g: troca.g, rotulo: null, trocado: true };
      }),
    })),
  }));
  return { ...diaPlano, refeicoes };
}
