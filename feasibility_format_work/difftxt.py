import pymupdf as fitz, difflib
a = fitz.open(r"D:\DWGC\feasibility_format_work\report_check3.pdf")[17].get_text().splitlines()
b = fitz.open(r"D:\DWGC\feasibility_format_work\embed_test.pdf")[17].get_text().splitlines()
print("old lines", len(a), "new lines", len(b))
for l in difflib.unified_diff(a, b, "old", "new", lineterm="", n=0):
    print(l)
