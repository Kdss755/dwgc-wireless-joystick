import docx
from docx.oxml.ns import qn

d = docx.Document(r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx")


def it():
    for tb in d.element.body.iter(qn("w:tbl")):
        for tr in tb.findall(qn("w:tr")):
            for tc in tr.findall(qn("w:tc")):
                for p in tc.findall(qn("w:p")):
                    yield p


want = ["0.2 ms", "4.8", "α≈0.51", "11.9", "4210", "1 ms 以内", "16 B，携带", "GPIO8", "GPIO9",
        "GPIO16", "12 位 ADC 多通道同步", "60 帧/s", "≤2 s（退避", "≤30 s（四轴", "2%、窗口 60 s", "1 ms", "同步采样"]
for p in it():
    t = "".join(x.text or "" for x in p.iter(qn("w:t"))).strip()
    if t and any(w in t for w in want):
        print("-", t[:230])
