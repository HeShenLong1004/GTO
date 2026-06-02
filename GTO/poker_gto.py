#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GTO策略推荐器 - 单文件完整版
类似GTO Wizard的德扑GTO策略分析工具

使用方法: python poker_gto.py
"""

import tkinter as tk
from tkinter import ttk, messagebox
from enum import Enum

# ==========================================
# 配置区域 - GTO策略表
# ==========================================

# 位置定义和对应的RFI策略
# 频率表示: 100 = 总是加注, 0 = 总是弃牌
GTO_STRATEGY = {
    'UTG': {
        # 强牌 - 100%加注
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        # 中等牌 - 高频率
        'AJs': 90, 'KQs': 90, '99': 90, 'AJo': 70,
        'ATs': 70, 'KJs': 60, 'QJs': 60, 'JTs': 50,
        'KQo': 40, '88': 60,
    },
    'HJ': {
        # 扩展范围
        'AA': 100, 'KK': 100, 'QQ': 100, 'JJ': 100, 'TT': 100,
        '99': 100, 'AKs': 100, 'AKo': 100, 'AQs': 100, 'AQo': 100,
        'AJs': 100, 'AJo': 90, 'ATs': 90, 'ATo': 70,
        'A9s': 70, 'KQs': 100, 'KQo': 80, 'KJs': 90,
        'KJo': 70, 'KTs': 70, 'QJs': 90, 'QJo': 60,
        'JTs': 90, 'JTo': 60, 'T9s': 60, '88': 100,
        '77': 80, '66': 60,
    },
    'CO': {
        # 更宽的范围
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
        # 最宽范围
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
        # 特殊位置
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
    """
    解析手牌字符串
    支持格式: AA, AKs, KJo, AhKs
    返回: (rank1, rank2, is_suited) 或 None
    """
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
            return (hand_str[0], hand_str[1], False)
        return None

    # 格式2: AKs, KJo (标准表示法)
    if len(hand_str) == 3:
        r1, r2, st = hand_str[0], hand_str[1], hand_str[2]
        if r1 in rank_map and r2 in rank_map and r1 != r2:
            is_suited = (st == 'S')
            # 确保大牌在前
            if rank_map[r1] < rank_map[r2]:
                r1, r2 = r2, r1
            return (r1, r2, is_suited)
        return None

    # 格式3: AhKs (完整表示法)
    if len(hand_str) == 4:
        r1, s1 = hand_str[0], hand_str[1].upper()
        r2, s2 = hand_str[2], hand_str[3].upper()

        if r1 in rank_map and r2 in rank_map:
            is_suited = (s1.upper() == s2.upper())
            if rank_map[r1] < rank_map[r2]:
                r1, r2 = r2, r1
            return (r1, r2, is_suited)
        return None

    return None

def hand_to_notation(hand_tuple):
    """将手牌元组转换为标准表示法"""
    r1, r2, is_suited = hand_tuple
    if r1 == r2:
        return f"{r1}{r2}"
    elif is_suited:
        return f"{r1}{r2}s"
    else:
        return f"{r1}{r2}o"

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
    """
    获取GTO策略
    返回: (动作, 频率)
    动作: 'raise' = 加注, 'fold' = 弃牌
    """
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
                       font=('Microsoft YaHei', 24, 'bold'),
                       bg='#1e1e1e',
                       fg='#ff6b6b')
        title.pack(anchor='w')

        subtitle = tk.Label(title_frame,
                          text="GTO Advisor - 基于博弈论最优策略",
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
                text="手牌:",
                font=('Microsoft YaHei', 12, 'bold'),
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
                      text="示例: AA, AKs, KJo",
                      font=('Microsoft YaHei', 9),
                      bg='#2b2b2b',
                      fg='#666666')
        hint.grid(row=0, column=2, padx=(10, 0))

        # 位置选择
        pos_frame = tk.Frame(input_frame, bg='#2b2b2b')
        pos_frame.pack(pady=(0, 20))

        tk.Label(pos_frame,
                text="位置:",
                font=('Microsoft YaHei', 12, 'bold'),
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
                              text="分析策略",
                              command=self.analyze,
                              font=('Microsoft YaHei', 11, 'bold'),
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
                               text="策略推荐结果",
                               font=('Microsoft YaHei', 13, 'bold'),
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
                     GTO策略推荐器 v1.0
============================================================

使用说明:

  1. 输入手牌
     格式: AA (对子) | AKs (同花) | KJo (异色)

  2. 选择位置
     UTG (枪口) -> HJ -> CO -> BTN (按钮) 位置越后越松

  3. 点击"分析策略"或按回车键

------------------------------------------------------------

GTO策略说明:

  GTO = Game Theory Optimal (博弈论最优)
  - 长期来看不会被对手利用的策略
  - 适合用于学习和平衡打法
  - 实际游戏中可根据对手调整

------------------------------------------------------------

开始输入手牌，查看GTO策略推荐吧！
"""
        self.result_text.insert('1.0', welcome)

    def analyze(self):
        """分析手牌并显示策略"""
        hand_str = self.hand_var.get()
        position = self.position_var.get()

        if not hand_str:
            messagebox.showwarning("提示", "请输入手牌！")
            return

        # 解析手牌
        hand_tuple = parse_hand(hand_str)
        if hand_tuple is None:
            messagebox.showerror("错误",
                               f"无法识别手牌: {hand_str}\n\n"
                               f"正确格式:\n"
                               f"  AA, KK (对子)\n"
                               f"  AKs, QJs (同花)\n"
                               f"  AKo, KQo (异色)")
            return

        hand_notation = hand_to_notation(hand_tuple)

        # 获取策略
        action, freq = get_gto_strategy(hand_notation, position)

        # 显示结果
        self.display_result(hand_notation, position, action, freq, hand_tuple)

    def display_result(self, hand_notation, position, action, freq, hand_tuple):
        """显示分析结果"""
        self.result_text.delete('1.0', tk.END)

        # 标题
        self.result_text.insert(tk.END, "=" * 60 + "\n\n", 'gray')
        self.result_text.insert(tk.END, "  手牌:   ", 'gray')
        self.result_text.insert(tk.END, f"{hand_notation}\n\n", ('green', 'bold'))
        self.result_text.insert(tk.END, f"  位置:   {position}\n", 'blue')
        self.result_text.insert(tk.END, f"  情况:   RFI (第一个加注)\n\n", 'gray')
        self.result_text.insert(tk.END, "=" * 60 + "\n\n", 'gray')

        # 策略推荐
        self.result_text.insert(tk.END, "  GTO策略推荐:\n\n", ('red', 'bold'))

        if action == 'raise':
            self.result_text.insert(tk.END, "  推荐动作: ", 'gray')
            self.result_text.insert(tk.END, "加注\n\n", ('green', 'bold'))

            self.result_text.insert(tk.END, f"  执行频率: {freq:.0f}%\n\n", 'yellow')

            # 频率条
            bar_len = int(freq / 5)
            bar = '█' * bar_len + '░' * (20 - bar_len)
            self.result_text.insert(tk.END, f"  {bar}\n\n", 'green')

            # 策略说明
            if freq >= 90:
                self.result_text.insert(tk.END, "  说明: 这是一手必须加注的牌\n\n", 'gray')
            elif freq >= 70:
                self.result_text.insert(tk.END, "  说明: 这手牌应该高频率加注\n\n", 'gray')
            else:
                self.result_text.insert(tk.END, "  说明: 这手牌可以混合策略\n\n", 'gray')
        else:
            self.result_text.insert(tk.END, "  推荐动作: ", 'gray')
            self.result_text.insert(tk.END, "弃牌\n\n", ('red', 'bold'))
            self.result_text.insert(tk.END, "  说明: 这手牌应该弃牌\n\n", 'gray')

        # 额外信息
        self.result_text.insert(tk.END, "-" * 60 + "\n\n", 'gray')

        rank = get_hand_rank(hand_notation)
        self.result_text.insert(tk.END, f"  手牌排名: {rank}/169\n", 'gray')
        self.result_text.insert(tk.END, f"  手牌类型: {hand_notation}\n", 'gray')

        # 各位置策略对比
        self.result_text.insert(tk.END, "\n" + "-" * 60 + "\n\n", 'gray')
        self.result_text.insert(tk.END, "  各位置策略对比:\n\n", ('red', 'bold'))

        for pos in ['UTG', 'HJ', 'CO', 'BTN', 'SB']:
            pos_action, pos_freq = get_gto_strategy(hand_notation, pos)
            if pos_action == 'raise':
                if pos_freq >= 70:
                    color = 'green'
                    status = "加注"
                else:
                    color = 'yellow'
                    status = "混合"
            else:
                color = 'red'
                status = "弃牌"

            self.result_text.insert(tk.END, f"  {pos:5s}: ", 'gray')
            self.result_text.insert(tk.END, f"{status:8s} ({pos_freq:.0f}%)\n", color)


# ==========================================
# 主程序
# ==========================================

def main():
    """主函数"""
    root = tk.Tk()

    # 设置窗口图标
    try:
        root.iconbitmap('assets/icon.ico')
    except:
        pass

    # 创建应用
    app = GTOAdvisor(root)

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
