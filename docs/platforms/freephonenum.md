# freephonenum — FreePhoneNum

- 适配器：`src/mysms/platforms/freephonenum.py`
- 站点：https://freephonenum.com
- 接入方式：HTML 解析（号码目录页 + 号码详情页）
- 反爬/可用性：直连可用；Cloudflare 站点但普通 GET + 浏览器 UA 返回 HTTP 200，无需 Cookie/签名

## 号码列表

- 请求：`GET https://freephonenum.com/receive-sms`
- 响应形态：按国家分组的卡片，每张卡片内为号码链接，同一号码可能重复出现；实际目录自称 630 条，含重复与异常长号码。
  ```html
  <div class="card p-5 mb-4" id="c-canada">
    <h2 class="text-lg font-bold mb-3">Canada <span class="text-muted font-normal text-sm">(8 numbers)</span></h2>
    <div class="flex flex-wrap gap-2 numgrid">
      <a href="/ca/receive-sms/2012673475" title="Receive SMS on 2012673475 (Canada)">2012673475</a>
    </div>
  </div>
  ```
- 解析规则：
  - 正则提取所有 `href="/<前缀>/receive-sms/<本地号码>"`。
  - 前缀映射到 ISO2 与国家拨号码：`be/bg→BE +32`、`ca→CA +1`、`ee→EE +372`、`es→ES +34`、`gb→GB +44`、`lv→LV +371`、`nz→NZ +64`、`pl/po→PL +48`、`pr→PR +1`、`ro→RO +40`、`se→SE +46`、`us→US +1`、`za→ZA +27`。
  - 号码 = `+` + 拨号码 + 本地号码，按 `(国家, 号码)` 去重；超过 E.164 15 位数字的异常条目（如 `/za/receive-sms/87240508610186`）跳过。
  - 站点未在目录页提供号码更新时间，`updated_at` 留空。

## 短信记录

- 请求：先请求号码目录按 E.164 定位详情页，再 `GET https://freephonenum.com/<前缀>/receive-sms/<本地号码>`；不存在的号码在目录中匹配不到直接返回 `[]`，详情页 404 也返回 `[]`。
- 响应形态：消息列表位于 `#messages`，每条为 `div.msg`，发件人显示为脱敏号码，正文在 `div.js-msgtext`，HTML 实体转义；页内不含时间与消息 id。
  ```html
  <div class="msg" data-service="Other">
    <span class="font-bold text-sm">Sender</span>
    <a href="https://freephonenum.com/receive-sms-from/2743960" class="text-muted text-xs mono">778-721-****</a>
    <div class="text-ink break-words js-msgtext">Your KABU verification code is 2798. valid time: 30 seconds</div>
  </div>
  ```
- 解析规则：
  - 按 `<div class="msg"...>` 切块，块内提取 `receive-sms-from/` 链接文本作为 `sender`，`js-msgtext` 内文本经 `html.unescape` 解码并保留换行作为 `text`。
  - 保持页面顺序（新→旧）；`received_at=None`，`id=""`，由聚合层按内容去重。
  - 同一实例连续请求间隔 ≥0.3s。

## 限制与注意

- 目录页有重复链接与 `bg`/`po` 路径别名，需按规范化号码去重；`/za` 存在一个 16 位异常号码，已过滤。
- 号码页不提供消息时间戳与平台消息 id；相同正文的多条短信会被聚合层按内容合并。
- 发件人为脱敏格式（如 `778-721-****`），站点可能过滤含银行/密码类内容的短信。
- 每次 `messages()` 会先取一次目录页定位详情页，`watch` 场景每次轮询约 2 次请求，注意控制频率。
- 站点为共享公开号码，消息公开可见。

## 实测记录

- 2027-01-01：`curl -sS -L -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' https://freephonenum.com/receive-sms` → HTTP 200（118842 字节），解析出 625 个去重号码（16 个国家/地区前缀，示例 `+32460210041` BE、`+12012673475` CA、`+48732100527` PL、`+18044064234` US）。
- 2027-01-01：`PYTHONPATH=src python3` 调用 `FreePhoneNum().numbers()` → 625 个 `Number`；`messages("+12012673475")` → 19 条 `Message`，首条 `sender='778-721-****' text='Your KABU verification code is 2798. valid time: 30 seconds'`，`received_at=None`；`messages("+19999999999")` → `[]`。
