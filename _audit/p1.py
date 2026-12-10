p=r"D:\DWGC\_audit\mfig.py"
s=open(p,encoding="utf-8").read()
s=s.replace("\u4e3b\u94fe\uff0c\u4ea4\u4e92\u4e0e\u5b58\u50a8\u7aef\u7aef","X")
import re
s=re.sub(r"0\.95, \"(\u91c7\u96c6[^\"]*)\",\s*\n(\s*)ha=\"center\", va=\"center\", fontproperties=)FP9", lambda m: "0.95, \"" + m.group(1) + "\",\n" + m.group(2) + "ha=\"center\", va=\"center\", fontproperties=FP10", s)
open(p,"w",encoding="utf-8").write(s)
print("ok")
