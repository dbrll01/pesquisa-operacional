# 06 · Programação dinâmica

O mesmo problema do tema 05: um produto, seis meses de demanda variável e um armazém onde cabem 500 unidades. Em vez de branch and bound, a solução sai mês a mês, reaproveitando o que já foi calculado.

![Armazém, demanda e decisões](artigo/figuras/armazem.png)

## Modelo

Só vale pedir quando o estoque zera (Wagner e Whitin, 1958), então cada pedido cobre um bloco de meses inteiros. O custo de um pedido no mês $j$ que cobre até o mês $t$ e a recursão de Bellman são:

```math
c(j, t) = S + h \sum_{k=j}^{t} (k - j)\, d_k
```

```math
F(0) = 0, \qquad F(t) = \min_{\substack{1 \le j \le t \\ d_j + \cdots + d_t \le 500}} \bigl[ F(j - 1) + c(j, t) \bigr]
```

## Resultado

Dos 21 blocos possíveis, 12 cabem no armazém. O caminho mais curto na rede dos blocos dá o mesmo plano do branch and bound.

![Rede dos blocos e caminho mais curto](artigo/figuras/rede.png)

| Mês $t$ | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---:|---:|---:|---:|---:|---:|
| $F(t)$ [R$] | 500 | 1.000 | 1.125 | 1.625 | 1.750 | **2.000** |
| Último pedido | mês 1 | mês 2 | mês 2 | mês 4 | mês 4 | mês 4 |

O ótimo pede 400, 300 e 500 unidades nos meses 1, 2 e 4, por R$ 2.000. Sem o limite de espaço, seriam dois pedidos (700 e 500 unidades), por R$ 1.875.

Com o fornecedor limitado a 450 unidades por pedido, a propriedade dos blocos falha: só com blocos o melhor custa R$ 2.250, mas a programação dinâmica com o estoque como estado encontra R$ 2.125 (400, 350 e 450 unidades).

## Arquivos

- [Artigo em PDF](artigo/programacao-dinamica.pdf) e [fonte LaTeX](artigo/programacao-dinamica.tex)
- `data/`: `demanda.csv` e `parametros.csv` (inclui o limite do fornecedor)
- `src/programacao_dinamica.py`: Wagner-Whitin, com conferência pela programação dinâmica com o estoque como estado

```
python src/programacao_dinamica.py
```

Anterior: [programação inteira](../05-programacao-inteira)
