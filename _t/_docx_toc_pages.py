# -*- coding: utf-8 -*-
"""把静态目录里的页码改成当前实际排版页码（页码取自 Word 的 Information(3)，正文起页=1）"""
from docx import Document
from docx.oxml.ns import qn

DOC = r"D:\DWGC\项目问题与解决记录.docx"
OFFSET = 2  # 物理页 3 = 正文第 1 页

# 标题 -> 物理页（Word 实测，2026-12-10 最终版）
PHYS = {
    "1 编制说明": 3,
    "1.1 目的与范围": 3,
    "1.2 价值评级口径": 3,
    "1.3 判据来源": 3,
    "2 问题清单（按价值降序）": 3,
    "3 三个高价值决策的展开": 18,
    "3.1 任务书换版：从硬指标清单回到自定指标": 18,
    "3.2 四轴改造的连锁反应": 19,
    "3.3 ADC1 通道预算": 19,
    "4 尚未关闭的问题": 19,
    "5 防复发检查清单": 22,
    "附录 A　证据索引": 22,
}


def norm(s):
    return "".join(s.split()).replace("\u3000", "")


PAGES = {norm(k): v - OFFSET for k, v in PHYS.items()}

doc = Document(DOC)
hit, miss = 0, []
for p in doc.paragraphs:
    if not p.style.name.lower().startswith("toc"):
        continue
    ts = p._p.findall(".//" + qn("w:t"))
    if len(ts) < 2:
        continue
    label = norm("".join(t.text or "" for t in ts[:-1]))
    if label in PAGES:
        ts[-1].text = str(PAGES[label])
        hit += 1
    else:
        miss.append(label)

doc.save(DOC)
print("更新页码条目", hit)
if miss:
    print("未匹配：", miss)
