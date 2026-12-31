# 平台调研与适配器规范

本目录记录每个公开接码平台的接入规则；对应适配器位于 `src/mysms/platforms/<id>.py`。
调研一个平台时，同时产出三份文件，文件名统一用小写下划线 `<id>`：

| 文件 | 内容 |
|---|---|
| `docs/platforms/<id>.md` | 接入规则、请求样例、解析规则、限制与实测结果 |
| `src/mysms/platforms/<id>.py` | 适配器实现，自动发现，无需注册 |
| `tests/test_<id>.py` | 离线解析测试（用抓到的响应做 fixture）；不依赖网络 |

## 统一模型

适配器只返回 `src/mysms/models.py` 的两种对象，字段统一：

- `Number(platform, number, country="", updated_at=None)`
  - `platform`：平台 id，即文件名 / `Platform.id`
  - `number`：E.164，`+` 加纯数字，例如 `+15551234567`
  - `country`：ISO 3166-1 alpha-2 大写，例如 `US`；无法判断时留空
  - `updated_at`：Unix 秒（float），只在此刻可知时填
- `Message(platform, number, sender, text, received_at=None, id="")`
  - `sender`：发件号码或名称，未知留空
  - `text`：短信正文，保留原文；HTML 实体要解码
  - `received_at`：Unix 秒；相对时间（"2 min ago"）可换算成近似时间
  - `id`：平台提供的消息 id；没有就留空，聚合层按内容去重

约束：

- `Platform.numbers()` 返回平台当前公开的全部号码，按国家/号码去重。
- `Platform.messages(number)` 返回该号码的短信，新→旧排序；号码不存在返回 `[]`，不要抛错。
- 短信正文公开不可读（被登录保护、Cloudflare 拦截、App Only）时，在适配器类上设置
  `messages_available = False`（CLI `platforms` 与 `mysms telegram` 会据此过滤）。
- 失败用 `PlatformError("可读原因")`；网络层异常可直接抛出，聚合层会隔离并记录。
- 主动限速：同一实例连续请求之间留 ≥0.3s；`watch` 场景可能每几秒轮询一次。
- `Platform.id`、`name`、`url`、`countries` 类属性必填。
- 只用标准库和 `mysms.http.Session` / `mysms.models` / `mysms.util`；不引入第三方依赖。
- 每个适配器只写自己的三个文件，不改 `registry`、CLI、README、其他适配器或共享文件。

## 调研文档模板

```markdown
# <id> — <平台名称>

- 适配器：`src/mysms/platforms/<id>.py`
- 站点：https://example.com
- 接入方式：JSON API / HTML 解析 / 表单 POST …
- 反爬/可用性：直连可用 / 需 UA / 需 Cookie / Cloudflare 403 …（记录实测状态）

## 号码列表

- 请求：`GET https://example.com/...`（必要的 header / cookie / 参数）
- 响应形态：字段或 HTML 结构（截断样例）
- 解析规则：如何得到号码、国家码、更新时间

## 短信记录

- 请求：同上
- 解析规则：发件人、正文、时间、消息 id、排序、分页/刷新

## 限制与注意

- 缓存时间、限流、号码失效、地区限制、已知坑

## 实测记录

- 2027-01-01：`curl ...` → HTTP 200，解析出 N 个号码、M 条短信
```

## 验证口径

1. `PYTHONPATH=src python3 -c "from mysms.platforms.<id> import ..."` 真实调用一次，记录结果。
2. `python3 -m unittest discover -s tests -t .` 全部通过。
3. 站点在本环境不可达（403 / Cloudflare / 连接失败）时：把实测状态写清楚，不要交付假装可用的适配器；
   可在文档中记录可用的替代入口（镜像、JSON 接口、旧版路径）供后续处理。
