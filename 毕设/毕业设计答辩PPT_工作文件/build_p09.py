# -*- coding: utf-8 -*-
# 第 9 页：滤波与群延迟（散点/阶跃响应图）
import csv
import sys

SKILL = r"C:\Users\Admin\AppData\Local\Doubao\User Data\Default\.doubao\agent_mode\workspace\.skills\ppt"
sys.path.insert(0, SKILL)
from scripts.gen_svg_charts import chart_slide
from scripts.svg_lib.atomize_svg_to_slide import publish_slide

PRES = "KxQGsJ0iSl6d9SdJfwKc9Y2SnOf"
CSV = r"D:\DWGC\_t\w0_m8_step_v0949.csv"

rows = list(csv.DictReader(open(CSV, encoding="utf-8")))
STEP = 400  # 阶跃后第一点
t0 = int(rows[STEP]["el_us"])
lo, hi = STEP - 25, STEP + 25  # -125 ms .. +125 ms
raw_pts, filt_pts = [], []
for i in range(lo, hi + 1):
    x = round((int(rows[i]["el_us"]) - t0) / 1000.0, 2)
    raw_pts.append({"x": x, "y": float(rows[i]["raw_mv"])})
    filt_pts.append({"x": x, "y": float(rows[i]["filt_mv"])})

PALETTE = {
    "ink": "#231E26",
    "accent": "#94196A",
    "secondary": "#7A7380",
    "bg": "#FDFCFA",
    "series": ["#B4ACB8", "#94196A"],
}

frag = chart_slide(
    "scatter",
    x=448,
    y=112,
    width=456,
    height=318,
    points=[
        {"name": "原始输入", "points": raw_pts, "fit": None},
        {"name": "滤波输出", "points": filt_pts, "fit": None},
    ],
    x_title="相对阶跃时刻 (ms)",
    y_title="ADC 读数 (mV)",
    fit=None,
    show_ci=False,
    end_labels=False,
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
        <p>03 · 关键设计与实现</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="42" width="790" height="46">
      <content textType="title" fontSize="30" fontFamily="思源宋体" color="rgb(35,30,38)" bold="true" wrap="false">
        <p>滤波：3 点滑动平均 + 一阶低通，群延迟 6.39 ms</p>
      </content>
    </shape>
    <img src="GrAebBBbZoA7KyxTfnjc8aepnMc" topLeftX="878" topLeftY="22" width="26" height="26"/>
    <shape type="rect" topLeftX="56" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="227" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="398" topLeftY="98" width="164" height="2"><fill><fillColor color="rgb(148,25,106)"/></fill></shape>
    <shape type="rect" topLeftX="568" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="739" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <!-- citation: [8] -->
    <shape type="text" topLeftX="56" topLeftY="110" width="368" height="70">
      <content textType="body" fontSize="15" fontFamily="思源黑体" color="rgb(62,56,66)" lineSpacing="multiple:1.7">
        <p>3 点滑动平均压毛刺，一阶低通收尾，代价是群延迟。实测 6.39 ms，理论 6.41 ms，只差 0.02 ms。</p>
      </content>
    </shape>
    <!-- citation: [8] -->
    <shape type="text" topLeftX="56" topLeftY="200" width="200" height="42">
      <content textType="body" fontSize="30" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>6.39 ms</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="242" width="370" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>阶跃实测，与理论 6.41 ms 相差 0.02 ms</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="280" width="200" height="42">
      <content textType="body" fontSize="30" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>9.91 ms</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="322" width="370" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>首拍 26.0% → 57.7% → 90.7%，三拍过九成</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="360" width="200" height="42">
      <content textType="body" fontSize="30" fontFamily="思源宋体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>3.3 ms</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="402" width="370" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>低通时间常数；采样 Ts = 5 ms，α ≈ 0.78</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="442" width="370" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>判据 ≤15 ms（任务书底线）→ 达标</p>
      </content>
    </shape>
    <shape type="text" topLeftX="448" topLeftY="436" width="456" height="18">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>图 5　阶跃响应：原始输入（灰）与滤波输出（紫红），每点 5 ms</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="476" width="848" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>数据源：_t/w0_m8_step_v0949.csv（v0.9.49 阶跃测试，12-17 记录；2000 点，输入 1650 → 2650 mV，阶跃点索引 400）</p>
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
      <p>无线的价值是免线缆，但延迟必须可控。滤波是延迟的主要来源：3 点滑动平均加上一阶低通，参数是一拍 5 毫秒、时间常数 3.3 毫秒。</p>
      <p>右边是实测的阶跃响应：灰线是 ADC 原始输入从 1650 跳到 2650 毫伏，紫红线是滤波输出。阶跃后第一拍到 26%，第二拍 57.7%，第三拍 90.7%，到九成用时 9.91 毫秒。</p>
      <p>群延迟实测 6.39 毫秒，理论值 6.41，只差 0.02 毫秒，远低于任务书 15 毫秒的底线。</p>
    </content>
  </note>
</slide>
"""

if __name__ == "__main__":
    r = publish_slide(PAGE_XML, frag, presentation=PRES, page=9)
    print(r.get("ok"), r.get("slide_id"))
    print("\n".join(r.get("summary", []))[:1200])
    if not r.get("ok"):
        print("ERRORS:", r.get("errors"))