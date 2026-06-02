#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GTO策略推荐器 - 启动脚本
双击运行此文件即可启动程序
"""

import os
import sys
import subprocess

# 获取当前脚本所在目录
current_dir = os.path.dirname(os.path.abspath(__file__))
os.chdir(current_dir)

# 检查Python是否可用
try:
    # 尝试运行Python
    result = subprocess.run([sys.executable, "--version"],
                          capture_output=True,
                          text=True,
                          timeout=5)
    print(f"Python版本: {result.stdout.strip()}")
except Exception as e:
    print(f"错误: 无法运行Python - {e}")
    input("按回车键退出...")
    sys.exit(1)

# 运行主程序
print("正在启动GTO策略推荐器...")
print("-" * 50)

try:
    # 尝试运行完整版
    if os.path.exists("gto_advisor.py"):
        subprocess.run([sys.executable, "gto_advisor.py"])
    elif os.path.exists("main.py"):
        subprocess.run([sys.executable, "main.py"])
    else:
        print("错误: 找不到主程序文件!")
        input("按回车键退出...")
except KeyboardInterrupt:
    print("\n程序已退出")
except Exception as e:
    print(f"运行错误: {e}")
    input("按回车键退出...")
