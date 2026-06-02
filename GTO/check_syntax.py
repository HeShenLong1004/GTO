#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
语法检查脚本 - 检查所有Python文件的语法
"""

import py_compile
import os
import sys

def check_syntax(filename):
    """检查单个文件的语法"""
    print(f"检查 {filename}...", end=" ")
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            code = f.read()
        py_compile.compile(code, filename, 'exec')
        print("✓ 语法正确")
        return True
    except SyntaxError as e:
        print(f"✗ 语法错误")
        print(f"  行号: {e.lineno}")
        print(f"  错误: {e.msg}")
        if e.text:
            print(f"  代码: {e.text.strip()}")
        return False
    except Exception as e:
        print(f"✗ 错误: {e}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("  GTO策略推荐器 - 语法检查")
    print("=" * 60)
    print()

    # 要检查的文件
    files_to_check = [
        'poker_gto.py',
        'poker_gto_fixed.py',
        'gto_advisor.py',
        'main.py',
        'start.py',
        'test.py',
        'setup.py',
        'check_syntax.py',
    ]

    results = []
    for file in files_to_check:
        if os.path.exists(file):
            ok = check_syntax(file)
            results.append((file, ok))
        else:
            print(f"检查 {file}... ✗ 文件不存在")
            results.append((file, False))
        print()

    # 总结
    print("=" * 60)
    print("  检查结果汇总")
    print("=" * 60)
    print()

    all_ok = True
    for file, ok in results:
        status = "✓ 通过" if ok else "✗ 失败"
        print(f"  {file:30s} {status}")
        if not ok:
            all_ok = False

    print()
    print("=" * 60)
    if all_ok:
        print("  ✓ 所有文件语法正确！")
        print("  可以运行程序了。")
    else:
        print("  ✗ 部分文件有语法错误")
        print("  请修复错误后重试。")
    print("=" * 60)
    print()

    return all_ok


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
