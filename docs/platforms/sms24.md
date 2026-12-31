# sms24 — SMS24.me

- 适配器：`src/mysms/platforms/sms24.py`
- 站点：https://sms24.me
- 接入方式：sitemap XML（号码列表）+ HTML 解析（短信页）
- 反爬/可用性：**部分不可用**。所有 HTML/API 路径（`/en`、`/en/numbers/...`、`/en/countries/...`、`/api/...`）在本环境均被 Cloudflare Managed Challenge（`cf-mitigated: challenge`）拦截，HTTP 403 `Just a moment...`；无头 Chromium 同样 403。仅 `/robots.txt`、`/llms.txt`、`/sitemap*.xml` 返回 200。

## 号码列表

- 请求：`GET https://sms24.me/sitemap-numbers.xml`（HTTP 200 可用）
- 响应形态：标准 sitemap，1318 条 `<url>`（站点 llms.txt 宣称全站约 10600 个号码，sitemap 为可索引子集）：

```xml
<url>
<loc>https://sms24.me/en/numbers/447575363102</loc>
<lastmod>2026-12-25T07:30:09+00:00</lastmod>
</url>
```

- 解析规则：
  - 从 `<loc>` 提取数字部分转 E.164；按号码去重。
  - `updated_at` 取 `<lastmod>` 转 Unix 秒。
  - sitemap 不含国家信息，国家页又被 403 拦截，因此 `country` 留空；`Platform.countries` 取自 `sitemap-countries.xml` 的 53 个 ISO2。

## 短信记录

- 请求（当前环境 403）：`GET https://sms24.me/en/numbers/<digits>`（分页 `/en/numbers/<digits>/<page>`）
- 响应形态：按站点文档与公开解析器（`pyvirtualsms` 等），短信位于 `<dl>` 中：

```html
<dt>2 minutes ago</dt>
<dd data-message-id="m1"><a href="/en/messages/google">From: Google</a><span>G-123456 is your Google verification code.</span></dd>
```

- 解析规则：
  - 发件人取 `<dd>` 内 `<a>` 文本并去掉 `From:` 前缀；正文取 `<span>` 文本（无 `<span>` 时取 `<dd>` 去链接后的文本），`html.unescape` 解码。
  - 时间取前邻 `<dt>` 的相对时间（`2 minutes ago` 等）换算为近似 Unix 秒；按时间倒序返回。
  - `id` 取 `data-message-id`（若有）。
  - 未知号码 HTTP 404 返回 `[]`；其他 HTTP 错误（本环境为 403）抛 `PlatformError`，不伪装成功。

## 限制与注意

- **本环境无法读取短信页**：Cloudflare 挑战拒绝所有页面与猜测的 JSON 接口；`r.jina.ai`、公开 CORS 代理也超时/失败，无可用替代入口。
- 号码列表只覆盖 sitemap 的 1318 个号码，且无国家信息；全量列表/国家需访问被拦截的 HTML 页。
- 离线测试中的短信 fixture 依据站点公开 DOM 结构与开源解析器构造（无法在本环境抓取真实页面）；号码 fixture 为真实 `sitemap-numbers.xml` 响应摘录。
- 同一实例请求间隔 ≥0.3s。

## 实测记录

- 2027-01-01：`curl -A <browser UA> https://sms24.me/en` → HTTP 403（Cloudflare Managed Challenge）；`/en/numbers/447723159173`、`/en/countries/us`、`/api/...` 同为 403。
- 2027-01-01：`curl -A <browser UA> https://sms24.me/sitemap-numbers.xml` → HTTP 200，176490 字节、1318 条号码。
- 2027-01-01：`PYTHONPATH=src python3 -c "...SMS24().numbers()..."` → 1318 个号码，样例 `+447575363102`，`country=""`。
- 2027-01-01：`SMS24().messages("+447575363102")` → `PlatformError: sms24 短信请求失败: HTTP 403 ... Just a moment...`。
- 2027-01-01：`python3 -m unittest discover -s tests -t .` → 全部通过。
