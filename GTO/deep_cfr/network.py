"""
Deep CFR 神经网络

用神经网络近似 CFR 中的遗憾值和策略

架构:
- Advantage Network: 输入信息集特征, 输出每个动作的优势值
- 轻量级: MLP with Residual connections
- 适合 4090: 小网络 + 大批量训练
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Tuple, Optional


class ResidualBlock(nn.Module):
    """残差块"""

    def __init__(self, dim: int, dropout: float = 0.1):
        super().__init__()
        self.fc1 = nn.Linear(dim, dim)
        self.fc2 = nn.Linear(dim, dim)
        self.norm1 = nn.LayerNorm(dim)
        self.norm2 = nn.LayerNorm(dim)
        self.dropout = nn.Dropout(dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        identity = x
        x = self.norm1(x)
        x = F.relu(self.fc1(x))
        x = self.dropout(x)
        x = self.norm2(x)
        x = self.fc2(x)
        x = self.dropout(x)
        return x + identity


class AdvantageNetwork(nn.Module):
    """
    优势网络 —— 近似遗憾值

    输入: information set features
    输出: 每个动作的 advantage (等效于 CFR 的 counterfactual regret)
    """

    def __init__(self,
                 input_dim: int,
                 num_actions: int,
                 hidden_dim: int = 256,
                 num_residual_blocks: int = 3,
                 dropout: float = 0.1):
        """
        Args:
            input_dim: 信息集特征维度
            num_actions: 动作数
            hidden_dim: 隐藏层维度
            num_residual_blocks: 残差块数量
            dropout: Dropout 比例
        """
        super().__init__()

        self.input_dim = input_dim
        self.num_actions = num_actions
        self.hidden_dim = hidden_dim

        # 输入映射
        self.input_fc = nn.Linear(input_dim, hidden_dim)
        self.input_norm = nn.LayerNorm(hidden_dim)

        # 残差块
        self.res_blocks = nn.ModuleList([
            ResidualBlock(hidden_dim, dropout)
            for _ in range(num_residual_blocks)
        ])

        # 输出头: 每个动作的优势值
        self.advantage_head = nn.Linear(hidden_dim, num_actions)

        # 初始化
        self._init_weights()

    def _init_weights(self):
        """Xavier 初始化"""
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.xavier_uniform_(m.weight, gain=0.5)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Args:
            x: [batch_size, input_dim] 信息集特征
        Returns:
            advantages: [batch_size, num_actions] 动作优势值
        """
        x = self.input_fc(x)
        x = self.input_norm(x)
        x = F.relu(x)

        for res_block in self.res_blocks:
            x = res_block(x)

        advantages = self.advantage_head(x)
        return advantages

    def get_strategy(self, x: torch.Tensor,
                     temperature: float = 1.0) -> torch.Tensor:
        """
        从优势值计算策略 (regret matching)

        Args:
            x: 输入特征
            temperature: 温度参数 (1.0 = 标准 regret matching)

        Returns:
            strategy: [batch_size, num_actions] 概率分布
        """
        advantages = self.forward(x)
        # Regret matching: 只保留正优势值
        pos_advantages = torch.clamp(advantages, min=0) / temperature
        sums = pos_advantages.sum(dim=1, keepdim=True)
        strategy = torch.where(
            sums > 1e-10,
            pos_advantages / sums,
            torch.ones_like(pos_advantages) / self.num_actions
        )
        return strategy

    def get_action_values(self, x: torch.Tensor) -> torch.Tensor:
        """获取动作值 (用于 CFR 训练)"""
        return self.forward(x)


class StrategyNetwork(nn.Module):
    """
    策略网络 —— 直接从状态到策略
    用于 Deep CFR 中的平均策略学习
    """

    def __init__(self, input_dim: int, num_actions: int,
                 hidden_dim: int = 128, num_layers: int = 3):
        super().__init__()

        self.input_dim = input_dim
        self.num_actions = num_actions

        layers = []
        prev_dim = input_dim
        for i in range(num_layers - 1):
            layers.append(nn.Linear(prev_dim, hidden_dim))
            layers.append(nn.LayerNorm(hidden_dim))
            layers.append(nn.ReLU())
            layers.append(nn.Dropout(0.1))
            prev_dim = hidden_dim

        layers.append(nn.Linear(prev_dim, num_actions))
        self.net = nn.Sequential(*layers)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Returns:
            [batch_size, num_actions] 概率分布 (softmax)
        """
        logits = self.net(x)
        return F.softmax(logits, dim=1)


def create_card_features(hole_ranks: torch.Tensor,
                         hole_suited: torch.Tensor,
                         board_ranks: torch.Tensor = None,
                         pot_ratio: torch.Tensor = None,
                         position: torch.Tensor = None) -> torch.Tensor:
    """
    将牌面信息转换为网络输入特征

    Args:
        hole_ranks: [B, 2] 两张底牌的 rank (2-14)
        hole_suited: [B] 是否同花 (0/1)
        board_ranks: [B, 5] 公共牌 rank (用 0 填充)
        pot_ratio: [B] 底池比
        position: [B] 位置 (0=OOP, 1=IP)

    Returns:
        [B, feature_dim] 特征向量
    """
    features = []

    # 底牌特征
    features.append(hole_ranks.float() / 14.0)  # [B, 2]
    features.append(hole_suited.unsqueeze(1))  # [B, 1]

    # 公共牌特征
    if board_ranks is not None:
        features.append(board_ranks.float() / 14.0)  # [B, 5]
    else:
        features.append(torch.zeros(hole_ranks.shape[0], 5,
                                    device=hole_ranks.device))

    # 局面特征
    if pot_ratio is not None:
        features.append(pot_ratio.unsqueeze(1))
    else:
        features.append(torch.zeros(hole_ranks.shape[0], 1,
                                    device=hole_ranks.device))

    if position is not None:
        features.append(position.float().unsqueeze(1))
    else:
        features.append(torch.zeros(hole_ranks.shape[0], 1,
                                    device=hole_ranks.device))

    return torch.cat(features, dim=1)
