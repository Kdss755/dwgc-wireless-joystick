import docx
from docx.oxml.ns import qn
from lxml import etree
p = r"李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
d = docx.Document(p)
out=[]
s=d.sections[0]
out.append(f"page w={s.page_width.cm:.2f}h={s.page_height.cm:.2f} l={s.left_margin.cm:.2f} r={s.right_margin.cm:.2f} t={s.top_margin.cm:.2f} b={s.bottom_margin.cm:.2f}")
out.append("header:'%s' footer:'%s'" % (s.header.paragraphs[0].text if s.header.paragraphs else '', s.footer.paragraphs[0].text if s.footer.paragraphs else ''))
body=d.element.body
for i,ch in enumerate(body.iterchildren()):
    if i>4: break
    xml=etree.tostring(ch,pretty_print=True,encoding='unicode')
    # strip ns decls for brevity
    import re
    xml=re.sub(r' xmlns:[a-z0-9]+="[^"]*"','',xml)
    out.append(f"##### body child {i} #####\n{xml[:3000]}")
open('_t\cover.txt','w',encoding='utf-8').write("\n".join(out))
print("ok")
