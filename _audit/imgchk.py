import zipfile, io
from PIL import Image
p = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
z = zipfile.ZipFile(p)
for name in ("word/media/image1.png", "word/media/image2.png"):
    im = Image.open(io.BytesIO(z.read(name)))
    print(name, im.size, im.info.get("dpi"))
    im.save(r"D:\DWGC\_audit\chk_%s" % name.split("/")[-1])
