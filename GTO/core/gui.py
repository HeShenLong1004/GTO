"""
GTO策略推荐器 GUI界面
使用tkinter构建
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Optional
import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.card_utils import Hand, Position, parse_hand_input, ALL_HANDS, Suit, Rank
from core.gto_engine import GTOEngine, Action, StrategyAction


class GTOAdvisorGUI:
    """GTO策略推荐器主界面"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.engine = GTOEngine()
        self.selected_hand = None
        self.selected_position = tk.StringVar(value="BTN")

        self.setup_ui()
        self.root.title("GTO策略推荐器 - GTO Advisor")
        self.root.geometry("900x700")
        self.root.configure(bg='#1a1a2e')

        # 设置样式
        self.setup_styles()

    def setup_styles(self):
        """设置UI样式"""
        style = ttk.Style()
        style.theme_use('clam')

        # 配置颜色
        bg_color = '#1a1a2e'
        fg_color = '#e0e0e0'
        accent_color = '#0f3460'
        button_color = '#16213e'

        style.configure('Title.TLabel',
                       background=bg_color,
                       foreground='#e94560',
                       font=('Arial', 20, 'bold'))

        style.configure('Subtitle.TLabel',
                       background=bg_color,
                       foreground=fg_color,
                       font=('Arial', 12))

        style.configure('Result.TLabel',
                       background=bg_color,
                       foreground='#00ff88',
                       font=('Arial', 14, 'bold'))

        style.configure('TButton',
                       font=('Arial', 10, 'bold'),
                       padding=5)

        style.configure('TEntry',
                       font=('Arial', 12),
                       padding=5)

    def setup_ui(self):
        """设置UI组件"""
        # 主标题
        title_frame = tk.Frame(self.root, bg='#1a1a2e', height=60)
        title_frame.pack(fill='x', padx=20, pady=10)
        title_frame.pack_propagate(False)

        title_label = ttk.Label(title_frame, text="🎰 GTO策略推荐器", style='Title.TLabel')
        title_label.pack(side='left')

        subtitle = ttk.Label(title_frame, text="GTO Advisor v1.0", style='Subtitle.TLabel')
        subtitle.pack(side='left', padx=(10, 0))

        # 输入区域
        input_frame = tk.Frame(self.root, bg='#16213e', relief='raised', bd=2)
        input_frame.pack(fill='x', padx=20, pady=10)

        # 手牌输入
        hand_frame = tk.Frame(input_frame, bg='#16213e')
        hand_frame.pack(pady=15)

        ttk.Label(hand_frame, text="输入手牌:", background='#16213e',
                  foreground='#e0e0e0', font=('Arial', 12, 'bold')).pack(side='left', padx=5)

        self.hand_entry = tk.Entry(hand_frame, font=('Arial', 14, 'bold'),
                                  width=15, bg='#0f3460', fg='#00ff88',
                                  insertbackground='#00ff88',
                                  relief='flat', bd=5)
        self.hand_entry.pack(side='left', padx=5)
        self.hand_entry.insert(0, "AKs")

        # 绑定回车键
        self.hand_entry.bind('<Return>', lambda e: self.analyze_hand())

        # 手牌示例提示
        hint_label = ttk.Label(hand_frame, text="示例: AA, AKs, KJo, AhKs",
                               background='#16213e', foreground='#888888',
                               font=('Arial', 9))
        hint_label.pack(side='left', padx=10)

        # 位置选择
        pos_frame = tk.Frame(input_frame, bg='#16213e')
        pos_frame.pack(pady=10)

        ttk.Label(pos_frame, text="选择位置:", background='#16213e',
                  foreground='#e0e0e0', font=('Arial', 12, 'bold')).pack(side='left', padx=5)

        positions = ['UTG', 'UTG+1', 'UTG+2', 'LJ', 'HJ', 'CO', 'BTN', 'SB', 'BB']
        pos_combo = ttk.Combobox(pos_frame, textvariable=self.selected_position,
                                 values=positions, state='readonly',
                                 font=('Arial', 11), width=12)
        pos_combo.pack(side='left', padx=5)

        # 分析按钮
        analyze_btn = tk.Button(input_frame, text="📊 分析策略",
                               command=self.analyze_hand,
                               font=('Arial', 12, 'bold'),
                               bg='#e94560', fg='white',
                               activebackground='#ff6b81',
                               activeforeground='white',
                               relief='flat', bd=0,
                               padx=30, pady=8,
                               cursor='hand2')
        analyze_btn.pack(pady=15)

        # 结果区域
        result_frame = tk.Frame(self.root, bg='#1a1a2e')
        result_frame.pack(fill='both', expand=True, padx=20, pady=10)

        # 创建标签页
        self.notebook = ttk.Notebook(result_frame)
        self.notebook.pack(fill='both', expand=True)

        # 策略推荐标签页
        strategy_tab = tk.Frame(self.notebook, bg='#16213e')
        self.notebook.add(strategy_tab, text='📈 策略推荐')
        self.setup_strategy_tab(strategy_tab)

        # 范围表格标签页
        range_tab = tk.Frame(self.notebook, bg='#16213e')
        self.notebook.add(range_tab, text='🎯 范围表格')
        self.setup_range_tab(range_tab)

        # 手牌选择器标签页
        selector_tab = tk.Frame(self.notebook, bg='#16213e')
        self.notebook.add(selector_tab, text='🃏 手牌选择')
        self.setup_selector_tab(selector_tab)

    def setup_strategy_tab(self, parent):
        """设置策略推荐标签页"""
        # 结果文本区域
        self.result_text = tk.Text(parent,
                                  font=('Consolas', 12),
                                  bg='#0f3460', fg='#e0e0e0',
                                  insertbackground='#00ff88',
                                  relief='flat', bd=10,
                                  padx=15, pady=15,
                                  wrap='word')
        self.result_text.pack(fill='both', expand=True, padx=10, pady=10)

        # 滚动条
        scrollbar = ttk.Scrollbar(parent, command=self.result_text.yview)
        scrollbar.pack(side='right', fill='y')
        self.result_text.config(yscrollcommand=scrollbar.set)

        # 初始提示
        self.show_welcome_message()

    def setup_range_tab(self, parent):
        """设置范围表格标签页"""
        # 位置选择
        top_frame = tk.Frame(parent, bg='#16213e')
        top_frame.pack(fill='x', padx=10, pady=10)

        ttk.Label(top_frame, text="查看位置范围:",
                  background='#16213e', foreground='#e0e0e0',
                  font=('Arial', 11, 'bold')).pack(side='left', padx=5)

        self.range_position = tk.StringVar(value="BTN")
        pos_combo = ttk.Combobox(top_frame, textvariable=self.range_position,
                                 values=['UTG', 'HJ', 'CO', 'BTN', 'SB'],
                                 state='readonly', font=('Arial', 10), width=10)
        pos_combo.pack(side='left', padx=5)
        pos_combo.bind('<<ComboboxSelected>>', lambda e: self.update_range_chart())

        # 范围表格画布
        canvas_frame = tk.Frame(parent, bg='#16213e')
        canvas_frame.pack(fill='both', expand=True, padx=10, pady=10)

        self.range_canvas = tk.Canvas(canvas_frame, bg='#0f3460',
                                     highlightthickness=0)
        self.range_canvas.pack(fill='both', expand=True)

        # 绘制范围表格
        self.update_range_chart()

    def setup_selector_tab(self, parent):
        """设置手牌选择器标签页"""
        # 说明文字
        info = ttk.Label(parent,
                        text="点击手牌查看GTO策略推荐",
                        background='#16213e',
                        foreground='#e0e0e0',
                        font=('Arial', 12, 'bold'))
        info.pack(pady=10)

        # 手牌选择网格
        grid_frame = tk.Frame(parent, bg='#16213e')
        grid_frame.pack(expand=True)

        # 创建13x13手牌网格
        self.hand_buttons = {}
        ranks = ['A', 'K', 'Q', 'J', 'T', '9', '8', '7', '6', '5', '4', '3', '2']

        # 表头
        tk.Label(grid_frame, text="", bg='#16213e', width=6).grid(row=0, column=0)
        for j, rank in enumerate(ranks):
            tk.Label(grid_frame, text=rank, bg='#16213e', fg='#e0e0e0',
                    font=('Arial', 10, 'bold'), width=6).grid(row=0, column=j+1)

        # 手牌按钮
        for i, rank1 in enumerate(ranks):
            tk.Label(grid_frame, text=rank1, bg='#16213e', fg='#e0e0e0',
                    font=('Arial', 10, 'bold'), width=6).grid(row=i+1, column=0)

            for j, rank2 in enumerate(ranks):
                hand_str = self.get_hand_notation(rank1, rank2, i, j)
                btn = tk.Button(grid_frame,
                              text=hand_str,
                              width=6, height=1,
                              font=('Arial', 9),
                              command=lambda h=hand_str: self.select_hand_from_grid(h),
                              relief='flat',
                              cursor='hand2')
                btn.grid(row=i+1, column=j+1, padx=1, pady=1)
                self.hand_buttons[hand_str] = btn

        self.update_hand_grid_colors()

    def get_hand_notation(self, r1, r2, i, j):
        """获取手牌表示"""
        if i == j:
            return f"{r1}{r2}"
        elif i < j:
            return f"{r1}{r2}s"
        else:
            return f"{r2}{r1}o"

    def select_hand_from_grid(self, hand_str):
        """从网格选择手牌"""
        self.hand_entry.delete(0, tk.END)
        self.hand_entry.insert(0, hand_str)
        self.analyze_hand()

    def update_hand_grid_colors(self):
        """更新手牌网格颜色"""
        position = self.range_position.get()

        for hand_str, btn in self.hand_buttons.items():
            color = self.engine.get_hand_color(hand_str, position)
            colors = {
                'green': '#00ff88',
                'yellow': '#ffaa00',
                'red': '#ff4444',
                'gray': '#444444'
            }
            btn.configure(bg=colors.get(color, '#444444'),
                         activebackground=colors.get(color, '#444444'),
                         fg='white' if color != 'yellow' else 'black')

    def update_range_chart(self):
        """更新范围表格"""
        self.update_hand_grid_colors()

    def analyze_hand(self):
        """分析手牌并展示GTO策略"""
        hand_str = self.hand_entry.get().strip()
        position = self.selected_position.get()

        if not hand_str:
            messagebox.showwarning("输入错误", "请输入手牌！")
            return

        # 解析手牌
        hand = parse_hand_input(hand_str)
        if hand is None:
            messagebox.showerror("输入错误",
                               f"无法识别手牌: {hand_str}\n\n"
                               f"请使用以下格式:\n"
                               f"  - 对子: AA, KK, 22\n"
                               f"  - 同花: AKs, QJs, T9s\n"
                               f"  - 异色: AKo, KQo, JTo\n"
                               f"  - 完整表示: AhKs, Td9d")
            return

        # 获取策略
        strategy = self.engine.get_preflop_strategy(hand.notation, position)

        # 显示结果
        self.display_strategy(strategy, hand)

    def display_strategy(self, strategy, hand):
        """显示策略推荐"""
        self.result_text.delete(1.0, tk.END)

        # 标题
        self.result_text.insert(tk.END, "═" * 60 + "\n\n", 'separator')
        self.result_text.insert(tk.END, f"  🎴 手牌: {hand.notation}\n", 'hand')
        self.result_text.insert(tk.END, f"  📍 位置: {strategy.position}\n", 'position')
        self.result_text.insert(tk.END, f"  📊 情况: {strategy.situation}\n\n", 'situation')
        self.result_text.insert(tk.END, "═" * 60 + "\n\n", 'separator')

        # GTO推荐
        self.result_text.insert(tk.END, "  📈 GTO策略推荐:\n\n", 'title')

        for i, action in enumerate(strategy.actions):
            freq = action.frequency
            action_name = action.action.value

            # 根据频率选择颜色
            if action.action == Action.FOLD:
                color = 'fold'
                bar_color = '█'
            elif action.action in [Action.RAISE, Action.BET]:
                color = 'raise'
                bar_color = '█'
            elif action.action == Action.CALL:
                color = 'call'
                bar_color = '█'
            else:
                color = 'check'
                bar_color = '█'

            # 创建频率条
            bar_length = int(freq / 5)
            bar = bar_color * bar_length + '░' * (20 - bar_length)

            self.result_text.insert(tk.END, f"  {action_name}:\n", color)
            self.result_text.insert(tk.END, f"    频率: {freq:.0f}%  {bar}\n\n", color)

        # 手牌排名
        rank = self.engine.get_hand_rank(hand.notation)
        self.result_text.insert(tk.END, "─" * 60 + "\n\n", 'separator')
        self.result_text.insert(tk.END, f"  📊 手牌排名: {rank}/169\n", 'info')
        self.result_text.insert(tk.END, f"  🎯 手牌类型: {hand.hand_type.value}\n", 'info')

        # 配置标签样式
        self.result_text.tag_config('separator', foreground='#555555')
        self.result_text.tag_config('hand', foreground='#00ff88', font=('Consolas', 14, 'bold'))
        self.result_text.tag_config('position', foreground='#4fc3f7', font=('Consolas', 12))
        self.result_text.tag_config('situation', foreground='#ffaa00', font=('Consolas', 12))
        self.result_text.tag_config('title', foreground='#e94560', font=('Consolas', 13, 'bold'))
        self.result_text.tag_config('fold', foreground='#ff4444')
        self.result_text.tag_config('raise', foreground='#00ff88')
        self.result_text.tag_config('call', foreground='#4fc3f7')
        self.result_text.tag_config('check', foreground='#ffaa00')
        self.result_text.tag_config('info', foreground='#cccccc', font=('Consolas', 11))

    def show_welcome_message(self):
        """显示欢迎信息"""
        welcome = """
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║           🎰 欢迎使用 GTO策略推荐器 🎰                    ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝

📖 使用说明:

  1. 在输入框中输入你的手牌，格式如下:
     • 对子:    AA, KK, QQ, 22
     • 同花:    AKs, QJs, T9s (s = suited)
     • 异色:    AKo, KQo, JTo (o = offsuit)
     • 完整:    AhKs, Td9d (h=红桃, d=方块, s=黑桃, c=梅花)

  2. 选择你的位置 (UTG, HJ, CO, BTN, SB, BB)

  3. 点击"分析策略"按钮或按回车键

  4. 查看GTO策略推荐结果

💡 提示: 切换标签页可以查看范围表格和手牌选择器

──────────────────────────────────────────────────────────

本工具基于GTO (Game Theory Optimal) 策略，
提供德州扑克最优打法建议。

祝你好运！🍀
"""
        self.result_text.insert(1.0, welcome)
        self.result_text.tag_config('welcome', foreground='#888888')
        self.result_text.tag_add('welcome', 1.0, tk.END)


def main():
    """主函数"""
    root = tk.Tk()
    app = GTOAdvisorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
