# 01 · Despacho econômico

Duas usinas atendem uma cidade de 100 MW por uma rede de três barras. G1 custa R$ 1.300/MWh e G2, R$ 1.500/MWh. Quanto cada uma deve gerar para gastar o mínimo, considerando as perdas nas linhas?

![Rede de três barras](artigo/figuras/rede.png)

## Modelo

Para cada linha $`ij`$, o fluxo e a perda dependem da diferença de ângulo entre as barras:

```math
f_{ij} = b_{ij}\,\mathrm{sen}(\theta_i-\theta_j) \qquad p_{ij} = g_{ij}\,[1-\cos(\theta_i-\theta_j)]
```

O objetivo é minimizar $`1300\,G_1 + 1500\,G_2`$, com balanço de potência em cada barra e limites de linhas e usinas. O seno e o cosseno tornam o problema não linear.

## Resultado

| Modelo | G1 [MW] | G2 [MW] | Perdas [MW] | Custo [R$/h] |
|---|---:|---:|---:|---:|
| Linear, como o modelo calcula | 100,0 | 0,0 | 0,0 | 130.000,00 |
| Linear, aplicado na rede com perdas | 124,9 | 0,0 | 24,9 | 162.400,11 |
| **Não linear** | **56,4** | **51,9** | **8,3** | **151.193,81** |

## Arquivos

- [Artigo em PDF](artigo/despacho-economico.pdf) e [fonte LaTeX](artigo/despacho-economico.tex)
- `data/`: `usinas.csv`, `linhas.csv` e `cargas.csv`
- `src/despacho.py`: Python puro (Newton, varredura e seção áurea)
- `src/despacho_scip.py`: opcional, com o solver SCIP (`pip install pyscipopt`); os dados estão no próprio arquivo

```
python src/despacho.py
```

Próximo tema: [método simplex](../02-metodo-simplex)
