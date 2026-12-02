# 02 · Método simplex

A rede do tema 01 ganha uma terceira usina, a diesel, e limites apertados nas linhas 1–3 (36 MW) e 2–3 (80 MW). O modelo é linear (fluxo CC, sem perdas) e o simplex é feito passo a passo.

![Região viável e caminho do simplex](artigo/figuras/regiao_viavel.png)

## Modelo

Com $`G_3 = 100 - G_1 - G_2`$, minimizar o custo equivale a maximizar a economia em relação ao diesel:

```math
\begin{aligned}
\max\ & z = 700\,G_1 + 500\,G_2 \\
\text{s.a.}\ & G_1 + G_2 \le 100 \\
& 9\,G_1 + G_2 \le 612 \\
& G_1 + 2\,G_2 \le 170 \\
& G_1, G_2 \ge 0
\end{aligned}
```

## Resultado

O simplex chega ao ótimo em dois pivôs: **G1 = 64 MW, G2 = 36 MW, G3 = 0**, com custo de **R$ 137.200/h**. O congestionamento da linha 1–3 custa R$ 7.200/h.

## Arquivos

- [Artigo em PDF](artigo/metodo-simplex.pdf) e [fonte LaTeX](artigo/metodo-simplex.tex)
- `data/`: `usinas.csv`, `linhas.csv` e `cargas.csv`
- `src/simplex.py`: simplex de tableau com frações exatas

```
python src/simplex.py
```

Anterior: [despacho econômico](../01-despacho-economico) · Próximo: [dualidade](../03-dualidade)
