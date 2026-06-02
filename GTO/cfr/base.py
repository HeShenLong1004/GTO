"""
CFR 算法族 —— 反事实遗憾最小化

实现:
- Vanilla CFR: 遍历整棵树, 使用瞬时遗憾
- CFR+: 使用累加遗憾 (regret = max(0, regret))
- 支持信息集抽象
"""

import numpy as np
from typing import Dict, Tuple, List, Any, Optional
from collections import defaultdict
import pickle
import os
import time
from games.base import GameState


class InformationSet:
    """单个信息集的 CFR 数据"""

    def __init__(self, key: str, num_actions: int):
        self.key = key
        self.num_actions = num_actions
        self.regret_sum = np.zeros(num_actions, dtype=np.float64)  # 累加遗憾
        self.strategy_sum = np.zeros(num_actions, dtype=np.float64)  # 平均策略

    def get_strategy(self, reach_prob: float = 1.0) -> np.ndarray:
        """regret matching: 将正遗憾按比例转为概率"""
        pos_regret = np.maximum(self.regret_sum, 0)
        total = pos_regret.sum()
        if total > 1e-10:
            return pos_regret / total
        else:
            return np.ones(self.num_actions) / self.num_actions

    def get_average_strategy(self) -> np.ndarray:
        """返回规范化后的平均策略"""
        total = self.strategy_sum.sum()
        if total > 1e-10:
            return self.strategy_sum / total
        else:
            return np.ones(self.num_actions) / self.num_actions

    def add_regret(self, regret: np.ndarray, weight: float = 1.0):
        """累加遗憾（按权重）"""
        self.regret_sum += regret * weight

    def add_strategy(self, strategy: np.ndarray, weight: float = 1.0):
        """累加策略（用于平均策略）"""
        self.strategy_sum += strategy * weight


