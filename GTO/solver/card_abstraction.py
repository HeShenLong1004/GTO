"""
NLHE 牌面抽象模块 —— 牌面分桶 (Bucketing)

将大量牌面组合归约为有限桶数, 使博弈树可管理。

策略:
- 翻牌前: 169 种起手牌 (或更多)
- 翻牌后: 用 EHS (Effective Hand Strength) 或 EHS² 分桶
- 使用 k-means 聚类或等距分桶
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Set
from itertools import combinations
from collections import defaultdict


# 52 张牌的索引
SUITS = ['s', 'h', 'd', 'c']
RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', 'T', 'J', 'Q', 'K', 'A']
RANK_TO_IDX = {r: i for i, r in enumerate(RANKS)}  # 2=0, ..., A=12


class CardAbstraction:
    """
    牌面抽象器

    功能:
    - 翻牌前: 169 种手牌分类
    - 翻牌后: EHS 分桶
    """

    def __init__(self, preflop_buckets: int = 169, 
                 flop_buckets: int = 200,
                 turn_buckets: int = 500,
                 river_buckets: int = 500):
        self.preflop_buckets = preflop_buckets
        self.flop_buckets = flop_buckets
        self.turn_buckets = turn_buckets
        self.river_buckets = river_buckets

        # 预计算桶映射
        self.preflop_map: Dict[str, int] = {}
        self._build_preflop_abstraction()

    def _build_preflop_abstraction(self):
        """构建翻牌前 169 种手牌映射"""
        bucket = 0
        # 对子: AA, KK, ..., 22
        for r in RANKS[::-1]:
            key = f"{r}{r}"
            self.preflop_map[key] = bucket
            bucket += 1

        # 同花连牌: AKs, KQs, ..., 32s
        for i in range(len(RANKS) - 1, 0, -1):
            for j in range(i - 1, -1, -1):
                key = f"{RANKS[i]}{RANKS[j]}s"
                self.preflop_map[key] = bucket
                bucket += 1

        # 异色: AKo, KQo, ..., 32o
        for i in range(len(RANKS) - 1, 0, -1):
            for j in range(i - 1, -1, -1):
                key = f"{RANKS[i]}{RANKS[j]}o"
                self.preflop_map[key] = bucket
                bucket += 1

    def get_preflop_bucket(self, hand_str: str) -> int:
        """
        获取翻牌前手牌桶
        hand_str: "AKs", "AA", "KJo"
        """
        if hand_str in self.preflop_map:
            return self.preflop_map[hand_str]
        # fallback: 反转试试
        h = hand_str
        if len(h) == 3:
            rev = f"{h[1]}{h[0]}{h[2]}"
            return self.preflop_map.get(rev, 0)
        return 0

    @staticmethod
    def hand_to_preflop_str(card1: str, card2: str) -> str:
        """两张牌转 169 表示法"""
        r1, s1 = card1[0], card1[1]
        r2, s2 = card2[0], card2[1]

        # 大牌在前
        if RANK_TO_IDX[r1] < RANK_TO_IDX[r2]:
            r1, r2 = r2, r1
            s1, s2 = s2, s1

        if r1 == r2:
            return f"{r1}{r2}"
        elif s1 == s2:
            return f"{r1}{r2}s"
        else:
            return f"{r1}{r2}o"

    def get_postflop_bucket(self, hole_cards: List[str],
                            board: List[str],
                            street: int = 0) -> int:
        """
        翻牌后牌面分桶 (简化版 EHS 估计)

        street: 0=flop, 1=turn, 2=river
        """
        # 简化: 基于牌力估计
        strength = self._estimate_hand_strength(hole_cards, board)
        num_buckets = [self.flop_buckets, self.turn_buckets, self.river_buckets][street]
        bucket = min(int(strength * num_buckets), num_buckets - 1)
        return bucket

    @staticmethod
    def _estimate_hand_strength(hole_cards: List[str],
                                board: List[str]) -> float:
        """
        简化牌力估计 (0~1)
        基于高牌、对子、听牌等启发式
        """
        all_cards = hole_cards + board
        ranks = [c[0] for c in all_cards]
        suits = [c[1] for c in all_cards]

        # 最高牌
        max_rank = max(RANK_TO_IDX[r] for r in ranks)

        # 对子检测
        rank_counts = defaultdict(int)
        for r in ranks:
            rank_counts[r] += 1
        pairs = sum(1 for count in rank_counts.values() if count >= 2)
        trips = sum(1 for count in rank_counts.values() if count >= 3)

        # 同花检测
        suit_counts = defaultdict(int)
        for s in suits:
            suit_counts[s] += 1
        flush_draw = max(suit_counts.values()) >= 4
        flush = max(suit_counts.values()) >= 5

        # 顺子检测简化
        straight_draw = False
        sorted_ranks = sorted(set(RANK_TO_IDX[r] for r in ranks))
        for i in range(len(sorted_ranks) - 4):
            if sorted_ranks[i + 4] - sorted_ranks[i] <= 4:
                straight_draw = True
                break

        # 启发式强度
        score = max_rank / 12.0 * 0.3  # high card: 30%
        score += min(pairs * 0.15, 0.3)  # pairs: up to 30%
        score += trips * 0.2  # trips: 20%
        score += flush * 0.2  # flush: 20%
        score += flush_draw * 0.08  # flush draw: 8%
        score += straight_draw * 0.05  # straight draw: 5%

        return min(score, 1.0)

    def get_num_buckets(self, street: int) -> int:
        """返回某街段的桶数"""
        if street == -1:  # preflop
            return self.preflop_buckets
        elif street == 0:  # flop
            return self.flop_buckets
        elif street == 1:  # turn
            return self.turn_buckets
        else:  # river
            return self.river_buckets
