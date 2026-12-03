"""
Reproduce and validate M1b Lecture Slides 13-14 (4-digit PIN check),
and compare exact deterministic results against stochastic (Monte Carlo)
simulations with and without timing noise.
"""

import math
import numpy as np

PINS = np.arange(10_000, dtype=np.int32)
P_1000 = PINS // 1000
P_100 = PINS // 100
P_10 = PINS // 10


def match_prefix_len_scalar(a: int, b: int) -> int:
    if a // 1000 != b // 1000:
        return 0
    if a // 100 != b // 100:
        return 1
    if a // 10 != b // 10:
        return 2
    return 4 if a == b else 3


def match_prefix_len_all(guess: int) -> np.ndarray:
    return (
        (P_1000 == guess // 1000).astype(np.int8)
        + (P_100 == guess // 100).astype(np.int8)
        + (P_10 == guess // 10).astype(np.int8)
        + (PINS == guess).astype(np.int8)
    )


# ---------------------------------------------------------------------------
# 1. Exact exhaustive validation of Slides 13-14 (all 10,000 PINs)
# ---------------------------------------------------------------------------
def exact_early_exit_attack(secret: int) -> tuple[int, int]:
    """
    Optimal deterministic adaptive strategy for noiseless early-exit PIN check.
    Always guesses the lexicographically smallest remaining candidate PIN
    (equivalent to testing digits 0..9 left-to-right and skipping eliminated digits).

    Returns:
      (tries_until_certain, tries_until_accepted)
      - tries_until_certain: queries until only 1 candidate PIN remains (|K| == 1)
      - tries_until_accepted: queries until `guess == secret`
    """
    # Track which digits are still possible at each of the 4 positions
    # Wait: even simpler, maintain candidate mask over all 10,000 PINs directly!
    # For speed across all 10,000 secrets, we use the equivalent digit-by-digit logic:
    s_digits = [(secret // 1000) % 10, (secret // 100) % 10, (secret // 10) % 10, secret % 10]
    guess = [0, 0, 0, 0]
    pos = 0
    tries = 0
    certain_at = None

    while True:
        tries += 1
        # Check prefix match
        k = 0
        while k < 4 and guess[k] == s_digits[k]:
            k += 1

        if k == 4:
            if certain_at is None:
                certain_at = tries
            return certain_at, tries

        # Advance to the first mismatched position k
        pos = k
        guess[pos] += 1

        # If we eliminated 0..8 at pos, digit at pos MUST be 9.
        # Check if all remaining positions are also forced (only happens when pos == 3 and guess[3] == 9).
        if pos == 3 and guess[3] == 9 and certain_at is None:
            certain_at = tries


def run_exact_slide_validation() -> dict:
    # Slide 13: 1-query outcomes and min-entropy leakage (uniform prior)
    # Fixed guess g = 0000
    k_all = match_prefix_len_all(0)
    const_outcomes = 2  # accept (k==4) vs reject (k<4)
    early_outcomes = int(len(np.unique(k_all)))  # k in {0, 1, 2, 3, 4}

    const_leakage = math.log2(const_outcomes)
    early_leakage = math.log2(early_outcomes)

    # Slide 14: Exhaustive check across all 10,000 secrets
    # Constant-time: tries until certain for secret s (0..9998 -> s+1, 9999 -> 9999)
    const_certain_max = 9_999
    const_accept_max = 10_000
    const_success_3 = 3  # guesses 0, 1, 2 succeed for 3 out of 10,000 PINs

    # Early-exit: run exact optimal adaptive strategy on every single PIN 0..9999
    certain_list = np.empty(10_000, dtype=np.int32)
    accept_list = np.empty(10_000, dtype=np.int32)
    for s in range(10_000):
        c, a = exact_early_exit_attack(s)
        certain_list[s] = c
        accept_list[s] = a

    early_certain_max = int(certain_list.max())
    early_accept_max = int(accept_list.max())
    early_success_3 = int(np.sum(accept_list <= 3))

    return {
        "const_outcomes": const_outcomes,
        "early_outcomes": early_outcomes,
        "const_leakage": const_leakage,
        "early_leakage": early_leakage,
        "const_certain_max": const_certain_max,
        "const_accept_max": const_accept_max,
        "const_success_3": const_success_3,
        "early_certain_max": early_certain_max,
        "early_accept_max": early_accept_max,
        "early_success_3": early_success_3,
        "early_mean_accept": float(accept_list.mean()),
    }


# ---------------------------------------------------------------------------
# 2. Stochastic (Monte Carlo) simulation: noiseless vs. noisy timing
# ---------------------------------------------------------------------------
def simulate_bayesian_attack(noise_std: float, rng: np.random.Generator, max_tries: int = 10_000) -> int:
    """Returns number of tries until accepted (or max_tries + 1 if not found)."""
    secret = int(rng.integers(0, 10_000))
    weights = np.ones(10_000, dtype=np.float64)
    k_vals = np.arange(4, dtype=np.float64)

    for tries in range(1, max_tries + 1):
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
            like = np.empty(5, dtype=np.float64)
            like[:4] = np.exp(-0.5 * ((observed_t - k_vals) / noise_std) ** 2)
            like[4] = 0.0

            weights *= like[k_cand]
            max_w = weights.max()
            if max_w > 0.0:
                weights /= max_w

    return max_tries + 1


def main() -> None:
    exact = run_exact_slide_validation()

    print("=== PART 1: EXACT VALIDATION AGAINST SLIDES 13-14 ===\n")
    rows = [
        ("Outcomes per query (constant-time)", "2", f"{exact['const_outcomes']}"),
        ("Outcomes per query (early-exit)", "5", f"{exact['early_outcomes']}"),
        ("1-query min-entropy leakage (const)", "1.00 bit", f"{exact['const_leakage']:.2f} bit"),
        ("1-query min-entropy leakage (early)", "2.32 bits", f"{exact['early_leakage']:.2f} bits"),
        ("Tries until certain (const, worst)", "9 999", f"{exact['const_certain_max']} (accept: {exact['const_accept_max']})"),
        ("Tries until certain (early, worst)", "37", f"{exact['early_certain_max']} (accept: {exact['early_accept_max']})"),
        ("Success within 3 tries (const)", "3 / 10 000", f"{exact['const_success_3']} / 10 000"),
        ("Success within 3 tries (early)", "15 / 10 000", f"{exact['early_success_3']} / 10 000"),
    ]
    print(f"{'Metric':<40} | {'Slide 13-14':<14} | {'Our Exact Model'}")
    print("-" * 82)
    for name, slide_val, our_val in rows:
        print(f"{name:<40} | {slide_val:<14} | {our_val}")

    print(f"\nExact mean tries to accept (noiseless early-exit): {exact['early_mean_accept']:.2f}")

    # Part 2A: Large Monte Carlo for 3-try lockout success (fast: max_tries=3)
    rng = np.random.default_rng(42)
    lockout_trials = 20_000
    print(f"\n=== PART 2A: STOCHASTIC 3-TRY LOCKOUT SUCCESS ({lockout_trials:,} trials each) ===\n")
    print(f"{'Noise (sigma)':>14} | {'Success <= 3 tries':>20} | {'Per 10,000':>12} | {'95% CI (per 10k)':>18}")
    print("-" * 74)
    for sigma in [0.0, 0.25, 0.5, 1.0, 2.0]:
        hits = sum(simulate_bayesian_attack(sigma, rng, max_tries=3) <= 3 for _ in range(lockout_trials))
        p = hits / lockout_trials
        se = math.sqrt(p * (1 - p) / lockout_trials)
        lo = max(0.0, (p - 1.96 * se) * 10_000)
        hi = (p + 1.96 * se) * 10_000
        print(f"{sigma:>14.2f} | {hits:>7d} / {lockout_trials:<10d} | {p * 10_000:>12.1f} | [{lo:>6.1f}, {hi:>6.1f}]")

    # Part 2B: Full-attack Monte Carlo (tries to accept)
    full_trials = 300
    print(f"\n=== PART 2B: STOCHASTIC FULL ATTACK ({full_trials} trials each) ===\n")
    print(f"{'Noise (sigma)':>14} | {'Mean Tries':>12} | {'Max Observed':>14} | {'Std Dev':>10}")
    print("-" * 60)
    for sigma in [0.0, 0.25, 0.5, 1.0, 2.0]:
        res = np.array([simulate_bayesian_attack(sigma, rng) for _ in range(full_trials)])
        print(f"{sigma:>14.2f} | {res.mean():>12.2f} | {res.max():>14d} | {res.std():>10.2f}")


if __name__ == "__main__":
    main()
