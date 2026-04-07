"""LLM API Monitor - 主入口

Usage:
    python monitor.py [--type text|image|all] [--model MODEL1 MODEL2 ...]
                      [--timeout SECONDS] [--output DIR]
"""

import argparse
import json
import os
import sys
import time
import concurrent.futures
from dataclasses import dataclass, asdict
from datetime import datetime

import requests


# ========== Config ==========

API_URL = os.environ.get("LLM_API_URL", "http://211.136.118.26:32001")
API_KEY = os.environ.get("LLM_API_KEY", "")
CHECK_TIMEOUT = 30
CONCURRENT_TEXT = 5

TEXT_MODELS = [
    ("claude-haiku-4-5-20251001", "openai", "Anthropic"),
    ("claude-sonnet-4-6", "openai", "Anthropic"),
    ("claude-opus-4-6", "anthropic", "Anthropic"),
    ("DeepSeek-V3.2", "openai", "DeepSeek"),
    ("Doubao-Seed-2.0-Pro", "openai", "ByteDance"),
    ("gemini-3.1-pro-preview", "openai", "Google"),
    ("gemini-3-pro-preview", "openai", "Google"),
    ("gemini-flash-latest", "openai", "Google"),
    ("GLM-4.7", "openai", "Zhipu"),
    ("GLM-5", "openai", "Zhipu"),
    ("gpt-5.2", "openai", "OpenAI"),
    ("gpt-5.3-codex", "openai", "OpenAI"),
    ("gpt-5.4", "openai", "OpenAI"),
    ("Kimi-K2.5", "openai", "Moonshot"),
    ("MiniMax-M2.5", "openai", "MiniMax"),
    ("MiniMax-M2.7", "openai", "MiniMax"),
    ("Qwen3.5-Plus", "openai", "Alibaba"),
    ("Qwen3-Max", "openai", "Alibaba"),
    ("qwen3-vl-plus", "openai", "Alibaba"),
    ("Tencent-HY-2.0-Instruct", "openai", "Tencent"),
    ("Tencent-HY-2.0-Think", "openai", "Tencent"),
]

IMAGE_MODELS = [
    ("gemini-2.5-flash-image-preview", "Google"),
    ("gemini-3.1-flash-image-preview", "Google"),
    ("gemini-3-pro-image-preview", "Google"),
    ("gpt-image-1.5", "OpenAI"),
]


# ========== Data ==========

@dataclass(frozen=True)
class CheckResult:
    model: str
    model_type: str = "text"
    protocol: str = "openai"
    status: str = "ok"
    status_code: int = 0
    response_time_ms: int = 0
    error_message: str = ""
    has_content: bool = False


# ========== Checkers ==========

def check_openai(model: str, timeout: int) -> CheckResult:
    url = f"{API_URL}/v1/chat/completions"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": model, "messages": [{"role": "user", "content": "Say hello"}], "max_tokens": 20}

    start = time.time()
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        elapsed = int((time.time() - start) * 1000)

        if resp.status_code != 200:
            err = ""
            try:
                err = resp.json().get("error", {}).get("message", resp.text[:100])
            except Exception:
                err = resp.text[:100]
            return CheckResult(model=model, status="fail", status_code=resp.status_code, response_time_ms=elapsed, error_message=err)

        data = resp.json()
        content = ""
        try:
            content = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError):
            pass
        return CheckResult(model=model, status="ok", status_code=200, response_time_ms=elapsed, has_content=len(content.strip()) > 0)

    except requests.exceptions.Timeout:
        return CheckResult(model=model, status="timeout", response_time_ms=int((time.time() - start) * 1000))
    except requests.exceptions.RequestException as e:
        return CheckResult(model=model, status="fail", response_time_ms=int((time.time() - start) * 1000), error_message=str(e)[:100])


def check_anthropic(model: str, timeout: int) -> CheckResult:
    url = f"{API_URL}/anthropic/messages"
    headers = {"x-api-key": API_KEY, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}
    payload = {"model": model, "max_tokens": 20, "messages": [{"role": "user", "content": "Say hello"}]}

    start = time.time()
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
        elapsed = int((time.time() - start) * 1000)

        if resp.status_code != 200:
            err = ""
            try:
                err = resp.json().get("error", {}).get("message", resp.text[:100])
            except Exception:
                err = resp.text[:100]
            return CheckResult(model=model, protocol="anthropic", status="fail", status_code=resp.status_code, response_time_ms=elapsed, error_message=err)

        data = resp.json()
        content = ""
        try:
            content = data["content"][0]["text"] or ""
        except (KeyError, IndexError):
            pass
        return CheckResult(model=model, protocol="anthropic", status="ok", status_code=200, response_time_ms=elapsed, has_content=len(content.strip()) > 0)

    except requests.exceptions.Timeout:
        return CheckResult(model=model, protocol="anthropic", status="timeout", response_time_ms=int((time.time() - start) * 1000))
    except requests.exceptions.RequestException as e:
        return CheckResult(model=model, protocol="anthropic", status="fail", response_time_ms=int((time.time() - start) * 1000), error_message=str(e)[:100])


