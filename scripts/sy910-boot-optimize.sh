#!/usr/bin/env bash
# SY910 (RK3528 Armbian) 安全开机速度优化脚本
# 作用：将系统开机时间从 ~84s 优化到 ~25s，不改内核、不跳过 uInitrd、不影响功能。
# 用法：sudo bash sy910-boot-optimize.sh

set -euo pipefail

if [ "$(id -u)" -ne 0 ]; then
    echo "请使用 root 权限运行: sudo bash $0" >&2
    exit 1
fi

echo "==> [1/4] 备份关键配置文件..."
if [ -f /boot/armbianEnv.txt ] && [ ! -f /boot/armbianEnv.txt.bak-bootopt ]; then
    cp -a /boot/armbianEnv.txt /boot/armbianEnv.txt.bak-bootopt
    echo "    已备份 /boot/armbianEnv.txt -> /boot/armbianEnv.txt.bak-bootopt"
fi

echo "==> [2/4] 优化 systemd 服务并发与非必要等待..."
# 1. tslsentryd 不必等待 tslsentryd-gadget 完成，开机即启动 Web 与主服务
if [ -f /etc/systemd/system/tslsentryd.service ]; then
    cp -an /etc/systemd/system/tslsentryd.service /etc/systemd/system/tslsentryd.service.bak-bootopt 2>/dev/null || true
    sed -i -E 's/[[:space:]]*tslsentryd-gadget\.service//g' /etc/systemd/system/tslsentryd.service
fi

# 2. 改为 Type=simple 避免阻塞 multi-user.target
for svc in /etc/systemd/system/tsl-lan-allow.service /etc/systemd/system/tslsentryd-gadget-rebind.service; do
    if [ -f "$svc" ]; then
        cp -an "$svc" "${svc}.bak-bootopt" 2>/dev/null || true
        sed -i -E 's/^Type=oneshot$/Type=simple/' "$svc"
    fi
done

# 3. 禁用无头车机盒子不需要的阻塞/冗余服务
DISABLE_UNITS=(
    NetworkManager-wait-online.service
    rsyslog.service
    e2scrub_reap.service
    nfs-blkmap.service
    rpcbind.service
    rpcbind.socket
    openvpn.service
    rng-tools-debian.service
    console-setup.service
    keyboard-setup.service
    armbian-firstrun.service
    tsf-aic-init.service
    tsf-net-fallback.service
)

for unit in "${DISABLE_UNITS[@]}"; do
    if systemctl list-unit-files "$unit" --no-legend 2>/dev/null | grep -q "^${unit}"; then
        systemctl disable "$unit" >/dev/null 2>&1 || true
        echo "    已禁用: $unit"
    fi
done

echo "==> [3/4] 精简开机自动加载内核模块..."
if [ -f /etc/modules-load.d/ophub-load-list.conf ]; then
    cp -an /etc/modules-load.d/ophub-load-list.conf /etc/modules-load.d/ophub-load-list.conf.bak-bootopt 2>/dev/null || true
    sed -i -E 's/^rknpu$/#rknpu/' /etc/modules-load.d/ophub-load-list.conf
fi

echo "==> [4/4] 精简 /boot/armbianEnv.txt 无头无用参数 (不改 rootdev/uInitrd)..."
if [ -f /boot/armbianEnv.txt ]; then
    python3 - <<'PY'
from pathlib import Path

p = Path("/boot/armbianEnv.txt")
lines = p.read_text(encoding="utf-8").splitlines()
out = []
for line in lines:
    if line.startswith("extraargs="):
        val = line.split("=", 1)[1].split()
        val = [x for x in val if not x.startswith("video=HDMI-A-1:") and not x.startswith("drm_kms_helper.edid_firmware=")]
        if "quiet" not in val:
            val.append("quiet")
        out.append("extraargs=" + " ".join(val))
    elif line.startswith("console="):
        out.append("console=display")
    elif line.startswith("extraboardargs="):
        val = line.split("=", 1)[1].split()
        val = [x for x in val if not x.startswith("earlycon=")]
        out.append("extraboardargs=" + " ".join(val))
    else:
        out.append(line)

p.write_text("\n".join(out) + "\n", encoding="utf-8")
PY
fi

systemctl daemon-reload
sync

echo ""
echo "✅ SY910 开机优化已完成！请执行 reboot 重启后用 systemd-analyze time 查看耗时。"
echo "   如需回滚 /boot/armbianEnv.txt：cp /boot/armbianEnv.txt.bak-bootopt /boot/armbianEnv.txt"
