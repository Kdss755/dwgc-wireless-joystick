import pymupdf as fitz, difflib
a = fitz.open(r"D:\DWGC\feasibility_format_work\report_check3.pdf")[0].get_text().splitlines()
b = fitz.open(r"D:\DWGC\feasibility_format_work\embed_test.pdf")[0].get_text().splitlines()
print("old:", a)
print("new:", b)
print("---- diff ----")
for l in difflib.unified_diff(a, b, lineterm="", n=0):
    print(l)
