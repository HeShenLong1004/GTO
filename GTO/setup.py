#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GTO策略推荐器 - 环境检测和安装辅助脚本
"""

import os
import sys
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk

class SetupWizard:
    """安装向导"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("GTO策略推荐器 - 安装向导")
        self.root.geometry("600x500")
        self.root.configure(bg='#1e1e1e')

        self.check_environment()

    def check_environment(self):
        """检测环境"""
        # 标题
        title = tk.Label(self.root,
                       text="GTO策略推荐器 - 环境检测",
                       font=('Microsoft YaHei', 16, 'bold'),
                       bg='#1e1e1e',
                       fg='#ff6b6b')
        title.pack(pady=20)

        # 检测结果
        result_frame = tk.Frame(self.root, bg='#1e1e1e')
        result_frame.pack(fill='both', expand=True, padx=30, pady=20)

        results = []

        # 检查Python
        python_ok = self.check_python()
        results.append(("Python", python_ok))

        # 检查tkinter
        tkinter_ok = self.check_tkinter()
        results.append(("tkinter", tkinter_ok))

        # 检查文件
        files_ok = self.check_files()
        results.append(("程序文件", files_ok))

        # 显示结果
        for i, (name, ok) in enumerate(results):
            status = "✅ 正常" if ok else "❌ 异常"
            color = "#00ff88" if ok else "#ff4444"

            frame = tk.Frame(result_frame, bg='#2b2b2b', relief='flat', bd=1)
            frame.pack(fill='x', pady=5)

            tk.Label(frame, text=name,
                    font=('Microsoft YaHei', 11),
                    bg='#2b2b2b',
                    fg='#ffffff').pack(side='left', padx=15, pady=10)

            tk.Label(frame, text=status,
                    font=('Microsoft YaHei', 11, 'bold'),
                    bg='#2b2b2b',
                    fg=color).pack(side='right', padx=15, pady=10)

        # 建议
        suggestion_frame = tk.Frame(self.root, bg='#1e1e1e')
        suggestion_frame.pack(fill='x', padx=30, pady=20)

        tk.Label(suggestion_frame,
                text="📋 使用说明:",
                font=('Microsoft YaHei', 12, 'bold'),
                bg='#1e1e1e',
                fg='#ffaa00').pack(anchor='w')

        suggestions = [
            "1. 确保已安装Python 3.7或更高版本",
            "2. 安装时勾选 'Add Python to PATH'",
            "3. 双击 run.bat 启动程序",
            "4. 或命令行运行: python poker_gto.py",
        ]

        for suggestion in suggestions:
            tk.Label(suggestion_frame,
                    text=suggestion,
                    font=('Microsoft YaHei', 10),
                    bg='#1e1e1e',
                    fg='#cccccc').pack(anchor='w', pady=2)

        # 按钮
        btn_frame = tk.Frame(self.root, bg='#1e1e1e')
        btn_frame.pack(pady=20)

        if all(ok for _, ok in results):
            launch_btn = tk.Button(btn_frame,
                                  text="🚀 启动程序",
                                  command=self.launch_program,
                                  font=('Microsoft YaHei', 12, 'bold'),
                                  bg='#00ff88',
                                  fg='#1e1e1e',
                                  activebackground='#88ff88',
                                  relief='flat',
                                  padx=30,
                                  pady=10,
                                  cursor='hand2')
            launch_btn.pack(side='left', padx=10)

        exit_btn = tk.Button(btn_frame,
                            text="退出",
                            command=self.root.quit,
                            font=('Microsoft YaHei', 11),
                            bg='#444444',
                            fg='white',
                            activebackground='#666666',
                            relief='flat',
                            padx=30,
                            pady=10,
                            cursor='hand2')
        exit_btn.pack(side='left', padx=10)

    def check_python(self):
        """检查Python是否可用"""
        try:
            result = subprocess.run([sys.executable, "--version"],
                                  capture_output=True,
                                  text=True,
                                  timeout=5)
            return result.returncode == 0
        except:
            return False

    def check_tkinter(self):
        """检查tkinter是否可用"""
        try:
            import tkinter
            return True
        except:
            return False

    def check_files(self):
        """检查程序文件是否存在"""
        required_files = ['poker_gto.py', 'gto_advisor.py', 'main.py']
        for file in required_files:
            if os.path.exists(file):
                return True
        return False

    def launch_program(self):
        """启动主程序"""
        try:
            if os.path.exists('poker_gto.py'):
                subprocess.Popen([sys.executable, 'poker_gto.py'])
            elif os.path.exists('gto_advisor.py'):
                subprocess.Popen([sys.executable, 'gto_advisor.py'])
            else:
                messagebox.showerror("错误", "找不到主程序文件!")
                return

            self.root.quit()
        except Exception as e:
            messagebox.showerror("错误", f"启动失败: {e}")

    def run(self):
        """运行向导"""
        self.root.mainloop()


def main():
    """主函数"""
    wizard = SetupWizard()
    wizard.run()


if __name__ == "__main__":
    main()
