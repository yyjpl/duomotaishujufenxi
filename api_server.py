"""
多模态数据分析师Agent - API服务器
提供 Web API 接口，接收图片（PNG/JPG）、结构化数据文件（CSV/Excel/JSON），调用 Agent 生成分析报告。
"""

import os
import sys
import logging
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import uvicorn
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入Agent
from agents.data_analyst_agent import DataAnalystAgent
from core.controller import Controller

# 导入工具模块
from utils.file_processor import FileProcessor
from utils.report_exporter import ReportExporter
from utils.chart_generator import ChartGenerator
from utils.data_quality import DataQualityAnalyzer
from utils.json_utils import convert_to_serializable, safe_json_dump
import json
from datetime import datetime
import uuid

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 全局变量
controller = None
data_analyst_agent = None
report_exporter = None

# 创建目录
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

REPORTS_DIR = Path("reports")
REPORTS_DIR.mkdir(exist_ok=True)

CHARTS_DIR = Path("charts")
CHARTS_DIR.mkdir(exist_ok=True)

EXPORTS_DIR = Path("exports")
EXPORTS_DIR.mkdir(exist_ok=True)

def initialize_system():
    """1、初始化系统 controller控制器、dataanalystagent数据分析agent、reportexporter报告生成"""
    global controller, data_analyst_agent
    
    try:
        # 创建控制器
        controller = Controller()
        
        # 创建数据分析师Agent
        llm_model = os.environ.get("LLM_MODEL") or os.environ.get("QWEN_MODEL") or "qwen-vl-max"
        data_analyst_agent = DataAnalystAgent(
            name="DataAnalyst",
            controller_reference=controller,
            llm_model=llm_model,
            temperature=0.0
        )
        
        # 初始化报告导出器
        global report_exporter
        report_exporter = ReportExporter(export_dir=str(EXPORTS_DIR))
        
        logger.info("System initialized successfully")
    except Exception as e:
        logger.error(f"Error initializing system: {str(e)}")
        raise

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时初始化
    initialize_system()
    yield
    # 关闭时清理（如果需要）
    logger.info("Application shutdown")

# 创建FastAPI应用
app = FastAPI(
    title="多模态数据分析师Agent API", 
    version="1.0.0",
    lifespan=lifespan
)

# 配置CORS 为 FastAPI 应用添加跨域资源共享（CORS）中间件，
# 允许来自任意前端（如浏览器网页）的跨域请求访问你的后端 API。但生产环境需限制来源域名以保证安全
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
else:
    logger.warning(f"Static directory not found: {STATIC_DIR}")

