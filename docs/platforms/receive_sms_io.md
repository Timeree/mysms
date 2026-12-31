# receive_sms_io — Receive SMS IO

- 适配器：`src/mysms/platforms/receive_sms_io.py`
- 站点：https://receive-sms.io
- 接入方式：服务端 HTML。
- 反爬/可用性：Python `Session` 默认请求头直连可用，无需登录或执行 JavaScript。

## 号码列表

- 请求：`GET https://receive-sms.io/`，再依次请求首页公开链接 `/temporary-numbers/<国家>/`。
- 号码链接示例：`/temporary-numbers/usa/12012751602/`。从路径提取号码，按国家 slug 映射 ISO2 并对号码去重；卡片的 `Added` 是上架时间，不作更新时间使用。

## 短信记录

- 请求：`GET https://receive-sms.io/temporary-numbers/usa/12012751602/`
- `.sms-item[data-time]` 的 `data-time` 是 Unix 秒，`[data-title="From"]` 和 `[data-title="Message"]` 分别是发件人与正文；按时间倒序，无公开消息 ID。
- 仅取最新一页（样本为 6 条），用于轮询；历史页有 `?paged=N`，不主动回填。未列出或已撤下时返回 `[]`。

## 限制与注意

- 首次按号码查询需从公开目录解析国家路径；同实例复用列表映射。每个实例连续请求间隔至少 0.3 秒。

## 实测记录

- 2026-12-31 UTC：`PYTHONPATH=src python3 -c 'from mysms.platforms.receive_sms_io import ReceiveSmsIo; p=ReceiveSmsIo(); print(len(p.numbers()), len(p.messages("+12012751602")))'` → 首页、国家页、收件箱 HTTP 200，126 个号码、6 条短信；样例发送方 `DilMil`，Unix 时间 `1798748603`。
- 普通 GET 不存在的 `/temporary-numbers/usa/12010000000/` 返回 HTTP 404。
