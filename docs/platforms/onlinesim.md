# onlinesim — OnlineSim

- 适配器：`src/mysms/platforms/onlinesim.py`
- 站点：https://onlinesim.io/
- 接入方式：匿名公开页面提供的 JSON API（不登录、不购买、不使用私有凭据）
- 反爬/可用性：以下页面与 API 在 2027-01-01 从本环境直连均为 HTTP 200；可用性及公开内容会变化。

## 号码列表

- 页面入口：`GET https://onlinesim.io/free_numbers/germany`、`/free_numbers/argentina`、`/free_numbers/usa`，均 HTTP 200。
- 国家索引：`GET https://onlinesim.io/api/v1/free_numbers_content/countries`，HTTP 200；响应含 `response: "1"` 和 `counties` 数组（拼写按原 API），共 132 项，其中 `online` 为真的 29 项。
- 国家号码：`GET https://onlinesim.io/api/v1/free_numbers_content/countries/germany`，HTTP 200；响应含 `numbers`，观测到 24 条，包含已归档号码。
- 解析规则：遍历国家索引中当前 `online` 的国家，再读取对应国家的 `numbers`；过滤归档号码，按国家和号码去重。国家 slug 静态映射为 ISO2，未映射则留空；`country` 是拨号国家码，`locale` 是国家名称。`data_humans` 未明确表示更新时间，因此不填 `updated_at`。
- API 号码样例（仅用于说明字段，不代表可用性）：`full_number: "4917689833702"`，本地号 `number: "17689833702"`。规范化为 E.164 时加 `+`，国家为 `DE`。

## 短信记录

- 请求：`GET https://onlinesim.io/api/v1/free_numbers_content/countries/germany/4917689833702`；HTTP 200，响应的 `messages.data` 为短信记录数组。`?page=2` 也返回 HTTP 200。
- 解析规则：核对 `my_number` 与目标号码（含区号或本地格式），从 `in_number` 取发件人，解码 `text` 中的 HTML 实体，将 `created_at` 转为 Unix 秒，保留 `id` 并按时间倒序。文档和离线 fixture 不保留真实短信正文或验证码。
- 对已知公开号码读取第一页；未知号码返回空列表。API 的未知号码响应虽为 HTTP 200，但内容形如 `BAD_NUMBER:4910000000000`，应识别为号码不存在，而非短信内容。

## 限制与注意

- 仅覆盖匿名可访问的公开免费号码与短信；不涉及账户、付费号码或其他需授权功能。
- 国家在线状态和号码列表会变动。API 国家索引总数不是当前可用国家数；只纳入标记在线的国家。
- 同一适配器实例连续请求间隔至少 0.3 秒；连接错误重试一次，HTTP 错误和解析失败不重试。读取短信时复用同一实例的在线国家索引；`numbers()` 重新获取索引。短信只取第一页，后续页及历史完整性不作保证。
- 仅将已识别的未知号码映射为空列表；其他 HTTP、响应格式或解析错误应保留为可见错误，不能静默吞掉。
- 公开号码可能被多人使用，短信内容可能包含敏感信息。使用者应自行遵守平台条款及适用法律，不要把真实验证码或短信正文写入日志、测试样例或文档。

## 实测记录

- 2027-01-01：`https://onlinesim.io/` 及 `/free_numbers/germany`、`/free_numbers/argentina`、`/free_numbers/usa` → HTTP 200。
- 2027-01-01：国家索引 API → HTTP 200，`response: "1"`，`counties` 132 项，在线 29 项。
- 2027-01-01：德国号码 API → HTTP 200，`numbers` 24 条（含归档项）；号码详情第一页及 `?page=2` → HTTP 200，均有 `messages.data`。
- 2027-01-01：未知德国号码详情 → HTTP 200，返回 `BAD_NUMBER:4910000000000`。
- 2027-01-01：`PYTHONPATH=src python3 -c "from mysms.platforms.onlinesim import OnlineSim; p = OnlineSim(); print(len(p.messages('+4917689833757')), len(p.messages('+4910000000000')))"` → 正常号码 10 条（已核对时间倒序），未知号码 0 条。首次全量拉取时，塞浦路斯接口连接被关闭；该端点随后的 `curl` 返回 HTTP 200。
- 2027-01-01：`PYTHONPATH=src python3 -c "from mysms.http import Session; from mysms.platforms.onlinesim import OnlineSim; p = OnlineSim(Session(timeout=7)); ns = p.numbers(); print(len(ns), len({n.country for n in ns}), len(p.messages('+4917689833757')), len(p.messages('+4910000000000')))"` → `85 29 10 0`。
