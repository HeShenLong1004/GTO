#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GTO策略推荐器 - 完整独立版本
类似GTO Wizard的德扑GTO策略分析工具

使用方法:
    python gto_advisor.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
from enum import Enum
from typing import List, Dict, Tuple, Optional
import sys


# ============================================================
# 第一部分：扑克牌工具类
# ============================================================

class Suit(Enum):
    """花色"""
    SPADES = '♠'
    HEARTS = '♥'
    DIAMONDS = '♦'
    CLUBS = '♣'

class Rank(Enum):
    """牌面大小"""
    TWO = '2'
    THREE = '3'
    FOUR = '4'
    FIVE = '5'
    SIX = '6'
    SEVEN = '7'
    EIGHT = '8'
    NINE = '9'
    TEN = 'T'
    JACK = 'J'
    QUEEN = 'Q'
    KING = 'K'
    ACE = 'A'

    @property
    def value_int(self):
        values = {
            '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
            '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
        }
        return values[self._value_]

class Action(Enum):
    """可用动作"""
    FOLD = "弃牌"
    CHECK = "过牌"
    CALL = "跟注"
    BET = "下注"
    RAISE = "加注"
    ALL_IN = "全下"

class HandType(Enum):
    """起手牌类型"""
    PAIR = "对子"
    SUITED = "同花"
    OFFSUIT = "异色"

class Hand:
    """起手牌（两张底牌）"""

    def __init__(self, rank1: str, suit1: str, rank2: str, suit2: str):
        self.rank1 = Rank(rank1.upper())
        self.suit1 = Suit(suit1)
        self.rank2 = Rank(rank2.upper())
        self.suit2 = Suit(suit2)

        # 标准化：大牌在前
        if self.rank1.value_int < self.rank2.value_int:
            self.rank1, self.rank2 = self.rank2, self.rank1
            self.suit1, self.suit2 = self.suit2, self.suit1

    @property
    def hand_type(self) -> HandType:
        if self.rank1 == self.rank2:
            return HandType.PAIR
        elif self.suit1 == self.suit2:
            return HandType.SUITED
        else:
            return HandType.OFFSUIT

    @property
    def notation(self) -> str:
        """返回标准表示法"""
        r1 = self.rank1.name[0] if self.rank1.name != 'TEN' else 'T'
        r2 = self.rank2.name[0] if self.rank2.name != 'TEN' else 'T'

        # 处理TEN的情况
        if self.rank1 == Rank.TEN:
            r1 = 'T'
        if self.rank2 == Rank.TEN:
            r2 = 'T'

        # 获取正确的字符表示
        rank_map = {
            Rank.TWO: '2', Rank.THREE: '3', Rank.FOUR: '4', Rank.FIVE: '5',
            Rank.SIX: '6', Rank.SEVEN: '7', Rank.EIGHT: '8', Rank.NINE: '9',
            Rank.TEN: 'T', Rank.JACK: 'J', Rank.QUEEN: 'Q', Rank.KING: 'K',
            Rank.ACE: 'A'
        }
        r1 = rank_map[self.rank1]
        r2 = rank_map[self.rank2]

        if self.rank1 == self.rank2:
            return f"{r1}{r2}"
        elif self.hand_type == HandType.SUITED:
            return f"{r1}{r2}s"
        else:
            return f"{r1}{r2}o"

    @classmethod
    def from_notation(cls, notation: str) -> 'Hand':
        """从标准表示法创建手牌"""
        notation = notation.strip().upper()

        # 映射花色
        suit_map = {'S': '♠', 'H': '♥', 'D': '♦', 'C': '♣'}

        # 解析牌面
        rank_map = {
            '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7',
            '8': '8', '9': '9', 'T': 'T', 'J': 'J', 'Q': 'Q', 'K': 'K', 'A': 'A'
        }

        if len(notation) < 2 or len(notation) > 3:
            raise ValueError(f"无效的手牌表示: {notation}")

        r1 = rank_map.get(notation[0])
        if not r1:
            raise ValueError(f"无效的牌面: {notation[0]}")

        r2 = rank_map.get(notation[1])
        if not r2:
            raise ValueError(f"无效的牌面: {notation[1]}")

        if len(notation) == 2:
            # 对子
            return cls(r1, '♠', r2, '♥')
        elif len(notation) == 3:
            if notation[2] == 'S':
                return cls(r1, '♠', r2, '♠')
            elif notation[2] == 'O':
                return cls(r1, '♠', r2, '♥')
            else:
                raise ValueError(f"无效的表示法: {notation}")

        return cls(r1, '♠', r2, '♥')

    def __str__(self):
        return self.notation


