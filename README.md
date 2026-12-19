# Omni Mouse Studio (`omni-mouse-studio`)

**Omni Mouse Studio** 是一款面向 Linux 桌面（Wayland / X11）的全能多设备鼠标原生硬件驱动、按焦点应用智能重映射引擎与 WebGL 实时 3D 硬件智控中心。

目前原生支持 **Inphic 英菲克 W1** 有线宏定义游戏鼠标（`30fa:1701` / `Instant A704`）与 **DELUX 多彩 M618XSD (Seeker)** 垂直人体工学无线/有线双模鼠标（`1d57:fa60`），后续可持续扩展更多品牌型号。

支持 **「自动识别在线鼠标 + 界面/托盘一键切换型号」**，并采用 **「极简常驻后台 + 按需全量 3D 界面」** 双层低功耗架构：
- **极简常驻层（`omni-mouse-daemon` + `omni-mouse-tray`）**：平时仅常驻内核事件驱动守护进程与顶部通知栏轻量图标，空闲时阻塞等待输入并定期检查设备，不加载任何浏览器/3D 引擎。
- **按需全量层（`omni-mouse-studio`）**：仅当从**系统顶部通知栏菜单**或桌面图标点击 **「打开控制中心 (全量 3D 模式)」** 时才启动专属 WebGL 实时 3D 建模与硬件调参界面；关闭窗口后退出控制中心进程。

---

## 支持设备与硬件能力对照

| 模块能力 | 英菲克 Inphic W1 有线版 (`30fa:1701`) | 多彩 Delux M618XSD (`1d57:fa60`) |
| :--- | :--- | :--- |
| **实时 3D 建模** | V 型分割枪灰机甲盖板 + 中脊菱形 `CPI` 键 + 左侧五道斜向导流槽 + 发光 `in` 徽标 | 垂直人体工学机身 + 蜂巢发光尾翼 + 磁吸手托 + 球形拇指轮 |
| **按应用自动切换方案** | **完整支持**（浏览器 / PDF图片 / WPS / IDE / 终端） | **完整支持**（浏览器 / PDF图片 / WPS / IDE / 终端） |
| **侧键四向滑动手势 & 宏** | **前进键 / 后退键 / 中键 四向滑动 + 滚轮弦 + 宏** | **前进键 / 后退键 / 中键 四向滑动 + 滚轮弦 + 宏** |
| **侧滚轮 / 虚拟侧滚轮** | **「按住前进侧键 + 拨动主滚轮」虚拟侧滚轮一键快设**（切标签/PDF缩放/横向滚轮/音量，单击前进键仍保持原生前进） | 独立球形拇指侧滚轮一键快设 |
| **传感器档位硬件直写** | **4 档硬件 CPI** (`200–3000 CPI`, 步进 200, Feature `0x07` / Cmd `0x09`) + 顶部物理 `CPI` 键切档实时同步 (`Interrupt 0x06`) | 5 档 DPI (`400–4000 DPI`, Report `0x04`) + 1000Hz 回报率 (`Report 0x06`) |
| **灯光系统控制** | **8 种芯片背光呼吸/律动频率、常亮与一键关灯** (`0x10..0x17`, Cmd `0x13`) | 尾翼全彩 RGB 流光/呼吸/亮度/双级休眠 (`Report 0x05`) |
| **芯片按键寄存器** | **Instant A704 6 槽硬件寄存器**（含硬件三连发火力键 `0x16`、双击键 `0x17` 等，本地持久化热插拔自动重放） | Flash 永久直写 (`Report 0x08`) + 零干扰被动电量监控 (`Interrupt 0x03`) |

---

## 安装方式

### 方式一：源码一键安装（推荐本机日常使用与二次开发）
```bash
git clone https://github.com/lbg2002/omni-mouse-studio.git
cd omni-mouse-studio
./install.sh
```
安装脚本会自动配置：
1. `udev` 非 root 多设备权限规则（`/dev/hidraw*`、`/dev/input/event*`、`/dev/uinput`）
2. `systemd --user` 开机自启极简守护服务 `omni-mouse-daemon.service`
3. `systemd --user` 顶部通知栏常驻托盘服务 `omni-mouse-tray.service`
4. 系统应用菜单图标 **「Omni Mouse 多功能鼠标智控中心」** 与命令行工具软链接

如需卸载用户态服务与启动器：
```bash
./uninstall.sh
```

### 方式二：下载官方 GitHub Release 安装包（推荐普通用户）

