import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import io
import base64
import os
from typing import Dict, Any, List

# Set Chinese font support
try:
    # Try to use SimHei (黑体) if available
    plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
except Exception:
    pass


def _save_fig_to_base64(fig) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight')
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return b64


def plot_pie(data: Dict[str, int], title: str = '饼图') -> str:
    labels = list(data.keys())
    sizes = list(data.values())
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.pie(sizes, labels=labels, autopct='%1.1f%%')
    ax.set_title(title)
    return _save_fig_to_base64(fig)


def plot_bar(data: Dict[str, int], title: str = '柱状图') -> str:
    keys = list(data.keys())
    vals = list(data.values())
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(keys, vals)
    ax.set_title(title)
    # Use set_positions and set_ticklabels to avoid warnings
    ax.set_xticks(range(len(keys)))
    ax.set_xticklabels(keys, rotation=45, ha='right')
    return _save_fig_to_base64(fig)


def plot_line(x: List[Any], y: List[float], title: str = '折线图') -> str:
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(x, y, marker='o')
    ax.set_title(title)
    return _save_fig_to_base64(fig)
