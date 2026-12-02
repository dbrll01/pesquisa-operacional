"""O mesmo modelo não linear, resolvido pelo solver SCIP.

Opcional: precisa de pip install pyscipopt. O script despacho.py resolve sem instalar nada.
"""
from math import pi, degrees
from pyscipopt import Model, sin, cos

m = Model("despacho_economico")

# Variáveis (em pu; 1 pu = 100 MW). Ângulos em radianos.
g1 = m.addVar("g1", lb=0, ub=2)
g2 = m.addVar("g2", lb=0, ub=2)
t2 = m.addVar("t2", lb=-pi / 2, ub=pi / 2)
t3 = m.addVar("t3", lb=-pi / 2, ub=pi / 2)
t1 = 0  # barra 1 é a referência

# Regra 3 já entra nos limites das variáveis de fluxo
f12 = m.addVar("f12", lb=-1.5, ub=1.5)
f13 = m.addVar("f13", lb=-1.5, ub=1.5)
f23 = m.addVar("f23", lb=-1.5, ub=1.5)
p12 = m.addVar("p12", lb=0)
p13 = m.addVar("p13", lb=0)
p23 = m.addVar("p23", lb=0)

# Regra 1: balanço em cada barra (1ª lei de Kirchhoff)
m.addCons(g1 == f12 + f13 + p12 + p13, "B1")
m.addCons(f12 + g2 == f23 + p12 + p23, "B2")
m.addCons(f13 + f23 == 1 + p13 + p23, "B3")

# Regra 2: fluxos e perdas
m.addCons(f12 == 1 * sin(t1 - t2), "FLUXO12")
m.addCons(f13 == 1 * sin(t1 - t3), "FLUXO13")
m.addCons(f23 == 8 * sin(t2 - t3), "FLUXO23")
m.addCons(p12 == 0.3333 * (1 - cos(t1 - t2)), "PERDA12")
m.addCons(p13 == 0.3333 * (1 - cos(t1 - t3)), "PERDA13")
m.addCons(p23 == 4.0 * (1 - cos(t2 - t3)), "PERDA23")

# Objetivo: custo por hora (R$/MWh x 100 MW por pu)
m.setObjective(1300 * 100 * g1 + 1500 * 100 * g2, "minimize")
m.optimize()

print(f"Custo: R$ {m.getObjVal():,.2f} por hora")
for v in (g1, g2, f12, f13, f23, p12, p13, p23):
    print(f"{v.name} = {m.getVal(v):.4f} pu")
print(f"θ2 = {degrees(m.getVal(t2)):.2f}° | θ3 = {degrees(m.getVal(t3)):.2f}°")
