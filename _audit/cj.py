import json
C = json.load(open(r"D:\DWGC\_audit\content.json", encoding="utf-8"))
for it in C["frame1"] + C["frame2"]:
    if it["t"] == "tbl":
        print("TBL rows", len(it["rows"]), "cols", [len(r) for r in it["rows"]][:4])
        for r in it["rows"][:3]:
            print("   ", [c["text"][:20] for c in r])
