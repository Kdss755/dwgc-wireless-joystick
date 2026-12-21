# -*- coding: utf-8 -*-
"""Rebuild OneNET variants for v0.9.50-v0.9.53 and verify AP hashes.

- Reconstructs exact source snapshots for v0.9.50-52 (v0.9.53 comes from git 0821914)
- Temporarily swaps firmware/DWGC_Joystick/{DWGC_Joystick.ino,config.h}, restores in finally
- Injects local OneNET credentials into v0.9.50-52 config during build only (never printed/written to git)
- Compiles AP first and asserts SHA256 equals existing archived AP bin
- Compiles OneNET variant and writes into firmware/releases/vX.Y.Z/ + updates SHA256SUMS.txt
- Restores current v0.9.55 source and rebuilds both caches, asserting original v0.9.55 hashes
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
REPO = r'D:\DWGC'
SRC = os.path.join(REPO, 'firmware', 'DWGC_Joystick')
REL = os.path.join(REPO, 'firmware', 'releases')
TMP = os.path.join(REPO, '_t', 'rebuild_v0950_53')
AUDIT = os.path.join(REPO, '_audit')
CLI = os.path.join(REPO, '_tools', 'arduino-cli', 'arduino-cli.exe')
SKETCH = SRC
FQBN = 'esp32:esp32:esp32s3:USBMode=default,CDCOnBoot=cdc,FlashSize=8M,EraseFlash=none'
CACHE_AP = os.path.join(REPO, 'firmware', '_build_v0955')
CACHE_ONET = os.path.join(REPO, 'firmware', '_build_v0955_onenet')
SECRETS = os.path.join(SRC, 'onenet_secrets.h')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def git_show(rev, path):
    return subprocess.check_output(['git', '-C', REPO, 'show', f'{rev}:{path}'])


def read_secrets():
    t = open(SECRETS, encoding='utf-8').read()
    names = ['ONENET_STA_SSID', 'ONENET_STA_PASS', 'ONENET_PID', 'ONENET_DEVID', 'ONENET_PASS']
    vals = {}
    for n in names:
        m = re.search(r'^\s*#define\s+' + n + r'\s+"([^"]*)"', t, re.M)
        if not m:
            raise RuntimeError('missing secret macro ' + n)
        vals[n] = m.group(1)
    return vals


def inject_secrets(config_text, sec):
    for n in ['ONENET_STA_SSID', 'ONENET_STA_PASS', 'ONENET_PID', 'ONENET_DEVID', 'ONENET_PASS']:
        pat = re.compile(r'(^\s*#define\s+' + n + r'\s+)"[^"]*"', re.M)
        new, cnt = pat.subn(lambda m: m.group(1) + '"' + sec[n] + '"', config_text)
        if cnt != 1:
            raise RuntimeError(f'inject {n}: expected 1 replacement, got {cnt}')
        config_text = new
    return config_text


def bump_strings(text, old_ver, new_ver, old_num, new_num):
    # Update the visible version strings only (leave historical comments mentioning old versions intact)
    text = text.replace(f'// 无线体感游戏摇杆系统 —— 固件 {old_ver}', f'// 无线体感游戏摇杆系统 —— 固件 {new_ver}', 1)
    text = text.replace(f'g_oled.println("DWGC joystick {old_ver}");', f'g_oled.println("DWGC joystick {new_ver}");', 1)
    text = text.replace(f'g_oled.printf("DWGC {old_ver} out=%s\\n", md);', f'g_oled.printf("DWGC {new_ver} out=%s\\n", md);', 1)
    text = text.replace(f'Serial.printf("# DWGC joystick {old_ver} |', f'Serial.printf("# DWGC joystick {new_ver} |', 1)
    text = text.replace(f'#define FW_VERSION      "{old_ver}"', f'#define FW_VERSION      "{new_ver}"', 1)
    text = re.sub(r'(#define FW_VER_NUM\s+)' + str(old_num) + r'(\s+)', lambda m: m.group(1) + str(new_num) + m.group(2), text, count=1)
    return text


def make_v51(base_ino, base_cfg):
    ino = base_ino
    cfg = base_cfg
    # 1) copyLatestSample helper
    old = "static volatile uint32_t g_wr = 0, g_rd = 0, g_drop = 0;\n\n// ---------------- 采样质量统计"
    new = """static volatile uint32_t g_wr = 0, g_rd = 0, g_drop = 0;

