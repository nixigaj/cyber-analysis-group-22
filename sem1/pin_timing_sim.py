"""
Simple simulation of a 4-digit early-exit PIN check with noisy/coarse timing.

Two parts:
1. Exact single-query min-entropy leakage (Smith 2009) as timing noise increases.
2. Monte Carlo simulation of a Bayesian attacker guessing the PIN with noisy timing.
"""

import math
import random


def match_prefix_len(a: int, b: int) -> int:
    """How many leading digits of two 4-digit PINs (0..9999) match before early exit."""
    if a // 1000 != b // 1000:
        return 0
    if a // 100 != b // 100:
        return 1
    if a // 10 != b // 10:
        return 2
    return 4 if a == b else 3


def normal_cdf(x: float, mean: float, std: float) -> float:
    return 0.5 * (1.0 + math.erf((x - mean) / (std * math.sqrt(2.0))))


def normal_pdf(x: float, mean: float, std: float) -> float:
    return math.exp(-0.5 * ((x - mean) / std) ** 2) / (std * math.sqrt(2.0 * math.pi))


# ---------------------------------------------------------------------------
# PART 1: Exact single-query min-entropy leakage (Smith 2009)
# ---------------------------------------------------------------------------
def single_query_min_entropy_leakage(noise_std: float, tick: float = 0.25) -> float:
    """
    Model:
      - Secret H is a uniform 4-digit PIN (10,000 values).
      - Adversary submits one fixed guess (e.g. '0000') and observes:
          (a) accept/reject, and
          (b) execution time T = k + Normal(0, noise_std), rounded to 'tick'.
      - k in {0, 1, 2, 3, 4} is the number of matching prefix digits.

    Returns exact min-entropy leakage in bits: H_inf(H) - H_inf(H | L).
    """
    n_pins = 10_000

    # If k == 4, the system returns "accept" (always uniquely identifies 1 PIN).
    # If k in {0, 1, 2, 3}, the system returns "reject" + quantized time bucket.
    if noise_std == 0:
        # Pure deterministic clock rounding: count how many distinct buckets k=0..3 map to
        distinct_reject_buckets = len({round(k / tick) for k in range(4)})
        total_equiv_classes = 1 + distinct_reject_buckets  # +1 for "accept"
        return math.log2(total_equiv_classes)

    # Noisy timing: sum max_k P(bucket | k) over all time buckets covering [-6*std, 3 + 6*std]
    lo = int(math.floor((-6 * noise_std) / tick))
    hi = int(math.ceil((3 + 6 * noise_std) / tick))

    sum_max_probs = 0.0
    for b in range(lo, hi + 1):
        left = (b - 0.5) * tick
        right = (b + 0.5) * tick
        best_p = max(
            normal_cdf(right, mean=k, std=noise_std)
            - normal_cdf(left, mean=k, std=noise_std)
            for k in range(4)
        )
        sum_max_probs += best_p

    # Conditional vulnerability V(H | L) = (1 / N) * (1 [for accept] + sum_max_probs)
    v_prior = 1.0 / n_pins
    v_cond = (1.0 + sum_max_probs) / n_pins
    return math.log2(v_cond / v_prior)


# ---------------------------------------------------------------------------
# PART 2: Monte Carlo simulation of an adaptive Bayesian attacker
# ---------------------------------------------------------------------------
def simulate_one_attack(noise_std: float, rng: random.Random) -> int:
    """
    Simulate one attacker trying to find a random 4-digit PIN (0..9999).
    Each wrong guess leaks noisy timing: T = match_prefix_len(secret, guess) + Normal(0, noise_std).
    The attacker updates probabilities using Bayes' rule and always guesses the most likely PIN.
    """
    secret = rng.randrange(10_000)

    # Start with uniform belief over all 10,000 PINs
    weights = [1.0] * 10_000

    for tries in range(1, 10_001):
        # Pick the PIN with the highest posterior probability (tried PINs have weight 0)
        guess = max(range(10_000), key=weights.__getitem__)
        if guess == secret:
            return tries
        weights[guess] = 0.0

        # System leaks noisy timing for the rejected guess
        k_true = match_prefix_len(secret, guess)
        if noise_std == 0:
            # Exact timing: keep only candidates with the exact same prefix match length
            for cand in range(10_000):
                if weights[cand] > 0.0 and match_prefix_len(cand, guess) != k_true:
                    weights[cand] = 0.0
        else:
            observed_t = k_true + rng.gauss(0.0, noise_std)
            # Precompute likelihood for k = 0, 1, 2, 3 (only 4 numbers!)
            like = [normal_pdf(observed_t, mean=k, std=noise_std) for k in range(4)]

            # Bayes update: posterior proportional to prior * likelihood
            max_w = 0.0
            for cand in range(10_000):
                w = weights[cand]
                if w > 0.0:
                    w *= like[match_prefix_len(cand, guess)]
                    weights[cand] = w
                    if w > max_w:
                        max_w = w

            # Rescale weights to prevent floating-point underflow
            if max_w > 0.0:
                inv = 1.0 / max_w
                weights = [w * inv for w in weights]

    return 10_000


def main() -> None:
    rng = random.Random(42)  # Fixed seed for reproducibility
    trials = 20

    print(f"{'Noise (sigma)':>14} | {'1-Query Leakage (bits)':>22} | {'Avg Tries (Monte Carlo)':>23}")
    print("-" * 66)

    for sigma in [0.0, 0.25, 0.5, 1.0, 2.0]:
        leakage = single_query_min_entropy_leakage(noise_std=sigma, tick=0.1)
        avg_tries = sum(simulate_one_attack(sigma, rng) for _ in range(trials)) / trials
        print(f"{sigma:>14.2f} | {leakage:>22.3f} | {avg_tries:>23.1f}")

    print("\nReference baselines:")
    print("  Constant-time check  -> 1-query leakage = 1.000 bits, expected tries = 5000.5")
    print(f"  Noiseless early-exit -> 1-query leakage = {math.log2(5):.3f} bits")


if __name__ == "__main__":
    main()
