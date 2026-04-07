# LLM API Monitor - 设计文档

> 日期: 2026-04-07
> 状态: 设计中

## 1. 目标

实时监控 LLM API 平台上所有文本和图像模型的可用性，由 openclaw 定时调用，结果推送到企业微信。

## 2. 架构

```
openclaw (调度) → monitor.py (执行一轮检测) → JSON 结果 → openclaw (告警推送)
```

### 目录结构

```
llm-monitor/
├── config.py              # 模型配置
├── monitor.py             # 主入口
├── checkers/
│   ├── __init__.py
│   ├── base.py            # 基类 Checker
│   ├── openai.py          # OpenAI 协议 (文本)
│   ├── anthropic.py       # Anthropic 协议 (文本)
│   ├── gemini.py          # Gemini 协议 (文本)
│   └── image.py           # 图像模型检测
├── reporters/
│   ├── __init__.py
│   ├── json_reporter.py   # JSON 输出
│   └── console.py         # 终端输出
├── results/               # 历史结果
└── tests/
    └── test_checkers.py
```

## 3. 配置

从模型定价 Excel 导出为 config.py：

```python
API_URL = "http://211.136.118.26:32001"
API_KEY = "sk-dc94839f51444157dc2a68683be8518096af48d002d1e011"

TEXT_MODELS = [
    # (model_name, protocol, vendor)
    ("claude-haiku-4-5-20251001", "openai", "Anthropic"),
    ("claude-sonnet-4-6", "openai", "Anthropic"),
    ("claude-opus-4-6", "anthropic", "Anthropic"),
    ("gpt-5.2", "openai", "OpenAI"),
    ("gpt-5.3-codex", "openai", "OpenAI"),
    ("gpt-5.4", "openai", "OpenAI"),
    ("gemini-3.1-pro-preview", "openai", "Google"),  # Gemini 原生协议不稳定，用 OpenAI
    ("gemini-3-pro-preview", "openai", "Google"),
    ("DeepSeek-V3.2", "openai", "深度求索"),
    ("Qwen3.5-Plus", "openai", "阿里"),
    ("Qwen3-Max", "openai", "阿里"),
    # ... 其余模型
]

IMAGE_MODELS = [
    # (model_name, vendor)
    ("gemini-2.5-flash-image-preview", "Google"),
    ("gemini-3.1-flash-image-preview", "Google"),
    ("gemini-3-pro-image-preview", "Google"),
    ("gpt-image-1.5", "OpenAI"),
]
```

## 4. 检测逻辑

### 4.1 文本模型检测

```python
def check_text_model(model, protocol, prompt="Say hello"):
    """
    1. 发送一个简单请求
    2. 记录: 状态码、响应时间、是否有有效内容
    3. 返回 CheckResult
    """
```

对每个模型：
- 使用对应协议发送请求
- 超时: 30s
- 成功条件: HTTP 200 且返回非空内容
- 重试: 失败后重试 1 次

### 4.2 图像模型检测

```python
def check_image_model(model):
    """
    1. 发送图像生成请求
    2. 记录: 状态码、响应时间、是否返回图像 URL
    3. 返回 CheckResult
    """
```

### 4.3 检测结果

```python
@dataclass
class CheckResult:
    model: str
    model_type: str          # "text" | "image"
    protocol: str            # "openai" | "anthropic" | "gemini"
    status: str              # "ok" | "fail" | "timeout"
    status_code: int         # HTTP 状态码
    response_time_ms: int    # 响应时间
    error_message: str       # 错误信息 (可选)
    has_content: bool        # 是否返回有效内容
    timestamp: str           # ISO 8601
```

## 5. 输出格式

### 5.1 JSON 输出

```json
{
  "timestamp": "2026-04-07T10:00:00Z",
  "summary": {
    "total": 25,
    "ok": 23,
    "fail": 2,
    "timeout": 0
  },
  "failed_models": ["gemini-3.1-pro-preview", "DeepSeek-V3.2"],
  "results": [
    {
      "model": "claude-sonnet-4-6",
      "type": "text",
      "protocol": "openai",
      "status": "ok",
      "status_code": 200,
      "response_time_ms": 3200,
      "has_content": true,
      "timestamp": "2026-04-07T10:00:01Z"
    }
  ]
}
```

### 5.2 终端输出

```
=== LLM Monitor 2026-04-07 10:00:00 ===
Total: 25 | OK: 23 | FAIL: 2 | TIMEOUT: 0

FAIL:
  gemini-3.1-pro-preview   500  5.2s  "upstream error"
  DeepSeek-V3.2            503  2.1s  "负载饱和"

Results saved to results/20260407-100000.json
```

## 6. 调用方式

```bash
# 执行一轮完整检测
python monitor.py

# 只检测文本模型
python monitor.py --type text

# 只检测指定模型
python monitor.py --model claude-sonnet-4-6 gpt-5.4

# 自定义超时
python monitor.py --timeout 60

# 指定输出目录
python monitor.py --output results/
```

## 7. 与 openclaw 集成

1. openclaw 定时调用 `python monitor.py`
2. 解析输出 JSON
3. 如果 `failed_models` 非空，推送到企业微信
4. 推送内容包含：失败模型列表、错误详情、检测时间

## 8. 并发检测

使用 Python `concurrent.futures.ThreadPoolExecutor` 并发检测所有模型：
- 文本模型: 并发度 5（避免触发限流）
- 图像模型: 串行（一次一个，避免资源浪费）
- 总耗时: 预计 2-3 分钟完成全部检测
