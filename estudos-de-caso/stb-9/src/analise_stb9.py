"""Análise completa do despacho do STB-9. Gera resultados/resultados.json com todos os números do artigo.

Usa o modelo de despacho_stb9.py (fluxo de potência AC com |V| = 1 pu) e faz:
  1. Ótimo econômico, ângulos e carregamento dos ramos
  2. Fator de penalidade de G2
  3. Varredura de G2 (0 a 200 MW)
  4. Despacho de mínimas perdas, caso base do Anarede e despacho sem perdas
  5. Custo marginal por barra
  6. Contingências N-1 e despacho seguro
  7. Sensibilidade ao nível de carga
  8. Carga máxima com despacho N-1 seguro
Roda com: python analise_stb9.py
"""
import json
import sys
from math import degrees
from pathlib import Path
from despacho_stb9 import (LIN, CARGA, C1, C2, G1MAX, G2MAX, fluxo_potencia, carregamentos)

TRAFOS = [(1, 3), (2, 4)]   # transformadores dos geradores: não entram no N-1
D = 1e-4                    # perturbação [MW] usada nas derivadas por diferença finita


# =============================================================================
# FUNÇÕES AUXILIARES
# =============================================================================

def n1(g2, carga=CARGA):
    """Análise de contingências N-1 para um despacho G2 e uma carga.

    Tira cada linha uma por vez (transformadores ficam de fora), roda o fluxo
    e registra: perdas, G1, a linha mais carregada (só linhas de 200 MVA) e
    "pior", o maior carregamento entre todos os ramos, transformadores inclusive.
    """
    out = []
    for i, (de, pa, *_) in enumerate(LIN):
        if (de, pa) in TRAFOS:
            continue
        r = fluxo_potencia(g2, carga, LIN[:i] + LIN[i + 1:])     # rede sem o ramo i
        cr = carregamentos(r)
        lin = max((c for c in cr if (c[0], c[1]) not in TRAFOS), key=lambda c: c[6])
        out.append(dict(fora=f"{de}-{pa}", perdas=r["perdas"], g1=r["g1"],
                        lin=f"{lin[0]}-{lin[1]}", s=lin[4], pc=lin[6],
                        pior=max(c[6] for c in cr)))
    return out


def g2_seguro(carga=CARGA, lo=None):
    """Maior G2 (o mais barato) que deixa todos os ramos <= 100% em qualquer N-1.

    A região segura não é monotônica em G2 (pode haver sobrecarga tanto com G2
    alto quanto com G2 baixo), então uma bisseção direta em [0, 200] falha.
    Estratégia:
      1. se G2 = 200 já é seguro, pronto;
      2. desce de 5 em 5 MW até achar o primeiro valor seguro;
      3. refina por bisseção entre esse valor e o anterior (inseguro).
    Devolve None se nenhum G2 for seguro.
    """
    ok = lambda g: max(c["pior"] for c in n1(g, carga)) <= 100    # despacho g é N-1 seguro?
    if ok(G2MAX):
        return G2MAX
    hi = G2MAX
    while hi > 0 and not ok(hi - 5):
        hi -= 5
    if hi <= 0:
        return None
    lo = hi - 5                              # lo é seguro, hi é inseguro
    for _ in range(40):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if ok(m) else (lo, m)
    return lo


def cmo(g2, carga=CARGA):
    """Fator de perdas de cada barra: ∂G1/∂Pcarga_k (quanto G1 sobe por MW de carga em k).

    Multiplicado por C1 dá o custo marginal da barra [R$/MWh].
    Na barra 1 a carga é atendida direto por G1, sem passar pela rede: fator = 1.
    """
    base = fluxo_potencia(g2, carga)["g1"]
    out = {}
    for k in range(1, 10):
        if k == 1:
            out[k] = 1.0
            continue
        c2 = dict(carga)
        c2[k] = c2.get(k, 0) + D
        out[k] = (fluxo_potencia(g2, c2)["g1"] - base) / D
    return out


def resumo(r):
    """Só os quatro números principais de um resultado do fluxo."""
    return dict(g1=r["g1"], g2=r["g2"], perdas=r["perdas"], custo=r["custo"])


# =============================================================================
# 1. ÓTIMO ECONÔMICO (G2 no limite), ÂNGULOS E RAMOS
# =============================================================================
sys.stdout.reconfigure(encoding="utf-8")
dados = {}
ot = fluxo_potencia(G2MAX)
dados["otimo"] = resumo(ot)
dados["angulos"] = {k: degrees(ot["th"][k]) for k in range(1, 10)}       # rad -> graus
dados["ramos"] = [dict(de=de, pa=pa, p_de=p, perdas=perd, s=s, lim=lim, pc=pc)
                  for de, pa, p, perd, s, lim, pc in carregamentos(ot)]

# =============================================================================
# 2. SENSIBILIDADE dG1/dG2 E FATOR DE PENALIDADE
# =============================================================================
#   dG1/dG2 ≈ -0,995: +1 MW em G2 tira só 0,995 MW de G1 (o resto vira perda).
#   PF2 = 1/(-dG1/dG2) ≈ 1,0047.  Como C2·PF2 = 120,6 < 350 = λ, G2 fica no limite.
#   mu_g2 = economia por MW extra de capacidade em G2 (multiplicador do limite).
dg1 = (ot["g1"] - fluxo_potencia(G2MAX - D)["g1"]) / D          # dG1/dG2 (negativo)
dados["dg1_dg2"] = dg1
dados["pf2"] = 1 / (-dg1)
dados["mu_g2"] = -(C2 + C1 * dg1)

