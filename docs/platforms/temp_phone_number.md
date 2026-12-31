# temp_phone_number — Temp Phone Number

- 适配器：暂不提供；目标站点当前无法取得 HTTP 响应。
- 站点：https://temp-phone-number.com
- 接入方式：未能确认；无可验证的公开号码/SMS接口。
- 反爬/可用性：DNS 可解析，TCP/TLS 可建立，但 HTTP 请求被服务器直接断开；系统 CA 验证另报 issuer 缺失。不能据此读取页面或确认服务接口。

## 号码列表

- 请求：`GET https://temp-phone-number.com/`
- 响应形态：无 HTTP 响应（curl 报 `Empty reply from server`），无可解析的号码列表。
- 解析规则：未确认。

## 短信记录

- 请求：未确认；没有可访问页面或公开接口线索。
- 解析规则：未确认。

## 限制与注意

- DNS 在本次探测中解析到 `162.4.84.215`。HTTPS TLS 握手成功，证书 CN 为 `temp-phone-number.com`，Let's Encrypt YE1；本环境的 curl 报 issuer 无法验证。TLS 后 HTTP/1.1 GET 收到空响应，不能判断这是站点故障还是网络侧策略。
- 搜索到的 `temp-number.com` 是另一个域名/服务，公开文档指向需账户和 Bearer API key 的付费号码 API；不能作为本站的镜像或免费公开入口。搜索还出现 Apify 上的 temp-number scraper，但不是本站直连入口且没有可验证的免费公共 API。未发现可确认的迁移域名或镜像。

## 实测记录

- 2027-01-01：`getaddrinfo(temp-phone-number.com:443)` → `162.4.84.215`；`curl -k -v --http1.1 --max-time 15 https://temp-phone-number.com/` → TLS 1.3 成功，随后 `Empty reply from server`，无 HTTP 状态、号码或短信样例。`webfetch` 同样无法获取页面。
- 因没有可抓取的真实响应，不交付适配器或伪造离线 fixture。后续需在可取得有效站点响应后重新确认其页面/API。
