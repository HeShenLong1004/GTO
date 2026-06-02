"""
PyTorch 向量化 CFR 求解器 —— 利用 GPU 加速遗憾计算

核心思路:
- 将 CFR 的遗憾更新操作向量化为张量运算
- 利用 PyTorch 在 GPU 上进行批量计算
- 支持动作抽象和牌面分桶
- 适合 RTX 4090 (24GB VRAM)

支持的博弈树大小:
- 牌面桶: ~200-500
- 动作: ~5-6
- 决策点: ~10^4-10^5
"""

import torch
import numpy as np
from typing import Dict, List, Tuple, Optional
from collections import defaultdict
import time


class PyTorchCFRSolver:
    """
    PyTorch 加速的 CFR 求解器

    使用张量存储策略和遗憾值,
    在 GPU 上进行批量更新
    """

    def __init__(self,
                 num_buckets: int,
                 num_actions: int,
                 num_players: int = 2,
                 device: str = "cuda",
                 use_cfr_plus: bool = True):
        """
        Args:
            num_buckets: 牌面桶数
            num_actions: 动作数
            num_players: 玩家数
            device: "cuda" 或 "cpu"
            use_cfr_plus: 使用 CFR+ 变种
        """
        self.num_buckets = num_buckets
        self.num_actions = num_actions
        self.num_players = num_players
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")
        self.use_cfr_plus = use_cfr_plus

        if device == "cuda" and not torch.cuda.is_available():
            print("[WARNING] CUDA not available, falling back to CPU")
            self.device = torch.device("cpu")

        # 遗憾表: [player, bucket, action]
        self.regret_sum = torch.zeros(
            (num_players, num_buckets, num_actions),
            dtype=torch.float32, device=self.device
        )

        # 策略和: [player, bucket, action]
        self.strategy_sum = torch.zeros(
            (num_players, num_buckets, num_actions),
            dtype=torch.float32, device=self.device
        )

        self.iteration = 0

        print(f"[PyTorch CFR] Device: {self.device}")
        print(f"[PyTorch CFR] Buckets: {num_buckets}, Actions: {num_actions}")
        if self.device.type == "cuda":
            print(f"[PyTorch CFR] GPU Memory: "
                  f"{torch.cuda.get_device_properties(0).total_mem / 1024**3:.1f} GB")

    def get_strategy(self, player: int, bucket: int) -> torch.Tensor:
        """
        Regret Matching: 将正遗憾转为策略
        返回: [num_actions] 概率分布
        """
        regrets = self.regret_sum[player, bucket]
        pos_regret = torch.clamp(regrets, min=0)
        total = pos_regret.sum()
        if total > 1e-10:
            return pos_regret / total
        else:
            return torch.ones(self.num_actions, device=self.device) / self.num_actions

    def get_strategies_batch(self, player: int,
                             buckets: torch.Tensor) -> torch.Tensor:
        """
        批量获取策略
        buckets: [batch_size] 桶索引
        返回: [batch_size, num_actions] 策略矩阵
        """
        regrets = self.regret_sum[player][buckets]  # [B, A]
        pos_regret = torch.clamp(regrets, min=0)
        totals = pos_regret.sum(dim=1, keepdim=True)  # [B, 1]
        strategies = torch.where(
            totals > 1e-10,
            pos_regret / totals,
            torch.ones_like(pos_regret) / self.num_actions
        )
        return strategies

    def update_regret(self, player: int, bucket: int,
                      action_values: torch.Tensor,
                      strategy: torch.Tensor,
                      weight: float = 1.0):
        """
        更新遗憾值

        Args:
            player: 玩家索引
            bucket: 牌面桶
            action_values: [num_actions] 各动作的反事实值
            strategy: [num_actions] 当前策略
            weight: CFR 到达权重
        """
        ev = torch.dot(strategy, action_values)
        instant_regret = action_values - ev

        if self.use_cfr_plus:
            self.regret_sum[player, bucket] += instant_regret * weight
            self.regret_sum[player, bucket] = torch.clamp(
                self.regret_sum[player, bucket], min=0)
        else:
            self.regret_sum[player, bucket] += instant_regret * weight

        # 累加策略用于平均
        self.strategy_sum[player, bucket] += strategy * weight

    def update_regret_batch(self, player: int,
                            buckets: torch.Tensor,
                            action_values: torch.Tensor,
                            strategies: torch.Tensor,
                            weights: torch.Tensor):
        """
        批量更新遗憾

        Args:
            buckets: [B] 桶索引
            action_values: [B, A] 各动作的反事实值
            strategies: [B, A] 当前策略
            weights: [B] 到达权重
        """
        # 计算 EV
        ev = (strategies * action_values).sum(dim=1)  # [B]
        instant_regret = action_values - ev.unsqueeze(1)  # [B, A]

        # 加权累加遗憾
        weighted_regret = instant_regret * weights.unsqueeze(1)  # [B, A]
        self.regret_sum[player][buckets] += weighted_regret

        if self.use_cfr_plus:
            self.regret_sum[player][buckets] = torch.clamp(
                self.regret_sum[player][buckets], min=0)

        # 累加策略
        weighted_strategy = strategies * weights.unsqueeze(1)
        self.strategy_sum[player][buckets] += weighted_strategy

    def get_average_strategy(self, player: int, bucket: int) -> torch.Tensor:
        """获取平均策略"""
        strat_sum = self.strategy_sum[player, bucket]
        total = strat_sum.sum()
        if total > 1e-10:
            return strat_sum / total
        return torch.ones(self.num_actions, device=self.device) / self.num_actions

    def get_all_average_strategies(self, player: int) -> torch.Tensor:
        """获取所有桶的平均策略 [B, A]"""
        totals = self.strategy_sum[player].sum(dim=1, keepdim=True)
        return torch.where(
            totals > 1e-10,
            self.strategy_sum[player] / totals,
            torch.ones_like(self.strategy_sum[player]) / self.num_actions
        )

    def compute_exploitability_estimate(self,
                                        payoff_matrix: torch.Tensor) -> float:
        """
        近似 exploitability

        Args:
            payoff_matrix: [B, A, A] 双方策略下的收益矩阵

        Returns:
            exploitability (单位: pot fractions)
        """
        with torch.no_grad():
            strat_p0 = self.get_all_average_strategies(0)  # [B, A]
            strat_p1 = self.get_all_average_strategies(1)  # [B, A]

            # P0 的期望收益
            ev_p0 = torch.einsum('bx,bxy,by->b', strat_p0, payoff_matrix, strat_p1)
            mean_ev = ev_p0.mean().item()

            # P0 最佳响应: max_x sum_y payoff[b,x,y] * strat_p1[b,y]
            action_vals_p0 = torch.einsum('bxy,by->bx', payoff_matrix, strat_p1)
            best_vs_p1 = action_vals_p0.max(dim=1).values  # [B]
            exploit_p0 = best_vs_p1.mean().item() - mean_ev

            # P1 最佳响应: min_y sum_x payoff[b,x,y] * strat_p0[b,x]
            action_vals_p1 = torch.einsum('bxy,bx->by', payoff_matrix, strat_p0)
            best_vs_p0 = action_vals_p1.min(dim=1).values  # [B]
            exploit_p1 = mean_ev - best_vs_p0.mean().item()

            return max(exploit_p0, exploit_p1)

    def save(self, filepath: str):
        """保存模型到文件"""
        data = {
            'regret_sum': self.regret_sum.cpu().numpy(),
            'strategy_sum': self.strategy_sum.cpu().numpy(),
            'iteration': self.iteration,
            'use_cfr_plus': self.use_cfr_plus,
            'num_buckets': self.num_buckets,
            'num_actions': self.num_actions,
        }
        import pickle
        import os
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)

    def load(self, filepath: str):
        """加载模型"""
        import pickle
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        self.regret_sum = torch.tensor(data['regret_sum'],
                                       dtype=torch.float32, device=self.device)
        self.strategy_sum = torch.tensor(data['strategy_sum'],
                                         dtype=torch.float32, device=self.device)
        self.iteration = data['iteration']
        self.use_cfr_plus = data.get('use_cfr_plus', True)


