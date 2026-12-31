# receivesmsonline — Receive SMS Online

- 适配器：`src/mysms/platforms/receivesmsonline.py`
- 站点：https://www.receivesmsonline.net
- 接入方式：HTML 解析（首页号码表 + 号码页短信表）
- 反爬/可用性：直连可用，普通浏览器 UA 即可；裸域 `receivesmsonline.net` 301 到 `https://www.receivesmsonline.net/`。

## 号码列表

- 请求：`GET https://www.receivesmsonline.net/`
- 响应形态：`<table class="ntable">` 中每行包含国旗图片、号码链接与总消息数。截断样例：

```html
<tr>
  <td><img src="https://www.receivesmsonline.net/images/ca.png" title="Canada" alt="Canada"></td>
  <td><a href="https://www.receivesmsonline.net/receive-sms-online-17786537487.html">+17786537487</a></td>
  <td>(<b>Canada</b> - Received <span style="color: #72a4f7;">1614</span> messages in total.)</td>
</tr>
```

- 解析规则：扫描含 `receive-sms-online-<digits>.html` 链接的 `<tr>`，号码取 E.164；国家取图片文件名 `/images/<flag>.png`（`ca`→CA、`uk`→GB、`usa`→US），并以 `title` 兜底；按号码去重。当前首页共 9 个号码（CA 3、GB 2、US 4）。

## 短信记录

- 请求：`GET https://www.receivesmsonline.net/receive-sms-online-<digits>.html`（`<digits>` 为 E.164 去掉 `+`）
- 响应形态：号码页先输出 `<h3>FREE <country> SMS - Number +<digits></h3>`，随后是 `From Number / Time / Message` 三列表格；页面广告会把 60 条消息拆成两个 `<table>`。截断样例：

```html
<tr><td data-title="From Number">1209436XXXX</td><td data-title="Time">6 minutes ago</td><td style="word-wrap: break-word;" data-title="Message">Use 914 257 to verify your Instagram account.</td></tr>
<tr><td data-title="From Number">1443627XXXX</td><td data-title="Time">2 hours ago</td><td style="word-wrap: break-word;" data-title="Message">[TikTok] ... If this<br />
wasn&#38;#39;t you, check your TikTok inbox for details. </td></tr>
```

- 解析规则：
  - 只解析带 `data-title="From Number" / "Time" / "Message"` 的 `<tr>`，页面上两个消息表都会收集。
  - `sender` 取 `From Number` 原文（站点显示为掩码，如 `1209436XXXX`）。
  - 正文将 `<br />` 转为换行，去标签，并递归解码 HTML 实体（兼容站点双重/多重转义），保留原文空白与换行。
  - 时间全部是相对时间（`N minute(s)/hour(s)/day(s) ago`、`just now`），按请求时刻换算为近似 Unix 秒；排序按时间倒序（新→旧），相同时间保持页面顺序。
  - 站点未提供消息 id，`id` 留空。
  - 号码不存在时页面会重定向到首页（无 `Number +<digits>` 与消息行），返回 `[]`；HTTP 404 同样返回 `[]`。
- 主动限速：同一实例两次请求间隔 ≥0.3s。

## 限制与注意

- 时间戳只有相对时间，精度取决于页面更新时间，只适合近似排序与展示。
- 页面每页最多展示约 60 条消息（两个表各约 30 条），无分页参数；不能回溯更早历史。
- 发件人已被站点掩码，不能还原完整号码；文本中偶有站点自身编码损坏的乱码，按响应原文保留。
- 未知号码请求会跟随 302 到首页，需通过页面标题号码校验避免把首页当作短信页。

## 实测记录

- 2027-01-01：`curl -L --compressed -A '<Chrome UA>' https://www.receivesmsonline.net/` → HTTP 200，解析出 9 个号码。
- 2027-01-01：`PYTHONPATH=src python3 -c "from mysms.platforms.receivesmsonline import Receivesmsonline; p=Receivesmsonline(); print(len(p.numbers()), len(p.messages('+17786537487')))"` → `numbers()` 9 个（CA/GB/US），`messages('+17786537487')` 60 条，首条为 `1201701XXXX / [qichacha]Your verification code is 736554`，未知号码 `+19999999999` 返回 `[]`。
- 离线测试：`tests/test_receivesmsonline.py` 使用真实首页与号码页裁剪片段作为 fixture，覆盖号码解析、去重、短信解析、实体/换行解码、相对时间换算与离线适配器流程。
