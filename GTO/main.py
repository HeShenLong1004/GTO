"""
GTO策略推荐器 - 主程序入口
类似GTO Wizard的德扑GTO策略分析工具
"""

import sys
import os
import tkinter as tk

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def main():
    """主函数"""
    root = tk.Tk()

    # 设置窗口图标（如果有的话）
    try:
        root.iconbitmap('assets/icon.ico')
    except:
        pass

    # 尝试导入并运行完整版GUI，如果失败则运行简化版
    try:
        from core.gui import GTOAdvisorGUI
        app = GTOAdvisorGUI(root)
    except Exception as e:
        print(f"完整版GUI加载失败: {e}")
        print("正在启动简化版...")
        from core.simple_gui import SimpleGTOAdvisor
        app = SimpleGTOAdvisor(root)

    # 居中显示窗口
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")

    # 运行主循环
    root.mainloop()

if __name__ == "__main__":
    main()
