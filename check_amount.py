#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
金额检查脚本（纯Python版本，无需pandas）
功能：读取Excel/CSV文件，检查"金额"列是否为正数，输出检查报告
作者：Claude
日期：2026-03-17
"""

import csv
import sys
from pathlib import Path
from datetime import datetime


def read_csv_file(file_path):
    """
    读取CSV文件
    """
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-8-sig']
    
    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding, newline='') as f:
                # 尝试读取前几行检测分隔符
                sample = f.read(4096)
                f.seek(0)
                
                # 检测分隔符
                sniffer = csv.Sniffer()
                try:
                    dialect = sniffer.sniff(sample)
                    delimiter = dialect.delimiter
                except:
                    delimiter = ','  # 默认逗号
                
                reader = csv.DictReader(f, delimiter=delimiter)
                rows = list(reader)
                return rows, reader.fieldnames
        except UnicodeDecodeError:
            continue
    
    raise ValueError("无法识别CSV文件编码")


def detect_amount_column(headers):
    """
    自动检测金额列
    """
    possible_names = ['金额', 'amount', 'Amount', 'AMOUNT', '价钱', '价格', 'price', 'Price']
    
    # 精确匹配
    for col in headers:
        if col in possible_names:
            return col
    
    # 模糊匹配
    for col in headers:
        col_str = str(col).lower()
        if any(keyword in col_str for keyword in ['金额', 'amount', '价格', 'price', 'money']):
            return col
    
    return None


def check_amount(rows, amount_col):
    """
    检查金额列是否为正数
    """
    errors = []
    
    for idx, row in enumerate(rows):
        row_num = idx + 2  # 行号从2开始（1是表头）
        amount_value = row.get(amount_col, '').strip()
        
        # 检查是否为空
        if not amount_value:
            errors.append({
                'row': row_num,
                'amount': '空值',
                'reason': '金额为空'
            })
            continue
        
        # 尝试转换为数值
        try:
            amount = float(amount_value)
        except (ValueError, TypeError):
            errors.append({
                'row': row_num,
                'amount': amount_value,
                'reason': '金额格式错误（非数字）'
            })
            continue
        
        # 检查是否为正数
        if amount <= 0:
            errors.append({
                'row': row_num,
                'amount': amount,
                'reason': f'金额不是正数（值为: {amount}）'
            })
    
    return errors


def generate_report(file_path, total_rows, amount_col, errors):
    """
    生成检查报告
    """
    error_count = len(errors)
    
    report_lines = []
    report_lines.append("=" * 60)
    report_lines.append("金额检查报告")
    report_lines.append("=" * 60)
    report_lines.append(f"检查时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"检查文件: {file_path}")
    report_lines.append(f"金额列名: {amount_col}")
    report_lines.append("-" * 60)
    report_lines.append(f"总行数: {total_rows}")
    report_lines.append(f"错误行数: {error_count}")
    if total_rows > 0:
        report_lines.append(f"正确率: {((total_rows - error_count) / total_rows * 100):.2f}%")
    report_lines.append("=" * 60)
    
    if errors:
        report_lines.append("\n错误详情:")
        report_lines.append("-" * 60)
        for i, error in enumerate(errors, 1):
            report_lines.append(f"{i}. 第 {error['row']} 行")
            report_lines.append(f"   金额值: {error['amount']}")
            report_lines.append(f"   错误原因: {error['reason']}")
            report_lines.append("")
    else:
        report_lines.append("\n✅ 恭喜！所有金额都是正数，未发现问题。")
    
    report_lines.append("=" * 60)
    
    return "\n".join(report_lines)


def save_error_rows(rows, errors, headers, output_path):
    """
    将错误行保存到新的CSV文件
    """
    if not errors:
        return None
    
    error_row_indices = [e['row'] - 2 for e in errors]  # 转换回索引
    
    new_headers = headers + ['错误原因', '原始行号']
    
    with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=new_headers)
        writer.writeheader()
        
        for i, idx in enumerate(error_row_indices):
            row_data = dict(rows[idx])
            row_data['错误原因'] = errors[i]['reason']
            row_data['原始行号'] = errors[i]['row']
            writer.writerow(row_data)
    
    return output_path


def main():
    """
    主函数
    """
    # 检查命令行参数
    if len(sys.argv) < 2:
        print("用法: python check_amount.py <文件路径> [金额列名]")
        print("示例: python check_amount.py data.csv")
        print("示例: python check_amount.py data.csv 金额")
        sys.exit(1)
    
    file_path = sys.argv[1]
    specified_col = sys.argv[2] if len(sys.argv) > 2 else None
    
    try:
        file_path_obj = Path(file_path)
        
        if not file_path_obj.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        # 检查文件格式
        suffix = file_path_obj.suffix.lower()
        if suffix != '.csv':
            print(f"⚠️  注意: 当前版本仅支持CSV文件，检测到: {suffix}")
            print("正在尝试按CSV格式读取...")
        
        # 1. 读取文件
        print(f"正在读取文件: {file_path} ...")
        rows, headers = read_csv_file(file_path)
        print(f"✅ 成功读取 {len(rows)} 行数据")
        print(f"📋 检测到列: {', '.join(headers)}")
        
        # 2. 检测金额列
        if specified_col:
            if specified_col not in headers:
                print(f"❌ 错误: 指定的列 '{specified_col}' 不存在")
                print(f"可用的列: {headers}")
                sys.exit(1)
            amount_col = specified_col
        else:
            amount_col = detect_amount_column(headers)
            if not amount_col:
                print("❌ 错误: 无法自动检测到金额列")
                print(f"可用的列: {headers}")
                print("提示: 可以手动指定列名，如: python check_amount.py data.csv 金额")
                sys.exit(1)
        
        print(f"✅ 检测到金额列: '{amount_col}'")
        
        # 3. 检查金额
        print("正在检查金额数据...")
        errors = check_amount(rows, amount_col)
        
        # 4. 生成报告
        report = generate_report(file_path, len(rows), amount_col, errors)
        print("\n" + report)
        
        # 5. 保存报告到文件
        report_path = file_path_obj.stem + "_检查报告.txt"
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\n📄 报告已保存到: {report_path}")
        
        # 6. 如果有错误，保存错误行到CSV
        if errors:
            error_file = file_path_obj.stem + "_错误行.csv"
            save_error_rows(rows, errors, headers, error_file)
            print(f"📄 错误行已保存到: {error_file}")
        
        # 返回码：有错误返回1，无错误返回0
        sys.exit(1 if errors else 0)
        
    except FileNotFoundError as e:
        print(f"❌ 错误: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"❌ 错误: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
