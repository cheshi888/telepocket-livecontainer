#!/usr/bin/env python3
"""把 Andarium Root / HGhubX 原版与 Multi 最新 Release 的 iOS IPA 同步进 source.json。

不锁版本：每次运行扫描官方最近的 Release，取第一个带目标 IPA 的正式版，
更新（或新增）apps 里对应条目。历史版本保留最多 20 条，同版本重复运行
不产生改动。由 GitHub Actions 定时运行，也可本地手动跑。
"""
import json
import os
import re
import sys
import urllib.request

SOURCE_PATH = os.environ.get("SOURCE_JSON", "source.json")
SUBTITLE = "TelePocket + OxideTerm AI + Andarium + HGhubX 原版/Multi LiveContainer / AltStore 源"
DESCRIPTION = (
    "TelePocket（Xerife TeleDisco 中文 iOS 版）+ OxideTerm AI + Andarium Root + "
    "HGhubX 原版（zxsos 官方）与 HGhubX Multi（多源修改版）并存更新源，"
    "外部与自制条目由 GitHub Actions 定时同步最新 Release，不锁版本。"
    "添加后在 LiveContainer 里直接安装/更新，不用每次下载传输 IPA。"
)

ANDARIUM_PERMISSIONS = {
    "entitlements": [
        {"name": "com.apple.developer.kernel.increased-memory-limit"},
        {"name": "com.apple.developer.kernel.extended-virtual-addressing"},
    ],
    "privacy": {
        "NSCameraUsageDescription": "Andarium uses the camera only when you turn on Camera inside the VM.",
        "NSLocalNetworkUsageDescription": "Used for guest networking, ADB over network, and Dropbear SSH.",
        "NSLocationWhenInUseUsageDescription": "Shares location only when Location is turned on inside the VM.",
        "NSMicrophoneUsageDescription": "Records audio only when Microphone is turned on inside the VM.",
    },
}
ANDARIUM_ICON = "https://raw.githubusercontent.com/TotallyNotSantaKlaus/Andarium-Root-IPA/main/docs/icon.png"


def api(path):
    req = urllib.request.Request(
        f"https://api.github.com/{path}",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "livecontainer-source-sync"},
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def latest_release_with(repo, asset_pred):
    """最近 15 个 Release 里第一个正式版且带目标 IPA 的（跳过 TV 版等无 IPA 的）。"""
    for rel in api(f"repos/{repo}/releases?per_page=15"):
        if rel.get("draft") or rel.get("prerelease"):
            continue
        for asset in rel.get("assets", []):
            if asset_pred(asset["name"]):
                return rel
    return None


def notes(body, fallback):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", body or "")
    text = text.replace("**", "").replace("`", "")
    lines = [ln.strip(" #\t") for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("http")]
    out = "\n".join(lines)[:800].strip()
    return out or fallback


def upsert(src, template, entry):
    app = None
    for cand in src.get("apps", []):
        if cand.get("bundleIdentifier") == template["bundleIdentifier"]:
            app = cand
            break
    if app is None:
        app = dict(template, versions=[])
        src.setdefault("apps", []).append(app)
    else:
        for key, val in template.items():
            app[key] = val
    versions = [v for v in app.get("versions", []) if v.get("version") != entry["version"]]
    app["versions"] = [entry] + versions[:19]
    print(f"{app['name']} 已同步到 {entry['version']} (build {entry['buildVersion']}, {entry['size']} bytes)")


def sync_andarium(src):
    repo = "TotallyNotSantaKlaus/Andarium-Root-IPA"
    rel = latest_release_with(repo, lambda n: n.lower().endswith(".ipa"))
    if rel is None:
        print("error: Andarium 最近 Release 没有 IPA", file=sys.stderr)
        return 1
    assets = {a["name"]: a for a in rel.get("assets", [])}
    flavors = [
        ("Andarium Root", "com.andarium.root",
         "完整版 Root Android 17 虚拟机（Magisk + Vector）",
         re.compile(r"^Andarium-Root-([\d.]+)-(\d+)\.ipa$")),
        ("Andarium Root Lite", "com.andarium.root.lite",
         "精简版 Root Android 17 虚拟机（Magisk + Vector + microG）",
         re.compile(r"^Andarium-Root-Lite-([\d.]+)-(\d+)\.ipa$")),
    ]
    found = 0
    for name, bundle, subtitle, pat in flavors:
        for asset_name, asset in assets.items():
            m = pat.match(asset_name)
            if not m:
                continue
            version = f"{m.group(1)}.{m.group(2)}"
            template = {
                "name": name,
                "bundleIdentifier": bundle,
                "developerName": "Andarium Root (based on imxieyi/Kernarium)",
                "subtitle": subtitle,
                "localizedDescription": (
                    f"{name}：在 iOS 上跑带 Magisk Root 的 Android 17 虚拟机"
                    "（Pre-Boot Studio、Vector/LSPosed、Control Panel、StikDebug JIT）。"
                    "本条目由 GitHub Actions 定时同步官方最新 Release，未签名 IPA，"
                    "在 LiveContainer 里安装/更新即可。包体积约 1.5GB，下载和安装请留足空间；"
                    "需要 JIT 与扩展内存权限，iOS 17+。"
                ),
                "iconURL": ANDARIUM_ICON,
                "tintColor": "34F5A1",
                "category": "utilities",
                "appPermissions": ANDARIUM_PERMISSIONS,
            }
            entry = {
                "version": version,
                "buildVersion": m.group(2),
                "date": (rel.get("published_at") or "")[:10],
                "downloadURL": asset["browser_download_url"],
                "size": asset["size"],
                "localizedDescription": notes(rel.get("body"), f"{name} 官方 {rel['tag_name']}。"),
                "minOSVersion": "17.0",
            }
            upsert(src, template, entry)
            found += 1
    if not found:
        print(f"error: Andarium {rel['tag_name']} 没有可识别的 Root/Lite IPA", file=sys.stderr)
        return 1
    return 0


