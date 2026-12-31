# receive_smss — Receive-SMSS

- 适配器：未实现（当前环境无法取得站点数据）
- 站点：https://receive-smss.com
- 接入方式：历史开源抓取器记录为 HTML 页面解析；未发现可实测的 JSON/AJAX API
- 反爬/可用性：实测 Cloudflare challenge（HTTP 403，`cf-mitigated: challenge`）

## 号码列表

- 请求：`GET https://receive-smss.com/`；使用 Chrome 131 UA、常见 HTML/JSON `Accept` 与 `Accept-Language: en-US,en;q=0.9`
- 响应形态：本次得到 Cloudflare challenge HTML（`Just a moment...`），无号码数据
- 解析规则：不可确定。历史开源项目 `filippofinke/sms-apis` 曾以 HTML 中 `+` 开头的数字匹配号码，但不能视作当前页面结构或可用接口

## 短信记录

- 请求：历史开源项目 `filippofinke/sms-apis` 记录 `GET https://receive-smss.com/sms/{号码去掉+}/`；开源项目 `ekkis/sms-receive` 也记录过从号码页解析短信。两者均为历史实现，本次未能成功读取
- 本次实测：`/sms/12015471451` 返回 Cloudflare HTTP 403，无短信样例
- 解析规则：当前无法确认；不基于历史示例构造 fixture 或适配器

## 限制与注意

- 主页、短信路径及 WordPress REST 根路径均被 Cloudflare challenge 拦截；未获得可复用 cookie，也没有确认无需浏览器验证的站点自有 JSON/AJAX 入口。
- 检索到的第三方代码仅提供旧版页面抓取线索，不能证明当前端点仍可用；不把其描述的 `__cfduid` 当作现行必需 cookie。
- 当前不提供平台适配器和离线解析测试：没有真实响应可作为 fixture，提供可用实现会造成虚假可用性。待取得站点允许访问的真实响应后再实现。

## 实测记录

- 2027-01-01：带 Chrome 131 UA、`Accept`、`Accept-Language` 请求 `GET /` → HTTP 403，`server: cloudflare`、`cf-mitigated: challenge`，响应为 Cloudflare `Just a moment...` 页面；号码 0、短信 0。
- 2027-01-01：同样请求 `GET /sms/12015471451`、`GET /sms/+12015471451`、`GET /wp-json/` → 均 HTTP 403。没有可验证的号码/短信入口。
