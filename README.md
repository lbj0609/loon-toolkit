# loon-toolkit

Loon 分流规则集 + China-DNS / Privacy-Guard 插件，另有同源 sing-box/Hiddify 规则集（`rules/singbox/`）。每周三、周日（北京时间凌晨 2:00）由 GitHub Actions 自动从上游更新。

## 完整配置（可直接复制）

把 `PROXY` 换成你的代理策略组名，整段粘进配置；`[Rule]` 段保留你自己的本地规则（节点域名、DNS 等），再接 `FINAL`。两套二选一，Proxy 与 ProxyFull 禁同订。ChinaIPs-IPv4 供仅 IPv4 客户端，双栈换 `ChinaIPs.list`。

**白名单**（国内直连、其余全代理）：

```ini
[Remote Rule]
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Lan.list, policy=DIRECT, tag=Lan, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Apple.list, policy=DIRECT, tag=Apple, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/AI-CN.list, policy=DIRECT, tag=AI-CN, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/AI-Global.list, policy=PROXY, tag=AI-Global, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/YouTube.list, policy=PROXY, tag=YouTube, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Google.list, policy=PROXY, tag=Google, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/GitHub.list, policy=PROXY, tag=GitHub, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Microsoft.list, policy=PROXY, tag=Microsoft, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Telegram.list, policy=PROXY, tag=Telegram, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Meta.list, policy=PROXY, tag=Meta, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/X.list, policy=PROXY, tag=X, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Netflix.list, policy=PROXY, tag=Netflix, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Spotify.list, policy=PROXY, tag=Spotify, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Discord.list, policy=PROXY, tag=Discord, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Steam.list, policy=PROXY, tag=Steam, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/PayPal.list, policy=PROXY, tag=PayPal, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Amazon.list, policy=PROXY, tag=Amazon, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Cloudflare.list, policy=PROXY, tag=Cloudflare, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/TikTok.list, policy=PROXY, tag=TikTok, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Reddit.list, policy=PROXY, tag=Reddit, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Wikipedia.list, policy=PROXY, tag=Wikipedia, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Proxy.list, policy=PROXY, tag=Proxy, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/China.list, policy=DIRECT, tag=China, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/ChinaIPs-IPv4.list, policy=DIRECT, tag=ChinaIPs-IPv4, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/GeoIP-CN.list, policy=DIRECT, tag=GeoIP-CN, enabled=true

[Rule]
FINAL,PROXY
```

**黑名单**（默认直连、只代理名单内；直连组仍须保留，不是只订 ProxyFull）：

```ini
[Remote Rule]
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Lan.list, policy=DIRECT, tag=Lan, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Apple.list, policy=DIRECT, tag=Apple, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/AI-CN.list, policy=DIRECT, tag=AI-CN, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/AI-Global.list, policy=PROXY, tag=AI-Global, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/YouTube.list, policy=PROXY, tag=YouTube, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Google.list, policy=PROXY, tag=Google, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/GitHub.list, policy=PROXY, tag=GitHub, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Microsoft.list, policy=PROXY, tag=Microsoft, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Telegram.list, policy=PROXY, tag=Telegram, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Meta.list, policy=PROXY, tag=Meta, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/X.list, policy=PROXY, tag=X, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Netflix.list, policy=PROXY, tag=Netflix, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Spotify.list, policy=PROXY, tag=Spotify, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Discord.list, policy=PROXY, tag=Discord, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Steam.list, policy=PROXY, tag=Steam, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/PayPal.list, policy=PROXY, tag=PayPal, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Amazon.list, policy=PROXY, tag=Amazon, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Cloudflare.list, policy=PROXY, tag=Cloudflare, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/TikTok.list, policy=PROXY, tag=TikTok, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Reddit.list, policy=PROXY, tag=Reddit, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Wikipedia.list, policy=PROXY, tag=Wikipedia, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/ProxyFull.list, policy=PROXY, tag=ProxyFull, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/China.list, policy=DIRECT, tag=China, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/ChinaIPs-IPv4.list, policy=DIRECT, tag=ChinaIPs-IPv4, enabled=true
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/GeoIP-CN.list, policy=DIRECT, tag=GeoIP-CN, enabled=true

[Rule]
FINAL,DIRECT
```

排序即优先级：Lan → Apple → AI-CN → AI-Global → 独立集 → Proxy/ProxyFull → China → ChinaIPs-IPv4 → GeoIP-CN → FINAL

- 独立集必须排在 Proxy 前（YouTube 在 Google 前、GitHub 在 Microsoft 前）。
- GeoIP-CN 放最后兜底，避免抢走独立集域名。
- 同厂统一：同一公司的域名不拆走向（如 Google 中国接入点也走代理，Apple 全部直连）。

## 规则一览

条数为生成时快照，以文件头 `# COUNT:` 为准。

