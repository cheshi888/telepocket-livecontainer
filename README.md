# TelePocket + OxideTerm AI + Andarium + HGhubX LiveContainer 源

在 LiveContainer 里添加源（Sources/源 → 添加）：

```
https://raw.githubusercontent.com/cheshi888/telepocket-livecontainer/main/source.json
```

添加后在源里直接安装/更新，不用每次下载传输 IPA。
AltStore/SideStore 同样可用这个源地址。

## 源里有什么

- **TelePocket**：Telegram 私有频道网盘，与电脑版 Tele2Drive 数据互通。
  首次使用需在 App 内填一次自己的 api_id/api_hash（my.telegram.org 申请），之后手机号+验证码登录。
- **OxideTerm AI**：自制 Fork（移植电脑版 OxideSens AI，自然语言 SSH 管理服务器），
  IPA 指向自制仓 [cheshi888/oxideterm-ai](https://github.com/cheshi888/oxideterm-ai) 的 Release，
  Fork 自 AnalyseDeCircuit/OxideTerm-mobile，感谢原作者，非官方版。
  GitHub Actions 每 6 小时自动同步官方最新版到 `source.json`，有新版在 LiveContainer 源里直接更新，不锁版本。
- **Andarium Root / Andarium Root Lite**：iOS 上跑带 Magisk Root 的 Android 17 虚拟机，
  IPA 直接指向官方 [TotallyNotSantaKlaus/Andarium-Root-IPA](https://github.com/TotallyNotSantaKlaus/Andarium-Root-IPA) 的 Release（包约 1.5GB，iOS 17+，需 JIT）。
- **HGhubX（原版）**：跨平台短剧客户端官方 iOS 版，IPA 直接指向官方 [zxsos/HGhubX](https://github.com/zxsos/HGhubX) 的 Release。
- **HGhubX Multi（多源修改版）**：自制 Fork（TVBox XML/JSON + txt/m3u 直播 + m3u8 + HPP 插件 + 测活聚合），
  IPA 指向自制仓 [cheshi888/hghubx-multi](https://github.com/cheshi888/hghubx-multi) 的 Release，感谢原作者 zxsos，非官方版。
  原版与 Multi 包名不同、并存可同时安装；Andarium 与两个 HGhubX 同样由 GitHub Actions 每 6 小时自动同步最新版，不锁版本。
