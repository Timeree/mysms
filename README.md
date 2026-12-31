# mysms

聚合公开免费接码平台的 CLI：自动收集公开临时号码，拉取对应短信，等待注册验证码。

## 特性

- 平台适配器自动发现，统一为 `Number` / `Message` 模型；平台失效只记入失败列表，不中断其余平台
- 并发汇总各平台公开号码，按国家过滤，输出表格或 JSON
- 拉取指定号码的短信，轮询新短信并提取验证码
- `mysms update` 一键从 Git 更新（fast-forward）

## 安装

Python ≥ 3.10，核心无第三方依赖。仓库内直接运行：

```sh
./bin/mysms --help
```

或安装为可编辑包（`mysms update` 需要 Git 源码检出）：

```sh
pip install -e .
mysms --help
```

## 命令

```sh
mysms numbers                       # 汇总全部平台公开号码
mysms numbers --country US --json   # 按国家过滤，输出 JSON
mysms inbox +15551234567            # 拉取该号码当前短信
mysms watch +15551234567 --code     # 等待新短信中的验证码，找到即退出
mysms platforms                     # 列出已接入的平台适配器
mysms update                        # 从 Git 拉取更新
mysms update --check                # 只检查是否有更新
```

| 命令 | 选项 |
|---|---|
| `numbers` | `-p/--platform ID`（可重复）、`--country CC`、`--json` |
| `inbox <number>` | `-p/--platform ID`、`--limit N`、`--json` |
| `watch <number>` | `-p/--platform ID`、`--interval SEC`（默认 5）、`--timeout SEC`（默认 300，0 为不限）、`--code` |
| `platforms` | `--json` |
| `update [remote]` | `--check`、`--timeout SEC`、`--json` |

`inbox` 不指定平台时先汇总各平台号码表定位该号码；`watch` 只在已定位的平台轮询。
某平台请求失败只进入失败列表，其他平台照常返回。

## 更新

`mysms update` 要求工作区干净，对当前分支的 upstream（默认 `origin`）执行 `git fetch`，
仅在落后时 `git merge --ff-only`；分叉、本地领先、detached HEAD 都会安全退出而不修改工作区。
非 Git 源码安装（普通 `pip install`）无法自动更新，会提示改用源码检出。

## 平台接入

支持平台由 `src/mysms/platforms/` 下的适配器提供，新增规则见
[`docs/platforms/README.md`](docs/platforms/README.md)，平台清单与可用状态见
[`docs/platforms/index.md`](docs/platforms/index.md)，整体架构见
[`docs/architecture.md`](docs/architecture.md)。适配器自动发现，单个模块加载失败只记入错误，不影响其他平台。
