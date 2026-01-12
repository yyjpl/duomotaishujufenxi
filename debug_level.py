#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""调查 1-3 月故障等级统计问题"""

import pandas as pd

df = pd.read_excel('故障清单.xlsx')

# 统计 1-3 月的数据
months = ['1月', '2月', '3月']
filtered = df[df['月份'].isin(months)]

print('【1-3月故障等级统计】')
print()
print('总故障数:', len(filtered))
print()
print('故障等级分布:')
print(filtered['故障等级'].value_counts().to_string())
print()
print('详细统计:')
print('- 三级 (精确匹配):', len(filtered[filtered['故障等级'] == '三级']))
print('- 预警 (精确匹配):', len(filtered[filtered['故障等级'] == '预警']))
print()
print('含 "三级" 的故障:')
three_level = filtered[filtered['故障等级'].str.contains('三级', na=False)]
print(len(three_level), '件')
print()
print('含 "预警" 的故障:')
warning = filtered[filtered['故障等级'].str.contains('预警', na=False)]
print(len(warning), '件')
print()
print('【问题分析】')
print('当前的统计方式可能有以下问题:')
print('1. 故障等级字段有多种变体 (如 "三级(不计)" 等)')
print('2. 统计时没有统一规范化这些值')
print('3. 应该按业务需求定义: "三级" 和 "预警" 分别统计什么')
