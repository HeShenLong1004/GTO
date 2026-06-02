"""
GTO策略推荐器 - 简化版GUI
确保能正常运行的基础版本
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.card_utils import Hand, parse_hand_input
from core.gto_engine import GTOEngine


class SimpleGTOAdvisor:
    """简化的GTO策略推荐器"""

    def __init__(self, root):
        self.root = root
        self.engine = GTOEngine()
        self.root.title("GTO策略推荐器 v1.0")
        self.root.geometry("800x600")
        self.root.configure(bg='#2b2b2b')

        self.setup_ui()

    def setup_ui(self):
        """创建界面"""
        # 标题
        title = tk.Label(self.root,
                        text="🎰 GTO策略推荐器",
                        font=('Microsoft YaHei', 20, 'bold'),
                        bg='#2b2b2b',
                        fg='#ff6b6b')
        title.pack(pady=20)

        # 输入区域
        input_frame = tk.Frame(self.root, bg='#2b2b2b')
        input_frame.pack(pady=20)

        # 手牌输入
        tk.Label(input_frame,
                text="输入手牌:",
                font=('Microsoft YaHei', 12),
                bg='#2b2b2b',
                fg='white').grid(row=0, column=0, padx=5, pady=5)

        self.hand_var = tk.StringVar(value="AKs")
        self.hand_entry = tk.Entry(input_frame,
                                  textvariable=self.hand_var,
                                  font=('Consolas', 14),
                                  width=15,
                                  bg='#3b3b3b',
                                  fg='#00ff88',
                                  insertbackground='#00ff88')
        self.hand_entry.grid(row=0, column=1, padx=5, pady=5)
        self.hand_entry.bind('<Return>', lambda e: self.analyze())

        tk.Label(input_frame,
                text="示例: AA, AKs, KJo",
                font=('Microsoft YaHei', 9),
                bg='#2b2b2b',
                fg='#888888').grid(row=0, column=2, padx=10)

        # 位置选择
        tk.Label(input_frame,
                text="位置:",
                font=('Microsoft YaHei', 12),
                bg='#2b2b2b',
                fg='white').grid(row=1, column=0, padx=5, pady=5)

        self.position_var = tk.StringVar(value="BTN")
        positions = ['UTG', 'UTG+1', 'UTG+2', 'LJ', 'HJ', 'CO', 'BTN', 'SB', 'BB']
        self.pos_combo = ttk.Combobox(input_frame,
                                      textvariable=self.position_var,
                                      values=positions,
                                      state='readonly',
                                      font=('Microsoft YaHei', 11),
                                      width=12)
        self.pos_combo.grid(row=1, column=1, padx=5, pady=5, sticky='w')

        # 分析按钮
        analyze_btn = tk.Button(input_frame,
                              text="📊 分析策略",
                              command=self.analyze,
                              font=('Microsoft YaHei', 12, 'bold'),
                              bg='#ff6b6b',
                              fg='white',
                              activebackground='#ff8e8e',
                              relief='flat',
                              padx=20,
                              pady=5,
                              cursor='hand2')
        analyze_btn.grid(row=2, column=0, columnspan=3, pady=20)

        # 结果区域
        result_frame = tk.Frame(self.root, bg='#2b2b2b')
        result_frame.pack(fill='both', expand=True, padx=20, pady=20)

        # 结果标签
        tk.Label(result_frame,
                text="📈 策略推荐结果",
                font=('Microsoft YaHei', 14, 'bold'),
                bg='#2b2b2b',
                fg='#ff6b6b').pack(anchor='w', pady=(0, 10))

        # 文本框
        self.result_text = tk.Text(result_frame,
                                  font=('Consolas', 11),
                                  bg='#1e1e1e',
                                  fg='#d4d4d4',
                                  insertbackground='#00ff88',
                                  relief='flat',
                                  padx=15,
                                  pady=15,
                                  wrap='word')
        self.result_text.pack(fill='both', expand=True)

        # 滚动条
        scrollbar = ttk.Scrollbar(result_frame, command=self.result_text.yview)
        scrollbar.pack(side='right', fill='y')
        self.result_text.config(yscrollcommand=scrollbar.set)

        # 配置文本标签样式
        self.result_text.tag_config('title', foreground='#ff6b6b', font=('Consolas', 13, 'bold'))
        self.result_text.tag_config('hand', foreground='#00ff88', font=('Consolas', 12, 'bold'))
        self.result_text.tag_config('position', foreground='#4fc3f7')
        self.result_text.tag_config('action', foreground='#ffaa00')
        self.result_text.tag_config('freq_high', foreground='#00ff88')
        self.result_text.tag_config('freq_mid', foreground='#ffaa00')
        self.result_text.tag_config('freq_low', foreground='#ff4444')
        self.result_text.tag_config('info', foreground='#888888')

        # 显示欢迎信息
        self.show_welcome()

    def show_welcome(self):
        """显示欢迎信息"""
        welcome = """╔═══════════════════════════════════════════════════════╗
