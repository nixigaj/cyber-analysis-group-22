"""
NumPy-vectorized simulation of a 4-digit early-exit PIN check with noisy/coarse timing.

Two parts:
1. Exact single-query min-entropy leakage (Smith 2009) as timing noise increases.
2. Monte Carlo simulation of a Bayesian attacker guessing the PIN with noisy timing.
"""

import math
import numpy as np


# Precompute all 10,000 4-digit PINs and their leading prefixes
PINS = np.arange(10_000, dtype=np.int32)
P_1000 = PINS // 1000
P_100 = PINS // 100
P_10 = PINS // 10


def match_prefix_len_scalar(a: int, b: int) -> int:
    """Leading matching digits of two 4-digit PINs (0..9999)."""
    if a // 1000 != b // 1000:
        return 0
    if a // 100 != b // 100:
        return 1
    if a // 10 != b // 10:
        return 2
    return 4 if a == b else 3


def match_prefix_len_all(guess: int) -> np.ndarray:
    """Leading matching digits between `guess` and every PIN in 0..9999."""
    return (
        (P_1000 == guess // 1000).astype(np.int8)
        + (P_100 == guess // 100).astype(np.int8)
        + (P_10 == guess // 10).astype(np.int8)
        + (PINS == guess).astype(np.int8)
    )


def normal_cdf(x: np.ndarray, mean: float, std: float) -> np.ndarray:
    erf_vec = np.vectorize(math.erf, otypes=[float])
    return 0.5 * (1.0 + erf_vec((x - mean) / (std * math.sqrt(2.0))))


# ---------------------------------------------------------------------------
# PART 1: Exact single-query min-entropy leakage (Smith 2009)
# ---------------------------------------------------------------------------
def single_query_min_entropy_leakage(noise_std: float, tick: float = 0.1) -> float:
    """
    Exact single-query min-entropy leakage in bits: H_inf(H) - H_inf(H | L).
    """
    n_pins = 10_000

    if noise_std == 0.0:
        distinct_reject_buckets = len({round(k / tick) for k in range(4)})
        return math.log2(1 + distinct_reject_buckets)

    lo = int(math.floor((-6 * noise_std) / tick))
    hi = int(math.ceil((3 + 6 * noise_std) / tick))
    buckets = np.arange(lo, hi + 1, dtype=np.float64)
    left = (buckets - 0.5) * tick
    right = (buckets + 0.5) * tick

    # Probability of each bucket for each reject class k in {0, 1, 2, 3}
    probs = np.stack(
        [normal_cdf(right, k, noise_std) - normal_cdf(left, k, noise_std) for k in range(4)]
    )
    sum_max_probs = float(probs.max(axis=0).sum())

    v_prior = 1.0 / n_pins
    v_cond = (1.0 + sum_max_probs) / n_pins
    return math.log2(v_cond / v_prior)


# ---------------------------------------------------------------------------
# PART 2: Monte Carlo simulation of an adaptive Bayesian attacker
# ---------------------------------------------------------------------------
def simulate_one_attack(noise_std: float, rng: np.random.Generator) -> int:
    """
    Simulate one attacker trying to find a random 4-digit PIN (0..9999).
    Each wrong guess leaks noisy timing: T = k_true + Normal(0, noise_std).
    """
    secret = int(rng.integers(0, 10_000))
    weights = np.ones(10_000, dtype=np.float64)
    k_vals = np.arange(4, dtype=np.float64)

    for tries in range(1, 10_001):
        guess = int(np.argmax(weights))
        if guess == secret:
            return tries
        weights[guess] = 0.0

        k_true = match_prefix_len_scalar(secret, guess)
        k_cand = match_prefix_len_all(guess)

        if noise_std == 0.0:
            weights[k_cand != k_true] = 0.0
        else:
            observed_t = k_true + rng.normal(0.0, noise_std)
            # Likelihoods for k = 0, 1, 2, 3 (and 0.0 for k = 4 since guess was rejected)
            like = np.empty(5, dtype=np.float64)
            like[:4] = np.exp(-0.5 * ((observed_t - k_vals) / noise_std) ** 2)
            like[4] = 0.0

            weights *= like[k_cand]
            max_w = weights.max()
            if max_w > 0.0:
                weights /= max_w

    return 10_000


def main() -> None:
    rng = np.random.default_rng(42*2432)  # Fixed seed for reproducibility
    trials = 200

    print(f"Running {trials} Monte Carlo trials per noise level...\n")
    print(
        f"{'Noise (sigma)':>14} | {'1-Query Leakage (bits)':>22} | "
        f"{'Mean Tries':>12} | {'Median Tries':>12} | {'Std Dev':>10}"
    )
    print("-" * 82)

    for sigma in [0.0, 0.25, 0.5, 1.0, 2.0, 3.0]:
        leakage = single_query_min_entropy_leakage(noise_std=sigma, tick=0.1)
        results = np.array([simulate_one_attack(sigma, rng) for _ in range(trials)])
        print(
            f"{sigma:>14.2f} | {leakage:>22.3f} | "
            f"{results.mean():>12.1f} | {np.median(results):>12.1f} | {results.std():>10.1f}"
        )

    print("\nReference baselines:")
    print("  Constant-time check  -> 1-query leakage = 1.000 bits, expected tries = 5000.5")
    print(f"  Noiseless early-exit -> 1-query leakage = {math.log2(5):.3f} bits")


if __name__ == "__main__":
    main()
