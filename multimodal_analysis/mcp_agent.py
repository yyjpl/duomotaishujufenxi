import os
import json
from typing import Dict, Any, List, Optional

from .parser import parse_file


class MCPAgent:
    """MCP-style agent: 故障截图识别 -> 数据统计 -> 文本总结 -> 图表生成
    
    Supports LangChain LLM clients (Qwen-Max/VL) for enhanced text generation.
    Orchestrates: parsing -> OCR -> key extraction -> LLM summarization -> chart generation
    """

    def __init__(self, llm_client=None):
        """
        Args:
            llm_client: Optional LangChain LLM instance (e.g., QwenMax, QwenVL)
                       Must implement _call(prompt: str) -> str
        """
        self.llm = llm_client

    def _llm_call(self, prompt: str) -> str:
        """Wrapper for LLM calls with fallback."""
        if not self.llm:
            return None
        
        try:
            # Support both LangChain LLM interface (_call) and custom interface (generate)
            if hasattr(self.llm, 'invoke'):
                return self.llm.invoke(prompt)
            elif hasattr(self.llm, '_call'):
                return self.llm._call(prompt)
            elif hasattr(self.llm, 'generate'):
                return self.llm.generate(prompt)
            else:
                return None
        except Exception as e:
            print(f"[WARN] LLM call failed: {e}")
            return None

    def summarize_records(self, records: List[Dict[str, Any]], use_llm: bool = True) -> str:
        """Analyze fault records with optional LLM enhancement.
        
        Stage 1 (Data Stats): Count faults by type
        Stage 2 (LLM Summary): Use LangChain LLM to generate executive summary
        """
        # Stage 1: Build statistics
        counts = {}
        durations = []
        impacts = []
        
        for r in records:
            # Extract fault type
            k = None
            for key in ("fault_type", "错误类型", "type", "故障类型", "故障"):
                if key in r and r[key]:
                    k = str(r[key]).strip()
                    break
            if not k:
                k = str(r.get("message") or r.get("备注") or "未知").strip()
            
            counts[k] = counts.get(k, 0) + 1
            
            # Extract duration and impact if present
            if "duration" in r and r["duration"]:
                durations.append(str(r["duration"]))
            if "impact" in r and r["impact"]:
                impacts.append(str(r["impact"]))

        # Build heuristic summary
        stats_text = f"共 {sum(counts.values())} 条记录，故障类型分布：\n"
        for fault_type, count in sorted(counts.items(), key=lambda x: -x[1]):
            pct = 100 * count / sum(counts.values())
            stats_text += f"  • {fault_type}: {count} 件 ({pct:.1f}%)\n"
        
        if durations:
            stats_text += f"\n检测到处理时长样本：{', '.join(set(durations[:5]))}\n"
        if impacts:
            stats_text += f"影响范围涉及：{', '.join(set(impacts[:5]))}\n"

        # Stage 2: LLM Enhancement
        if use_llm and self.llm:
            llm_prompt = f"""请根据以下IT故障统计数据，为运维团队生成一份结论摘要（控制在3句以内）：

{stats_text}

摘要应包含：
1. 故障类型的主要特征（最常见的故障类型和占比）
2. 可能的改进建议
3. 下周需要重点关注的领域"""
            
            llm_result = self._llm_call(llm_prompt)
            if llm_result and not llm_result.startswith("[ERROR]"):
                return llm_result
        
        return stats_text

    def analyze(self, file_path: str, enable_llm: bool = True) -> Dict[str, Any]:
        """End-to-end analysis pipeline: Parse -> Extract -> Summarize -> Chart
        
        Returns:
            {
                "parsed": {...},  # raw parse result
                "summary": "...",  # LLM-enhanced summary
                "fault_counts": {...},  # for chart generation
                "metadata": {...}
            }
        """
        parsed = parse_file(file_path)
        result = {
            "parsed": parsed,
            "summary": None,
            "fault_counts": {},
            "metadata": {"file": file_path, "type": parsed.get("type")}
        }

        # Pipeline Stage 1: 故障截图识别 (Image Recognition / OCR)
        if parsed.get("keys"):
            result["metadata"]["ocr_keys"] = parsed.get("keys")

        # Pipeline Stage 2: 数据统计 (Data Statistics)
        if parsed.get("records"):
            records = parsed.get("records")
            
            # Count fault types for charting
            for r in records:
                fault_key = r.get("fault_type") or r.get("type") or r.get("故障类型") or "未知"
                fault_key = str(fault_key).strip()
                result["fault_counts"][fault_key] = result["fault_counts"].get(fault_key, 0) + 1
            
            # Pipeline Stage 3: 文本总结 (Text Summarization)
            result["summary"] = self.summarize_records(records, use_llm=enable_llm)
        else:
            # Fallback for non-tabular data (scanned reports, text files)
            keys = parsed.get("keys") or {}
            if keys:
                result["summary"] = f"扫描报告关键信息提取完成：\n故障类型：{keys.get('fault_type', 'N/A')}\n影响范围：{keys.get('impact', 'N/A')}\n处理时长：{keys.get('duration', 'N/A')}"
            else:
                result["summary"] = "文件解析完成，未检测到关键故障信息"

        return result
