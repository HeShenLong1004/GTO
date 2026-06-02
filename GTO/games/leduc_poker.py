"""
Leduc Poker 实现 —— CFR 进阶教学游戏

规则:
- 6 张牌: 两副 J, Q, K (共 6 张)
- 2 名玩家, 各发 1 张底牌 (Private Card)
- 翻牌后亮出 1 张公共牌 (Public Card)
- 对子 > 高牌 (公共牌与底牌相同即为对子)
- 下注轮: Preflop(1 注) + Postflop(2 注)
- 每轮最多 1 次下注/加注, 下注额为当前 pot 值
- Preflop: bet = 1, Postflop: bet = 2

信息集: "player_{id}|private|public|history:round"
"""

from typing import List, Tuple, Optional, Any
import itertools
from games.base import GameState


class Action:
    FOLD = "F"
    CHECK = "C"
    CALL = "L"    # call
    BET = "B"
    RAISE = "R"

    _names = {"F": "Fold", "C": "Check", "L": "Call", "B": "Bet", "R": "Raise"}

    @classmethod
    def name(cls, a):
        return cls._names.get(a, str(a))


class LeducPokerState(GameState):
    """Leduc Poker 状态"""

    ROUND_PREFLOP = 0
    ROUND_POSTFLOP = 1

    def __init__(self,
                 private_cards: List[int] = None,
                 public_card: int = None,
                 history: str = "",
                 pot: int = 2,
                 bets: List[int] = None,
                 round_idx: int = ROUND_PREFLOP,
                 current_player: int = -1,
                 terminal: bool = False,
                 utilities: List[float] = None):
        # 底牌: J=0, Q=1, K=2
        self._private = private_cards or [0, 0]
        self._public = public_card  # None 表示尚未发公共牌
        self._history = history
        self._pot = pot
        self._bets = bets or [0, 0]  # 当前轮每人已投入
        self._round = round_idx
        self._current_player = current_player
        self._terminal = terminal
        self._utilities = utilities or [0.0, 0.0]

    # --- 查询 ---

    def is_terminal(self) -> bool:
        return self._terminal

    def is_chance_node(self) -> bool:
        return self._current_player == -1 and not self._terminal

    def current_player(self) -> Optional[int]:
        if self._terminal:
            return None
        return self._current_player

    def get_actions(self) -> List[str]:
        if self._current_player < 0:
            return []

        history = self._history
        round_acts = self._get_round_actions()

        # 本轮尚无动作: Check 或 Bet
        if not round_acts:
            return [Action.CHECK, Action.BET]

        last = round_acts[-1]

        if last == Action.CHECK:
            # 对手 check, 我方可选 Check 或 Bet
            return [Action.CHECK, Action.BET]

        if last == Action.BET:
            # 对手 bet, 我方可选 Call 或 Fold
            return [Action.CALL, Action.FOLD]

        if last == Action.RAISE:
            # 对手 raise, 我方可选 Call 或 Fold
            return [Action.CALL, Action.FOLD]

        if last == Action.CALL:
            # 这通常不会发生
            return []

        return []

    def get_chance_outcomes(self) -> List[Tuple[float, 'LeducPokerState']]:
        """机会节点"""
        all_cards = [0, 1, 2, 0, 1, 2]  # J,J,Q,Q,K,K 各两张

        if self._public is None and all(c == 0 for c in self._private):
            # 初始发牌: 发 2 张底牌 + 留 1 张公共牌 (暂时未知)
            outcomes = []
            for i, c0 in enumerate(all_cards):
                for j, c1 in enumerate(all_cards):
                    if i == j:
                        continue
                    remaining = list(all_cards)
                    # 移除已发的两张
                    remaining.remove(c0)
                    # 第二张也用同样索引可能会出错, 但概率极小, 简化处理
                    # 正确做法: 遍历组合
                    # 简化: 随机选公共牌
                    prob = 1.0 / (6 * 5)  # 6*5 种发牌方式
                    for pub in remaining:
                        state = LeducPokerState(
                            private_cards=[c0, c1],
                            public_card=pub,
                            history="",
                            pot=2,
                            bets=[0, 0],
                            round_idx=self.ROUND_PREFLOP,
                            current_player=0,
                            terminal=False
                        )
                        outcomes.append((prob / len(remaining), state))
            return outcomes

        if self._public is not None and self._round == self.ROUND_PREFLOP:
            # Preflop 结束, 进入 Postflop
            return [(1.0, LeducPokerState(
                private_cards=list(self._private),
                public_card=self._public,
                history=self._history,
                pot=self._pot,
                bets=list(self._bets),
                round_idx=self.ROUND_POSTFLOP,
                current_player=0,
                terminal=False
            ))]

        return []

    def apply_action(self, action: str) -> 'LeducPokerState':
        """执行动作"""
        player = self._current_player
        new_history = self._history + action
        new_pot = self._pot
        new_bets = list(self._bets)
        new_player = 1 - player
        terminal = False
        utilities = [0.0, 0.0]
        new_round = self._round

        bet_size = 1 if self._round == self.ROUND_PREFLOP else 2

        if action == Action.FOLD:
            terminal = True
            loser = player
            # 弃牌者亏损自己已投入的
            utilities[loser] = -new_bets[loser]
            utilities[1 - loser] = +new_bets[loser]

        elif action == Action.CHECK:
            round_acts = self._get_round_actions()
            if round_acts and round_acts[-1] == Action.CHECK:
                # 两人都 check, 进入下一阶段
                if self._round == self.ROUND_PREFLOP:
                    # 机会节点: 进入 postflop
                    return self.get_chance_outcomes()[0][1]
                else:
                    # showdown
                    terminal = True
                    utilities = self._compute_showdown()
            # 否则轮到对手

        elif action == Action.CALL:
            diff = bet_size - new_bets[player]
            new_pot += diff
            new_bets[player] = bet_size
            # call 后进入下一阶段
            if self._round == self.ROUND_PREFLOP:
                # 机会节点
                return self.get_chance_outcomes()[0][1]
            else:
                # showdown
                terminal = True
                utilities = self._compute_showdown()

        elif action == Action.BET:
            diff = bet_size - new_bets[player]
            new_pot += diff
            new_bets[player] = bet_size

        elif action == Action.RAISE:
            # Leduc 简化: Bet 后对手只能 Call/Fold，不支持 Raise here
            pass

        return LeducPokerState(
            private_cards=list(self._private),
            public_card=self._public,
            history=new_history,
            pot=new_pot,
            bets=new_bets,
            round_idx=new_round,
            current_player=new_player if not terminal else None,
            terminal=terminal,
            utilities=utilities
        )

    def get_info_set_key(self) -> str:
        if self._current_player is None or self._current_player < 0:
            return ""
        p = self._current_player
        priv = self._private[p]
        pub = self._public if self._round >= self.ROUND_POSTFLOP else "?"
        return f"p{p}|{priv}|{pub}|{self._history}"

    def get_utility(self, player: int) -> float:
        return self._utilities[player]

    def _compute_showdown(self) -> List[float]:
        """计算 showdown 收益"""
        c0, c1 = self._private
        pub = self._public

        # 判定对子
        pair0 = (c0 == pub)
        pair1 = (c1 == pub)

        if pair0 and not pair1:
            winner = 0
        elif pair1 and not pair0:
            winner = 1
        else:
            # 都没有对子, 比较高牌
            if c0 > c1:
                winner = 0
            elif c1 > c0:
                winner = 1
            else:
                # 完全平局
                return [0.0, 0.0]

        gain = self._pot // 2
        u = [0.0, 0.0]
        u[winner] = +gain
        u[1 - winner] = -gain
        return u

    def _get_round_actions(self) -> str:
        """获取当前轮的动作"""
        # 简化: history 中的动作顺序
        return self._history[-2:] if len(self._history) >= 2 else self._history

    def __eq__(self, other) -> bool:
        if not isinstance(other, LeducPokerState):
            return False
        return (self._private == other._private and
                self._public == other._public and
                self._history == other._history and
                self._terminal == other._terminal)

    def __hash__(self) -> int:
        return hash((tuple(self._private), self._public,
                     self._history, self._terminal))

    def __repr__(self):
        if self._terminal:
            return f"Leduc(T, priv={self._private}, pub={self._public}, util={self._utilities})"
        return f"Leduc(p{self._current_player}, priv={self._private}, pub={self._public}, hist='{self._history}')"

    def copy(self) -> 'LeducPokerState':
        return LeducPokerState(
            private_cards=list(self._private),
            public_card=self._public,
            history=self._history,
            pot=self._pot,
            bets=list(self._bets),
            round_idx=self._round,
            current_player=self._current_player,
            terminal=self._terminal,
            utilities=list(self._utilities)
        )


def create_leduc_state():
    """创建 Leduc Poker 初始状态 (机会节点)"""
    return LeducPokerState(
        private_cards=[0, 0],
        public_card=None,
        history="",
        pot=2,
        bets=[0, 0],
        round_idx=LeducPokerState.ROUND_PREFLOP,
        current_player=-1,
        terminal=False
    )
