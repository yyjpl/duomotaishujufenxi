# -*- coding: utf-8 -*-
# PowerShell UTF-8 编码配置脚本

# 设置输出编码为 UTF-8
$PSDefaultParameterValues['Out-File:Encoding'] = 'utf8'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# 设置 Python UTF-8 环境变量
$env:PYTHONIOENCODING = "utf-8"

# 显示帮助信息
function Show-Help {
    Write-Host "
╔════════════════════════════════════════════════════════════════════════════╗
║                    交互式故障分析工具 - 快速命令                            ║
╚════════════════════════════════════════════════════════════════════════════╝

【使用方式】

1. 分析月份范围:
   python analyze_faults_interactive.py --months 1-3 --output json

2. 分析特定月份:
   python analyze_faults_interactive.py --months '1月,2月,3月' --output html

3. 分析特定部门:
   python analyze_faults_interactive.py --dept '云通信事业部' --output csv

4. 交互模式:
   python analyze_faults_interactive.py

【参数说明】

  --months     月份范围或列表 (如: 1-3 或 1月,2月,3月)
  --dept       特定部门名称
  --output     导出格式 (json/html/csv, 默认: json)

【输出目录】

  所有报告保存在 reports/ 目录

【示例】

  # 1-3 月故障分析，导出 JSON
  python analyze_faults_interactive.py --months 1-3 --output json

  # 5-8 月故障分析，导出 HTML
  python analyze_faults_interactive.py --months 5-8 --output html

  # 系统工程部全年分析，导出 CSV
  python analyze_faults_interactive.py --dept '系统工程部（信息安全中心）' --output csv
" -ForegroundColor Cyan
}

# 如果没有参数，显示帮助
if ($args.Count -eq 0) {
    Show-Help
}
else {
    # 运行 Python 脚本
    & python analyze_faults_interactive.py @args
}
