import json
import numpy as np
import pandas as pd
from datetime import datetime, date  
from typing import Any

# 递归地将Python特殊类型转换为JSON可序列化的基本类型，支持：numpy类型、pandas类型、datetime、NaN值等
def convert_to_serializable(obj: Any) -> Any:
    # 处理numpy整数类型：将numpy.int64等转换为Python的int类型
    if isinstance(obj, (np.integer, np.int64, np.int32, np.int16, np.int8)):
        return int(obj)
    
    # 处理numpy浮点数类型：将numpy.float64等转换为Python的float类型，如果是NaN则返回None
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj) if not np.isnan(obj) else None
    
    # 处理numpy布尔类型：将numpy.bool_转换为Python的bool类型
    elif isinstance(obj, np.bool_):
        return bool(obj)
    
    # 处理numpy数组：将numpy.ndarray转换为Python列表
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    
    # 处理pandas Series：将pd.Series转换为Python列表
    elif isinstance(obj, pd.Series):
        return obj.tolist()
    
    # 处理pandas DataFrame：将DataFrame转换为字典列表格式（每行一个字典）
    elif isinstance(obj, pd.DataFrame):
        return obj.to_dict('records')
    
    # 处理pandas时间戳：将pd.Timestamp转换为ISO格式的字符串
    elif isinstance(obj, pd.Timestamp):
        return obj.isoformat()
    
    # 处理Python datetime对象：将datetime转换为ISO格式的字符串
    elif isinstance(obj, datetime):
        return obj.isoformat()
    
    # 处理Python date对象：将date转换为ISO格式的字符串
    elif isinstance(obj, date):
        return obj.isoformat()
    
    # 处理字典类型：递归处理字典中的所有值
    elif isinstance(obj, dict):
        return {k: convert_to_serializable(v) for k, v in obj.items()}
    
    # 处理列表和元组：递归处理列表或元组中的所有元素
    elif isinstance(obj, (list, tuple)):
        return [convert_to_serializable(item) for item in obj]
    
    # 处理NaN值（缺失值）：将NaN转换为None
    elif pd.isna(obj):
        return None
    
    # 其他类型（字符串、数字等基本类型）直接返回
    else:
        return obj

def safe_json_dumps(obj: Any, **kwargs) -> str:
    """安全的JSON序列化，自动转换numpy/pandas类型"""
    # 先将对象转换为可序列化的形式
    serializable_obj = convert_to_serializable(obj)
    # 调用标准JSON序列化函数
    return json.dumps(serializable_obj, **kwargs)

def safe_json_dump(obj: Any, fp, **kwargs):
    """安全的JSON写入文件，自动转换numpy/pandas类型"""
    # 先将对象转换为可序列化的形式
    serializable_obj = convert_to_serializable(obj)
    # 调用标准JSON文件写入函数
    json.dump(serializable_obj, fp, **kwargs)