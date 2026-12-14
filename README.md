# TSL哨兵云 · TSL Sentry Cloud（Go 版）

> ⚠️ **法律与风险提示（必读）**
>
> 本项目是个人开源硬件与嵌入式系统改造项目，自有代码按 **GNU GPL 3.0（`GPL-3.0-only`）** 开源发布，与 Tesla, Inc.（特斯拉）及 Apple Inc. **无任何隶属、授权、赞助或背书关系**；“Tesla”“特斯拉”“CarPlay”“AirPlay”“iPhone”等商标归各自权利人所有，本项目仅在描述兼容设备时作指代。
>
> 本项目仅供个人学习、研究与自有设备数据备份，**不得**用于商业运营、规避监管、侵犯他人隐私或其他违法用途。使用涉及车辆数据访问、USB 设备模拟、Wi-Fi 热点发射及无线投屏等行为，请自行确认符合所在地区法律法规与无线电管理规定；由此产生的车辆、数据、设备损坏或法律责任由使用者自行承担。
>
> 软件按“现状（AS IS）”提供，不附带任何明示或暗示担保。

**V3.2.453** · 全栈纯 Go · 虚拟哨兵 U 盘 · 六路同步回放 · RKMPP 硬解硬编合成 · SEI 行车遥测 · 内置无线 CarPlay（**TSL哨兵云Play / `TSLyunplay`**）—— **SY910（RK3528）专用版**。

