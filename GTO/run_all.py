#!/usr/bin/env python3
"""
GTO 求解器 —— 三步训练管线

运行方式:
  # Step 1: Kuhn Poker CFR (CPU, 几秒)
  python run_all.py --step 1 --game kuhn --iter 100000

  # Step 2: Leduc Poker CFR (CPU, 几分钟)
  python run_all.py --step 1 --game leduc --iter 500000 --algo mccfr_external

  # Step 3: PyTorch CFR Demo (GPU, 验证 pipeline)
  python run_all.py --step 2 --iter 10000

  # Step 4: Deep CFR Demo (GPU, 验证 NN 训练)
  python run_all.py --step 3 --iter 5000

  # 完整管线
  python run_all.py --step all --iter 10000
"""

import sys
import os
import argparse
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def check_gpu():
    """检查 GPU 是否可用"""
    try:
        import torch
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            print(f"\n  [GPU] {props.name}")
            print(f"  [GPU] VRAM: {props.total_mem / 1024**3:.1f} GB")
            print(f"  [GPU] CUDA: {torch.version.cuda}")
            return True
        else:
            print("\n  [WARNING] CUDA not available, using CPU")
            return False
    except ImportError:
        print("\n  [WARNING] PyTorch not installed, GPU check skipped")
        return False


def run_step1(game: str = "kuhn", iterations: int = 100000,
              algorithm: str = "cfr_plus"):
    """
    第1步: 教学级 CFR (Kuhn / Leduc)

    纯 CPU, 收敛到已知 Nash 均衡
    """
    print(f"\n{'#'*60}")
    print(f"#  STEP 1: Teaching CFR — {game.title()} Poker")
    print(f"{'#'*60}")

    from cfr.trainer import train_kuhn, train_leduc

    t0 = time.time()

    if game == "kuhn":
        cfr = train_kuhn(iterations, algorithm=algorithm, verbose=True)
    else:
        cfr = train_leduc(iterations, algorithm=algorithm, verbose=True)

    elapsed = time.time() - t0

    # 保存模型
    model_path = f"data/{game}_{algorithm}.pkl"
    cfr.save(model_path)

    exploit = cfr.compute_exploitability()
    print(f"\n  Final Exploitability: {exploit:.6f}")
    print(f"  Training Time: {elapsed:.1f}s")
    print(f"  Model saved: {model_path}")

    return cfr


def run_step2(iterations: int = 10000):
    """
    第2步: PyTorch 向量化 CFR (GPU 单场景)

    验证向量化遗憾更新在 GPU 上的性能
    """
    print(f"\n{'#'*60}")
    print(f"#  STEP 2: PyTorch CFR — Vectorized Regret Updates")
    print(f"{'#'*60}")

    check_gpu()

    from solver.pytorch_cfr import train_pytorch_cfr_demo

    t0 = time.time()
    solver = train_pytorch_cfr_demo(iterations)
    elapsed = time.time() - t0

    print(f"\n  Training Time: {elapsed:.1f}s")
    print(f"  Iterations/sec: {iterations / elapsed:.0f}")

    return solver


def run_step3(iterations: int = 5000, feature_dim: int = 48,
              num_actions: int = 5):
    """
    第3步: Deep CFR (GPU — 4090 甜区)

    神经网络近似遗憾值
    """
    print(f"\n{'#'*60}")
    print(f"#  STEP 3: Deep CFR — NN Approximation")
    print(f"{'#'*60}")

    check_gpu()

    from deep_cfr.trainer import deep_cfr_demo

    t0 = time.time()
    trainer = deep_cfr_demo(iterations, feature_dim, num_actions)
    elapsed = time.time() - t0

    print(f"\n  Training Time: {elapsed:.1f}s")
    print(f"  Iterations/sec: {iterations / elapsed:.0f}")

    # 保存模型
    trainer.save("data/deep_cfr_demo.pt")

    return trainer


def run_all(iterations: int = 10000):
    """运行完整管线"""
    print(f"\n{'='*60}")
    print(f"  GTO Solver — Full Pipeline")
    print(f"{'='*60}")

    check_gpu()

    # Step 1: Kuhn Poker
    print("\n" + "="*60)
    print("  Step 1: Kuhn Poker CFR (CPU Warm-up)")
    print("="*60)
    cfr1 = run_step1("kuhn", 50000, "cfr_plus")

    # Step 2: PyTorch CFR
    print("\n" + "="*60)
    print("  Step 2: PyTorch Vectorized CFR")
    print("="*60)
    solver = run_step2(iterations // 2)

    # Step 3: Deep CFR
    print("\n" + "="*60)
    print("  Step 3: Deep CFR (NN-based)")
    print("="*60)
    trainer = run_step3(iterations // 2)

    print(f"\n{'='*60}")
    print(f"  ✅ 完整管线完成！")
    print(f"{'='*60}")

    return cfr1, solver, trainer


def main():
    parser = argparse.ArgumentParser(
        description="GTO Solver — CFR / PyTorch CFR / Deep CFR Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_all.py --step 1 --game kuhn         # Kuhn Poker CFR
  python run_all.py --step 1 --game leduc        # Leduc Poker CFR
  python run_all.py --step 2                     # PyTorch CFR Demo
  python run_all.py --step 3                     # Deep CFR Demo
  python run_all.py --step all                   # Full Pipeline
        """
    )

    parser.add_argument("--step", type=str, default="all",
                       choices=["1", "2", "3", "all"],
                       help="Pipeline step (1=CFR, 2=PyTorch CFR, 3=Deep CFR, all=full)")

    parser.add_argument("--game", type=str, default="kuhn",
                       choices=["kuhn", "leduc"],
                       help="Game for Step 1")

    parser.add_argument("--iter", type=int, default=100000,
                       help="Number of iterations")

    parser.add_argument("--algo", type=str, default="cfr_plus",
                       choices=["cfr", "cfr_plus", "mccfr_external", "mccfr_outcome"],
                       help="CFR algorithm variant")

    parser.add_argument("--feature-dim", type=int, default=48,
                       help="Feature dimension for Deep CFR")

    parser.add_argument("--num-actions", type=int, default=5,
                       help="Number of actions for synthetic data")

    args = parser.parse_args()

    # 创建 data 目录
    os.makedirs("data", exist_ok=True)

    if args.step == "1":
        run_step1(args.game, args.iter, args.algo)
    elif args.step == "2":
        run_step2(args.iter)
    elif args.step == "3":
        run_step3(args.iter, args.feature_dim, args.num_actions)
    else:
        run_all(args.iter)


if __name__ == "__main__":
    main()
