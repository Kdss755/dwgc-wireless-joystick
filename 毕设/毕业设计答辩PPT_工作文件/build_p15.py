# -*- coding: utf-8 -*-
# 第 15 页：31 项指标总账矩阵 + 未达/部分项明细表
import io

PLUM = "148,25,106"
WARN = "178,58,47"
PARTIAL = "168,118,30"
INK = "35,30,38"
BODY = "62,56,66"
MUTED = "122,115,128"
RULE = "228,220,224"

STATUS = {"ok": ("rgb(%s)" % PLUM, "达标"), "bad": ("rgb(%s)" % WARN, "未达"), "part": ("rgb(%s)" % PARTIAL, "部分")}
ITEMS = {
    "M1": "bad", "M2": "ok", "M3": "ok", "M4": "ok", "M5": "ok", "M6": "ok", "M7": "ok", "M8": "ok",
    "M9": "ok", "M10": "ok", "M11": "ok", "M12": "bad", "M13": "bad", "M14": "bad", "M15": "ok", "M16": "ok",
    "M17": "ok", "M18": "ok", "M19": "ok", "M20": "ok", "M21": "ok", "M22": "ok", "M23": "bad", "M24": "ok",
    "M26": "ok", "M27": "ok", "M28": "part", "M29": "ok", "M30": "ok", "M32": "ok", "M33": "ok",
}
ROW1 = ["M%d" % i for i in range(1, 17)]
ROW2 = ["M%d" % i for i in range(17, 25)] + ["M%d" % i for i in range(26, 31)] + ["M32", "M33"]

assert len(ROW1) + len(ROW2) == 31 and len(ITEMS) == 31
assert sum(1 for v in ITEMS.values() if v == "ok") == 25
assert sum(1 for v in ITEMS.values() if v == "bad") == 5
assert sum(1 for v in ITEMS.values() if v == "part") == 1

CW, CH, STEP = 47, 36, 50

def cell(x, y, name):
    color, _ = STATUS[ITEMS[name]]
    return (
        '    <shape type="rect" topLeftX="%d" topLeftY="%d" width="%d" height="%d"><fill><fillColor color="%s"/></fill></shape>\n'
        '    <shape type="text" topLeftX="%d" topLeftY="%d" width="%d" height="22">\n'
        '      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(255,255,255)" bold="true" textAlign="center" wrap="false"><p>%s</p></content>\n'
        '    </shape>\n'
    ) % (x, y, CW, CH, color, x, y + 7, CW, name)

out = []
out.append('''<slide xmlns="https://www.larkoffice.com/sml/2.0">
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
        <p>指标总账：31 项量化指标，25 达标 / 5 未达 / 1 部分</p>
      </content>
    </shape>
    <img src="GrAebBBbZoA7KyxTfnjc8aepnMc" topLeftX="878" topLeftY="22" width="26" height="26"/>
    <shape type="rect" topLeftX="56" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="227" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="398" topLeftY="98" width="164" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="568" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(148,25,106)"/></fill></shape>
    <shape type="rect" topLeftX="739" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
''')
# 矩阵两行
for i, name in enumerate(ROW1):
    out.append(cell(56 + i * STEP, 126, name))
for i, name in enumerate(ROW2):
    out.append(cell(56 + i * STEP, 165, name))
