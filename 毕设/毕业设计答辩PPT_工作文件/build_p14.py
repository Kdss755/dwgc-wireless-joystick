# -*- coding: utf-8 -*-
# 第 14 页：云端与 OTA 流程（原生方框 + 箭头，非数据图）
import io

BOX_X = [56, 272, 488, 704]
BOX_W, BOX_H = 190, 68

def box(y, i, title, desc):
    x = BOX_X[i]
    return (
        '    <shape type="rect" topLeftX="%d" topLeftY="%d" width="%d" height="%d"><fill><fillColor color="rgb(243,228,236)"/></fill></shape>\n'
        '    <shape type="text" topLeftX="%d" topLeftY="%d" width="%d" height="52">\n'
        '      <content textType="body" fontSize="15" fontFamily="思源黑体" color="rgb(35,30,38)" bold="true" textAlign="center" lineSpacing="multiple:1.5">\n'
        '        <p><span color="rgb(148,25,106)">%s</span></p>\n'
        '        <p><span fontSize="14" bold="false" color="rgb(62,56,66)">%s</span></p>\n'
        '      </content>\n'
        '    </shape>\n'
    ) % (x, y, BOX_W, BOX_H, x + 6, y + 8, BOX_W - 12, title, desc)

def arrows(y):
    s = ""
    for gx in (248, 464, 680):
        s += (
            '    <shape type="text" topLeftX="%d" topLeftY="%d" width="22" height="30">\n'
            '      <content textType="body" fontSize="18" fontFamily="思源黑体" color="rgb(148,25,106)" bold="true" textAlign="center" wrap="false"><p>→</p></content>\n'
            '    </shape>\n'
        ) % (gx, y + 20)
    return s

HEAD = '''<slide xmlns="https://www.larkoffice.com/sml/2.0">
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
        <p>云端与 OTA：档案导出 143 ms，空板换机恢复 6.9 s</p>
      </content>
    </shape>
    <img src="GrAebBBbZoA7KyxTfnjc8aepnMc" topLeftX="878" topLeftY="22" width="26" height="26"/>
    <shape type="rect" topLeftX="56" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="227" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="398" topLeftY="98" width="164" height="2"><fill><fillColor color="rgb(148,25,106)"/></fill></shape>
    <shape type="rect" topLeftX="568" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <shape type="rect" topLeftX="739" topLeftY="98" width="165" height="2"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <!-- citation: [15] -->
    <shape type="text" topLeftX="56" topLeftY="106" width="848" height="40">
      <content textType="body" fontSize="15" fontFamily="思源黑体" color="rgb(62,56,66)" lineSpacing="multiple:1.6">
        <p>云端不是必需品：默认纯 AP 版完全离线可用；联网版（ONENET_ENABLE=1 可选编译）只做两件事——档案托管与远程升级，不改变主链路。</p>
      </content>
    </shape>
    <!-- citation: [15] -->
    <shape type="text" topLeftX="56" topLeftY="152" width="600" height="24">
      <content textType="body" fontSize="16" fontFamily="思源黑体" color="rgb(35,30,38)" bold="true" wrap="false">
        <p>A　档案导出与换机恢复（本地，纯 AP 版即可用）</p>
      </content>
    </shape>
'''

P14 = [HEAD]
P14.append(box(182, 0, "终端四套档案", "cfg_p1 … cfg_p4 打包"))
P14.append(box(182, 1, "导出 184 hex", "92 B 整包 + CRC16"))
P14.append(box(182, 2, "云端 / 本机保存", "OneNET 托管或离线留存"))
P14.append(box(182, 3, "空板换机恢复", "写入即生效，无需重校"))
P14.append(arrows(182))
P14.append('''    <!-- citation: [15] -->
    <shape type="text" topLeftX="56" topLeftY="258" width="848" height="20">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" wrap="false">
        <p>实测：导出 143 ms · 换机恢复 6.9 s · 92 B / 184 hex 带 CRC16 校验 → M33 达标</p>
      </content>
    </shape>
    <shape type="rect" topLeftX="56" topLeftY="290" width="848" height="1"><fill><fillColor color="rgb(228,220,224)"/></fill></shape>
    <!-- citation: [15] -->
    <shape type="text" topLeftX="56" topLeftY="298" width="700" height="24">
      <content textType="body" fontSize="16" fontFamily="思源黑体" color="rgb(35,30,38)" bold="true" wrap="false">
        <p>B　云端参数与 OTA（联网版；串口单字符指令触发）</p>
      </content>
    </shape>
''')
P14.append(box(326, 0, "F · 推四套档案", "一次推四套，923 B"))
P14.append(box(326, 1, "云端 OTA 拉取", "纯 AP 包约 1.09 MiB"))
P14.append(box(326, 2, "校验后重启升级", "错 CRC 不重启、不切分区"))
P14.append(box(326, 3, "R · 回退", "v0.9.37 → v0.9.36 成功"))
P14.append(arrows(326))
P14.append('''    <!-- citation: [15] -->
    <shape type="text" topLeftX="56" topLeftY="400" width="848" height="42">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(62,56,66)" lineSpacing="multiple:1.55">
        <p>12-15 实测：v0.9.35 → v0.9.36 约 15 s 拉完 1.09 MiB，重启升级、档案完好；12-21 v0.9.54 联网版复测：E 310 B ack 351 ms、F 280 ms、云端 OTA 纯 AP 包 26.1 s、R 回退成功。</p>
      </content>
    </shape>
    <shape type="text" topLeftX="56" topLeftY="446" width="848" height="18">
      <content textType="body" fontSize="14" fontFamily="思源黑体" color="rgb(122,115,128)" wrap="false">
        <p>图 9　档案导出 / 换机恢复（A）与云端参数 / OTA / 回退（B）流程；括号内为实测值</p>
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
      <p>云端我放在可选位置：默认的纯 AP 版本完全不依赖外网，答辩演示的就是这个版本；联网版单独编译，只做两件事。</p>
      <p>上面一行 A 是档案导出和换机恢复：四套档案打成 92 字节，导出成 184 个十六进制字符，带 CRC16，导出 143 毫秒；换一块空板写进去 6.9 秒就能恢复，不需要重新校准。</p>
      <p>下面一行 B 是联网版的云端指令：F 一次推四套档案，E 下发参数，OTA 拉纯 AP 包约 1.09 MiB，校验后重启升级；CRC 错了就拒绝、不重启也不切分区；R 可以回退，实测从 v0.9.37 退回 v0.9.36 成功。</p>
    </content>
  </note>
</slide>
''')

with io.open("page-14.xml", "w", encoding="utf-8") as f:
    f.write("".join(P14))
print("written")