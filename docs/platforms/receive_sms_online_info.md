# receive_sms_online_info — Receive-SMS-online.info

- 适配器：`src/mysms/platforms/receive_sms_online_info.py`
- 站点：https://receive-sms-online.info
- 接入方式：首页 HTML 解析号码列表 + `get_sms_register.php` JSON 接口解析短信
- 反爬/可用性：直连可用（HTTP 200，Cloudflare 前置但无挑战，无需 Cookie）；短信 JSON 接口必须带同源 `Referer`，否则返回 `[]`

## 号码列表

- 请求：`GET https://receive-sms-online.info/`
  - 浏览器 UA 即可（`mysms.http.Session` 默认头可用），无需 Cookie
- 响应形态：每张号码卡片含国旗图片、国家名、号码链接（同一链接出现两次：号码与 `Open Messages`），截断样例：

```html
<img src="flags/netherlands-flag.jpg" alt="Netherlands" ...>
<span ...>Netherlands</span>
<a href="3197058027578-Netherlands" ...>
    +3197058027578                    </a>
...
<a href="3197058027578-Netherlands" ...>
    Open Messages
</a>
```

- 解析规则：
  - 匹配 `<a href="<纯数字>-<国家名>"...>` 且锚文本为 `+数字` 的主链接；重复出现按号码去重
  - `number` = `normalize_number(展示号码)`，E.164
  - `country` = 链接后缀国家名映射 ISO2：`Netherlands→NL`、`UnitedKingdom→GB`、`Finland→FI`（映射表另含站方声明支持的其他国家 slug）
  - 首页无更新时间字段，`updated_at` 留空；`SMS: N` 计数不映射到统一模型
  - 返回当前公开全部号码（2026-12-31 实测 49 个：NL 19、GB 19、FI 11）

## 短信记录

- 请求：`GET https://receive-sms-online.info/get_sms_register.php?phone=<纯数字号码>&alt_x=<Unix 秒>`
  - 必带 header：`Referer: https://receive-sms-online.info/`
  - 可选 header：`X-Alt-Data: <Unix 秒>`、`X-Requested-With: XMLHttpRequest`
  - 不带 `Referer` 会返回 `[]`，因此 `Session.text` 统一附带
- 响应形态：JSON 数组，字段 `mesaje_id`、`telefon`（发件人）、`mesaj`（HTML 片段）、`data`（UTC `YYYY-MM-DD HH:MM:SS`）、`telefon_id`（脱敏号码）。截断样例：

```json
[{"mesaje_id":"34669749","telefon":"CARREFOUR",
  "mesaj":"To view message you need to <a href=\"login.php\" ...>Login<\/a> or <a href=\"register_private.php\" ...>Sign up<\/a>",
  "data":"2026-12-31 12:10:14","telefon_id":"319705802XXXX"}]
```

- 解析规则：
  - `sender` = `telefon`；`id` = `mesaje_id`
  - `text` = 去除 HTML 标签、解码 HTML 实体并压缩空白后的可见文本
  - `received_at` = `data` 按 UTC 解析为 Unix 秒
  - 按 `received_at` / 消息 id 降序（新→旧），按 `mesaje_id` 去重；忽略 `telefon_id`（脱敏）
  - 未知号码返回哨兵 `[{"mesaje_id":"0","telefon":"xxx","mesaj":"no result","data":"xxx",...}]` → 识别后返回 `[]`
  - 响应非数组或非 JSON 抛 `PlatformError`
- 备用入口：号码详情页 `GET /<phone>-<Country>` 内嵌一次性 `key`，再请求 `script_register.php?key=...&phone=...&alt_x=...` 返回同类 HTML 行；非必需，JSON 接口更稳定

## 限制与注意

- **短信正文受保护**：2026-12 起公开页面/接口对所有短信只返回占位文本 `To view message you need to Login or Sign up`（站点需登录/注册查看正文）。适配器仍返回真实发件人、时间、消息 id，`text` 为页面实际展示的占位文本；接入方不能依赖其提取验证码
- 站内 `api.php?phone=...&key=...` 为私有号码 API，需要有效凭据，公开号码不可用
- 首页仅荷兰、英国、芬兰公开号码；页脚提及的 USA/Spain/Romania/France/Germany/Russia 当前未在列表出现
- 同一实例请求间隔 ≥0.3s；站点每 5 秒轮询，建议 `watch` 不要低于此频率

## 实测记录

- 2026-12-31（UTC）：
  - `curl -A '<Chrome UA>' https://receive-sms-online.info/` → HTTP 200，108370 bytes，解析出 49 个号码（NL 19、GB 19、FI 11），样例 `+3197058027578`、`+447723179951`、`+3584573951700`
  - `curl -H 'Referer: https://receive-sms-online.info/' 'https://receive-sms-online.info/get_sms_register.php?phone=3197058027457&alt_x=<ts>'` → HTTP 200，JSON 5 条，样例 `CARREFOUR / 2026-12-31 12:10:14 / id=34669749`（正文为登录占位文本）
  - `curl .../get_sms_register.php?phone=15551234567`（带 Referer）→ HTTP 200，返回 `no result` 哨兵；适配器解析为 `[]`
  - `PYTHONPATH=src python3` 调用适配器 `numbers()` 得 49 个 `Number`；`messages('+3197058027578')` 得 5 条 `Message`（新→旧，含真实发件人/时间/id，正文占位）
  - `python3 -m unittest discover -s tests -t .` 全部通过
- 已知限制：公开短信正文自 2026-12 起被登录墙遮蔽，无法通过公开请求获取真实 SMS 文本