HGHUBX_PERMISSIONS = {
    "entitlements": [],
    "privacy": {
        "NSCameraUsageDescription": "HGhubX 需要相机权限用于扫码等功能。",
        "NSLocalNetworkUsageDescription": "HGhubX 需要本地网络权限访问局域网内的视频源服务。",
    },
}


def _sync_hghubx_one(src, repo, template, label):
    rel = latest_release_with(repo, lambda n: n.lower().endswith("_ios.ipa"))
    if rel is None:
        print(f"error: {label} 最近 Release 没有 iOS IPA", file=sys.stderr)
        return 1
    ipa = next(a for a in rel["assets"] if a["name"].lower().endswith("_ios.ipa"))
    version = rel["tag_name"].lstrip("vV")
    entry = {
        "version": version,
        "buildVersion": version,
        "date": (rel.get("published_at") or "")[:10],
        "downloadURL": ipa["browser_download_url"],
        "size": ipa["size"],
        "localizedDescription": notes(rel.get("body"), f"{label} v{version}。"),
        "minOSVersion": "15.0",
    }
    upsert(src, template, entry)
    return 0


def sync_hghubx(src):
    """原版（zxsos 官方）与 Multi（自制多源版）并存，各自同步最新，不互相删除。"""
    rc = _sync_hghubx_one(src, "zxsos/HGhubX", {
        "name": "HGhubX",
        "bundleIdentifier": "com.hghubx.app",
        "developerName": "zxsos",
        "subtitle": "原版：跨平台短剧客户端（官方）",
        "localizedDescription": (
            "HGhubX 官方 iOS 版：跨平台短剧客户端，多视频源聚合、分类轮播、继续观看、"
            "倍速与定时关闭、直播 HTTP-FLV。本条目由 GitHub Actions 定时同步官方最新 Release，"
            "未签名 IPA，在 LiveContainer 里安装/更新即可，有新版源里自动出现。"
            "与多源修改版 HGhubX Multi 并存，可同时安装。"
        ),
        "iconURL": "https://raw.githubusercontent.com/zxsos/HGhubX/main/src-tauri/icons/128x128@2x.png",
        "tintColor": "E26722",
        "category": "entertainment",
        "appPermissions": HGHUBX_PERMISSIONS,
    }, "HGhubX 原版")
    rc |= _sync_hghubx_one(src, "cheshi888/hghubx-multi", {
        "name": "HGhubX Multi",
        "bundleIdentifier": "com.cheshi888.hghubxmulti",
        "developerName": "cheshi888 (fork of zxsos/HGhubX)",
        "subtitle": "多源版：TVBox XML/JSON + txt/m3u 直播 + m3u8 + HPP 插件",
        "localizedDescription": (
            "HGhubX 非官方多源修改版：TVBox type0 XML + type1 JSON 多订阅切换、lives、"
            "txt/m3u 直播列表、单 m3u8、HPP 插件 manifest 导入、测活清理与多源聚合。"
            "感谢原作者 zxsos，免责见仓库 README。与原版 HGhubX 并存，可同时安装。"
        ),
        "iconURL": "https://raw.githubusercontent.com/cheshi888/hghubx-multi/main/src-tauri/icons/128x128@2x.png",
        "tintColor": "E26722",
        "category": "entertainment",
        "appPermissions": HGHUBX_PERMISSIONS,
    }, "HGhubX Multi")
    return rc

def main():
    with open(SOURCE_PATH, encoding="utf-8") as f:
        src = json.load(f)
    rc = sync_andarium(src)
    rc |= sync_hghubx(src)
    if rc:
        return rc
    src["subtitle"] = SUBTITLE
    src["description"] = DESCRIPTION
    with open(SOURCE_PATH, "w", encoding="utf-8") as f:
        json.dump(src, f, ensure_ascii=False, indent=2)
        f.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
