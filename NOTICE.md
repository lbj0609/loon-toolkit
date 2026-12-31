# NOTICE — 数据源与许可证

`rules/` 下规则文件由 `scripts/generate.py` 从下列上游生成，每周自动更新（GitHub Actions），上游 commit SHA 与各文件条数记录于 `rules/VERSION.json`。

| 上游 | 用途 | 许可证 |
| --- | --- | --- |
| [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) | 独立服务集、Apple、China、Lan 域名；Privacy-Guard 的 category-ads 厂商 @ads 子集 | MIT |
| [Loyalsoldier/surge-rules](https://github.com/Loyalsoldier/surge-rules) | Proxy（gfw 精简骨架）、ProxyFull（proxy 全量骨架）、Lan/Telegram IP 段 | GPL-3.0 |
| [Loyalsoldier/geoip](https://github.com/Loyalsoldier/geoip) | ChinaIPs | GPL-3.0 |
| [VPSDance/ai-proxy-rules](https://github.com/VPSDance/ai-proxy-rules) | AI-CN、AI-Global | MIT |
| [fmz200/wool_scripts](https://github.com/fmz200/wool_scripts) | Privacy-Guard 国内 App 埋点候选池（筛取子集） | GPL-3.0 |
| [privacy-protection-tools/anti-AD](https://github.com/privacy-protection-tools/anti-AD) | Privacy-Guard 五系/SDK/崩溃候选池（筛取子集） | MIT |
| [AdguardTeam/AdguardSDNSFilter](https://github.com/AdguardTeam/AdguardSDNSFilter) | Privacy-Guard 国际 Pixel/SDK 候选池（筛取纯域名子集） | GPL-3.0 |

许可证处理（保守口径）：

- `rules/` 生成物整体按 **GPL-3.0** 发布，见 [LICENSE](LICENSE)；每个文件头另标 `# SOURCE:` 与 `# LICENSE:`。
- `scripts/` 生成脚本按 **MIT** 发布，见 [LICENSE-MIT](LICENSE-MIT)。
- `plugins/China-DNS.lpx` 为手写插件，不含上述上游数据。
- `plugins/Privacy-Guard.lpx` 由 `scripts/generate_privacy.py` 从上表四源（v2fly @ads 子集 + fmz200 + anti-AD + AdGuard）按 `rules/privacy-src/` 白名单/排除/补充清单筛取生成，按 **GPL-3.0** 发布；条数与上游 SHA 记录于 `rules/VERSION.json` 的 `privacy_guard` 段。

感谢各上游项目的维护者。