def check_image(model: str) -> CheckResult:
    url = f"{API_URL}/v1/images/generations"
    headers = {"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"}
    payload = {"model": model, "prompt": "A cute cat", "size": "1024x1024", "n": 1}

    start = time.time()
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        elapsed = int((time.time() - start) * 1000)

        if resp.status_code != 200:
            err = ""
            try:
                err = resp.json().get("error", {}).get("message", resp.text[:100])
            except Exception:
                err = resp.text[:100]
            return CheckResult(model=model, model_type="image", status="fail", status_code=resp.status_code, response_time_ms=elapsed, error_message=err)

        data = resp.json()
        has_image = False
        try:
            has_image = bool(data["data"][0].get("url") or data["data"][0].get("b64_json"))
        except (KeyError, IndexError):
            pass
        return CheckResult(model=model, model_type="image", status="ok", status_code=200, response_time_ms=elapsed, has_content=has_image)

    except requests.exceptions.Timeout:
        return CheckResult(model=model, model_type="image", status="timeout", response_time_ms=int((time.time() - start) * 1000))
    except requests.exceptions.RequestException as e:
        return CheckResult(model=model, model_type="image", status="fail", response_time_ms=int((time.time() - start) * 1000), error_message=str(e)[:100])


def check_text_model(item: tuple) -> CheckResult:
    model_name, protocol, vendor = item
    timeout = CHECK_TIMEOUT
    if protocol == "anthropic":
        result = check_anthropic(model_name, timeout)
    else:
        result = check_openai(model_name, timeout)

    if result.status == "ok":
        return result

    # 失败重试一次
    time.sleep(2)
    if protocol == "anthropic":
        return check_anthropic(model_name, timeout)
    return check_openai(model_name, timeout)


# ========== Reporters ==========

def print_results(results: list) -> None:
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ok = sum(1 for r in results if r.status == "ok")
    fail = sum(1 for r in results if r.status == "fail")
    timeout = sum(1 for r in results if r.status == "timeout")

    print(f"\n{'='*60}")
    print(f"  LLM Monitor  {ts}")
    print(f"{'='*60}")
    print(f"  Total: {len(results)} | OK: {ok} | FAIL: {fail} | TIMEOUT: {timeout}")
    print(f"{'='*60}")

    failed = [r for r in results if r.status != "ok"]
    if failed:
        print(f"\n  FAIL:")
        for r in failed:
            code = str(r.status_code) if r.status_code else r.status
            t = f"{r.response_time_ms/1000:.1f}s" if r.response_time_ms else "N/A"
            err = f'  "{r.error_message[:50]}"' if r.error_message else ""
            print(f"    {r.model:<40s} {code:<8s} {t:<8s} {err}")

    succeeded = [r for r in results if r.status == "ok"]
    if succeeded:
        print(f"\n  OK:")
        for r in succeeded:
            t = f"{r.response_time_ms/1000:.1f}s" if r.response_time_ms else "N/A"
            c = "content" if r.has_content else "empty"
            print(f"    {r.model:<40s} {r.status_code:<8d} {t:<8s} {c}")


def save_results(results: list, output_dir: str) -> str:
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")

    ok = sum(1 for r in results if r.status == "ok")
    fail = sum(1 for r in results if r.status == "fail")
    timeout = sum(1 for r in results if r.status == "timeout")
    failed_models = [r.model for r in results if r.status != "ok"]

    report = {
        "timestamp": datetime.now().isoformat(),
        "summary": {"total": len(results), "ok": ok, "fail": fail, "timeout": timeout},
        "failed_models": failed_models,
        "results": [asdict(r) for r in results],
    }

    filepath = os.path.join(output_dir, f"{ts}.json")
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    return filepath


# ========== Main ==========

def main():
    parser = argparse.ArgumentParser(description="LLM API Monitor")
    parser.add_argument("--type", choices=["text", "image", "all"], default="all")
    parser.add_argument("--model", nargs="*", help="指定模型名称")
    parser.add_argument("--timeout", type=int, default=CHECK_TIMEOUT)
    parser.add_argument("--output", default="results")
    args = parser.parse_args()

    text_models = TEXT_MODELS
    image_models = IMAGE_MODELS

    if args.model:
        text_models = [m for m in text_models if m[0] in args.model]
        image_models = [m for m in image_models if m[0] in args.model]

    if args.type == "text":
        image_models = []
    elif args.type == "image":
        text_models = []

    results = []

    # 并发检测文本模型
    if text_models:
        with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENT_TEXT) as pool:
            futures = {pool.submit(check_text_model, m): m for m in text_models}
            for future in concurrent.futures.as_completed(futures):
                results.append(future.result())

    # 串行检测图像模型
    for item in image_models:
        results.append(check_image(item[0]))

    results.sort(key=lambda r: (r.model_type, r.model))

    print_results(results)
    filepath = save_results(results, args.output)
    print(f"\n  Results saved to {filepath}")

    fail_count = sum(1 for r in results if r.status != "ok")
    sys.exit(1 if fail_count > 0 else 0)


if __name__ == "__main__":
    main()
