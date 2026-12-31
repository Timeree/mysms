# free_sms_receive — Free SMS Receive

- 适配器：`src/mysms/platforms/free_sms_receive.py`
- 站点：https://free-sms-receive.com
- 接入方式：服务端 HTML。
- 反爬/可用性：Python `Session` 默认请求头直连可用，无需登录或执行 JavaScript。

## 号码列表

- 请求：`GET https://free-sms-receive.com/`，跟随 `/phone/<页码>.html` 分页链接，每页只访问一次。
- 在 `.number-boxes-item` 中从 `/message/447311193908.html` 取号码，通过 `flags/united_kingdom.png` 等图标路径映射国家码；无号码更新时间。

## 短信记录

- 请求：`GET https://free-sms-receive.com/message/447311193908.html`
- 读取伪表格的 From / Time / Message 三列，过滤广告行和移动端重复的发件人。按页面显示时间倒序；页面只给出 `12/31/2026, 3:46:30 PM` 一类无时区时间，因此 `received_at` 留空。无消息 ID。
- 未知号码可能返回 HTTP 200 并重定向到列表；这种情况与 HTTP 404 均返回 `[]`。

## 限制与注意

- 站方称短信最多保留 24 小时；刷新时重取收件箱。实例连续请求间隔至少 0.3 秒。
- 部分号码也被其他公开目录转载，跨站结果可能重叠；未发送短信验证投递。

## 实测记录

- 2026-12-31 UTC：`PYTHONPATH=src python3 -c 'from mysms.platforms.free_sms_receive import FreeSmsReceive; p=FreeSmsReceive(); print(len(p.numbers()), len(p.messages("+447311193908")))'` → 列表、分页和收件箱 HTTP 200，163 个号码、10 条短信；样例发送方 `Huawei`、`cashi app`。
- 同一实例查询 `+999999999999999` 返回 `[]`。
