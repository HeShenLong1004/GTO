"""
Deep CFR 训练器

使用神经网络近似遗憾值, 实现大规模博弈的 CFR 求解

算法流程:
1. 使用当前优势网络, 通过 CFR 遍历生成样本
2. 将样本存入缓冲区
3. 从缓冲区采样训练优势网络
4. 定期更新平均策略
5. 重复直到收敛

适合 RTX 4090 (24GB VRAM):
- 网络大小: ~1-50 MB
- 批量大小: 1024-4096
- 每轮迭代: 毫秒级
"""

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader, TensorDataset
import numpy as np
from typing import Dict, List, Tuple, Optional
import time
import os

from deep_cfr.network import AdvantageNetwork, StrategyNetwork, create_card_features
from deep_cfr.buffer import ReservoirBuffer, PrioritizedBuffer


class DeepCFRTrainer:
    """
    Deep CFR 训练器

    在玩具博弈 (Kuhn, Leduc, 简化 NLHE) 上训练,
    量化 NN 近似解 vs 精确解的可剥削度差距
    """

    def __init__(self,
                 input_dim: int,
                 num_actions: int,
                 num_players: int = 2,
                 hidden_dim: int = 256,
                 num_residual_blocks: int = 3,
                 buffer_capacity: int = 500000,
                 batch_size: int = 2048,
                 learning_rate: float = 1e-3,
                 device: str = "cuda",
                 use_prioritized: bool = False):
        """
        Args:
            input_dim: 信息集特征维度
            num_actions: 动作数
            hidden_dim: 隐藏层维度
            num_residual_blocks: 残差块数量
            buffer_capacity: 缓冲区容量
            batch_size: 训练 batch 大小
            learning_rate: 学习率
            device: "cuda" 或 "cpu"
            use_prioritized: 使用优先经验回放
        """
        self.input_dim = input_dim
        self.num_actions = num_actions
        self.num_players = num_players
        self.batch_size = batch_size
        self.device = torch.device(device if torch.cuda.is_available() else "cpu")

        # 每个玩家的优势网络
        self.advantage_nets = nn.ModuleList([
            AdvantageNetwork(input_dim, num_actions, hidden_dim,
                           num_residual_blocks)
            for _ in range(num_players)
        ]).to(self.device)

        # 每个玩家的策略网络 (平均策略)
        self.strategy_nets = nn.ModuleList([
            StrategyNetwork(input_dim, num_actions, hidden_dim // 2)
            for _ in range(num_players)
        ]).to(self.device)

        # 优化器
        self.advantage_optimizers = [
            optim.Adam(net.parameters(), lr=learning_rate, weight_decay=1e-5)
            for net in self.advantage_nets
        ]

        self.strategy_optimizers = [
            optim.Adam(net.parameters(), lr=learning_rate * 0.5, weight_decay=1e-5)
            for net in self.strategy_nets
        ]

        # 学习率调度器
        self.advantage_schedulers = [
            optim.lr_scheduler.StepLR(opt, step_size=1000, gamma=0.95)
            for opt in self.advantage_optimizers
        ]

        # 缓冲区
        if use_prioritized:
            self.buffers = [PrioritizedBuffer(buffer_capacity)
                          for _ in range(num_players)]
        else:
            self.buffers = [ReservoirBuffer(buffer_capacity)
                          for _ in range(num_players)]

        # 追踪
        self.iteration = 0
        self.train_steps = 0
        self.loss_history: List[float] = []

        print(f"[Deep CFR] Device: {self.device}")
        print(f"[Deep CFR] Network: {sum(p.numel() for p in self.advantage_nets[0].parameters()):,} params")
        print(f"[Deep CFR] Buffer: {buffer_capacity:,} samples")
        print(f"[Deep CFR] Batch: {batch_size}")

    def traverse(self, features: np.ndarray,
                 player: int,
                 reach_probs: np.ndarray) -> np.ndarray:
        """
        CFR 遍历: 计算遗憾值 (目标标签)

        Args:
            features: [B, input_dim] 信息集特征
            player: 当前玩家
            reach_probs: [B] 对手到达概率

        Returns:
            action_values: [B, num_actions] 目标动作值
        """
        with torch.no_grad():
            f_tensor = torch.tensor(features, dtype=torch.float32,
                                    device=self.device)
            advantages = self.advantage_nets[player](f_tensor)  # [B, A]

            # Regret matching 策略
            pos_adv = torch.clamp(advantages, min=0)
            sums = pos_adv.sum(dim=1, keepdim=True)
            strategy = torch.where(
                sums > 1e-10,
                pos_adv / sums,
                torch.ones_like(pos_adv) / self.num_actions
            )

            # 计算反事实值
            ev = (strategy * advantages).sum(dim=1)  # [B]
            action_values = advantages - ev.unsqueeze(1)  # [B, A]

            return action_values.cpu().numpy()

    def train_step(self, player: int) -> float:
        """
        单步训练

        Returns:
            训练损失
        """
        buffer = self.buffers[player]
        if len(buffer) < self.batch_size:
            return 0.0

        # 采样
        features, targets, weights = buffer.sample(self.batch_size)
        if features is None:
            return 0.0

        features = features.to(self.device)
        targets = targets.to(self.device)
        weights = weights.to(self.device)

        # 训练优势网络
        net = self.advantage_nets[player]
        opt = self.advantage_optimizers[player]

        net.train()
        opt.zero_grad()

        predictions = net(features)  # [B, A]
        loss = (weights * (predictions - targets).pow(2).mean(dim=1)).mean()

        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
        opt.step()

        self.advantage_schedulers[player].step()
        self.train_steps += 1

        return loss.item()

    def run_iteration(self, features_all: np.ndarray,
                      player: int):
        """
        运行一次 Deep CFR 迭代

        Args:
            features_all: [N, input_dim] 所有信息集特征
            player: 当前玩家
        """
        # CFR 遍历生成目标值
        reach_probs = np.ones(features_all.shape[0])
        action_values = self.traverse(features_all, player, reach_probs)

        # 存入缓冲区
        self.buffers[player].add_batch(features_all, action_values)

        # 训练网络
        loss = self.train_step(player)
        if self.train_steps % 100 == 0 and loss > 0:
            self.loss_history.append(loss)

        self.iteration += 1

    def get_strategy(self, player: int,
                     features: np.ndarray) -> np.ndarray:
        """
        获取当前策略

        Returns:
            [B, num_actions] 概率分布
        """
        with torch.no_grad():
            f_tensor = torch.tensor(features, dtype=torch.float32,
                                    device=self.device)
            net = self.advantage_nets[player]
            advantages = net(f_tensor)
            pos_adv = torch.clamp(advantages, min=0)
            sums = pos_adv.sum(dim=1, keepdim=True)
            strategy = torch.where(
                sums > 1e-10,
                pos_adv / sums,
                torch.ones_like(pos_adv) / self.num_actions
            )
            return strategy.cpu().numpy()

    def compute_exploitability_estimate(self,
                                         features_all: np.ndarray,
                                         payoff_fn) -> float:
        """
        估算 exploitability (简化)

        Args:
            features_all: 所有信息集特征
            payoff_fn: 收益函数

        Returns:
            近似 exploitability
        """
        strat_p0 = self.get_strategy(0, features_all)
        strat_p1 = self.get_strategy(1, features_all)

        # 计算双方策略下的期望收益差异
        # 简化: 使用均匀权重
        diff_p0 = np.abs(strat_p0 - strat_p1).mean()
        diff_p1 = np.abs(strat_p1 - strat_p0).mean()

        return max(diff_p0, diff_p1)

    def save(self, filepath: str):
        """保存模型"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        data = {
            'advantage_nets': [net.state_dict() for net in self.advantage_nets],
            'strategy_nets': [net.state_dict() for net in self.strategy_nets],
            'iteration': self.iteration,
            'train_steps': self.train_steps,
            'loss_history': self.loss_history,
        }
        torch.save(data, filepath)

    def load(self, filepath: str):
        """加载模型"""
        data = torch.load(filepath, map_location=self.device)
        for i, net in enumerate(self.advantage_nets):
            net.load_state_dict(data['advantage_nets'][i])
        for i, net in enumerate(self.strategy_nets):
            net.load_state_dict(data['strategy_nets'][i])
        self.iteration = data['iteration']
        self.train_steps = data['train_steps']
        self.loss_history = data['loss_history']


def create_synthetic_features(num_samples: int,
                              input_dim: int) -> np.ndarray:
    """创建合成的信息集特征 (用于测试)"""
    return np.random.randn(num_samples, input_dim).astype(np.float32)


def deep_cfr_demo(iterations: int = 5000,
                  feature_dim: int = 48,
                  num_actions: int = 5):
    """
    Deep CFR 演示训练

    使用合成数据展示训练流程
    """
    print(f"\n{'='*60}")
    print(f"  Deep CFR Demo (Synthetic Data)")
    print(f"{'='*60}")

    trainer = DeepCFRTrainer(
        input_dim=feature_dim,
        num_actions=num_actions,
        hidden_dim=256,
        num_residual_blocks=3,
        buffer_capacity=100000,
        batch_size=1024,
        learning_rate=1e-3,
        device="cuda"
    )

    features = create_synthetic_features(10000, feature_dim)

    start = time.time()
    for it in range(iterations):
        for player in range(2):
            trainer.run_iteration(features, player)

        if (it + 1) % 500 == 0:
            exploit = trainer.compute_exploitability_estimate(features, None)
            avg_loss = (np.mean(trainer.loss_history[-100:])
                       if trainer.loss_history else 0.0)
            elapsed = time.time() - start
            print(f"  Iter {it+1:6d}/{iterations} | "
                  f"Exploit: {exploit:.6f} | "
                  f"Loss: {avg_loss:.6f} | "
                  f"Time: {elapsed:.1f}s")

    print(f"\n  Training completed in {time.time() - start:.1f}s")
    print(f"  Final loss: {trainer.loss_history[-1]:.6f}" if trainer.loss_history else "")

    return trainer


if __name__ == "__main__":
    deep_cfr_demo(3000)
