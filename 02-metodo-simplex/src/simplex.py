"""Método simplex de tableau, em frações exatas, aplicado ao despacho de 3 barras com linhas limitadas.

G3 = carga - G1 - G2 sai do problema, e sobram duas variáveis (G1 e G2).
Maximiza a economia em relação a atender tudo com G3 (diesel).
Python puro. Roda com: python simplex.py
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


def divisao(b12, b13, b23):
    """Fração de 1 MW que vai da barra 1 (e da barra 2) até a barra 3 por cada linha de chegada.
    A potência se divide na proporção inversa da dificuldade (1/b) de cada caminho."""
    d12, d13, d23 = 1 / Fraction(b12), 1 / Fraction(b13), 1 / Fraction(b23)
    s = d12 + d13 + d23
    return {(1, 3): [(d12 + d23) / s, d23 / s],      # parte de G1 e de G2 na linha 1-3
            (2, 3): [d13 / s, (d12 + d13) / s]}      # parte de G1 e de G2 na linha 2-3


def montar():
    """Lê os dados e devolve c, A, b do problema: max c·G, A·G <= b, G >= 0."""
    custo = {u["usina"]: int(u["custo_rs_mwh"]) for u in ler("usinas.csv")}
    linha = {(int(x["de"]), int(x["para"])): x for x in ler("linhas.csv")}
    carga = sum(int(x["carga_mw"]) for x in ler("cargas.csv"))
    c = [custo["G3"] - custo["G1"], custo["G3"] - custo["G2"]]        # economia por MW
    A, b = [[1, 1]], [Fraction(carga)]                                # G3 não pode ser negativa
    partes = divisao(*(linha[k]["b_pu"] for k in [(1, 2), (1, 3), (2, 3)]))
    for k, coef in partes.items():                                    # limites das linhas 1-3 e 2-3
        esc = Fraction(lcm(*(v.denominator for v in coef)))           # passa para inteiros sem fator comum
        esc /= gcd(*(int(v * esc) for v in coef))
        A.append([int(v * esc) for v in coef])
        b.append(esc * int(linha[k]["limite_mw"]))
    return c, A, b, carga, custo["G3"]


def simplex(c, A, b, nomes):
    """Maximiza c·x sujeito a A·x <= b e x >= 0 (com b >= 0)."""
    m, n = len(A), len(c)
    folgas = [f"s{i + 1}" for i in range(m)]
    rotulos = nomes + folgas

    # Tableau: cada linha é [A | I | b]; a última é a linha z: [-c | 0 | 0]
    T = [[Fraction(v) for v in A[i]] + [Fraction(int(i == j)) for j in range(m)] + [Fraction(b[i])]
         for i in range(m)]
    T.append([Fraction(-v) for v in c] + [Fraction(0)] * (m + 1))
    base = list(range(n, n + m))  # começa com as folgas na base (origem)

    while True:
        # 1. Quem entra: o coeficiente mais negativo da linha z
        entra = min(range(n + m), key=lambda j: T[-1][j])
        if T[-1][entra] >= 0:
            break  # nenhum negativo: é o ótimo

        # 2. Quem sai: o teste da razão (a primeira restrição a ficar ativa)
        razoes = [(T[i][-1] / T[i][entra], i) for i in range(m) if T[i][entra] > 0]
        if not razoes:
            raise ValueError("problema ilimitado")
        _, sai = min(razoes)

        # 3. Pivô: escalona a coluna de quem entra
        piv = T[sai][entra]
        T[sai] = [v / piv for v in T[sai]]
        for i in range(m + 1):
            if i != sai:
                f = T[i][entra]
                T[i] = [a - f * p for a, p in zip(T[i], T[sai])]
        print(f"pivô: entra {rotulos[entra]}, sai {rotulos[base[sai]]}, z = {float(T[-1][-1]):,.0f}")
        base[sai] = entra

    x = [Fraction(0)] * n
    for i, j in enumerate(base):
        if j < n:
            x[j] = T[i][-1]
    return x, T[-1][-1], T[-1][n:n + m]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    c, A, b, carga, custo_g3 = montar()
    (g1, g2), economia, linha_z = simplex(c, A, b, ["G1", "G2"])
    print(f"G1 = {float(g1):.0f} MW | G2 = {float(g2):.0f} MW | G3 = {float(carga - g1 - g2):.0f} MW")
    print(f"Custo = R$ {float(custo_g3 * carga - economia):,.0f}/h")
    print("Linha z nas folgas:", [float(v) for v in linha_z])
