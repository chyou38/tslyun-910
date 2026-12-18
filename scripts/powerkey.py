#!/usr/bin/env python3
"""SY910 外壳电源键 → 自定义功能键。

背景 (实测, 2026-11-23):
  * 外壳那颗键接在 GPIO0_A1, 低电平有效 (裸 GPIO, 不是 PMIC 电源键)
  * 原厂/厂商 DTS 用 gpio-keys 上报 KEY_POWER, 但 Armbian 的 DTB 里没有这个节点,
    所以键按下时内核不产生任何 input 事件 (event0 上一条都没有)
  * systemd-logind 的 HandlePowerKey 因此也永远不会被触发
  * 这里用 sysfs + edge 中断直接读这颗脚, 不依赖内核键驱动, 也不必改 DTB

配置 /opt/tesla-sentry/powerkey.json:
  {"short": "none", "long": "force_ap", "long_ms": 2000, "led": true}
  short/long 支持: none / force_ap (兼容 ap) / restart (兼容 restart-viewer) / reboot / poweroff
"""
import json
import os
import select
import subprocess
import sys
import time
import urllib.request
import urllib.error

GPIO = os.environ.get("TSF_PWRKEY_GPIO", "1")          # 裸编号 1 = GPIO0_A1
BASE = "/sys/class/gpio/gpio%s" % GPIO
CONF = os.environ.get("TSF_PWRKEY_CONF", "/opt/tesla-sentry/powerkey.json")
LOG = os.environ.get("TSF_PWRKEY_LOG", "/opt/tesla-sentry/powerkey.log")
LED = os.environ.get("TSF_PWRKEY_LED", "both")          # pwr-green / pwr-red / both
API_FORCE_AP = os.environ.get("TSF_FORCE_AP_URL", "http://127.0.0.1/api/net/ap/force")

DEF = {"short": "none", "long": "force_ap", "long_ms": 2000, "led": True}

ALIASES = {
    "ap": "force_ap",
    "restart-viewer": "restart",
}

ACTIONS = {
    "none": ("不做任何事", None),
    "force_ap": ("强制开启热点（切到常开热点模式）", "http_force_ap"),
    "restart": ("重启哨兵服务", ["systemctl", "restart", "tslsentryd"]),
    "reboot": ("立即重启盒子", ["systemctl", "reboot"]),
    "poweroff": ("安全关机", ["systemctl", "poweroff"]),
}


def log(msg):
    line = "[%s] %s\n" % (time.strftime("%F %T"), msg)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass
    sys.stdout.write(line)
    sys.stdout.flush()


def norm_action(val, dflt):
    if not isinstance(val, str):
        return dflt
    k = val.strip().lower()
    k = ALIASES.get(k, k)
    return k if k in ACTIONS else dflt


def conf():
    c = dict(DEF)
    try:
        with open(CONF, encoding="utf-8") as f:
            j = json.load(f)
        if isinstance(j, dict):
            c.update(j)
    except Exception:
        pass
    c["short"] = norm_action(c.get("short"), DEF["short"])
    c["long"] = norm_action(c.get("long"), DEF["long"])
    try:
        c["long_ms"] = max(1000, min(10000, int(c.get("long_ms") or 2000)))
    except (TypeError, ValueError):
        c["long_ms"] = 2000
    c["led"] = bool(c.get("led", True))
    return c


LEDS = [n for n in ("pwr-green", "pwr-red") if LED in (n, "both")]


def led_path(n):
    return "/sys/class/leds/%s/brightness" % n


def led_read(n, dflt="1"):
    try:
        with open(led_path(n)) as f:
            return f.read().strip() or dflt
    except OSError:
        return dflt


def led_write(n, v):
    try:
        with open(led_path(n), "w") as f:
            f.write(v)
        return True
    except OSError:
        return False


def blink(times=3, gap=0.30):
    """闪灯反馈: 绿红一起按原状态取反闪几次, 结束后恢复原状态"""
    state = {n: led_read(n) for n in LEDS}
    if not state:
        return
    for _ in range(times):
        for n in LEDS:
            led_write(n, "0" if state[n] == "1" else "1")
        time.sleep(gap)
        for n in LEDS:
            led_write(n, state[n])
        time.sleep(gap)


def gpio_setup():
    if not os.path.isdir(BASE):
        try:
            with open("/sys/class/gpio/export", "w") as f:
                f.write(GPIO)
            time.sleep(0.1)
        except OSError as ex:
            log("export 失败: %s" % ex)
            return False
    for path, val in ((BASE + "/direction", "in"), (BASE + "/edge", "both")):
        try:
            with open(path, "w") as f:
                f.write(val)
        except OSError:
            pass
    return os.path.isfile(BASE + "/value")


def level():
    try:
        with open(BASE + "/value") as f:
            return f.read().strip()
    except OSError:
        return "1"


def wait_change(timeout=1.0):
    """等一次边沿; 返回 True 表示有变化。edge 不可用时退化为轮询"""
    try:
        fd = os.open(BASE + "/value", os.O_RDONLY)
    except OSError:
        time.sleep(timeout)
        return True
    try:
        p = select.poll()
        p.register(fd, select.POLLPRI | select.POLLERR)
        r = p.poll(timeout * 1000)
        if not r:
            return False
        os.read(fd, 8)
        return True
    except OSError:
        return False
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def trigger_force_ap():
    req = urllib.request.Request(API_FORCE_AP, data=b"{}", method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        body = resp.read().decode("utf-8", "replace")
        log("force_ap HTTP %d: %s" % (resp.status, body[:200]))


def run_action(name, why):
    label, cmd = ACTIONS.get(name, ACTIONS["none"])
    if not cmd:
        log("%s → %s (不动作)" % (why, label))
        return
    log("%s → %s" % (why, label))
    if conf().get("led", True):
        blink(2 if name == "force_ap" else 3)
    if cmd == "http_force_ap":
        try:
            trigger_force_ap()
        except Exception as ex:
            log("force_ap 调用失败: %s" % ex)
        return
    try:
        r = subprocess.run(cmd, timeout=60, capture_output=True, text=True)
        tail = ((r.stdout or "") + (r.stderr or "")).strip().replace("\n", " ")[-200:]
        log("%s 退出码 %d %s" % (name, r.returncode, tail))
    except Exception as ex:
        log("%s 执行失败: %s" % (name, ex))


def main():
    log("powerkey 启动 gpio=%s conf=%s" % (GPIO, CONF))
    if not gpio_setup():
        log("GPIO 不可用, 退出")
        return 2
    log("初始电平=%s (0=按下)" % level())
    edge_warned = False
    while True:
        if not wait_change(1.0):
            if not edge_warned:
                log("边沿中断不可用, 改用轮询")
                edge_warned = True
            continue
        lv = level()
        time.sleep(0.03)
        if level() != lv:
            continue
        if lv != "0":
            continue
        t0 = time.time()
        cfg = conf()
        long_fired = False
        log("按下")
        while level() == "0":
            if not long_fired and (time.time() - t0) * 1000 >= cfg["long_ms"]:
                long_fired = True
                run_action(cfg["long"], "长按 %dms" % cfg["long_ms"])
            time.sleep(0.05)
        held = int((time.time() - t0) * 1000)
        log("松开 (按住 %dms)" % held)
        if not long_fired:
            run_action(cfg["short"], "短按 %dms" % held)


if __name__ == "__main__":
    sys.exit(main() or 0)
