# receive_sms_free — Receive SMS Free

- 适配器：未交付（当前网络实测无法访问；按规范不提供假可用实现）
- 站点：https://receive-sms-free.cc
- 接入方式：公开 HTML 页面（开源项目记录的页面结构；本环境未能获取响应）
- 反爬/可用性：普通请求与完整浏览器导航头均返回 Cloudflare HTTP 403；号码和短信入口均未取得可解析响应

## 号码列表

- 请求（开源项目记录）：`GET https://receive-sms-free.cc/Free-USA-Phone-Number/`；国家路径由 `Free-<country>-Phone-Number/` 构成。
- 响应形态（来自 Shelex/free-otp-api 的 Puppeteer 解析规则，非本次抓取）：号码在 `li a[href] > h2 > span`；翻页链接为 `.pagination > li.active + li a`。
- 号码页路径规则（同上游代码记录）：`/<国家路径>/<号码去掉 + 后的数字>/`；USA 号码会补国家码 `1`。
- 解析规则：号码列表须补全国家码并映射 ISO2；当前没有真实响应，不能确认页面的实际号码格式或映射，故不实现解析。

## 短信记录

- 请求（开源项目记录）：访问对应号码页 `https://receive-sms-free.cc/Free-<country>-Phone-Number/<digits>/`。
- 响应结构（来自 SecFathy/otpkit 的 HTML 解析规则，非本次抓取）：`.sms-item` 内含 `.sender-badge`、`.time-text`、`.sms-content`。Shelex/free-otp-api 的另一套解析规则记录 `.casetext > .row`，其中第二、三列分别是相对时间和正文。两套记录不一致，需真实页面响应核实。
- 解析规则：无法从本次网络获取响应，发件人、正文、时间、消息 id、排序和分页均未验证；不实现短信解析。

## 限制与注意

- 上述页面路径与选择器仅是公开 GitHub 项目中的历史/独立实现线索，不代表当前页面仍采用这些结构，也不是已验证的 JSON/AJAX 接口。
- `SecFathy/otpkit` 的公开实现使用站点首页列号码，并尝试 USA、UK、Canada、France 的号码页；它没有记录 JSON API、额外 cookie 或认证要求。此线索不能绕过本环境的 Cloudflare 403。
- 没有可验证的替代镜像/API 响应，因此不交付平台模块或虚构响应 fixture/离线解析测试。待站点可访问并抓取真实响应后，再实现适配器和测试。
- 公开号码及短信为共享隐私数据，不应用于敏感账户。

## 实测记录

- 2027-01-01：curl 请求首页及号码列表候选路径，均返回 HTTP 403（约 6.3 KB Cloudflare 响应），未取得号码。
- 2027-01-01：使用 Chrome 131 浏览器 UA、HTML/XML Accept、英文 Accept-Language、Upgrade-Insecure-Requests 与 Sec-Fetch 导航头请求 USA/UK 列表页及 USA 号码页，均返回 HTTP 403；未取得短信。
- 2027-01-01：另试 `/numbers`、`/api/numbers`、`/country/usa`，均返回 HTTP 403。未发现可用站点 JSON/AJAX 入口或 cookie 流程。
- 2027-01-01：检查公开项目 `Shelex/free-otp-api`（`src/providers/receive-sms-free.cc/handler.ts`）及 `SecFathy/otpkit`（`src/server.py`）；仅找到 HTML 抓取路径/选择器，没有可调用替代 API。实测命令示例：`curl -sS -L -A 'Mozilla/5.0 ... Chrome/131.0.0.0 Safari/537.36' https://receive-sms-free.cc/` → HTTP 403。
