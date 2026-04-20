"""Отправка набора промптов на локальный сервер Ollama и сохранение отчёта.

Требования Лабы 2 :
    1. Поднят сервер Ollama, обслуживающий модель Qwen2.5:0.5B по HTTP.
    2. Отдельный скрипт (curl или requests) шлёт на него запросы.
    3. У всех функций есть docstring-документация.
    4. На выходе — отчёт инференса с двумя столбцами:
       (1) запрос к LLM, (2) ответ LLM.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import requests

from prompts import PROMPTS

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:0.5b"

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"

def query_ollama(
    prompt: str,
    model: str = DEFAULT_MODEL,
    host: str = DEFAULT_HOST,
    timeout: float = 120.0,
) -> str:
    """Отправить один промпт на эндпоинт Ollama ``/api/generate``.

    Аргументы:
        prompt: текстовый запрос к модели.
        model: имя модели в Ollama (должна быть заранее `pull`-нута).
        host: базовый URL сервера Ollama.
        timeout: таймаут HTTP-запроса в секундах.

    Возвращает:
        Текстовый ответ модели (поле ``response`` из json-ответа).

    Исключения:
        requests.RequestException: при сетевой ошибке.
        RuntimeError: при HTTP-ответе с кодом не 2xx.
    """
    url = f"{host.rstrip('/')}/api/generate"
    payload = {"model": model, "prompt": prompt, "stream": False}
    response = requests.post(url, json=payload, timeout=timeout)
    if not response.ok:
        raise RuntimeError(f"Ollama returned HTTP {response.status_code}: {response.text}")
    data = response.json()
    return data.get("response", "").strip()

def run_all(
    prompts: list[str], model: str = DEFAULT_MODEL, host: str = DEFAULT_HOST
) -> list[dict]:
    """Последовательно прогнать список промптов и собрать ответы.

    Аргументы:
        prompts: список строковых запросов.
        model: имя модели в Ollama.
        host: базовый URL сервера Ollama.

    Возвращает:
        Список словарей по одному на каждый промпт; ключи — ``prompt``,
        ``response`` и ``latency_s``. При ошибке добавляется ключ ``error``.
    """
    results: list[dict] = []
    for i, prompt in enumerate(prompts, start=1):
        print(f"[{i}/{len(prompts)}] -> {prompt[:60]!r}")
        t0 = time.time()
        try:
            response = query_ollama(prompt, model=model, host=host)
            error = None
        except Exception as exc:
            response = ""
            error = str(exc)
        latency = time.time() - t0
        record = {
            "prompt": prompt,
            "response": response,
            "latency_s": round(latency, 3),
        }
        if error is not None:
            record["error"] = error
        results.append(record)
        print(f"     <- {len(response)} chars in {latency:.2f}s")
    return results

def save_report(results: list[dict], md_path: Path, csv_path: Path) -> None:
    """Сохранить результаты инференса в виде markdown-таблицы и CSV.

    Аргументы:
        results: список словарей, полученный из :func:`run_all`.
        md_path: путь для markdown-отчёта.
        csv_path: путь для CSV-отчёта.
    """
    md_path.parent.mkdir(parents=True, exist_ok=True)
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["prompt", "response"], extrasaction="ignore"
        )
        writer.writeheader()
        for row in results:
            writer.writerow(row)

    lines: list[str] = []
    lines.append("# Отчёт инференса Qwen2.5:0.5B на ollama-сервере\n")
    lines.append("| Запрос к LLM | Ответ LLM |")
    lines.append("|--------------|-----------|")
    for row in results:
        prompt = _md_cell(row["prompt"])
        response = _md_cell(row["response"]) if row.get("response") else _md_cell(
            row.get("error", "")
        )
        lines.append(f"| {prompt} | {response} |")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[done] wrote {md_path} and {csv_path}")

def _md_cell(text: str) -> str:
    """Экранировать символы, которые ломают ячейку markdown-таблицы."""
    return (
        text.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\n", "<br>")
        .replace("\r", "")
    )

def main() -> int:
    """Точка входа: разобрать аргументы, прогнать промпты, записать отчёт."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument(
        "--md", default=str(REPORTS_DIR / "inference_report.md"), help="markdown out"
    )
    parser.add_argument(
        "--csv", default=str(REPORTS_DIR / "inference_report.csv"), help="csv out"
    )
    args = parser.parse_args()

    print(f"[info] model={args.model} host={args.host} prompts={len(PROMPTS)}")
    results = run_all(PROMPTS, model=args.model, host=args.host)
    save_report(results, Path(args.md), Path(args.csv))

    out_summary = {
        "n_prompts": len(results),
        "n_errors": sum(1 for r in results if r.get("error")),
        "total_latency_s": round(sum(r.get("latency_s", 0.0) for r in results), 3),
    }
    print(json.dumps(out_summary, indent=2, ensure_ascii=False))
    return 0

if __name__ == "__main__":
    sys.exit(main())
