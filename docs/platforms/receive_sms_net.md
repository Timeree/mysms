# receive_sms_net — Receive SMS

- 适配器：暂不提供；目标域名当前无法建立 HTTPS 连接。
- 站点：https://receive-sms.net
- 接入方式：未能确认；无可验证的公开号码/SMS接口。
- 反爬/可用性：DNS 可解析，但 HTTPS 连接超时；HTTP 返回空响应。

## 号码列表

- 请求：`GET https://receive-sms.net/`
- 响应形态：连接超时，无 HTTP 响应；没有可解析的号码列表。
- 解析规则：未确认。

## 短信记录

- 请求：未确认；目标站点页面/API 均不可达。
- 解析规则：未确认。

## 限制与注意

- DNS 在本次探测中解析到 `104.247.81.99`。HTTPS 请求超时，HTTP 请求报 `Empty reply from server`；未能取得 TLS 证书或 HTTP 状态，原因可能是目标端/路由/网络策略，无法进一步区分。
- 搜索发现相似域名 `receive-smss.net`（多一个 `s`），其站点提供付费私有号码 API；公开的共享号码接口要求单独的 partner API key，匿名请求实际返回 HTTP 401 `Invalid or missing API key.`。该域名并非已证实的迁移/镜像，也不能作为无凭证的公开替代入口。
- 搜索结果中的 `receive-sms.com` 也是不同服务，API 需要账户密钥；没有证据表明它是本域名的迁移入口。未发现可确认且免凭证的替代入口。

## 实测记录

- 2027-01-01：`getaddrinfo(receive-sms.net:443)` → `104.247.81.99`；`curl -v --max-time 12 https://receive-sms.net/` → HTTP 状态 `000`，连接超时；`curl --max-time 12 http://receive-sms.net/` → `Empty reply from server`。`webfetch` 无法获取页面。
- 替代候选实测：`curl -k -i --max-time 10 https://receive-smss.net/api/json/free_numbers.php` → HTTP 401，JSON `{"success":false,"error":"Invalid or missing API key."}`。故没有号码/短信样例，且不交付适配器或伪造 fixture。
