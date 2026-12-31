# 新增公开免费接码平台调研

探测时间：2026-12-31 UTC。用 `websearch` / `webfetch` 找到站点及开源来源，用仓库 `Session` 直接 GET 公开目录和样本收件箱。**可用**指本环境能读取站方公开展示的号码与短信，不代表已验证运营商实时投递；未发送测试短信，未采集私有收件箱。

## 已接入

| 站点 | 结果 | 文档 |
|---|---|---|
| [smspva.com](https://smspva.com/free-phone-numbers) | HTTP 200，52 个号码，样本 16 条短信（已滤除站方提示） | [`smspva`](smspva.md) |
| [receive-sms.io](https://receive-sms.io/) | HTTP 200，126 个号码，样本 6 条短信 | [`receive_sms_io`](receive_sms_io.md) |
| [free-sms-receive.com](https://free-sms-receive.com/) | HTTP 200，163 个号码，样本 10 条短信 | [`free_sms_receive`](free_sms_receive.md) |

## 其余候选

| 站点 | 未接入原因 |
|---|---|
| [receive-smss.live](https://receive-smss.live/sms) | 搜索及网页抓取工具可见目录和收件箱，但运行环境直连两页均 HTTP 403。 |
| [receivesms.co](https://receivesms.co/)、[getfreesmsnumber.com](https://getfreesmsnumber.com/)、[esimplus.me](https://esimplus.me/free-phone-number) | 直连 HTTP 403，未验证完整链路。 |
| [receivesms.me](https://receivesms.me/) | HTTP 200 为域名过期停放页，无号码目录。 |
| [smsreceivefree.com](https://smsreceivefree.com/) | 本环境 DNS 解析失败。 |
| [temp-sms.org](https://temp-sms.org/) | 号码和收件箱可读，但样本正文大量重复「This number was stolen from Temp-SMS.org」的变体，相对时间不同的多条记录也呈现相同 UTC 时间；未确认是可用短信源。 |
| [smscove.com](https://smscove.com/) | 目录和收件箱 HTTP 200，但抽样美国号码位于 `555-01xx` 保留示例号段，未确认真实投递。 |
| [smsdock.net](https://smsdock.net/) | HTTP 200，国家页和收件箱可读；首页页脚明确把展示数据描述为演示用途，未接入。 |
| [receive-sms.app](https://receive-sms.app/numbers) | 目录与收件箱 HTTP 200，样本明确标注由已分配站点 `temp-number.com` 提供，未作为独立号码源接入。 |
| [freetext.live](https://freetext.live/) | 目录和详情 HTTP 200；样本服务器 HTML 有最近活动但未见完整短信列表，未验证可读链路。 |
| [getvirtualphonenumber.com](https://getvirtualphonenumber.com/free-numbers) | 目录、子目录与样本收件箱均 HTTP 200；站方对 30 分钟前的验证码脱敏。已满足本轮 3 个交付名额，留作候补。 |
| [receive-sms.cc](https://receive-sms.cc/) | 首页 HTTP 200；未核验收件箱，不计作可用。 |

## 发现来源

- [Mtzallqmy/otpbot](https://github.com/Mtzallqmy/otpbot)：列出 `receive-sms.io`、`temp-sms.org`、`free-sms-receive.com` 三个公开号码池来源。
- [jackale2/sms-receiver-pro](https://github.com/jackale2/sms-receiver-pro) 和 [Shelex/free-otp-api](https://github.com/Shelex/free-otp-api)：提供其他站点线索。
- [Aceproulx/temp-numbers](https://github.com/Aceproulx/temp-numbers) 与 [baochouu08/python-receive-sms-online-api](https://github.com/baochouu08/python-receive-sms-online-api)：分别提供 `esimplus.me` 和 `receivesms.me` 线索；运行结果以站点本次响应为准。
