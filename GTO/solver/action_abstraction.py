"""
NLHE 动作抽象模块

将连续的下注空间离散化为少数几个尺寸:
- 1-2 个下注尺寸 (+ check/fold/call)
- 典型: 1/3 pot, 2/3 pot, pot, all-in
"""

from typing import List, Tuple, Optional
from enum import IntEnum


class ActionType(IntEnum):
    FOLD = 0
    CHECK = 1
    CALL = 2
    BET_SMALL = 3    # 1/3 pot
    BET_MEDIUM = 4   # 2/3 pot  
    BET_LARGE = 5    # pot
    ALL_IN = 6       # all-in


class ActionAbstraction:
    """
    动作抽象器

    将下注尺寸离散化为有限动作
    """

    # 默认下注尺寸 (以 pot 的分数表示)
    DEFAULT_BET_SIZES = [0.33, 0.66, 1.0]

    def __init__(self, bet_sizes: List[float] = None,
                 max_raises_per_street: int = 4,
                 enable_all_in: bool = True,
                 stack_size: float = 100.0):
        """
        Args:
            bet_sizes: 下注尺寸列表 (以 pot 为基准)
            max_raises_per_street: 每条街最多加注次数
            enable_all_in: 是否包含 all-in 选项
            stack_size: 起始筹码量
        """
        self.bet_sizes = bet_sizes or self.DEFAULT_BET_SIZES
        self.max_raises = max_raises_per_street
        self.enable_all_in = enable_all_in
        self.stack_size = stack_size

    def get_actions(self, pot: float, current_bet: float,
                    player_stack: float, raises_this_street: int,
                    is_first_to_act: bool) -> List[Tuple[ActionType, float]]:
        """
        获取当前局面下的合法动作

        Returns:
            [(ActionType, bet_amount), ...]
        """
        actions = []

        # Fold (如果面对下注)
        if current_bet > 0:
            actions.append((ActionType.FOLD, 0))

        # Call (如果面对下注)
        if current_bet > 0:
            call_amount = current_bet
            if call_amount <= player_stack:
                actions.append((ActionType.CALL, call_amount))

        # Check (如果无人下注或有 check 权利)
        if current_bet == 0:
            actions.append((ActionType.CHECK, 0))

        # Bet/Raise
        if raises_this_street < self.max_raises:
            for size in self.bet_sizes:
                bet_amount = pot * size
                # 面对下注时, 最小加注为当前下注的 2 倍
                if current_bet > 0:
                    bet_amount = max(pot * size + current_bet,
                                   current_bet * 2)
                if bet_amount <= player_stack:
                    action_type = (ActionType.BET_SMALL if size <= 0.4
                                   else ActionType.BET_MEDIUM if size <= 0.7
                                   else ActionType.BET_LARGE)
                    actions.append((action_type, bet_amount))

            # All-in
            if self.enable_all_in and player_stack > 0:
                actions.append((ActionType.ALL_IN, player_stack))

        # 去重
        seen = set()
        unique_actions = []
        for act, amt in actions:
            key = (act, round(amt, 2))
            if key not in seen:
                seen.add(key)
                unique_actions.append((act, amt))

        return unique_actions

    def get_default_actions(self) -> List[ActionType]:
        """返回简化动作列表 (用于小型博弈树)"""
        return [
            ActionType.FOLD,
            ActionType.CHECK,
            ActionType.CALL,
            ActionType.BET_SMALL,
            ActionType.BET_LARGE,
        ]

    def get_action_count(self) -> int:
        """返回抽象动作数量"""
        return len(self.get_default_actions())

    @staticmethod
    def action_to_string(action: ActionType, amount: float = 0) -> str:
        """动作转字符串"""
        names = {
            ActionType.FOLD: "FOLD",
            ActionType.CHECK: "CHECK",
            ActionType.CALL: f"CALL {amount:.1f}" if amount > 0 else "CALL",
            ActionType.BET_SMALL: f"BET_S {amount:.1f}",
            ActionType.BET_MEDIUM: f"BET_M {amount:.1f}",
            ActionType.BET_LARGE: f"BET_L {amount:.1f}",
            ActionType.ALL_IN: "ALL_IN",
        }
        return names.get(action, f"ACT_{int(action)}")


def create_simple_action_space() -> List[str]:
    """创建最简动作空间 (用于测试)"""
    return ["FOLD", "CHECK", "CALL", "BET_33", "BET_100"]
