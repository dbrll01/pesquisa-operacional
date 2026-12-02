"""Lote econômico com vários produtos e armazém limitado (multiplicador de Lagrange).

Custo anual de cada produto:  K_i(Q) = D_i·S_i/Q + h_i·Q/2
Restrição de espaço:          Σ a_i·Q_i <= W   (pior caso: todos os lotes chegam juntos)
Lagrangiano -> Q_i(λ) = √(2·D_i·S_i / (h_i + 2·λ·a_i)),  λ achado por bisseção.
Python puro. Roda com: python estoque_lagrange.py
"""
import csv
import sys
from math import sqrt
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def ler(nome):
    with open(DATA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


#        nome  D [un/ano]  S [R$/pedido]  h [R$/un·ano]  a [m²/un]
PROD = [(p["produto"], int(p["demanda_un_ano"]), int(p["custo_pedido_rs"]),
         int(p["custo_guardar_rs_un_ano"]), float(p["area_m2_un"])) for p in ler("produtos.csv")]
W = float(ler("armazem.csv")[0]["area_m2"])   # m² de armazém


def custo(p, q):
    _, d, s, h, _ = p
    return d * s / q + h * q / 2


def lote(p, lam):
    _, d, s, h, a = p
    return sqrt(2 * d * s / (h + 2 * lam * a))


def economia_por_m2(p, q):
    """-dK/dQ dividido pelo espaço de 1 unidade: quanto 1 m² a mais nesse produto economiza [R$/ano]."""
    _, d, s, h, a = p
    return (d * s / q ** 2 - h / 2) / a


def acha_lambda(area):
    """Bisseção: o espaço total diminui sempre que λ aumenta."""
    lo, hi = 0.0, 100.0
    for _ in range(200):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if sum(p[4] * lote(p, m) for p in PROD) > area else (lo, m)
    return (lo + hi) / 2


def custo_otimo(area):
    lam = acha_lambda(area)
    return sum(custo(p, lote(p, lam)) for p in PROD)


def mostra(titulo, qs):
    print(f"\n{titulo}")
    tot_c = tot_e = 0
    for p, q in zip(PROD, qs):
        c, e = custo(p, q), p[4] * q
        tot_c += c
        tot_e += e
        print(f"  {p[0]}: Q = {q:8.2f} un  espaço = {e:7.1f} m²  custo = R$ {c:9.2f}  "
              f"pedidos/ano = {p[1]/q:5.2f}  economia/m² = R$ {economia_por_m2(p, q):6.2f}")
    print(f"  Total: espaço = {tot_e:.1f} m², custo = R$ {tot_c:.2f}/ano")
    return tot_c


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    eoq = [lote(p, 0) for p in PROD]
    c0 = mostra("1) EOQ de cada produto, sem olhar o armazém", eoq)

    f = W / sum(p[4] * q for p, q in zip(PROD, eoq))
    c1 = mostra(f"2) Corte proporcional (todos × {f:.4f})", [q * f for q in eoq])

    lam = acha_lambda(W)
    c2 = mostra(f"3) Ótimo com Lagrange: λ = {lam:.4f} R$/m²·ano", [lote(p, lam) for p in PROD])

    print(f"\nCusto extra do armazém (ótimo - EOQ): R$ {c2 - c0:.2f}/ano")
    print(f"Corte proporcional custa R$ {c1 - c2:.2f}/ano a mais que o ótimo")

    # Conferência de λ: resolver de novo com 1 m² a mais
    print(f"Conferência: custo({W + 1:.0f} m²) - custo({W:.0f} m²) = R$ {custo_otimo(W + 1) - custo_otimo(W):.4f}/ano")
    for area in [600, 800, 1000, 1200, 1400, 1600]:
        print(f"  W = {area} m²: custo = R$ {custo_otimo(area):9.2f}  λ = {acha_lambda(area):.3f}")
