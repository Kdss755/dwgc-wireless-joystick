# -*- coding: utf-8 -*-
# 生成 page-06.xml：功能结构 + BOM
import io

HEAD = '''<slide xmlns="https://www.larkoffice.com/sml/2.0">
  <style>
    <fill>
      <fillColor color="rgb(253,252,250)"/>
    </fill>
  </style>
  <data>
    <shape type="text" topLeftX="56" topLeftY="22" width="520" height="22">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(148,25,106)" bold="true" letterSpacing="1" wrap="false">
        <p>02 · 系统总体方案</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="42" width="790" height="46">
      <content textType="title" fontSize="30" fontFamily="思源宋体" color="rgb(35,30,38)" bold="true" wrap="false">
        <p>功能结构：五个固件模块 + 两个应用端，硬件 BOM 105 元</p>
      </content>
    </shape>
    <img src="GrAebBBbZoA7KyxTfnjc8aepnMc" topLeftX="878" topLeftY="22" width="26" height="26"/>
    <shape type="rect" topLeftX="56" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="227" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(148,25,106)"/></fill></shape>
    <shape type="rect" topLeftX="398" topLeftY="98" width="164" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="568" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="739" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <!-- citation: [4] -->
    <img src="I8FYb4Dvbou3Y3xEx2kcxIQandf" topLeftX="56" topLeftY="108" width="540" height="288"/>
    <shape type="text" topLeftX="56" topLeftY="398" width="540" height="18">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>图 2　系统功能结构：固件五个模块 + 两个应用端（上位机 / 移动端）</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="424" width="540" height="22">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false">
        <p>· 单主控省掉第二块 MCU 与 PCB 打样，调试只维护一条固件链路</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="450" width="540" height="22">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false">
        <p>· 现成模块插接，硬件成本压到 105 元（预算 120 元，余 15 元）</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="476" width="540" height="22">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false">
        <p>· 通用成品件可替换，坏哪块换哪块，不用整板重做</p>
      </content>
    </shape>
'''

ROWS = [
    ("ESP32-S3 N8R2 主控板", "32.0"),
    ("KY-023 摇杆模块 ×3", "10.2"),
    ("微动按键 ×3", "6.6"),
    ("OLED 0.96″ I²C", "13.0"),
    ("面包板 + 杜邦线 + 电阻", "10.2"),
    ("Type-C 数据线", "6.0"),
    ("USB 电压电流表", "12.0"),
    ("底座材料", "15.0"),
]

def row(i, name, price, bold=False, color="rgb(62,56,66)"):
    y = 142 + i * 25
    w = ' bold="true"' if bold else ''
    return (
        '    <shape type="text" topLeftX="620" topLeftY="%d" width="190" height="22">\n'
        '      <content textType="body" fontSize="14" fontFamily="思源黑体" color="%s"%s wrap="false">\n'
        '        <p>%s</p>\n'
        '      </content>\n'
        '    </shape>\n'
        '    <shape type="text" topLeftX="808" topLeftY="%d" width="96" height="22">\n'
        '      <content textType="body" fontSize="14" fontFamily="思源黑体" color="%s"%s textAlign="right" wrap="false">\n'
        '        <p>%s</p>\n'
        '      </content>\n'
        '    </shape>\n'
    ) % (y, color, w, name, y, color, w, price)

out = [HEAD]
out.append('''    <shape type="text" topLeftX="620" topLeftY="108" width="284" height="26">
      <content textType="body" fontSize="16" fontFamily="思源黑体" color="rgb(148,25,106)" bold="true" wrap="false">
        <p>硬件 BOM（元）</p>
      </content>
    </shape>
''')
out.append('    <shape type="rect" topLeftX="620" topLeftY="138" width="284" height="1"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>\n')
for i, (n, p) in enumerate(ROWS):
    out.append(row(i, n, p))
out.append('    <shape type="rect" topLeftX="620" topLeftY="344" width="284" height="1"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>\n')
out.append(row(len(ROWS), "合计", "105.0", bold=True, color="rgb(148,25,106)"))
out.append('''    <shape type="text" topLeftX="620" topLeftY="384" width="284" height="96">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" lineSpacing="multiple:1.7">
        <p>· 预算 120 元，结余 15 元（12.5%）</p>
        <p>· 主控板 32 元为最大单项，占三成</p>
        <p>· 充电宝与万用表为借用件，不计入 BOM</p>
        <p>· 底座材料 15 元已预留，外壳未加工</p>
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
      <p>左边是功能结构：固件五个模块——采样与滤波、按键与体感、协议与通信、配置与存储、输出控制；上面两个应用端是 Qt 上位机和安卓移动端。</p>
      <p>右边是硬件清单，合计 105 元，在 120 元预算内。选型三条理由：单主控、现成模块、通用可替换。</p>
      <p>充电宝和万用表是借用的，底座材料预留了 15 元但外壳还没加工。</p>
    </content>
  </note>
</slide>
''')

with io.open("page-06.xml", "w", encoding="utf-8") as f:
    f.write("".join(out))
print("written", sum(len(x) for x in out))