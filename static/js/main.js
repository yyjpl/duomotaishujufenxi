/* static/js/main.js - 优化的前端逻辑 */

// DOM 元素
const imageInput = document.getElementById('imageInput');
const csvInput = document.getElementById('csvInput');
const imagePreview = document.getElementById('imagePreview');
const form = document.getElementById('analysisForm');
const analyzeBtn = document.getElementById('analyzeBtn');
const loading = document.getElementById('loading');
const resultSection = document.getElementById('resultSection');
const resultContent = document.getElementById('resultContent');
const errorDiv = document.getElementById('error');
const dataPreviewBox = document.getElementById('dataPreviewBox');
const dataPreviewContent = document.getElementById('dataPreviewContent');

// 常量
const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB
const PREVIEW_ROWS = 10;

// ============ 图片处理 ============
imageInput.addEventListener('change', async function(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    // 文件大小检查
    if (file.size > MAX_FILE_SIZE) {
        showError(`文件过大 (${(file.size / 1024 / 1024).toFixed(2)}MB > 10MB)`);
        imageInput.value = '';
        return;
    }
    
    // 图片预览
    const reader = new FileReader();
    reader.onload = function(e) {
        imagePreview.src = e.target.result;
        imagePreview.style.display = 'block';
    };
    reader.readAsDataURL(file);
    
    // 显示文件信息
    updateFileInfo('image', file);
});

function removeImage() {
    imageInput.value = '';
    imagePreview.src = '';
    imagePreview.style.display = 'none';
    document.getElementById('imageFileInfo').style.display = 'none';
}

// ============ CSV/Excel 处理 ============
csvInput.addEventListener('change', async function(e) {
    const file = e.target.files[0];
    if (!file) return;
    
    // 文件大小检查
    if (file.size > MAX_FILE_SIZE) {
        showError(`文件过大 (${(file.size / 1024 / 1024).toFixed(2)}MB > 10MB)`);
        csvInput.value = '';
        return;
    }
    
    updateFileInfo('csv', file);
    
    // 预览数据
    await previewData(file);
});

function removeCsv() {
    csvInput.value = '';
    document.getElementById('csvFileInfo').style.display = 'none';
    dataPreviewBox.style.display = 'none';
}

// ============ 数据预览 ============
async function previewData(file) {
    try {
        let previewText = '';
        
        if (file.type === 'text/csv') {
            previewText = await file.text();
            previewText = previewText.split('\n').slice(0, PREVIEW_ROWS).join('\n');
        } else if (file.type === 'application/json') {
            const json = JSON.parse(await file.text());
            previewText = JSON.stringify(json, null, 2).split('\n').slice(0, PREVIEW_ROWS).join('\n');
        } else if (file.name.endsWith('.xlsx') || file.name.endsWith('.xls')) {
            previewText = '[Excel 文件 - 预览需要后端处理]\n\n文件名: ' + file.name;
        } else {
            previewText = '[未知文件格式] ' + file.name;
        }
        
        dataPreviewContent.innerHTML = '<pre>' + escapeHtml(previewText) + '</pre>';
        dataPreviewBox.style.display = 'block';
    } catch (err) {
        console.error('预览失败:', err);
        dataPreviewContent.innerHTML = '<pre>预览失败: ' + err.message + '</pre>';
        dataPreviewBox.style.display = 'block';
    }
}

// ============ 文件信息显示 ============
function updateFileInfo(type, file) {
    const fileSizeKB = (file.size / 1024).toFixed(2);
    const infoDiv = document.getElementById(type === 'image' ? 'imageFileInfo' : 'csvFileInfo');
    const fileNameSpan = document.getElementById(type === 'image' ? 'imageFileName' : 'csvFileName');
    
    fileNameSpan.textContent = `${file.name} (${fileSizeKB} KB)`;
    infoDiv.style.display = 'flex';
}

// ============ 表单提交 ============
form.addEventListener('submit', async function(e) {
    e.preventDefault();
    
    // 检查文件选择
    if (!imageInput.files[0] && !csvInput.files[0]) {
        showError('请至少上传一个文件（图片或数据文件）');
        return;
    }
    
    clearError();
    analyzeData();
});

