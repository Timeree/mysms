from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

from . import __version__
from . import telegram as tg
from .aggregator import Failure, collect_numbers, fetch_messages, locate
from .models import Message, normalize_number
from .platforms import discover
from .telegram import TelegramError
from .updater import UpdateError, update_repo
from .util import extract_code, format_time


def _emit_json(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, indent=2))


def _table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    print("  ".join(header.ljust(widths[index]) for index, header in enumerate(headers)).rstrip())
    for row in rows:
        print("  ".join(cell.ljust(widths[index]) for index, cell in enumerate(row)).rstrip())


def _report_failures(failures: list[Failure]) -> None:
    for failure in failures:
        print(f"! {failure.platform}: {failure.error}", file=sys.stderr)


def _message_key(message: Message) -> str:
    return f"{message.platform}|{message.id or f'{message.received_at}|{message.sender}|{message.text}'}"


def _print_message(message: Message) -> None:
    sender = f"{message.sender}: " if message.sender else ""
    text = " ".join(message.text.split())
    print(f"[{format_time(message.received_at)}] {message.platform}  {sender}{text}")


def cmd_numbers(args: argparse.Namespace) -> int:
    numbers, failures = collect_numbers(args.platform)
    if args.country:
        country = args.country.upper()
        numbers = [item for item in numbers if item.country.upper() == country]
    if args.json:
        _emit_json(
            {
                "numbers": [item.to_dict() for item in numbers],
                "failures": [failure.to_dict() for failure in failures],
            }
        )
    else:
        if numbers:
            _table(
                ["NUMBER", "COUNTRY", "PLATFORM"],
                [[item.number, item.country or "-", item.platform] for item in numbers],
            )
        else:
            print("没有可用号码", file=sys.stderr)
        print(f"{len(numbers)} 个号码，{len({item.platform for item in numbers})} 个平台", file=sys.stderr)
    _report_failures(failures)
    return 1 if failures and not numbers else 0


def cmd_inbox(args: argparse.Namespace) -> int:
    number = normalize_number(args.number)
    if not number:
        print("错误：号码无效", file=sys.stderr)
        return 2
    messages, failures = fetch_messages(number, args.platform)
    if args.limit > 0:
        messages = messages[: args.limit]
    if args.json:
        _emit_json(
            {
                "number": number,
                "messages": [message.to_dict() for message in messages],
                "failures": [failure.to_dict() for failure in failures],
            }
        )
    else:
        for message in messages:
            _print_message(message)
        if not messages:
            print("没有短信", file=sys.stderr)
        _report_failures(failures)
    return 1 if failures and not messages else 0


def cmd_watch(args: argparse.Namespace) -> int:
    number = normalize_number(args.number)
    if not number:
        print("错误：号码无效", file=sys.stderr)
        return 2
    platforms = args.platform
    if not platforms:
        platforms, failures = locate(number)
        _report_failures(failures)
        if not platforms:
            print(f"错误：没有平台列出号码 {number}", file=sys.stderr)
            return 1
    initial, failures = fetch_messages(number, platforms)
    _report_failures(failures)
    seen = {_message_key(message) for message in initial}
    interval = max(0.5, args.interval)
    deadline = None if args.timeout <= 0 else time.monotonic() + args.timeout
    last_failures = ""
    try:
        while deadline is None or time.monotonic() < deadline:
            time.sleep(interval)
            messages, failures = fetch_messages(number, platforms)
            signature = "; ".join(f"{failure.platform}={failure.error}" for failure in failures)
            if signature and signature != last_failures:
                _report_failures(failures)
            last_failures = signature
            for message in reversed(messages):
                key = _message_key(message)
                if key in seen:
                    continue
                seen.add(key)
                if args.code:
                    code = extract_code(message.text)
                    if code:
                        print(code)
                        return 0
                else:
                    _print_message(message)
    except KeyboardInterrupt:
        return 130
    print("等待超时", file=sys.stderr)
    return 1


def cmd_platforms(args: argparse.Namespace) -> int:
    registry, errors = discover()
    entries = sorted(registry.values(), key=lambda cls: cls.id)
    if args.json:
        _emit_json(
            {
                "platforms": [
                    {
                        "id": cls.id,
                        "name": cls.name,
                        "url": cls.url,
                        "countries": list(cls.countries),
                        "messages_available": getattr(cls, "messages_available", True),
                    }
                    for cls in entries
                ],
                "errors": [{"module": name, "error": error} for name, error in sorted(errors.items())],
            }
        )
        return 0
    for name, error in sorted(errors.items()):
        print(f"! {name}: 适配器加载失败：{error}", file=sys.stderr)
    if not entries:
        print("没有已注册的平台适配器", file=sys.stderr)
        return 0
    _table(
        ["ID", "MESSAGES", "NAME", "URL"],
        [[cls.id, "yes" if getattr(cls, "messages_available", True) else "no", cls.name, cls.url] for cls in entries],
    )
    return 0


