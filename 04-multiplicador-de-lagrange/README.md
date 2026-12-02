# 04 · Multiplicador de Lagrange

Três produtos dividem um armazém de 1.000 m². Os lotes econômicos calculados em separado ocupam 1.600 m². Como repartir o espaço?

![Armazém e dados dos produtos](artigo/figuras/armazem.png)

## Modelo

```math
\min \sum_i \left(\frac{D_i S_i}{Q_i} + \frac{h_i Q_i}{2}\right) \quad \text{s.a.} \quad \sum_i a_i Q_i \le W
```

A condição de ótimo do lagrangiano dá o lote em função de $`\lambda`$, encontrado por bisseção:

```math
Q_i(\lambda) = \sqrt{\frac{2 D_i S_i}{h_i + 2\lambda a_i}}
```

## Resultado

| Política | Espaço | Custo anual |
|---|---:|---:|
| Lote econômico de cada produto | 1.600 m² (não cabe) | R$ 20.000,00 |
| Corte proporcional | 1.000 m² | R$ 22.250,00 |
| **Ótimo com Lagrange** | **1.000 m²** | **R$ 21.761,82** |

$`\lambda`$ = R$ 7,81 por m² ao ano: é quanto o custo cai com 1 m² a mais de armazém.

## Arquivos

- [Artigo em PDF](artigo/lagrange.pdf) e [fonte LaTeX](artigo/lagrange.tex)
- `data/`: `produtos.csv` e `armazem.csv`
- `src/estoque_lagrange.py`

```
python src/estoque_lagrange.py
```

Anterior: [dualidade](../03-dualidade) · Próximo: [programação inteira](../05-programacao-inteira)