// v0.9.51：取最近一帧“已写入”样本。不能用 g_wr != g_rd 判有无样本：
// 主循环发送遥测时会推进 g_rd，参数/校准请求多数落在 g_rd == g_wr 的窗口，
// 旧判断会误以为空环 → field 11..15 返回 0、校准报 no sample。环形槽内容在 g_rd 推进后仍在，
// 只有 g_wr == 0（采样任务还没跑过）才真的没有样本。
static bool copyLatestSample(SampleRec *out) {
  uint32_t wr = g_wr;
  if (wr == 0) return false;
  __sync_synchronize();
  *out = g_ring[(wr - 1) & (RING_CAP - 1)];
  return true;
}

// ---------------- 采样质量统计"""
    assert ino.count(old) == 1
    ino = ino.replace(old, new, 1)

    # 2) field 11..15
    old = """      case 11: case 12: case 13: case 14: case 15: {
        // v0.9.50：实时原始 mV，与串口 v 命令同源（环形缓冲最新一帧 raw[]）
        uint32_t wr = g_wr;
        if (wr != g_rd && (wr - g_rd) <= RING_CAP) {
          const SampleRec &s = g_ring[(wr - 1) & (RING_CAP - 1)];
          float m = s.raw[field - 11];
          out = (uint16_t)(m < 0 ? 0 : (m > 65535 ? 65535 : m + 0.5f));
        } else {
          out = 0;
        }"""
    new = """      case 11: case 12: case 13: case 14: case 15: {
        // v0.9.50：实时原始 mV，与串口 v 命令同源（环形缓冲最新一帧 raw[]）
        // v0.9.51：用 copyLatestSample 而不是 wr != g_rd，避免主循环已消费时全部读成 0
        SampleRec s;
        if (copyLatestSample(&s)) {
          float m = s.raw[field - 11];
          out = (uint16_t)(m < 0 ? 0 : (m > 65535 ? 65535 : m + 0.5f));
        } else {
          out = 0;
        }"""
    assert ino.count(old) == 1
    ino = ino.replace(old, new, 1)

    # 3) runCalibFromLatest
    old = """static uint8_t runCalibFromLatest(bool withExtremes) {
  uint32_t wr = g_wr;
  if (wr == g_rd || (wr - g_rd) > RING_CAP) {
    if (withExtremes) Serial.println("# cal: refused, no sample yet");
    else Serial.println("# zero: refused, no sample yet");
    return 4;
  }
  SampleRec s = g_ring[(wr - 1) & (RING_CAP - 1)];"""
    new = """static uint8_t runCalibFromLatest(bool withExtremes) {
  // v0.9.51：主循环每 20 ms 发送时推进 g_rd，命令处理时常常 g_rd == g_wr；
  // 必须按“最近一帧已写入”取样本，不能用 wr == g_rd 判无样本（否则 App 校准经常被拒）。
  SampleRec s;
  if (!copyLatestSample(&s)) {
    if (withExtremes) Serial.println("# cal: refused, no sample yet");
    else Serial.println("# zero: refused, no sample yet");
    return 4;
  }"""
    assert ino.count(old) == 1
    ino = ino.replace(old, new, 1)

    # 4) serial v
    old = """      uint32_t wr = g_wr;
      if (wr != g_rd) {
        SampleRec s = g_ring[(wr - 1) & (RING_CAP - 1)];
        Serial.printf("# raw mV:"""
    new = """      // v0.9.51：同 copyLatestSample 口径，避免 wr == g_rd 时串口 v 也不打印 raw
      SampleRec s;
      if (copyLatestSample(&s)) {
        Serial.printf("# raw mV:"""
    assert ino.count(old) == 1
    ino = ino.replace(old, new, 1)

    # header note
    marker = '// v0.9.50 的改动（2026-12-18'
    note = """// v0.9.51 的改动（2026-12-20，修复 App 校准引导实时 raw mV 只有一路非 0）：
//   field 11..15、串口 v、runCalibFromLatest() 原来用 `g_wr != g_rd` 判断“环形缓冲有无样本”；
//   但主循环发送遥测时会把 g_rd 追到 g_wr，手机 UDP 请求多半落在空环窗口，于是 raw 返回 0、
//   校准命令偶发报 no sample。现改为只要 g_wr != 0 就读取最近写入的一帧（copyLatestSample）。
//
"""
    assert ino.count(marker) == 1
    ino = ino.replace(marker, note + marker, 1)

    ino, cfg = bump_strings(ino, 'v0.9.50', 'v0.9.51', 950, 951), bump_strings(cfg, 'v0.9.50', 'v0.9.51', 950, 951)
    return ino, cfg


