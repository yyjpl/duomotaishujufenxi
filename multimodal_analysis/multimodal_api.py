import os
import tempfile
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from typing import Dict

from .parser import parse_file
from .mcp_agent import MCPAgent
from .viz import plot_pie, plot_bar, plot_line
from .ocr import image_to_base64

app = FastAPI(title="多模态故障分析服务")
agent = MCPAgent()


@app.post('/analyze')
async def analyze(file: UploadFile = File(...)):
    # save uploaded file to temp
    suffix = os.path.splitext(file.filename)[1]
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    try:
        content = await file.read()
        tmp.write(content)
        tmp.flush()
    finally:
        tmp.close()

    try:
        parsed = parse_file(tmp.name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    res = agent.analyze(tmp.name)

    # If parsed contains records, create a simple pie chart for fault_type counts
    charts = {}
    if parsed.get('records'):
        # build counts
        counts = {}
        for r in parsed['records']:
            k = r.get('fault_type') or r.get('type') or r.get('故障类型') or '未知'
            counts[k] = counts.get(k, 0) + 1
        charts['pie'] = plot_pie(counts, title='故障类型分布')
        charts['bar'] = plot_bar(counts, title='故障类型柱状图')

    # for images or pdfs include the original as base64 for quick viewing
    if parsed.get('text') or parsed.get('type') in ['.jpg', '.png']:
        try:
            charts['source_image'] = image_to_base64(tmp.name)
        except Exception:
            pass

    result = {"parsed": parsed, "analysis": res.get('summary'), "charts": charts}
    return JSONResponse(content=result)
