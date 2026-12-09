import shutil, copy
from lxml import etree
from docx import Document
from docx.oxml.ns import qn, nsdecls
from docx.oxml import parse_xml, OxmlElement

SRC = r"D:\DWGC\_audit\stage\s5.docx"
OUT = r"D:\DWGC\_audit\three_line.docx"
shutil.copyfile(SRC, OUT)
d = Document(OUT)
body = d.element.body

NS = ('xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
      'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')

CHOICE = (
    '<mc:Choice Requires="wps"><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0" '
    'simplePos="0" relativeHeight="251659264" behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1">'
    '<wp:simplePos x="0" y="0"/>'
    '<wp:positionH relativeFrom="page"><wp:align>center</wp:align></wp:positionH>'
    '<wp:positionV relativeFrom="page"><wp:posOffset>-342265</wp:posOffset></wp:positionV>'
    '<wp:extent cx="5715000" cy="254000"/><wp:effectExtent l="0" t="0" r="0" b="0"/>'
    '<wp:wrapNone/><wp:docPr id="9001" name="TextBoxTitle"/><wp:cNvGraphicFramePr/>'
    '<a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/wordprocessingShape">'
    '<wps:wsp><wps:cNvSpPr txBox="1"/><wps:spPr><a:xfrm><a:off x="0" y="0"/>'
    '<a:ext cx="5715000" cy="254000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
    '<a:noFill/><a:ln><a:noFill/></a:ln></wps:spPr><wps:txbx><w:txbxContent>'
    '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="360" w:lineRule="exact"/>'
    '<w:jc w:val="center"/></w:pPr>'
    '<w:r><w:rPr><w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/>'
    '<w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr>'
    '<w:t>项目可行性报告</w:t></w:r></w:p></w:txbxContent></wps:txbx>'
    '<wps:bodyPr rot="0" vert="horz" wrap="none" lIns="0" tIns="0" rIns="0" bIns="0" anchor="t" '
    'anchorCtr="0"><a:noAutofit/></wps:bodyPr></wps:wsp></a:graphicData></a:graphic></wp:anchor>'
    '</w:drawing></mc:Choice>')

FALLBACK = (
    '<mc:Fallback><w:pict><v:shape id="TextBoxTitleV" type="#_x0000_t202" '
    'style="position:absolute;margin-top:-27pt;margin-left:0;width:450pt;height:20pt;'
    'mso-position-horizontal:center;mso-position-horizontal-relative:page;'
    'mso-position-vertical-relative:page;z-index:251659264;mso-wrap-style:none" '
    'filled="f" stroked="f"><v:textbox inset="0,0,0,0"><w:txbxContent>'
    '<w:p><w:pPr><w:spacing w:before="0" w:after="0" w:line="360" w:lineRule="exact"/>'
    '<w:jc w:val="center"/></w:pPr>'
    '<w:r><w:rPr><w:rFonts w:ascii="宋体" w:hAnsi="宋体" w:eastAsia="宋体"/>'
    '<w:b/><w:bCs/><w:sz w:val="32"/><w:szCs w:val="32"/></w:rPr>'
    '<w:t>项目可行性报告</w:t></w:r></w:p></w:txbxContent></v:textbox></v:shape></w:pict></mc:Fallback>')

XML = ('<w:r xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office" '
       f'{NS}><mc:AlternateContent>{CHOICE}{FALLBACK}</mc:AlternateContent></w:r>')

tbl1 = [c for c in body if c.tag == qn("w:tbl")][0]
hc = tbl1.findall(qn("w:tr"))[0].findall(qn("w:tc"))[0]
p0 = hc.findall(qn("w:p"))[0]
run = etree.fromstring(XML)
idx = 1 if p0.find(qn("w:pPr")) is not None else 0
p0.insert(idx, run)
print("title box inserted")

# ---------- 统一各级框内大标题格式 ----------
def all_paras(doc):
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    yield p
    for p in doc.paragraphs:
        yield p

def ptext(p):
    return "".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip()


ref_p = None
for p in all_paras(d):
    if ptext(p).startswith("1.本课题"):
        ref_p = p._p
        break

