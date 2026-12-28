# TelePocket + OxideTerm LiveContainer 源

在 LiveContainer 里添加源（Sources/源 → 添加）：

```
https://raw.githubusercontent.com/cheshi888/telepocket-livecontainer/main/source.json
```

添加后在源里直接安装/更新，不用每次下载传输 IPA。
AltStore/SideStore 同样可用这个源地址。

## 源里有什么

- **TelePocket**：Telegram 私有频道网盘，与电脑版 Tele2Drive 数据互通。
  首次使用需在 App 内填一次自己的 api_id/api_hash（my.telegram.org 申请），之后手机号+验证码登录。
- **OxideTerm**：OxideTerm Mobile 官方 iOS 版（SSH / Mosh / Telnet / BLE 串口 / SFTP / 端口转发 / 云同步），
  IPA 直接指向官方 [AnalyseDeCircuit/OxideTerm-mobile](https://github.com/AnalyseDeCircuit/OxideTerm-mobile) 的 Release。
  GitHub Actions 每 6 小时自动同步官方最新版到 `source.json`，有新版在 LiveContainer 源里直接更新，不锁版本。
