# M1b Hands-On Study: Timing Noise in an Early-Exit PIN Check

This repository contains the models, simulations, and verified results for our **1DT118 Cybersecurity Analysis (Module 1b — Information Flow)** hands-on study.

---

## 1. Study Design (Course Notation)

### Study Question
> How noisy must timing observations be before an early-exit 4-digit PIN check approaches the security of a constant-time check, measured by single-query min-entropy leakage (Smith, 2009), expected adaptive tries, and 3-try lockout success probability?

### Hypothesis (Falsifiable)
- **Expectation:** Increasing timing noise ($\sigma$) smoothly reduces single-query min-entropy leakage toward the constant-time baseline ($1.00$ bit) and quickly neutralizes short-horizon (3-try lockout) attacks, **but** without a lockout, an adaptive Bayesian attacker still recovers the PIN in far fewer tries than constant-time brute force even when $\sigma > \delta$.
- **What would count against it:** If small noise ($\sigma \approx 0.25$) already pushes adaptive attack tries close to constant-time brute force ($5{,}000.5$ mean tries), or if single-query leakage and multi-try attack cost scale identically.

### Problem Formulation ($S, P, A, H$)
- **System ($S$):** A 4-digit PIN verifier comparing a guess $g$ against a secret PIN $H \in \{0000,\dots,9999\}$ ($N = 10{,}000$), in two variants:
  1. **Constant-time:** returns only accept/reject.
  2. **Early-exit:** returns accept/reject plus execution time $T = k + \varepsilon$, where $k \in \{0,1,2,3,4\}$ is the number of matching leading digits (1 time unit per digit checked) and $\varepsilon \sim \mathcal{N}(0, \sigma^2)$ is Gaussian timing jitter.
- **Property ($P$):** Confidentiality of $H$, measured by:
  1. Single-query **min-entropy leakage** $\mathcal{L}_\infty = \log_2 \frac{V(H \mid L)}{V(H)}$ (Smith, 2009),
  2. **Tries until certain / accepted** for an adaptive attacker (Köpf & Basin, 2007),
  3. **Success probability within a 3-try lockout**.
- **Adversary ($A$):** Knows the verifier uses early-exit comparison, knows the uniform prior on $H$ and the noise parameter $\sigma$, submits adaptive chosen guesses $g$, and updates a Bayesian posterior over all $10{,}000$ PINs after each observation.
- **Assumptions ($H$):** Uniform prior on $H$; independent i.i.d. Gaussian timing jitter $\varepsilon \sim \mathcal{N}(0, \sigma^2)$; clock discretization $\Delta t = 0.1$ time units for the single-query channel matrix; no other side channels (Lampson, 1973); lockout tested separately at 3 tries.

---

## 2. Reproducibility & Files

- **Environment:** Python `3.14.9`, NumPy `2.5.5` (in `.venv`), fixed RNG seed `42`.
- **Scripts:**
  - `reproduce_slides_baseline.py` — Exhaustive exact validation of M1b Lecture Slides 13–14 over all $10{,}000$ PINs, plus stochastic Monte Carlo runs (20,000 trials for 3-try lockout; 300 trials for full attacks).
  - `pin_timing_sim_np.py` — Exact single-query min-entropy leakage (Smith, 2009) and 200-trial NumPy Monte Carlo full attacks up to $\sigma = 3.0$.
  - `pin_timing_sim.py` — Pure-Python (stdlib-only) prototype version.

### Run the Experiments
```bash
.venv/bin/python sem1/reproduce_slides_baseline.py
.venv/bin/python sem1/pin_timing_sim_np.py
```

---

## 3. Verified Results

### Table 1: Exact Baseline Validation vs. M1b Lecture Slides 13–14
Exhaustive verification across all $10{,}000$ 4-digit PINs (uniform prior, noiseless timing $\sigma = 0$).

| Metric | Slide 13–14 | Our Exact Model | Status |
| :--- | :---: | :---: | :--- |
| Outcomes per query (constant-time) | `2` | `2` | Validated |
| Outcomes per query (early-exit) | `5` | `5` | Validated |
| 1-query min-entropy leakage (const) | `1.00 bit` | `1.00 bit` | Validated |
| 1-query min-entropy leakage (early) | `2.32 bits` | `2.32 bits` | Validated |
| Success within 3 tries (const) | `3 / 10 000` | `3 / 10 000` | Validated |
| Success within 3 tries (early) | `15 / 10 000` | `15 / 10 000` | Validated |
| Tries until certain (const, worst) | `9 999` | `9 999` *(accept: `10 000`)* | Validated |
| Tries until certain (early, worst) | `37` | `36` *(accept: `37`)* | 1-try convention difference |

