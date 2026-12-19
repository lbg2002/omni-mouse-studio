#!/usr/bin/env bash
# Switch the managed user installation to a checksum-verified Release package.
set -euo pipefail
[[ $EUID != 0 && $# == 2 && $2 =~ ^[0-9a-f]{64}$ ]] || exit 2
root="$HOME/git_soft/omni-mouse-studio"
[[ -L "$root/current" && -f "$root/current/VERSION" ]]
exec 9>"$root/.upgrade.lock"
flock -n 9 || exit 1
stage=$(mktemp -d "$root/.stage.XXXXXXXX")
trap 'rm -rf -- "$stage"' EXIT
cp -- "$1" "$stage/release.deb"
cd "$stage"
printf '%s  release.deb\n' "$2" | sha256sum -c -
[[ $(dpkg-deb -f release.deb Package) == omni-mouse-studio ]]
[[ $(dpkg-deb -f release.deb Architecture) == all ]]
version=$(dpkg-deb -f release.deb Version)
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
dpkg --compare-versions "$version" gt "$(cat "$root/current/VERSION")" || { echo "仅支持更高版本"; exit 1; }
dpkg-deb -x release.deb extracted
app=extracted/usr/lib/omni-mouse-studio
[[ $(cat "$app/VERSION") == "$version" ]]
for cmd in studio cli daemon tray; do [[ -x "$app/omni-mouse-$cmd" ]]; done
/usr/bin/python3 -m compileall -q "$app/omni_mouse"
old=$(readlink "$root/current")
target="versions/$version-${2:0:12}"
[[ ! -e "$root/$target" ]]
mv -T "$app" "$root/$target"
ln -s "$target" next
mv -Tf next "$root/current"
restart() {
    systemctl --user restart omni-mouse-daemon.service omni-mouse-tray.service || return 1
    sleep 1
    for name in daemon tray; do systemctl --user is-active --quiet "omni-mouse-$name.service" || return 1; done
}
if ! restart; then
    ln -s "$old" previous
    mv -Tf previous "$root/current"
    mv -T "$root/$target" "$stage/rejected"
    restart || true
    echo "新版本启动失败，已还原原版本。" >&2
    exit 1
fi
echo "已切换至 $version，请重新打开控制中心。"