def set_head(p, sz=30):
    pPr = p._p.find(qn("w:pPr"))
    if pPr is None:
        pPr = OxmlElement("w:pPr")
        p._p.insert(0, pPr)
    for tag in ("w:spacing", "w:ind", "w:jc"):
        el0 = pPr.find(qn(tag))
        if el0 is not None:
            pPr.remove(el0)
    pPr.append(parse_xml(f'<w:spacing {nsdecls("w")} w:before="80" w:after="140" w:line="440" w:lineRule="exact"/>'))
    pPr.append(parse_xml(f'<w:ind {nsdecls("w")} w:firstLine="0" w:firstLineChars="0"/>'))
    pPr.append(parse_xml(f'<w:jc {nsdecls("w")} w:val="left"/>'))
    for r in p._p.findall(qn("w:r")):
        if r.find(qn("w:drawing")) is not None or r.find(qn("w:pict")) is not None:
            continue
        if r.find("{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent") is not None:
            continue
        if not "".join(t.text or "" for t in r.findall(qn("w:t"))).strip():
            continue
        rPr = r.find(qn("w:rPr"))
        if rPr is None:
            rPr = OxmlElement("w:rPr")
            r.insert(0, rPr)
        for tag in ("w:rFonts", "w:b", "w:sz", "w:szCs"):
            el1 = rPr.find(qn(tag))
            if el1 is not None:
                rPr.remove(el1)
        rPr.insert(0, parse_xml(f'<w:rFonts {nsdecls("w")} w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="黑体"/>'))
        rPr.append(parse_xml(f'<w:b {nsdecls("w")}/>'))
        rPr.append(parse_xml(f'<w:sz {nsdecls("w")} w:val="{sz}"/>'))
        rPr.append(parse_xml(f'<w:szCs {nsdecls("w")} w:val="{sz}"/>'))

for t in d.tables:
    try:
        c0 = t.rows[0].cells[0]
    except Exception:
        continue
    ps = c0.paragraphs
    if not ps:
        continue
    s = ptext(ps[0])
    if s.startswith(("1.本课题", "2.本课题", "3.完成本课题", "指导教师意见")) or "1.本课题" in s:
        set_head(ps[0])
        print("head set:", s[:10])

# 参考文献左对齐
for p in all_paras(d):
    s = ptext(p)
    if s.startswith("[") and "]." in s[:8]:
        pPr = p._p.find(qn("w:pPr"))
        if pPr is None:
            continue
        jc = pPr.find(qn("w:jc"))
        if jc is not None:
            jc.set(qn("w:val"), "left")
        ind = pPr.find(qn("w:ind"))
        if ind is not None:
            ind.set(qn("w:firstLine"), "0")
            ind.set(qn("w:firstLineChars"), "0")
        hanging = pPr.find(qn("w:ind"))
        if hanging is not None:
            hanging.set(qn("w:left"), "0")

# ---------- 页码 ----------
# 找默认页脚部件
footers = {}
for rel in d.part.rels.values():
    if rel.reltype.endswith("/footer"):
        footers[rel.rId] = rel.target_part
print("footers:", list(footers))

target_footer = None
for s in d.sections:
    ftr = s.footer
    if not ftr.is_linked_to_previous:
        target_footer = ftr
        break

if target_footer is None:
    s = d.sections[0]
    s.footer.is_linked_to_previous = False
    target_footer = s.footer

el = target_footer._element
for p in list(el.findall(qn("w:p"))):
    el.remove(p)
p = parse_xml(f'<w:p {nsdecls("w")}><w:pPr><w:spacing w:before="0" w:after="0" w:line="260" w:lineRule="exact"/>'
              f'<w:jc w:val="center"/></w:pPr>'
              f'<w:fldSimple w:instr=" PAGE  \\* MERGEFORMAT "><w:r><w:rPr>'
              f'<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="宋体"/>'
              f'<w:sz w:val="21"/><w:szCs w:val="21"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple></w:p>')
el.append(p)
print("footer set on section", d.sections.index(next(s for s in d.sections if s.footer == target_footer)) if False else "?")

# 封面首页不同 + 正文首节页码从 1 开始
secs = d.sections
secs[0].different_first_page_header_footer = True
sect_elems = [s._sectPr for s in secs]
for sp in sect_elems[1:]:
    if sp.find(qn("w:pgNumType")) is None:
        sp.append(parse_xml(f'<w:pgNumType {nsdecls("w")} w:start="1"/>'))
        break

d.save(OUT)
print("saved")
