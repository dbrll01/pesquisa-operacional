"""Em quais meses pedir? Programação inteira mista resolvida por branch and bound.

Produto C do armazém do tema 04 (multiplicador de Lagrange), agora com demanda mensal:
    min  Σ S·y_t + h·I_t
    s.a. I_t = I_{t-1} + x_t - d_t        (balanço do estoque, I_0 = 0)
         I_{t-1} + x_t <= CAP             (espaço: 1.000 m² / 2 m² por unidade)
         x_t <= M_t·y_t,  y_t em {0, 1}   (só recebe se fizer pedido)
Python puro, com frações exatas. O resultado é conferido testando todas as combinações.
Roda com: python lotes.py
"""
import csv
import sys
from fractions import Fraction as F
from itertools import product
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def ler(nome):
    with open(DATA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

PAR = {p["parametro"]: F(p["valor"]) for p in ler("parametros.csv")}
S = PAR["custo_pedido"]                                    # R$ por pedido
H = PAR["custo_guardar"] / 12                              # R$ por unidade guardada de um mês para o outro
CAP = int(PAR["area_armazem"] / PAR["area_unidade"])       # unidades que cabem no armazém
LOTE = int(PAR["lote_fixo"])                               # lote econômico do tema 04
DEM = [int(d["demanda_un"]) for d in ler("demanda.csv")]   # unidades por mês

def simplex(c, A, b):
    """min c·x, A·x <= b, x >= 0 (duas fases, regra de Bland). Devolve (valor, x) ou None se inviável."""
    m, n = len(A), len(c)
    neg = [i for i in range(m) if b[i] < 0]
    N = n + m + len(neg)
    T, base = [], []
    for i in range(m):
        s = -1 if b[i] < 0 else 1
        lin = [F(s * v) for v in A[i]] + [F(0)] * (m + len(neg)) + [F(s * b[i])]
        lin[n + i] = F(s)
        if s < 0:
            j = n + m + neg.index(i); lin[j] = F(1); base.append(j)
        else:
            base.append(n + i)
        T.append(lin)

    def otimiza(custo, permitidas):
        while True:
            red = [custo[j] - sum(custo[base[i]] * T[i][j] for i in range(m)) for j in range(permitidas)]
            e = next((j for j in range(permitidas) if red[j] < 0), None)
            if e is None:
                return sum(custo[base[i]] * T[i][-1] for i in range(m))
            r = min((i for i in range(m) if T[i][e] > 0), key=lambda i: (T[i][-1] / T[i][e], base[i]))
            p = T[r][e]
            T[r] = [v / p for v in T[r]]
            for i in range(m):
                if i != r and T[i][e] != 0:
                    f = T[i][e]
                    T[i] = [v - f * w for v, w in zip(T[i], T[r])]
            base[r] = e

    if neg:
        if otimiza([F(0)] * (n + m) + [F(1)] * len(neg), N) > 0:
            return None
        for i in range(m):                      # tira da base artificiais que ficaram em zero
            if base[i] >= n + m:
                e = next((j for j in range(n + m) if T[i][j] != 0), None)
                if e is None:
                    continue
                p = T[i][e]
                T[i] = [v / p for v in T[i]]
                for k in range(m):
                    if k != i and T[k][e] != 0:
                        f = T[k][e]
                        T[k] = [v - f * w for v, w in zip(T[k], T[i])]
                base[i] = e
    v = otimiza([F(x) for x in c] + [F(0)] * (m + len(neg)), n + m)
    x = [F(0)] * n
    for i in range(m):
        if base[i] < n:
            x[base[i]] = T[i][-1]
    return v, x


def relaxacao(dem, fixos, cap=CAP):
    """PL com 0 <= y_t <= 1; fixos = {mês: 0 ou 1}. Variáveis: x_1..x_n, y_1..y_n."""
    n = len(dem)
    M = [min(cap, sum(dem[t:])) for t in range(n)]
    A, b = [], []
    for t in range(n):
        ac = [1 if j <= t else 0 for j in range(n)]
        A.append([-v for v in ac] + [0] * n); b.append(-sum(dem[:t + 1]))        # I_t >= 0
        A.append(ac + [0] * n); b.append(sum(dem[:t]) + cap)                     # espaço
        l = [0] * (2 * n); l[t] = 1; l[n + t] = -M[t]; A.append(l); b.append(0)  # x <= M y
        l = [0] * (2 * n); l[n + t] = 1; A.append(l); b.append(fixos.get(t, 1))  # y <= 1 (ou 0)
        if fixos.get(t) == 1:
            l = [0] * (2 * n); l[n + t] = -1; A.append(l); b.append(-1)          # y >= 1
    c = [H * (n - t) for t in range(n)] + [S] * n
    r = simplex(c, A, b)
    if r is None:
        return None
    const = H * sum(sum(dem[:t + 1]) for t in range(n))
    return r[0] - const, r[1][:n], r[1][n:]


def branch_and_bound(dem, cap=CAP):
    """Melhor limite primeiro; ramifica no y mais próximo de 1/2. Devolve (custo, x, y, nós na ordem visitada)."""
    melhor, nos = (None, None, None), []
    r = relaxacao(dem, {0: 1}, cap)             # estoque inicial zero: o mês 1 sempre tem pedido
    fila = [(r[0], 0, {0: 1}, None, r)]
    cont = 1
    while fila:
        fila.sort(key=lambda k: (k[0], k[1]))
        z, _, fix, pai, r = fila.pop(0)
        no = dict(id=len(nos), pai=pai, fix=dict(fix), z=z, x=r[1], y=r[2])
        nos.append(no)
        if melhor[0] is not None and z >= melhor[0]:
            no["fim"] = "limite"; continue
        frac = [t for t in range(len(dem)) if r[2][t].denominator != 1]
        if not frac:
            no["fim"] = "inteira"; melhor = (z, r[1], r[2]); continue
        t = min(frac, key=lambda k: (abs(r[2][k] - F(1, 2)), k))
        no["ramo"] = t
        for v in (0, 1):
            f2 = dict(fix); f2[t] = v
            r2 = relaxacao(dem, f2, cap)
            if r2 is None:
                nos.append(dict(id=len(nos), pai=no["id"], fix=f2, z=None, fim="inviavel"))
            else:
                fila.append((r2[0], cont, f2, no["id"], r2)); cont += 1
    return melhor + (nos,)


def custo_plano(dem, y, cap=CAP):
    """Para meses de pedido dados, cada pedido cobre exatamente até o próximo. None se não couber."""
    n = len(dem)
    tot, x = F(0), [0] * n
    if not y[0]:
        return None
    ped = [t for t in range(n) if y[t]] + [n]
    for a, b in zip(ped, ped[1:]):
        x[a] = sum(dem[a:b])
        if x[a] > cap:
            return None
        tot += S + H * sum((k - a) * dem[k] for k in range(a, b))
    return tot, x


def todas(dem, cap=CAP):
    r = [(custo_plano(dem, (1,) + y, cap), (1,) + y) for y in product((0, 1), repeat=len(dem) - 1)]
    return sorted(((c[0], y, c[1]) for c, y in r if c), key=lambda k: k[0])


def regra_lote_fixo(dem, q):
    """Pede sempre q unidades, só quando o estoque não cobre o mês."""
    est, custo, ped = 0, F(0), []
    for t, d in enumerate(dem):
        if est < d:
            est += q; custo += S; ped.append(t + 1)
            if est < d or est > CAP:
                return None
        est -= d; custo += H * est
    return custo, ped, est


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    f = lambda v: f"{float(v):.2f}"
    print("Demanda:", DEM, "total", sum(DEM))
    print("Pedir todo mês:", f(len(DEM) * S))
    print(f"Lote fixo de {LOTE}:", f(regra_lote_fixo(DEM, LOTE)[0]), "pedidos nos meses", regra_lote_fixo(DEM, LOTE)[1])
    z, x, y, nos = branch_and_bound(DEM)
    print("\nBranch and bound:")
    for k in nos:
        fx = {t + 1: v for t, v in k["fix"].items() if t}
        print(f"  nó {k['id']} (pai {k['pai']}) fixos {fx} z = {f(k['z']) if k['z'] is not None else 'inviável'}",
              "y =", [f(v) for v in k.get("y", [])], "x =", [f(v) for v in k.get("x", [])],
              k.get("fim", f"ramifica no mês {k.get('ramo', -1) + 1}"))
    print("Ótimo:", f(z), [int(v) for v in x], [int(v) for v in y])
    t = todas(DEM)
    print("\nConferência por enumeração:", len(t), "planos viáveis de", 2 ** (len(DEM) - 1))
    for c, yy, xx in t[:4]:
        print("  ", f(c), yy, xx)
    print("Sem limite de espaço:", [(f(c), yy, xx) for c, yy, xx in todas(DEM, 10 ** 6)[:2]])
    assert z == t[0][0]
    print("\nCusto ótimo conforme o espaço (só onde muda):")
    ant = None
    for c in range(max(DEM), 801):
        zc = todas(DEM, c)[0]
        if zc[0] != ant:
            print(f"  a partir de {c * PAR['area_unidade']} m² ({c} un): R$ {f(zc[0])}")
        ant = zc[0]