| 文件 | 条数 | 说明 |
| --- | ---: | --- |
| [Lan.list](rules/Lan.list) | 141 | 局域网 |
| [Apple.list](rules/Apple.list) | 1121 | Apple 全量 |
| [AI-CN.list](rules/AI-CN.list) | 341 | 国内 AI |
| [AI-Global.list](rules/AI-Global.list) | 497 | 国外 AI |
| [YouTube.list](rules/YouTube.list) | 193 |  |
| [Google.list](rules/Google.list) | 948 |  |
| [GitHub.list](rules/GitHub.list) | 46 |  |
| [Microsoft.list](rules/Microsoft.list) | 691 |  |
| [Telegram.list](rules/Telegram.list) | 34 |  |
| [Meta.list](rules/Meta.list) | 559 |  |
| [X.list](rules/X.list) | 31 |  |
| [Netflix.list](rules/Netflix.list) | 24 |  |
| [Spotify.list](rules/Spotify.list) | 28 |  |
| [Discord.list](rules/Discord.list) | 28 |  |
| [Steam.list](rules/Steam.list) | 61 |  |
| [PayPal.list](rules/PayPal.list) | 245 |  |
| [Amazon.list](rules/Amazon.list) | 240 |  |
| [Cloudflare.list](rules/Cloudflare.list) | 74 |  |
| [TikTok.list](rules/TikTok.list) | 44 |  |
| [Reddit.list](rules/Reddit.list) | 13 |  |
| [Wikipedia.list](rules/Wikipedia.list) | 18 |  |
| [Proxy.list](rules/Proxy.list) | 3991 | 精简版 · 白名单用 |
| [ProxyFull.list](rules/ProxyFull.list) | 26334 | 全量版 · 黑名单用 |
| [China.list](rules/China.list) | 9092 | 国内域名 |
| [ChinaIPs.list](rules/ChinaIPs.list) | 5404 | 国内 IP 段（含 IPv6） |
| [ChinaIPs-IPv4.list](rules/ChinaIPs-IPv4.list) | 4111 | 国内 IP 段（仅 IPv4） |
| [GeoIP-CN.list](rules/GeoIP-CN.list) | 1 | GEOIP,CN 兜底，放最后 |

订阅链接（jsDelivr，缓存最长约 12 小时）：`https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/<文件名>.list`
备选 raw（无缓存延迟）：`https://raw.githubusercontent.com/lbj0609/loon-toolkit/main/rules/<文件名>.list`

## sing-box / Hiddify 规则集

同一批规则的 sing-box rule-set JSON 版（`rules/singbox/<组名>.json`，与上表一一对应，条数相同），随每周三、周日同一次 Actions 更新。Hiddify 等 sing-box 客户端把规则集 URL 指向：

```
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/singbox/<组名>.json
```

顺序与走向同上：Lan、Apple、AI-CN 直连，AI-Global 与各独立集、Proxy 走代理，China、ChinaIPs-IPv4 直连放最后，其余默认代理。GeoIP-CN 无 rule-set 等价物（需 geoip 数据库），不生成，IP 层由 ChinaIPs/ChinaIPs-IPv4 覆盖。

## 插件：China-DNS

国内及 Apple 域名走阿里 DoH（`https://223.5.5.5/dns-query`）解析，其余用主配置默认 DNS。Loon 添加插件链接：

```
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/plugins/China-DNS.lpx
```

## 插件：Privacy-Guard 防隐私收集

域名级 REJECT 大厂与第三方 SDK 的统计/埋点/广告/崩溃上报（腾讯/阿里/京东/美团/字节/百度/网易/微博/爱奇艺/拼多多/通用 SDK/Google/Meta/Amazon/X/Adobe/微软/Apple 归因），407 条。纯 `[Rule]`，无脚本、无 MITM；拦第三方画像，账号内行为拦不了。随每周三、周日同一次 Actions 更新（生成器带条数护栏与哨兵校验，失败保留上一版），禁用插件即回滚。Loon 添加插件链接：

```
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/plugins/Privacy-Guard.lpx
```

## 数据源与许可证

独立集 / Apple / China 来自 [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community)（MIT），Proxy / ProxyFull / ChinaIPs 来自 [Loyalsoldier](https://github.com/Loyalsoldier/surge-rules)（GPL-3.0），AI 来自 [VPSDance/ai-proxy-rules](https://github.com/VPSDance/ai-proxy-rules)（MIT）。Privacy-Guard 来自 v2fly `category-ads` 厂商子集（MIT）、[fmz200/wool_scripts](https://github.com/fmz200/wool_scripts)（GPL-3.0）、[anti-AD](https://github.com/privacy-protection-tools/anti-AD)（MIT）、[AdGuard DNS filter](https://github.com/AdguardTeam/AdguardSDNSFilter)（GPL-3.0）按厂商白名单筛取，策展清单在 `rules/privacy-src/`。`rules/` 生成物按 GPL-3.0 发布，`scripts/` 按 MIT，详见 [NOTICE.md](NOTICE.md)。生成脚本带条数护栏与哨兵校验，失败保留上一版。
