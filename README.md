# Pesquisa Operacional

Estudos de pesquisa operacional. Cada tema parte de um problema concreto e traz a modelagem, o artigo, os dados e o código em Python.

## Temas

| # | Tema | Problema | Método | Resultado |
|---|---|---|---|---|
| 01 | [Despacho econômico](01-despacho-economico) | Duas usinas atendem uma cidade por linhas com perdas | Programação não linear | R$ 151.193,81/h |
| 02 | [Método simplex](02-metodo-simplex) | Três usinas e linhas com limite de capacidade | Simplex em tableau | R$ 137.200/h |
| 03 | [Dualidade](03-dualidade) | Quanto vale cada restrição do tema 02 | Dual, preços sombra e KKT | R$ 1.525/MWh na cidade |
| 04 | [Multiplicador de Lagrange](04-multiplicador-de-lagrange) | Três produtos dividem um armazém | Lagrange e bisseção | R$ 21.761,82/ano |
| 05 | [Programação inteira](05-programacao-inteira) | Em quais meses fazer pedido | Branch and bound | R$ 2.000 no semestre |
| 06 | [Programação dinâmica](06-programacao-dinamica) | O mesmo problema do 05, mês a mês | Wagner-Whitin (Bellman) | R$ 2.000 no semestre |

## Estudos de caso

| Estudo | Problema | Método | Resultado |
|---|---|---|---|
| [STB-9](estudos-de-caso/stb-9) | Despacho do Sistema-Teste Brasileiro de 9 Barras, com perdas e segurança N-1 | Fluxo de potência AC por Newton-Raphson | R$ 69.048,23/h |

## Organização

```
pesquisa-operacional/
├── 01-despacho-economico/
├── 02-metodo-simplex/
├── 03-dualidade/
├── 04-multiplicador-de-lagrange/
├── 05-programacao-inteira/
├── 06-programacao-dinamica/
└── estudos-de-caso/
    └── stb-9/
```

Todas as pastas seguem o mesmo padrão:

```
tema/
├── README.md     problema, modelo, resultado e como rodar
├── artigo/       PDF, fonte em LaTeX (.tex) e figuras
├── data/         dados de entrada em CSV
└── src/          código em Python
```

## Como rodar

Basta o Python 3 (testado no 3.12). Os códigos usam só a biblioteca padrão e leem os dados da pasta `data/` do próprio tema.

```
python 02-metodo-simplex/src/simplex.py
```

Para testar outro cenário, altere os valores do CSV e rode de novo.

A exceção é `01-despacho-economico/src/despacho_scip.py`, uma versão opcional que usa o solver SCIP (`pip install pyscipopt`).

## Licença

Código sob a licença [MIT](LICENSE). Artigos e figuras sob [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.pt-br).

Autor: Daniel Brasileiro
