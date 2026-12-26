# loon-toolkit

Loon 插件与分流规则集仓库：China-DNS 插件 + 一套完整的 Loon 分流规则（大厂独立集 + AI 合集 + Proxy 精简/全量 + 国内直连），每周由 GitHub Actions 自动从上游生成更新。

## 分流规则（rules/）

| 文件 | 条数 | 说明 |
| --- | ---: | --- |
| [Lan.list](rules/Lan.list) | 141 | 局域网/私有地址 |
| [Apple.list](rules/Apple.list) | 1120 | Apple 全量（扣 beats 防御域名） |
| [AI-CN.list](rules/AI-CN.list) | 340 | 国内 AI |
| [AI-Global.list](rules/AI-Global.list) | 491 | 国外 AI |
| [YouTube.list](rules/YouTube.list) | 178 | YouTube 独立集 |
| [Google.list](rules/Google.list) | 945 | Google 独立集 |
| [GitHub.list](rules/GitHub.list) | 66 | GitHub 独立集 |
| [Microsoft.list](rules/Microsoft.list) | 690 | Microsoft 独立集 |
| [Telegram.list](rules/Telegram.list) | 33 | Telegram 独立集 |
| [Meta.list](rules/Meta.list) | 559 | Meta 独立集 |
| [X.list](rules/X.list) | 29 | X 独立集 |
| [Netflix.list](rules/Netflix.list) | 24 | Netflix 独立集 |
| [Spotify.list](rules/Spotify.list) | 28 | Spotify 独立集 |
| [Discord.list](rules/Discord.list) | 28 | Discord 独立集 |
| [Steam.list](rules/Steam.list) | 61 | Steam 独立集 |
| [PayPal.list](rules/PayPal.list) | 245 | PayPal 独立集 |
| [Amazon.list](rules/Amazon.list) | 240 | Amazon 独立集 |
| [Cloudflare.list](rules/Cloudflare.list) | 74 | Cloudflare 独立集 |
| [TikTok.list](rules/TikTok.list) | 40 | TikTok 独立集 |
| [Reddit.list](rules/Reddit.list) | 13 | Reddit 独立集 |
| [Wikipedia.list](rules/Wikipedia.list) | 18 | Wikipedia 独立集 |
| [Proxy.list](rules/Proxy.list) | 3952 | 精简版：白名单防误直连盾（非严格余量差集） |
| [ProxyFull.list](rules/ProxyFull.list) | 26181 | 全量版：黑名单模式境外名单 |
| [China.list](rules/China.list) | 9059 | 国内域名全量（已剔除与代理独立集/AI-Global 重叠的同厂域名） |
| [ChinaIPs.list](rules/ChinaIPs.list) | 5404 | 国内 IP 段（聚合，含 IPv6 段 1293 条） |
| [ChinaIPs-IPv4.list](rules/ChinaIPs-IPv4.list) | 4111 | 国内 IP 段（仅 IPv4，供仅 IPv4 客户端用，与 ChinaIPs 二选一） |
| [GeoIP-CN.list](rules/GeoIP-CN.list) | 1 | GEOIP,CN 单条：国内 IP 兜底直连，须放最后（FINAL 前），依赖客户端 geoip 数据库 |

条数为生成时快照，以文件头 `# COUNT:` 为准。

### 两种用法（二选一，Proxy 与 ProxyFull 禁同订）

**白名单模式（推荐）**：国内直连、其余全走代理。订 `Proxy.list`（白名单防误直连盾，非严格余量差集；排在 China 前防境外域名被误判直连），`FINAL` 指向你的代理策略组。漏掉的境外域名落 FINAL 照样走代理。

**黑名单模式**：默认直连、只代理名单内。订 `ProxyFull.list`（全量），`FINAL,DIRECT`。此时仍须订 Lan / Apple / AI-CN / China / ChinaIPs 保证国内与 Apple 直连，它不是真单订。

### 推荐排序（顺序即优先级）

本地覆盖（节点域名、DNS 等）→ Lan（DIRECT）→ Apple（DIRECT）→ AI-CN（DIRECT）→ AI-Global（PROXY）→ 独立集（YouTube 在 Google 前、GitHub 在 Microsoft 前，其余任意）→ Proxy XOR ProxyFull（PROXY）→ China（DIRECT）→ ChinaIPs 或 ChinaIPs-IPv4（DIRECT，二选一；仅 IPv4 客户端用 ChinaIPs-IPv4）→ GeoIP-CN（DIRECT，最后）→ FINAL

注意：独立集必须排在 Proxy 之前（Proxy 保留了少量 order-critical 父后缀）；Apple 建议全直连。同厂统一原则：同一公司的域名不拆分走向（如 Google/Microsoft 的中国接入点域名也随独立集走代理，Apple 全部直连），不设 CN-Access 类接入点直连集。GeoIP-CN 必须放最后：先由域名集定走向，最后才用 GEOIP 兜未命中的国内 IP，避免本地高优先级 GEOIP 抢走解析到国内 IP 的独立集域名。

### 订阅链接

主推 jsDelivr（CDN 分发，避免 GitHub raw 限流/503；缓存最长约 12 小时）：

```
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/<文件名>.list
```

例如 Apple：`https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/rules/Apple.list`

备选 raw（无缓存延迟）：`https://raw.githubusercontent.com/lbj0609/loon-toolkit/main/rules/<文件名>.list`

### 数据源与许可证

独立集/Apple/China 来自 v2fly/domain-list-community（MIT），Proxy/ProxyFull/ChinaIPs 来自 Loyalsoldier（GPL-3.0），AI 来自 VPSDance/ai-proxy-rules（MIT）。`rules/` 生成物按 GPL-3.0 发布，`scripts/` 按 MIT，详见 [NOTICE.md](NOTICE.md)。生成脚本带条数护栏与哨兵校验，失败保留上一版。

## 插件（plugins/）

### 国内及 Apple 域名阿里 DNS

[查看插件配置](plugins/China-DNS.lpx)，将列出的国内服务及 Apple 生态域名交由阿里公共 DNS over HTTPS 解析（`https://223.5.5.5/dns-query`），未命中的域名继续用主配置默认 DNS。覆盖 Apple 生态、中国大陆常见服务与 `.cn` 通配，范围较广、并不穷尽。

安装（Loon 添加插件链接，主推 jsDelivr）：

```
https://cdn.jsdelivr.net/gh/lbj0609/loon-toolkit@main/plugins/China-DNS.lpx
```

备选 raw：`https://raw.githubusercontent.com/lbj0609/loon-toolkit/main/plugins/China-DNS.lpx`

启用后建议结合 Loon 的 DNS / 请求日志验证 iCloud、App Store、推送、地图及常用国内应用。
