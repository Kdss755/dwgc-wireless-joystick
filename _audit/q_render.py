import fitz
import docx
from docx.oxml.ns import qn

# 用 Word COM 导 PDF
import win32com.client as win32

doc_path = r"D:\DWGC\无线体感游戏摇杆系统-工程方案与指标量化书.docx"
pdf_path = r"D:\DWGC\_audit\q.pdf"
word = win32.gencache.EnsureDispatch("Word.Application")
word.Visible = False
doc = word.Documents.Open(doc_path, ReadOnly=False)
doc.ExportAsFixedFormat(pdf_path, 17)
print("pages:", doc.ComputeStatistics(2))
doc.Close(False)
word.Quit()

pdf = fitz.open(pdf_path)
print("pdf pages", pdf.page_count)
for i in range(pdf.page_count):
    pg = pdf[i]
    pix = pg.get_pixmap(dpi=110)
    pix.save(r"D:\DWGC\_audit\q_p%d.png" % (i + 1))