# 图例
out.append('''    <shape type="rect" topLeftX="56" topLeftY="214" width="12" height="12"><fill><fillColor color="rgb(148,25,106)"/></fill></shape>
    <shape type="text" topLeftX="74" topLeftY="209" width="90" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false"><p>达标 25 项</p></content>
    </shape>
    <shape type="rect" topLeftX="180" topLeftY="214" width="12" height="12"><fill><fillColor color="rgb(178,58,47)"/></fill></shape>
    <shape type="text" topLeftX="198" topLeftY="209" width="320" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false"><p>未达 5 项：M1　M12　M13　M14　M23</p></content>
    </shape>
    <shape type="rect" topLeftX="520" topLeftY="214" width="12" height="12"><fill><fillColor color="rgb(168,118,30)"/></fill></shape>
    <shape type="text" topLeftX="538" topLeftY="209" width="130" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false"><p>部分 1 项：M28</p></content>
    </shape>
    <shape type="text" topLeftX="640" topLeftY="209" width="264" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" textAlign="right" wrap="false"><p>注：M25、M31 已删除，不计入</p></content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="236" width="500" height="20">
      <content textType="body" fontSize="15" fontFamily="思源黑体" color="rgb(35,30,38)" bold="true" wrap="false"><p>未达 / 部分项明细（实测值与判据）</p></content>
    </shape>
''')
ROWS = [
    ("M1", "采样抖动", "最差 −808 / +806 µs；典型 6~8 µs", "抖动 ≤±0.8 ms", "bad", "未达"),
    ("M12", "端到端延迟", "P50 2.08~2.09；max 33.65/42.09/45.10 ms", "P50≤15、P95≤28、max≤45", "bad", "未达"),
    ("M13", "延迟稳定性", "σ 达标；三轮峰峰 3/3 超 30 ms", "σ≤8、峰峰≤30 ms", "bad", "未达"),
    ("M14", "5 m 丢包率", "三轮 20.92 / 27.74 / 20.30%，中位 20.92%", "≤1%（9 类底线）", "bad", "未达"),
    ("M23", "分钟级漂移", "σ 33.5/31.5/31.5/40.7/28.5 mV，4/5 路超", "每路 σ≤31 mV", "bad", "未达"),
    ("M28", "休眠与唤醒", "30 s 进睡达标；唤醒中位 837 ms", "唤醒 ≤300 ms（附加）", "part", "部分"),
]
out.append('    <table topLeftX="56" topLeftY="260" width="848" height="204">\n      <colgroup>\n        <col width="56"/>\n        <col width="128"/>\n        <col width="334"/>\n        <col width="226"/>\n        <col width="104"/>\n      </colgroup>\n')
out.append('      <tr height="30">')
for t in ["编号", "指标", "实测结果", "判据", "结论"]:
    out.append('<td><fill><fillColor color="rgb(148,25,106)"/></fill><content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(255,255,255)" bold="true" textAlign="left"><p>%s</p></content></td>' % t)
out.append('</tr>\n')
for code, name, meas, crit, st, verdict in ROWS:
    col = STATUS[st][0]
    out.append('      <tr height="29">')
    out.append('<td><content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(35,30,38)" bold="true" textAlign="left"><p>%s</p></content></td>' % code)
    out.append('<td><content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" textAlign="left"><p>%s</p></content></td>' % name)
    out.append('<td><content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" textAlign="left"><p>%s</p></content></td>' % meas)
    out.append('<td><content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" textAlign="left"><p>%s</p></content></td>' % crit)
    out.append('<td><content textType="body" fontSize="14" fontFamily="思源黑体" color="%s" bold="true" textAlign="center"><p>%s</p></content></td>' % (col, verdict))
    out.append('</tr>\n')
out.append('''    </table>
    <shape type="text" topLeftX="56" topLeftY="468" width="848" height="36">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" lineSpacing="multiple:1.35">
        <p>注 1：按任务书 9 类底线复核 → 8 类达标、仅 M14 未达；M1、M12、M23、M28 属量化附加口径，不改变任务书结论。</p>
        <p>注 2：12-20 旧总账为 26 达标 / 4 未达 / 1 部分（当时 M13 按 P99 判达标），已按《工程方案与指标量化书》表 1 改判。</p>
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
      <p>这是全部 31 项量化指标的总账：紫红是达标，25 项；红色是未达，5 项，M1、M12、M13、M14、M23；金色是部分达标，M28。</p>
      <p>未达的几项我不回避：M14 是 5 米距离下 Wi-Fi 丢包，三轮都在 20% 以上，距离和环境是硬限制；M12 和 M13 是端到端延迟的尾部和抖动，P50 很好，但最大帧和峰峰值超标；M1 是采样抖动在 Wi-Fi 负载和刷屏时最差到了 ±808 微秒；M23 是分钟级的慢漂，五路里四路超了 31 毫伏。</p>
      <p>另外两个口径要说明：按任务书的 9 类底线复核，是 8 类达标、仅 M14 未达；12 月 20 日的旧总账是 26、4、1，当时 M13 按 P99 判了达标，现在按量化书表 1 统一改判，所以是 25、5、1。</p>
    </content>
  </note>
</slide>
''')

with io.open("page-15.xml", "w", encoding="utf-8") as f:
    f.write("".join(out))
print("ok cells:", len(ROW1) + len(ROW2))