def cmd_telegram(args: argparse.Namespace) -> int:
    state = Path(args.state).expanduser() if args.state else tg.default_state_path()
    proxies = tg.load_proxies(args.proxy, args.proxy_file)
    api_id = args.api_id or int(os.environ.get("MYSMS_TG_API_ID", tg.DEFAULT_API_ID))
    api_hash = args.api_hash or os.environ.get("MYSMS_TG_API_HASH", tg.DEFAULT_API_HASH)
    candidates = tg.pick_candidates(
        args.count, args.platform, countries=args.country, seed=args.seed, state_path=state
    )
    if not candidates:
        print("没有可测试的新号码", file=sys.stderr)
        return 1

    def on_result(record: dict[str, Any]) -> None:
        if args.json:
            return
        if record.get("code_type"):
            status = record["code_type"]
            if "received" in record:
                status += f" 收到短信={record['received']}"
        else:
            status = record.get("error", "未知")
        print(f"{record['platform']}  {record['number']}  {status}", flush=True)

    outcome = asyncio.run(
        tg.probe(
            candidates=candidates,
            proxies=proxies,
            api_id=api_id,
            api_hash=api_hash,
            interval=args.interval,
            wait=args.wait,
            poll=args.poll,
            state_path=state,
            on_result=on_result,
        )
    )
    if args.json:
        _emit_json(outcome.results)
    else:
        counts: dict[str, int] = {}
        for record in outcome.results:
            label = record.get("code_type") or record.get("error", "未知").split(":", 1)[0]
            counts[label] = counts.get(label, 0) + 1
        print(f"测试 {len(outcome.results)} 个号码，结果写入 {state}")
        for label, amount in sorted(counts.items()):
            print(f"  {label}: {amount}")
    if outcome.stopped:
        print(f"提前停止：{outcome.stopped}", file=sys.stderr)
    return 0


def cmd_update(args: argparse.Namespace) -> int:
    out = update_repo(remote=args.remote, check=args.check, timeout=args.timeout)
    if args.json:
        _emit_json(out)
        return 0
    origin = f"{out['remote']}/{out['remote_branch']}"
    if out.get("updated"):
        print(f"已更新至 {origin} {out['after'][:7]}（{len(out['commits'])} 个提交）")
        for line in out["commits"]:
            print(f"  {line}")
    elif out["state"] == "diverged":
        print(f"已分叉：本地领先 {out['ahead']} 个提交，落后 {out['behind']} 个提交")
    elif out["behind"]:
        print(f"可更新：落后 {origin} {out['behind']} 个提交")
    elif out["ahead"]:
        print(f"无需更新：本地领先 {origin} {out['ahead']} 个提交")
    else:
        print(f"已是最新：{origin} {out['remote_head'][:7]}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mysms", description="聚合公开免费接码平台的临时号码与短信。")
    parser.add_argument("--version", action="version", version=f"mysms {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="<command>")

    command = sub.add_parser("numbers", help="汇总各平台的公开号码")
    command.add_argument("-p", "--platform", action="append", metavar="ID", help="只查指定平台，可重复")
    command.add_argument("--country", metavar="CC", help="按国家代码过滤，例如 US")
    command.add_argument("--json", action="store_true")
    command.set_defaults(handler=cmd_numbers)

    command = sub.add_parser("inbox", help="拉取指定号码的短信")
    command.add_argument("number")
    command.add_argument("-p", "--platform", action="append", metavar="ID")
    command.add_argument("--limit", type=int, default=0, metavar="N")
    command.add_argument("--json", action="store_true")
    command.set_defaults(handler=cmd_inbox)

    command = sub.add_parser("watch", help="轮询号码的新短信")
    command.add_argument("number")
    command.add_argument("-p", "--platform", action="append", metavar="ID")
    command.add_argument("--interval", type=float, default=5.0, metavar="SEC")
    command.add_argument("--timeout", type=float, default=300.0, metavar="SEC", help="0 表示不超时")
    command.add_argument("--code", action="store_true", help="只输出新短信中的验证码，找到即退出")
    command.set_defaults(handler=cmd_watch)

    command = sub.add_parser("platforms", help="列出平台适配器")
    command.add_argument("--json", action="store_true")
    command.set_defaults(handler=cmd_platforms)

    command = sub.add_parser("telegram", help="向随机号码请求 Telegram 登录验证码并检查短信")
    command.add_argument("--count", type=int, default=10, metavar="N")
    command.add_argument("-p", "--platform", action="append", metavar="ID", help="只从指定平台抽号，可重复")
    command.add_argument("--country", action="append", metavar="CC", help="只抽指定国家码的号码，可重复")
    command.add_argument("--seed", type=int, metavar="N")
    command.add_argument("--proxy", action="append", metavar="URL", help="socks5://host:port，可重复；也可用 MYSMS_TG_PROXY")
    command.add_argument("--proxy-file", metavar="FILE")
    command.add_argument("--interval", type=float, default=3.0, metavar="SEC")
    command.add_argument("--wait", type=float, default=45.0, metavar="SEC", help="发送后等待短信的秒数")
    command.add_argument("--poll", type=float, default=4.0, metavar="SEC")
    command.add_argument("--state", metavar="FILE", help="结果 JSONL 路径")
    command.add_argument("--api-id", type=int)
    command.add_argument("--api-hash")
    command.add_argument("--json", action="store_true")
    command.set_defaults(handler=cmd_telegram)

    command = sub.add_parser("update", help="从 Git 拉取更新")
    command.add_argument("remote", nargs="?", help="远程名，默认 upstream 或 origin")
    command.add_argument("--check", action="store_true", help="只检查，不更新")
    command.add_argument("--timeout", type=float, default=120.0, metavar="SEC")
    command.add_argument("--json", action="store_true")
    command.set_defaults(handler=cmd_update)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    try:
        return handler(args)
    except (ValueError, LookupError, UpdateError, TelegramError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
