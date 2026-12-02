"""Despacho econômico do sistema-teste de 9 barras (STB-9), em Python puro.

Modelo: tensão fixa em 1,00 pu em todas as barras, base 100 MVA, fluxo AC de
potência ativa com perdas reais:
    P_ij = g (1 - cos θij) + b sin θij,   perdas = 2 g (1 - cos θij)
com g = r/(r²+x²) e b = x/(r²+x²). Barra 1 é a referência (θ1 = 0) e G1 fecha o balanço.
Custos: G1 = R$ 350/MWh (até 250 MW), G2 = R$ 120/MWh (até 200 MW).

Este arquivo tem duas partes:
  1. O MODELO DA REDE (dados + funções), usado também por analise_stb9.py.
  2. O BLOCO PRINCIPAL (if __name__ == "__main__"), que só roda quando este
     arquivo é executado diretamente e imprime os resultados [1] a [8].
"""
import csv
import sys
from math import sin, cos, hypot   # só biblioteca padrão (nada a instalar)
from pathlib import Path


# =============================================================================
# PARTE 1 - DADOS DO SISTEMA
# =============================================================================

DATA = Path(__file__).resolve().parent.parent / "data"


def ler(nome):
    with open(DATA / nome, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


BASE = 100.0                     # potência base do sistema [MVA]

# Custo [R$/MWh] e capacidade máxima [MW] de G1 (barra 1) e G2 (barra 2)
GER = {g["gerador"]: g for g in ler("geradores.csv")}
C1, C2 = float(GER["G1"]["custo_rs_mwh"]), float(GER["G2"]["custo_rs_mwh"])
G1MAX, G2MAX = float(GER["G1"]["pmax_mw"]), float(GER["G2"]["pmax_mw"])

# Carga ativa em cada barra [MW]  (barra: carga). Total = 325 MW.
CARGA = {int(b["barra"]): int(b["carga_mw"]) for b in ler("barras.csv") if int(b["carga_mw"])}

# Ramos da rede, um por tupla:
#   (barra de, barra para, r [%], x [%], Bsh total [Mvar], limite [MVA])
# r e x estão em % na base de 100 MVA; Bsh é a susceptância shunt total da linha.
# Os ramos 1-3 e 2-4 são os transformadores dos geradores (r = 0, sem shunt).
# Dados do caso base do STB-9 para o Anarede (CEPEL).
LIN = [(int(x["de"]), int(x["para"]), float(x["r_pct"]), float(x["x_pct"]), float(x["bsh_mvar"]), int(x["limite_mva"]))
       for x in ler("ramos.csv")]
NB = 9                           # número de barras


# =============================================================================
# PARTE 1 - FUNÇÕES DO MODELO
# =============================================================================

def params(lin):
    """Converte cada ramo de (r%, x%, Bsh Mvar) para (g, b, Bsh) em pu.

    A admitância série é y = 1/(r + jx) = g - jb, com
        g = r / (r² + x²)   (condutância: é ela que gera as perdas)
        b = x / (r² + x²)   (susceptância: é ela que "carrega" o fluxo)
    """
    out = []
    for de, pa, r, x, bsh, lim in lin:
        r, x = r / 100, x / 100              # % -> pu
        z2 = r * r + x * x                   # |z|² = r² + x²
        out.append((de, pa, r / z2, x / z2, bsh / BASE, lim))
    return out


def fluxo(lin, th):
    """Fluxos em cada ramo para um vetor de ângulos th (em rad), com |V| = 1 pu.

    Com as duas tensões iguais a 1 pu, as equações gerais do fluxo AC ficam:
        P_ij = g(1 - cos θij) + b sin θij        (potência ativa que sai de i)
        P_ji = g(1 - cos θij) - b sin θij        (potência ativa que sai de j)
        Q_ij = b(1 - cos θij) - g sin θij - Bsh/2
        Q_ji = b(1 - cos θij) + g sin θij - Bsh/2
    A soma P_ij + P_ji = 2g(1 - cos θij) é a perda ativa do ramo.
    Devolve (P_ij, P_ji, Q_ij, Q_ji) em MW/Mvar para cada ramo.
    """
    res = []
    for de, pa, g, b, bsh, _ in lin:
        t = th[de] - th[pa]                  # abertura angular θij
        pij = g * (1 - cos(t)) + b * sin(t)
        pji = g * (1 - cos(t)) - b * sin(t)
        qij = b * (1 - cos(t)) - g * sin(t) - bsh / 2
        qji = b * (1 - cos(t)) + g * sin(t) - bsh / 2
        res.append((pij * BASE, pji * BASE, qij * BASE, qji * BASE))   # pu -> MW/Mvar
    return res


def injecao(lin, th):
    """Potência ativa líquida injetada em cada barra [MW] = soma dos fluxos que saem dela.

    O índice da lista é o número da barra (p[0] não é usado).
    """
    p = [0.0] * (NB + 1)
    for (de, pa, *_), (pij, pji, _, _) in zip(lin, fluxo(lin, th)):
        p[de] += pij                         # o que sai da barra "de"
        p[pa] += pji                         # o que sai da barra "para"
    return p


def resolver(a, bvec):
    """Resolve o sistema linear A·x = b por eliminação de Gauss com pivoteamento parcial.

    Escrito à mão para não depender de numpy.
    """
    n = len(bvec)
    M = [row[:] + [bvec[i]] for i, row in enumerate(a)]      # matriz aumentada [A | b]
    # Eliminação: zera tudo abaixo da diagonal, coluna por coluna
    for k in range(n):
        piv = max(range(k, n), key=lambda i: abs(M[i][k]))   # linha com maior pivô (estabilidade)
        M[k], M[piv] = M[piv], M[k]
        for i in range(k + 1, n):
            f = M[i][k] / M[k][k]
            for j in range(k, n + 1):
                M[i][j] -= f * M[k][j]
    # Substituição regressiva: resolve de baixo para cima
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


def fluxo_potencia(g2, carga=CARGA, lin_raw=LIN):
    """Fluxo de potência AC por Newton-Raphson para uma geração G2 dada.

    Incógnitas: os ângulos θ2..θ9 (θ1 = 0 é a referência).
    Equações:   para cada barra 2..9, P calculada (pelos ângulos) = P especificada.
    A barra 1 fica livre: o que ela injetar no fim é a geração de G1,
    que assim cobre o resto da carga e as perdas (barra de folga, ou "slack").

    Parâmetros opcionais permitem trocar a carga (análise de sensibilidade)
    e a lista de ramos (contingências N-1, tirando um ramo da lista).
    Devolve um dicionário com g1, g2, perdas, custo, ângulos e fluxos.
    """
    lin = params(lin_raw)

    # Potência especificada em cada barra: geração - carga [MW]
    esp = [0.0] * (NB + 1)
    esp[2] = g2                              # G2 está na barra 2
    for k, v in carga.items():
        esp[k] -= v

    th = [0.0] * (NB + 1)                    # chute inicial: todos os ângulos = 0 ("flat start")
    barras = list(range(2, NB + 1))          # barras com ângulo incógnito

    for _ in range(30):                      # no máximo 30 iterações
        # 1) Resíduo (mismatch): quanto a P calculada difere da especificada
        p = injecao(lin, th)
        mis = [p[i] - esp[i] for i in barras]
        if max(abs(m) for m in mis) < 1e-9:  # convergiu (erro < 1e-9 MW)
            break

        # 2) Jacobiano J[i][j] = ∂P_i/∂θ_j, por diferenças finitas:
        #    perturba um ângulo de h e mede quanto cada injeção muda
        J = []
        h = 1e-7
        for i in barras:
            J.append([0.0] * len(barras))
        for c, j in enumerate(barras):
            th[j] += h
            p2 = injecao(lin, th)
            th[j] -= h
            for r, i in enumerate(barras):
                J[r][c] = (p2[i] - p[i]) / h

        # 3) Passo de Newton: J·Δθ = -mismatch, depois θ <- θ + Δθ
        dx = resolver(J, [-m for m in mis])
        for c, j in enumerate(barras):
            th[j] += dx[c]
    else:
        # o "else" de um for só roda se o laço terminou sem "break"
        raise RuntimeError("fluxo não convergiu")

    # Resultados com os ângulos convergidos
    p = injecao(lin, th)
    g1 = p[1] + carga.get(1, 0)             # injeção na barra 1 + carga local = geração de G1
    fl = fluxo(lin, th)
    perdas = g1 + g2 - sum(carga.values())   # balanço: geração total - carga total
    return dict(g1=g1, g2=g2, perdas=perdas, custo=C1 * g1 + C2 * g2, th=th, fluxos=fl, lin=lin)


def carregamentos(r):
    """Carregamento de cada ramo a partir do resultado de fluxo_potencia.

    S = √(P² + Q²) é calculado nas duas pontas e fica o maior (pior caso).
    Devolve, por ramo: (de, para, P na barra de, perdas, S, limite, carregamento %).
    """
    out = []
    for (de, pa, *_, lim), (pij, pji, qij, qji) in zip(r["lin"], r["fluxos"]):
        s = max(hypot(pij, qij), hypot(pji, qji))        # hypot(a, b) = √(a² + b²)
        out.append((de, pa, pij, pij + pji, s, lim, 100 * s / lim))
    return out


def lin_txt(x):
    """Formata um número no padrão brasileiro: 69048.23 -> '69.048,23'."""
    return f"{x:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# =============================================================================
# PARTE 2 - BLOCO PRINCIPAL (roda com: python despacho_stb9.py)
# =============================================================================

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    carga_total = sum(CARGA.values())
    print(f"Carga total: {carga_total} MW\n")

    # [1] Despacho sem perdas (ordem de mérito)
    #     Ignorando a rede: o gerador mais barato (G2) vai ao limite e G1 completa.
    #     Serve de referência para medir quanto as perdas custam.
    g2 = min(G2MAX, carga_total)
    g1 = carga_total - g2
    print(f"[1] Sem perdas (mérito): G1 = {g1:.1f} MW, G2 = {g2:.1f} MW, custo = R$ {lin_txt(C1*g1 + C2*g2)}/h")

    # [2] Varredura de G2 com perdas reais
    #     Roda o fluxo para G2 = 0, 25, ..., 200 MW e mostra G1, perdas e custo.
    #     Mostra que o custo cai sempre que G2 aumenta, logo o ótimo é G2 no limite.
    print("\n[2] Varredura de G2 com fluxo AC (V = 1 pu):")
    print("   G2 [MW]   G1 [MW]   Perdas [MW]   Custo [R$/h]")
    melhor_perda = None
    for g2 in range(0, 201, 25):
        r = fluxo_potencia(g2)
        print(f"   {g2:6.0f}   {r['g1']:7.2f}   {r['perdas']:10.3f}   {lin_txt(r['custo']):>12}")

    #     Ponto de mínimas perdas: busca por seção áurea em G2 no intervalo [0, 200].
    #     A cada passo o intervalo encolhe pelo fator 0,618, descartando o lado
    #     onde as perdas são maiores. 80 passos dão precisão muito além do necessário.
    a, b = 0.0, G2MAX
    phi = (5 ** 0.5 - 1) / 2                 # razão áurea ≈ 0,618
    for _ in range(80):
        c, d = b - phi * (b - a), a + phi * (b - a)
        if fluxo_potencia(c)["perdas"] < fluxo_potencia(d)["perdas"]:
            b = d
        else:
            a = c
    rmin = fluxo_potencia((a + b) / 2)

    # [3] Ótimo econômico com perdas: G2 no limite de 200 MW (confirmado pela varredura)
    ot = fluxo_potencia(G2MAX)
    #     Sensibilidade dG1/dG2: quanto G1 varia quando G2 sobe 1 MW (≈ -0,995,
    #     ou seja, G1 cai um pouco menos que 1 MW por causa das perdas).
    #     Calculada por diferença finita, reduzindo G2 em d.
    d = 1e-4
    dg1_dg2 = (fluxo_potencia(G2MAX - d)["g1"] - ot["g1"]) / d * -1
    print(f"\n[3] Ótimo econômico com perdas: G1 = {ot['g1']:.2f} MW, G2 = {ot['g2']:.2f} MW, "
          f"perdas = {ot['perdas']:.2f} MW, custo = R$ {lin_txt(ot['custo'])}/h")
    #     Custo incremental de +1 MW em G2 = C2 + C1·dG1/dG2 (negativo = vale a pena aumentar G2)
    print(f"    dG1/dG2 = {dg1_dg2:.4f}  -> +1 MW em G2 muda o custo em R$ {C2 + C1*dg1_dg2:.2f}/h")
    #     Fator de penalidade de G2: PF2 = 1 / (-dG1/dG2). Condição de ótimo: C2·PF2 < λ = C1
    print(f"    Fator de penalidade de G2 (relativo a G1): {1/(-dg1_dg2):.4f}")
    print(f"    Valor de 1 MW a mais de capacidade em G2: R$ {-(C2 + C1*dg1_dg2):.2f}/h")

    # [4] Mínimas perdas (calculado acima) e [5] caso base do Anarede (G2 = 150 MW),
    #     usado para validar o modelo da rede.
    print(f"\n[4] Mínimas perdas: G1 = {rmin['g1']:.2f} MW, G2 = {rmin['g2']:.2f} MW, "
          f"perdas = {rmin['perdas']:.3f} MW, custo = R$ {lin_txt(rmin['custo'])}/h")
    base = fluxo_potencia(150)
    print(f"[5] Caso base do Anarede (G2 = 150): G1 = {base['g1']:.2f} MW, perdas = {base['perdas']:.2f} MW, "
          f"custo = R$ {lin_txt(base['custo'])}/h")

    # [6] Carregamento de cada ramo no ponto ótimo (S em MVA e % do limite)
    print("\n[6] Carregamento no ótimo econômico:")
    print("   Linha    P_de [MW]   Perdas [MW]   S [MVA]   Lim   Carreg.")
    for de, pa, p, perd, s, lim, pc in carregamentos(ot):
        print(f"   {de}-{pa}    {p:9.2f}   {perd:10.3f}   {s:7.2f}   {lim:3d}   {pc:5.1f}%")

    # [7] Custo marginal por barra (CMO nodal)
    #     Acrescenta uma carga pequena d em cada barra k e mede quanto G1 precisa
    #     subir (G2 já está no limite, então G1 é o gerador marginal).
    #     CMO_k = C1 · ∂G1/∂Pcarga_k. Barras "longe" de G1 pagam mais perdas.
    print("\n[7] Custo marginal por barra (+1 MW de carga, G1 marginal):")
    for k in range(1, NB + 1):
        c2 = dict(CARGA)                     # cópia da carga original
        c2[k] = c2.get(k, 0) + d
        dg1 = (fluxo_potencia(G2MAX, c2)["g1"] - ot["g1"]) / d
        print(f"   Barra {k}: R$ {C1*dg1:7.2f}/MWh   (fator de perdas {dg1:.4f})")

    # [8] Contingências N-1 no ponto ótimo
    #     Tira uma linha por vez (os transformadores 1-3 e 2-4 ficam de fora, pois
    #     sem eles o gerador fica isolado), roda o fluxo e mostra o ramo mais carregado.
    print("\n[8] Contingências N-1 (ponto ótimo, sem redespacho):")
    for i, (de, pa, *_) in enumerate(LIN):
        if (de, pa) in [(1, 3), (2, 4)]:
            continue
        sub = LIN[:i] + LIN[i + 1:]          # lista de ramos sem o ramo i
        r = fluxo_potencia(G2MAX, lin_raw=sub)
        pior = max(carregamentos(r), key=lambda t: t[6])
        print(f"   Sai {de}-{pa}: perdas = {r['perdas']:6.2f} MW, maior carregamento {pior[0]}-{pior[1]} = "
              f"{pior[4]:6.1f} MVA ({pior[6]:5.1f}%){'  <-- SOBRECARGA' if pior[6] > 100 else ''}")
