# 架构

```
bin/mysms                    # 仓库内启动脚本（不安装也能跑）
src/mysms/
  cli.py                     # argparse 子命令：numbers / inbox / watch / platforms / telegram / update
  aggregator.py              # 并发调度平台适配器、去重、排序、错误隔离
  models.py                  # Number / Message 统一模型
  http.py                    # urllib Session：Cookie、gzip、浏览器请求头
  util.py                    # 验证码提取、时间格式化
  updater.py                 # Git fast-forward 自更新
  telegram.py                # Telegram auth.sendCode 探测（可选依赖 telethon）
  platforms/
    base.py                  # Platform 抽象基类（含 messages_available 能力标记）
    __init__.py              # 自动发现：导入目录内所有模块，按 Platform.id 注册；导入失败记入 errors
    <id>.py                  # 平台适配器
```

## 数据流

1. `platforms.discover()` 扫描 `mysms.platforms` 包内模块，收集带 `id` 的 `Platform` 子类；
   模块导入失败记入 `errors`，不中断其他适配器。
2. `collect_numbers(platform_ids)` 并发调用每个适配器的 `numbers()`，规范化号码后按 `(platform, number)` 去重，
   按 `(country, number, platform)` 排序；单个平台失败记入 `Failure`，不影响其他平台。
3. `locate(number)` 先汇总号码表，找出列出该号码的平台。
4. `fetch_messages(number, platform_ids)` 并发调用候选平台的 `messages(number)`，按 `id` 或内容去重，按时间倒序。
5. CLI 的 `watch` 以首次结果为基线轮询，输出新短信；`--code` 用 `util.extract_code` 提取验证码后退出。

## 新增平台

1. 在 `src/mysms/platforms/<id>.py` 实现 `Platform` 子类（`id`、`name`、`url`、`countries`、`numbers()`、`messages()`）；
   短信正文不可读的平台设置 `messages_available = False`。
2. 在 `tests/test_<id>.py` 加离线解析测试。
3. 在 `docs/platforms/<id>.md` 记录接入规则与实测记录。

详细规范见 `docs/platforms/README.md`。

## 更新

`mysms update` 仅支持 Git 源码检出（`pip install -e .` 或仓库内 `bin/mysms`）：
检查工作区干净 → `git fetch` 当前分支 upstream（默认 `origin`）→ 比较 ahead/behind →
只有 behind 时执行 `git merge --ff-only`，分叉或本地领先不处理。`--check` 只报告不修改。
