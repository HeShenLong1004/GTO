#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GTO策略推荐器 - 修复版
类似GTO Wizard的德扑GTO策略分析工具
"""

import tkinter as tk
from tkinter import ttk, messagebox

# ==========================================
# GTO策略表 (RFI - 第一个加注)
# ==========================================

GTO_STRATEGY = {
    'UTG': {
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        'AJs': 90, 'KQs': 90, '99': 90, 'AJo': 70,
        'ATs': 70, 'KJs': 60, 'QJs': 60, 'JTs': 50,
        'KQo': 40, '88': 60,
    },
    'HJ': {
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        '99': 100, 'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        'AJs': 100, 'AJo': 90, 'ATs': 90, 'ATo': 70,
        'A9s': 70, 'KQs': 100, 'KQo': 80, 'KJs': 90,
        'KJo': 70, 'KTs': 70, 'QJs': 90, 'QJo': 60,
        'JTs': 90, 'JTo': 60, 'T9s': 60, '88': 100,
        '77': 80, '66': 60,
    },
    'CO': {
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        '99': 100, '88': 100, '77': 100,
        'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        'AJs': 100, 'AJo': 100, 'ATs': 100, 'ATo': 90,
        'A9s': 90, 'A9o': 60, 'A8s': 80, 'A7s': 70,
        'A6s': 60, 'A5s': 70, 'A4s': 60, 'A3s': 50, 'A2s': 40,
        'KQs': 100, 'KQo': 90, 'KJs': 100, 'KJo': 90,
        'KTs': 90, 'KTo': 70, 'K9s': 60,
        'QJs': 100, 'QJo': 80, 'QTs': 90, 'QTo': 60,
        'JTs': 100, 'JTo': 80, 'T9s': 80, '98s': 70,
        '66': 90, '55': 80, '44': 70, '33': 60, '22': 50,
    },
    'BTN': {
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        '99': 100, '88': 100, '77': 100, '66': 100, '55': 100,
        '44': 100, '33': 100, '22': 100,
        'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        'AJs': 100, 'AJo': 100, 'ATs': 100, 'ATo': 100,
        'A9s': 100, 'A9o': 80, 'A8s': 90, 'A8o': 60,
        'A7s': 80, 'A7o': 40, 'A6s': 70, 'A6o': 30,
        'A5s': 80, 'A5o': 50, 'A4s': 70, 'A4o': 30,
        'A3s': 60, 'A3o': 20, 'A2s': 50, 'A2o': 10,
        'KQs': 100, 'KQo': 100, 'KJs': 100, 'KJo': 100,
        'KTs': 100, 'KTo': 90, 'K9s': 80, 'K9o': 50,
        'K8s': 60, 'K8o': 30, 'K7s': 40, 'K6s': 30,
        'QJs': 100, 'QJo': 100, 'QTs': 100, 'QTo': 80,
        'Q9s': 70, 'Q9o': 40, 'Q8s': 50,
        'JTs': 100, 'JTo': 90, 'J9s': 70, 'J8s': 50,
        'T9s': 90, 'T8s': 70, 'T7s': 40,
        '98s': 80, '97s': 50, '87s': 70, '76s': 60,
        '65s': 50, '54s': 40,
    },
    'SB': {
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        '99': 100, '88': 100, '77': 100,
        'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        'AJs': 100, 'AJo': 100, 'ATs': 100, 'ATo': 90,
        'A9s': 90, 'A9o': 70, 'A8s': 80, 'A8o': 50,
        'A7s': 70, 'A7o': 30, 'A6s': 60, 'A6o': 20,
        'A5s': 80, 'A5o': 40, 'A4s': 70, 'A4o': 20,
        'A3s': 60, 'A3o': 10, 'A2s': 50, 'A2o': 5,
        'KQs': 100, 'KQo': 90, 'KJs': 100, 'KJo': 90,
        'KTs': 90, 'KTo': 70, 'K9s': 70, 'K9o': 40,
        'K8s': 50, 'K7s': 30,
        'QJs': 100, 'QJo': 80, 'QTs': 90, 'QTo': 60,
        'Q9s': 60, 'Q8s': 40,
        'JTs': 100, 'JTo': 80, 'J9s': 60,
        'T9s': 80, 'T8s': 60, '98s': 70, '87s': 60,
        '66': 80, '55': 70, '44': 60, '33': 50, '22': 40,
    }
}

# ==========================================
# 工具函数
# ==========================================

def parse_hand(hand_str):
    """解析手牌字符串，返回标准表示法或None"""
    hand_str = hand_str.strip().upper()

    if len(hand_str) < 2 or len(hand_str) > 4:
        return None

    # 定义牌面映射
    rank_map = {
        '2': 2, '3': 3, '4': 4, '5': 5, '6': 6, '7': 7,
        '8': 8, '9': 9, 'T': 10, 'J': 11, 'Q': 12, 'K': 13, 'A': 14
    }

    # 格式1: AA, KK (对子)
    if len(hand_str) == 2:
        if hand_str[0] == hand_str[1] and hand_str[0] in rank_map:
            return hand_str
        return None

    # 格式2: AKs, KJo (标准表示法)
    if len(hand_str) == 3:
        r1, r2, st = hand_str[0], hand_str[1], hand_str[2]
        if r1 in rank_map and r2 in rank_map and r1 != r2:
            is_suited = (st == 'S')
            # 确保大牌在前
            if rank_map[r1] < rank_map[r2]:
                r1, r2 = r2, r1
            if is_suited:
                return f"{r1}{r2}s"
            else:
                return f"{r1}{r2}o"
        return None

    # 格式3: AhKs (完整表示法)
    if len(hand_str) == 4:
        r1, s1 = hand_str[0], hand_str[1].upper()
        r2, s2 = hand_str[2], hand_str[3].upper()

        if r1 in rank_map and r2 in rank_map:
            is_suited = (s1.upper() == s2.upper())
            if rank_map[r1] < rank_map[r2]:
                r1, r2 = r2, r1
            if is_suited:
                return f"{r1}{r2}s"
            else:
                return f"{r1}{r2}o"
        return None

    return None

def get_hand_rank(hand_notation):
    """获取手牌排名 (1-169)"""
    rank_map = {
        'AA': 1, 'KK': 2, 'QQ': 3, 'JJ': 4, 'AKs': 5, 'TT': 6,
        'AKo': 7, 'AQs': 8, 'AJs': 9, 'KQs': 10, '99': 11,
        'AQo': 12, 'KJs': 13, 'ATs': 14, 'QJs': 15, 'KQo': 16,
        '88': 17, 'KJo': 18, 'A9s': 19, 'ATo': 20,
    }
    return rank_map.get(hand_notation, 85)

def get_gto_strategy(hand_notation, position):
    """获取GTO策略，返回(动作, 频率)"""
    position = position.upper()
    strategy = GTO_STRATEGY.get(position, GTO_STRATEGY['BTN'])

    freq = strategy.get(hand_notation)
    if freq is None:
        return ('fold', 100)

    if freq >= 50:
        return ('raise', freq)
    else:
        return ('fold', 100)

# ==========================================
# GUI界面
# ==========================================

class GTOAdvisor:
    """GTO策略推荐器主界面"""

    def __init__(self, root):
        self.root = root
        self.root.title("GTO策略推荐器 v1.0")
        self.root.geometry("800x600")
        self.root.configure(bg='#1e1e1e')

        self.setup_ui()

    def setup_ui(self):
        """创建界面组件"""

        # === 标题区域 ===
        title_frame = tk.Frame(self.root, bg='#1e1e1e', height=80)
        title_frame.pack(fill='x', padx=20, pady=20)
        title_frame.pack_propagate(False)

        title = tk.Label(title_frame,
                       text="GTO策略推荐器",
                       font=('Arial', 24, 'bold'),
                       bg='#1e1e1e',
                       fg='#ff6b6b')
        title.pack(anchor='w')

        subtitle = tk.Label(title_frame,
                          text="GTO Advisor - Based on Game Theory Optimal",
                          font=('Arial', 11),
                          bg='#1e1e1e',
                          fg='#888888')
        subtitle.pack(anchor='w', pady=(5, 0))

        # === 输入区域 ===
        input_frame = tk.Frame(self.root, bg='#2b2b2b', relief='flat', bd=1)
        input_frame.pack(fill='x', padx=20, pady=(0, 20))

        # 手牌输入
        hand_frame = tk.Frame(input_frame, bg='#2b2b2b')
        hand_frame.pack(pady=20)

        tk.Label(hand_frame,
                text="Hand:",
                font=('Arial', 12, 'bold'),
                bg='#2b2b2b',
                fg='#ffffff').grid(row=0, column=0, padx=(0, 10))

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
        self.hand_entry.grid(row=0, column=1, padx=(0, 10))
        self.hand_entry.bind('<Return>', lambda e: self.analyze())

        hint = tk.Label(hand_frame,
                      text="Format: AA, AKs, KJo",
                      font=('Arial', 9),
                      bg='#2b2b2b',
                      fg='#666666')
        hint.grid(row=0, column=2, padx=(10, 0))

        # 位置选择
        pos_frame = tk.Frame(input_frame, bg='#2b2b2b')
        pos_frame.pack(pady=(0, 20))

        tk.Label(pos_frame,
                text="Position:",
                font=('Arial', 12, 'bold'),
                bg='#2b2b2b',
                fg='#ffffff').grid(row=0, column=0, padx=(0, 10))

        self.position_var = tk.StringVar(value="BTN")
        positions = ['UTG', 'HJ', 'CO', 'BTN', 'SB']
        self.pos_combo = ttk.Combobox(pos_frame,
                                      textvariable=self.position_var,
                                      values=positions,
                                      state='readonly',
                                      font=('Arial', 11),
                                      width=12)
        self.pos_combo.grid(row=0, column=1, padx=(0, 10))

        # 分析按钮
        analyze_btn = tk.Button(pos_frame,
                              text="Analyze",
                              command=self.analyze,
                              font=('Arial', 11, 'bold'),
                              bg='#ff6b6b',
                              fg='white',
                              activebackground='#ff8e8e',
                              activeforeground='white',
                              relief='flat',
                              padx=30,
                              pady=8,
                              cursor='hand2')
        analyze_btn.grid(row=0, column=2, padx=(20, 0))

        # === 结果区域 ===
        result_frame = tk.Frame(self.root, bg='#1e1e1e')
        result_frame.pack(fill='both', expand=True, padx=20, pady=(0, 20))

        # 结果标签
        result_label = tk.Label(result_frame,
                               text="Strategy Recommendation",
                               font=('Arial', 13, 'bold'),
                               bg='#1e1e1e',
                               fg='#ff6b6b')
        result_label.pack(anchor='w', pady=(0, 10))

        # 文本框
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
        self.result_text.tag_config('red', foreground='#ff6b6b')
        self.result_text.tag_config('green', foreground='#00ff88')
        self.result_text.tag_config('blue', foreground='#4fc3f7')
        self.result_text.tag_config('yellow', foreground='#ffaa00')
        self.result_text.tag_config('gray', foreground='#888888')
        self.result_text.tag_config('bold', font=('Consolas', 12, 'bold'))

        # 显示欢迎信息
        self.show_welcome()

    def show_welcome(self):
        """显示欢迎信息"""
        welcome = """============================================================
                     GTO Strategy Advisor v1.0
