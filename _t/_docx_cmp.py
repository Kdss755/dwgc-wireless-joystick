import zipfile, re
def info(p):
    xml = zipfile.ZipFile(p).read("word/document.xml").decode("utf8")
    tbl = re.search(r"<w:tbl>.*?</w:tblGrid>", xml, re.S).group(0)
    print(p)
    print("  tblPr:", re.search(r"<w:tblPr>.*?</w:tblPr>", tbl, re.S).group(0)[:600])
    print("  gridCol:", re.findall(r'<w:gridCol[^>]*w:w="(\d+)"', tbl))
    # 第一行各单元格 tcW
    row1 = re.search(r"<w:tr[ >].*?</w:tr>", xml, re.S).group(0)
    print("  row1 tcW:", re.findall(r'<w:tcW[^>]*w:w="(-?\d+)"[^>]*w:type="(\w+)"', row1))
    print("  tblLayout:", re.findall(r'<w:tblLayout[^>]*/>', xml)[:3])
info(r"D:\DWGC\_t\项目问题与解决记录_备份_v12.docx")
info(r"D:\DWGC\项目问题与解决记录.docx")
