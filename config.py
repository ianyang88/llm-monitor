"""模型配置 - 从模型定价 Excel 导出"""

import os

API_URL = os.environ.get("LLM_API_URL", "http://211.136.118.26:32001")
API_KEY = os.environ.get("LLM_API_KEY", "")

# (model_name, protocol, vendor)
# protocol: openai / anthropic / gemini
# 注意: gemini 模型原生协议不稳定，统一用 openai 协议
TEXT_MODELS = [
    ("claude-haiku-4-5-20251001", "openai", "Anthropic"),
    ("claude-sonnet-4-6", "openai", "Anthropic"),
    ("claude-opus-4-6", "anthropic", "Anthropic"),
    ("DeepSeek-V3.2", "openai", "深度求索"),
    ("Doubao-Seed-2.0-Pro", "openai", "字节跳动"),
    ("gemini-3.1-pro-preview", "openai", "Google"),
    ("gemini-3-pro-preview", "openai", "Google"),
    ("gemini-flash-latest", "openai", "Google"),
    ("GLM-4.7", "openai", "智谱AI"),
    ("GLM-5", "openai", "智谱AI"),
    ("gpt-5.2", "openai", "OpenAI"),
    ("gpt-5.3-codex", "openai", "OpenAI"),
    ("gpt-5.4", "openai", "OpenAI"),
    ("Kimi-K2.5", "openai", "月之暗面"),
    ("MiniMax-M2.5", "openai", "MiniMax"),
    ("MiniMax-M2.7", "openai", "MiniMax"),
    ("Qwen3.5-Plus", "openai", "阿里"),
    ("Qwen3-Max", "openai", "阿里"),
    ("qwen3-vl-plus", "openai", "阿里"),
    ("Tencent-HY-2.0-Instruct", "openai", "腾讯"),
    ("Tencent-HY-2.0-Think", "openai", "腾讯"),
]

# (model_name, vendor)
IMAGE_MODELS = [
    ("gemini-2.5-flash-image-preview", "Google"),
    ("gemini-3.1-flash-image-preview", "Google"),
    ("gemini-3-pro-image-preview", "Google"),
    ("gpt-image-1.5", "OpenAI"),
]

CHECK_TIMEOUT = 30
TEXT_PROMPT = "Say hello"
TEXT_MAX_TOKENS = 20
IMAGE_PROMPT = "A cute cat"
IMAGE_SIZE = "1024x1024"
CONCURRENT_TEXT = 5