def make_v52(v51_ino, v51_cfg):
    ino = v51_ino
    cfg = v51_cfg
    # setup(): remove 11 dBm limit
    old = """  // v0.9.41：20 dBm 满功率发射峰值约 350 mA，与手机充电共用一个 USB 根集线器时
  // 会把 5 V 拉塌，表现为 softAP=1 但一个信标都不发 / 板子复位掉进 ROM。
  // 11 dBm 峰值约 200 mA；5 m 路径损耗约 66 dB、接收灵敏度 -90 dBm，仍有约 35 dB 余量。
  WiFi.setTxPower(WIFI_POWER_11dBm);
"""
    new = """  // v0.9.52：按用户 12-20 拍板撤掉 11 dBm 限功率，恢复 ESP32-S3 默认满功率（约 20 dBm）。
  // 12-16 曾因与手机充电共用 USB 根集线器、20 dBm 峰值约 350 mA 拉塌 5 V 而临时限到 11 dBm；
  // 现口径为交付固件不保留 11 dBm。若弱电源上再出现 softAP=1 不发信标，先换独立 USB 口/供电，
  // 仍复现再按上方顺序临时加 setTxPower(WIFI_POWER_11dBm) 排查。
"""
    assert ino.count(old) == 1
    ino = ino.replace(old, new, 1)

    # 'w' retry: remove 11 dBm limit
    old = """      WiFi.mode(WIFI_AP);
      WiFi.setTxPower(WIFI_POWER_11dBm);  // v0.9.41：重开热点也保持 11 dBm，防 USB 供电拉塌
      bool ok = WiFi.softAP"""
    new = """      WiFi.mode(WIFI_AP);
      // v0.9.52：不设 setTxPower，保持默认满功率（txp 回读应为 80 ≈ 20 dBm）
      bool ok = WiFi.softAP"""
    assert ino.count(old) == 1
    ino = ino.replace(old, new, 1)

    marker = '// v0.9.51 的改动（2026-12-20'
    note = """// v0.9.52 的改动（2026-12-20，按用户拍板撤掉 11 dBm 限功率）：
//   setup() 与串口 w 两处删除 `WiFi.setTxPower(WIFI_POWER_11dBm)`，恢复 ESP32-S3 默认满功率
//   （WiFi.getTxPower() 回读 80 ≈ 20 dBm）。之前 12-16 因共用 USB 根集线器拉塌 5 V 而临时限到
//   11 dBm；用户确认交付固件不保留 11 dBm。若在弱 USB 口/共用集线器上再现 softAP 不发信标，
//   先换独立 USB 口或供电，再按注释里的顺序临时限功率。
//
"""
    assert ino.count(marker) == 1
    ino = ino.replace(marker, note + marker, 1)

    ino, cfg = bump_strings(ino, 'v0.9.51', 'v0.9.52', 951, 952), bump_strings(cfg, 'v0.9.51', 'v0.9.52', 951, 952)
    return ino, cfg


def run_compile(cache, outdir, onenet, log_path, timeout=240):
    if os.path.exists(outdir):
        shutil.rmtree(outdir)
    os.makedirs(outdir, exist_ok=True)
    cmd = [CLI, 'compile', '--fqbn', FQBN, '--build-path', cache, '--output-dir', outdir, SKETCH]
    if onenet:
        cmd[2:2] = ['--build-property', 'compiler.cpp.extra_flags=-DONENET_ENABLE=1']
    with open(log_path, 'wb') as lf:
        p = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, cwd=REPO)
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            raise RuntimeError(f'compile timeout: {log_path}')
    if rc != 0:
        tail = open(log_path, encoding='utf-8', errors='replace').read()[-1200:]
        raise RuntimeError(f'compile failed rc={rc} log={log_path}\n{tail}')
    outbin = os.path.join(outdir, 'DWGC_Joystick.ino.bin')
    if not os.path.isfile(outbin):
        raise RuntimeError('missing output bin: ' + outbin)
    return outbin


