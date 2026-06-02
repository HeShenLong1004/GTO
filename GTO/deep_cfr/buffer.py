"""
Deep CFR 经验缓冲区

存储 CFR 遍历产生的 (info_set, action_values) 样本,
用于训练神经网络
"""

import torch
import numpy as np
from typing import List, Tuple, Optional
from collections import deque
import random


class ReservoirBuffer:
    """
    蓄水池采样缓冲区

    使用固定容量 + 蓄水池采样,
    保证样本的均匀性, 同时控制内存占用
    """

    def __init__(self, capacity: int = 500000):
        """
        Args:
            capacity: 缓冲区容量
        """
        self.capacity = capacity
        self.buffer: List[Tuple[np.ndarray, np.ndarray, float]] = []
        self.size = 0
        self.total_added = 0

    def add(self, features: np.ndarray, targets: np.ndarray,
            weight: float = 1.0):
        """
        添加样本

        Args:
            features: 信息集特征 [feature_dim]
            targets: 目标动作值 [num_actions]
            weight: 样本权重
        """
        self.total_added += 1

        if self.size < self.capacity:
            self.buffer.append((features.copy(), targets.copy(), weight))
            self.size += 1
        else:
            # 蓄水池采样
            idx = random.randint(0, self.total_added - 1)
            if idx < self.capacity:
                self.buffer[idx] = (features.copy(), targets.copy(), weight)

    def add_batch(self, features: np.ndarray, targets: np.ndarray,
                  weights: np.ndarray = None):
        """
        批量添加

        Args:
            features: [B, feature_dim]
            targets: [B, num_actions]
            weights: [B] 或 None
        """
        if weights is None:
            weights = np.ones(features.shape[0])

        for i in range(features.shape[0]):
            self.add(features[i], targets[i], float(weights[i]))

    def sample(self, batch_size: int) -> Tuple[torch.Tensor,
                                                torch.Tensor,
                                                torch.Tensor]:
        """
        采样一个 batch

        Returns:
            features: [batch_size, feature_dim]
            targets: [batch_size, num_actions]
            weights: [batch_size]
        """
        if self.size == 0:
            return None, None, None

        indices = random.choices(range(self.size), k=batch_size)
        features_list = []
        targets_list = []
        weights_list = []

        for idx in indices:
            f, t, w = self.buffer[idx]
            features_list.append(f)
            targets_list.append(t)
            weights_list.append(w)

        return (torch.tensor(np.stack(features_list), dtype=torch.float32),
                torch.tensor(np.stack(targets_list), dtype=torch.float32),
                torch.tensor(weights_list, dtype=torch.float32))

    def clear(self):
        """清空缓冲区"""
        self.buffer.clear()
        self.size = 0
        self.total_added = 0

    def __len__(self) -> int:
        return self.size


class PrioritizedBuffer:
    """
    优先经验回放缓冲区

    根据 TD-error 调整采样优先级,
    提高学习效率
    """

    def __init__(self, capacity: int = 200000, alpha: float = 0.6,
                 beta: float = 0.4, beta_increment: float = 0.001):
        self.capacity = capacity
        self.alpha = alpha  # 优先级指数
        self.beta = beta    # 重要性采样指数
        self.beta_increment = beta_increment

        self.buffer = []
        self.priorities = np.zeros(capacity, dtype=np.float32)
        self.position = 0
        self.size = 0
        self.max_priority = 1.0

    def add(self, features: np.ndarray, targets: np.ndarray,
            weight: float = 1.0):
        """添加样本 (优先级初始为 max)"""
        if self.size < self.capacity:
            self.buffer.append((features.copy(), targets.copy(), weight))
            self.size += 1
        else:
            self.buffer[self.position] = (features.copy(), targets.copy(), weight)

        self.priorities[self.position] = self.max_priority
        self.position = (self.position + 1) % self.capacity

    def add_batch(self, features: np.ndarray, targets: np.ndarray,
                  weights: np.ndarray = None):
        """批量添加"""
        if weights is None:
            weights = np.ones(features.shape[0])
        for i in range(features.shape[0]):
            self.add(features[i], targets[i], float(weights[i]))

    def sample(self, batch_size: int) -> Tuple[torch.Tensor,
                                                torch.Tensor,
                                                torch.Tensor,
                                                np.ndarray]:
        """
        采样 (带优先级)

        Returns:
            features, targets, weights, indices
        """
        if self.size == 0:
            return None, None, None, None

        probs = self.priorities[:self.size] ** self.alpha
        probs /= probs.sum()

        indices = np.random.choice(self.size, size=min(batch_size, self.size),
                                   p=probs, replace=False)

        total = self.size
        weights = (total * probs[indices]) ** (-self.beta)
        weights /= weights.max()

        features_list = []
        targets_list = []

        for idx in indices:
            f, t, _ = self.buffer[idx]
            features_list.append(f)
            targets_list.append(t)

        self.beta = min(1.0, self.beta + self.beta_increment)

        return (torch.tensor(np.stack(features_list), dtype=torch.float32),
                torch.tensor(np.stack(targets_list), dtype=torch.float32),
                torch.tensor(weights, dtype=torch.float32),
                indices)

    def update_priorities(self, indices: np.ndarray, td_errors: np.ndarray):
        """更新优先级"""
        for idx, error in zip(indices, td_errors):
            self.priorities[idx] = abs(error) + 1e-6
            self.max_priority = max(self.max_priority, self.priorities[idx])

    def clear(self):
        self.buffer.clear()
        self.priorities.fill(0)
        self.position = 0
        self.size = 0

    def __len__(self) -> int:
        return self.size
