import json
c = json.load(open(r"D:\DWGC\_audit\content.json", encoding="utf-8"))
for k in ("frame0","frame2","frame3"):
    print("==",k)
    for i,it in enumerate(c[k]):
        if it["t"]=="tbl":
            print(i,"tbl rows",len(it["rows"]),"cols",len(it["rows"][0]))
            for r in it["rows"][:3]:
                print("   ", [x["text"][:12] for x in r])
        elif it["t"]=="img":
            print(i,"IMG",it["cx"],it["cy"])
        else:
            print(i,it["t"],"".join(r[0] for r in it["runs"])[:26])
