"""
数据分析师Agent - 多模态数据分析专家
能够理解图表图片、分析CSV数据并生成分析报告
"""
from PIL import Image
import io
import re
import os
import sys
import logging
import base64
import pandas as pd
from typing import Dict, List, Any, Optional
from pathlib import Path
import json
# 注意：不再使用 Generation，改用 MultiModalConversation
from dashscope import MultiModalConversation

# 添加项目路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入基类
from agents.base_agent import BaseAgent
from core.controller import MessageType, TaskStatus, AgentCapability

# 导入工具模块
from utils.file_processor import FileProcessor
from utils.data_quality import DataQualityAnalyzer
from utils.chart_generator import ChartGenerator
from utils.json_utils import convert_to_serializable

# 导入LangChain组件
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate

# 导入项目自定义的Qwen LLM类
from multimodal_analysis.qwen_llm import QwenVL

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DataAnalystAgent(BaseAgent):
    """数据分析师Agent - 专门处理数据分析和报告生成"""

    def __init__(
        self,
        name: str,
        controller_reference,
        llm_model: str = "qwen-vl-max",  # 使用 Qwen-VL（多模态模型）
        temperature: float = 0.7,
        agent_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        # 初始化基类
        capabilities = [
            AgentCapability.IMAGE_PROCESSING,
            AgentCapability.DATA_ANALYSIS,
            AgentCapability.TEXT_PROCESSING,
            AgentCapability.REASONING
        ]

        super().__init__(
            name=name,
            capabilities=capabilities,
            controller_reference=controller_reference,
            agent_id=agent_id,
            metadata=metadata or {"description": "Data analyst specialized in chart analysis and CSV data processing"}
        )

        # 初始化多模态LLM（用于文本+CSV分析）
        api_key = (os.environ.get("LLM_API_KEY") or 
                  os.environ.get("DASHSCOPE_API_KEY") or
                  os.environ.get("QWEN_API_KEY"))

        if not api_key:
            raise ValueError(
                "API key not found. Please set DASHSCOPE_API_KEY or QWEN_API_KEY environment variable."
            )

        # 保存 API 信息供后续使用
        self.api_key = api_key
        self.llm_model = llm_model
        self.temperature = temperature
        
        # 初始化 LangChain LLM 对象 - 使用项目自定义的QwenVL类
        self.llm = QwenVL(
            model_name=llm_model,
            temperature=temperature,
            api_key=api_key
        )

        # 创建分析报告提示模板（将在生成时动态添加用户要求）
        self.base_report_prompt = (
            "你是一位专业的数据分析师。你的任务是：\n"
            "1. 仔细分析提供的图表图片，理解其中的数据趋势、模式和关键信息\n"
            "2. 分析CSV文件中的数据，提取统计信息、趋势和洞察\n"
            "3. 结合图表和CSV数据，生成一份专业、详细的数据分析报告\n"
            "报告应该包括：\n"
            "- 执行摘要\n"
            "- 数据概览\n"
            "- 关键发现\n"
            "- 趋势分析\n"
            "- 结论和建议\n"
            "使用中文撰写报告，确保内容专业、准确、有洞察力。"
        )

        logger.info(f"DataAnalystAgent '{name}' initialized")

    def execute_task(self, task_info: Dict[str, Any]) -> Any:
        """执行分配的任务"""
        task_type = task_info.get("metadata", {}).get("task_type", "data_analysis")

        logger.info(f"DataAnalystAgent '{self.name}' executing task of type: {task_type}")

        if task_type == "data_analysis":
            return self._handle_data_analysis_task(task_info)
        elif task_type == "chart_analysis":
            return self._handle_chart_analysis_task(task_info)
        elif task_type == "csv_analysis":
            return self._handle_csv_analysis_task(task_info)
        else:
            logger.warning(f"Unknown task type: {task_type}")
            return {"error": f"Unsupported task type: {task_type}"}

    def _handle_chart_analysis_task(self, task_info: Dict[str, Any]) -> Dict[str, Any]:
        image_path = task_info.get("metadata", {}).get("image_path")
        image_base64 = task_info.get("metadata", {}).get("image_base64")

        if not image_path and not image_base64:
            return {"error": "No image provided for analysis"}

        try:
            # 获取原始图像 bytes
            if image_base64:
                raw_b64 = re.sub(r'[\s\r\n]+', '', image_base64.strip())
                if raw_b64.startswith("data:image"):
                    _, b64_part = raw_b64.split(",", 1)
                    image_bytes = base64.b64decode(b64_part)
                else:
                    image_bytes = base64.b64decode(raw_b64)
            else:
                with open(image_path, "rb") as f:
                    image_bytes = f.read()

            # 🔑 关键：用 PIL 打开并转为 PNG 格式（无论原图是 JPG/PNG）
            input_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
            png_buffer = io.BytesIO()
            input_img.save(png_buffer, format="PNG")
            png_buffer.seek(0)
            pure_b64 = base64.b64encode(png_buffer.getvalue()).decode('utf-8')

            logger.info(f"Converted to PNG, base64 length: {len(pure_b64)}")
            logger.info(f"PNG base64 prefix: {pure_b64[:50]}...")  # 应为 iVBORw0KGgo...

            # 验证 base64 是否有效
            base64.b64decode(pure_b64, validate=True)
            image_data_url = f"data:image/png;base64,{pure_b64}"
            logger.info(f"Image data URL length: {len(image_data_url)}")
            logger.info(f"Image data URL prefix: {image_data_url[:50]}...")

            # ✅ 使用 DashScope 原生多模态接口
            response = MultiModalConversation.call(
                model="qwen-vl-plus",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"image": image_data_url},   # 纯 base64 字符串
                            {"text": "你是一位专业的数据分析师，请详细分析这张图表。"}
                        ]
                    }
                ],
                api_key=os.environ.get("QWEN_API_KEY")
            )

            if response.status_code == 200:
                content = response.output.choices[0]['message']['content']
                if isinstance(content, list):
                    analysis = "".join(item.get("text", "") for item in content)
                else:
                    analysis = str(content)
                return {"analysis": analysis.strip()}
            else:
                raise Exception(f"DashScope error {response.code}: {response.message}")

        except Exception as e:
            logger.error(f"Error analyzing chart with DashScope: {str(e)}")
            return {"error": f"图表分析失败: {str(e)}"}

    def _handle_csv_analysis_task(self, task_info: Dict[str, Any]) -> Dict[str, Any]:
        """分析CSV文件（支持多种格式）"""
        csv_path = task_info.get("metadata", {}).get("csv_path")
        csv_data = task_info.get("metadata", {}).get("csv_data")
        file_data = task_info.get("metadata", {}).get("file_data")  # bytes格式
        filename = task_info.get("metadata", {}).get("filename", "data.csv")

        if not csv_path and not csv_data and not file_data:
            return {"error": "No data provided for analysis"}

        try:
            # 使用文件处理器读取数据（支持多种格式）
            if file_data:
                file_info = FileProcessor.read_file(file_data=file_data, filename=filename)
            elif csv_path:
                file_info = FileProcessor.read_file(file_path=csv_path, filename=filename)
            else:
                # 传统CSV方式
                df = pd.read_csv(io.StringIO(csv_data))
                file_info = {
                    "file_type": "csv",
                    "data": df,
                    "sheets": {"data": df}
                }

            if file_info.get("error"):
                return {"error": file_info["error"]}

            df = file_info.get("data")
            if df is None or df.empty:
                return {"error": "无法读取数据或数据为空"}

            # 数据质量评估
            quality_report = DataQualityAnalyzer.assess_quality(df)

            # 异常值检测
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            anomalies = DataQualityAnalyzer.detect_anomalies(df, numeric_cols[:5]) if numeric_cols else {}

            # 生成数据摘要
            data_summary = FileProcessor.get_data_summary(df)

            # 生成数据统计信息（确保所有值都是可序列化的）
            stats = {
                "shape": [int(df.shape[0]), int(df.shape[1])],
                "columns": df.columns.tolist(),
                "dtypes": {str(k): str(v) for k, v in df.dtypes.astype(str).to_dict().items()},
                "describe": convert_to_serializable(df.describe().to_dict()) if len(df.select_dtypes(include=['number']).columns) > 0 else {},
                "null_counts": {str(k): int(v) for k, v in df.isnull().sum().to_dict().items()},
                "sample_data": convert_to_serializable(df.head(10).to_dict('records')),
                "quality_score": float(quality_report.get("overall_score", 0)),
                "anomalies_count": int(anomalies.get("total_anomalies", 0))
            }

            # 使用LLM分析数据（包含质量评估）
            serializable_stats = convert_to_serializable(stats)
            serializable_quality = convert_to_serializable(quality_report)
            serializable_anomalies = convert_to_serializable(anomalies)

            analysis_prompt = (
                "请分析以下数据的统计信息，提供：\n"
                "1. 数据概览（行数、列数、数据类型）\n"
                "2. 数值列的统计摘要\n"
                "3. 缺失值情况\n"
                "4. 数据质量评估（完整性、准确性、一致性）\n"
                "5. 异常值检测结果\n"
                "6. 数据趋势和模式\n"
                "7. 可能的洞察和建议\n\n"
                f"统计信息：\n{json.dumps(serializable_stats, ensure_ascii=False, indent=2)}\n\n"
                f"数据质量评估：\n{json.dumps(serializable_quality, ensure_ascii=False, indent=2)}\n\n"
                f"异常值检测：\n{json.dumps(serializable_anomalies, ensure_ascii=False, indent=2)}\n\n"
                "请用中文详细分析。"
            )

            messages = [
                SystemMessage(content="你是一位专业的数据分析师，擅长分析结构化数据。"),
                HumanMessage(content=analysis_prompt)
            ]

            response = self.llm.invoke(messages)
            analysis = response.content

            logger.info(f"CSV analysis completed for {len(df)} rows")

            return {
                "analysis": analysis,
                "statistics": stats,
                "quality_report": quality_report,
                "anomalies": anomalies,
                "data_summary": data_summary,
                "file_type": file_info.get("file_type", "csv"),
                "csv_path": csv_path or filename or "uploaded_data"
            }

        except Exception as e:
            logger.error(f"Error analyzing CSV: {str(e)}")
            return {
                "error": f"分析CSV时出错: {str(e)}",
                "analysis": ""
            }

    def _handle_data_analysis_task(self, task_info: Dict[str, Any]) -> Dict[str, Any]:
        """综合分析任务：结合图表和CSV生成报告"""
        image_path = task_info.get("metadata", {}).get("image_path")
        image_base64 = task_info.get("metadata", {}).get("image_base64")
        csv_path = task_info.get("metadata", {}).get("csv_path")
        csv_data = task_info.get("metadata", {}).get("csv_data")
        user_requirements = task_info.get("metadata", {}).get("user_requirements")

        chart_analysis = ""
        csv_analysis = ""

        # 分析图表
        if image_path or image_base64:
            chart_task = {
                "metadata": {
                    "task_type": "chart_analysis",
                    "image_path": image_path,
                    "image_base64": image_base64
                }
            }
            chart_result = self._handle_chart_analysis_task(chart_task)
            chart_analysis = chart_result.get("analysis", "")

        # 处理CSV数据
        if csv_data:
            if isinstance(csv_data, str) and (len(csv_data) > 100 or any('\u4e00' <= char <= '\u9fff' for char in csv_data)):
                csv_analysis = csv_data
                logger.info("Using provided CSV analysis result directly")
            elif csv_path:
                csv_task = {
                    "metadata": {
                        "task_type": "csv_analysis",
                        "csv_path": csv_path
                    }
                }
                csv_result = self._handle_csv_analysis_task(csv_task)
                csv_analysis = csv_result.get("analysis", "")
            else:
                csv_task = {
                    "metadata": {
                        "task_type": "csv_analysis",
                        "csv_data": csv_data
                    }
                }
                csv_result = self._handle_csv_analysis_task(csv_task)
                csv_analysis = csv_result.get("analysis", "")
        elif csv_path:
            csv_task = {
                "metadata": {
                    "task_type": "csv_analysis",
                    "csv_path": csv_path
                }
            }
            csv_result = self._handle_csv_analysis_task(csv_task)
            csv_analysis = csv_result.get("analysis", "")

        # 生成综合分析报告
        try:
            system_content = self.base_report_prompt
            if user_requirements:
                system_content += f"\n\n**用户特别要求：**\n{user_requirements}\n\n请确保在报告中充分考虑并回应这些要求。"

            user_content = (
                "请基于以下信息生成数据分析报告：\n\n"
                "图表分析：\n{chart_analysis}\n\n"
                "CSV数据分析：\n{csv_analysis}\n\n"
                "请生成一份完整的数据分析报告。"
            ).format(
                chart_analysis=chart_analysis or "未提供图表",
                csv_analysis=csv_analysis or "未提供CSV数据"
            )

            messages = [
                SystemMessage(content=system_content),
                HumanMessage(content=user_content)
            ]

            response = self.llm.invoke(messages)
            report = response.content

            logger.info("Data analysis report generated")

            return {
                "report": report,
                "chart_analysis": chart_analysis,
                "csv_analysis": csv_analysis
            }

        except Exception as e:
            logger.error(f"Error generating report: {str(e)}")
            return {
                "error": f"生成报告时出错: {str(e)}",
                "report": ""
            }

    def analyze_chart(self, image_path: str = None, image_base64: str = None) -> Dict[str, Any]:
        """分析图表的便捷方法,api_server"""
        task_info = {
            "metadata": {
                "task_type": "chart_analysis",
                "image_path": image_path,
                "image_base64": image_base64
            }
        }
        return self._handle_chart_analysis_task(task_info)

    def analyze_csv(self, csv_path: str = None, csv_data: str = None) -> Dict[str, Any]:
        """分析CSV的便捷方法"""
        task_info = {
            "metadata": {
                "task_type": "csv_analysis",
                "csv_path": csv_path,
                "csv_data": csv_data
            }
        }
        return self._handle_csv_analysis_task(task_info)

    def generate_report(self, image_path: str = None, image_base64: str = None,
                       csv_path: str = None, csv_data: str = None,
                       user_requirements: str = None) -> Dict[str, Any]:
        """生成综合分析报告的便捷方法"""
        task_info = {
            "metadata": {
                "task_type": "data_analysis",
                "image_path": image_path,
                "image_base64": image_base64,
                "csv_path": csv_path,
                "csv_data": csv_data,
                "user_requirements": user_requirements
            }
        }
        return self._handle_data_analysis_task(task_info)