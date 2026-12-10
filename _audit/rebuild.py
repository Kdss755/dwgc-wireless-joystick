import sys, subprocess, copy
from docx import Document
from docx.oxml.ns import qn

BASE = r"D:\DWGC\王阳-2025520957-李阳-物联网（3+2）-2023-01.docx"
BAK = r"D:\DWGC\_audit\bak_before16.docx"

k1 = int(sys.argv[1]) if len(sys.argv) > 1 else 6
k2 = int(sys.argv[2]) if len(sys.argv) > 2 else 2

subprocess.run(["python", r"D:\DWGC\_audit\figedit.py"], check=True)
import importlib
sys.path.insert(0, r"D:\DWGC\_audit")
import tsplit_lib
importlib.reload(tsplit_lib)
