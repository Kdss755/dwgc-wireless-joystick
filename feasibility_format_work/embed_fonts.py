# -*- coding: utf-8 -*-
import os, re, uuid, zipfile, io, tempfile
from lxml import etree
from fontTools import subset
from fontTools.ttLib import TTFont, TTCollection

SRC = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_修订版.docx"
DST = r"D:\DWGC\feasibility_format_work\embed_test.docx"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

FONTS = [
    ("宋体", r"C:\Windows\Fonts\simsun.ttc", 0),
    ("黑体", r"C:\Windows\Fonts\simhei.ttf", None),
    ("楷体", r"C:\Windows\Fonts\simkai.ttf", None),
    ("隶书", r"C:\Windows\Fonts\SIMLI.TTF", None),
    ("Times New Roman", r"C:\Windows\Fonts\times.ttf", None),
]

zin = zipfile.ZipFile(SRC)
chars = set()
for name in zin.namelist():
    if re.match(r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml$", name):
        root = etree.fromstring(zin.read(name))
        for t in root.iter(W + "t"):
            if t.text:
                chars.update(t.text)
chars.update("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,:;()[]%/-+*=<>\"' ")
chars.update("，。、；：？！“”‘’（）【】《》—…·～　")
print("unique chars:", len(chars))

def obfuscate(data, guid_hex):
    key = bytes.fromhex(guid_hex)[::-1]
    head = bytearray(data[:32])
    k = key * 2
    for i in range(len(head)):
        head[i] ^= k[i]
    return bytes(head) + data[32:]

tmpdir = tempfile.mkdtemp()
entries = []
for i, (fname, path, num) in enumerate(FONTS, start=1):
    src = path
    if num is not None:
        face = TTCollection(path).fonts[num]
        src = os.path.join(tmpdir, "f%d.ttf" % i)
        face.save(src)
    opts = subset.Options()
    opts.drop_tables += ["DSIG"]
    opts.notdef_outline = True
    opts.name_IDs = ["*"]
    opts.name_legacy = True
    opts.layout_features = ["*"]
    opts.hinting = False
    font = subset.load_font(src, opts)
    s = subset.Subsetter(options=opts)
    s.populate(unicodes={ord(c) for c in chars})
    s.subset(font)
    buf = io.BytesIO()
    font.save(buf)
    data = buf.getvalue()
    guid = uuid.uuid4().hex.upper()
    fontkey = "{%s-%s-%s-%s-%s}" % (guid[0:8], guid[8:12], guid[12:16], guid[16:20], guid[20:32])
    blob = obfuscate(data, guid)
    entries.append({"name": fname, "part": "word/fonts/font%d.odttf" % i,
                    "rid": "rIdFont%d" % i, "fontkey": fontkey, "blob": blob})
    print("  %-16s subset %.1f KB" % (fname, len(blob)/1024))

ft_root = etree.fromstring(zin.read("word/fontTable.xml"))
RELNS = "http://schemas.openxmlformats.org/package/2006/relationships"
rels_root = etree.Element("{%s}Relationships" % RELNS, nsmap={None: RELNS})
for e in entries:
    f_el = None
    for f in ft_root.findall(W + "font"):
        if f.get(W + "name") == e["name"]:
            f_el = f
            break
    if f_el is None:
        f_el = etree.SubElement(ft_root, W + "font")
        f_el.set(W + "name", e["name"])
    emb = etree.SubElement(f_el, W + "embedRegular")
    emb.set(R + "id", e["rid"])
    emb.set(W + "fontKey", e["fontkey"])
    rel = etree.SubElement(rels_root, "{%s}Relationship" % RELNS)
    rel.set("Id", e["rid"])
    rel.set("Type", "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font")
    rel.set("Target", "fonts/" + e["part"].split("/")[-1])
ft_xml = etree.tostring(ft_root, xml_declaration=True, encoding="UTF-8", standalone=True)
rels_xml = etree.tostring(rels_root, xml_declaration=True, encoding="UTF-8", standalone=True)

st_root = etree.fromstring(zin.read("word/settings.xml"))
if st_root.find(W + "embedTrueTypeFonts") is None:
    node = etree.Element(W + "embedTrueTypeFonts")
    sub = etree.Element(W + "saveSubsetFonts")
    anchor = st_root.find(W + "documentProtection")
    if anchor is not None:
        anchor.addprevious(node)
        anchor.addprevious(sub)
    else:
        zoom = st_root.find(W + "zoom")
        zoom.addnext(node)
        node.addnext(sub)
st_xml = etree.tostring(st_root, xml_declaration=True, encoding="UTF-8", standalone=True)

ct = zin.read("[Content_Types].xml").decode("utf-8")
if "odttf" not in ct:
    ct = re.sub(r"(<Types[^>]*>)", r'\1<Default Extension="odttf" ContentType="application/vnd.openxmlformats-officedocument.obfuscatedFont"/>', ct, count=1)

if os.path.exists(DST):
    os.remove(DST)
zout = zipfile.ZipFile(DST, "w", zipfile.ZIP_DEFLATED)
for item in zin.infolist():
    if item.filename == "word/_rels/fontTable.xml.rels":
        continue
    data = zin.read(item.filename)
    if item.filename == "[Content_Types].xml":
        data = ct.encode("utf-8")
    elif item.filename == "word/fontTable.xml":
        data = ft_xml
    elif item.filename == "word/settings.xml":
        data = st_xml
    zout.writestr(item, data)
zout.writestr("word/_rels/fontTable.xml.rels", rels_xml)
for e in entries:
    zout.writestr(e["part"], e["blob"])
zout.close()
print("written", DST, "%.1f MB" % (os.path.getsize(DST)/1e6))
