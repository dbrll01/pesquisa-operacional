"""Despacho econômico de 3 barras: modelo não linear (com perdas) e modelo linear (fluxo CC).

Modelo não linear, com a barra 1 como referência (θ1 = 0) e 1 pu = 100 MW:
    f_ij = b_ij · sen(θi - θj)            fluxo na linha
    p_ij = g_ij · [1 - cos(θi - θj)]      perda atribuída a cada ponta da linha
Para cada valor de G2, o método de Newton resolve os ângulos e G1 fecha o balanço.
O custo vira uma função só de G2, minimizada por varredura e seção áurea.
Python puro. Roda com: python despacho.py
"""
import csv
import sys
from math import sin, cos, degrees
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
BASE = 100.0   # MW por pu


def ler(nome):
    with open(DATA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


USINAS = {int(u["barra"]): u for u in ler("usinas.csv")}
CUSTO = {b: float(u["custo_rs_mwh"]) for b, u in USINAS.items()}
PMAX = {b: float(u["pmax_mw"]) / BASE for b, u in USINAS.items()}
LINHAS = [(int(x["de"]), int(x["para"]), float(x["b_pu"]), float(x["g_pu"]), float(x["limite_mw"]) / BASE)
          for x in ler("linhas.csv")]
CARGA = {int(c["barra"]): float(c["carga_mw"]) / BASE for c in ler("cargas.csv")}


def injecoes(th):
    """Potência que sai de cada barra para a rede [pu], com as perdas repartidas entre as pontas."""
    p = {1: 0.0, 2: 0.0, 3: 0.0}
    for i, j, b, g, _ in LINHAS:
        f, perda = b * sin(th[i] - th[j]), g * (1 - cos(th[i] - th[j]))
        p[i] += f + perda
        p[j] += -f + perda
    return p


def rede(g2):
    """Fluxo de potência para um G2 dado [pu]. Devolve geração, perdas, fluxos, ângulos e custo."""
    esp = {2: g2 - CARGA.get(2, 0.0), 3: -CARGA.get(3, 0.0)}
    th, h = {1: 0.0, 2: 0.0, 3: 0.0}, 1e-7
    for _ in range(50):
        p = injecoes(th)
        r2, r3 = p[2] - esp[2], p[3] - esp[3]
        if max(abs(r2), abs(r3)) < 1e-12:
            break
        pa, pb = injecoes({**th, 2: th[2] + h}), injecoes({**th, 3: th[3] + h})
        a, b = (pa[2] - p[2]) / h, (pb[2] - p[2]) / h          # jacobiano 2 x 2
        c, d = (pa[3] - p[3]) / h, (pb[3] - p[3]) / h
        det = a * d - b * c
        th[2] -= (d * r2 - b * r3) / det
        th[3] -= (a * r3 - c * r2) / det
    else:
        raise RuntimeError("o fluxo de potência não convergiu")
    g1 = injecoes(th)[1] + CARGA.get(1, 0.0)
    fluxos = {(i, j): b * sin(th[i] - th[j]) for i, j, b, _, _ in LINHAS}
    return dict(g1=g1, g2=g2, perdas=g1 + g2 - sum(CARGA.values()), fluxos=fluxos, th=th,
                custo=BASE * (CUSTO[1] * g1 + CUSTO[2] * g2))


def viavel(r):
    return (0 <= r["g1"] <= PMAX[1] and 0 <= r["g2"] <= PMAX[2]
            and all(abs(r["fluxos"][i, j]) <= lim for i, j, _, _, lim in LINHAS))


def otimo_nao_linear():
    """Varredura de G2 em passos de 1 MW e refino por seção áurea em volta do melhor ponto."""
    pontos = [r for r in (rede(k / BASE) for k in range(0, 101)) if viavel(r)]
    g = min(pontos, key=lambda r: r["custo"])["g2"]
    a, b, phi = max(0.0, g - 0.01), g + 0.01, (5 ** 0.5 - 1) / 2
    for _ in range(60):
        c, d = b - phi * (b - a), a + phi * (b - a)
        if rede(c)["custo"] < rede(d)["custo"]:
            b = d
        else:
            a = c
    r = rede((a + b) / 2)
    assert viavel(r)
    return r


def otimo_linear():
    """Fluxo CC sem perdas: seno vira ângulo. Com uma só variável livre (G2), o ótimo fica num extremo."""
    b = {(i, j): bij for i, j, bij, _, _ in LINHAS}
    total = sum(CARGA.values())

    def cc(g2):
        # B·θ = P para as barras 2 e 3, com θ1 = 0
        p2, p3 = g2 - CARGA.get(2, 0.0), -CARGA.get(3, 0.0)
        a, d, c = b[1, 2] + b[2, 3], b[1, 3] + b[2, 3], -b[2, 3]
        det = a * d - c * c
        th = {1: 0.0, 2: (d * p2 - c * p3) / det, 3: (a * p3 - c * p2) / det}
        g1 = total - g2
        return dict(g1=g1, g2=g2, perdas=0.0, th=th, custo=BASE * (CUSTO[1] * g1 + CUSTO[2] * g2),
                    fluxos={(i, j): bij * (th[i] - th[j]) for (i, j), bij in b.items()})
    return min((r for r in (cc(0.0), cc(min(total, PMAX[2]))) if viavel(r)), key=lambda r: r["custo"])


def mostra(titulo, r):
    print(f"\n{titulo}")
    print(f"  G1 = {r['g1'] * BASE:6.1f} MW | G2 = {r['g2'] * BASE:5.1f} MW | perdas = {r['perdas'] * BASE:4.1f} MW")
    print("  fluxos:", " | ".join(f"{i}-{j} = {f * BASE:.1f} MW" for (i, j), f in r["fluxos"].items()))
    print(f"  ângulos: θ2 = {degrees(r['th'][2]):.2f}° | θ3 = {degrees(r['th'][3]):.2f}°")
    print(f"  custo = R$ {r['custo']:,.2f}/h")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    linear = otimo_linear()
    real = rede(linear["g2"])
    nl = otimo_nao_linear()
    mostra("Modelo linear (fluxo CC), como o modelo calcula", linear)
    mostra("Despacho linear aplicado na rede com perdas", real)
    mostra("Modelo não linear (ótimo)", nl)
    dif = real["custo"] - nl["custo"]
    print(f"\nNa rede com perdas, o ótimo não linear custa R$ {dif:,.2f}/h a menos ({100 * dif / real['custo']:.1f}%).")
