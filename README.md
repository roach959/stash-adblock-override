# Stash CN Adblock Override

自动合并 [`fmz200/wool_scripts`](https://github.com/fmz200/wool_scripts) 的以下 2 个 Stash 覆写，并修复上游自动转换产生的重复 YAML 键（`category`）问题：

- `blockAds.stoverride`（淘宝/京东/美团/小红书/B站/知乎/微信/微博等主流国内 App 去广告，上游已将原独立 `weibo.stoverride` 合入其中）
- `blockHTTPDNS.stoverride`（屏蔽 HTTPDNS 防止绕过规则）

每日通过 GitHub Actions 自动同步并校验 YAML 合法性。本仓库仅包含公开去广告规则，不含任何个人代理配置或密钥。

## Stash 一键安装

- **一键跳转安装**：https://link.stash.ws/install-override/raw.githubusercontent.com/roach959/stash-adblock-override/main/cn_adblock.stoverride
- **原始 URL**：`https://raw.githubusercontent.com/roach959/stash-adblock-override/main/cn_adblock.stoverride`