// ============ 分析流程 ============
async function analyzeData() {
    const formData = new FormData();
    
    if (imageInput.files[0]) {
        formData.append('image', imageInput.files[0]);
    }
    
    if (csvInput.files[0]) {
        formData.append('csv', csvInput.files[0]);
    }
    
    formData.append('requirements', document.getElementById('requirementsInput').value);
    formData.append('generate_charts', document.getElementById('generateCharts').checked);
    
    // 显示加载状态
    showLoading();
    analyzeBtn.disabled = true;
    
    try {
        // 模拟进度更新
        simulateProgress();
        
        const response = await fetch('/analyze', {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error(`分析失败: ${response.statusText}`);
        }
        
        const result = await response.json();
        
        if (result.success) {
            displayResult(result);
        } else {
            showError(result.error || '分析失败，请重试');
        }
    } catch (error) {
        console.error('错误:', error);
        showError(`请求失败: ${error.message}`);
    } finally {
        hideLoading();
        analyzeBtn.disabled = false;
    }
}

// ============ 进度模拟 ============
let progressInterval = null;

function simulateProgress() {
    let progress = 0;
    const progressFill = document.getElementById('progressFill');
    const progressText = document.getElementById('progressText');
    
    progressInterval = setInterval(() => {
        progress += Math.random() * 30;
        progress = Math.min(progress, 90); // 最多到 90%，在真正完成时设为 100%
        
        progressFill.style.width = progress + '%';
        progressText.textContent = Math.round(progress) + '%';
    }, 500);
}

// ============ 结果展示 ============
function displayResult(data) {
    resultContent.innerHTML = formatReport(data.detailed || data.report || data.summary || '分析完成');
    resultSection.classList.add('show');
    
    // 滚动到结果区域
    setTimeout(() => {
        resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 300);
}

function formatReport(report) {
    // 保留原有文本格式，添加样式
    return report
        .replace(/^(【.*?】)$/gm, '<h3>$1</h3>')
        .replace(/^(##+ .+)$/gm, '<h3>$1</h3>')
        .replace(/\n\n/g, '</p><p>')
        .replace(/^(.+)$/gm, (match) => {
            return match.startsWith('<') ? match : match;
        });
}

// ============ 导出和分享 ============
function downloadReport() {
    const reportContent = resultContent.innerText;
    const element = document.createElement('a');
    element.setAttribute(
        'href',
        'data:text/plain;charset=utf-8,' + encodeURIComponent(reportContent)
    );
    element.setAttribute(
        'download',
        `分析报告_${new Date().toISOString().slice(0, 10)}.txt`
    );
    element.style.display = 'none';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);
    
    showNotification('报告已下载');
}

function copyReport() {
    const reportContent = resultContent.innerText;
    navigator.clipboard.writeText(reportContent).then(() => {
        showNotification('报告已复制到剪贴板');
    }).catch(() => {
        showError('复制失败，请重试');
    });
}

function shareReport() {
    const reportContent = resultContent.innerText;
    
    // 尝试使用 Web Share API
    if (navigator.share) {
        navigator.share({
            title: '数据分析报告',
            text: reportContent.substring(0, 200) + '...',
            url: window.location.href
        }).catch(err => console.log('分享取消'));
    } else {
        showNotification('请使用浏览器的分享功能');
    }
}

// ============ UI 辅助函数 ============
function showLoading() {
    loading.classList.add('show');
    resultSection.classList.remove('show');
}

function hideLoading() {
    loading.classList.remove('show');
    clearInterval(progressInterval);
    document.getElementById('progressFill').style.width = '100%';
    document.getElementById('progressText').textContent = '100%';
}

function showError(message) {
    errorDiv.textContent = '❌ ' + message;
    errorDiv.classList.add('show');
}

function clearError() {
    errorDiv.classList.remove('show');
}

function showNotification(message) {
    // 简单的通知（实际可使用 Toast 库）
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: #4caf50;
        color: white;
        padding: 15px 20px;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 1000;
        animation: slideIn 0.3s ease;
    `;
    notification.textContent = message;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

function escapeHtml(text) {
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

// ============ 初始化 ============
document.addEventListener('DOMContentLoaded', function() {
    console.log('应用已加载');
});
