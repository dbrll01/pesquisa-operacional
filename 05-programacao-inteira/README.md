# 05 · Programação inteira

Um produto com demanda que varia de mês a mês e um armazém onde cabem 500 unidades. Em quais dos seis meses vale a pena fazer um pedido?

![Armazém, demanda e decisões](artigo/figuras/armazem.png)

## Modelo

```math
\begin{aligned}
\min\ & \sum_{t=1}^{6} (S\,y_t + h\,I_t) \\
\text{s.a.}\ & I_t = I_{t-1} + x_t - d_t, \quad I_0 = 0 \\
& I_{t-1} + x_t \le 500 \\
& x_t \le M_t\,y_t \\
& x_t, I_t \ge 0, \quad y_t \in \{0,1\}
\end{aligned}
```

## Resultado

O branch and bound resolve cinco problemas lineares e prova o ótimo. A enumeração dos 32 planos confirma.

![Árvore do branch and bound](artigo/figuras/arvore.png)

| Plano | Meses com pedido | Custo |
|---|---|---:|
| Pedir todo mês | 1 a 6 | R$ 3.000 |
| Lote fixo de 400 un | 1, 2, 4 | R$ 2.250 |
| **Ótimo inteiro** | **1, 2, 4** | **R$ 2.000** |

O ótimo pede 400, 300 e 500 unidades. O custo em função do espaço desce em degraus, não aos poucos.

## Arquivos

- [Artigo em PDF](artigo/programacao-inteira.pdf) e [fonte LaTeX](artigo/programacao-inteira.tex)
- `data/`: `demanda.csv` e `parametros.csv`
- `src/lotes.py`: branch and bound, com conferência por enumeração

```
python src/lotes.py
```

Anterior: [multiplicador de Lagrange](../04-multiplicador-de-lagrange) · Próximo: [programação dinâmica](../06-programacao-dinamica)
