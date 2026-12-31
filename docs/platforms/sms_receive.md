# sms_receive — SMS-Receive.net

- 适配器：`src/mysms/platforms/sms_receive.py`
- 站点：https://sms-receive.net
- 接入方式：首页 HTML 解析号码目录 + `get_sms_register.php` JSON 接口拉取短信
- 反爬/可用性：直连可用；普通 GET + 浏览器 UA 返回 HTTP 200，无需 Cookie；但公开短信正文已被站点遮挡（见下）

## 号码列表

- 请求：`GET https://sms-receive.net/`
- 响应形态：号码卡片网格，每张卡片含国旗 `alt` 国家名、`+` 国际号码、短信条数；首张卡片链接指向 `./`，因此号码以卡片展示文本为准。
  ```html
  <a href="447428534755-UnitedKingdom" class="bg-white rounded-2xl ...">
    <img src="flags/unitedkingdom-flag.jpg" alt="UnitedKingdom" ...>
    <div class="text-lg font-black text-gray-900 ...">
      +447428534755        </div>
  </a>
  ```
- 解析规则：
  - 匹配 `<a href="..." class="bg-white...">...</a>` 卡片，从 `div.text-lg` 提取 `+<数字>` 作为 E.164 号码。
  - 国家取国旗 `alt` 文本，映射为 ISO2 大写（当前站点有 `Netherlands→NL`、`Finland→FI`、`UnitedKingdom→GB`，另内置常见国家名映射）。
  - 按 `(国家, 号码)` 去重；`updated_at` 留空。

## 短信记录

- 请求：`GET https://sms-receive.net/get_sms_register.php?phone=<号码数字>`
  - 页面另有 `script_register.php?key=<签名>&phone=<号码>&alt_x=<ts>` 初始加载端点，但需从号码页提取一次性签名；公开轮询 JSON 接口可直接使用，未登录即返回全部公开记录元数据。
- 响应形态：JSON 数组，`mesaje_id` 消息 id、`telefon` 发件人、`mesaj` 正文、`data` UTC 时间 `YYYY-MM-DD HH:MM:SS`、`telefon_id` 脱敏接收号码；未知号码返回单条 `{"mesaje_id":"0","telefon":"xxx","mesaj":"no result","data":"xxx"}`。
  ```json
  [{"mesaje_id":6537247,"telefon":"44785751XXXX","mesaj":"####","data":"2026-12-31 17:05:45","telefon_id":"44742853XXXX"}]
  ```
- 解析规则：
  - 解析 JSON 数组；`mesaje_id` 为 0 / `"0"` 或正文为 `no result` 的条目丢弃，无有效条目返回 `[]`。
  - `sender=telefon`，`text=mesaj`（去 HTML 标签并 `html.unescape`），`received_at` 按 UTC 解析 `data` 为 Unix 秒，`id=str(mesaje_id)`。
  - 按 `(received_at, id)` 倒序（新→旧）；同一实例连续请求间隔 ≥0.3s。

## 限制与注意

- **正文遮挡**：当前站点公开接口返回的 `mesaj` 被替换为 `####` 或登录提示 `To view message you need to Login or Sign up`（NL/FI 等）——未登录无法获取真实验证码正文；发送方、时间、消息 id 与号码列表仍为真实公开数据。适配器如实返回平台给出的文本，不伪造内容；需要正文时须注册/登录或使用付费私有号码。
- 首张卡片 `href="./"`，不可用链接路径推导号码，需读展示号码。
- 未知号码接口返回哨兵记录形状而非 HTTP 错误，需按上述规则过滤。
- 站点提供付费私密号 API（`api.php?phone=&key=`）及 OTP 面板，不属于公开免费接码范围，未接入。
- 页面轮询周期约 10 秒，公开号码共享且可能频繁更新。

## 实测记录

- 2027-01-01：`curl -sS -L -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36' https://sms-receive.net/` → HTTP 200（156538 字节），解析出 77 个号码（NL/FI/GB，示例 `+3197058040709` NL、`+447428534755` GB、`+3584573951684` FI）。
- 2027-01-01：`curl ... 'https://sms-receive.net/get_sms_register.php?phone=447428534755'` → HTTP 200 JSON，5 条记录，首条 `telefon=Sumsub, mesaj="####", data="2026-12-31 ..."`；`phone=9999999999` → `[{"mesaje_id":"0",...,"mesaj":"no result",...}]`。
- 2027-01-01：`PYTHONPATH=src python3` 调用 `SmsReceive().numbers()` → 77 个 `Number`；`messages("+447428534755")` → 5 条 `Message`，首条 `sender='Sumsub' text='####' received_at=... id='6537251'`；`messages("+9999999999")` → `[]`。
