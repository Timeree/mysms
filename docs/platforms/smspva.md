# smspva — SMSPVA

- 适配器：`src/mysms/platforms/smspva.py`
- 站点：https://smspva.com
- 接入方式：服务端 HTML；仅接入公开免费区域。
- 反爬/可用性：Python `Session` 默认请求头直连可用，无需登录或执行 JavaScript。

## 号码列表

- 请求：`GET https://smspva.com/free-phone-numbers`
- 响应：`#fn-list` 中的 `.fn-row[data-code]`，包括被界面预览折叠的 `hidden` 行。
- 从 `/free-phone-numbers/poland/48889818964` 取得号码和收件箱路径；国家读 `data-code="PL"`；`time[datetime]` 有带时区的最后一条短信时间时作为更新时间。

## 短信记录

- 请求：`GET https://smspva.com/free-phone-numbers/poland/48889818964`
- `#fn-messages` 的 `article.fn-message` 中，`strong` 是发件人，`p` 是正文，`time[datetime]` 提供带时区的接收时间；转为 Unix 秒并倒序。无公开消息 ID。
- 过滤 `.fn-blocked` 站方提示，不把它当短信；号码未列出或已撤下时返回 `[]`。

## 限制与注意

- 每次只取公开页实际提供的近期消息；刷新时重取 HTML。免费目录会轮换，不代表私有号库存。实例连续请求间隔至少 0.3 秒。

## 实测记录

- 2026-12-31 UTC：`PYTHONPATH=src python3 -c 'from mysms.platforms.smspva import SmsPva; p=SmsPva(); print(len(p.numbers()), len(p.messages("+48889818964")))'` → 两页 HTTP 200，52 个号码、16 条短信；样例发送方 `SMARTpozycz`，Unix 时间 `1798737285`。