║           🎰 欢迎使用GTO策略推荐器 🎰              ║
╚═══════════════════════════════════════════════════════╝

📖 使用说明:

  1. 输入手牌 (格式: AA, AKs, KJo, AhKs)
  2. 选择位置 (UTG, HJ, CO, BTN, SB, BB)
  3. 点击"分析策略"或按回车键

💡 手牌格式说明:
  • 对子:     AA, KK, QQ, 22
  • 同花:     AKs, QJs, T9s  (s=suited同花)
  • 异色:     AKo, KQo, JTo  (o=offsuit异色)

───────────────────────────────────────────────────────

本工具基于GTO策略，提供德州扑克最优打法建议。
"""
        self.result_text.insert('1.0', welcome)

    def analyze(self):
        """分析手牌"""
        hand_str = self.hand_var.get().strip()
        position = self.position_var.get()

        if not hand_str:
            messagebox.showwarning("提示", "请输入手牌！")
            return

        # 解析手牌
        hand = parse_hand_input(hand_str)
        if hand is None:
            messagebox.showerror("错误",
                               f"无法识别手牌: {hand_str}\n\n"
                               f"正确格式示例:\n"
                               f"  AA, KK (对子)\n"
                               f"  AKs, QJs (同花)\n"
                               f"  AKo, KQo (异色)")
            return

        # 获取策略
        strategy = self.engine.get_preflop_strategy(hand.notation, position)

        # 显示结果
        self.display_result(hand, strategy)

    def display_result(self, hand, strategy):
        """显示分析结果"""
        self.result_text.delete('1.0', tk.END)

        # 标题
        self.result_text.insert(tk.END, "═" * 55 + "\n\n", 'info')
        self.result_text.insert(tk.END, "  🎴 手牌: ", 'info')
        self.result_text.insert(tk.END, f"{hand.notation}\n", 'hand')
        self.result_text.insert(tk.END, f"  📍 位置: {strategy.position}\n", 'position')
        self.result_text.insert(tk.END, f"  📊 情况: {strategy.situation}\n", 'info')
        self.result_text.insert(tk.END, "\n" + "═" * 55 + "\n\n", 'info')

        # 策略推荐
        self.result_text.insert(tk.END, "  📈 GTO策略推荐:\n\n", 'title')

        for action in strategy.actions:
            freq = action.frequency
            action_name = action.action.value

            # 选择颜色标签
            if freq >= 70:
                tag = 'freq_high'
            elif freq >= 30:
                tag = 'freq_mid'
            else:
                tag = 'freq_low'

            # 创建频率条
            bar_len = int(freq / 5)
            bar = '█' * bar_len + '░' * (20 - bar_len)

            self.result_text.insert(tk.END, f"  {action_name}:\n", 'action')
            self.result_text.insert(tk.END, f"    频率: {freq:.0f}%  ", 'info')
            self.result_text.insert(tk.END, f"{bar}\n\n", tag)

        # 额外信息
        self.result_text.insert(tk.END, "─" * 55 + "\n\n", 'info')
        rank = self.engine.get_hand_rank(hand.notation)
        self.result_text.insert(tk.END, f"  📊 手牌排名: {rank}/169\n", 'info')
        self.result_text.insert(tk.END, f"  🎯 手牌类型: {hand.hand_type.value}\n", 'info')


def main():
    """主函数"""
    root = tk.Tk()
    app = SimpleGTOAdvisor(root)

    # 居中窗口
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    root.mainloop()


if __name__ == "__main__":
    main()
