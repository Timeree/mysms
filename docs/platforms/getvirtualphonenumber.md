# getvirtualphonenumber — Get Virtual Phone Number

- 适配器：`src/mysms/platforms/getvirtualphonenumber.py`
- 站点：https://getvirtualphonenumber.com
- 接入方式：公开 JSON API（OpenAPI：`/openapi.json`）
- 反爬/可用性：直连 HTTP 200，无需 Cookie

## 号码列表

- 请求：`GET https://getvirtualphonenumber.com/api/v1/numbers?limit=500`
- 响应字段：`number`（E.164）、`country_code`（小写 ISO2，转大写）、`online`（仅取 `true`）、`last_sms`/`added`、`sms_total`、`page`
- 解析：过滤 `online=true`，按号码去重；`updated_at` 取 `last_sms` 或 `added`（UTC ISO 8601）
- 另有 `/api/v1/numbers/used`（离线号码）、`/api/v1/drops`（每日 00:00 UTC 新号）、`/api/v1/countries`

## 短信记录

- 请求：`GET https://getvirtualphonenumber.com/api/v1/sms?number=<E.164>&limit=100`
- 响应：`messages[]`，字段 `service`（服务名，可空）、`from`、`text`、`code`、`received`（UTC ISO 8601）
- 未知号码：HTTP 404 JSON `{"error": "Unknown number ..."}`，适配器返回 `[]`
- 解析：`sender` 取 `service` 或 `from`；按 `received` 倒序
- 站方说明：验证码到达后 30 分钟内完整显示，之后部分打码

## 限制与注意

- 2026-12-31 实测在线号码 32 个（US / CA / GB），每日 00:00 UTC 补充新号
- 只请求第 1 页（limit 100）
- 同一实例请求间隔 ≥0.3s

## 实测记录

- 2027-01-01：`GET /api/v1/numbers?limit=100` → HTTP 200，32 个在线号码
- 2027-01-01：`GET /api/v1/sms?number=%2B17755184015&limit=2` → HTTP 200，2 条短信
- 2027-01-01：`python3 -m unittest discover -s tests -t .` → 全部通过
