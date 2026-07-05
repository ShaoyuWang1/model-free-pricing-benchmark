# Model-Free Pricing Benchmark

## Overview

A data-driven pricing problem: a firm sets the prices of its products to maximize revenue from a
future customer, using only a log of past transactions, without fitting or assuming any demand
model. Each past record gives the prices a customer was offered on the products and the single
product she bought — which reveals only a partial preference: she valued that product, at its
price, at least as much as every other product at its price *and* at least as much as buying
nothing. The firm therefore prices for the worst case consistent with the records, averaged over
the past customers. The full problem statement (plain text) is in `text_description.md`.

In every instance in this benchmark each past customer made a purchase, so `choice` is always a
product (there are no no-purchase records). The no-purchase option is nonetheless part of the
model: under a new price vector a customer may prefer to walk away and buy nothing, yielding zero
revenue, which is exactly the case the firm's worst-case objective guards against.

This is the problem of Chen, Cire, Hu, and Lagzi, *Model-Free Assortment Pricing with Transaction
Data* (Management Science 2023; see **Reference** below); the reference solver reproduces the
authors' exact MILP.

## What the dataset contains

`dataset.csv`, one row per instance:

| Field | Description |
|---|---|
| `Problem ID` | Unique instance identifier (1–240) |
| `Text Description` | Natural-language problem statement (common to all rows; see `text_description.md`) |
| `Domain` | `Revenue Management` |
| `Dataset_address` | Path to the instance's input CSV (`Data/m..n../inst_..csv`) |
| `Optimal Value` | Ground-truth optimal average worst-case revenue $\tau^\star$ |
| `Optimal Solution` | Ground-truth optimal price vector $p^\star$ |

## Instances

240 instances on the grid **m ∈ {50, 100, 150, 200}** past customers × **n ∈ {10, 20, 30}**
products, with **20 instances per (m, n)**. Each instance is one CSV under `Data/`:

```
Data/m50n10/inst_01.csv … inst_20.csv
Data/m50n20/ …   …   Data/m200n30/ …
```

**Data format.** Every row is one past customer, with columns `price_1, …, price_n` (the price each
product was offered at to her) and `choice` (the index `1..n` of the product she bought). So `m` is
the number of rows and `n` the number of `price_*` columns.

## Testing an LLM on an instance

The problem statement (`text_description.md`) and the instance data (`Data/.../inst_XX.csv`) are
stored separately. To evaluate a model on one instance, concatenate them into a single prompt, ask
for the optimal prices and value, then compare the answer with the `Optimal Value` for that Problem
ID in `dataset.csv`.

**Copy-paste prompt** — paste the contents of `text_description.md`, then one instance CSV, then the
request:

```
<contents of text_description.md>

Here is the instance data (one row per past customer; columns price_1..price_n, choice):
<contents of Data/m100n20/inst_01.csv>

Report an optimal price for each product and the resulting optimal value.
```

**Or via an API** (Anthropic Python SDK shown; any provider works the same way):

```python
import anthropic
client = anthropic.Anthropic()

prompt = (
    open("text_description.md").read()
    + "\n\nHere is the instance data (CSV):\n\n"
    + open("Data/m100n20/inst_01.csv").read()
    + "\n\nReport an optimal price for each product and the resulting optimal value."
)
resp = client.messages.create(
    model="claude-sonnet-5",          # or any capable model / provider
    max_tokens=8000,
    messages=[{"role": "user", "content": prompt}],
)
print(resp.content[0].text)
```

Then compare the model's reported optimal value with the `Optimal Value` for that instance in
`dataset.csv`.

## Data generation

The transactions are synthetic, produced by `generate_benchmark.py` following the authors' MNL
procedure (reproduced from Saman Lagzi's replication code / paper Section 7). For each instance:
product utilities $\alpha_j \sim U(1,5)$ and historical prices $P_{ij} \sim U(0,10)$ are drawn; each
customer's choice is then sampled from the multinomial-logit probabilities proportional to
$\exp(\alpha_j - \beta P_{ij})$ with $\beta = 0.3$, drawn over the products (conditional on a
purchase, so every record is a purchase and the authors' OP-MIP applies directly). The generating
MNL is hidden and not shipped; the answer is the optimum of the data-driven pricing problem on the
transactions, which in general differs from the MNL-optimal price.

## Reference formulation and solver code

- `formulation/opmip.md` — the pricing problem (OP), its exact MILP (OP-MIP), and the closed-form
  worst-case revenue $f_i(p)$.
- `solver_opmip.py` — solves (OP-MIP) with Gurobi (MILP constraints reproduced verbatim from the
  authors' code), and includes an independent closed-form evaluator of the worst-case revenue.

**Setup.** Python 3 with `gurobipy` (Gurobi) and `numpy` (`pip install -r requirements.txt`).

**Run on any instance:**

```bash
python solver_opmip.py Data/m100n20/inst_01.csv
```

It prints the optimal value $\tau^\star$ (Gurobi solves to gap = 0) and an achievable price vector.

**Optimum is a supremum.** The optimal value is approached as prices sit just below the
incentive-compatibility thresholds; the reported prices are the strictly-achievable perturbation
(Theorem 2 of the reference). Every instance is certified by solving (OP-MIP) to gap = 0 and checking
that the achievable prices attain $\tau^\star$ under the independent closed-form evaluator.

## Reference

This benchmark is built on the problem and reference solver of:

> Ningyuan Chen, Andre A. Cire, Ming Hu, Saman Lagzi. **Model-Free Assortment Pricing with
> Transaction Data.** *Management Science* 69(10):5830–5847, 2023.
> https://doi.org/10.1287/mnsc.2022.4651

The (OP-MIP) constraints in `solver_opmip.py` and the MNL data-generation are reproduced from the
authors' replication code (by Saman Lagzi). Please cite the paper above if you use this benchmark.
