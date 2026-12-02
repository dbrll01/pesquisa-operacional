# 03 · Dualidade

Mesmo problema do tema 02, com outra pergunta: em vez de quanto cada usina gera, quanto vale cada restrição.

![Rede de três usinas](artigo/figuras/rede.png)

## Modelo

```math
\begin{aligned}
\min\ & w = 100\,y_1 + 612\,y_2 + 170\,y_3 \\
\text{s.a.}\ & y_1 + 9\,y_2 + y_3 \ge 700 \\
& y_1 + y_2 + 2\,y_3 \ge 500 \\
& y_1, y_2, y_3 \ge 0
\end{aligned}
```

## Resultado

A solução é $`y = (475,\ 25,\ 0)`$, com o mesmo valor ótimo do primal (R$ 62.800/h).

| Alteração | Variação do custo |
|---|---:|
| Linha 1–3 com 1 MW a mais | −R$ 425/h |
| Linha 2–3 com 1 MW a mais | R$ 0/h |
| Carga com 1 MW a mais | +R$ 1.525/h |

O custo marginal na cidade, R$ 1.525/MWh, é maior que o custo das duas usinas que estão gerando, por causa do congestionamento.

## Arquivos

- [Artigo em PDF](artigo/dualidade.pdf) e [fonte LaTeX](artigo/dualidade.tex)
- `data/`: `usinas.csv`, `linhas.csv` e `cargas.csv`
- `src/sensibilidade.py`: confere os preços sombra resolvendo o problema de novo

```
python src/sensibilidade.py
```

Anterior: [método simplex](../02-metodo-simplex) · Próximo: [multiplicador de Lagrange](../04-multiplicador-de-lagrange)