@app.get("/", response_class=HTMLResponse)
async def root():
    """返回Web界面"""
    template_file = Path(__file__).parent / "templates" / "index.html"
    if template_file.exists():
        with open(template_file, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        # 备用方案
        return """
        <!DOCTYPE html>
        <html>
        <head><title>错误</title></head>
        <body>
        <h1>前端模板未找到</h1>
        <p>请确保 templates/index.html 存在</p>
        </body>
        </html>
        """


@app.post("/analyze")
async def analyze_data(
    image: Optional[UploadFile] = File(None),
    csv: Optional[UploadFile] = File(None),
    requirements: Optional[str] = Form(None),
    generate_charts: Optional[bool] = Form(False)
):
    """分析数据并生成报告（支持多种文件格式）"""
    try:
        if not data_analyst_agent:
            raise HTTPException(status_code=503, detail="Agent not initialized")
        
        image_base64 = None
        file_data = None
        filename = None
        #1、文件接收和预处理
        # 处理图片
        if image:
            image_bytes = await image.read()
            import base64
            image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        
        # 处理数据文件（支持CSV, Excel, JSON）
        if csv:
            file_bytes = await csv.read()
            filename = csv.filename
            file_data = file_bytes  # 保持bytes格式，由FileProcessor处理
            logger.info(f"Received data file: {filename}, size: {len(file_bytes)} bytes")
        else:
            logger.info("No data file provided")
        #2、数据文件分析（检测文件类型
        # （CSV/Excel/JSON）、读取数据到DataFrame、进行数据质量评估、检测异常值、生成统计摘要、使用LLM分析数据）
        # 先处理数据文件（如果有），获取分析结果
        csv_analysis_result = None
        if file_data and filename:
            task_info = {
                "metadata": {
                    "task_type": "csv_analysis", #指定任务类型
                    "file_data": file_data,#文件数据
                    "filename": filename#文件名
                }
            }
            try:
                logger.info(f"Processing data file: {filename}")
                csv_result = data_analyst_agent._handle_csv_analysis_task(task_info) #调用数据分析Agent
                csv_analysis_result = csv_result
                logger.info(f"Data file processed successfully: {filename}")
                
                # 检查是否有错误
                if "error" in csv_result:
                    logger.warning(f"CSV analysis error: {csv_result['error']}")
                else:
                    logger.info(f"CSV analysis completed, analysis length: {len(csv_result.get('analysis', ''))}")
            except Exception as e:
                logger.error(f"Error processing data file: {str(e)}", exc_info=True)
                csv_analysis_result = {"error": str(e)}
        #3、综合分析报告生成
        # 如果已经有CSV分析结果，将其传递给generate_report
        csv_analysis_text = None
        if csv_analysis_result and "analysis" in csv_analysis_result:
            csv_analysis_text = csv_analysis_result.get("analysis", "")
        
        result = data_analyst_agent.generate_report(
            image_base64=image_base64, #传入图片Base64编码
            csv_data=csv_analysis_text,  # 传入CSV分析结果文本
            user_requirements=requirements #传入用户需求
        )
        #4、结果合并和增强
        # 合并CSV分析结果到最终结果
        if csv_analysis_result:
            if "error" in csv_analysis_result:
                logger.warning(f"CSV analysis had errors: {csv_analysis_result['error']}")
                # 即使有错误，也尝试获取质量报告（如果存在）
                if "quality_report" in csv_analysis_result:
                    result["quality_report"] = csv_analysis_result.get("quality_report", {})
                if "anomalies" in csv_analysis_result:
                    result["anomalies"] = csv_analysis_result.get("anomalies", {})
            else:
                #  合并数据质量信息
                result["csv_analysis"] = csv_analysis_result.get("analysis", "")
                result["quality_report"] = csv_analysis_result.get("quality_report", {})
                result["anomalies"] = csv_analysis_result.get("anomalies", {})
                result["data_summary"] = csv_analysis_result.get("data_summary", {})
                
                # 记录质量报告信息用于调试
                if result.get("quality_report"):
                    logger.info(f"Quality report generated: overall_score={result['quality_report'].get('overall_score', 'N/A')}")
                else:
                    logger.warning("Quality report is empty or missing")
            
            # 如果需要生成图表，需要从file_info获取DataFrame
            if generate_charts:
                try:
                    file_info = FileProcessor.read_file(file_data=file_data, filename=filename)
                    if file_info.get("data") is not None:
                        df = file_info["data"]
                        charts = ChartGenerator.generate_summary_charts(df, str(CHARTS_DIR))
                        result["generated_charts"] = list(charts.keys())
                        # 将图表路径转换为可访问的URL
                        result["chart_urls"] = {k: f"/charts/{Path(v).name}" for k, v in charts.items()}
                        logger.info(f"Generated {len(charts)} charts")
                except Exception as e:
                    logger.warning(f"Failed to generate charts: {str(e)}")
        
        if "error" in result:
            raise HTTPException(status_code=500, detail=result["error"])
        
        #5、返回结果
        # 保存报告到历史记录
        try:
            report_id = save_report_history(result)
            result["report_id"] = report_id
        except Exception as e:
            logger.warning(f"Failed to save report history: {str(e)}")
        
        # 确保返回的数据可以JSON序列化
        serializable_result = convert_to_serializable(result)
        return JSONResponse(content=serializable_result)
        
    except Exception as e:
        logger.error(f"Error analyzing data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")

def save_report_history(report_data: Dict[str, Any]) -> str:
    """保存报告到历史记录"""
    # 生成唯一报告ID
    report_id = str(uuid.uuid4())
    #创建报告文件路径
    report_file = REPORTS_DIR / f"{report_id}.json"
    #建历史记录条目
    history_entry = {
        "report_id": report_id,
        "created_at": datetime.now().isoformat(),#当前时间戳
        "report": convert_to_serializable(report_data)#序列化报告数据
    }
    #写入JSON文件
    with open(report_file, 'w', encoding='utf-8') as f:
        safe_json_dump(history_entry, f, ensure_ascii=False, indent=2)
    #记录日志并返回报告ID
    logger.info(f"Report saved: {report_id}")
    return report_id

@app.get("/reports")
async def list_reports():
    """获取历史报告列表"""
    try:
        reports = []
        #遍历reports目录下所有JSON文件
        for report_file in REPORTS_DIR.glob("*.json"):
            try:
                #读取每个报告文件
                with open(report_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    reports.append({
                        "report_id": data.get("report_id"),
                        "created_at": data.get("created_at"),
                        "preview": data.get("report", {}).get("report", "")[:200] + "..." if data.get("report", {}).get("report") else ""
                    })
            except Exception as e:
                logger.warning(f"Error reading report {report_file}: {str(e)}")
        
        # 按时间排序
        reports.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"reports": reports, "count": len(reports)}
    except Exception as e:
        logger.error(f"Error listing reports: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取报告列表失败: {str(e)}")

@app.get("/reports/{report_id}")
async def get_report(report_id: str):
    """获取指定报告"""
    try:
        report_file = REPORTS_DIR / f"{report_id}.json"
        if not report_file.exists():
            raise HTTPException(status_code=404, detail="Report not found")
        
        with open(report_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting report: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取报告失败: {str(e)}")

@app.get("/export/{report_id}")
async def export_report(report_id: str, format: str = "markdown"):
    """导出报告为指定格式"""
    try:
        if not report_exporter:
            raise HTTPException(status_code=503, detail="Report exporter not initialized")
        
        report_file = REPORTS_DIR / f"{report_id}.json"
        if not report_file.exists():
            raise HTTPException(status_code=404, detail=f"Report not found: {report_id}")
        
        with open(report_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        report_data = data.get("report", {})
        
        if not report_data:
            raise HTTPException(status_code=400, detail="Report data is empty")
        
        # 根据格式导出
        if format == "markdown":
            filepath = report_exporter.export_markdown(report_data, f"report_{report_id}.md")
            media_type = "text/markdown"
        elif format == "json":
            filepath = report_exporter.export_json(report_data, f"report_{report_id}.json")
            media_type = "application/json"
        elif format == "html":
            filepath = report_exporter.export_html(report_data, f"report_{report_id}.html")
            media_type = "text/html"
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported format: {format}. Supported: markdown, json, html")
        
        # 检查文件是否成功创建
        if not Path(filepath).exists():
            raise HTTPException(status_code=500, detail="Failed to create export file")
        
        from fastapi.responses import FileResponse
        return FileResponse(
            filepath,
            media_type=media_type,
            filename=Path(filepath).name,
            headers={"Content-Disposition": f"attachment; filename={Path(filepath).name}"}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error exporting report: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"导出报告失败: {str(e)}")

@app.get("/charts/{filename}")
async def get_chart(filename: str):
    """获取生成的图表"""
    try:
        chart_path = CHARTS_DIR / filename
        if not chart_path.exists():
            raise HTTPException(status_code=404, detail="Chart not found")
        
        from fastapi.responses import FileResponse
        return FileResponse(chart_path)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chart: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取图表失败: {str(e)}")

@app.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "agent_initialized": data_analyst_agent is not None,
        "features": {
            "multi_format_support": True,
            "report_export": True,
            "history": True,
            "data_quality": True,
            "chart_generation": True
        }
    }

def main():
    """启动服务器"""
    host = os.environ.get("API_HOST", "127.0.0.1")
    port = int(os.environ.get("API_PORT", "8000"))
    
    # 检查端口是否被占用
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind((host, port))
        sock.close()
    except OSError:
        print(f"\n[错误] 端口 {port} 已被占用！")
        print(f"请执行以下操作之一：")
        print(f"1. 关闭占用端口 {port} 的其他程序")
        print(f"2. 修改 .env 文件中的 API_PORT 为其他端口（如 8001）")
        print(f"\n查找占用端口的进程：")
        print(f"  netstat -ano | findstr :{port}")
        return
    
    print("\n" + "="*60)
    print("  多模态数据分析师Agent API服务器")
    print("="*60)
    print(f"  服务地址: http://{host}:{port}")
    print(f"  Web界面: http://{host}:{port}/")
    print("="*60 + "\n")
    
    try:
        uvicorn.run(app, host=host, port=port, log_level="info")
    except Exception as e:
        print(f"\n[错误] 启动服务器失败: {str(e)}")
        print(f"请检查端口 {port} 是否可用")

if __name__ == "__main__":
    main()

