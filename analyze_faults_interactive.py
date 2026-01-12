#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
交互式故障分析工具
支持通过命令行参数或对话方式指定分析范围
用法:
  python analyze_faults_interactive.py              # 交互模式
  python analyze_faults_interactive.py --months 1-3  # 命令行模式
  python analyze_faults_interactive.py --months "1月,2月,3月"
  python analyze_faults_interactive.py --months "1月,2月,3月" --output report.html
"""

import pandas as pd
import json
import sys
import argparse
from pathlib import Path
from datetime import datetime
from multimodal_analysis import plot_pie, plot_bar, plot_line


class InteractiveFaultAnalyzer:
    """交互式故障分析器"""

    def __init__(self, excel_path: str = "故障清单.xlsx"):
        self.excel_path = excel_path
        self.df = None
        self.selected_months = []
        self.filtered_df = None
        self.load_data()

    def load_data(self):
        """加载数据"""
        try:
            self.df = pd.read_excel(self.excel_path)
            self.df['业务影响时长/min'] = pd.to_numeric(
                self.df['业务影响时长/min'], errors='coerce'
            ).fillna(0)
            self.df['是否监控发现'] = (
                self.df['是否主动监控发现']
                .apply(lambda x: 1 if str(x).strip() in ['是', 'yes'] else 0)
            )
            print(f"✓ 成功加载数据: {len(self.df)} 条记录")
            self._show_available_months()
        except FileNotFoundError:
            print(f"❌ 错误: 找不到文件 {self.excel_path}")
            sys.exit(1)

    def _show_available_months(self):
        """显示可用的月份"""
        months = sorted(self.df['月份'].unique(), 
                       key=lambda x: int(x.split('月')[0]))
        print(f"\n📅 可用月份: {', '.join(months)}")

    def interactive_mode(self):
        """交互模式"""
        print("\n" + "="*60)
        print("故障分析工具 - 交互模式")
        print("="*60)
        
        while True:
            print("\n请选择操作:")
            print("  1. 分析指定月份范围")
            print("  2. 分析特定月份")
            print("  3. 分析所有月份")
            print("  4. 按部门查看")
            print("  5. 退出")
            
            choice = input("\n请输入选择 (1-5): ").strip()
            
            if choice == '1':
                self._analyze_month_range()
            elif choice == '2':
                self._analyze_specific_months()
            elif choice == '3':
                self._analyze_all_months()
            elif choice == '4':
                self._analyze_by_department()
            elif choice == '5':
                print("👋 再见!")
                break
            else:
                print("❌ 无效选择，请重试")

    def _analyze_month_range(self):
        """分析月份范围 (如 1-3)"""
        range_input = input("\n请输入月份范围 (例如: 1-3 或 1-12): ").strip()
        
        try:
            parts = range_input.split('-')
            if len(parts) != 2:
                print("❌ 格式错误，请使用 'X-Y' 的格式")
                return
            
            start_month = int(parts[0])
            end_month = int(parts[1])
            
            if start_month < 1 or end_month > 12 or start_month > end_month:
                print("❌ 月份范围错误，请输入 1-12 之间的有效月份")
                return
            
            months = [f"{i}月" for i in range(start_month, end_month + 1)]
            self._run_analysis(months)
        except ValueError:
            print("❌ 输入错误，请输入数字")

    def _analyze_specific_months(self):
        """分析特定月份"""
        months_input = input("\n请输入月份 (例如: 1月,2月,3月): ").strip()
        months = [m.strip() for m in months_input.split(',')]
        self._run_analysis(months)

    def _analyze_all_months(self):
        """分析所有月份"""
        months = sorted(self.df['月份'].unique(), 
                       key=lambda x: int(x.split('月')[0]))
        self._run_analysis(list(months))

    def _analyze_by_department(self):
        """按部门分析"""
        depts = sorted(self.df['责任归属部门'].unique())
        print("\n可用部门:")
        for i, dept in enumerate(depts, 1):
            count = len(self.df[self.df['责任归属部门'] == dept])
            print(f"  {i}. {dept} ({count} 件)")
        
        dept_input = input("\n请输入部门编号或名称: ").strip()
        
        # 尝试按编号查找
        try:
            dept_idx = int(dept_input) - 1
            if 0 <= dept_idx < len(depts):
                selected_dept = depts[dept_idx]
            else:
                print("❌ 编号无效")
                return
        except ValueError:
            # 按名称查找
            selected_dept = dept_input
        
        if selected_dept not in depts:
            print(f"❌ 部门 '{selected_dept}' 不存在")
            return
        
        self._analyze_department(selected_dept)

    def _run_analysis(self, months: list):
        """执行分析"""
        # 验证月份
        available_months = self.df['月份'].unique()
        invalid_months = [m for m in months if m not in available_months]
        
        if invalid_months:
            print(f"❌ 以下月份无数据: {', '.join(invalid_months)}")
            return
        
        self.selected_months = months
        self.filtered_df = self.df[self.df['月份'].isin(months)]
        
        print(f"\n✓ 已选择: {', '.join(months)}")
        print(f"✓ 数据范围: {len(self.filtered_df)} 条记录\n")
        
        self._print_analysis()

    def _analyze_department(self, dept: str):
        """分析特定部门"""
        dept_data = self.df[self.df['责任归属部门'] == dept]
        
        print(f"\n【部门: {dept}】")
        print("-" * 80)
        
        # 按月份统计
        for month in sorted(dept_data['月份'].unique(), 
                          key=lambda x: int(x.split('月')[0])):
            month_data = dept_data[dept_data['月份'] == month]
            fault_count = len(month_data)
            total_time = month_data['业务影响时长/min'].sum()
            monitor_count = month_data['是否监控发现'].sum()
            monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
            avg_time = month_data['业务影响时长/min'].mean()
            
            print(f"\n  {month}:")
            print(f"    • 故障数: {fault_count} 件")
            print(f"    • 影响时长: {total_time:.0f} min ({total_time/60:.1f}h)")
            print(f"    • 平均时长: {avg_time:.0f} min")
            print(f"    • 监控发现: {monitor_count}/{fault_count} ({monitor_ratio*100:.1f}%)")

    def _print_analysis(self):
        """打印分析结果"""
        print("【全体概览】")
        
        total_faults = len(self.filtered_df)
        total_time = self.filtered_df['业务影响时长/min'].sum()
        avg_time = self.filtered_df['业务影响时长/min'].mean()
        monitor_count = self.filtered_df['是否监控发现'].sum()
        monitor_ratio = monitor_count / total_faults if total_faults > 0 else 0
        dept_count = self.filtered_df['责任归属部门'].nunique()
        
        print(f"  总故障数: {total_faults} 件")
        print(f"  总影响时长: {total_time:.0f} min ({total_time/60:.1f}h)")
        print(f"  平均故障时长: {avg_time:.0f} min")
        print(f"  监控发现总数: {monitor_count} 件 ({monitor_ratio*100:.1f}%)")
        print(f"  涉及部门数: {dept_count}\n")
        
        print("【按月份统计】")
        print("-" * 80)
        
        month_order = ['1月', '2月', '3月', '4月', '5月', '6月', 
                       '7月', '8月', '9月', '10月', '11月', '12月']
        
        for month in month_order:
            month_data = self.filtered_df[self.filtered_df['月份'] == month]
            if len(month_data) == 0:
                continue
            
            fault_count = len(month_data)
            total_time = month_data['业务影响时长/min'].sum()
            monitor_count = month_data['是否监控发现'].sum()
            monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
            
            print(f"\n  {month}:")
            print(f"    • 故障数: {fault_count:2d} 件 | 影响: {total_time:6.0f} min ({total_time/60:5.1f}h) | 监控发现: {monitor_count}/{fault_count} ({monitor_ratio*100:5.1f}%)")
        
        print("\n【按故障等级统计】")
        print("-" * 80)
        
        level_stats = []
        for level in self.filtered_df['故障等级'].unique():
            level_data = self.filtered_df[self.filtered_df['故障等级'] == level]
            fault_count = len(level_data)
            total_time = level_data['业务影响时长/min'].sum()
            monitor_count = level_data['是否监控发现'].sum()
            monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
            
            level_stats.append({
                '等级': level,
                '故障数': fault_count,
                '影响时长': total_time,
                '监控发现': monitor_count,
                '监控比例': monitor_ratio,
            })
        
        # 按故障数降序
        level_stats.sort(key=lambda x: x['故障数'], reverse=True)
        
        for stat in level_stats:
            print(f"\n  {stat['等级']}:")
            print(f"    • 故障数: {stat['故障数']:2d} 件")
            print(f"    • 影响时长: {stat['影响时长']:.0f} min ({stat['影响时长']/60:.1f}h)")
            print(f"    • 监控发现: {stat['监控发现']}/{stat['故障数']} ({stat['监控比例']*100:.1f}%)")
        
        print("\n【按部门统计】")
        print("-" * 80)
        
        dept_stats = []
        for dept in self.filtered_df['责任归属部门'].unique():
            dept_data = self.filtered_df[self.filtered_df['责任归属部门'] == dept]
            fault_count = len(dept_data)
            total_time = dept_data['业务影响时长/min'].sum()
            monitor_count = dept_data['是否监控发现'].sum()
            monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
            
            dept_stats.append({
                '部门': dept,
                '故障数': fault_count,
                '影响时长': total_time,
                '监控发现': monitor_count,
                '监控比例': monitor_ratio,
            })
        
        # 按故障数降序
        dept_stats.sort(key=lambda x: x['故障数'], reverse=True)
        
        for stat in dept_stats:
            print(f"\n  {stat['部门']}:")
            print(f"    • 故障数: {stat['故障数']:2d} 件")
            print(f"    • 影响时长: {stat['影响时长']:.0f} min ({stat['影响时长']/60:.1f}h)")
            print(f"    • 监控发现: {stat['监控发现']}/{stat['故障数']} ({stat['监控比例']*100:.1f}%)")
        
        # 提示后续操作（除非已指定 --output 参数）
        if not hasattr(self, '_auto_export_format'):
            output_choice = input("\n是否生成报告? (y/n): ").strip().lower()
            if output_choice in ['y', 'yes', '是']:
                format_choice = input("选择格式 (1=JSON, 2=HTML, 3=CSV): ").strip()
                if format_choice == '1':
                    self.export_json()
                elif format_choice == '2':
                    self.export_html()
                elif format_choice == '3':
                    self.export_csv()
        else:
            # 自动导出（来自命令行 --output 参数）
            if self._auto_export_format == 'json':
                self.export_json()
            elif self._auto_export_format == 'html':
                self.export_html()
            elif self._auto_export_format == 'csv':
                self.export_csv()

    def export_json(self):
        """导出 JSON 报告"""
        dept_stats = []
        for dept in self.filtered_df['责任归属部门'].unique():
            dept_data = self.filtered_df[self.filtered_df['责任归属部门'] == dept]
            fault_count = int(len(dept_data))
            total_time = int(dept_data['业务影响时长/min'].sum())
            monitor_count = int(dept_data['是否监控发现'].sum())
            monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
            
            dept_stats.append({
                '部门': str(dept),
                '故障数': fault_count,
                '影响时长/min': total_time,
                '平均时长/min': float(total_time / fault_count if fault_count > 0 else 0),
                '监控发现': monitor_count,
                '监控比例': f"{monitor_ratio*100:.1f}%",
            })
        
        total_faults = int(len(self.filtered_df))
        total_time = int(self.filtered_df['业务影响时长/min'].sum())
        avg_time = float(self.filtered_df['业务影响时长/min'].mean())
        monitor_ratio = float(self.filtered_df['是否监控发现'].mean())
        
        report = {
            '生成时间': datetime.now().isoformat(),
            '分析范围': [str(m) for m in self.selected_months],
            '概览': {
                '总故障数': total_faults,
                '总影响时长(小时)': round(total_time / 60, 2),
                '平均故障时长(分钟)': round(avg_time, 2),
                '监控发现比例': f"{monitor_ratio * 100:.1f}%",
            },
            '部门统计': dept_stats,
        }
        
        filename = f"reports/故障分析_{'-'.join(self.selected_months)}.json"
        Path("reports").mkdir(exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"✓ JSON 报告已保存: {filename}")

    def export_html(self):
        """导出 HTML 报告"""
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>故障分析报告</title>
    <style>
        body {{ font-family: 'Microsoft YaHei', Arial; background: #f5f7fa; padding: 20px; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; border-left: 4px solid #e74c3c; padding-left: 15px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th {{ background: #34495e; color: white; padding: 10px; text-align: left; }}
        td {{ padding: 10px; border-bottom: 1px solid #ecf0f1; }}
        tr:hover {{ background: #f8f9fa; }}
        .summary {{ background: #f8f9fa; padding: 15px; border-radius: 4px; margin: 20px 0; }}
        .high {{ color: #c0392b; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🔧 故障分析报告</h1>
        <p><strong>分析范围:</strong> {', '.join(self.selected_months)}</p>
        <p><strong>生成时间:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        
        <h2>📊 概览</h2>
        <div class="summary">
            <p><strong>总故障数:</strong> <span class="high">{len(self.filtered_df)}</span> 件</p>
            <p><strong>总影响时长:</strong> {self.filtered_df['业务影响时长/min'].sum():.0f} 分钟 ({self.filtered_df['业务影响时长/min'].sum()/60:.1f} 小时)</p>
            <p><strong>监控发现比例:</strong> {self.filtered_df['是否监控发现'].mean()*100:.1f}%</p>
        </div>
        
        <h2>部门统计</h2>
        <table>
            <tr>
                <th>部门</th>
                <th>故障数</th>
                <th>影响时长(小时)</th>
                <th>监控发现</th>
                <th>监控比例</th>
            </tr>
"""
        
        for dept in self.filtered_df['责任归属部门'].unique():
            dept_data = self.filtered_df[self.filtered_df['责任归属部门'] == dept]
            fault_count = len(dept_data)
            total_time = dept_data['业务影响时长/min'].sum()
            monitor_count = dept_data['是否监控发现'].sum()
            monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
            
            html += f"""            <tr>
                <td><strong>{dept}</strong></td>
                <td>{fault_count}</td>
                <td>{total_time/60:.1f}</td>
                <td>{monitor_count}/{fault_count}</td>
                <td>{monitor_ratio*100:.1f}%</td>
            </tr>
"""
        
        html += """        </table>
    </div>
</body>
</html>
"""
        
        filename = f"reports/故障分析_{'-'.join(self.selected_months)}.html"
        Path("reports").mkdir(exist_ok=True)
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html)
        
        print(f"✓ HTML 报告已保存: {filename}")

    def export_csv(self):
        """导出 CSV 报告"""
        filename = f"reports/故障分析_{'-'.join(self.selected_months)}.csv"
        Path("reports").mkdir(exist_ok=True)
        self.filtered_df.to_csv(filename, index=False, encoding='utf-8')
        print(f"✓ CSV 报告已保存: {filename}")


