# LLM API Monitor

实时监控 LLM API 平台模型可用性，支持 OpenAI / Anthropic 协议。

## 快速开始

```bash
# 安装依赖
pip install requests

# 执行一轮检测（全部模型）
python monitor.py

# 只检测文本模型
python monitor.py --type text

# 只检测图像模型
python monitor.py --type image

# 指定模型检测
python monitor.py --model claude-sonnet-4-6 gpt-5.4
```

## 配置

通过环境变量配置（推荐）：

```bash
export LLM_API_URL="http://your-api-server:port"
export LLM_API_KEY="your-api-key"
```

或直接编辑 `config.py`。
```

在 `TEXT_MODELS` 和 `IMAGE_MODELS` 列表中增减模型。

## 输出

### 终端

```
============================================================
  LLM Monitor  2026-04-07 16:27:16
============================================================
  Total: 21 | OK: 10 | FAIL: 10 | TIMEOUT: 1
============================================================

  FAIL:
    DeepSeek-V3.2       403   0.1s  "model not allowed"
    ...

  OK:
    claude-sonnet-4-6   200   5.7s  content
    ...
```

### JSON

结果保存在 `results/` 目录，格式：

```json
{
  "timestamp": "2026-04-07T16:27:16",
  "summary": { "total": 21, "ok": 10, "fail": 10, "timeout": 1 },
  "failed_models": ["DeepSeek-V3.2", ...],
  "results": [...]
}
```

## 退出码

- `0` — 全部模型检测通过
- `1` — 有模型检测失败

## 与调度系统集成

```bash
# crontab / openclaw 调用示例
python monitor.py && echo "ALL OK" || echo "FAILURES DETECTED"
```

解析 JSON 中 `failed_models` 字段决定是否发送告警。

## 检测逻辑

- 文本模型：发送 "Say hello"，检查 HTTP 200 + 非空内容
- 图像模型：发送图像生成请求，检查返回图像 URL
- 失败自动重试 1 次
- 文本模型并发度 5，图像模型串行
- 超时：文本 30s，图像 60s

## 项目结构

```
llm-monitor/
├── monitor.py      # 主入口（单文件，自包含）
├── config.py       # 模型配置
├── docs/
│   └── design.md   # 设计文档
├── results/        # 检测结果（git ignored）
└── README.md
```
