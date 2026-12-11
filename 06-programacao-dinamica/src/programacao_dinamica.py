"""Em quais meses pedir? O mesmo problema do tema 05 (programação inteira), resolvido por programação dinâmica.

Produto C do armazém: custo por pedido S, custo de guardar h por unidade no fim do mês,
espaço para CAP unidades e demanda mensal lida de data/.

Wagner-Whitin: cada pedido cobre um bloco inteiro de meses (j, ..., t). O custo do bloco é
    c(j, t) = S + h · Σ_{k=j}^{t} (k - j) · d_k
e a recursão de Bellman, para frente, é
    F(0) = 0,   F(t) = min_{1 <= j <= t} [ F(j - 1) + c(j, t) ].
Com o armazém, só entram blocos cuja demanda cabe nele (Σ d <= CAP).

Conferência: programação dinâmica com o estoque como estado (vale para qualquer plano,
mesmo os que não cobrem blocos inteiros), em passos de 1 unidade. A mesma função mostra
quando os blocos deixam de bastar: com o fornecedor limitado a um tamanho máximo de pedido.
Python puro, com frações exatas. Roda com: python programacao_dinamica.py
"""
import csv
import json
import sys
from fractions import Fraction as F
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def ler(nome):
    with open(DATA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


PAR = {p["parametro"]: F(p["valor"]) for p in ler("parametros.csv")}
S = PAR["custo_pedido"]                                    # R$ por pedido
H = PAR["custo_guardar"] / 12                              # R$ por unidade guardada de um mês para o outro
CAP = int(PAR["area_armazem"] / PAR["area_unidade"])       # unidades que cabem no armazém
QMAX = int(PAR["limite_fornecedor"])                       # maior pedido que o fornecedor entrega (cenário da seção final)
DEM = [int(d["demanda_un"]) for d in ler("demanda.csv")]   # unidades por mês


def custo_bloco(dem, j, t):
    """Pedido no mês j (1..n) que cobre até o mês t."""
    return S + H * sum((k - j) * dem[k - 1] for k in range(j, t + 1))


def wagner_whitin(dem, cap=None, qmax=None):
    """Devolve F[0..n], escolha[t] = mês do último pedido, e a tabela de blocos."""
    n = len(dem)
    Fv, esc, passos = [F(0)], [None], []
    for t in range(1, n + 1):
        opcoes = []
        for j in range(1, t + 1):
            q = sum(dem[j - 1:t])
            if (cap is not None and q > cap) or (qmax is not None and q > qmax):
                continue
            opcoes.append((Fv[j - 1] + custo_bloco(dem, j, t), j, q))
        best = min(opcoes, key=lambda o: (o[0], o[1]))
        Fv.append(best[0]); esc.append(best[1])
        passos.append(dict(t=t, opcoes=[dict(j=j, q=q, total=float(v), bloco=float(custo_bloco(dem, j, t)))
                                         for v, j, q in opcoes], escolhido=best[1], F=float(best[0])))
    # volta pelo caminho
    plano, t = [], n
    while t > 0:
        j = esc[t]; plano.append((j, t, sum(dem[j - 1:t]))); t = j - 1
    return Fv, plano[::-1], passos


def pd_estoque(dem, cap=CAP, qmax=None):
    """Bellman com estado = estoque no fim do mês. Devolve (custo mínimo, quantidades)."""
    n = len(dem)
    qmax = cap if qmax is None else qmax
    V = {0: (F(0), [])}                 # V[i] = (custo mínimo até aqui, plano) terminando o mês com i unidades
    for t in range(n):
        d, resto, novo = dem[t], sum(dem[t + 1:]), {}
        for i, (v, plano) in V.items():
            for x in range(0, min(cap - i, qmax) + 1):
                fim = i + x - d
                if fim < 0 or fim > resto:
                    continue
                c = v + (S if x > 0 else 0) + H * fim
                if fim not in novo or c < novo[fim][0]:
                    novo[fim] = (c, plano + [x])
        V = novo
    return V[0]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    f = lambda v: f"{float(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    n = len(DEM)
    print("Demanda:", DEM)
    print("\nCusto de cada bloco c(j, t) [R$] (vazio = não cabe no armazém):")
    for j in range(1, n + 1):
        lin = []
        for t in range(1, n + 1):
            if t < j:
                lin.append("      -")
            else:
                q = sum(DEM[j - 1:t])
                lin.append(f"{f(custo_bloco(DEM, j, t)):>9}" + ("*" if q > CAP else " "))
        print(f"  pedido no mês {j}:", " ".join(lin))
    out = {}
    for nome, cap in (("sem_limite", None), ("com_armazem", CAP)):
        Fv, plano, passos = wagner_whitin(DEM, cap)
        print(f"\n[{nome}] F(t):", [f(v) for v in Fv])
        for p in passos:
            print(f"  mês {p['t']}: opções", [(o["j"], f(o["total"])) for o in p["opcoes"]], "-> último pedido no mês", p["escolhido"])
        print("  plano:", [(f"mês {j}", f"cobre até {t}", f"{q} un") for j, t, q in plano], "custo", f(Fv[-1]))
        out[nome] = dict(F=[float(v) for v in Fv], plano=plano, passos=passos)
    narcos = sum(1 for j in range(1, n + 1) for t in range(j, n + 1))
    narcos_cap = sum(1 for j in range(1, n + 1) for t in range(j, n + 1) if sum(DEM[j - 1:t]) <= CAP)
    print(f"\nBlocos avaliados: {narcos} (sem limite), {narcos_cap} cabem no armazém; combinações de meses: {2 ** (n - 1)}")
    for m in (12, 36, 120):
        print(f"  {m} meses: {m * (m + 1) // 2} blocos contra {2 ** (m - 1):,} combinações".replace(",", "."))
    v, xs = pd_estoque(DEM)
    print("\nConferência (PD com o estoque como estado, passo de 1 un):", f(v), xs)
    assert v == F(out["com_armazem"]["F"][-1]).limit_denominator()
    Fq, plano_q, _ = wagner_whitin(DEM, CAP, QMAX)
    vq, xq = pd_estoque(DEM, CAP, QMAX)
    print(f"Fornecedor limitado a {QMAX} un por pedido:")
    print("  só blocos inteiros:", f(Fq[-1]), [(j, t, q) for j, t, q in plano_q])
    print("  estoque como estado:", f(vq), xq)
    out["limite_fornecedor"] = dict(blocos=float(Fq[-1]), plano_blocos=plano_q, estado=float(vq), x_estado=xq)
