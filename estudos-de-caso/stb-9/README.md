# Estudo de caso · STB-9

Despacho econômico do Sistema-Teste Brasileiro de 9 Barras: duas usinas, oito linhas de 230 kV, dois transformadores e 325 MW de carga.

![Fluxos no despacho ótimo](artigo/figuras/fig_rede.png)

## Modelo

```math
\begin{aligned}
\min\ & 350\,P_{G1} + 120\,P_{G2} \\
\text{s.a.}\ & P_{Gi} - P_{Di} = \sum_{j} P_{ij}(\theta), \quad i = 1,\dots,9 \\
& 0 \le P_{G1} \le 250, \quad 0 \le P_{G2} \le 200 \\
& S_{ij} \le S_{ij}^{\max}
\end{aligned}
```

A rede é representada pelo fluxo de potência AC com tensões fixas em 1,00 pu, resolvido por Newton-Raphson.

## Resultado

| Despacho | G1 [MW] | G2 [MW] | Perdas [MW] | Custo [R$/h] |
|---|---:|---:|---:|---:|
| Sem perdas | 125,00 | 200,00 | – | 67.750,00 |
| **Ótimo econômico** | **128,71** | **200,00** | **3,71** | **69.048,23** |
| Ótimo com segurança N-1 | 129,38 | 199,32 | 3,71 | 69.203,01 |
| Mínimas perdas | 141,10 | 187,58 | 3,68 | 71.894,45 |

O artigo também traz fatores de penalidade, custo marginal por barra, contingências N-1 e sensibilidade ao nível de carga.

## Arquivos

- [Artigo em PDF](artigo/despacho-stb-9.pdf) e [fonte LaTeX](artigo/despacho-stb-9.tex)
- `data/`: `barras.csv`, `geradores.csv` e `ramos.csv`
- `src/despacho_stb9.py`: modelo, despacho ótimo e contingências
- `src/analise_stb9.py`: análise completa; grava `resultados/resultados.json` (cerca de 1 minuto)

```
python src/despacho_stb9.py
python src/analise_stb9.py
```

Dados da rede: CEPEL, Sistema-Teste Brasileiro de 9 Barras (STB-9).
