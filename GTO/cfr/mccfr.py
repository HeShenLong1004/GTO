"""
MCCFR (Monte Carlo CFR) —— 采样版 CFR

实现:
- External Sampling: 对机会节点和对手节点采样, 对 agent 节点全遍历
- 大幅降低每次迭代的计算量, 适合复杂游戏
"""

import numpy as np
from typing import Dict, List, Any, Optional, Callable
from collections import defaultdict
import random

from cfr.base import InformationSet, CFRBase
from games.base import GameState


class ExternalSamplingMCCFR(CFRBase):
    """
    外部采样 MCCFR
    - 对 agent 的决策节点: 全遍历所有动作
    - 对对手的决策节点: 按策略采样一个动作
    - 对机会节点: 采样一个结果
    """

    def __init__(self, game_state_factory, num_players: int = 2,
                 use_cfr_plus: bool = True, seed: int = 42):
        super().__init__(game_state_factory, num_players, use_cfr_plus)
        self.rng = random.Random(seed)

    def train(self, num_iterations: int, verbose: bool = True,
              callback_every: int = 1000):
        """运行 External Sampling MCCFR"""
        import time
        start_time = time.time()

        for it in range(num_iterations):
            self.iteration = it

            for agent in range(self.num_players):
                init_state = self.state_factory()
                self._mccfr_iteration(init_state, agent, 1.0)

            if verbose and (it + 1) % callback_every == 0:
                exploit = self.compute_exploitability()
                self.exploitability_history.append(exploit)
                elapsed = time.time() - start_time
                print(f"  Iter {it+1:8d}/{num_iterations} | "
                      f"Exploit: {exploit:.6f} | "
                      f"Time: {elapsed:.1f}s | "
                      f"InfoSets: {len(self.info_sets)}")

    def _mccfr_iteration(self, state: GameState, agent: int,
                         sample_prob: float) -> float:
        """
        External Sampling MCCFR 递归
        返回: agent 的 sampled counterfactual value
        """

        if state.is_terminal():
            return state.get_utility(agent)

        if state.is_chance_node():
            # 采样一个机会结果
            outcomes = state.get_chance_outcomes()
            # 按概率采样
            r = self.rng.random()
            cum = 0.0
            chosen = outcomes[0]  # fallback
            for prob, ns in outcomes:
                cum += prob
                if r < cum:
                    chosen = (prob, ns)
                    break
            prob, chosen_state = chosen
            return self._mccfr_iteration(chosen_state, agent, sample_prob)

        player = state.current_player()
        actions = state.get_actions()
        info_key = state.get_info_set_key()

        if info_key not in self.info_sets:
            self.info_sets[info_key] = InformationSet(info_key, len(actions))
        info_set = self.info_sets[info_key]

        strategy = info_set.get_strategy()

        if player == agent:
            # Agent 的节点: 全遍历 (类似 Vanilla CFR)
            action_values = np.zeros(len(actions), dtype=np.float64)
            for i, action in enumerate(actions):
                ns = state.apply_action(action)
                action_values[i] = self._mccfr_iteration(ns, agent, sample_prob)

            ev = float(np.dot(strategy, action_values))
            regret = action_values - ev
            info_set.add_regret(regret, sample_prob)
            info_set.add_strategy(strategy, sample_prob)
            return ev
        else:
            # 对手节点: 按策略采样
            # 选择一个动作
            r = self.rng.random()
            cum = 0.0
            chosen_idx = 0
            for i, p in enumerate(strategy):
                cum += p
                if r < cum:
                    chosen_idx = i
                    break

            ns = state.apply_action(actions[chosen_idx])
            return self._mccfr_iteration(ns, agent, sample_prob)


class OutcomeSamplingMCCFR(CFRBase):
    """
    结果采样 MCCFR
    - 所有节点都采样（代理节点 + 对手节点 + 机会节点）
    - 最快但方差最大
    - 适合无法全遍历的大树
    """

    def __init__(self, game_state_factory, num_players: int = 2,
                 use_cfr_plus: bool = True, seed: int = 42,
                 epsilon: float = 0.6):
        super().__init__(game_state_factory, num_players, use_cfr_plus)
        self.rng = random.Random(seed)
        self.epsilon = epsilon  # exploration epsilon

    def train(self, num_iterations: int, verbose: bool = True,
              callback_every: int = 5000):
        """运行 Outcome Sampling MCCFR"""
        import time
        start_time = time.time()

        for it in range(num_iterations):
            self.iteration = it

            for agent in range(self.num_players):
                init_state = self.state_factory()
                self._outcome_iteration(init_state, agent, 1.0, 1.0)

            if verbose and (it + 1) % callback_every == 0:
                exploit = self.compute_exploitability()
                self.exploitability_history.append(exploit)
                elapsed = time.time() - start_time
                print(f"  Iter {it+1:8d}/{num_iterations} | "
                      f"Exploit: {exploit:.6f} | "
                      f"Time: {elapsed:.1f}s | "
                      f"InfoSets: {len(self.info_sets)}")

    def _outcome_iteration(self, state: GameState, agent: int,
                           pi: float, pi_opp: float) -> float:
        """Outcome Sampling MCCFR"""
        if state.is_terminal():
            return state.get_utility(agent)

        if state.is_chance_node():
            outcomes = state.get_chance_outcomes()
            r = self.rng.random()
            cum = 0.0
            for prob, ns in outcomes:
                cum += prob
                if r < cum:
                    return self._outcome_iteration(ns, agent, pi * prob, pi_opp)
            return 0.0

        player = state.current_player()
        actions = state.get_actions()
        info_key = state.get_info_set_key()

        if info_key not in self.info_sets:
            self.info_sets[info_key] = InformationSet(info_key, len(actions))
        info_set = self.info_sets[info_key]

        strategy = info_set.get_strategy()

        # Epsilon-greedy 采样
        n = len(actions)
        if player == agent:
            explore_strategy = np.ones(n) / n
            sample_strategy = (1 - self.epsilon) * strategy + self.epsilon * explore_strategy
        else:
            sample_strategy = strategy

        # 采样一个动作
        r = self.rng.random()
        cum = 0.0
        chosen_idx = 0
        for i, p in enumerate(sample_strategy):
            cum += p
            if r < cum:
                chosen_idx = i
                break

        chosen_action = actions[chosen_idx]
        ns = state.apply_action(chosen_action)

        if player == agent:
            val = self._outcome_iteration(ns, agent, pi * sample_strategy[chosen_idx], pi_opp)
        else:
            val = self._outcome_iteration(ns, agent, pi, pi_opp * sample_strategy[chosen_idx])

        # 更新遗憾 (importance sampling 校正)
        if player == agent:
            baseline = np.dot(strategy,
                             np.array([val if i == chosen_idx else 0.0 for i in range(n)]))
            for i in range(n):
                if i == chosen_idx:
                    regret = (val - baseline) / max(sample_strategy[i], 1e-10)
                    info_set.add_regret(np.array([regret if j == i else 0.0 for j in range(n)]),
                                       pi_opp / max(sample_strategy[i], 1e-10))
            info_set.add_strategy(strategy, pi)

        return val
