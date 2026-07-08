"""
Build the Model-Free Pricing benchmark.

Grid: m customers in {50,100,150,200} x n products in {10,20,30}; 20 instances each -> 240.
Each instance is one CSV: m rows, columns price_1,...,price_n, choice (0 = no-purchase, else
the 1-based product bought).

Data generation follows the authors' MNL procedure (reproduced from Saman Lagzi's
`Real data/MNL/Cutoff.py` / paper Section 7): product utilities alpha_j, price sensitivity
beta, historical prices ~ U(0,10); customer i's choice is drawn from the multinomial-logit
probabilities  exp(alpha_j - beta*P_ij) / (1 + sum_k exp(alpha_k - beta*P_ik)), i.e. over the
products together with a no-purchase outside option. The generating MNL is hidden; the answer is the optimum of
the data-driven pricing problem (OP) on the transactions, not the MNL-optimal price.

Ground-truth optima are computed with the authors' exact OP-MIP (solver_opmip.solve_opmip,
Gurobi, gap=0) and certified with the independent closed-form worst-case-revenue evaluator.
"""

import os
import csv
import math
import numpy as np

from solver_opmip import solve_opmip, worst_case_revenue, achievable_prices

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "Data")
GRID_M = [50, 100, 150, 200]     # customers
GRID_N = [10, 20, 30]            # products
N_PER = 20
BETA = 0.3
DOMAIN = "Revenue Management"


def gen_instance(m, n, rng):
    """Authors' MNL generation with a no-purchase outside option whose utility is calibrated
    so purchases and no-purchases are roughly balanced."""
    alpha = rng.uniform(1.0, 5.0, size=n)                 # hidden product utilities
    P = np.round(rng.uniform(0.0, 10.0, size=(m, n)), 4)  # historical prices ~ U(0,10)
    prod_w = np.exp(alpha[None, :] - BETA * P)            # MNL product weights
    w0 = float(prod_w.sum(axis=1).mean())                 # outside-option weight
    c = np.zeros(m, dtype=int)
    for i in range(m):
        w = np.concatenate([[w0], prod_w[i]])
        w = w / w.sum()                                   # MNL over {no-purchase, products}
        c[i] = int(rng.choice(n + 1, p=w))                # 0 = no-purchase, 1..n = product
    return P, c


def write_instance(path, m, n, P, c):
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow([f"price_{j}" for j in range(1, n + 1)] + ["choice"])
        for i in range(m):
            w.writerow([P[i][j] for j in range(n)] + [c[i]])   # choice: 0 = no-purchase, 1..n


def main():
    rows, pid, certified = [], 0, 0
    for m in GRID_M:
        for n in GRID_N:
            mdir = os.path.join(DATA, f"m{m}n{n}")
            os.makedirs(mdir, exist_ok=True)
            for idx in range(1, N_PER + 1):
                pid += 1
                rng = np.random.default_rng(pid)
                P, c = gen_instance(m, n, rng)
                Pl = P.tolist(); cl = c.tolist()          # CSV convention: 0 = no-purchase
                cs = [ch - 1 for ch in cl]                # solver convention: -1 = no-purchase

                prices, val, gap, status = solve_opmip(m, n, Pl, cs)
                assert status == 2 and gap < 1e-6, f"OP-MIP not optimal at pid {pid} (gap={gap})"
                p_ach = achievable_prices(prices, m)
                ach = worst_case_revenue(p_ach, Pl, cs)
                ok = abs(val - ach) < 1e-3
                certified += int(ok)
                assert ok, f"certification failed at pid {pid}: {val} vs {ach}"

                fname = f"inst_{idx:02d}.csv"
                write_instance(os.path.join(mdir, fname), m, n, Pl, cl)
                sol = "p* = (" + ", ".join(f"{x:.8f}" for x in p_ach) + ")"   # keep the tiny Thm-2c perturbation
                rows.append({
                    "Problem ID": pid,
                    "Text Description": TEXT_DESC,
                    "Domain": DOMAIN,
                    "Dataset_address": f"Data/m{m}n{n}/{fname}",
                    "Optimal Value": round(val, 6),
                    "Optimal Solution": sol,
                })
            print(f"m={m} n={n} done")

    with open(os.path.join(HERE, "dataset.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["Problem ID", "Text Description", "Domain",
                                           "Dataset_address", "Optimal Value", "Optimal Solution"])
        w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} instances; certified {certified}/{len(rows)}")


TEXT_DESC = open(os.path.join(HERE, "text_description.md")).read() \
    if os.path.exists(os.path.join(HERE, "text_description.md")) else "PLACEHOLDER"

if __name__ == "__main__":
    main()
