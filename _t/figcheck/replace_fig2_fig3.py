import sys, zipfile, shutil
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
docx = Path(r'C:\Users\Admin\AppData\Local\Doubao\User Data\Default\DoubaoStorage\Aida\doubao-office\ai-edit\uZ2eOUk4bFeFNQLvbuC0QB8cXlW-1798115638365-mmcnzd05vm.docx')
img2 = Path(r'D:\DWGC\_t\figcheck\figs_simple\image2_connected.png')
img3 = Path(r'D:\DWGC\_t\figcheck\figs_simple\image3.png')

with zipfile.ZipFile(docx) as z:
    parts = {n: z.read(n) for n in z.namelist()}
parts['word/media/image2.png'] = img2.read_bytes()
parts['word/media/image3.png'] = img3.read_bytes()
with zipfile.ZipFile(docx, 'w', zipfile.ZIP_DEFLATED) as zo:
    for n, data in parts.items():
        zo.writestr(n, data)
print('replaced image2/image3 in', docx)
print('sizes:', len(parts['word/media/image2.png']), len(parts['word/media/image3.png']))