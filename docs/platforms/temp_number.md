# temp_number — Temp Number

- 适配器：未实现（站点不可作为免费公共接码源）
- 站点：https://temp-number.com
- 接入方式：公开页面抓取不可用；官方 REST API 是需账号 API key 的私有号码租赁 API
- 反爬/可用性：站点页面直连 HTTP 403；官方 API 未认证时 HTTP 401。FAQ 明确禁止对网站进行 scraping/crawling/自动化访问。

## 号码列表

- 公共页面尝试：`GET https://temp-number.com/`、`/numbers`、`/temporary-numbers`、`/from/platform/github`，均返回 HTTP 403；`/robots.txt` 与 `/sitemap.xml` 也返回 HTTP 403。浏览器 UA、Accept 与 Accept-Language 不能绕过。
- 官方 API：`GET https://api.temp-number.com/v1/inventory`（可带 `country_code`），要求 `Authorization: Bearer <TEMP_NUMBER_API_KEY>` 与 `Accept: application/json`；本环境无凭证，实测 HTTP 401。API 文档位于 `https://temp-number.com/developers`，OpenAPI JSON `https://api.temp-number.com/api.json` 可匿名读取（HTTP 200）。
- API 返回的是租用/购买私有号码库存，不是公开免费接码号码；不能用于此聚合器的公共号码列表。
- 解析规则：未实现。没有可合法、匿名访问的号码列表响应可供解析。

## 短信记录

- 官方 API 文档列出 `GET /v1/receive-sms` 与 `GET /v1/numbers/{id}/sms`，用于读取账号拥有的号码短信，均需 Bearer API key。匿名请求 API 时 HTTP 401。
- 页面抓取亦被站点条款禁止；没有可合法匿名访问的公共短信入口。
- 解析规则：未实现。不得将私有租赁 API 当作公共免费平台接入。

## 限制与注意

- 站点 FAQ 表示自助 API/MCP 只服務私有租赁号码，网站抓取禁止，自动化请求可能导致 IP 永久封禁。
- 未交付适配器：无匿名公开数据可解析，占位适配器只会每次产生失败记录；如后续改为支持私有号码，应作为独立产品语义接入。

## 实测记录

- 2027-01-01：Python `urllib` 使用 Chrome 131 UA、浏览器 Accept 与 Accept-Language 请求站点首页、号码路径、robots 与 sitemap → 全部 HTTP 403。
- 2027-01-01：`GET https://api.temp-number.com/v1/inventory` 与 `/v1/pricing`（无 Authorization）→ HTTP 401；`GET https://api.temp-number.com/api.json` → HTTP 200，确认官方 API 的认证及私有号码用途。
- 结果：未抓取到公开号码或短信样例；平台不可作为免费公共接码源接入。
