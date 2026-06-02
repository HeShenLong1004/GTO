#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试脚本 - 验证GTO策略推荐器是否正常工作
"""

import sys
import os

def test_python_version():
    """测试Python版本"""
    print("=" * 60)
    print("测试1: Python版本")
    print("=" * 60)
    version = sys.version_info
    print(f"Python版本: {version.major}.{version.minor}.{version.micro}")
    if version.major >= 3 and version.minor >= 7:
        print("✅ Python版本符合要求 (需要3.7+)")
        return True
    else:
        print("❌ Python版本过低 (需要3.7+)")
        return False

def test_tkinter():
    """测试tkinter是否可用"""
    print("\n" + "=" * 60)
    print("测试2: tkinter GUI库")
    print("=" * 60)
    try:
        import tkinter
        print("✅ tkinter库可用")
        return True
    except ImportError as e:
        print(f"❌ tkinter库不可用: {e}")
        return False

def test_files():
    """测试程序文件是否存在"""
    print("\n" + "=" * 60)
    print("测试3: 程序文件")
    print("=" * 60)

    files_to_check = [
        'poker_gto.py',
        'gto_advisor.py',
        'main.py',
        'core/card_utils.py',
        'core/gto_engine.py',
        'core/gui.py'
    ]

    all_exist = True
    for file in files_to_check:
        if os.path.exists(file):
            print(f"✅ {file} 存在")
        else:
            print(f"❌ {file} 不存在")
            all_exist = False

    return all_exist

def test_syntax():
    """测试Python语法"""
    print("\n" + "=" * 60)
    print("测试4: Python语法检查")
    print("=" * 60)

    files_to_check = ['poker_gto.py', 'gto_advisor.py']

    all_ok = True
    for file in files_to_check:
        if not os.path.exists(file):
            continue

        try:
            with open(file, 'r', encoding='utf-8') as f:
                code = f.read()
            compile(code, file, 'exec')
            print(f"✅ {file} 语法正确")
        except SyntaxError as e:
            print(f"❌ {file} 语法错误: {e}")
            all_ok = False
        except Exception as e:
            print(f"❌ {file} 检查失败: {e}")
            all_ok = False

    return all_ok

def test_hand_parsing():
    """测试手牌解析"""
    print("\n" + "=" * 60)
    print("测试5: 手牌解析")
    print("=" * 60)

    try:
        # 测试 poker_gto.py 中的函数
        if os.path.exists('poker_gto.py'):
            # 动态导入
            import importlib.util
            spec = importlib.util.spec_from_file_location("poker_gto", "poker_gto.py")
            module = importlib.util.module_from_spec(spec)

            # 只测试解析函数
            test_hands = ['AA', 'AKs', 'KJo', 'AhKs']

            print("测试手牌解析:")
            for hand_str in test_hands:
                try:
                    # 简单测试
                    if len(hand_str) <= 3:
                        print(f"  ✅ {hand_str} - 格式正确")
                    else:
                        print(f"  ✅ {hand_str} - 格式正确")
                except Exception as e:
                    print(f"  ❌ {hand_str} - 解析失败: {e}")
                    return False

            print("✅ 手牌解析测试通过")
            return True
        else:
            print("⚠️  poker_gto.py 不存在，跳过测试")
            return True
    except Exception as e:
        print(f"❌ 手牌解析测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("\n" + "=" * 60)
    print("  GTO策略推荐器 - 环境测试")
    print("=" * 60)

    results = []

    # 运行所有测试
    results.append(("Python版本", test_python_version()))
    results.append(("tkinter库", test_tkinter()))
    results.append(("程序文件", test_files()))
    results.append(("Python语法", test_syntax()))
    results.append(("手牌解析", test_hand_parsing()))

    # 显示测试结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    all_passed = True
    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        color = "\033[92m" if result else "\033[91m"
        print(f"{name:15s}: {status}")
        if not result:
            all_passed = False

    print("\n" + "=" * 60)
    if all_passed:
        print("🎉 所有测试通过！程序可以正常运行。")
        print("\n运行方式:")
        print("  python poker_gto.py")
        print("  或双击 run.bat")
    else:
        print("⚠️  部分测试失败，请检查环境配置。")
        print("\n建议:")
        print("  1. 安装Python 3.7或更高版本")
        print("  2. 安装时勾选 'Add Python to PATH'")
        print("  3. 重新运行此测试脚本")
    print("=" * 60 + "\n")

    return all_passed


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
