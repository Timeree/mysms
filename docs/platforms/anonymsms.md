# anonymsms — AnonymSMS

- 适配器：`src/mysms/platforms/anonymsms.py`
- 站点：https://anonymsms.com（301 跳转至 https://asms.ai）
- 接入方式：sitemap XML + HTML 解析
- 反爬/可用性：直连可用（Cloudflare 边缘，但未触发挑战页）

## 号码列表

- 请求：`GET https://asms.ai/sitemaps/numbers.xml`（入口 `https://asms.ai/sitemap.xml`）
- 响应形态：标准 sitemap，2669 条 `<url>`，每条：

```xml
<url><loc>https://asms.ai/number/447723117822</loc><lastmod>2026-12-31T17:06:33.351Z</lastmod><changefreq>daily</changefreq><priority>0.4</priority></url>
```

- 解析规则：
  - 从 `<loc>` 提取数字部分，转 E.164（`+` + 数字）；按号码去重。
  - `updated_at` 取 `<lastmod>`（UTC ISO 8601）转 Unix 秒。
  - 国家码按号首国际区号推断：`358→FI`、`386→SI`、`44→GB`、`31→NL`、`33→FR`、`32→BE`；未知留空。

## 短信记录

- 请求：`GET https://asms.ai/number/<digits>`（第 1 页，最新 10 条；站点旧页路径 `/number/<digits>/page/<n>`）
- 响应形态：服务端渲染的 React 页面，每条短信一个卡片：

```html
<div class="ring-gradient rounded-2xl bg-white/[0.03] p-5">
  <div class="flex items-center justify-between text-xs text-zinc-500">
    <a ... href="/tiktok">TikTok</a><time dateTime="2026-12-30T23:29:04.590Z">...</time>
  </div>
  <p class="mt-2 text-[15px] leading-relaxed text-zinc-200">[#][TikTok] 642570 is your verification code ...</p>
</div>
```

- 解析规则：
  - 发件人取卡片头部的 `<a>` 或 `<span>` 文本；正文取 `<p>` 文本，`html.unescape` 解码。
  - 时间取 `<time dateTime>` 的 ISO 8601 转 Unix 秒；按时间倒序返回，`id` 留空。
  - 未知号码 HTTP 404 返回 `[]`；其他 HTTP 错误抛 `PlatformError`。

## 限制与注意

- 适配器只取第 1 页（最新 10 条）短信，避免 `watch` 轮询时逐页抓取；更早记录需访问站点分页。
- 号码列表仅包含 sitemap 当前收录的 2669 个号码；`updated_at` 来自 sitemap `lastmod`。
- 站点已由 anonymsms.com 迁移为 asms.ai，请求实际发往 asms.ai；旧 API（`api.anonymsms.com`）需要付费 Bearer key，未使用。
- 同一实例请求间隔 ≥0.3s。

## 实测记录

- 2027-01-01：`curl -A <browser UA> https://asms.ai/sitemaps/numbers.xml` → HTTP 200，414203 字节、2669 条号码。
- 2027-01-01：`PYTHONPATH=src python3 -c "...AnonymSMS().numbers()..."` → 2669 个号码，国家 `['BE','FI','FR','GB','NL','SI']`，样例 `+447454405900`。
- 2027-01-01：`AnonymSMS().messages("+447723159173")` → 10 条短信，首条 `Etsy: Your Etsy verification code is: 728164...`；未知号码 `+10000000000` → `[]`。
- 2027-01-01：`python3 -m unittest discover -s tests -t .` → 全部通过。