从 [GitHub Releases](https://github.com/lbg2002/omni-mouse-studio/releases/latest) 下载对应版本的 `omni-mouse-studio_<版本>_all.deb`，
然后在下载目录运行：

```bash
sudo apt install ./omni-mouse-studio_1.2.6_all.deb
systemctl --user enable --now omni-mouse-daemon.service omni-mouse-tray.service
```

> 仓库的 GitHub Actions 会在 `main` 分支的 `VERSION` 文件更新后自动完成测试、构建、校验并上传 Release，另附 SHA256 校验文件。无需自建服务器。

如需自行构建：

```bash
./packaging/build-deb.sh
sudo apt install ./dist/omni-mouse-studio_1.2.6_all.deb
```

**软件内更新：** 打开控制中心左侧 **「关于与更新」** → 点击 **「检查更新」**。发现可校验的新版后点击「立即更新」，应用自动下载并安装。系统包通过 Ubuntu 授权窗口请求管理员权限，应用不接收密码。更新完成后控制中心和鼠标服务会重启，请先保存设置。仅手动触发检查，不在后台轮询。

⚠️ **不要同时使用源码和 .deb 两种安装方式**：源码安装生成的 `~/.config/systemd/user/omni-mouse-*.service` 会覆盖 .deb 附带的系统级用户服务，迁移前请参考 [驻留与升级排查文档](docs/RESIDENCY-TROUBLESHOOTING.md)。

---

## 日常使用与命令行工具

- **通知栏快捷控制（常驻极简模式）**：点击屏幕右上角系统通知栏的鼠标图标，可查看当前识别设备与生效方案、一键切换管理型号、开关「按焦点应用自动切换」，或点击 **「打开控制中心 (全量 3D 模式)」** 调出完整界面。
- **全量 3D 控制中心（按需运行）**：
  ```bash
  omni-mouse-studio
  ```
- **命令行工具 (`omni-mouse-cli`)**：
  ```bash
  # 查看在线鼠标型号、CPI/DPI、灯光及守护进程状态
  omni-mouse-cli status

  # 只读检查后台健康、虚拟输入权限、设备接管、托盘和待处理动作数
  omni-mouse-cli doctor
  omni-mouse-cli doctor --json

  # 切换识别策略 (auto / inphic_w1 / delux_m618xsd)
  omni-mouse-cli model auto

  # 设置当前激活鼠标的 CPI / DPI 档位与数值
  omni-mouse-cli dpi --stage 2 --value 1200

  # 设置背光 / RGB 模式
  omni-mouse-cli rgb --mode steady

  # 一键恢复当前鼠标出厂硬件默认参数
  omni-mouse-cli restore-factory
  ```

---

## 运行自检测试
```bash
/usr/bin/python3 tests/test_all.py
```

## License
[MIT](./LICENSE)

### 流畅度与省电

- 控制中心首次加载只构建当前型号。拖动、缩放和切换视角时更新画面，静止后停止绘制。「动态灯效」只控制预览，鼠标实际灯效仍在灯光页设置。
- 切换到实拍或其他页面会暂停 3D 预览。页面隐藏时暂停状态请求，重新显示时刷新。页面可见且状态稳定时，刷新间隔逐步从 1.1 秒延长到 4 秒。
- 侧键、滚轮和指针仍由输入事件触发。界面刷新频率不会改变鼠标回报率。输入线程不再等待控制中心发完请求。
- 如果安装 deb 后仍看到旧界面，可用 `type -a omni-mouse-studio` 和 `systemctl --user show -p FragmentPath omni-mouse-{daemon,tray}.service` 核对入口。旧的用户级桌面快捷方式、命令链接和服务文件可能优先于系统包。迁移前应备份这些入口，保留源码与 `~/.config/omni-mouse-studio`。

在无鼠标环境下可以运行 `/usr/bin/python3 -m unittest discover -s tests -v`。独立运行 `node tests/preview.cjs` 检查两种模型的静止停帧、动画恢复、滚轮合帧和像素上限。该测试模拟绘图接口，实际帧率和功耗需在目标桌面测量。

### 用户目录版的更新

在「关于与更新」中点击「检查更新」。应用按 GitHub 最新稳定 Release 的标签比较版本，只提供本仓库对应的完整上传包。下载前会再次核对版本，发布内容改变后请重新检查。

用户目录安装使用 `~/git_soft/omni-mouse-studio/current` 指向实际程序，根目录中的 `upgrade.sh` 来自 `packaging/upgrade-local.sh`。点击「立即更新」后，应用核对 GitHub 提供的 SHA-256、包名、架构和版本，调用用户目录升级脚本切换程序和重启服务。无需管理员权限。旧版本保留在 versions 中，服务启动失败会尝试回退。普通源码目录不会自动覆盖。缺少有效校验值时仅保留手动下载。

### 返回键与滚轮

按住后退侧键滚动主滚轮，每格调整 2 个百分点。GNOME 下通过系统的 Shift + 音量键精细调节，保留系统音量条及灵动岛联动，静音与音量上限遵循桌面设置。请保留 GNOME 默认的精细音量快捷键。其他桌面继续使用 WirePlumber 的 `wpctl`，调高时以 100% 为上限。无需重设现有手势方案。
