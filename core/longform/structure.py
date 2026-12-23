"""DOC chapter register. Save a versioned outline and verify a native Notion table."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from doc_sync import api, blocks, content, rich

def clock(t):
    seconds = int(t)
    return f"{seconds//60:02}:{seconds%60:02}"

def checked(data):
    rows = data["chapters"]
    end = data["seconds"]
    if not rows or rows[0]["start"] != 0 or not math.isfinite(end):
        raise ValueError("Start at zero and give a finite duration")
    table = [["Thời gian", "Chương", "Nội dung"]]
    for j, row in enumerate(rows):
        a = row["start"]
        b = rows[j+1]["start"] if j+1 < len(rows) else end
        if not a < b or not row["chapter"].strip() or not row["content"].strip():
            raise ValueError(f"Incomplete or unordered chapter {j+1}")
        table.append([clock(a)+" – "+clock(b), row["chapter"], row["content"]])
    return table

def save(p, sync=False):
    data = json.loads((p/"structure.json").read_text())
    table = checked(data)
    key = hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:12]
    heading = "Cấu trúc video · "+data["version"]+" · "+data["timing"]+" · "+key
    rows = ["| "+" | ".join(s.replace("|","\\|").replace("\n"," ") for s in r)+" |" for r in table]
    rows.insert(1,"|---|---|---|")
    body = "# "+heading+"\n\n"+"\n".join(rows)+"\n"
    (p/"structure.md").write_text(body)
    (p/"structures").mkdir(exist_ok=True)
    (p/"structures"/(key+".md")).write_text(body)
    if not sync:
        return
    pid = data["page_id"]
    old = next((x for x in blocks(pid) if x["type"]=="toggle" and content(x)==heading),None)
    if old is None:
        old = api("blocks/"+pid+"/children",{"children":[{"type":"toggle","toggle":{"rich_text":rich(heading)}}]},"PATCH")["results"][0]
    dest = "blocks/"+old["id"]+"/children"
    def values(block):
        return [[ "".join(t["plain_text"] for t in cell) for cell in r["table_row"]["cells"]] for r in blocks(block["id"])]
    existing = list(blocks(old["id"]))
    for i in range(0,len(table)-1,80):
        part = [table[0]] + table[1+i:81+i]
        if i//80 < len(existing):
            current = existing[i//80]
        else:
            children = [{"type":"table_row","table_row":{"cells":[rich(v) for v in r]}} for r in part]
            obj = {"type":"table","table":{"table_width":3,"has_column_header":True,"has_row_header":False,"children":children}}
            current = api(dest,{"children":[obj]},"PATCH")["results"][0]
        if current["type"] != "table" or values(current) != part:
            raise ValueError("Notion differs from vault. Preserve manual edits.")
    print(old["id"],len(table)-1,"chapters verified")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project",type=Path)
    parser.add_argument("--sync",action="store_true")
    a = parser.parse_args()
    save(a.project,a.sync)