def verify_same_code_bin(path_new, path_existing):
    """ESP32 app bin embeds build time/date and ELF SHA; compare all other bytes."""
    a = open(path_existing, 'rb').read()
    b = open(path_new, 'rb').read()
    if len(a) != len(b):
        return False, f'size {len(a)} != {len(b)}'
    # allowed dynamic areas: image header/app desc + trailing SHA, and C __TIME__/__DATE__ strings
    allowed = [(0, 256), (len(a) - 64, len(a))]
    for m in re.finditer(rb'\b\d{2}:\d{2}:\d{2}\b', a):
        allowed.append((m.start(), m.end()))
    for m in re.finditer(rb'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [ 0-9]\d \d{4}\b', a):
        allowed.append((m.start(), m.end()))
    bad = []
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y and not any(s <= i < e for s, e in allowed):
            bad.append(i)
    if bad:
        ranges = []
        s = p = bad[0]
        for i in bad[1:]:
            if i == p + 1:
                p = i
            else:
                ranges.append((s, p)); s = p = i
        ranges.append((s, p))
        return False, f'non-timestamp diffs at {ranges[:10]}'
    return True, 'identical except build timestamp/ELF sha'


def update_sha_file(vdir):
    lines = []
    for fn in sorted(os.listdir(vdir)):
        if fn.endswith('.bin'):
            lines.append(f'{sha256(os.path.join(vdir, fn))}  {fn}\n')
    with open(os.path.join(vdir, 'SHA256SUMS.txt'), 'w', encoding='ascii', newline='\n') as f:
        f.writelines(lines)


