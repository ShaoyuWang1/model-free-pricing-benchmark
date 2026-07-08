"""
Reference solver for the Model-Free Assortment Pricing benchmark instance.

Problem (OP): given m past transactions and n products, choose a new price vector
p = (p_1,...,p_n) >= 0 to maximize the average worst-case revenue

        max_p  R(p) = (1/m) sum_i f_i(p),

where transaction i is (P_i, c_i): P_i is the vector of prices product 1..n were
offered to past customer i, and c_i is the product she bought (or a no-purchase). f_i(p) is the worst-case
(lowest) revenue a customer of type i yields under the new prices p, over all valuations
consistent with her observed purchase (incentive compatibility).

Two computations are provided:

  1. solve_opmip(...) -- the exact MILP (OP-MIP) of Chen, Lagzi, Ma, ... "Model-Free
     Assortment Pricing with Transaction Data" (Management Science 2023), solved with
     Gurobi. The MILP constraints are reproduced verbatim from the authors' replication
     code (`heurcompar/optimal.py`, "This code is written by Saman Lagzi"); we only adapt
     the file I/O and return the average value g(0)/m. Gurobi proves global optimality.

  2. worst_case_revenue(p, ...) -- an independent O(mn) evaluator of R(p) using the
     closed form of f_i (Lemma 3 / (DP-C) in the paper). Used to certify that the p*
     returned by the MILP actually attains the reported value.

Closed form (given prices p):
    f_i(p) = 0                                        if c_i is a no-purchase, or p_{c_i} >= P_{i,c_i}
           = min{ p_j : p_j <= p_{c_i} + (P_{i,j} - P_{i,c_i}) }   otherwise
(the cheapest product whose purchase is still consistent with her record; c_i always
qualifies, and she walks away for free when her chosen product got at least as expensive).

Instance format: one CSV per instance, m rows (one per past customer), columns
    price_1, ..., price_n, choice
where price_j is the historical price of product j offered to that customer and choice is
0 for a no-purchase, or the index (1..n) of the product she bought.

Usage:  python solver_opmip.py <instance.csv>
"""

import sys
import csv
import json


def load_instance(path):
    """Return m, n, P (list of m lists of n prices), c (list of chosen indices, 0-based)."""
    rows = []
    with open(path, newline="") as fh:
        reader = csv.DictReader(fh)
        cols = reader.fieldnames
        price_cols = sorted((c for c in cols if c.startswith("price_")),
                            key=lambda c: int(c.split("_")[1]))
        n = len(price_cols)
        for row in reader:
            P_i = [float(row[f"price_{j}"]) for j in range(1, n + 1)]
            c_i = int(row["choice"]) - 1                 # store 0-based; -1 = no-purchase
            assert -1 <= c_i < n, f"choice must be in 0..n; got {c_i + 1}"
            rows.append((P_i, c_i))
    P = [r[0] for r in rows]
    c = [r[1] for r in rows]
    return len(P), n, P, c


# --------------------------------------------------------------------------- #
# Independent closed-form worst-case revenue evaluator (no MILP)
# --------------------------------------------------------------------------- #
def f_i(p, P_i, c_i, tol=1e-7):
    if c_i < 0:                                           # no-purchase record
        return 0.0
    if p[c_i] >= P_i[c_i] - tol:                          # no-purchase is worst case
        return 0.0
    thr = p[c_i] - P_i[c_i]
    return min(p[j] for j in range(len(p)) if p[j] - thr <= P_i[j] + tol)


def worst_case_revenue(p, P, c):
    m = len(P)
    return sum(f_i(p, P[i], c[i]) for i in range(m)) / m


# --------------------------------------------------------------------------- #
# Exact MILP (OP-MIP), solved with Gurobi
# --------------------------------------------------------------------------- #
def solve_opmip(m, n, P, c, time_limit=None):
    """Solve (OP-MIP). Returns (prices_list, average_value). No-purchase records (c_i < 0)
    contribute 0 and enter only through the average's denominator m."""
    import gurobipy as gp
    from gurobipy import GRB

    buyers = [i for i in range(m) if c[i] >= 0]
    Pmax = max(P[i][c[i]] for i in buyers)                # P^max = max historical paid price
    model = gp.Model("OP-MIP")
    model.Params.OutputFlag = 0
    model.Params.MIPGap = 1e-9                            # prove optimality (benchmark ground truth)
    if time_limit:
        model.Params.TimeLimit = time_limit

    y = model.addVars(buyers, n, vtype=GRB.BINARY, name="y")
    p = model.addVars(n, lb=0.0, name="p")
    l = model.addVars(buyers, lb=0.0, name="l")           # l_i = worst-case revenue from i

    for i in buyers:
        ci = c[i]
        for j in range(n):
            if j != ci:
                model.addConstr(-(Pmax + P[i][j] - P[i][ci]) * y[i, j]
                                <= p[j] - p[ci] - (P[i][j] - P[i][ci]))
                model.addConstr(l[i] <= p[j] + P[i][ci] * (1 - y[i, j]))
        model.addConstr(p[ci] <= P[i][ci] + (Pmax - P[i][ci]) * (1 - y[i, ci]))
        model.addConstr(l[i] <= P[i][ci] * y[i, ci])
        model.addConstr(l[i] <= p[ci])

    model.setObjective(gp.quicksum(l[i] for i in buyers), GRB.MAXIMIZE)
    model.optimize()

    prices = [p[j].X for j in range(n)]
    return prices, model.ObjVal / m, model.MIPGap, model.Status


def achievable_prices(prices, m, dprime=1e-2):
    """Theorem 2c of Chen et al. (2023): the optimum of (OP) is a supremum approached as
    prices sit just below the IC thresholds. Perturbing the optimal price vector by a tiny,
    price-rank-ordered offset yields strictly achievable prices whose true worst-case
    revenue is within O(dprime) of the optimum (and breaks the boundary ties)."""
    n = len(prices)
    order = sorted(range(n), key=lambda j: prices[j])          # ascending price
    rank = {j: k + 1 for k, j in enumerate(order)}
    return [max(0.0, prices[j] - rank[j] * dprime / (m * n)) for j in range(n)]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python solver_opmip.py <instance.csv>")
    m, n, P, c = load_instance(sys.argv[1])
    prices, val, gap, status = solve_opmip(m, n, P, c)
    p_ach = achievable_prices(prices, m)
    ach = worst_case_revenue(p_ach, P, c)                 # true worst-case revenue of achievable prices
    print(json.dumps({
        "m": m, "n": n,
        "optimal_value": round(val, 6),                   # g(0)/m, the (sup) optimum; Gurobi-proven
        "optimal_prices": [round(x, 8) for x in p_ach],
        "gurobi_gap": round(gap, 6),
        "achievable_value_at_prices": round(ach, 6),      # independent closed-form check
        "certified": abs(val - ach) < 1e-3,
    }, indent=2))