# ============================================================
# 第二部分：GTO策略引擎
# ============================================================

class GTOEngine:
    """GTO策略引擎 - 基于预计算的策略表"""

    def __init__(self):
        self.strategy_tables = {}
        self._build_strategy_tables()

    def _build_strategy_tables(self):
        """构建策略表"""
        # UTG位置RFI策略 (约15%开池范围)
        self.strategy_tables['UTG'] = {
            # 强对子 - 100%加注
            'AA': (Action.RAISE, 100), 'KK': (Action.RAISE, 100),
            'QQ': (Action.RAISE, 100), 'JJ': (Action.RAISE, 100),
            'TT': (Action.RAISE, 100),

            # 强高牌 - 100%加注
            'AKs': (Action.RAISE, 100), 'AKo': (Action.RAISE, 100),
            'AQs': (Action.RAISE, 100), 'AQo': (Action.RAISE, 100),

            # 中等强度
            'AJs': (Action.RAISE, 90), 'KQs': (Action.RAISE, 90),
            '99': (Action.RAISE, 90), 'AJo': (Action.RAISE, 70),
            'ATs': (Action.RAISE, 70), 'KJs': (Action.RAISE, 60),
            'QJs': (Action.RAISE, 60), 'JTs': (Action.RAISE, 50),
            'KQo': (Action.RAISE, 40), '88': (Action.RAISE, 60),

            # 其他牌 - 弃牌
            'default': (Action.FOLD, 100)
        }

        # HJ位置RFI策略 (约22%开池范围)
        self.strategy_tables['HJ'] = {
            'AA': (Action.RAISE, 100), 'KK': (Action.RAISE, 100),
            'QQ': (Action.RAISE, 100), 'JJ': (Action.RAISE, 100),
            'TT': (Action.RAISE, 100), '99': (Action.RAISE, 100),
            'AKs': (Action.RAISE, 100), 'AKo': (Action.RAISE, 100),
            'AQs': (Action.RAISE, 100), 'AQo': (Action.RAISE, 100),
            'AJs': (Action.RAISE, 100), 'AJo': (Action.RAISE, 90),
            'ATs': (Action.RAISE, 90), 'ATo': (Action.RAISE, 70),
            'A9s': (Action.RAISE, 70), 'KQs': (Action.RAISE, 100),
            'KQo': (Action.RAISE, 80), 'KJs': (Action.RAISE, 90),
            'KJo': (Action.RAISE, 70), 'KTs': (Action.RAISE, 70),
            'QJs': (Action.RAISE, 90), 'QJo': (Action.RAISE, 60),
            'JTs': (Action.RAISE, 90), 'JTo': (Action.RAISE, 60),
            'T9s': (Action.RAISE, 60), '88': (Action.RAISE, 100),
            '77': (Action.RAISE, 80), '66': (Action.RAISE, 60),
            'default': (Action.FOLD, 100)
        }

        # CO位置RFI策略 (约32%开池范围)
        self.strategy_tables['CO'] = {
            'AA': (Action.RAISE, 100), 'KK': (Action.RAISE, 100),
            'QQ': (Action.RAISE, 100), 'JJ': (Action.RAISE, 100),
            'TT': (Action.RAISE, 100), '99': (Action.RAISE, 100),
            '88': (Action.RAISE, 100), '77': (Action.RAISE, 100),
            'AKs': (Action.RAISE, 100), 'AKo': (Action.RAISE, 100),
            'AQs': (Action.RAISE, 100), 'AQo': (Action.RAISE, 100),
            'AJs': (Action.RAISE, 100), 'AJo': (Action.RAISE, 100),
            'ATs': (Action.RAISE, 100), 'ATo': (Action.RAISE, 90),
            'A9s': (Action.RAISE, 90), 'A9o': (Action.RAISE, 60),
            'A8s': (Action.RAISE, 80), 'A7s': (Action.RAISE, 70),
            'A6s': (Action.RAISE, 60), 'A5s': (Action.RAISE, 70),
            'A4s': (Action.RAISE, 60), 'A3s': (Action.RAISE, 50),
            'A2s': (Action.RAISE, 40), 'KQs': (Action.RAISE, 100),
            'KQo': (Action.RAISE, 90), 'KJs': (Action.RAISE, 100),
            'KJo': (Action.RAISE, 90), 'KTs': (Action.RAISE, 90),
            'KTo': (Action.RAISE, 70), 'K9s': (Action.RAISE, 60),
            'QJs': (Action.RAISE, 100), 'QJo': (Action.RAISE, 80),
            'QTs': (Action.RAISE, 90), 'QTo': (Action.RAISE, 60),
            'JTs': (Action.RAISE, 100), 'JTo': (Action.RAISE, 80),
            'T9s': (Action.RAISE, 80), 'T8s': (Action.RAISE, 60),
            '98s': (Action.RAISE, 70), '87s': (Action.RAISE, 60),
            '76s': (Action.RAISE, 50), '66': (Action.RAISE, 90),
            '55': (Action.RAISE, 80), '44': (Action.RAISE, 70),
            '33': (Action.RAISE, 60), '22': (Action.RAISE, 50),
            'default': (Action.FOLD, 100)
        }

        # BTN位置RFI策略 (约50%开池范围)
        self.strategy_tables['BTN'] = {
            'AA': (Action.RAISE, 100), 'KK': (Action.RAISE, 100),
            'QQ': (Action.RAISE, 100), 'JJ': (Action.RAISE, 100),
            'TT': (Action.RAISE, 100), '99': (Action.RAISE, 100),
            '88': (Action.RAISE, 100), '77': (Action.RAISE, 100),
            '66': (Action.RAISE, 100), '55': (Action.RAISE, 100),
            '44': (Action.RAISE, 100), '33': (Action.RAISE, 100),
            '22': (Action.RAISE, 100),
            'AKs': (Action.RAISE, 100), 'AKo': (Action.RAISE, 100),
            'AQs': (Action.RAISE, 100), 'AQo': (Action.RAISE, 100),
            'AJs': (Action.RAISE, 100), 'AJo': (Action.RAISE, 100),
            'ATs': (Action.RAISE, 100), 'ATo': (Action.RAISE, 100),
            'A9s': (Action.RAISE, 100), 'A9o': (Action.RAISE, 80),
            'A8s': (Action.RAISE, 90), 'A8o': (Action.RAISE, 60),
            'A7s': (Action.RAISE, 80), 'A7o': (Action.RAISE, 40),
            'A6s': (Action.RAISE, 70), 'A6o': (Action.RAISE, 30),
            'A5s': (Action.RAISE, 80), 'A5o': (Action.RAISE, 50),
            'A4s': (Action.RAISE, 70), 'A4o': (Action.RAISE, 30),
            'A3s': (Action.RAISE, 60), 'A3o': (Action.RAISE, 20),
            'A2s': (Action.RAISE, 50), 'A2o': (Action.RAISE, 10),
            'KQs': (Action.RAISE, 100), 'KQo': (Action.RAISE, 100),
            'KJs': (Action.RAISE, 100), 'KJo': (Action.RAISE, 100),
            'KTs': (Action.RAISE, 100), 'KTo': (Action.RAISE, 90),
            'K9s': (Action.RAISE, 80), 'K9o': (Action.RAISE, 50),
            'K8s': (Action.RAISE, 60), 'K8o': (Action.RAISE, 30),
            'K7s': (Action.RAISE, 40), 'K6s': (Action.RAISE, 30),
            'QJs': (Action.RAISE, 100), 'QJo': (Action.RAISE, 100),
            'QTs': (Action.RAISE, 100), 'QTo': (Action.RAISE, 80),
            'Q9s': (Action.RAISE, 70), 'Q9o': (Action.RAISE, 40),
            'Q8s': (Action.RAISE, 50), 'JTs': (Action.RAISE, 100),
            'JTo': (Action.RAISE, 90), 'J9s': (Action.RAISE, 70),
            'J8s': (Action.RAISE, 50), 'T9s': (Action.RAISE, 90),
            'T8s': (Action.RAISE, 70), 'T7s': (Action.RAISE, 40),
            '98s': (Action.RAISE, 80), '97s': (Action.RAISE, 50),
            '87s': (Action.RAISE, 70), '86s': (Action.RAISE, 40),
            '76s': (Action.RAISE, 60), '75s': (Action.RAISE, 30),
            '65s': (Action.RAISE, 50), '54s': (Action.RAISE, 40),
            'default': (Action.FOLD, 100)
        }

        # SB位置RFI策略 (约40%开池范围)
        self.strategy_tables['SB'] = {
            'AA': (Action.RAISE, 100), 'KK': (Action.RAISE, 100),
            'QQ': (Action.RAISE, 100), 'JJ': (Action.RAISE, 100),
            'TT': (Action.RAISE, 100), '99': (Action.RAISE, 100),
            '88': (Action.RAISE, 100), '77': (Action.RAISE, 100),
            'AKs': (Action.RAISE, 100), 'AKo': (Action.RAISE, 100),
            'AQs': (Action.RAISE, 100), 'AQo': (Action.RAISE, 100),
            'AJs': (Action.RAISE, 100), 'AJo': (Action.RAISE, 100),
            'ATs': (Action.RAISE, 100), 'ATo': (Action.RAISE, 90),
            'A9s': (Action.RAISE, 90), 'A9o': (Action.RAISE, 70),
            'A8s': (Action.RAISE, 80), 'A8o': (Action.RAISE, 50),
            'A7s': (Action.RAISE, 70), 'A7o': (Action.RAISE, 30),
            'A6s': (Action.RAISE, 60), 'A6o': (Action.RAISE, 20),
            'A5s': (Action.RAISE, 80), 'A5o': (Action.RAISE, 40),
            'A4s': (Action.RAISE, 70), 'A4o': (Action.RAISE, 20),
            'A3s': (Action.RAISE, 60), 'A3o': (Action.RAISE, 10),
            'A2s': (Action.RAISE, 50), 'A2o': (Action.RAISE, 5),
            'KQs': (Action.RAISE, 100), 'KQo': (Action.RAISE, 90),
            'KJs': (Action.RAISE, 100), 'KJo': (Action.RAISE, 90),
            'KTs': (Action.RAISE, 90), 'KTo': (Action.RAISE, 70),
            'K9s': (Action.RAISE, 70), 'K9o': (Action.RAISE, 40),
            'K8s': (Action.RAISE, 50), 'K7s': (Action.RAISE, 30),
            'QJs': (Action.RAISE, 100), 'QJo': (Action.RAISE, 80),
            'QTs': (Action.RAISE, 90), 'QTo': (Action.RAISE, 60),
            'Q9s': (Action.RAISE, 60), 'Q8s': (Action.RAISE, 40),
            'JTs': (Action.RAISE, 100), 'JTo': (Action.RAISE, 80),
            'J9s': (Action.RAISE, 60), 'T9s': (Action.RAISE, 80),
            'T8s': (Action.RAISE, 60), '98s': (Action.RAISE, 70),
            '97s': (Action.RAISE, 40), '87s': (Action.RAISE, 60),
            '76s': (Action.RAISE, 50), '66': (Action.RAISE, 80),
            '55': (Action.RAISE, 70), '44': (Action.RAISE, 60),
            '33': (Action.RAISE, 50), '22': (Action.RAISE, 40),
            'default': (Action.FOLD, 100)
        }

    def get_strategy(self, hand_notation: str, position: str) -> Tuple[Action, float]:
        """
        获取GTO策略
        返回: (推荐动作, 执行频率)
        """
        position = position.upper()
        hand_notation = hand_notation.upper()

        # 获取该位置的策略表
        strategy_table = self.strategy_tables.get(position)
        if not strategy_table:
            # 如果没有该位置的策略，使用BTN的策略
            strategy_table = self.strategy_tables.get('BTN')

        # 查找手牌策略
        result = strategy_table.get(hand_notation)
        if result is None:
            result = strategy_table.get('default', (Action.FOLD, 100))

        return result

    def get_hand_rank(self, hand_notation: str) -> int:
        """获取手牌排名 (1-169)"""
        rank_map = {
            'AA': 1, 'KK': 2, 'QQ': 3, 'JJ': 4, 'AKs': 5, 'TT': 6,
            'AKo': 7, 'AQs': 8, 'AJs': 9, 'KQs': 10, '99': 11,
            'AQo': 12, 'KJs': 13, 'ATs': 14, 'QJs': 15, 'KQo': 16,
            '88': 17, 'KJo': 18, 'A9s': 19, 'ATo': 20, 'QTs': 21,
            'A8s': 22, 'K9s': 23, 'AJo': 24, 'QJo': 25, 'A7s': 26,
            'KTo': 27, 'A6s': 28, 'Q9s': 29, '77': 30, 'JTs': 31,
            'A5s': 32, 'A4s': 33, 'K8s': 34, 'A3s': 35, 'K7s': 36,
            'A2s': 37, 'QTo': 38, 'JTo': 39, 'A9o': 40, 'K6s': 41,
        }

        # 如果在映射中找不到，返回一个估算的排名
        if hand_notation in rank_map:
            return rank_map[hand_notation]

        # 估算排名
        try:
            hand = Hand.from_notation(hand_notation)
            if hand.hand_type == HandType.PAIR:
                rank_val = hand.rank1.value_int
                return (14 - rank_val) * 10 + 1
            elif hand.hand_type == HandType.SUITED:
                return 50  # 中间排名
            else:
                return 85  # 较低排名
        except:
            return 100

    def get_range_hands(self, position: str) -> List[str]:
        """获取某个位置的开池范围（所有应该加注的手牌）"""
        position = position.upper()
        strategy_table = self.strategy_tables.get(position, {})

        raise_hands = []
        for hand, (action, freq) in strategy_table.items():
            if hand != 'default' and action == Action.RAISE and freq >= 50:
                raise_hands.append(hand)

        return sorted(raise_hands)