# =============================================================================
# 3. VARREDURA DE G2 (0, 10, ..., 200 MW) -> curva de custo e perdas
# =============================================================================
dados["varredura"] = [resumo(fluxo_potencia(g)) for g in range(0, 201, 10)]

# =============================================================================
# 4. MÍNIMAS PERDAS, CASO BASE DO ANAREDE E DESPACHO SEM PERDAS
# =============================================================================
#   Mínimas perdas: seção áurea em G2 (encolhe o intervalo pelo fator 0,618
#   a cada passo, descartando o lado com perdas maiores).
a, b, phi = 0.0, G2MAX, (5 ** 0.5 - 1) / 2
for _ in range(80):
    c, d = b - phi * (b - a), a + phi * (b - a)
    if fluxo_potencia(c)["perdas"] < fluxo_potencia(d)["perdas"]:
        b = d
    else:
        a = c
dados["min_perdas"] = resumo(fluxo_potencia((a + b) / 2))
#   Caso base do .pwf (G2 = 150 MW), para validar o modelo contra o Anarede
dados["anarede_base"] = resumo(fluxo_potencia(150))
#   Sem perdas (só ordem de mérito): referência para medir o custo das perdas
dados["sem_perdas"] = dict(g1=sum(CARGA.values()) - G2MAX, g2=G2MAX, perdas=0.0,
                           custo=C1 * (sum(CARGA.values()) - G2MAX) + C2 * G2MAX)

# =============================================================================
# 5. CUSTO MARGINAL POR BARRA (no ótimo)
# =============================================================================
dados["cmo"] = {k: dict(fator=f, preco=C1 * f) for k, f in cmo(G2MAX).items()}

# =============================================================================
# 6. CONTINGÊNCIAS N-1 NO ÓTIMO E DESPACHO SEGURO
# =============================================================================
dados["n1"] = n1(G2MAX)
gs = g2_seguro()                              # maior G2 sem sobrecarga em nenhum N-1
seg = fluxo_potencia(gs)
dados["seguro"] = resumo(seg)
dados["seguro"]["pior_n1"] = max(c["pior"] for c in n1(gs))
#   Todas as contingências ficam dentro do limite de emergência (110%)?
dados["n1_emerg_ok"] = max(c["pior"] for c in dados["n1"]) <= 110

# =============================================================================
# 7. SENSIBILIDADE AO NÍVEL DE CARGA (todas as cargas × k)
# =============================================================================
#   Para cada fator k: ótimo, CMO da barra 9, linha mais carregada, pior N-1
#   e, se houver sobrecarga em N-1, o despacho seguro (ou None se não existir).
sens = []
for k in [0.8, 0.9, 1.0, 1.1, 1.2, 1.3]:
    carga = {b_: v * k for b_, v in CARGA.items()}
    r = fluxo_potencia(G2MAX, carga)
    cr = carregamentos(r)
    lin = max((c for c in cr if (c[0], c[1]) not in TRAFOS), key=lambda c: c[6])
    lst = n1(G2MAX, carga)
    pior = max(c["pior"] for c in lst)
    pc_ = max(lst, key=lambda c: c["pior"])                  # contingência mais severa
    gsk = g2_seguro(carga) if pior > 100 else G2MAX
    rs = fluxo_potencia(gsk, carga) if gsk is not None else None
    sens.append(dict(k=k, carga=sum(carga.values()), g1=r["g1"], perdas=r["perdas"], custo=r["custo"],
                     cmo9=C1 * cmo(G2MAX, carga)[9], lin=f"{lin[0]}-{lin[1]}", pc=lin[6], pior_n1=pior,
                     g2_seg=gsk, g1_seg=rs["g1"] if rs else None, custo_seg=rs["custo"] if rs else None,
                     g1_ok=r["g1"] <= G1MAX, n1_fora=pc_["fora"], n1_ramo=pc_["lin"]))
dados["sensibilidade"] = sens

# =============================================================================
# 8. CARGA MÁXIMA COM DESPACHO N-1 SEGURO
# =============================================================================
#   Bisseção no fator k entre 1,1 (ainda existe despacho seguro) e 1,2 (não existe).
a, b = 1.1, 1.2
for _ in range(14):
    m = (a + b) / 2
    a, b = (m, b) if g2_seguro({b_: v * m for b_, v in CARGA.items()}) is not None else (a, m)
dados["k_limite_n1"] = a
dados["carga_limite_n1"] = a * sum(CARGA.values())
print(f"Sem despacho N-1 seguro a partir de k = {a:.4f} ({a * sum(CARGA.values()):.1f} MW)")

# =============================================================================
# SAÍDA: grava resultados/resultados.json e imprime um resumo
# =============================================================================
SAIDA = Path(__file__).resolve().parent.parent / "resultados" / "resultados.json"
with open(SAIDA, "w", encoding="utf-8") as f:
    json.dump(dados, f, ensure_ascii=False, indent=1)

o = dados["otimo"]
print(f"Ótimo: G1 {o['g1']:.3f} G2 {o['g2']:.1f} perdas {o['perdas']:.3f} custo {o['custo']:.2f}")
print(f"PF2 {dados['pf2']:.4f}  mu_G2 {dados['mu_g2']:.2f}")
print(f"Seguro: {dados['seguro']}")
print("Ângulos:", {k: round(v, 3) for k, v in dados["angulos"].items()})
for c in dados["n1"]:
    print(c)
for s in sens:
    print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in s.items()})
