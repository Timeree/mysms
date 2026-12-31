# sms_man — SMS-MAN

- 适配器：未实现；当前环境无法实测公开免费号码及短信，按接入契约不提供假可用适配器。
- 站点：https://sms-man.com/free-numbers
- 接入方式：公开免费号码网页；官方公开资料还列出 Telegram 频道 `https://t.me/s/smsnam`。付费 API 和需登录功能不在范围内。
- 反爬/可用性：本环境裸请求和完整常见浏览器请求头均遭 Cloudflare 403；未取得可解析的实时免费号码或短信。

## 号码列表

- 请求：`GET https://sms-man.com/free-numbers`；另试 `https://www.sms-man.com/free-numbers`、`https://sms-man.com/en/free-numbers`、`https://sms-man.com/free-numbers/usa`。
- 响应形态：本环境均未取得页面正文；主站响应 `403`，带 `server: cloudflare`、`cf-mitigated: challenge`。
- 解析规则：未能从实时响应确认 DOM/API 结构，因此不定义解析逻辑。
- 搜索索引可见该站免费页和地区子页的示例信息，但页面内容不可作为当前可用号码，也不作为适配器 fixture。

## 短信记录

- 请求：未能访问免费号码页面，也未确认公开、免登录的短信数据端点。
- 解析规则：未实测到短信正文、时间或消息 id，不实现解析。
- 站点公开资料描述免费号码短信为公开可见；此描述不足以确认当前短信接口可访问。

## 限制与注意

- 官方 `https://sms-man.com/api` / compatible API 属于需 API key 的付费/账户功能，明确排除，不调用。
- Telegram 公开频道页面 `https://t.me/s/smsnam` 在当前环境连接失败；搜索索引展示的帖子/号码是历史信息，不能证明入口当前可用。
- `https://sms-man.com/llms-full.txt` 和 `https://sms-man.com/robots.txt` 可直接读取，但它们是说明/规则文本，不包含可验证的实时免费收件箱数据。
- 在取得可重复访问的免登录实时入口及真实响应前，不实现 `Platform`，不添加离线测试 fixture。

## 实测记录

- 2027-01-01：Python `urllib` 浏览器 UA 请求站点首页及 `/free`、`/free-numbers`、`/virtual-numbers`、`/sms-receive`、`/number` → 均 HTTP 403。
- 2027-01-01：`curl` 请求 `https://sms-man.com/free-numbers`，带 Chrome UA、Accept、Accept-Language、Referer 和 Sec-Fetch 头 → HTTP/2 403；响应明确为 Cloudflare challenge（`cf-mitigated: challenge`）。
- 2027-01-01：Python `urllib` 带浏览器 UA 请求 `www.sms-man.com/free-numbers`、`/en/free-numbers`、`/free-numbers/usa` → 均 HTTP 403。
- 2027-01-01：Python `urllib` 请求 `https://t.me/s/smsnam` → 连接失败（`Network is unreachable`）。搜索索引存在频道公开内容，但不是本次实时抓取结果。
- 2027-01-01：`https://sms-man.com/llms-full.txt` 返回 HTTP 200，但内容为文档而非实时号码/短信；`https://sms-man.com/robots.txt` 返回 HTTP 200。
- 结论：没有实测出可用的免费号码/短信入口，没有号码或短信样例；适配器与测试未交付，避免误报可用性。
