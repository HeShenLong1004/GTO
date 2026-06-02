"""
博弈基类 —— 定义 CFR 算法所需的统一接口

每个游戏必须实现:
- num_players: 玩家数量
- get_initial_state(): 返回初始信息状态
- 状态对象需实现:
    - is_terminal(): 是否为终止状态
    - current_player(): 当前行动玩家, 终止时为 None
    - get_actions(): 合法动作列表
    - apply_action(action): 执行动作, 返回新状态
    - get_info(): 返回当前玩家的信息集 key (用于 CFR 状态抽象)
    - get_utility(player): 终止状态下的玩家收益
    - get_chance_outcomes(): 机会节点时返回 [(概率, 下一状态), ...]
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Optional, Any, Dict
import hashlib
import json


class GameState(ABC):
    """游戏状态抽象基类"""

    @abstractmethod
    def is_terminal(self) -> bool:
        """是否为终止状态"""
        pass

    @abstractmethod
    def is_chance_node(self) -> bool:
        """是否为机会节点（发牌等随机事件）"""
        pass

    @abstractmethod
    def current_player(self) -> Optional[int]:
        """
        当前行动玩家:
        - 0/1: 玩家索引
        - None: 终止状态
        - -1: 机会节点
        """
        pass

    @abstractmethod
    def get_actions(self) -> List[Any]:
        """获取合法动作列表"""
        pass

    @abstractmethod
    def apply_action(self, action: Any) -> 'GameState':
        """执行动作, 返回新状态 (不修改原状态)"""
        pass

    @abstractmethod
    def get_info_set_key(self) -> str:
        """
        返回当前信息集 key
        格式: "player_{id}|observed_info"
        用于 CFR 的信息集抽象
        """
        pass

    @abstractmethod
    def get_utility(self, player: int) -> float:
        """终止状态下, 玩家 player 的收益"""
        pass

    @abstractmethod
    def get_chance_outcomes(self) -> List[Tuple[float, 'GameState']]:
        """
        机会节点返回 [(概率, 下一状态), ...]
        概率之和必须为 1
        """
        pass

    @abstractmethod
    def __eq__(self, other) -> bool:
        pass

    @abstractmethod
    def __hash__(self) -> int:
        pass

    def get_terminal_string(self) -> str:
        """返回终止状态的字符串描述（用于调试）"""
        return str(self)


def info_set_hash(key: str) -> str:
    """对信息集 key 做确定性哈希"""
    return hashlib.md5(key.encode()).hexdigest()[:16]
