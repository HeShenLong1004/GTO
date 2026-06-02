"""
GTO策略引擎
基于预计算的GTO策略表提供策略推荐
"""

from enum import Enum
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import json
import os

class Action(Enum):
    """可用动作"""
    FOLD = "弃牌"
    CHECK = "过牌"
    CALL = "跟注"
    BET = "下注"
    RAISE = "加注"
    ALL_IN = "全下"

class Street(Enum):
    """街段"""
    PREFLOP = "翻牌前"
    FLOP = "翻牌"
    TURN = "转牌"
    RIVER = "河牌"

@dataclass
class StrategyAction:
    """策略动作推荐"""
    action: Action
    frequency: float  # 执行频率 0-100%
    description: str = ""

@dataclass
class GTOStrategy:
    """GTO策略推荐结果"""
    hand: str
    position: str
    street: Street
    situation: str
    actions: List[StrategyAction]
    ev_loss: Dict[str, float] = None  # 每个动作的EV损失

class GTOEngine:
    """
    GTO策略引擎
    使用预计算的策略表（基于简化GTO求解结果）
    """

    def __init__(self):
        self.strategy_tables = {}
        self._load_strategy_tables()

    def _load_strategy_tables(self):
        """加载策略表"""
        # 翻牌前开池策略 (RFI - Raise First In)
        self.strategy_tables['preflop_rfi'] = self._create_rfi_strategy()
        # 翻牌前面对加注的策略 (vs Open)
        self.strategy_tables['preflop_vs_open'] = self._create_vs_open_strategy()
        # 翻牌前3-bet策略
        self.strategy_tables['preflop_3bet'] = self._create_3bet_strategy()
        # 翻牌后策略（简化）
        self.strategy_tables['postflop'] = self._create_postflop_strategy()

    def _create_rfi_strategy(self) -> Dict:
        """
        创建RFI（第一个加注）策略表
        基于6人桌GTO策略
        返回格式: {position: {hand: [(action, frequency), ...]}}
        """
        strategy = {}

        # UTG (Under The Gun) - 最紧位置，只玩约15%的手牌
        utg_range = {
            # 强对子 - 100%加注
            'AA': [(Action.RAISE, 100)], 'KK': [(Action.RAISE, 100)],
            'QQ': [(Action.RAISE, 100)], 'JJ': [(Action.RAISE, 100)],
            'TT': [(Action.RAISE, 100)],

            # 强高牌 - 100%加注
            'AKs': [(Action.RAISE, 100)], 'AKo': [(Action.RAISE, 100)],
            'AQs': [(Action.RAISE, 100)], 'AQo': [(Action.RAISE, 100)],

            # 中等强度 - 高频率加注
            'AJs': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'KQs': [(Action.RAISE, 90), (Action.FOLD, 10)],
            '99': [(Action.RAISE, 90), (Action.FOLD, 10)],

            # 中等强度 - 混合策略
            'ATs': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'KJs': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'QJs': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'JTs': [(Action.RAISE, 50), (Action.FOLD, 50)],
            'AJo': [(Action.RAISE, 70), (Action.FOLD, 30)],

            # 边缘牌
            'KQo': [(Action.RAISE, 40), (Action.FOLD, 60)],
            '88': [(Action.RAISE, 60), (Action.FOLD, 40)],

            # 其他牌 - 弃牌
            'default': [(Action.FOLD, 100)]
        }
        strategy['UTG'] = utg_range

        # HJ (Hijack) - 中等位置
        hj_range = {
            'AA': [(Action.RAISE, 100)], 'KK': [(Action.RAISE, 100)],
            'QQ': [(Action.RAISE, 100)], 'JJ': [(Action.RAISE, 100)],
            'TT': [(Action.RAISE, 100)], '99': [(Action.RAISE, 100)],
            'AKs': [(Action.RAISE, 100)], 'AKo': [(Action.RAISE, 100)],
            'AQs': [(Action.RAISE, 100)], 'AQo': [(Action.RAISE, 100)],
            'AJs': [(Action.RAISE, 100)], 'KQs': [(Action.RAISE, 100)],
            'KQo': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'AJs': [(Action.RAISE, 100)], 'ATs': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'KJs': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'QJs': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'JTs': [(Action.RAISE, 80), (Action.FOLD, 20)],
            '88': [(Action.RAISE, 100)], '77': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'AJo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'KJo': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'QTs': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'default': [(Action.FOLD, 100)]
        }
        strategy['HJ'] = hj_range

        # CO (Cut Off) - 较松位置
        co_range = {
            'AA': [(Action.RAISE, 100)], 'KK': [(Action.RAISE, 100)],
            'QQ': [(Action.RAISE, 100)], 'JJ': [(Action.RAISE, 100)],
            'TT': [(Action.RAISE, 100)], '99': [(Action.RAISE, 100)],
            '88': [(Action.RAISE, 100)], '77': [(Action.RAISE, 100)],
            'AKs': [(Action.RAISE, 100)], 'AKo': [(Action.RAISE, 100)],
            'AQs': [(Action.RAISE, 100)], 'AQo': [(Action.RAISE, 100)],
            'AJs': [(Action.RAISE, 100)], 'AJo': [(Action.RAISE, 100)],
            'ATs': [(Action.RAISE, 100)], 'ATo': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A9s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'KQs': [(Action.RAISE, 100)], 'KQo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'KJs': [(Action.RAISE, 100)], 'KJo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'KTs': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'QJs': [(Action.RAISE, 100)], 'QJo': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'JTs': [(Action.RAISE, 100)], 'JTo': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'T9s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            '98s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'A9o': [(Action.RAISE, 50), (Action.FOLD, 50)],
            'K9s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'QTs': [(Action.RAISE, 90), (Action.FOLD, 10)],
            '66': [(Action.RAISE, 80), (Action.FOLD, 20)],
            '55': [(Action.RAISE, 70), (Action.FOLD, 30)],
            '44': [(Action.RAISE, 60), (Action.FOLD, 40)],
            '33': [(Action.RAISE, 50), (Action.FOLD, 50)],
            '22': [(Action.RAISE, 50), (Action.FOLD, 50)],
            'default': [(Action.FOLD, 100)]
        }
        strategy['CO'] = co_range

        # BTN (Button) - 最松位置
        btn_range = {
            'AA': [(Action.RAISE, 100)], 'KK': [(Action.RAISE, 100)],
            'QQ': [(Action.RAISE, 100)], 'JJ': [(Action.RAISE, 100)],
            'TT': [(Action.RAISE, 100)], '99': [(Action.RAISE, 100)],
            '88': [(Action.RAISE, 100)], '77': [(Action.RAISE, 100)],
            '66': [(Action.RAISE, 100)], '55': [(Action.RAISE, 100)],
            '44': [(Action.RAISE, 100)], '33': [(Action.RAISE, 100)],
            '22': [(Action.RAISE, 100)],
            'AKs': [(Action.RAISE, 100)], 'AKo': [(Action.RAISE, 100)],
            'AQs': [(Action.RAISE, 100)], 'AQo': [(Action.RAISE, 100)],
            'AJs': [(Action.RAISE, 100)], 'AJo': [(Action.RAISE, 100)],
            'ATs': [(Action.RAISE, 100)], 'ATo': [(Action.RAISE, 100)],
            'A9s': [(Action.RAISE, 100)], 'A9o': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A8s': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'A7s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A6s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'A5s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A4s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A3s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'A2s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'KQs': [(Action.RAISE, 100)], 'KQo': [(Action.RAISE, 100)],
            'KJs': [(Action.RAISE, 100)], 'KJo': [(Action.RAISE, 100)],
            'KTs': [(Action.RAISE, 100)], 'KTo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'K9s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'K8s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'QJs': [(Action.RAISE, 100)], 'QJo': [(Action.RAISE, 100)],
            'QTs': [(Action.RAISE, 100)], 'QTo': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'JTs': [(Action.RAISE, 100)], 'JTo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'T9s': [(Action.RAISE, 100)], 'T8s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            '98s': [(Action.RAISE, 90), (Action.FOLD, 10)],
            '87s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            '76s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            '65s': [(Action.RAISE, 50), (Action.FOLD, 50)],
            '54s': [(Action.RAISE, 40), (Action.FOLD, 60)],
            'default': [(Action.FOLD, 100)]
        }
        strategy['BTN'] = btn_range

        # SB (Small Blind) - 特殊位置
        sb_range = {
            'AA': [(Action.RAISE, 100)], 'KK': [(Action.RAISE, 100)],
            'QQ': [(Action.RAISE, 100)], 'JJ': [(Action.RAISE, 100)],
            'TT': [(Action.RAISE, 100)], '99': [(Action.RAISE, 100)],
            '88': [(Action.RAISE, 100)], '77': [(Action.RAISE, 100)],
            'AKs': [(Action.RAISE, 100)], 'AKo': [(Action.RAISE, 100)],
            'AQs': [(Action.RAISE, 100)], 'AQo': [(Action.RAISE, 100)],
            'AJs': [(Action.RAISE, 100)], 'AJo': [(Action.RAISE, 100)],
            'ATs': [(Action.RAISE, 100)], 'ATo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'A9s': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'A8s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A7s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'A6s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'A5s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'A4s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'A3s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'A2s': [(Action.RAISE, 50), (Action.FOLD, 50)],
            'KQs': [(Action.RAISE, 100)], 'KQo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'KJs': [(Action.RAISE, 100)], 'KJo': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'KTs': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'K9s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            'K8s': [(Action.RAISE, 50), (Action.FOLD, 50)],
            'QJs': [(Action.RAISE, 100)], 'QJo': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'QTs': [(Action.RAISE, 90), (Action.FOLD, 10)],
            'Q9s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            'JTs': [(Action.RAISE, 100)], 'JTo': [(Action.RAISE, 80), (Action.FOLD, 20)],
            'T9s': [(Action.RAISE, 80), (Action.FOLD, 20)],
            '98s': [(Action.RAISE, 70), (Action.FOLD, 30)],
            '87s': [(Action.RAISE, 60), (Action.FOLD, 40)],
            '76s': [(Action.RAISE, 50), (Action.FOLD, 50)],
            '66': [(Action.RAISE, 80), (Action.FOLD, 20)],
            '55': [(Action.RAISE, 70), (Action.FOLD, 30)],
            '44': [(Action.RAISE, 60), (Action.FOLD, 40)],
            '33': [(Action.RAISE, 50), (Action.FOLD, 50)],
            '22': [(Action.RAISE, 40), (Action.FOLD, 60)],
            'default': [(Action.FOLD, 100)]
        }
        strategy['SB'] = sb_range

        return strategy

    def _create_vs_open_strategy(self) -> Dict:
        """创建面对加注的策略（简化版）"""
        # 这里返回简化的策略
        return {
            'BTN_vs_CO': {
                'AA': [(Action.RAISE, 100)],  # 3-bet
                'AKs': [(Action.RAISE, 60), (Action.CALL, 40)],
                'default': [(Action.FOLD, 100)]
            }
        }

    def _create_3bet_strategy(self) -> Dict:
        """创建3-bet策略（简化版）"""
        return {
            'default': {
                'AA': [(Action.RAISE, 100)],
                'KK': [(Action.RAISE, 100)],
                'AKs': [(Action.RAISE, 100)],
                'default': [(Action.FOLD, 100)]
            }
        }

    def _create_postflop_strategy(self) -> Dict:
        """创建翻牌后策略（极大简化）"""
        return {
            'default': {
                'default': [(Action.CHECK, 50), (Action.BET, 50)]
            }
        }

    def get_preflop_strategy(self, hand: str, position: str,
                            situation: str = 'rfi') -> GTOStrategy:
        """
        获取翻牌前GTO策略

        Args:
            hand: 手牌，如 'AA', 'AKs', 'KJo'
            position: 位置，如 'UTG', 'HJ', 'CO', 'BTN', 'SB'
            situation: 情况 'rfi' | 'vs_open' | 'vs_3bet'

        Returns:
            GTOStrategy对象
        """
        hand = hand.upper()
        position = position.upper()

        if situation == 'rfi':
            table = self.strategy_tables.get('preflop_rfi', {})
            pos_strategy = table.get(position, table.get('BTN', {}))

            # 查找手牌策略
            actions = pos_strategy.get(hand, pos_strategy.get('default', [(Action.FOLD, 100)]))

            strategy_actions = [
                StrategyAction(action=a, frequency=freq)
                for a, freq in actions
            ]

            return GTOStrategy(
                hand=hand,
                position=position,
                street=Street.PREFLOP,
                situation=f"RFI ({position})",
                actions=strategy_actions
            )

        # 其他情况返回默认策略
        return GTOStrategy(
            hand=hand,
            position=position,
            street=Street.PREFLOP,
            situation=situation,
            actions=[StrategyAction(Action.FOLD, 100, "默认弃牌")]
        )

    def get_hand_rank(self, hand: str) -> int:
        """获取手牌排名 (1-169)"""
        rank_map = {
            'AA': 1, 'KK': 2, 'QQ': 3, 'JJ': 4, 'AKs': 5, 'TT': 6,
            'AKo': 7, 'AQs': 8, 'AJs': 9, 'KQs': 10, '99': 11,
            'AQo': 12, 'KJs': 13, 'ATs': 14, 'QJs': 15, 'KQo': 16,
            '88': 17, 'KJo': 18, 'A9s': 19, 'ATo': 20, 'QTs': 21,
            # ... 简化版本，只列出前21名
        }
        return rank_map.get(hand.upper(), 85)  # 默认返回中间位置

    def get_position_chart(self, position: str) -> Dict:
        """获取某个位置的开池范围图表数据"""
        position = position.upper()
        table = self.strategy_tables.get('preflop_rfi', {})
        return table.get(position, {})

    def get_hand_color(self, hand: str, position: str) -> str:
        """
        获取手牌在位置图中的颜色
        返回: 'green' | 'yellow' | 'red' | 'gray'
        """
        strategy = self.get_preflop_strategy(hand, position)
        if not strategy.actions:
            return 'gray'

        main_action = strategy.actions[0]
        if main_action.action == Action.RAISE:
            if main_action.frequency >= 80:
                return 'green'  # 总是加注
            elif main_action.frequency >= 40:
                return 'yellow'  # 混合策略
            else:
                return 'red'  # 偶尔加注
        else:
            return 'gray'  # 弃牌


if __name__ == "__main__":
    engine = GTOEngine()

    # 测试
    test_hands = ['AA', 'AKs', 'KJo', 'T9s', '72o']
    for pos in ['UTG', 'HJ', 'CO', 'BTN']:
        print(f"\n=== {pos}位置 ===")
        for hand in test_hands:
            strategy = engine.get_preflop_strategy(hand, pos)
            actions_str = ", ".join([
                f"{a.action.value}({a.frequency}%)" for a in strategy.actions
            ])
            print(f"  {hand}: {actions_str}")
