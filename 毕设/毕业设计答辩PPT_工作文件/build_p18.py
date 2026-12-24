# -*- coding: utf-8 -*-
# 第 18 页：v0.9.56 答辩基线轻量复测（RTT 单向延迟直方图）
import re
import sys

SKILL = r"C:\Users\Admin\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.skills\ppt"
sys.path.insert(0, SKILL)
from scripts.gen_svg_charts import chart_slide
from scripts.svg_lib.atomize_svg_to_slide import publish_slide

PRES = "KxQGsJ0iSl6d9SdJfwKc9Y2SnOf"
LOG = r"D:\DWGC\_t\serial_1m_rtt_20261224_1412.log"

text = open(LOG, encoding="utf-8", errors="ignore").read()
vals = [round(float(x) / 2.0, 3) for x in re.findall(r"rtt=\s*([0-9.]+)\s*ms", text)]
assert len(vals) == 571, len(vals)

PALETTE = {
    "ink": "#231E26",
    "accent": "#94196A",
    "secondary": "#7A7380",
    "bg": "#FDFCFA",
    "series": ["#94196A"],
}

frag = chart_slide(
    "histogram",
    x=56,
    y=112,
    width=470,
    height=300,
    values=vals,
    bins=24,
    x_title="单向延迟（ms，RTT / 2）",
    y_title="样本数",
    show_kde=True,
    show_mean=True,
    show_median=True,
    density=False,
    show_stats=False,
    palette=PALETTE,
)

PAGE_XML = """<slide xmlns="https://www.larkoffice.com/sml/2.0">
  <style>
    <fill>
      <fillColor color="rgb(253,252,250)"/>
    </fill>
  </style>
  <data>
    <shape type="text" topLeftX="56" topLeftY="22" width="520" height="22">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(148,25,106)" bold="true" letterSpacing="1" wrap="false">
        <p>04 · 实测与验证</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="42" width="790" height="46">
      <content textType="title" fontSize="30" fontFamily="思源宋体" color="rgb(35,30,38)" bold="true" wrap="false">
        <p>v0.9.56 答辩基线复测：100.03 fps，延迟抖动仍偏大</p>
      </content>
    </shape>
    <img src="GrAebBBbZoA7KyxTfnjc8aepnMc" topLeftX="878" topLeftY="22" width="26" height="26"/>
    <shape type="rect" topLeftX="56" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="227" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="398" topLeftY="98" width="164" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="568" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(148,25,106)"/></fill></shape>
    <shape type="rect" topLeftX="739" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="text" topLeftX="56" topLeftY="418" width="470" height="18">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>图 10　1 分钟复测的单向延迟分布（n = 571，RTT / 2，2 ms 分箱）</p>
      </content>
    </shape>
    <!-- citation: [19] -->
    <shape type="text" topLeftX="560" topLeftY="112" width="200" height="40">
      <content textType="body" fontSize="28" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>100.03 fps</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="150" width="344" height="34">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" lineSpacing="multiple:1.4">
        <p>UDP 7199 帧 / 71.97 s；静置 99.90、推杆 100.15 fps</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="190" width="200" height="40">
      <content textType="body" fontSize="28" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>缺 3 帧</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="228" width="344" height="34">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" lineSpacing="multiple:1.4">
        <p>0.04%（一处连续 3 帧，无乱序）；带宽 1.75 kB/s</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="268" width="220" height="40">
      <content textType="body" fontSize="28" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>HID 正常</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="306" width="344" height="34">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" lineSpacing="multiple:1.4">
        <p>枚举 HID\\VID_303A&amp;PID_1001&amp;MI_00，设备状态 OK</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="352" width="200" height="40">
      <content textType="body" fontSize="28" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>10.84 ms</p>
      </content>
    </shape>
    <shape type="text" topLeftX="560" topLeftY="390" width="344" height="44">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" lineSpacing="multiple:1.4">
        <p>RTT P50 / P95 35.29 / max 49.32 ms；σ 10.12、峰峰 48.06 → M12 / M13 未达</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="446" width="848" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>注 1：2026-12-24 14:12 烧录 v0.9.56 后 1 分钟轻量复测（COM14 串口 + UDP 同跑 72 s）；短样本只作方向性参考，不替代 10 min 正式复测。</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="468" width="848" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>注 2：原始日志 _t/serial_1m_rtt_20261224_1412.log，原始往返 P50 21.689 ms → 单向 10.84 ms；判据同第 17 页表 1。</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="508" width="560" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>重庆科技大学 · 毕业设计答辩｜无线体感游戏摇杆系统设计与实现</p>
      </content>
    </shape>
    <shape type="text" topLeftX="804" topLeftY="508" width="100" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" textAlign="right" wrap="false">
        <p><field type="slidenum"/></p>
      </content>
    </shape>
  </data>
  <note>
    <content textType="body">
      <p>这一页是今天刚做的：烧好 v0.9.56 之后，用串口加 UDP 同跑 72 秒的轻量复测。先说明，这是短样本，只能看方向，不能替代十分钟的正式复测。</p>
      <p>左边是 571 个单向延迟样本的直方图。大部分样本堆在 10 到 15 毫秒附近，但右边拖了一条很长的尾巴，一直拖到 49 毫秒。</p>
      <p>右边四个数字：UDP 100.03 帧每秒，缺 3 帧占 0.04%，HID 枚举正常，RTT 的 P50 是 10.84 毫秒，P95 35.29，最大 49.32，标准差 10.12，峰峰 48.06。</p>
      <p>按表 1 的判据，M12 和 M13 仍然未达。也就是说，v0.9.56 的功能和帧率是稳的，但延迟尾部抖动还没解决，这是后续最需要优化的地方。</p>
    </content>
  </note>
</slide>
"""

if __name__ == "__main__":
    r = publish_slide(PAGE_XML, frag, presentation=PRES, page=18)
    print(r.get("ok"), r.get("slide_id"))
    print("\n".join(r.get("summary", []))[:1200])
    if not r.get("ok"):
        print("ERRORS:", r.get("errors"))