def main():
    parser = argparse.ArgumentParser(description='交互式故障分析工具')
    parser.add_argument('--months', help='月份范围 (如: 1-3 或 1月,2月,3月)')
    parser.add_argument('--dept', help='特定部门名称')
    parser.add_argument('--output', help='输出文件格式 (json/html/csv)', default='json')
    
    args = parser.parse_args()
    
    analyzer = InteractiveFaultAnalyzer()
    
    if args.months:
        # 命令行模式：设置自动导出格式
        analyzer._auto_export_format = args.output
        if '-' in args.months:
            # 范围模式
            try:
                parts = args.months.split('-')
                start_month = int(parts[0])
                end_month = int(parts[1])
                months = [f"{i}月" for i in range(start_month, end_month + 1)]
                analyzer._run_analysis(months)
            except (ValueError, IndexError):
                print("❌ 月份格式错误，请使用 'X-Y' 的格式")
                sys.exit(1)
        else:
            # 列表模式
            months = [m.strip() for m in args.months.split(',')]
            analyzer._run_analysis(months)
    elif args.dept:
        # 按部门分析
        analyzer._auto_export_format = args.output
        analyzer._analyze_department(args.dept)
    else:
        # 交互模式
        analyzer.interactive_mode()


if __name__ == "__main__":
    main()
