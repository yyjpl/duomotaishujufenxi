# 如何更新 api_server.py 使用新的前端

## 步骤 1：替换根路由处理器

在 `api_server.py` 中找到 `@app.get("/", response_class=HTMLResponse)` 和其对应的 `async def root():` 函数。

该函数从第 117 行到大约第 859 行（包含了所有嵌入的 HTML、CSS 和 JavaScript）。

**用以下代码替换整个函数**：

```python
@app.get("/", response_class=HTMLResponse)
async def root():
    """返回Web界面"""
    template_file = Path(__file__).parent / "templates" / "index.html"
    if template_file.exists():
        with open(template_file, 'r', encoding='utf-8') as f:
            return f.read()
    else:
        # 备用方案：如果模板不存在，返回简单页面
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
```

## 步骤 2：验证目录结构

确保项目中存在以下目录结构：

```
项目根目录/
├── api_server.py
├── templates/
│   └── index.html              ✅ 新建
├── static/
│   ├── css/
│   │   └── style.css           ✅ 新建
│   └── js/
│       └── main.js             ✅ 新建
├── multimodal_analysis/
├── agents/
├── core/
└── utils/
```

## 步骤 3：检查 API 端点

确保以下 API 端点存在并正确工作：

### POST /api/analyze
- 接收：图片、数据文件、分析要求
- 返回：`{ success: true, report: "...", charts: [...] }`

### GET /static/css/*
### GET /static/js/*
- 自动由 FastAPI 的 `StaticFiles` 挂载提供

## 步骤 4：测试前端

启动服务器后访问 `http://localhost:8000`，应该看到新的优化界面：

- ✅ 响应式布局
- ✅ 数据预览功能
- ✅ 进度条显示
- ✅ 报告导出按钮
- ✅ 完善的错误提示

## 步骤 5：调整 API 响应格式（可选）

前端期望的 API 响应格式：

```json
{
    "success": true,
    "report_id": "uuid-string",
    "summary": "摘要信息",
    "detailed": "详细分析报告",
    "charts": [
        {
            "type": "pie",
            "title": "图表标题",
            "data": {...}
        }
    ],
    "metrics": {
        "key1": "value1"
    },
    "export_url": "/export/report-id",
    "timestamp": "2025-12-04T..."
}
```

如果当前 API 响应格式不同，可修改 `static/js/main.js` 中的 `displayResult()` 函数来适配。

## 完成！

前端已从内嵌HTML升级为模块化结构：

| 文件 | 用途 | 行数 |
|-----|------|------|
| `templates/index.html` | HTML 结构 | 90 |
| `static/css/style.css` | 样式和响应式 | 350+ |
| `static/js/main.js` | 交互逻辑 | 300+ |
| `api_server.py` | 后端 API | 简化 100+ 行 |

### 优势：

1. ✅ 代码更可维护 - 分离关注点
2. ✅ 样式更灵活 - 支持换肤和主题
3. ✅ 交互更丰富 - 增加了预览、导出、进度等功能
4. ✅ 响应式更好 - 手机/平板/桌面完美适配
5. ✅ 开发更高效 - 前后端独立迭代