# ============================================================
# 第三部分：GUI界面
# ============================================================

class GTOAdvisorApp:
    """GTO策略推荐器应用"""

    def __init__(self, root):
        self.root = root
        self.engine = GTOEngine()
        self.root.title("GTO策略推荐器 v1.0")
        self.root.geometry("850x650")
        self.root.configure(bg='#1e1e1e')

        self.setup_ui()

    def setup_ui(self):
        """设置界面"""
        # 标题
        title_frame = tk.Frame(self.root, bg='#1e1e1e', height=70)
        title_frame.pack(fill='x', padx=20, pady=(20, 10))
        title_frame.pack_propagate(False)

        title = tk.Label(title_frame,
                       text="🎰 GTO策略推荐器",
                       font=('Microsoft YaHei', 22, 'bold'),
                       bg='#1e1e1e',
                       fg='#ff6b6b')
        title.pack(side='left')

        subtitle = tk.Label(title_frame,
                          text="GTO Advisor",
                          font=('Arial', 12),
                          bg='#1e1e1e',
                          fg='#888888')
        subtitle.pack(side='left', padx=(15, 0), pady=(8, 0))

        # 输入区域
        input_frame = tk.Frame(self.root, bg='#2b2b2b', relief='raised', bd=1)
        input_frame.pack(fill='x', padx=20, pady=10)

        # 手牌输入
        hand_frame = tk.Frame(input_frame, bg='#2b2b2b')
        hand_frame.pack(pady=15)

        tk.Label(hand_frame,
                text="🎴 手牌:",
                font=('Microsoft YaHei', 12, 'bold'),
                bg='#2b2b2b',
                fg='#ffffff').grid(row=0, column=0, padx=5)

        self.hand_var = tk.StringVar(value="AKs")
        self.hand_entry = tk.Entry(hand_frame,
                                  textvariable=self.hand_var,
                                  font=('Consolas', 14, 'bold'),
                                  width=12,
                                  bg='#3b3b3b',
                                  fg='#00ff88',
                                  insertbackground='#00ff88',
                                  relief='flat',
                                  bd=5)
        self.hand_entry.grid(row=0, column=1, padx=5)
        self.hand_entry.bind('<Return>', lambda e: self.analyze())

        hint = tk.Label(hand_frame,
                       text="格式: AA, AKs, KJo",
                       font=('Microsoft YaHei', 9),
                       bg='#2b2b2b',
                       fg='#666666')
        hint.grid(row=0, column=2, padx=10)

        # 位置选择
        pos_frame = tk.Frame(input_frame, bg='#2b2b2b')
        pos_frame.pack(pady=(0, 15))

        tk.Label(pos_frame,
                text="📍 位置:",
                font=('Microsoft YaHei', 12, 'bold'),
                bg='#2b2b2b',
                fg='#ffffff').grid(row=0, column=0, padx=5)

        self.position_var = tk.StringVar(value="BTN")
        positions = ['UTG', 'UTG+1', 'UTG+2', 'LJ', 'HJ', 'CO', 'BTN', 'SB', 'BB']
        self.pos_combo = ttk.Combobox(pos_frame,
                                      textvariable=self.position_var,
                                      values=positions,
                                      state='readonly',
                                      font=('Microsoft YaHei', 11),
                                      width=12)
        self.pos_combo.grid(row=0, column=1, padx=5)

        # 分析按钮
        btn_frame = tk.Frame(input_frame, bg='#2b2b2b')
        btn_frame.pack(pady=(0, 15))

        analyze_btn = tk.Button(btn_frame,
                              text="📊 分析GTO策略",
                              command=self.analyze,
                              font=('Microsoft YaHei', 12, 'bold'),
                              bg='#ff6b6b',
                              fg='white',
                              activebackground='#ff8e8e',
                              activeforeground='white',
                              relief='flat',
                              padx=30,
                              pady=8,
                              cursor='hand2')
        analyze_btn.pack()

        # 结果区域
        result_frame = tk.Frame(self.root, bg='#1e1e1e')
        result_frame.pack(fill='both', expand=True, padx=20, pady=(10, 20))

        # 结果标签
        result_label = tk.Label(result_frame,
                               text="📈 策略推荐结果",
                               font=('Microsoft YaHei', 13, 'bold'),
                               bg='#1e1e1e',
                               fg='#ff6b6b')
        result_label.pack(anchor='w', pady=(0, 10))

        # 文本框和滚动条
        text_frame = tk.Frame(result_frame, bg='#1e1e1e')
        text_frame.pack(fill='both', expand=True)

        self.result_text = tk.Text(text_frame,
                                  font=('Consolas', 11),
                                  bg='#252525',
                                  fg='#d4d4d4',
                                  insertbackground='#00ff88',
                                  relief='flat',
                                  padx=15,
                                  pady=15,
                                  wrap='word')
        self.result_text.pack(side='left', fill='both', expand=True)

        scrollbar = ttk.Scrollbar(text_frame, command=self.result_text.yview)
        scrollbar.pack(side='right', fill='y')
        self.result_text.config(yscrollcommand=scrollbar.set)

        # 配置文本样式
        self.result_text.tag_config('title', foreground='#ff6b6b', font=('Consolas', 13, 'bold'))
        self.result_text.tag_config('hand', foreground='#00ff88', font=('Consolas', 12, 'bold'))
        self.result_text.tag_config('position', foreground='#4fc3f7')
        self.result_text.tag_config('action_raise', foreground='#00ff88')
        self.result_text.tag_config('action_fold', foreground='#ff4444')
        self.result_text.tag_config('action_call', foreground='#4fc3f7')
        self.result_text.tag_config('freq_high', foreground='#00ff88')
        self.result_text.tag_config('freq_mid', foreground='#ffaa00')
        self.result_text.tag_config('freq_low', foreground='#ff4444')
        self.result_text.tag_config('info', foreground='#888888')
        self.result_text.tag_config('separator', foreground='#444444')

        # 显示欢迎信息
        self.show_welcome()

    def show_welcome(self):
        """显示欢迎信息"""
        welcome = """╔══════════════════════════════════════════════════════════════╗
║                     🎰 GTO策略推荐器 v1.0                    ║
╚══════════════════════════════════════════════════════════════╝

📖 使用说明:

  1️⃣  输入手牌 (支持多种格式)
        • 对子:     AA, KK, QQ, 22
        • 同花:     AKs, QJs, T9s  (s = Suited 同花)
        • 异色:     AKo, KQo, JTo  (o = Offsuit 异色)

  2️⃣  选择你的位置
        • UTG (枪口位) → BTN (按钮位) 位置越靠后越松

  3️⃣  点击"分析GTO策略"按钮或按回车键

───────────────────────────────────────────────────────────────

💡 GTO策略说明:

  GTO (Game Theory Optimal) 博弈论最优策略
  • 长期来看，GTO策略不会被对手利用
  • 适合用于学习和平衡自己的打法
  • 实际游戏中可根据对手调整策略

───────────────────────────────────────────────────────────────

🚀 开始输入手牌，查看GTO策略推荐吧！
"""
        self.result_text.insert('1.0', welcome)

    def parse_hand(self, hand_str: str) -> Hand:
        """解析手牌输入"""
        hand_str = hand_str.strip().upper()

        # 尝试标准表示法
        try:
            return Hand.from_notation(hand_str)
        except:
            pass

        # 尝试完整表示法 (如 AhKs)
        if len(hand_str) >= 4:
            try:
                rank_map = {
                    '2': '2', '3': '3', '4': '4', '5': '5', '6': '6', '7': '7',
                    '8': '8', '9': '9', 'T': 'T', 'J': 'J', 'Q': 'Q', 'K': 'K', 'A': 'A',
                    '10': 'T'
                }
                suit_map = {'S': '♠', 'H': '♥', 'D': '♦', 'C': '♣',
                           '♠': '♠', '♥': '♥', '♦': '♦', '♣': '♣'}

                # 解析第一张牌
                r1 = hand_str[0].upper()
                s1 = hand_str[1]
                if r1 == '1' and hand_str[1] == '0':
                    r1 = 'T'
                    s1 = hand_str[2] if len(hand_str) > 2 else 's'
                    offset = 3
                else:
                    offset = 2

                # 解析第二张牌
                r2 = hand_str[offset].upper()
                s2 = hand_str[offset + 1] if len(hand_str) > offset + 1 else ('s' if offset > 2 else 'h')

                return Hand(rank_map[r1], suit_map.get(s1.upper(), '♠'),
                           rank_map[r2], suit_map.get(s2.upper(), '♥'))
            except:
                pass

        raise ValueError(f"无法解析手牌: {hand_str}")

    def analyze(self):
        """分析手牌并显示GTO策略"""
        hand_str = self.hand_var.get()
        position = self.position_var.get()

        if not hand_str:
            messagebox.showwarning("提示", "请输入手牌！")
            return

        try:
            hand = self.parse_hand(hand_str)
        except Exception as e:
            messagebox.showerror("错误",
                               f"无法识别手牌: {hand_str}\n\n"
                               f"正确格式示例:\n"
                               f"  • 对子: AA, KK, 22\n"
                               f"  • 同花: AKs, QJs, T9s\n"
                               f"  • 异色: AKo, KQo, JTo\n\n"
                               f"错误详情: {str(e)}")
            return

        # 获取策略
        action, freq = self.engine.get_strategy(hand.notation, position)

        # 显示结果
        self.display_result(hand, position, action, freq)

    def display_result(self, hand, position, action, freq):
        """显示分析结果"""
        self.result_text.delete('1.0', tk.END)

        # 标题
        self.result_text.insert(tk.END, "═" * 60 + "\n\n", 'separator')
        self.result_text.insert(tk.END, "  🎴 手牌:   ", 'info')
        self.result_text.insert(tk.END, f"{hand.notation}\n", 'hand')
        self.result_text.insert(tk.END, f"  📍 位置:   {position}\n", 'position')
        self.result_text.insert(tk.END, f"  📊 情况:   RFI (第一个加注)\n", 'info')
        self.result_text.insert(tk.END, "\n" + "═" * 60 + "\n\n", 'separator')

        # GTO推荐
        self.result_text.insert(tk.END, "  📈 GTO策略推荐:\n\n", 'title')

        # 主要推荐动作
        if action == Action.RAISE:
            action_color = 'action_raise'
            freq_color = 'freq_high' if freq >= 70 else ('freq_mid' if freq >= 30 else 'freq_low')

            self.result_text.insert(tk.END, f"  ✅ 推荐动作: ", 'info')
            self.result_text.insert(tk.END, f"{action.value}\n\n", action_color)

            self.result_text.insert(tk.END, f"  📊 执行频率: ", 'info')
            self.result_text.insert(tk.END, f"{freq:.0f}%\n\n", freq_color)

            # 频率条
            bar_len = int(freq / 5)
            bar = '█' * bar_len + '░' * (20 - bar_len)
            self.result_text.insert(tk.END, f"  {bar}\n\n", freq_color)

            # 策略说明
            if freq >= 90:
                self.result_text.insert(tk.END, "  💡 策略说明: 这是一手必须加注的牌\n\n", 'info')
            elif freq >= 70:
                self.result_text.insert(tk.END, "  💡 策略说明: 这手牌应该高频率加注\n\n", 'info')
            elif freq >= 50:
                self.result_text.insert(tk.END, "  💡 策略说明: 这手牌可以混合策略（加注/弃牌）\n\n", 'info')
            else:
                self.result_text.insert(tk.END, "  💡 策略说明: 这手牌偶尔可以加注\n\n", 'info')

        else:  # FOLD
            self.result_text.insert(tk.END, f"  ❌ 推荐动作: ", 'info')
            self.result_text.insert(tk.END, f"{action.value}\n\n", 'action_fold')
            self.result_text.insert(tk.END, f"  📊 执行频率: {freq:.0f}%\n\n", 'freq_low')
            self.result_text.insert(tk.END, "  💡 策略说明: 这手牌应该弃牌\n\n", 'info')

        # 额外信息
        self.result_text.insert(tk.END, "─" * 60 + "\n\n", 'separator')

        rank = self.engine.get_hand_rank(hand.notation)
        self.result_text.insert(tk.END, f"  📊 手牌排名: {rank}/169\n", 'info')
        self.result_text.insert(tk.END, f"  🎯 手牌类型: {hand.hand_type.value}\n", 'info')

        # 各位置策略对比
        self.result_text.insert(tk.END, "\n" + "─" * 60 + "\n\n", 'separator')
        self.result_text.insert(tk.END, "  📋 各位置策略对比:\n\n", 'title')

        for pos in ['UTG', 'HJ', 'CO', 'BTN', 'SB']:
            pos_action, pos_freq = self.engine.get_strategy(hand.notation, pos)
            if pos_action == Action.RAISE:
                if pos_freq >= 70:
                    color = 'freq_high'
                    status = "✅ 加注"
                else:
                    color = 'freq_mid'
                    status = "⚠️ 混合"
            else:
                color = 'freq_low'
                status = "❌ 弃牌"

            self.result_text.insert(tk.END, f"  {pos:5s}: ", 'info')
            self.result_text.insert(tk.END, f"{status:8s} ({pos_freq:.0f}%)\n", color)

        self.result_text.insert(tk.END, "\n" + "═" * 60 + "\n", 'separator')


# ============================================================
# 主程序入口
# ============================================================

def main():
    """主函数"""
    root = tk.Tk()

    # 设置窗口图标（如果有的话）
    try:
        root.iconbitmap('assets/icon.ico')
    except:
        pass

    # 创建应用
    app = GTOAdvisorApp(root)

    # 居中窗口
    root.update_idletasks()
    width = root.winfo_reqwidth()
    height = root.winfo_reqheight()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"+{x}+{y}")

    # 运行主循环
    root.mainloop()


if __name__ == "__main__":
    main()
