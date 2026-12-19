"""Install a pinned, stable GitHub release after an explicit GUI action."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import urllib.request
from urllib.parse import urlparse

from .updater import REPOSITORY, get_latest_release, parse_version

LIMIT = 32 * 1024 * 1024


class ReleaseRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlparse(newurl)
        if url.scheme != "https" or url.netloc not in {
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        }:
            raise ValueError("下载地址不属于 GitHub，已停止更新")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verified_release(version, digest):
    if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("缺少有效的 SHA-256，请重新检查更新")
    if ".".join(map(str, parse_version(version))) != version:
        raise ValueError("版本号无效")
    info = get_latest_release()
    if not info["ok"]:
        raise ValueError(info["error"])
    if not (info["update_available"] and info["has_deb"] and info["latest_version"] == version
            and info["sha256"] == digest):
        raise ValueError("发布版本或校验值已变化，请重新检查更新")
    filename = f"omni-mouse-studio_{version}_all.deb"
    if info["deb_url"] not in {
        f"https://github.com/{REPOSITORY}/releases/download/{tag}/{filename}"
        for tag in (version, "v" + version)
    }:
        raise ValueError("安装包地址无效")
    return info["deb_url"]


def save_verified(stream, path, digest, version):
    checksum = hashlib.sha256()
    with path.open("xb") as output:
        while chunk := stream.read(65536):
            if output.tell() + len(chunk) > LIMIT:
                raise ValueError("安装包超过大小限制")
            checksum.update(chunk)
            output.write(chunk)
    if checksum.hexdigest() != digest:
        raise ValueError("安装包校验失败，原版本未改动")
    for key, expected in (("Package", "omni-mouse-studio"), ("Version", version), ("Architecture", "all")):
        value = subprocess.check_output(
            ["/usr/bin/dpkg-deb", "-f", str(path), key], text=True, timeout=10,
        ).strip()
        if value != expected:
            raise ValueError("安装包信息与发布版本不一致")


def install_release(kind, version, digest, progress):
    if kind not in ("deb", "git_soft"):
        raise ValueError("源码工作区不支持自动覆盖")
    url = verified_release(version, digest)
    with tempfile.TemporaryDirectory(prefix="omni-update-") as tmp:
        path = Path(tmp) / "release.deb"
        progress("正在下载并校验安装包…")
        with urllib.request.build_opener(ReleaseRedirect()).open(url, timeout=30) as stream:
            save_verified(stream, path, digest, version)
        if kind == "git_soft":
            progress("正在切换版本并重启鼠标服务…")
            root = Path.home() / "git_soft/omni-mouse-studio"
            result = subprocess.run(
                ["/bin/bash", str(root / "upgrade.sh"), str(path), digest],
                capture_output=True, text=True, stdin=subprocess.DEVNULL,
            )
            if result.returncode:
                raise ValueError("用户目录升级失败。" + result.stderr[-240:])
            installed = root / "current/VERSION"
        else:
            progress("请在系统授权窗口确认安装，随后等待软件包安装完成…")
            with path.open("rb") as package:
                result = subprocess.run(
                    ["/usr/bin/pkexec", "--disable-internal-agent",
                     "/usr/lib/omni-mouse-studio/install-release", version, digest],
                    stdin=package, capture_output=True, text=True,
                )
            if result.returncode == 126:
                raise ValueError("已取消授权，未安装更新")
            if result.returncode == 127:
                raise ValueError("未获得管理员授权，请检查系统认证代理")
            if result.returncode:
                raise ValueError("系统安装失败。" + result.stderr[-240:])
            installed = Path("/usr/lib/omni-mouse-studio/VERSION")
            if subprocess.run(["/usr/bin/systemctl", "--user", "restart", "omni-mouse-daemon.service",
                               "omni-mouse-tray.service"]).returncode:
                raise ValueError("软件包已安装，后台服务重启失败，请重新登录")
        if installed.read_text().strip() != version:
            raise ValueError("安装后版本与预期不符，请重新打开应用核对")
