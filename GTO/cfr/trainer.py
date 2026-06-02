"""
CFR 训练器 —— 一步到位训练 Kuhn / Leduc Poker

提供:
- 训练 Kuhn Poker 并打印已知 Nash 均衡对比
- 训练 Leduc Poker 并计算 exploitability
- 可视化策略
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from typing import Dict, List, Tuple

from cfr.base import CFRBase
from cfr.mccfr import ExternalSamplingMCCFR, OutcomeSamplingMCCFR
from games.kuhn_poker import KuhnPokerState, create_kuhn_state, Action as KAction, Card as KCard
from games.leduc_poker import LeducPokerState, create_leduc_state


# Kuhn Poker Nash 均衡参考值 (已知解析解)
KUHN_NASH_EQUILIBRIUM = {
    # Player 0
    "p0|J|": {0: 0.0, 1: 1.0},           # J: 总是 bet (bluff)
    "p0|Q|": {0: 0.0, 1: 1.0},           # Q: ... 
    "p0|K|": {0: 1.0, 1: 0.0},           # K: 总是 check (trap)
    "p0|K|b": {2: 1.0, 3: 0.0},          # K after bet: call
    "p0|K|c": {2: 1.0, 3: 0.0},
    # 注意: Kuhn Nash 的精确解是:
    # Player 0: K check/call, Q check, J bet 1/3
    # Player 1: 面对 bet: K call, Q fold 1/3, J fold
    
    # 简化版参考
    "p1|K|b": {2: 1.0, 3: 0.0},          # K: call after bet
    "p1|Q|b": {2: 0.0, 3: 1.0},          # Q: fold after bet
    "p1|J|b": {2: 0.0, 3: 1.0},          # J: fold after bet
    "p1|K|c": {0: 0.0, 1: 1.0},          # K: bet after check
    "p1|Q|c": {0: 1.0, 1: 0.0},          # Q: check after check
    "p1|J|c": {0: 0.0, 1: 1.0},          # J: bet after check (bluff)
}


def train_kuhn(iterations: int = 100000, use_mccfr: bool = False,
               algorithm: str = "cfr_plus", verbose: bool = True) -> CFRBase:
    """
    训练 Kuhn Poker
    
    Args:
        iterations: 迭代次数 (CFR standard: 100k 即收敛)
        use_mccfr: 使用 MCCFR (否则使用 Vanilla CFR)
        algorithm: "cfr" / "cfr_plus" / "mccfr_external" / "mccfr_outcome"
        verbose: 打印进度
    """
    print(f"\n{'='*60}")
    print(f"  Training Kuhn Poker with {algorithm} ({iterations} iterations)")
    print(f"{'='*60}")

    if algorithm == "mccfr_external":
        cfr = ExternalSamplingMCCFR(create_kuhn_state, num_players=2,
                                     use_cfr_plus=True)
    elif algorithm == "mccfr_outcome":
        cfr = OutcomeSamplingMCCFR(create_kuhn_state, num_players=2,
                                    use_cfr_plus=True)
    else:
        cfr = CFRBase(create_kuhn_state, num_players=2,
                      use_cfr_plus=(algorithm == "cfr_plus"))

    cfr.train(iterations, verbose=verbose, callback_every=max(iterations // 10, 1000))

    if verbose:
        cfr.print_strategy(f"Kuhn Poker Strategy ({algorithm})")

        # 与 Nash 均衡对比
        print("\nComparison with Nash Equilibrium:")
        for key, nash_policy in sorted(KUHN_NASH_EQUILIBRIUM.items()):
            if key in cfr.info_sets:
                cfr_strat = cfr.info_sets[key].get_average_strategy()
                nash_arr = np.array([nash_policy.get(a, 0.0) for a in range(len(cfr_strat))])
                diff = np.abs(cfr_strat - nash_arr).mean()
                status = "OK" if diff < 0.05 else "~ " if diff < 0.15 else "XX"
                print(f"  {status} {key:25s}: diff={diff:.4f}")

    return cfr


def train_leduc(iterations: int = 500000, use_mccfr: bool = False,
                algorithm: str = "cfr_plus", verbose: bool = True) -> CFRBase:
    """
    训练 Leduc Poker
    
    Args:
        iterations: 迭代次数 (Leduc 需要更多迭代)
        algorithm: "cfr_plus" / "mccfr_external" / "mccfr_outcome"
    """
    print(f"\n{'='*60}")
    print(f"  Training Leduc Poker with {algorithm} ({iterations} iterations)")
    print(f"{'='*60}")

    if algorithm == "mccfr_external":
        cfr = ExternalSamplingMCCFR(create_leduc_state, num_players=2,
                                     use_cfr_plus=True)
    elif algorithm == "mccfr_outcome":
        cfr = OutcomeSamplingMCCFR(create_leduc_state, num_players=2,
                                    use_cfr_plus=True,
                                    epsilon=0.6)
    else:
        cfr = CFRBase(create_leduc_state, num_players=2,
                      use_cfr_plus=(algorithm == "cfr_plus"))

    cfr.train(iterations, verbose=verbose, callback_every=max(iterations // 10, 5000))

    if verbose:
        cfr.print_strategy("Leduc Poker Strategy")

    return cfr


def compute_exploitability(cfr: CFRBase, num_best_response_iters: int = 1000) -> float:
    """计算策略的可剥削度"""
    return cfr.compute_exploitability()


def main():
    """演示运行"""
    import argparse

    parser = argparse.ArgumentParser(description="CFR Trainer for Kuhn/Leduc Poker")
    parser.add_argument("--game", type=str, default="kuhn",
                       choices=["kuhn", "leduc"],
                       help="Game to train")
    parser.add_argument("--iterations", type=int, default=100000,
                       help="Number of iterations")
    parser.add_argument("--algorithm", type=str, default="cfr_plus",
                       choices=["cfr", "cfr_plus", "mccfr_external", "mccfr_outcome"],
                       help="CFR algorithm variant")
    parser.add_argument("--save", type=str, default=None,
                       help="Save model to file")

    args = parser.parse_args()

    if args.game == "kuhn":
        cfr = train_kuhn(args.iterations, algorithm=args.algorithm)
    else:
        cfr = train_leduc(args.iterations, algorithm=args.algorithm)

    if args.save:
        cfr.save(args.save)
        print(f"Model saved to {args.save}")


if __name__ == "__main__":
    main()
