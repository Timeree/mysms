# sms_online — SMS Online

- 适配器：未实现（站点当前不可达，仅调研）
- 站点：https://sms-online.co
- 接入方式：历史公开 Python 项目记录了 HTML 页面路径；当前不能验证其响应
- 反爬/可用性：本环境直连命中 Cloudflare HTTP 403；未找到可实测的 JSON/AJAX 替代入口

## 号码列表

- 请求：`GET https://sms-online.co/receive-free-sms`
- 响应形态：本次请求返回 Cloudflare 403 挑战页，未取得号码列表
- 已知历史入口：GitHub `Emilien-B/receive-sms` 的 `receive_sms/__init__.py` 使用上述路径列号码；该项目未记录号码列表 API，也没有可复用的真实响应 fixture
- 解析规则：不可验证；不实现猜测性解析

## 短信记录

- 请求：历史实现使用 `GET https://sms-online.co/receive-free-sms/<纯数字号码>`，如 `12018577757`
- 响应形态：本次返回 Cloudflare 403；历史开源代码提及 HTML `div.list-item` 与 `list-item-header`，但不是本次抓取响应，不能据此宣称当前可用
- 解析规则：不可验证；不实现猜测性解析

## 限制与注意

- Cloudflare 在请求到达站点应用前拒绝当前环境连接；补充浏览器 UA、Accept 与 Accept-Language 未改变结果。
- 站点的旧版 HTML 标记及 GitHub 项目中的示例号码仅作历史端点线索，不能作为当前运行依据。
- 未交付适配器：站点不可达期间空实现只会每次产生失败记录；取得真实响应后再落地解析并接入自动发现。
- 公共号码及短信可被他人查看，不应用于敏感账号或验证码。

## 实测记录

- 2027-01-01：`curl -sS -D - -o /tmp/opencode/sms-online-root.html https://sms-online.co/`（Chrome 131 UA、Accept、Accept-Language）→ HTTP 403，`server: cloudflare`，`cf-ray: a72adbddeb079bb3-FRA`，无号码。
- 2027-01-01：`curl -sS -L -o /tmp/opencode/sms-online-number.html -w ... https://sms-online.co/receive-free-sms/12018577757`（同一浏览器头）→ HTTP 403，5575 字节挑战页，无短信。
- 2027-01-01：同头请求 `/receive-free-sms` 与 `https://www.sms-online.co/receive-free-sms` → HTTP 403；`cdn.sms-online.co` DNS 无法解析。
- 未找到或实测出可用的站点 JSON/AJAX、镜像或替代 API；因此没有交付伪装可用的号码/短信解析逻辑。
