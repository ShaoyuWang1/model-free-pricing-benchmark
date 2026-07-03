# Model-Free Pricing: the problem (OP) and its exact MILP (OP-MIP)

Notation: $m$ past customers, $n$ products. Transaction $i$ is $(P_i, c_i)$, where $P_{ij} \ge 0$ is
the price at which product $j$ was offered to customer $i$, and $c_i$ is the product she bought;
$P_{i,c_i}$ is the price she paid. Let $P^{\max} = \max_i P_{i,c_i}$. The decision is a new price
vector $p = (p_1, \dots, p_n) \ge 0$.

**Worst-case revenue from customer $i$** — the least revenue consistent with her purchase (closed
form; $c_i$ always qualifies, and she walks away for free once her chosen product is not cheaper):

```math
f_i(p) = \begin{cases} 0, & p_{c_i} \ge P_{i,c_i},\\[2pt]
\min\{\, p_j : p_j - p_{c_i} \le P_{ij} - P_{i,c_i} \,\}, & p_{c_i} < P_{i,c_i}. \end{cases}
```

**Pricing problem (OP):**

```math
\max_{p \ge 0}\ \ R(p) = \frac{1}{m}\sum_{i=1}^{m} f_i(p).
```

**Exact MILP (OP-MIP).** Binaries $y_{ij} \in \{0,1\}$ (the product customer $i$ buys in the worst
case), prices $p_j \ge 0$, and per-customer worst-case revenue $l_i \ge 0$:

```math
\begin{aligned}
\max_{p,\,y,\,l}\quad & \frac{1}{m}\sum_{i=1}^{m} l_i\\
\text{s.t.}\quad
& p_j - p_{c_i} - (P_{ij}-P_{i,c_i}) \;\ge\; -(P^{\max}+P_{ij}-P_{i,c_i})\,y_{ij}, && \forall i,\ j \neq c_i,\\
& p_{c_i} \;\le\; P_{i,c_i} + (P^{\max}-P_{i,c_i})\,(1-y_{i,c_i}), && \forall i,\\
& l_i \;\le\; p_j + P_{i,c_i}\,(1-y_{ij}), && \forall i,\ j \neq c_i,\\
& l_i \;\le\; P_{i,c_i}\,y_{i,c_i}, && \forall i,\\
& l_i \;\le\; p_{c_i}, && \forall i,\\
& y \in \{0,1\}^{m \times n},\ \ p \ge 0,\ \ l \ge 0.
\end{aligned}
```

The optimal value is the average worst-case revenue $\tau^\star = R(p^\star)$.

**Supremum and achievable prices.** The optimum is a supremum, approached as prices sit just below
the incentive-compatibility thresholds. Given the MILP prices $p^0$ (sorted ascending), a strictly
achievable price vector whose true worst-case revenue is within any $\delta$ of $\tau^\star$ is
recovered by the rank-ordered perturbation $p'_k = p^0_k - k\,\delta'/(mn)$ (Theorem 2 of the
reference).

**Reference.** Chen et al., *Model-Free Assortment Pricing with Transaction Data*, Management
Science 69(10):5830–5847, 2023. The (OP-MIP) constraints are reproduced from the authors'
replication code (by Saman Lagzi).
