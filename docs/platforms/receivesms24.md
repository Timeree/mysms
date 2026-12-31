# receivesms24 — Receive SMS 24

- 适配器：`src/mysms/platforms/receivesms24.py`
- 站点：https://receivesms24.com（镜像 `https://app.receivesms24.com` 同构）
- 接入方式：HTML 解析（Livewire 渲染的号码卡片）
- 反爬/可用性：号码列表直连可用（HTTP 200）；**网页端不提供可公开访问的短信列表**。当前 27 个有效号码全部标记 `App Only Phone Number`，旧号码页面的 `Messages >` 入口（`/number/<id>/messages`）实测 302 重定向到首页。

## 号码列表

- 请求：`GET https://receivesms24.com/numbers`
- 响应形态：Laravel Livewire 渲染的卡片列表，每张卡片包含国旗 class、号码、消息总数、`/number/<id>` 链接；过期号码带 `Expired` 标记。截断样例：

```html
<div wire:id="I6mAK0k5RgQ0AEVI6SqO" ... class="relative  bg-white  border border-gray-300 shadow mb-2">
  <div class="absolute left-0 top-0">
    <span class="flag-icon flag-icon-us text-3xl opacity-75 "></span>
  </div>
  <div class="text-center py-6">
    <span class="font-bold text-2xl">
      +14434642635
    </span>
  </div>
  ...
  <a href="https://receivesms24.com/number/824">...</a>
</div>
```

- 解析规则：用正则按卡片提取 `flag-icon-<xx>`、`+<digits>` 与 `/number/<id>`；跳过卡片内含 `Expired` 的条目；国家码取国旗后缀大写（当前均为 `US`）；按号码去重。实测 `/numbers` 共 556 张卡片，其中 529 张带 `Expired`，过滤后返回 27 个有效号码（全部为 US）。

## 短信记录

- 请求路径：先用号码在 `/numbers` 中映射到内部 `<id>`，再请求：
  - `GET https://receivesms24.com/number/<id>`（检测页面状态）
  - `GET https://receivesms24.com/number/<id>/messages`（理论上的短信入口）
- 响应形态与实测：
  - 有效号码页面包含 `App Only Phone Number`，只提供 Google Play App 下载链接，无短信内容。
  - 过期/旧公开号码页面有 `Messages >` 链接指向 `/number/<id>/messages`，但该路径实测返回 `302 Location: https://receivesms24.com`，最终落到首页 `Available Phone Numbers`，没有任何短信行。
  - 替代入口探测：`app.receivesms24.com` 页面相同（同样 App Only/重定向）；`lite.receivesms24.com/sms_receive/numbers` 只显示掩码号码（如 `+1743XXXXXXX`），`agreement` 页面也不含公开消息；接口 `/api/...`、`/number/<id>/sms` 等均 404。未找到无需 App 的公开短信接口。
- 适配器行为：
  - `numbers()` 返回 `/numbers` 中过滤掉 `Expired` 后的有效号码（统一 `Number`）。
  - `messages(number)`：号码不在有效列表中返回 `[]`；有效号码页面命中 `App Only Phone Number` 时抛出 `PlatformError("receivesms24: ... 为 App Only 号码，短信仅在 Android App 内可见")`；若未来出现公开号码但 `/messages` 仍重定向到首页，则抛出 `PlatformError("... 重定向到首页，未提供短信列表")`。不返回伪造或空短信列表。

## 限制与注意

- 当前无法通过网页公开获取任何短信内容，只有号码列表可用；短信需 Android App，且 App 接口未公开。
- `/numbers` 包含大量过期卡片，必须过滤 `Expired`，否则会混入 529 个不可用号码。
- Livewire 卡片含大段 `wire:initial-data`，解析只依赖稳定可见字段（国旗、号码、`/number/<id>`）。
- 同一实例请求间隔 ≥0.3s；号码卡片列表实例内缓存 60s，供 `messages()` 解析 id 复用。

## 实测记录

- 2027-01-01：`curl -L --compressed -A '<Chrome UA>' https://receivesms24.com/numbers` → HTTP 200（约 1.29 MB），556 张卡片，过滤 529 张 `Expired` 后 27 个有效号码（全部 US）。
- 2027-01-01：`curl -L --compressed -A '<Chrome UA>' https://receivesms24.com/number/824` → HTTP 200，页面含 `App Only Phone Number`；`/number/824/messages` → HTTP 302 到首页。
- 2027-01-01：`curl -L --compressed -A '<Chrome UA>' https://receivesms24.com/number/708/messages` → HTTP 302 到首页，无短信表。
- 2027-01-01：`PYTHONPATH=src python3` → `Receivesms24().numbers()` 返回 27 个 `Number`；`messages('+14434642635')` 抛出上述 `PlatformError`，`messages('+19999999999')` 返回 `[]`。
- 离线测试：`tests/test_receivesms24.py` 使用真实 `/numbers` 卡片、App Only 号码页、公开号码页与重定向首页裁剪片段作为 fixture，覆盖有效/过期号码解析与去重、未知号码、App Only 与重定向错误路径。
