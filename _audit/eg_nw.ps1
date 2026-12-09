$app = New-Object -ComObject KWps.Application
$app.Visible=$false
$doc = $app.Documents.Open("D:\DWGC\李阳-2025520957-无线体感游戏摇杆系统-项目可行性报告-冯模板版-交叉引用.docx")
$doc.ExportAsFixedFormat("D:/DWGC/_audit/g_nw.pdf", 17)
$doc.Close(0)
$app.Quit()
