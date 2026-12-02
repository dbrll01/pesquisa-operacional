"""Preços sombra do despacho de 3 barras, conferidos resolvendo o problema de novo.

Usa o mesmo despacho do tema 02 (método simplex). A linha z do tableau final traz os preços
sombra; cada um é conferido com a restrição alterada em 1 MW.
Python puro. Roda com: python sensibilidade.py
"""
import csv
import sys
from fractions import Fraction
from math import gcd, lcm
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def ler(nome):
    with open(DATA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


CUSTO = {u["usina"]: int(u["custo_rs_mwh"]) for u in ler("usinas.csv")}
LINHA = {(int(x["de"]), int(x["para"])): x for x in ler("linhas.csv")}
CARGA = sum(int(x["carga_mw"]) for x in ler("cargas.csv"))
LIM13, LIM23 = (int(LINHA[k]["limite_mw"]) for k in [(1, 3), (2, 3)])


def simplex(c, A, b):
    """Maximiza c·x sujeito a A·x <= b e x >= 0 (com b >= 0).
    Devolve o x ótimo, o z ótimo e a linha z nas folgas (os preços sombra)."""
    m, n = len(A), len(c)
    T = [[Fraction(v) for v in A[i]] + [Fraction(int(i == j)) for j in range(m)] + [Fraction(b[i])]
         for i in range(m)]
    T.append([Fraction(-v) for v in c] + [Fraction(0)] * (m + 1))
    base = list(range(n, n + m))
    while True:
        entra = min(range(n + m), key=lambda j: T[-1][j])
        if T[-1][entra] >= 0:
            break
        _, sai = min((T[i][-1] / T[i][entra], i) for i in range(m) if T[i][entra] > 0)
        piv = T[sai][entra]
        T[sai] = [v / piv for v in T[sai]]
        for i in range(m + 1):
            if i != sai:
                f = T[i][entra]
                T[i] = [a - f * p for a, p in zip(T[i], T[sai])]
        base[sai] = entra
    x = [Fraction(0)] * n
    for i, j in enumerate(base):
        if j < n:
            x[j] = T[i][-1]
    return x, T[-1][-1], T[-1][n:n + m]


def restricoes_das_linhas():
    """Coeficientes inteiros de G1 e G2 nas linhas 1-3 e 2-3, e o fator que multiplica cada limite."""
    d12, d13, d23 = (1 / Fraction(LINHA[k]["b_pu"]) for k in [(1, 2), (1, 3), (2, 3)])
    s = d12 + d13 + d23
    saida = []
    for coef in ([(d12 + d23) / s, d23 / s], [d13 / s, (d12 + d13) / s]):
        esc = Fraction(lcm(*(v.denominator for v in coef)))
        esc /= gcd(*(int(v * esc) for v in coef))
        saida.append(([int(v * esc) for v in coef], esc))
    return saida


(A13, ESC13), (A23, ESC23) = restricoes_das_linhas()   # [9, 1] x 17 e [1, 2] x 17/8


def despacho(carga=CARGA, lim13=LIM13, lim23=LIM23):
    """Devolve G1, G2, G3, o custo (R$/h) e os preços sombra."""
    c = [CUSTO["G3"] - CUSTO["G1"], CUSTO["G3"] - CUSTO["G2"]]      # economia por MW em relação ao diesel
    (g1, g2), economia, precos = simplex(c, [[1, 1], A13, A23], [carga, ESC13 * lim13, ESC23 * lim23])
    return g1, g2, carga - g1 - g2, CUSTO["G3"] * carga - economia, precos


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    g1, g2, g3, base, precos = despacho()
    print(f"Base: G1 = {g1}, G2 = {g2}, G3 = {g3} MW | custo = R$ {base}/h")
    print(f"Preços sombra: {[int(p) for p in precos]}")

    # 1. Conferindo cada preço sombra: resolve de novo com +1 MW
    for nome, mudanca in [(f"linha 1-3 com {LIM13 + 1} MW", dict(lim13=LIM13 + 1)),
                          (f"linha 2-3 com {LIM23 + 1} MW", dict(lim23=LIM23 + 1)),
                          (f"carga de {CARGA + 1} MW", dict(carga=CARGA + 1))]:
        custo = despacho(**mudanca)[3]
        print(f"{nome:20s} custo = R$ {float(custo):9,.2f}/h  variação = {float(custo - base):+,.2f}")

    # 2. Até onde vale o preço da linha 1-3
    for lim in [15, 20, 36, 52, 53, 60]:
        precos = despacho(lim13=lim)[4]
        print(f"linha 1-3 = {lim:2d} MW -> valor de 1 MW a mais: R$ {float(ESC13 * precos[1]):.0f}/h")
