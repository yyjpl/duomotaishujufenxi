#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated end-to-end tests for multimodal fault analysis system.
Tests: parsing, OCR, key field extraction, LLM summarization, chart generation.
"""

import os
import sys
import json
import tempfile
import pandas as pd
from pathlib import Path

# Add parent to path
sys.path.insert(0, os.path.dirname(__file__))

from multimodal_analysis import (
    parse_file,
    ocr_image,
    extract_key_fields,
    MCPAgent,
    plot_pie,
    plot_bar,
    plot_line,
)


def create_sample_csv():
    """Create a sample fault CSV file for testing."""
    df = pd.DataFrame(
        [
            {
                "fault_type": "数据库连接超时",
                "impact": "订单系统离线",
                "duration": "2小时",
                "timestamp": "2024-12-01 10:00",
                "status": "已恢复",
            },
            {
                "fault_type": "内存溢出",
                "impact": "用户中心不可用",
                "duration": "1小时30分钟",
                "timestamp": "2024-12-01 14:30",
                "status": "已恢复",
            },
            {
                "fault_type": "数据库连接超时",
                "impact": "支付模块故障",
                "duration": "45分钟",
                "timestamp": "2024-12-02 08:15",
                "status": "已恢复",
            },
            {
                "fault_type": "网络抖动",
                "impact": "全网延迟增加",
                "duration": "30分钟",
                "timestamp": "2024-12-02 16:45",
                "status": "已恢复",
            },
        ]
    )
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    df.to_csv(tmp.name, index=False, encoding="utf-8")
    tmp.close()
    return tmp.name


def create_sample_xlsx():
    """Create a sample fault XLSX file."""
    df = pd.DataFrame(
        [
            {
                "故障类型": "硬盘故障",
                "影响范围": "数据库服务器 DB-01",
                "处理时长": "3小时",
            },
            {
                "故障类型": "网络故障",
                "影响范围": "机房 IDC-02 出口",
                "处理时长": "1小时",
            },
        ]
    )
    tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
    df.to_excel(tmp.name, index=False, engine="openpyxl")
    tmp.close()
    return tmp.name


def test_csv_parsing():
    """Test CSV file parsing."""
    print("\n[TEST 1] CSV 文件解析")
    csv_file = create_sample_csv()
    try:
        result = parse_file(csv_file)
        assert result["type"] == "csv", f"Expected type 'csv', got {result['type']}"
        assert result["records"] is not None, "CSV records should not be None"
        assert len(result["records"]) == 4, f"Expected 4 records, got {len(result['records'])}"
        print(f"  ✓ 成功解析 CSV：{len(result['records'])} 条记录")
        print(f"  示例记录：{result['records'][0]}")
        return True
    except Exception as e:
        print(f"  ✗ CSV 解析失败：{e}")
        return False
    finally:
        os.unlink(csv_file)


def test_xlsx_parsing():
    """Test XLSX file parsing."""
    print("\n[TEST 2] XLSX 文件解析")
    xlsx_file = create_sample_xlsx()
    try:
        result = parse_file(xlsx_file)
        assert result["type"] == "xlsx", f"Expected type 'xlsx', got {result['type']}"
        assert result["records"] is not None, "XLSX records should not be None"
        assert len(result["records"]) == 2, f"Expected 2 records, got {len(result['records'])}"
        print(f"  ✓ 成功解析 XLSX：{len(result['records'])} 条记录")
        return True
    except Exception as e:
        print(f"  ✗ XLSX 解析失败：{e}")
        return False
    finally:
        os.unlink(xlsx_file)


def test_ocr_key_extraction():
    """Test OCR key field extraction."""
    print("\n[TEST 3] OCR 关键字段提取")
    sample_text = """
    故障报告
    故障类型：数据库连接超时
    影响范围：订单处理系统、支付系统
    处理时长：2小时30分钟
    故障描述：数据库连接池耗尽导致多个服务离线
    """
    try:
        keys = extract_key_fields(sample_text)
        assert keys["fault_type"], f"Should extract fault_type, got: {keys}"
        assert keys["impact"], f"Should extract impact, got: {keys}"
        assert keys["duration"], f"Should extract duration, got: {keys}"
        print(f"  ✓ 成功提取关键字段：")
        for k, v in keys.items():
            print(f"    - {k}: {v}")
        return True
    except AssertionError as e:
        print(f"  ✗ 关键字段提取失败：{e}")
        return False


def test_mcp_agent_basic():
    """Test MCPAgent without LLM (heuristic mode)."""
    print("\n[TEST 4] MCPAgent - 无 LLM 模式（启发式统计）")
    csv_file = create_sample_csv()
    try:
        agent = MCPAgent(llm_client=None)  # No LLM, fallback to heuristics
        result = agent.analyze(csv_file, enable_llm=False)
        
        assert result["summary"] is not None, "Summary should not be None"
        assert len(result["fault_counts"]) > 0, "Should extract fault counts"
        print(f"  ✓ 分析完成")
        print(f"  故障类型统计：{result['fault_counts']}")
        print(f"  摘要预览：{result['summary'][:100]}...")
        return True
    except Exception as e:
        print(f"  ✗ MCPAgent 分析失败：{e}")
        return False
    finally:
        os.unlink(csv_file)


def test_chart_generation():
    """Test chart generation utilities."""
    print("\n[TEST 5] Matplotlib 图表生成")
    try:
        data = {"数据库故障": 5, "网络故障": 3, "内存溢出": 2}
        
        # Test pie chart
        pie_b64 = plot_pie(data, title="故障类型分布")
        assert pie_b64.startswith("iVBORw0KGgoAAAANSUhEU"), "Pie chart should be valid PNG"
        print(f"  ✓ 饼图生成成功（Base64 长度：{len(pie_b64)}）")
        
        # Test bar chart
        bar_b64 = plot_bar(data, title="故障类型柱状图")
        assert bar_b64.startswith("iVBORw0KGgoAAAANSUhEU"), "Bar chart should be valid PNG"
        print(f"  ✓ 柱状图生成成功（Base64 长度：{len(bar_b64)}）")
        
        # Test line chart
        line_data_x = ["周一", "周二", "周三", "周四", "周五"]
        line_data_y = [2, 4, 3, 5, 1]
        line_b64 = plot_line(line_data_x, line_data_y, title="故障数趋势")
        assert line_b64.startswith("iVBORw0KGgoAAAANSUhEU"), "Line chart should be valid PNG"
        print(f"  ✓ 折线图生成成功（Base64 长度：{len(line_b64)}）")
        
        return True
    except Exception as e:
        print(f"  ✗ 图表生成失败：{e}")
        return False


def test_mcp_agent_with_mock_llm():
    """Test MCPAgent with mock LLM."""
    print("\n[TEST 6] MCPAgent - 模拟 LLM 模式")
    
    class MockLLM:
        def _call(self, prompt: str) -> str:
            # Simple mock: just return a fixed summary
            return "运维团队摘要：本周发现 4 起故障，主要集中在数据库连接问题（占 50%）。建议检查数据库连接池配置。"
    
    csv_file = create_sample_csv()
    try:
        agent = MCPAgent(llm_client=MockLLM())
        result = agent.analyze(csv_file, enable_llm=True)
        
        assert result["summary"] is not None, "Summary should contain LLM output"
        assert "运维团队摘要" in result["summary"], "Should include mock LLM response"
        print(f"  ✓ LLM 增强分析完成")
        print(f"  LLM 摘要：{result['summary']}")
        return True
    except Exception as e:
        print(f"  ✗ MCPAgent LLM 模式失败：{e}")
        return False
    finally:
        os.unlink(csv_file)


def test_integration_end_to_end():
    """Test full end-to-end pipeline."""
    print("\n[TEST 7] 端到端集成测试")
    csv_file = create_sample_csv()
    try:
        # Parse
        parsed = parse_file(csv_file)
        print(f"  ✓ Step 1: 文件解析成功 ({parsed['type']} 类型)")
        
        # Extract fault counts
        fault_counts = {}
        for r in parsed["records"]:
            ft = r.get("fault_type", "未知")
            fault_counts[ft] = fault_counts.get(ft, 0) + 1
        print(f"  ✓ Step 2: 故障统计完成 - {fault_counts}")
        
        # Generate charts
        pie_chart = plot_pie(fault_counts, title="故障分布统计")
        bar_chart = plot_bar(fault_counts, title="故障类型对比")
        print(f"  ✓ Step 3: 图表生成完成")
        
        # Analyze with MCPAgent
        agent = MCPAgent(llm_client=None)
        analysis = agent.analyze(csv_file, enable_llm=False)
        print(f"  ✓ Step 4: MCP 流程分析完成")
        
        print(f"\n  最终摘要：\n{analysis['summary']}")
        return True
    except Exception as e:
        print(f"  ✗ 端到端测试失败：{e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        os.unlink(csv_file)


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("多模态故障分析系统 - 自动化测试")
    print("="*60)
    
    tests = [
        test_csv_parsing,
        test_xlsx_parsing,
        test_ocr_key_extraction,
        test_mcp_agent_basic,
        test_chart_generation,
        test_mcp_agent_with_mock_llm,
        test_integration_end_to_end,
    ]
    
    results = []
    for test_func in tests:
        try:
            results.append(test_func())
        except Exception as e:
            print(f"  ✗ 测试异常：{e}")
            results.append(False)
    
    # Summary
    passed = sum(results)
    total = len(results)
    print("\n" + "="*60)
    print(f"测试结果: {passed}/{total} 通过")
    print("="*60)
    
    return 0 if passed == total else 1


if __name__ == "__main__":
    exit(main())
