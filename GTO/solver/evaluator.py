"""
NLHE 手牌评估器

计算手牌强度、胜率、EHS (Effective Hand Strength)
用于牌面分桶和策略评估
"""

import numpy as np
from typing import List, Tuple, Optional
from collections import defaultdict


RANK_VALUES = {'2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
               '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14}

# 7-card hand ranks (Cactus Kev's algorithm simplified)
HAND_RANK_NAMES = [
    "High Card", "One Pair", "Two Pair", "Three of a Kind",
    "Straight", "Flush", "Full House", "Four of a Kind",
    "Straight Flush", "Royal Flush"
]


class HandEvaluator:
    """手牌评估器"""

    @staticmethod
    def evaluate_7cards(cards: List[str]) -> Tuple[int, str]:
        """
        评估 7 张牌中最强的 5 张牌组合
        返回: (rank_category, description)

        简化的评估: 返回 (hand_rank, desc)
        hand_rank: 0-9 (越高越好)
        """
        if len(cards) < 5:
            return (0, "Incomplete")

        ranks = [c[0] for c in cards]
        suits = [c[1] for c in cards]

        rank_counts = defaultdict(int)
        for r in ranks:
            rank_counts[r] += 1
        suit_counts = defaultdict(int)
        for s in suits:
            suit_counts[s] += 1

        counts = sorted(rank_counts.values(), reverse=True)

        # 同花
        flush_suit = None
        for s, count in suit_counts.items():
            if count >= 5:
                flush_suit = s
                break

        # 顺子
        has_straight, high_straight = HandEvaluator._check_straight(ranks)

        # Royal Flush / Straight Flush
        if flush_suit and has_straight:
            flush_ranks = [RANK_VALUES[c[0]] for c in cards if c[1] == flush_suit]
            flush_straight, flush_high = HandEvaluator._check_straight_ranks(flush_ranks)
            if flush_straight:
                if flush_high == 14:
                    return (9, "Royal Flush")
                return (8, f"Straight Flush, {flush_high} high")

        # 四条
        if counts[0] >= 4:
            return (7, "Four of a Kind")

        # 葫芦
        if counts[0] >= 3 and len(counts) >= 2 and counts[1] >= 2:
            return (6, "Full House")

        # 同花
        if flush_suit:
            return (5, f"Flush")

        # 顺子
        if has_straight:
            return (4, f"Straight")

        # 三条
        if counts[0] >= 3:
            return (3, "Three of a Kind")

        # 两对
        if counts[0] >= 2 and len(counts) >= 2 and counts[1] >= 2:
            return (2, "Two Pair")

        # 一对
        if counts[0] >= 2:
            return (1, "One Pair")

        # 高牌
        high = max(RANK_VALUES[r] for r in ranks)
        return (0, f"High Card {high}")

    @staticmethod
    def _check_straight(ranks: List[str]) -> Tuple[bool, int]:
        """检查是否有顺子"""
        rank_vals = [RANK_VALUES[r] for r in ranks]
        return HandEvaluator._check_straight_ranks(rank_vals)

    @staticmethod
    def _check_straight_ranks(rank_vals: List[int], min_count: int = 5) -> Tuple[bool, int]:
        """检查是否有顺子（从数值列表）"""
        unique = sorted(set(r for r in rank_vals if r > 0), reverse=True)
        for i in range(len(unique) - min_count + 1):
            if unique[i] - unique[i + min_count - 1] == min_count - 1:
                return (True, unique[i])
        # 检查 A-2-3-4-5
        if {14, 2, 3, 4, 5}.issubset(set(rank_vals)):
            return (True, 5)
        return (False, 0)

    @staticmethod
    def estimate_equity(hole_cards: List[str], board: List[str],
                        num_opponents: int = 1,
                        num_samples: int = 500) -> float:
        """
        估算胜率 (Monte Carlo)
        
        Args:
            hole_cards: 两张底牌
            board: 公共牌 (0-5 张)
            num_opponents: 对手数量
            num_samples: 采样次数
        
        Returns:
            估计胜率 (0-1)
        """
        import random
        
        known_cards = set(hole_cards + board)
        all_cards = [f"{r}{s}" for r in '23456789TJQKA' for s in 'shdc']
        remaining = [c for c in all_cards if c not in known_cards]

        wins = 0
        for _ in range(num_samples):
            # 随机发牌补全
            sample = random.sample(remaining, 5 - len(board) + 2 * num_opponents)
            new_board = board + sample[:5 - len(board)]
            opponent_cards = []
            my_rank = HandEvaluator.evaluate_7cards(hole_cards + new_board)[0]

            won = True
            for o in range(num_opponents):
                opp_hole = sample[5 - len(board) + 2 * o:5 - len(board) + 2 * o + 2]
                opp_rank = HandEvaluator.evaluate_7cards(opp_hole + new_board)[0]
                if opp_rank > my_rank:
                    won = False
                    break
                elif opp_rank == my_rank:
                    # 简化: 视为平局，不算赢
                    won = False
                    break

            if won:
                wins += 1

        return wins / num_samples

    @staticmethod
    def get_rank_name(rank: int) -> str:
        """获取牌型名称"""
        if 0 <= rank < len(HAND_RANK_NAMES):
            return HAND_RANK_NAMES[rank]
        return "Unknown"
