#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
故障清单数据分析脚本
从故障清单.xlsx 中统计分析：
- 每月各部门的故障数量
- 每月各部门的影响总时长
- 每月各部门的监控发现比例
"""

import pandas as pd
import json
from pathlib import Path
from multimodal_analysis import MCPAgent, plot_pie, plot_bar, plot_line
import base64
from datetime import datetime


class FaultAnalyzer:
    """故障清单分析器"""

    def __init__(self, excel_path: str):
        self.df = pd.read_excel(excel_path)
        self.agent = MCPAgent(llm_client=None)  # 使用启发式分析
        self.report = {}

    def preprocess_data(self):
        """数据预处理"""
        # 将业务影响时长转为数值，处理缺失值
        self.df['业务影响时长/min'] = pd.to_numeric(
            self.df['业务影响时长/min'], errors='coerce'
        ).fillna(0)

        # 规范化部门名称
        self.df['责任归属部门'] = self.df['责任归属部门'].fillna('未知')
        
        # 处理是否主动监控发现（转为 0/1）
        self.df['是否监控发现'] = (
            self.df['是否主动监控发现']
            .apply(lambda x: 1 if str(x).strip() in ['是', 'yes'] else 0)
        )
        
        print(f"✓ 数据预处理完成：{len(self.df)} 条记录")

    def analyze_by_month_department(self):
        """按月份和部门统计"""
        result = []
        
        for month in self.df['月份'].unique():
            month_data = self.df[self.df['月份'] == month]
            
            for dept in month_data['责任归属部门'].unique():
                dept_data = month_data[month_data['责任归属部门'] == dept]
                
                fault_count = len(dept_data)
                total_impact_time = dept_data['业务影响时长/min'].sum()
                monitor_count = dept_data['是否监控发现'].sum()
                monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
                
                result.append({
                    '月份': month,
                    '部门': dept,
                    '故障数量': fault_count,
                    '影响总时长/min': total_impact_time,
                    '监控发现数': monitor_count,
                    '监控发现比例': f"{monitor_ratio*100:.1f}%"
                })
        
        self.analysis_df = pd.DataFrame(result)
        print(f"\n✓ 统计分析完成：{len(self.analysis_df)} 条统计结果")
        return self.analysis_df

    def generate_summary(self):
        """生成摘要统计"""
        summary = {
            '总故障数': len(self.df),
            '总影响时长(小时)': round(self.df['业务影响时长/min'].sum() / 60, 2),
            '平均故障时长(分钟)': round(self.df['业务影响时长/min'].mean(), 2),
            '监控发现总数': int(self.df['是否监控发现'].sum()),
            '监控发现比例': f"{self.df['是否监控发现'].mean() * 100:.1f}%",
            '涉及部门数': self.df['责任归属部门'].nunique(),
            '涉及月份数': self.df['月份'].nunique(),
        }
        
        self.summary = summary
        print("\n【全体概览】")
        for k, v in summary.items():
            print(f"  {k}: {v}")
        
        return summary

    def generate_charts(self, output_dir: str = "reports"):
        """生成可视化图表"""
        Path(output_dir).mkdir(exist_ok=True)
        charts = {}
        
        # 1. 各月份故障数量趋势
        monthly_faults = self.df.groupby('月份').size()
        if len(monthly_faults) > 0:
            chart_data = plot_line(
                list(monthly_faults.index),
                list(monthly_faults.values),
                title='各月份故障数量趋势'
            )
            charts['monthly_trend'] = chart_data
            print(f"  ✓ 月份趋势图生成")
        
        # 2. 各部门故障分布
        dept_faults = self.df['责任归属部门'].value_counts().to_dict()
        chart_data = plot_pie(dept_faults, title='各部门故障数量分布')
        charts['dept_distribution'] = chart_data
        print(f"  ✓ 部门分布饼图生成")
        
        # 3. 各部门影响时长
        dept_impact = self.df.groupby('责任归属部门')['业务影响时长/min'].sum().to_dict()
        chart_data = plot_bar(dept_impact, title='各部门影响总时长(分钟)')
        charts['dept_impact'] = chart_data
        print(f"  ✓ 部门影响时长柱状图生成")
        
        # 4. 各部门监控发现比例
        dept_monitor_ratio = {}
        for dept in self.df['责任归属部门'].unique():
            dept_data = self.df[self.df['责任归属部门'] == dept]
            ratio = dept_data['是否监控发现'].sum() / len(dept_data) if len(dept_data) > 0 else 0
            dept_monitor_ratio[dept] = int(ratio * 100)  # 转为百分数
        
        chart_data = plot_bar(dept_monitor_ratio, title='各部门监控发现比例(%)')
        charts['dept_monitor_ratio'] = chart_data
        print(f"  ✓ 部门监控发现比例柱状图生成")
        
        # 5. 故障等级分布
        level_dist = self.df['故障等级'].value_counts().to_dict()
        chart_data = plot_pie(level_dist, title='故障等级分布')
        charts['level_distribution'] = chart_data
        print(f"  ✓ 故障等级分布饼图生成")
        
        self.charts = charts
        return charts

    def export_report(self, output_file: str = "reports/故障分析报告.json"):
        """导出完整报告"""
        Path("reports").mkdir(exist_ok=True)
        
        # 将 DataFrame 转为可序列化格式
        analysis_data = self.analysis_df.to_dict('records')
        
        report = {
            "生成时间": datetime.now().isoformat(),
            "数据来源": "故障清单.xlsx",
            "概览": self.summary,
            "详细统计": analysis_data,
            "图表数据": {k: f"[Base64图片: {len(v)} bytes]" for k, v in self.charts.items()}
        }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ 报告已导出到: {output_file}")
        return report

    def print_detailed_analysis(self):
        """打印详细分析表"""
        print("\n【按月份-部门详细统计】")
        print("=" * 100)
        
        # 按月份排序
        month_order = ['1月', '2月', '3月', '4月', '5月', '6月', 
                       '7月', '8月', '9月', '10月', '11月', '12月']
        
        for month in month_order:
            month_data = self.analysis_df[self.analysis_df['月份'] == month]
            if len(month_data) == 0:
                continue
            
            print(f"\n📅 {month}:")
            print("-" * 100)
            
            # 月度总统计
            month_total_faults = month_data['故障数量'].sum()
            month_total_time = month_data['影响总时长/min'].sum()
            month_total_monitor = month_data['监控发现数'].sum()
            month_monitor_ratio = month_total_monitor / month_total_faults if month_total_faults > 0 else 0
            
            print(f"  月度汇总: 故障 {month_total_faults} 件 | 影响 {month_total_time:.0f} min ({month_total_time/60:.1f}h) | 监控发现 {month_total_monitor} 件 ({month_monitor_ratio*100:.1f}%)")
            print()
            
            # 部门详情
            for _, row in month_data.iterrows():
                dept = row['部门']
                faults = row['故障数量']
                time_impact = row['影响总时长/min']
                monitor_ratio = row['监控发现比例']
                
                print(f"    【{dept}】: {faults:2d} 件故障 | {time_impact:6.0f} min {f'({time_impact/60:.1f}h)' if time_impact >= 60 else ''} | 监控发现 {monitor_ratio}")
        
        print("\n" + "=" * 100)

    def run(self):
        """执行完整分析流程"""
        print("\n" + "="*60)
        print("故障清单数据分析系统")
        print("="*60)
        
        self.preprocess_data()
        self.analyze_by_month_department()
        self.generate_summary()
        
        print("\n【生成可视化图表】")
        self.generate_charts()
        
        self.print_detailed_analysis()
        self.export_report()
        
        print("\n✅ 分析完成！")


if __name__ == "__main__":
    analyzer = FaultAnalyzer("故障清单.xlsx")
    analyzer.run()
