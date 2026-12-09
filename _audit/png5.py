import pymupdf, pathlib
W = pathlib.Path(r"D:\DWGC\_audit")
for tag in ("wps", "word"):
    p = W / f"f_{tag}.pdf"
    if not p.exists():
        continue
    pdf = pymupdf.open(str(p))
    n = len(pdf)
    for i in range(n):
        pdf[i].get_pixmap(dpi=80).save(str(W / f"f_{tag}_p{i+1}.png"))
    print(tag, n)
poster = W / "poster_new.png"
if poster.exists():
    poster.unlink()
print("ok")
