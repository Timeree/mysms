# quackr — Quackr

- 适配器：`src/mysms/platforms/quackr.py`
- 站点：https://quackr.io
- 接入方式：公开 JSON 号码清单；短信 JSON API
- 可用性：号码清单直连 HTTP 200；短信 API 返回 HTTP 403 `Verification failed`，需要站点通过 Cloudflare Turnstile 生成的 token

## 号码列表

- 请求：`GET https://quackr.io/numbers.json?v=e2dbf243af4f`，浏览器 User-Agent，Referer 为站点根地址。
- 响应形态：JSON 数组，元素字段包含 `number`、`locale`、`status`、`added`，也可能有 `provider`。
- 解析规则：只收 `status == "Online"`；号码规范化为 E.164；`locale` 映射 ISO2（`uk`→`GB`、`sw`→`CH`）；毫秒/秒时间戳统一为 Unix 秒；按号码去重。
- 抓取样例：`{"added":"1706812302000","locale":"us","status":"Online","number":"17759802006"}`。

## 短信记录

- 请求：`GET https://quackr.io/api/messages/{digits}?limit=20&timeFilter=86400000`。页面客户端会在请求时附 `x-turnstile-token`，但 token 由 Turnstile 在真实浏览器中签发，标准库适配器无法获取。
- 解析规则：接受 API 成功响应中的 `data.messages` 数组，映射 `sender`、`message`、`timestamp`、`id`；毫秒时间戳转秒，结果新→旧。未知/非法号码返回 `[]`。
- 当前限制：实测裸请求返回 `{"error":"Verification failed"}` / HTTP 403；适配器会抛 `PlatformError`，不将验证失败伪装为空短信列表。页面 SSR 的 “Recent messages from” 只含发件人和相对时间，不含正文，未当作短信记录使用。

## 限制与注意

- 同一实例请求之间至少间隔 0.3 秒。
- 公开号码可能变更或离线；号码清单带版本参数，需随站点版本更新。
- 短信可见性受 Turnstile 验证、地区与站点策略限制。当前环境未能通过短信端点验证，因此不能保证 `messages()` 可用。

## 实测记录

- 2027-01-01：`curl -A 'Mozilla/5.0' -H 'Accept: application/json' 'https://quackr.io/numbers.json?v=e2dbf243af4f'` → HTTP 200，10,681 条（8,984 条在线、1,697 条离线），在线号码去重后 8,984 个。
- 2027-01-01：`curl -A 'Mozilla/5.0' -H 'Accept: application/json' 'https://quackr.io/api/messages/447488949307?limit=20&timeFilter=86400000'` → HTTP 403，`{"error":"Verification failed"}`。
- 浏览器打开 `https://quackr.io/temporary-numbers/united-kingdom/447488949307` 可得到 HTTP 200 页面；SSR 展示最近发件人/相对时间摘要但没有短信正文，客户端 Turnstile 在本环境报错 `600010`，短信列表显示等待状态。
