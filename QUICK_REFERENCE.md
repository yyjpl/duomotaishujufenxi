# 快速参考 - 故障分析工具命令速查

## 📋 最常用的命令

```bash
# 分析 1-3 月
python analyze_faults_interactive.py --months 1-3 --output json

# 分析 5-8 月  
python analyze_faults_interactive.py --months 5-8 --output html

# 分析 7、9、11 月
python analyze_faults_interactive.py --months "7月,9月,11月" --output csv

# 分析云通信事业部
python analyze_faults_interactive.py --dept "云通信事业部" --output json

# 交互模式
python analyze_faults_interactive.py
```

## 🖥️ Windows 用户（推荐用法）

在 `cmd.exe` 中执行：
```batch
chcp 65001
python analyze_faults_interactive.py --months 1-3 --output json
```

或直接运行：
```batch
run_analysis.bat --months 1-3 --output json
```

## 📊 参数组合表

| 需求 | 命令 | 输出文件 |
|-----|------|--------|
| 分析 1-3 月（JSON） | `--months 1-3 --output json` | `故障分析_1月-2月-3月.json` |
| 分析 5-8 月（HTML） | `--months 5-8 --output html` | `故障分析_5月-6月-7月-8月.html` |
| 分析 7、9、11 月（CSV） | `--months "7月,9月,11月" --output csv` | `故障分析_7月-9月-11月.csv` |
| 分析云通信事业部（JSON） | `--dept "云通信事业部" --output json` | 按部门名称命名 |
| 全年分析（交互模式） | `（无参数，选择菜单 3）` | 根据选择生成 |

## 🔧 编码问题解决

**PowerShell：**
```powershell
$PSDefaultParameterValues['Out-File:Encoding'] = 'utf8'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
```

**CMD：**
```batch
chcp 65001
```

## 📁 报告位置

所有报告保存在：`reports/` 目录

示例文件名：
- `故障分析_1月-2月-3月.json`
- `故障分析_5月-6月-7月-8月.html`
- `故障分析_1月-2月-3月.csv`

## 🎯 快速查询

所有可用部门：
```bash
python -c "import pandas as pd; df = pd.read_excel('故障清单.xlsx'); print(df['责任归属部门'].unique())"
```

数据统计：
```bash
python -c "import pandas as pd; df = pd.read_excel('故障清单.xlsx'); print(f'总记录数: {len(df)}')"
```

## 💡 提示

- 使用 `--months 1-12` 可以分析全年
- 部门名称需要精确匹配
- 所有命令自动保存报告，无需手动保存
- 可以直接在 Excel 中打开 CSV 文件
- HTML 报告可在浏览器中查看并打印
