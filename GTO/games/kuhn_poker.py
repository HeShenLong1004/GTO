"""
Kuhn Poker 实现 —— CFR 入门教学游戏

规则:
- 3 张牌: J, Q, K (通常用 0, 1, 2 表示)
- 2 名玩家, 各发 1 张底牌
- 每人放入 1 个 ante
- 玩家 0 先行动: Check 或 Bet (1)
- 如果 Bet: 玩家 1 可以 Call 或 Fold
- 如果 Check: 玩家 1 可以 Check 或 Bet
    如果 Bet: 玩家 0 可以 Call 或 Fold
- Showdown: 比牌大小, K > Q > J

信息集表示: "player_{id}|card|action_history"
"""

from typing import List, Tuple, Optional, Any
import json
from games.base import GameState


# 动作定义
class Action:
    CHECK = 0
    BET = 1
    CALL = 2
    FOLD = 3

    _names = {0: "CHECK", 1: "BET", 2: "CALL", 3: "FOLD"}

    @classmethod
    def name(cls, action):
        return cls._names.get(action, str(action))


# 牌面定义
class Card:
    J = 0
    Q = 1
    K = 2

    _names = {0: "J", 1: "Q", 2: "K"}

    @classmethod
    def name(cls, card):
        return cls._names.get(card, str(card))


class KuhnPokerState(GameState):
    """Kuhn Poker 状态"""

    def __init__(self,
                 cards: List[int] = None,
                 history: str = "",
                 pot: int = 2,  # 每个玩家放入 1 个 ante
                 current_player: int = -1,  # -1 表示机会节点 (发牌)
                 terminal: bool = False,
                 utilities: List[float] = None):
        self._cards = cards or [0, 0]  # 两张底牌
        self._history = history
        self._pot = pot
        self._current_player = current_player
        self._terminal = terminal
        self._utilities = utilities or [0.0, 0.0]

    # --- 查询方法 ---

    def is_terminal(self) -> bool:
        return self._terminal

    def is_chance_node(self) -> bool:
        return self._current_player == -1 and not self._terminal

    def current_player(self) -> Optional[int]:
        if self._terminal:
            return None
        return self._current_player

    def get_actions(self) -> List[int]:
        if self._current_player == -1:
            return []  # 机会节点不走 get_actions

        history = self._history
        # 初始行动
        if history == "":
            return [Action.CHECK, Action.BET]

        # 玩家 0 bet 后, 玩家 1 选择
        if history == "b":
            return [Action.CALL, Action.FOLD]

        # 玩家 0 check, 玩家 1 选择
        if history == "c":
            return [Action.CHECK, Action.BET]

        # 玩家 1 bet 后, 玩家 0 选择
        if history == "cb":
            return [Action.CALL, Action.FOLD]

        return []

    def get_chance_outcomes(self) -> List[Tuple[float, 'KuhnPokerState']]:
        """
        机会节点: 从 3 张牌中发 2 张给两个玩家
        共 6 种发牌组合, 等概率 1/6
        """
        outcomes = []
        all_cards = [Card.J, Card.Q, Card.K]
        count = 0
        for c0 in all_cards:
            for c1 in all_cards:
                if c0 != c1:
                    state = KuhnPokerState(
                        cards=[c0, c1],
                        history="",
                        pot=2,
                        current_player=0,
                        terminal=False
                    )
                    outcomes.append((1.0 / 6.0, state))
                    count += 1
        return outcomes

    def apply_action(self, action: int) -> 'KuhnPokerState':
        """执行动作, 返回新状态"""
        if isinstance(action, str):
            # 兼容字符串动作
            action_map = {"check": Action.CHECK, "bet": Action.BET,
                          "call": Action.CALL, "fold": Action.FOLD,
                          "c": Action.CHECK, "b": Action.BET}
            action = action_map.get(action.lower(), action)

        new_history = self._history
        new_pot = self._pot
        new_player = 0
        terminal = False
        utilities = [0.0, 0.0]

        player = self._current_player

        if action == Action.CHECK:
            new_history += "c"
            if self._history == "c":
                # 两个玩家都 check, 摊牌
                terminal = True
                utilities = self._compute_showdown()
                new_player = None
            else:
                new_player = 1

        elif action == Action.BET:
            new_history += "b"
            new_pot += 1  # bet 1
            new_player = 1 - player

        elif action == Action.CALL:
            new_history += "c"
            new_pot += 1  # call 1
            terminal = True
            utilities = self._compute_showdown()
            new_player = None

        elif action == Action.FOLD:
            new_history += "f"
            terminal = True
            # 弃牌者输给对手
            utilities[player] = -1
            utilities[1 - player] = +1
            new_player = None

        return KuhnPokerState(
            cards=list(self._cards),
            history=new_history,
            pot=new_pot,
            current_player=new_player,
            terminal=terminal,
            utilities=utilities
        )

    def get_info_set_key(self) -> str:
        """
        信息集 key: 玩家只能看到自己的牌和历史动作
        player_{id}|card|history
        """
        if self._current_player is None or self._current_player < 0:
            return ""
        card = self._cards[self._current_player]
        return f"p{self._current_player}|{Card.name(card)}|{self._history}"

    def get_utility(self, player: int) -> float:
        return self._utilities[player]

    def _compute_showdown(self) -> List[float]:
        """计算摊牌收益"""
        c0, c1 = self._cards
        if c0 > c1:
            return [+1.0, -1.0]
        elif c0 < c1:
            return [-1.0, +1.0]
        else:
            return [0.0, 0.0]

    def __eq__(self, other) -> bool:
        if not isinstance(other, KuhnPokerState):
            return False
        return (self._cards == other._cards and
                self._history == other._history and
                self._terminal == other._terminal)

    def __hash__(self) -> int:
        return hash((tuple(self._cards), self._history, self._terminal))

    def __repr__(self):
        if self._terminal:
            return f"Kuhn(terminal, cards={self._cards}, util={self._utilities})"
        if self.is_chance_node():
            return "Kuhn(chance)"
        return f"Kuhn(p{self._current_player}, cards={self._cards}, hist='{self._history}')"

    def __str__(self):
        return self.__repr__()

    def copy(self) -> 'KuhnPokerState':
        return KuhnPokerState(
            cards=list(self._cards),
            history=self._history,
            pot=self._pot,
            current_player=self._current_player,
            terminal=self._terminal,
            utilities=list(self._utilities)
        )

    @property
    def action_history(self) -> str:
        """返回动作历史字符串，方便外部使用"""
        return self._history

    @property
    def cards(self) -> List[int]:
        return self._cards


def create_kuhn_state():
    """创建 Kuhn Poker 初始状态 (机会节点)"""
    return KuhnPokerState(
        cards=[0, 0],
        history="",
        pot=2,
        current_player=-1,  # 机会节点
        terminal=False
    )