def create_random_payoff_matrix(num_buckets: int, num_actions: int,
                                device: str = "cuda") -> torch.Tensor:
    """
    创建随机收益矩阵 (用于测试)
    [B, A, A] = P0 动作 x P1 动作 下的 P0 收益
    """
    return torch.randn(num_buckets, num_actions, num_actions,
                       device=device) * 0.1


def train_pytorch_cfr_demo(iterations: int = 10000):
    """演示 PyTorch CFR 训练"""
    print(f"\n{'='*60}")
    print(f"  PyTorch CFR Demo (Random Payoff Matrix)")
    print(f"{'='*60}")

    num_buckets = 500
    num_actions = 5

    solver = PyTorchCFRSolver(num_buckets, num_actions, device="cuda")
    payoff = create_random_payoff_matrix(num_buckets, num_actions, solver.device)

    start = time.time()
    for it in range(iterations):
        solver.iteration = it

        for player in range(2):
            buckets = torch.arange(num_buckets, device=solver.device)
            strategies = solver.get_strategies_batch(player, buckets)

            if player == 0:
                # payoff[b, a, c] * strategy[b, c] -> [b, a]
                action_values = torch.einsum('bac,bc->ba', payoff, strategies)
            else:
                # -payoff[b, a, c] * strategy[b, a] -> [b, c]
                action_values = -torch.einsum('bac,ba->bc', payoff, strategies)

            weights = torch.ones(num_buckets, device=solver.device)
            solver.update_regret_batch(player, buckets, action_values,
                                       strategies, weights)

        if (it + 1) % 1000 == 0:
            exploit = solver.compute_exploitability_estimate(payoff)
            elapsed = time.time() - start
            print(f"  Iter {it+1:8d}/{iterations} | "
                  f"Exploit: {exploit:.6f} | "
                  f"Time: {elapsed:.1f}s")

    print(f"\n  Training completed in {time.time() - start:.1f}s")
    return solver


if __name__ == "__main__":
    train_pytorch_cfr_demo(5000)