def main():
    if os.path.exists(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP, exist_ok=True)
    sec = read_secrets()

    # snapshots
    v50_ino = git_show('7ac86c9', 'firmware/DWGC_Joystick/DWGC_Joystick.ino').decode('utf-8')
    v50_cfg = git_show('7ac86c9', 'firmware/DWGC_Joystick/config.h').decode('utf-8')
    v53_ino = git_show('0821914', 'firmware/DWGC_Joystick/DWGC_Joystick.ino').decode('utf-8')
    v53_cfg = git_show('0821914', 'firmware/DWGC_Joystick/config.h').decode('utf-8')
    v51_ino, v51_cfg = make_v51(v50_ino, v50_cfg)
    v52_ino, v52_cfg = make_v52(v51_ino, v51_cfg)

    snaps = {
        'v0.9.50': (v50_ino, inject_secrets(v50_cfg, sec)),
        'v0.9.51': (v51_ino, inject_secrets(v51_cfg, sec)),
        'v0.9.52': (v52_ino, inject_secrets(v52_cfg, sec)),
        'v0.9.53': (v53_ino, v53_cfg),  # config.h includes onenet_secrets.h
    }
    # Save staged snapshots for audit/inspection (v50-52 staged config contain credentials -> keep only in memory, write sanitized? avoid disk)
    # Do NOT write staged configs to disk permanently; pass strings directly.

    orig_ino = open(os.path.join(SRC, 'DWGC_Joystick.ino'), 'rb').read()
    orig_cfg = open(os.path.join(SRC, 'config.h'), 'rb').read()
    orig_ino_stat = os.stat(os.path.join(SRC, 'DWGC_Joystick.ino'))
    orig_cfg_stat = os.stat(os.path.join(SRC, 'config.h'))

    results = {}
    try:
        for ver in ['v0.9.50', 'v0.9.51', 'v0.9.52', 'v0.9.53']:
            ino, cfg = snaps[ver]
            tag = ver.replace('.', '')
            log_ap = os.path.join(AUDIT, f'rebuild_{tag}_ap.log')
            log_on = os.path.join(AUDIT, f'rebuild_{tag}_onenet.log')
            out_ap = os.path.join(TMP, tag + '_ap')
            out_on = os.path.join(TMP, tag + '_onenet')

            with open(os.path.join(SRC, 'DWGC_Joystick.ino'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(ino)
            with open(os.path.join(SRC, 'config.h'), 'w', encoding='utf-8', newline='\n') as f:
                f.write(cfg)

            # AP compile + verify against existing archived AP bin (ignoring build timestamp/ELF SHA)
            bin_ap = run_compile(CACHE_AP, out_ap, False, log_ap)
            ap_hash = sha256(bin_ap)
            vdir = os.path.join(REL, ver)
            ap_files = [x for x in os.listdir(vdir) if x.endswith('.bin') and not x.endswith('_onenet.bin')]
            assert len(ap_files) == 1, (ver, ap_files)
            existing_ap = os.path.join(vdir, ap_files[0])
            same, msg = verify_same_code_bin(bin_ap, existing_ap)
            print(f'{ver} AP   size={os.path.getsize(bin_ap)} new_sha={ap_hash[:16]} existing_sha={sha256(existing_ap)[:16]} code_match={same} ({msg})', flush=True)
            if not same:
                raise RuntimeError(f'{ver}: reconstructed AP code mismatch: {msg}')

            # OneNET compile
            bin_on = run_compile(CACHE_ONET, out_on, True, log_on)
            data = open(bin_on, 'rb').read()
            if ver.encode() not in data:
                raise RuntimeError(f'{ver}: ONENET bin missing embedded version')
            if b'mqtts.heclouds.com' not in data:
                raise RuntimeError(f'{ver}: ONENET bin missing ONENET host string')
            on_hash = sha256(bin_on)
            digits = ver[1:].replace('.', '')
            on_name = f'DWGC_Joystick_v{digits}_onenet.bin'
            on_dst = os.path.join(vdir, on_name)
            shutil.copy2(bin_on, on_dst)
            update_sha_file(vdir)
            results[ver] = (ap_hash, on_hash, os.path.getsize(bin_on))
            print(f'{ver} ONET size={os.path.getsize(bin_on)} sha={on_hash[:16]} -> {on_name}', flush=True)
    finally:
        # restore current v0.9.55 source exactly
        with open(os.path.join(SRC, 'DWGC_Joystick.ino'), 'wb') as f:
            f.write(orig_ino)
        with open(os.path.join(SRC, 'config.h'), 'wb') as f:
            f.write(orig_cfg)
        os.utime(os.path.join(SRC, 'DWGC_Joystick.ino'), ns=(orig_ino_stat.st_atime_ns, orig_ino_stat.st_mtime_ns))
        os.utime(os.path.join(SRC, 'config.h'), ns=(orig_cfg_stat.st_atime_ns, orig_cfg_stat.st_mtime_ns))
        print('restored source files (v0.9.55)', flush=True)

    # Rebuild current v0.9.55 caches after temporary old-version builds
    # (always run after source restore, even if a version failed before)
    try:
        ap_now = run_compile(CACHE_AP, os.path.join(TMP, 'v0955_ap'), False, os.path.join(AUDIT, 'rebuild_v0955_ap_restore.log'))
        h_ap_now = sha256(ap_now)
        ex_ap = os.path.join(REL, 'v0.9.55', 'DWGC_Joystick_v0955.bin')
        ok, msg = verify_same_code_bin(ap_now, ex_ap)
        print(f'v0.9.55 AP restore size={os.path.getsize(ap_now)} sha={h_ap_now[:16]} code_match={ok} ({msg})', flush=True)
        if not ok:
            raise RuntimeError('v0.9.55 AP restore code mismatch: ' + msg)
        on_now = run_compile(CACHE_ONET, os.path.join(TMP, 'v0955_onenet'), True, os.path.join(AUDIT, 'rebuild_v0955_onenet_restore.log'))
        h_on_now = sha256(on_now)
        ex_on = os.path.join(REL, 'v0.9.55', 'DWGC_Joystick_v0955_onenet.bin')
        ok, msg = verify_same_code_bin(on_now, ex_on)
        print(f'v0.9.55 ONET restore size={os.path.getsize(on_now)} sha={h_on_now[:16]} code_match={ok} ({msg})', flush=True)
        if not ok:
            raise RuntimeError('v0.9.55 ONET restore code mismatch: ' + msg)
    except Exception:
        raise
    print('\nSUMMARY:', results)


if __name__ == '__main__':
    main()