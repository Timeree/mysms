# Telegram 登录验证码接口与号码实测

## 接口

Telegram 登录验证码走 MTProto 用户 API（Bot API、Gateway API 都不是短信验证码通道）：

```tl
auth.sendCode#a677244f phone_number:string api_id:int api_hash:string settings:CodeSettings = auth.SentCode;
auth.resendCode#cae47523 flags:# phone_number:string phone_code_hash:string reason:flags.0?string = auth.SentCode;
auth.cancelCode#1f040578 phone_number:string phone_code_hash:string = Bool;
```

- `auth.sendCode`：向号码发送登录验证码，无需登录。
- `auth.resendCode`：等待 `timeout` 后按 `next_type` 重发；`next_type` 为空时不可重发。
- `auth.SentCode` 字段：`type`（投递方式）、`phone_code_hash`（后续 `auth.signIn` / `resendCode` 用）、`next_type`、`timeout`。
- `CodeSettings` 标志：`allow_flashcall`、`current_number`、`allow_app_hash`、`allow_missed_call`、`allow_firebase`、`unknown_number`、`logout_tokens`、`token`、`app_sandbox`。
- 官方流程说明：<https://core.telegram.org/api/auth>；方法页：<https://core.telegram.org/method/auth.sendCode>。

### 投递类型（`auth.SentCodeType`）

| 类型 | 含义 |
|---|---|
| `SentCodeTypeSms` / `SmsWord` / `SmsPhrase` | 发短信（数字码 / 单词码 / 短语） |
| `SentCodeTypeApp` | 已注册且存在其他登录会话：验证码作为 Telegram 服务通知发到客户端，**不发短信** |
| `SentCodeTypeCall` / `FlashCall` / `MissedCall` | 语音电话 / 闪信 / 未接来电 |
| `SentCodeTypeFirebaseSms` | 官方移动客户端专用 Firebase 校验后的短信，第三方客户端拿不到 |
| `SentCodeTypeFragmentSms` / `EmailCode` / `SetUpEmailRequired` | Fragment、邮箱等替代通道 |
| `SentCodeTypePaymentRequired` | 官方客户端的高价国家付费流程 |

常见错误：`PhoneNumberInvalidError`（号码无效）、`PhoneNumberBannedError`（号码被封禁）、
`PhoneNumberFloodError`（该号码请求过多）、`FloodWaitError`（该 IP/应用限流，需等待 `seconds` 秒）、
`SendCodeUnavailableError`（resendCode 无可用通道）、`PHONE_NUMBER_APP_SIGNUP_FORBIDDEN`。

### 凭证与网络

- 默认使用 Telegram Desktop 公开的应用凭证：`api_id=2040`，`api_hash=b18441a1ff607e10a989891a5462e627`
  （社区从官方 tdesktop 源码/二进制确认）。可换成自己的 `my.telegram.org` 凭证，通过
  `--api-id/--api-hash` 或环境变量 `MYSMS_TG_API_ID` / `MYSMS_TG_API_HASH` 传入。
- 当前环境（中国大陆网络）直连 Telegram DC（`149.154.167.50` 等）超时，域名解析被污染；
  需要 SOCKS5 / SOCKS4 / HTTP 代理访问。工具支持 `--proxy socks5://host:port`（可重复）、
  `--proxy-file`、`MYSMS_TG_PROXY`（逗号分隔）。
- `auth.sendCode` 对 IP 有频率限制：实测一个全新代理约 7–13 次后出现 `FloodWaitError`，
  冷却从数分钟到 20 小时不等（公开免费代理常已被他人打到长冷却）。工具在连接失败时标记该代理不可用，
  在 `FloodWaitError` 时冷却该代理并切下一个。

## 工具

```sh
pip install -e '.[telegram]'    # 需要 telethon、python-socks[asyncio]
mysms telegram --count 10 --proxy-file proxies.txt
mysms telegram -p onlinesim -p smspva --count 10 --proxy socks5://1.2.3.4:1080 --json
```

| 选项 | 说明 |
|---|---|
| `--count N` | 随机抽取的号码数（默认 10） |
| `-p/--platform ID` | 只从指定平台抽号，可重复；默认取 `messages_available=True` 的平台 |
| `--country CC` | 只抽指定国家码的号码，可重复；避免某平台单一国家占多数 |
| `--seed N` | 随机种子，便于复现抽样 |
| `--proxy` / `--proxy-file` | 代理，可重复 / 每行一个（`host:port`、`socks5://`、`socks4://`、`http://`） |
| `--interval` / `--wait` / `--poll` | 号码间隔、发送后等待短信、轮询间隔（秒） |
| `--state FILE` | 结果 JSONL，默认 `${XDG_STATE_HOME:-~/.local/state}/mysms/telegram.jsonl`，自动跳过已测号码 |
| `--api-id` / `--api-hash` | 覆盖默认凭证 |
| `--json` | 结果数组输出 |

流程：`collect_numbers`（只取 `messages_available=True` 的平台）→ 随机抽样并剔除 state 里测过的号码 →
对每个号码调用 `auth.sendCode`（Telethon `send_code_request`）→ 若返回 `SentCodeTypeSms`，
轮询该号码所在平台的短信列表，识别新短信里含 `telegram` 的消息并提取验证码 → 结果逐条追加到 state。

## 实测结果（2027-01-01）

条件：中国大陆网络 + 公开 SOCKS5/SOCKS4/HTTP 代理轮换，`--interval 1~2s`。
样本：7 个可读短信平台随机抽取 193 个不同号码。

| 结果 | 数量 |
|---|---:|
| `SentCodeTypeApp` | 107 |
| `PhoneNumberBannedError` | 25 |
| `PhoneNumberInvalidError` | 9 |
| `FloodWaitError`（代理被限流，未得到结果） | 21 |
| `ConnectionError` / `IncompleteReadError` / `TimeoutError`（代理故障） | 31 |
| `SentCodeTypeSms`（或 SmsWord / SmsPhrase） | **0** |
| 平台收件箱收到 Telegram 短信 | **0** |

分平台（有效结果）：

| 平台 | App | Banned | Invalid | 限流/连接失败 |
|---|---:|---:|---:|---:|
| freephonenum | 51 | 3 | 5 | 14 |
| free_sms_receive | 16 | 3 | 0 | 7 |
| anonymsms | 15 | 19 | 0 | 0 |
| receive_sms_io | 14 | 0 | 4 | 7 |
| onlinesim | 5 | 0 | 0 | 22 |
| smspva | 5 | 0 | 0 | 2 |
| receivesmsonline | 1 | 0 | 0 | 0 |

### 结论

- 所有成功通过 `auth.sendCode` 校验的公开临时号码，Telegram 一律返回 `SentCodeTypeApp`：
  这些号码已在 Telegram 注册且存在活跃登录会话，验证码只作为 Telegram 应用内通知下发，不会发短信，
  因而任何公开短信收件箱都收不到。
- 另一部分号码被 Telegram 封禁（`PhoneNumberBannedError`）或本身非法（`PhoneNumberInvalidError`）。
- 本轮在这些公开平台当前号码池中，没有找到能通过短信接收 Telegram 登录验证码的号码。
- 要拿到 `SentCodeTypeSms`，需要未在 Telegram 注册（或无活跃会话）的新号码；可过一段时间重跑
  `mysms telegram`，state 会自动跳过测过的号码，只抽查新出现的号码。