class CFRBase:
    """CFR 基类"""

    def __init__(self, game_state_factory, num_players: int = 2,
                 use_cfr_plus: bool = True):
        self.state_factory = game_state_factory
        self.num_players = num_players
        self.use_cfr_plus = use_cfr_plus
        self.info_sets: Dict[str, InformationSet] = {}
        self.iteration = 0

        # 追踪 exploitability
        self.exploitability_history: List[float] = []

    def train(self, num_iterations: int, verbose: bool = True,
              callback_every: int = 100):
        """运行 CFR 训练"""
        start_time = time.time()

        for it in range(num_iterations):
            self.iteration = it

            for player in range(self.num_players):
                init_state = self.state_factory()
                self._cfr_iteration(init_state, player, 1.0, 1.0)

            # 定期回调
            if verbose and (it + 1) % callback_every == 0:
                exploit = self.compute_exploitability()
                self.exploitability_history.append(exploit)
                elapsed = time.time() - start_time
                print(f"  Iter {it+1:6d}/{num_iterations} | "
                      f"Exploit: {exploit:.6f} | "
                      f"Time: {elapsed:.1f}s | "
                      f"InfoSets: {len(self.info_sets)}")

    def _cfr_iteration(self, state: GameState, agent: int,
                       pi: float, pi_opp: float) -> np.ndarray:
        """
        CFR 递归迭代
        返回: np.array 对当前玩家 agent 的 counterfactual values
        """

        # 终止状态
        if state.is_terminal():
            return np.array([state.get_utility(p) for p in range(self.num_players)],
                            dtype=np.float64)

        # 机会节点
        if state.is_chance_node():
            outcomes = state.get_chance_outcomes()
            cf_values = np.zeros(self.num_players, dtype=np.float64)
            for prob, next_state in outcomes:
                child_cf = self._cfr_iteration(next_state, agent, pi * prob, pi_opp)
                cf_values += prob * child_cf
            return cf_values

        # 决策节点
        player = state.current_player()
        actions = state.get_actions()
        info_key = state.get_info_set_key()

        # 获取或创建信息集
        if info_key not in self.info_sets:
            self.info_sets[info_key] = InformationSet(info_key, len(actions))
        info_set = self.info_sets[info_key]

        strategy = info_set.get_strategy()
        cf_values = np.zeros(self.num_players, dtype=np.float64)
        action_values = np.zeros(len(actions), dtype=np.float64)

        # 遍历所有动作
        for i, action in enumerate(actions):
            next_state = state.apply_action(action)
            if player == agent:
                child_cf = self._cfr_iteration(next_state, agent,
                                               pi * strategy[i], pi_opp)
            else:
                child_cf = self._cfr_iteration(next_state, agent,
                                               pi, pi_opp * strategy[i])

            action_values[i] = child_cf[agent]
            cf_values += strategy[i] * child_cf

        # 更新遗憾
        if player == agent:
            regret = action_values - cf_values[agent]
            if self.use_cfr_plus:
                # CFR+: 对累加遗憾做 max(0, ...)
                info_set.add_regret(regret, pi_opp)
                # CFR+ 的特殊性: 每轮后清理负遗憾（此处延迟到 get_strategy）
                info_set.regret_sum = np.maximum(info_set.regret_sum, 0)
            else:
                info_set.add_regret(regret, pi_opp)

            info_set.add_strategy(strategy, pi)

        return cf_values

    def compute_exploitability(self) -> float:
        """
        近似计算 exploitability (可剥削度)
        用当前平均策略对抗最优响应
        """
        return self._compute_exploit(self.state_factory(), 0)

    def _compute_exploit(self, state: GameState, agent: int) -> float:
        """递归计算单个 agent 的可剥削度"""
        if state.is_terminal():
            return state.get_utility(agent)

        if state.is_chance_node():
            return sum(prob * self._compute_exploit(ns, agent)
                      for prob, ns in state.get_chance_outcomes())

        player = state.current_player()
        actions = state.get_actions()
        info_key = state.get_info_set_key()

        if player == agent:
            # Agent 做最优响应 (BR)
            best = -float('inf')
            for action in actions:
                ns = state.apply_action(action)
                val = self._compute_exploit(ns, agent)
                best = max(best, val)
            return best
        else:
            # 对手使用平均策略
            if info_key in self.info_sets:
                strategy = self.info_sets[info_key].get_average_strategy()
            else:
                strategy = np.ones(len(actions)) / len(actions)

            total = 0.0
            for i, action in enumerate(actions):
                ns = state.apply_action(action)
                total += strategy[i] * self._compute_exploit(ns, agent)
            return total

    def get_strategy(self, info_set_key: str) -> Optional[np.ndarray]:
        """获取信息集的平均策略"""
        if info_set_key in self.info_sets:
            return self.info_sets[info_set_key].get_average_strategy()
        return None

    def save(self, filepath: str):
        """保存模型"""
        data = {
            'info_sets': {k: {'regret': v.regret_sum.tolist(),
                             'strategy': v.strategy_sum.tolist(),
                             'num_actions': v.num_actions}
                         for k, v in self.info_sets.items()},
            'iteration': self.iteration,
            'use_cfr_plus': self.use_cfr_plus,
            'exploitability_history': self.exploitability_history
        }
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'wb') as f:
            pickle.dump(data, f)

    def load(self, filepath: str):
        """加载模型"""
        with open(filepath, 'rb') as f:
            data = pickle.load(f)
        self.info_sets.clear()
        for key, val in data['info_sets'].items():
            info = InformationSet(key, val['num_actions'])
            info.regret_sum = np.array(val['regret'], dtype=np.float64)
            info.strategy_sum = np.array(val['strategy'], dtype=np.float64)
            self.info_sets[key] = info
        self.iteration = data['iteration']
        self.use_cfr_plus = data.get('use_cfr_plus', True)
        self.exploitability_history = data.get('exploitability_history', [])

    def print_strategy(self, title: str = "CFR Strategy"):
        """打印所有信息集的策略"""
        print(f"\n{'='*60}")
        print(f"  {title}")
        print(f"{'='*60}")
        for key, info in sorted(self.info_sets.items()):
            strat = info.get_average_strategy()
            strat_str = " | ".join([f"{s:.3f}" for s in strat])
            print(f"  {key:30s} -> [{strat_str}]")
        print(f"{'='*60}\n")
