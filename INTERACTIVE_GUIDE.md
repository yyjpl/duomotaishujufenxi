# 交互式故障分析工具 - 使用指南

## 快速开始

### 方式 1：使用 `.bat` 批处理文件（推荐 Windows 用户）

```bash
# 分析 1-3 月的故障数据
run_analysis.bat --months 1-3 --output json

# 分析 5-8 月的故障数据
run_analysis.bat --months 5-8 --output html

# 分析特定部门
run_analysis.bat --dept "云通信事业部" --output csv
```

### 方式 2：直接使用 Python（所有平台）

```bash
# 分析月份范围
python analyze_faults_interactive.py --months 1-3 --output json

# 分析特定月份列表
python analyze_faults_interactive.py --months "1月,2月,3月" --output html

# 分析特定部门
python analyze_faults_interactive.py --dept "云通信事业部" --output csv

# 交互模式
python analyze_faults_interactive.py
```

### 方式 3：PowerShell（设置 UTF-8 编码）

```powershell
$PSDefaultParameterValues['Out-File:Encoding'] = 'utf8'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

python analyze_faults_interactive.py --months 1-3 --output json
```

## 命令行参数说明

| 参数 | 说明 | 示例 |
|-----|-----|------|
| `--months` | 月份范围或列表 | `1-3` 或 `"1月,2月,3月"` |
| `--dept` | 特定部门名称 | `"云通信事业部"` |
| `--output` | 导出格式（json/html/csv） | `json` |

## 使用示例

### 示例 1：分析 1-3 月的故障数据

```bash
python analyze_faults_interactive.py --months 1-3 --output json
```

输出结果：
- 总故障数：89 件
- 总影响时长：1051.8 小时
- 平均故障时长：709 分钟
- 监控发现比例：44.9%
- 涉及部门数：6

报告保存到：`reports/故障分析_1月-2月-3月.json`

### 示例 2：分析 5-8 月的故障数据

```bash
python analyze_faults_interactive.py --months 5-8 --output html
```

生成 HTML 报告，可在浏览器中查看，包含详细的统计表格和图表。

报告保存到：`reports/故障分析_5月-6月-7月-8月.html`

### 示例 3：分析 7、9、11 月的数据

```bash
python analyze_faults_interactive.py --months "7月,9月,11月" --output csv
```

生成 CSV 格式的报告，可在 Excel 中打开进行进一步分析。

报告保存到：`reports/故障分析_7月-9月-11月.csv`

### 示例 4：分析云通信事业部全年数据

```bash
python analyze_faults_interactive.py --dept "云通信事业部" --output json
```

输出该部门按月份的详细统计信息。

### 示例 5：交互模式（对话式选择）

```bash
python analyze_faults_interactive.py
```

系统会显示交互菜单，提供以下选项：
1. 按月份范围分析（如：1-3）
2. 按特定月份分析（如：1月,2月,3月）
3. 分析全年数据
4. 按部门分析
5. 退出

## 输出目录

所有生成的报告保存在 `reports/` 目录下：

```
reports/
├── 故障分析_1月-2月-3月.json
├── 故障分析_1月-2月-3月.csv
├── 故障分析_5月-6月-7月-8月.html
├── 故障分析_7月-9月-11月.csv
└── ...
```

## 报告格式说明

### JSON 格式

```json
{
  "生成时间": "2025-12-04T16:10:02.853848",
  "分析范围": ["1月", "2月", "3月"],
  "概览": {
    "总故障数": 89,
    "总影响时长(小时)": 1051.78,
    "平均故障时长(分钟)": 709.08,
    "监控发现比例": "44.9%"
  },
  "部门统计": [
    {
      "部门": "系统工程部（信息安全中心）",
      "故障数": 64,
      "影响时长/min": 55845,
      "监控发现": 33,
      "监控比例": "51.6%"
    },
    ...
  ]
}
```

### HTML 格式

包含：
- 概览统计表格
- 按月份的详细分析
- 按部门的分析对比
- 美化的样式布局

### CSV 格式

包含：
- 部门名称
- 故障数
- 影响时长
- 平均时长
- 监控发现数
- 监控比例

## 故障排除

### 中文乱码问题

**Windows CMD 和 PowerShell 的编码问题解决方案：**

#### 方案 1：使用 `.bat` 批处理文件（最简单）
```bash
run_analysis.bat --months 1-3 --output json
```

#### 方案 2：在 PowerShell 中设置编码
```powershell
$PSDefaultParameterValues['Out-File:Encoding'] = 'utf8'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$env:PYTHONIOENCODING = "utf-8"

python analyze_faults_interactive.py --months 1-3 --output json
```

#### 方案 3：在 CMD 中设置代码页
```batch
chcp 65001
python analyze_faults_interactive.py --months 1-3 --output json
```

### 数据不正确

检查 `故障清单.xlsx` 文件是否存在于项目根目录。

### 部门名称错误

运行以下命令查看所有可用部门：
```bash
python -c "import pandas as pd; df = pd.read_excel('故障清单.xlsx'); print(df['责任归属部门'].unique())"
```

## 数据概览

当前数据库包含：
- **总记录数**：514 条故障
- **时间跨度**：12 个月（1月-12月）
- **涉及部门**：13 个
- **总影响时长**：5466.43 小时
- **监控发现率**：49.8%

## 常见问题

**Q：如何分析特定时间段的数据？**

A：使用 `--months` 参数：
```bash
# 分析第一季度（1-3月）
python analyze_faults_interactive.py --months 1-3

# 分析第二季度（4-6月）
python analyze_faults_interactive.py --months 4-6

# 分析特定月份
python analyze_faults_interactive.py --months "1月,3月,5月"
```

**Q：可以同时指定月份和部门吗？**

A：当前不支持同时指定月份和部门。建议分别运行两次命令。

**Q：如何导出不同格式的报告？**

A：使用 `--output` 参数：
```bash
# 导出 JSON
python analyze_faults_interactive.py --months 1-3 --output json

# 导出 HTML
python analyze_faults_interactive.py --months 1-3 --output html

# 导出 CSV
python analyze_faults_interactive.py --months 1-3 --output csv
```

**Q：报告文件保存在哪里？**

A：所有报告保存在 `reports/` 目录。文件名格式为 `故障分析_X月-Y月-Z月.{json/html/csv}`。

## 后续改进

计划添加的功能：
- [ ] 支持月份和部门的组合查询
- [ ] 添加数据可视化图表导出
- [ ] 支持 Qwen LLM 自动总结分析结果
- [ ] 添加邮件报告发送功能
- [ ] Web 界面（REST API）

## 技术栈

- **语言**：Python 3.10+
- **数据处理**：pandas, openpyxl
- **报告生成**：json, html, csv
- **编码**：UTF-8

## 联系方式

如有问题或建议，请联系数据分析团队。
