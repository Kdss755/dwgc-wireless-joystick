import pymupdf
doc = pymupdf.open(r"D:\DWGC\_audit\rev.pdf")
keys = ["2.2.7","表2.1","表2.3","表2.3  主要指标与验证方法（续）","3.2 解决办法","八项功能"]
for i in range(doc.page_count):
    t = doc[i].get_text()
    hit = [k for k in keys if k in t]
    if hit:
        print(i+1, hit)