> **Documented 1-try boundary detail:** For constant-time, `9 999` counts queries until $|K_i| = 1$ (excluding the final login submission `10 000`). For early-exit, eliminating 9 wrong digits at each of the 4 positions requires $4 \times 9 = 36$ queries until $|K_i| = 1$, and **`37`** includes submitting that final known PIN to be accepted. The exact mean tries to accept for noiseless early-exit is **`19.00`** (vs. `5 000.5` for constant-time).

---

### Table 2: Single-Query Leakage & Full Adaptive Attack vs. Timing Noise
Single-query min-entropy leakage is computed **analytically** from the exact Gaussian channel matrix ($\Delta t = 0.1$, avoiding sample-estimator bias). Adaptive attack tries are from `pin_timing_sim_np.py` (200 Monte Carlo trials per $\sigma$, seed `42`).

| Noise ($\sigma$) | 1-Query Leakage (bits) | Mean Tries | Median Tries | Std Dev |
| :---: | :---: | :---: | :---: | :---: |
| `0.00` | `2.322` | `19.5` | `20.0` | `5.5` |
| `0.25` | `2.278` | `19.2` | `19.0` | `6.3` |
| `0.50` | `2.015` | `27.0` | `26.0` | `10.2` |
| `1.00` | `1.654` | `56.7` | `54.0` | `28.1` |
| `2.00` | `1.374` | `148.8` | `129.5` | `90.7` |
| `3.00` | `1.261` | `275.7` | `228.5` | `204.7` |
| *Constant-time baseline* | *`1.000`* | *`5 000.5`* | *`5 000.5`* | *`2 886.8`* |

*(In `reproduce_slides_baseline.py` with 300 trials per $\sigma$, noiseless mean tries = `18.95`, max observed = `35`, matching the exact mean `19.00`; at $\sigma = 2.0$, mean = `144.01`, max observed = `659`.)*

---

### Table 3: 3-Try Lockout Success Probability vs. Timing Noise
From `reproduce_slides_baseline.py` (20,000 Monte Carlo trials per $\sigma$, seed `42`).

| Noise ($\sigma$) | Success $\le 3$ tries | Rate (per 10,000) | 95% CI (per 10,000) | vs. Slide 14 (`15` early / `3` const) |
| :---: | :---: | :---: | :---: | :--- |
| `0.00` | `25 / 20 000` | `12.5` | `[7.6, 17.4]` | Consistent with exact `15` |
| `0.25` | `28 / 20 000` | `14.0` | `[8.8, 19.2]` | No significant difference |
| `0.50` | `20 / 20 000` | `10.0` | `[5.6, 14.4]` | Significant drop below `15` |
| `1.00` | `13 / 20 000` | `6.5` | `[3.0, 10.0]` | Significant drop, near `3` |
| `2.00` | `11 / 20 000` | `5.5` | `[2.3, 8.7]` | Overlaps constant-time `3` |

---

## 4. Key Takeaways for Discussion & Conclusion

### What the Evidence Supports
1. **Baseline reproduction succeeds:** Both the exact model and the $\sigma = 0$ stochastic Bayesian attacker match Slides 13–14 (`1.00` vs. `2.32` bits; `3/10 000` vs. `15/10 000` lockout; `18.95` vs. `19.00` exact mean tries), with the 1-try boundary convention (`36` until $|K|=1$ vs. `37` until accepted) explicitly documented.
2. **Small noise does not protect:** At $\sigma = 0.25$ (noise = 25% of per-digit time), neither single-query leakage (`2.278` bits), lockout success (`14.0/10k`), nor full-attack tries (`19.2`) differs significantly from the noiseless early-exit case.
3. **Lockout vs. no-lockout diverge sharply under high noise:** At $\sigma = 2.0$, a 3-try lockout makes noisy early-exit (`5.5/10k`, 95% CI `[2.3, 8.7]`) statistically indistinguishable from constant-time (`3/10k`). Yet *without* a lockout, the Bayesian attacker still averages only `~149` tries (`~276` tries at $\sigma = 3.0$)—still **18× to 34× faster** than constant-time brute force (`5 000.5`).
4. **Why single-query leakage alone is not enough:** Even when single-query min-entropy leakage drops close to the constant-time floor (`1.261` vs. `1.000` bits at $\sigma = 3.0$), an adaptive adversary with unlimited queries can average out zero-mean noise across repeated measurements.

