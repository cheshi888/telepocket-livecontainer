#!/usr/bin/env python3
"""把官方 AnalyseDeCircuit/OxideTerm-mobile 最新 Release 的 iOS IPA 同步进 source.json。

不锁版本：每次运行取官方 releases/latest，找 *-ios-*.ipa 资产，
更新（或新增）apps 里的 OxideTerm 条目。已有历史版本保留（最多 20 条），
同版本重复运行不产生改动。由 GitHub Actions 定时运行，也可本地手动跑。
"""
import base64
import json
import os
import re
import sys
import urllib.request

OFFICIAL = "AnalyseDeCircuit/OxideTerm-mobile"
SOURCE_PATH = os.environ.get("SOURCE_JSON", "source.json")
ICON_URL = f"https://raw.githubusercontent.com/{OFFICIAL}/main/assets/branding/app_icon.png"
SCREENSHOT_URL = f"https://raw.githubusercontent.com/{OFFICIAL}/main/docs/screenshots/hero.png"


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "oxideterm-source-sync"},
    )
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def repo_file(path, ref):
    """取官方仓某 tag 下的文本文件，取不到返回空串。"""
    try:
        data = api(f"repos/{OFFICIAL}/contents/{path}?ref={ref}")
        return base64.b64decode(data["content"]).decode("utf-8", "replace")
    except Exception as exc:  # noqa: BLE001 - 兜底用默认值，不阻断同步
        print(f"warn: fetch {path}@{ref} failed: {exc}", file=sys.stderr)
        return ""


def release_notes(body, version):
    """从 Release 说明里摘中文要点做版本描述，摘不到就用通用文案。"""
    bullets = []
    in_zh = False
    for line in (body or "").splitlines():
        line = line.strip()
        if line.startswith("###"):
            in_zh = "中文" in line
            continue
        if in_zh and line.startswith("- "):
            text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line[2:])
            text = text.replace("**", "").replace("`", "").strip()
            text = re.sub(r"\s*#\d+\s*$", "", text)
            if text:
                bullets.append(text)
    notes = "\n".join(f"• {b}" for b in bullets)[:800].strip()
    return notes or f"OxideTerm Mobile 官方 v{version}（SSH / Mosh / Telnet / SFTP / 端口转发 / 云同步）。"


def main():
    release = api(f"repos/{OFFICIAL}/releases/latest")
    tag = release["tag_name"]
    version = tag.lstrip("vV")
    ipa = None
    for asset in release.get("assets", []):
        name = asset["name"].lower()
        if name.endswith(".ipa") and "ios" in name:
            ipa = asset
            break
    if ipa is None:  # 兜底：任意 .ipa
        for asset in release.get("assets", []):
            if asset["name"].lower().endswith(".ipa"):
                ipa = asset
                break
    if ipa is None:
        print(f"error: {tag} 没有 iOS IPA 资产", file=sys.stderr)
        return 1

    # build 号 / bundle id / 最低系统：从该 tag 的工程文件读，读不到用兜底值
    pubspec = repo_file("pubspec.yaml", tag)
    m = re.search(r"^version:\s*\S+\+(\d+)", pubspec, re.M)
    build = m.group(1) if m else re.sub(r"\D", "", version) or "1"

    pbxproj = repo_file("ios/Runner.xcodeproj/project.pbxproj", tag)
    bundle_id = "com.oxideterm.oxidetermMobile"
    for cand in re.findall(r"PRODUCT_BUNDLE_IDENTIFIER\s*=\s*([\w.]+);", pbxproj):
        if "Tests" not in cand:
            bundle_id = cand
            break
    m = re.search(r"IPHONEOS_DEPLOYMENT_TARGET\s*=\s*([\d.]+);", pbxproj)
    min_os = m.group(1) if m else "15.0"
    if "." not in min_os:
        min_os += ".0"

    entry = {
        "version": version,
        "buildVersion": build,
        "date": (release.get("published_at") or "")[:10],
        "downloadURL": ipa["browser_download_url"],
        "size": ipa["size"],
        "localizedDescription": release_notes(release.get("body"), version),
        "minOSVersion": min_os,
    }

    with open(SOURCE_PATH, encoding="utf-8") as f:
        src = json.load(f)

    app = None
    for cand in src.get("apps", []):
        if cand.get("bundleIdentifier") == bundle_id or cand.get("name") == "OxideTerm":
            app = cand
            break
    if app is None:
        app = {
            "name": "OxideTerm",
            "bundleIdentifier": bundle_id,
            "developerName": "AnalyseDeCircuit",
            "subtitle": "SSH / Mosh / Telnet / SFTP 终端，与桌面版同步",
            "localizedDescription": (
                "OxideTerm Mobile 官方 iOS 版：SSH 终端、Mosh、Telnet、BLE 串口、SFTP 文件、"
                "远程编辑、端口转发与云同步，可与 OxideTerm 桌面版双向同步主机与配置。"
                "本条目由 GitHub Actions 定时同步官方最新 Release，未签名 IPA，"
                "在 LiveContainer 里安装/更新即可，有新版源里自动出现。"
            ),
            "iconURL": ICON_URL,
            "tintColor": "E26722",
            "category": "developer",
            "screenshotURLs": [SCREENSHOT_URL],
            "versions": [],
            "appPermissions": {
                "entitlements": [{"name": "keychain-access-groups"}],
                "privacy": {
                    "NSLocalNetworkUsageDescription": "Connect to SSH servers on your local network.",
                    "NSFaceIDUsageDescription": "Unlock OxideTerm and stored credentials with Face ID.",
                    "NSBluetoothAlwaysUsageDescription": "Connect to Bluetooth Low Energy serial devices.",
                    "NSBluetoothPeripheralUsageDescription": "Connect to Bluetooth Low Energy serial devices.",
                },
            },
        }
        src.setdefault("apps", []).append(app)

    versions = [v for v in app.get("versions", []) if v.get("version") != version]
    app["versions"] = [entry] + versions[:19]
    app["bundleIdentifier"] = bundle_id
    app["iconURL"] = ICON_URL

    # 源顶层说明带上两个 App（identifier 不变，已添加的源不用重新添加）
    src["subtitle"] = "TelePocket + OxideTerm + Andarium + HGhubX LiveContainer / AltStore 源"
    src["description"] = (
        "TelePocket（Xerife TeleDisco 中文 iOS 版）+ OxideTerm Mobile + Andarium Root + HGhubX 更新源，"
        "后三者由 GitHub Actions 定时同步官方最新 Release。添加后在 LiveContainer 里直接安装/更新，不用每次下载传输 IPA。"
    )

    with open(SOURCE_PATH, "w", encoding="utf-8") as f:
        json.dump(src, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"OxideTerm 已同步到官方最新 {tag} (build {build}, {ipa['size']} bytes, iOS {min_os}+)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
