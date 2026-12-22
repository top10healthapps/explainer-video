"""Append revision snapshots to DOC VIDEO. Resume interrupted writes by comparing prefixes."""
import json, os, urllib.request
from pathlib import Path

def api(path,data=None,method=None):
    token=os.environ.get("NOTION_TOKEN") or (Path.home()/".config/notion_sync/token").read_text().strip()
    req=urllib.request.Request("https://api.notion.com/v1/"+path,None if data is None else json.dumps(data).encode(),
        {"Authorization":"Bearer "+token,"Notion-Version":"2022-06-28","Content-Type":"application/json"},method=method)
    return json.load(urllib.request.urlopen(req,timeout=45))

def rich(s):
    return [{"type":"text","text":{"content":s}}]

def blocks(parent):
    path="blocks/"+parent+"/children?page_size=100"
    url=path
    while True:
        r=api(url)
        yield from r["results"]
        if not r["has_more"]: break
        url=path+"&start_cursor="+r["next_cursor"]

def content(b):
    return "".join(x["plain_text"] for x in b[b["type"]].get("rich_text",[]))

def sync(p,key):
    from review import FILES
    meta=json.loads((p/"doc.json").read_text())
    title,db=meta["title"],meta["database"]
    pages=api("databases/"+db+"/query",{"filter":{"property":"Video","title":{"equals":title}}})
    if len(pages["results"])>1: raise ValueError("Duplicate DOC title")
    props={k:{"rich_text":rich(v)} for k,v in meta["properties"].items()}
    props.update({"Video":{"title":rich(title)},"Status":{"status":{"name":"Scripting"}}})
    page=pages["results"][0] if pages["results"] else api("pages",{"parent":{"database_id":db},"properties":props})
    pid=page["id"]
    names=FILES+meta.get("archive",[])
    approval="approved-"+key+".json"
    approved=(p/approval).exists()
    if approved: names=names+[approval]
    state="Đã duyệt" if approved else "Chờ duyệt kịch bản"
    label=meta["version"]+" · "+state+" · "+key[:16]
    snapshot=p/"revisions"/key
    snapshot.mkdir(parents=True,exist_ok=True)
    items=[]
    for name in names:
        if Path(name).name!=name: raise ValueError(name)
        raw=(p/name).read_text()
        saved=snapshot/name
        if saved.exists() and saved.read_text()!=raw: raise ValueError("Archive changed")
        saved.write_text(raw)
        items.append(("heading_2",meta.get("labels",{}).get(name,name)))
        for para in raw.strip().split("\n\n"):
            if para.strip():
                items.extend(("paragraph",para[i:i+1600]) for i in range(0,len(para),1600))
    row=next((b for b in blocks(pid) if b["type"]=="toggle" and content(b)==label),None)
    if not row:
        row=api("blocks/"+pid+"/children",{"children":[{"type":"toggle","toggle":{"rich_text":rich(label)}}]},"PATCH")["results"][0]
    def check():
        actual=[(b["type"],content(b)) for b in blocks(row["id"])]
        if actual!=items[:len(actual)]: raise ValueError("Notion content differs; preserve manual edits")
        return len(actual)
    for i in range(check(),len(items),40):
        api("blocks/"+row["id"]+"/children",{"children":[{"type":t,t:{"rich_text":rich(s)}} for t,s in items[i:i+40]]},"PATCH")
    if check()!=len(items): raise ValueError("Incomplete Notion revision")
    receipt=dict(url=page["url"],digest=key,blocks=len(items),state=state)
    (p/"sync.json").write_text(json.dumps(receipt,ensure_ascii=False))
    print(receipt)
