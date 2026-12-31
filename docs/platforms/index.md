# 平台索引

调研于 2027-01-01。“短信”列 `yes` 表示公开接口能读取可用的短信正文；`no` 表示号码可列但正文被遮挡/需登录/被拦截，
对应 `messages_available = False`。未接入的平台保留调研文档。

## 已接入适配器

| 平台 id | 站点 | 号码（实测） | 短信 | 文档 |
|---|---|---:|---|---|
| anonymsms | asms.ai（原 anonymsms.com） | 2669 | yes | [`anonymsms.md`](anonymsms.md) |
| free_sms_receive | free-sms-receive.com | 163 | yes | [`free_sms_receive.md`](free_sms_receive.md) |
| freephonenum | freephonenum.com | 625 | yes | [`freephonenum.md`](freephonenum.md) |
| onlinesim | onlinesim.io（免费号码） | 85 | yes | [`onlinesim.md`](onlinesim.md) |
| receive_sms_io | receive-sms.io | 126 | yes | [`receive_sms_io.md`](receive_sms_io.md) |
| receivesmsonline | receivesmsonline.net | 9 | yes | [`receivesmsonline.md`](receivesmsonline.md) |
| smspva | smspva.com（免费号码） | 52 | yes | [`smspva.md`](smspva.md) |
| getvirtualphonenumber | getvirtualphonenumber.com | 32 | yes | [`getvirtualphonenumber.md`](getvirtualphonenumber.md) |
| quackr | quackr.io | 8984 | no（接口被 Turnstile 拦截） | [`quackr.md`](quackr.md) |
| sms24 | sms24.me | 1318 | no（短信页 Cloudflare 403） | [`sms24.md`](sms24.md) |
| receivesms24 | receivesms24.com | 27 | no（仅 App） | [`receivesms24.md`](receivesms24.md) |
| sms_receive | sms-receive.net | 77 | no（正文被替换为 `####`/登录提示） | [`sms_receive.md`](sms_receive.md) |
| receive_sms_online_info | receive-sms-online.info | 49 | no（正文需登录） | [`receive_sms_online_info.md`](receive_sms_online_info.md) |

## 未接入（仅调研）

| 站点 | 状态 | 文档 |
|---|---|---|
| receive-smss.com | Cloudflare 403 | [`receive_smss.md`](receive_smss.md) |
| smstome.com | 匿名页面要求账号 | [`smstome.md`](smstome.md) |
| temp-number.com | Cloudflare 403；官方 API 需私有 key | [`temp_number.md`](temp_number.md) |
| receive-sms-free.cc | Cloudflare 403 | [`receive_sms_free.md`](receive_sms_free.md) |
| sms-online.co | Cloudflare 403 | [`sms_online.md`](sms_online.md) |
| sms-man.com | Cloudflare 403；Telegram 频道不可达 | [`sms_man.md`](sms_man.md) |
| temp-phone-number.com | TLS 后空响应 | [`temp_phone_number.md`](temp_phone_number.md) |
| receive-sms.net | HTTPS 超时 / HTTP 空响应 | [`receive_sms_net.md`](receive_sms_net.md) |

额外发现的候选站点与未接入原因见 [`discovered.md`](discovered.md)。

## 适配器契约

适配器契约、统一模型与文件命名见 [`README.md`](README.md)。
