# smstome — SMSToMe

- 适配器：暂未实现；站点当前未向匿名访问者公开号码与短信数据
- 站点：https://smstome.com
- 接入方式：公开页面 HTML（当前国家页要求登录）
- 反爬/可用性：请求结果不一致；首页 urllib 请求可读，curl 国家页返回 403；即使成功读取国家页，号码区也明确要求免费账号

## 号码列表

- 请求：`GET https://smstome.com/`，首页提供 `/country/<slug>` 国家路径；实测国家页 `GET https://smstome.com/country/united-kingdom`
- 响应形态：首页 HTML 含国家卡片（例如 `United Kingdom`、`+44`、`/country/united-kingdom`）。国家页含 `.cp-locked`，内容为 “United Kingdom numbers require a free account to access. Sign in or create an account to view them.”
- 解析规则：目前无匿名可用的号码条目，不能构造 `Number`。

## 短信记录

- 请求：未找到可匿名访问的号码详情页或短信入口；国家页未提供公开号码链接或短信数据。
- 解析规则：没有可用响应样例，不能构造 `Message`。页面说明需点击号码的 “View Messages”，但号码本身被登录墙隐藏。

## 限制与注意

- 登录墙是页面明确呈现的产品限制，不能仅靠公开页面解析绕过。当前没有实现适配器，避免交付一个看似可用但始终返回空数据或伪造数据的实现。
- 匿名访问需进一步研究合法登录流程及其许可后，才能确认号码列表、消息端点及所需会话状态。
- 首页列出的国家：英国、瑞典、芬兰、比利时、荷兰、斯洛文尼亚、波兰；该列表不代表匿名可获取号码。

## 实测记录

- 2027-01-01：`curl -sS -L -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' -o /tmp/opencode/smstome-curl.html -w 'HTTP %{http_code} bytes=%{size_download} final=%{url_effective}\\n' https://smstome.com/country/united-kingdom` → HTTP 403，5661 bytes。
- 2027-01-01：Python `urllib` 使用 Chrome 131 UA 请求 `https://smstome.com/` → HTTP 200，75584 bytes；可解析出国家路径。
- 2027-01-01：Python `urllib` 使用 Chrome 131 UA 和首页 Referer 请求 `https://smstome.com/country/united-kingdom` → HTTP 200，69878 bytes；页面号码区为登录墙，无号码或短信样例。
- 结论：页面入口确实可达，但当前匿名环境没有可用号码/短信数据。未实测或猜测 JSON/AJAX 接口，未实现适配器和离线解析测试。
