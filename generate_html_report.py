#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成故障分析可视化 HTML 报告
"""

import pandas as pd
import json
from pathlib import Path


def generate_html_report(analysis_json_path: str = "reports/故障分析报告.json"):
    """生成 HTML 格式的可视化报告"""
    
    # 读取 JSON 分析报告
    with open(analysis_json_path, 'r', encoding='utf-8') as f:
        report = json.load(f)
    
    # 读取原始数据以获取详细统计
    df = pd.read_excel("故障清单.xlsx")
    df['业务影响时长/min'] = pd.to_numeric(df['业务影响时长/min'], errors='coerce').fillna(0)
    df['是否监控发现'] = (df['是否主动监控发现'].apply(lambda x: 1 if str(x).strip() in ['是', 'yes'] else 0))
    
    # 生成 HTML
    html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>故障分析报告</title>
    <style>
        * { margin: 0; padding: 0; }
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
            padding: 20px;
            color: #333;
        }
        .container {
            max-width: 1400px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 20px rgba(0,0,0,0.1);
            padding: 40px;
        }
        h1 {
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 30px;
            font-size: 32px;
        }
        h2 {
            color: #34495e;
            margin-top: 30px;
            margin-bottom: 20px;
            padding: 10px 0;
            border-left: 4px solid #e74c3c;
            padding-left: 15px;
            font-size: 24px;
        }
        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .summary-card {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            text-align: center;
        }
        .summary-card.alt1 {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        }
        .summary-card.alt2 {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        }
        .summary-card.alt3 {
            background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
        }
        .summary-card.alt4 {
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
        }
        .summary-card h3 {
            font-size: 14px;
            opacity: 0.9;
            margin-bottom: 10px;
        }
        .summary-card .value {
            font-size: 32px;
            font-weight: bold;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 30px;
            font-size: 14px;
        }
        table thead {
            background: #34495e;
            color: white;
            position: sticky;
            top: 0;
        }
        table th {
            padding: 12px;
            text-align: left;
            font-weight: 600;
        }
        table td {
            padding: 10px 12px;
            border-bottom: 1px solid #ecf0f1;
        }
        table tbody tr:hover {
            background: #f8f9fa;
        }
        table tbody tr:nth-child(even) {
            background: #f8f9fa;
        }
        .highlight-high {
            background: #ffe8e8;
            font-weight: 600;
            color: #c0392b;
        }
        .highlight-med {
            background: #fff3cd;
            font-weight: 600;
            color: #856404;
        }
        .highlight-low {
            background: #d4edda;
            font-weight: 600;
            color: #155724;
        }
        .footer {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ecf0f1;
            text-align: center;
            color: #7f8c8d;
            font-size: 12px;
        }
        .chart-section {
            margin: 30px 0;
            padding: 20px;
            background: #f8f9fa;
            border-radius: 8px;
        }
        .month-section {
            margin-bottom: 30px;
            padding: 20px;
            background: #f8f9fa;
            border-left: 4px solid #3498db;
            border-radius: 4px;
        }
        .month-title {
            font-size: 18px;
            font-weight: 600;
            color: #2c3e50;
            margin-bottom: 15px;
        }
        .month-stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
            margin-bottom: 15px;
        }
        .stat-box {
            background: white;
            padding: 15px;
            border-radius: 4px;
            border-left: 3px solid #3498db;
        }
        .stat-label {
            font-size: 12px;
            color: #7f8c8d;
            margin-bottom: 5px;
        }
        .stat-value {
            font-size: 20px;
            font-weight: bold;
            color: #2c3e50;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🔧 2024 年故障分析报告</h1>
        
        <h2>📊 全年概览</h2>
        <div class="summary-grid">
"""
    
    # 添加摘要卡片
    summary = report['概览']
    cards = [
        ('总故障数', summary['总故障数'], ''),
        ('总影响时长', f"{summary['总影响时长(小时)']} 小时", 'alt1'),
        ('平均时长', f"{summary['平均故障时长(分钟)']} 分钟", 'alt2'),
        ('监控发现比例', summary['监控发现比例'], 'alt3'),
        ('涉及部门', summary['涉及部门数'], 'alt4'),
    ]
    
    for i, (label, value, css_class) in enumerate(cards):
        html += f"""        <div class="summary-card {css_class}">
            <h3>{label}</h3>
            <div class="value">{value}</div>
        </div>\n"""
    
    html += """        </div>
        
        <h2>📈 各部门统计汇总</h2>
        <table>
            <thead>
                <tr>
                    <th>部门</th>
                    <th>故障数量</th>
                    <th>影响总时长 (小时)</th>
                    <th>平均单次时长 (分钟)</th>
                    <th>监控发现数</th>
                    <th>监控发现比例</th>
                </tr>
            </thead>
            <tbody>
"""
    
    # 按部门统计
    dept_stats = []
    for dept in df['责任归属部门'].unique():
        dept_data = df[df['责任归属部门'] == dept]
        fault_count = len(dept_data)
        total_time = dept_data['业务影响时长/min'].sum()
        avg_time = dept_data['业务影响时长/min'].mean()
        monitor_count = dept_data['是否监控发现'].sum()
        monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
        
        dept_stats.append({
            '部门': dept,
            '故障数': fault_count,
            '影响时长(小时)': round(total_time / 60, 1),
            '平均时长(分钟)': round(avg_time, 1),
            '监控发现': monitor_count,
            '监控比例': monitor_ratio,
        })
    
    # 按故障数降序排列
    dept_stats.sort(key=lambda x: x['故障数'], reverse=True)
    
    for stat in dept_stats:
        monitor_pct = f"{stat['监控比例']*100:.1f}%"
        html += f"""                <tr>
                    <td><strong>{stat['部门']}</strong></td>
                    <td><span class="highlight-high">{stat['故障数']}</span></td>
                    <td>{stat['影响时长(小时)']}</td>
                    <td>{stat['平均时长(分钟)']}</td>
                    <td>{stat['监控发现']}</td>
                    <td>{monitor_pct}</td>
                </tr>\n"""
    
    html += """            </tbody>
        </table>
        
        <h2>📅 月度趋势分析</h2>
"""
    
    # 按月份添加详细统计
    month_order = ['1月', '2月', '3月', '4月', '5月', '6月', 
                   '7月', '8月', '9月', '10月', '11月', '12月']
    
    for month in month_order:
        month_data = df[df['月份'] == month]
        if len(month_data) == 0:
            continue
        
        fault_count = len(month_data)
        total_time = month_data['业务影响时长/min'].sum()
        monitor_count = month_data['是否监控发现'].sum()
        monitor_ratio = monitor_count / fault_count if fault_count > 0 else 0
        avg_time = month_data['业务影响时长/min'].mean()
        
        html += f"""        <div class="month-section">
            <div class="month-title">📅 {month}</div>
            <div class="month-stats">
                <div class="stat-box">
                    <div class="stat-label">故障数量</div>
                    <div class="stat-value">{fault_count}</div>
                </div>
                <div class="stat-box">
                    <div class="stat-label">影响总时长</div>
                    <div class="stat-value">{round(total_time/60, 1)}h</div>
                </div>
                <div class="stat-box">
                    <div class="stat-label">平均时长</div>
                    <div class="stat-value">{round(avg_time, 0):.0f}min</div>
                </div>
                <div class="stat-box">
                    <div class="stat-label">监控发现</div>
                    <div class="stat-value">{monitor_count}/{fault_count} ({monitor_ratio*100:.0f}%)</div>
                </div>
            </div>
        </div>\n"""
    
    html += """        <div class="footer">
            <p>报告生成时间: """ + report['生成时间'][:10] + """</p>
            <p>数据来源: 故障清单.xlsx | 分析系统: 多模态数据分析系统</p>
        </div>
    </div>
</body>
</html>
"""
    
    # 保存 HTML
    output_path = "reports/故障分析报告.html"
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ HTML 报告已生成: {output_path}")
    return output_path


if __name__ == "__main__":
    generate_html_report()