============================================================

How to Use:

  1. Enter your hand
     Format: AA (pair) | AKs (suited) | KJo (offsuit)

  2. Select position
     UTG (early) -> HJ -> CO -> BTN (late) - later = wider range

  3. Click "Analyze" or press Enter

------------------------------------------------------------

About GTO Strategy:

  GTO = Game Theory Optimal

  - unexploitable strategy
  - good for learning and balancing
  - can adjust based on opponents in real games

------------------------------------------------------------

Enter a hand to see GTO strategy recommendation!
"""
        self.result_text.insert('1.0', welcome)

    def analyze(self):
        """Analyze hand and display strategy"""
        hand_str = self.hand_var.get()
        position = self.position_var.get()

        if not hand_str:
            messagebox.showwarning("Warning", "Please enter a hand!")
            return

        # Parse hand
        hand_notation = parse_hand(hand_str)
        if hand_notation is None:
            messagebox.showerror("Error",
                               f"Cannot recognize hand: {hand_str}\n\n"
                               f"Correct format:\n"
                               f"  AA, KK (pair)\n"
                               f"  AKs, QJs (suited)\n"
                               f"  AKo, KQo (offsuit)")
            return

        # Get strategy
        action, freq = get_gto_strategy(hand_notation, position)

        # Display result
        self.display_result(hand_notation, position, action, freq)

    def display_result(self, hand_notation, position, action, freq):
        """Display analysis result"""
        self.result_text.delete('1.0', tk.END)

        # Title
        self.result_text.insert(tk.END, "=" * 60 + "\n\n", 'gray')
        self.result_text.insert(tk.END, "  Hand:   ", 'gray')
        self.result_text.insert(tk.END, f"{hand_notation}\n\n", ('green', 'bold'))
        self.result_text.insert(tk.END, f"  Position:   {position}\n", 'blue')
        self.result_text.insert(tk.END, f"  Situation:   RFI (Raise First In)\n\n", 'gray')
        self.result_text.insert(tk.END, "=" * 60 + "\n\n", 'gray')

        # Strategy recommendation
        self.result_text.insert(tk.END, "  GTO Strategy Recommendation:\n\n", ('red', 'bold'))

        if action == 'raise':
            self.result_text.insert(tk.END, "  Recommended Action: ", 'gray')
            self.result_text.insert(tk.END, "RAISE\n\n", ('green', 'bold'))

            self.result_text.insert(tk.END, f"  Frequency: {freq:.0f}%\n\n", 'yellow')

            # Frequency bar
            bar_len = int(freq / 5)
            bar = '█' * bar_len + '░' * (20 - bar_len)
            self.result_text.insert(tk.END, f"  {bar}\n\n", 'green')

            # Strategy explanation
            if freq >= 90:
                self.result_text.insert(tk.END, "  Note: This is a must-raise hand\n\n", 'gray')
            elif freq >= 70:
                self.result_text.insert(tk.END, "  Note: This hand should be raised frequently\n\n", 'gray')
            else:
                self.result_text.insert(tk.END, "  Note: This hand can be played as a mix\n\n", 'gray')
        else:
            self.result_text.insert(tk.END, "  Recommended Action: ", 'gray')
            self.result_text.insert(tk.END, "FOLD\n\n", ('red', 'bold'))
            self.result_text.insert(tk.END, "  Note: This hand should be folded\n\n", 'gray')

        # Extra information
        self.result_text.insert(tk.END, "-" * 60 + "\n\n", 'gray')

        rank = get_hand_rank(hand_notation)
        self.result_text.insert(tk.END, f"  Hand Rank: {rank}/169\n", 'gray')
        self.result_text.insert(tk.END, f"  Hand Type: {hand_notation}\n", 'gray')

        # Strategy comparison across positions
        self.result_text.insert(tk.END, "\n" + "-" * 60 + "\n\n", 'gray')
        self.result_text.insert(tk.END, "  Strategy by Position:\n\n", ('red', 'bold'))

        for pos in ['UTG', 'HJ', 'CO', 'BTN', 'SB']:
            pos_action, pos_freq = get_gto_strategy(hand_notation, pos)
            if pos_action == 'raise':
                if pos_freq >= 70:
                    color = 'green'
                    status = "Raise"
                else:
                    color = 'yellow'
                    status = "Mixed"
            else:
                color = 'red'
                status = "Fold"

            self.result_text.insert(tk.END, f"  {pos:5s}: ", 'gray')
            self.result_text.insert(tk.END, f"{status:8s} ({pos_freq:.0f}%)\n", color)


# ==========================================
# Main Program
# ==========================================

def main():
    """Main function"""
    root = tk.Tk()
    app = GTOAdvisor(root)

    # Center window
    root.update_idletasks()
    width = root.winfo_reqwidth()
    height = root.winfo_reqheight()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"+{x}+{y}")

    # Run main loop
    root.mainloop()


if __name__ == "__main__":
    main()