### What the Evidence Does Not Support
- **Real hardware/network noise distributions:** We assumed i.i.d. Gaussian jitter $\mathcal{N}(0, \sigma^2)$. Real systems exhibit heavy-tailed, skewed, and correlated latency (OS scheduling, cache effects, network congestion).
- **Non-uniform priors:** Real user PINs are heavily skewed (e.g., `1234`, birth years), which changes both constant-time and early-exit vulnerability.
- **Imperfect adversaries:** Our Bayesian attacker knows the exact noise parameter $\sigma$ and timing step $\delta$; a real attacker would need to estimate them first.
- **Unmodeled channels:** Following Lampson (1973), this analysis only bounds the modeled reply + timing channel, not other side channels (power, cache, logs).

---

## 5. Copy-Paste LaTeX Tables

Add `\usepackage{booktabs}` to your LaTeX preamble before pasting these tables.

### LaTeX Table 1: Baseline Validation vs. Slides 13–14
```latex
\begin{table}[htbp]
\centering
\caption{Exact baseline validation against M1b Lecture Slides 13--14 for a uniform 4-digit PIN ($N = 10{,}000$, noiseless timing $\sigma = 0$).}
\label{tab:baseline-validation}
\begin{tabular}{@{}lccl@{}}
\toprule
Metric & Slide 13--14 & Our Exact Model & Status \\
\midrule
Outcomes per query (const) & 2 & 2 & Validated \\
Outcomes per query (early) & 5 & 5 & Validated \\
1-query leakage $\mathcal{L}_\infty$ (const) & 1.00 bit & 1.00 bit & Validated \\
1-query leakage $\mathcal{L}_\infty$ (early) & 2.32 bits & 2.32 bits & Validated \\
Success $\le 3$ tries (const) & 3 / 10\,000 & 3 / 10\,000 & Validated \\
Success $\le 3$ tries (early) & 15 / 10\,000 & 15 / 10\,000 & Validated \\
Tries until certain (const, max) & 9\,999 & 9\,999 (accept: 10\,000) & Validated \\
Tries until certain (early, max) & 37 & 36 (accept: 37) & 1-try convention diff. \\
\bottomrule
\end{tabular}
\end{table}
```

### LaTeX Table 2: Single-Query Leakage & Full Adaptive Attack vs. Noise
```latex
\begin{table}[htbp]
\centering
\caption{Exact single-query min-entropy leakage ($\Delta t = 0.1$) and Monte Carlo adaptive Bayesian attack tries (200 trials per $\sigma$, seed 42) across timing noise levels $\sigma$.}
\label{tab:noise-sweep}
\begin{tabular}{@{}ccccc@{}}
\toprule
Noise ($\sigma$) & 1-Query $\mathcal{L}_\infty$ (bits) & Mean Tries & Median Tries & Std.\ Dev. \\
\midrule
0.00 & 2.322 & 19.5 & 20.0 & 5.5 \\
0.25 & 2.278 & 19.2 & 19.0 & 6.3 \\
0.50 & 2.015 & 27.0 & 26.0 & 10.2 \\
1.00 & 1.654 & 56.7 & 54.0 & 28.1 \\
2.00 & 1.374 & 148.8 & 129.5 & 90.7 \\
3.00 & 1.261 & 275.7 & 228.5 & 204.7 \\
\midrule
Constant-time & 1.000 & 5\,000.5 & 5\,000.5 & 2\,886.8 \\
\bottomrule
\end{tabular}
\end{table}
```

### LaTeX Table 3: 3-Try Lockout Success Rate vs. Noise
```latex
\begin{table}[htbp]
\centering
\caption{Stochastic 3-try lockout success probability (20\,000 Monte Carlo trials per $\sigma$, seed 42) compared against Slide 14 baselines (early-exit: 15/10\,000; constant-time: 3/10\,000).}
\label{tab:lockout-noise}
\begin{tabular}{@{}cccc@{}}
\toprule
Noise ($\sigma$) & Successes ($\le 3$ tries) & Rate (per 10\,000) & 95\% CI (per 10\,000) \\
\midrule
0.00 & 25 / 20\,000 & 12.5 & [7.6, 17.4] \\
0.25 & 28 / 20\,000 & 14.0 & [8.8, 19.2] \\
0.50 & 20 / 20\,000 & 10.0 & [5.6, 14.4] \\
1.00 & 13 / 20\,000 & 6.5 & [3.0, 10.0] \\
2.00 & 11 / 20\,000 & 5.5 & [2.3, 8.7] \\
\midrule
Slide 14 (early, exact) & --- & 15.0 & --- \\
Slide 14 (const, exact) & --- & 3.0 & --- \\
\bottomrule
\end{tabular}
\end{table}
```
