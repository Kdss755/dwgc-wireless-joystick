from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import re
from collections import Counter

P = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
d = Document(P)
body = d.element.body


def txt(p):
    return "".join(t.text or "" for t in p.iter(qn("w:t")))


paras = [p for p in body.iter(qn("w:p"))]
full = "\n".join(txt(p) for p in paras)

# 字数统计
def section_text(start_kw, end_kw):
    i = full.find(start_kw)
    j = full.find(end_kw)
    return full[i:j] if i >= 0 else ""


s1 = section_text("1.本课题的目的及意义", "2.本课题的任务")
s2 = section_text("2.本课题的任务", "3.完成本课题所需工作条件")
s3 = section_text("3.完成本课题所需工作条件", "指导教师意见")
cn1 = len(re.findall(r"[\u4e00-\u9fa5]", s1))
cn2 = len(re.findall(r"[\u4e00-\u9fa5]", s2))
cn3 = len(re.findall(r"[\u4e00-\u9fa5]", s3))
print("字数(汉字) §1=%d §2=%d §3=%d" % (cn1, cn2, cn3))

# 引用位置：句号后 vs 前
after_period = []
for p in paras:
    t = txt(p)
    for m in re.finditer(r"[。][\[［]", t):
        after_period.append(t[max(0, m.start() - 12):m.end() + 6])
print("句号后紧跟引用（应为0）", len(after_period))
for a in after_period[:5]:
    print("   ", a)

# 编号层次
pat = Counter()
for p in paras:
    t = txt(p).strip()
    if not t or len(t) > 60:
        continue
    if re.match(r"^（\d+）", t):
        pat["（n）"] += 1
    elif re.match(r"^\d+\.\d+\.\d+", t):
        pat["n.n.n"] += 1
    elif re.match(r"^\d+\.\d+", t):
        pat["n.n"] += 1
    elif re.match(r"^\d+、", t):
        pat["n、"] += 1
    elif re.match(r"^\(\d+\)", t):
        pat["(n)英文"] += 1
    elif re.match(r"^①", t):
        pat["①"] += 1
    elif re.match(r"^[1-9]\d*$", t):
        pat["纯数字"] += 1
print("编号样式", pat.most_common())

# 参考文献格式检查
refs = [txt(p).strip() for p in paras if re.match(r"^[\[［]\d+[\]］]", txt(p).strip())]
print("参考文献数", len(refs))
for r in refs:
    typ = re.findall(r"\[([A-Z]+)\]", r)
    print("  ", typ, r[:70])

# 图片资源大小
for rel in d.part.rels.values():
    if rel.reltype.endswith("/image"):
        part = rel.target_part
        try:
            from PIL import Image
            import io
            im = Image.open(io.BytesIO(part.blob))
            print("图片", part.partname, im.size)
        except Exception as e:
            print("图片", part.partname, len(part.blob), e)
