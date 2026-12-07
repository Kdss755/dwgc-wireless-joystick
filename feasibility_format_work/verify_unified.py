import zipfile
from lxml import etree
p = r"D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告_统一字体版.docx"
z = zipfile.ZipFile(p)
print("zip 完整性:", z.testzip())
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
root = etree.fromstring(z.read("word/document.xml"))
print("节数(sectPr):", len(root.findall(".//"+W+"sectPr")))
print("页面边框数:", len(root.findall(".//"+W+"pgBorders")))
print("表格数:", len(root.findall(".//"+W+"tbl")))
print("手动分页符:", len(root.findall(".//"+W+"br[" + "@"+W+"type='page']")))