[![License: GPL-3.0](https://img.shields.io/badge/License-GPL--3.0-blue.svg)](LICENSE)
[![Go 1.26+](https://img.shields.io/badge/Go-1.26%2B-00ADD8.svg)](https://go.dev/)
[![ARM64 RK3528](https://img.shields.io/badge/Arch-ARM64%20RK3528-brightgreen.svg)](#适配设备sy910)

把 **SY910（RK3528）** 接进车载 USB 3.0 OTG 链路替代原车 U 盘：车机照常录制，手机或车机浏览器连入盒子热点或远程接入后，即可浏览四路/六路同步录像、读取视频码流内的 SEI 行车遥测（车速 / 挡位 / 油门 / 刹车 / 方向盘转角 / 转向灯等），并可直接使用同一台盒子内置的纯 Go 无线 CarPlay（**TSL哨兵云Play**）。

本仓库只维护 **SY910（RK3528）全栈纯 Go 版本**（公开更新源 `chyou38/tslyun-910`），独立发布、独立更新源，不与 ROCK 3A（RK3568）等其他硬件共用更新通道。

---

## 更新通道（稳定版 / 测试版）

- **稳定版 `main`**：存放验证通过的正式发布包；OTA 在线更新默认比对仓库 `version.json` 与 GitHub Release。
- **测试版 `beta`**：用于新特性验证与灰度测试，可在「设置 → 更新」自由切换通道，升级前自动保留备份支持回滚。
- **车机安全门禁**：车机正在写入虚拟 U 盘、同步任务或媒体合成运行时自动推迟重启，避免打断车机录制。

---

## 当前播放与 CarPlay 策略

### 视频播放（六路原生 / 服务端硬解合成）

| 模式 | 说明 |
|---|---|
| **自动（默认）** | 局域网直连优先**六路原生**；公网 / Tailscale 弱网优先走**服务端合成**单流 |
| **六路原生** | 六路独立视频流同步播放，支持进度条拖拽、画质切换、跨分钟段续播及 SEI 遥测叠加 |
| **服务端合成** | 基于 RKMPP 硬件解码 + RGA 缩放合成实时 fMP4 单流（支持 480p / 360p / 原画及进度条拖拽），降低弱网并发连接压力 |
| **准实时预览** | 支持六路 / 四路全景与单镜头切换、进度条拖拽及视图隔离，防止窗口切换串屏 |

### 内置无线 CarPlay（TSL哨兵云Play / `TSLyunplay`）

- **单进程全量内置**：AirPlay 2 服务端、iAP2 链路层与无线控制会话、BlueZ 蓝牙配对引导、MFi 认证客户端及 WebCodecs 投屏全部集成进主服务 `tslsentryd`，同走 **`:80` / `:443`** 端口（无需外部守护进程及额外 `18080` / `18443` 端口）。
- **双入口界面**：
  - `/carplay/`：WebCodecs 硬解投屏画面（局域网 HTTP 访问自动 302 跳转至 HTTPS 安全上下文；自带 180×180「盒子设置」CarPlay 桌面图标）。
  - `/carplay/settings`：四标签独立二级设置页（`概览与设备`、`车与声音`、`网络与证书`、`系统与诊断`），支持实时链路拓扑、6 位蓝牙配对码确认、无人观看自动断开、声音路由切换及一键抓包诊断导出。
- **热点自定义 LAN 与域名证书**：支持自由配置盒子热点网关网段（`/24` DHCP 自动分配，不限网段），支持 DuckDNS 动态域名与 Let's Encrypt 自动 HTTPS 证书，主页已接入 CarPlay 时右下角自动出现悬浮快捷入口。
- **连接提速与防卡顿**：会话异常未推流时自动发送 `changeModes + requestUI` 唤醒画面并支持超时快速重连。

---

## 核心功能

| 能力 | 说明 |
|---|---|
| 🗂 **USB 3.0 OTG 虚拟 U 盘** | 基于 Linux ConfigFS（`sy910` / `fe500000.dwc3`）暴露 `TESLACAM` 裸 exFAT 虚拟盘，内置 `nofua=1`、RK3528 脏页写回平滑限流（`8MB/32MB` 防止大文件写入掉盘）与 OTG 状态自愈守护 |
| 🎬 **硬解合成与弱网优化** | 调用设备自带 `/opt/ffmpeg-rkmpp/bin/ffmpeg`（RKMPP 硬解硬编 + RGA 缩放）加速缩略图及视频合成；`/api/events` 支持 gzip 压缩与 `ETag / 304` 协商缓存，支持不篡改所选视频编码（H.264 / H.265） |
| 🧭 **车机 SEI 遥测叠加** | 实时解析 MP4 内嵌 SEI 帧（车速、方向盘、踏板、挡位等），在哨兵总览、行车记录、手动保存、哨兵告警及全屏播放视图同步展示 |
| 📱 **内置无线 CarPlay** | `TSL哨兵云Play`（`TSLyunplay`）纯 Go 接收端与控制台，蓝牙与热点名称联动同步，支持多 iPhone 配对管理与切换 |
| 📣 **飞书与 Webhook 推送** | 支持飞书自建应用/群机器人推送封面卡片及触发镜头单路/4 路/6 路硬解合成短视频（带遥测 HUD），空闲时自动推送 |
| 🩺 **系统体检与安全存储** | 外置数据盘采用 XFS reflink + 裸 exFAT 镜像，支持网页内一键初始化与空间水位保护；内置硬件/转码体检、取消体检及安全日志清理 |

---

## 适配设备（SY910）

本仓库针对 **SY910（RK3528 / Armbian）** 维护和验证：

| 项目 | 设备环境 |
|---|---|
| **SoC / 主板** | Rockchip RK3528（4×A53）/ 炫影 SY910（ARM64，Armbian） |
| **硬件加速** | `/dev/mpp_service` + `/dev/rga` + `/opt/ffmpeg-rkmpp/bin/ffmpeg`（RKMPP 硬解硬编 + RGA 缩放） |
| **系统盘 / 数据盘** | 8GB eMMC 系统盘 + USB 外置数据盘（XFS reflink + 稀疏 exFAT 虚拟盘镜像，支持 `x-systemd.automount` 与在线底层存储重建） |
| **无线网卡与蓝牙** | 板载 Unisoc UWE5621DS（单射频 Wi-Fi 2.4/5G + BlueZ `hci0`；无上游 Wi-Fi 时自动开启 2.4G 热点，连上 Wi-Fi 自动关闭并恢复 STA） |
| **散热** | 无风扇硬件（自动识别 RK3528 关闭风扇控制与界面入口） |
| **USB 链路** | 蓝色 USB 3.0 口为 OTG Gadget（UDC `fe500000.dwc3`）模拟 `Mass Storage` 接入车机；USB 2.0 口连接外置数据盘 |

---

## 快速构建与测试

需要 Go 1.26.x：

```sh
# 静态检查与单元测试
go vet ./...
go test -count=1 ./...

# 交叉编译 Linux ARM64 静态二进制
make build-arm64
```

也可以单独构建核心程序：

```sh
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath -ldflags '-s -w' -o bin/tslsentryd-arm64 ./cmd/tslsentryd
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath -ldflags '-s -w' -o bin/teslabox-gadget-linux-arm64 ./cmd/teslabox-gadget
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -trimpath -ldflags '-s -w' -o bin/tsl-carplay-arm64 ./cmd/tsl-carplay
```

---

## 目录结构

```text
cmd/
  tslsentryd/               TSL哨兵云主服务（Web 控制台、媒体合成、CarPlay、OTA）
  tslsentryd-storage-init/  数据盘与虚拟盘镜像在线初始化工具
  teslabox-gadget/          USB Mass Storage Gadget 控制器
  tsl-carplay/              独立 CarPlay 协议栈与 MFi 自检入口
  teslabox-init/            XFS 数据盘初始化工具
  teslabox-image-init/      exFAT 虚拟盘镜像创建工具
  img-ls/                   exFAT 镜像只读列目录工具
internal/
  carplay/                  纯 Go CarPlay 协议栈（airplay / iap2 / bluez / mfi / receiver / web）
  sentry/                   核心哨兵业务（web / media / clips / imgsrc / gadget / perf）
  gadget/                   ConfigFS USB Mass Storage 管理器
  deviceadmin/              Wi-Fi / AP / 网络状态管理
  fancontrol/               PWM 风扇温控管理
  opslog/                   黑匣子日志、TRIM、USB Guard 等系统工具
  exfatreserve/             exFAT 容量保留区校验
  storagepolicy/            外层存储安全空间策略
deploy/                     systemd 服务模板、udev 规则与媒体工具链脚本
docs/zh-CN/                 架构与部署说明文档
scripts/                    构建与发布脚本
```

---

## 配置、安全与常见问题

- **主服务与配置**：配置文件位于 `/etc/tesla-sentry.conf`，运行服务为 `tslsentryd`（重启命令：`systemctl restart tslsentryd`）。
- **零内置凭据**：本仓库不包含任何真实设备硬件序列号、内网/Tailscale IP、SSH 账密、飞书密钥、DuckDNS Token、管理密码哈希或 Apple MFi 私钥/证书（`identity.pk8` / `certificate.p7b`）。
- **CA 根证书与 HTTPS**：CarPlay 网页画面依赖浏览器安全上下文（HTTPS + WebCodecs），局域网自签证书可在 `/carplay/settings`「网络与证书」中下载 `tsl-carplay-ca.crt` 安装到车机，或配置 DuckDNS 域名自动签发 Let's Encrypt 正式证书。
- **电脑连热点无外网提示**：若电脑同时插着有线网线，Windows 默认将有线网卡设为最高优先级网关，导致热点网卡显示“仅本地网络”；热点本身可正常转发联网（`curl` 走热点网卡或拔掉网线即可）。
- **开机速度安全优化**：提供一键脚本 [`scripts/sy910-boot-optimize.sh`](scripts/sy910-boot-optimize.sh)（不改内核与 `uInitrd`，自动备份 `.bak-bootopt`），可将 SY910 开机耗时从约 84s 优化至约 25s：
  ```bash
  sudo bash scripts/sy910-boot-optimize.sh && sudo reboot
  ```

---

## 交流群

欢迎扫码加入 **SY910 微信交流群**（二维码 7 天内有效）：

![SY910 微信交流群](assets/sy910-group.jpg)

---

## 参考与致谢

- [teslausb](https://github.com/marcone/teslausb) —— 树莓派伪装 U 盘归档项目
- [SentryBox](https://github.com/weitanism/sentrybox) —— 车机常驻设备工程实践
- [tesla-sentry-viewer](https://github.com/denysvitali/tesla-sentry-viewer) —— 网页查看器形态参考
- [DashPlay](https://github.com/yizhixiaoheigou/DashPlay) / [dashplay-go](https://github.com/fxzma/dashplay-go) / [xcertplay](https://github.com/shilapi/xcertplay) / [LIVI](https://github.com/f-io/LIVI) —— 无线 CarPlay 协议与 WebCodecs 前端参考

完整第三方开源许可与声明详见 [LICENSE](LICENSE) 与 [NOTICE.md](NOTICE.md)。
