from fontTools.ttLib import TTFont, TTCollection
import os
paths = {
  "宋体 simsun.ttc": r"C:\Windows\Fonts\simsun.ttc",
  "黑体 simhei.ttf": r"C:\Windows\Fonts\simhei.ttf",
  "楷体 simkai.ttf": r"C:\Windows\Fonts\simkai.ttf",
  "隶书 SIMLI.TTF": r"C:\Windows\Fonts\SIMLI.TTF",
  "Times New Roman": r"C:\Windows\Fonts\times.ttf",
}
for k, p in paths.items():
    if not os.path.exists(p):
        print(k, "NOT FOUND"); continue
    try:
        f = TTCollection(p).fonts[0] if p.lower().endswith(".ttc") else TTFont(p, fontNumber=0)
        print("%-20s fsType=%s glyf=%s size=%.1fMB" % (k, f["OS/2"].fsType, "glyf" in f, os.path.getsize(p)/1e6))
    except Exception as e:
        print(k, "ERR", e)
