#!/usr/bin/env python3
import datetime as dt, html, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/"data"/"briefings.json"
FEEDS=[
("BBC World","https://feeds.bbci.co.uk/news/world/rss.xml"),
("Al Jazeera","https://www.aljazeera.com/xml/rss/all.xml"),
("CNA","https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml"),
("Malaysia","https://news.google.com/rss/search?q=Malaysia+politics&hl=en-MY&gl=MY&ceid=MY:en"),
("China","https://news.google.com/rss/search?q=China+foreign+policy&hl=en&gl=US&ceid=US:en"),
("Taiwan","https://news.google.com/rss/search?q=Taiwan+strait+politics&hl=en&gl=US&ceid=US:en"),
("United States","https://news.google.com/rss/search?q=United+States+politics+foreign+policy&hl=en&gl=US&ceid=US:en")]
def clean(v):
 v=html.unescape(re.sub(r"<[^>]+>"," ",v or ""))
 return re.sub(r"\s+"," ",v).strip()[:1000]
def get_items(name,url):
 req=urllib.request.Request(url,headers={"User-Agent":"Shijutong/1.0"})
 with urllib.request.urlopen(req,timeout=25) as response: root=ET.fromstring(response.read())
 out=[]
 for item in root.findall(".//item")[:20]:
  title,link=clean(item.findtext("title")),(item.findtext("link") or "").strip()
  if title and link.startswith("http"):
   out.append({"outlet":name,"title":title,"summary":clean(item.findtext("description")),"url":link,"published_at":clean(item.findtext("pubDate"))})
 return out
def get_output_text(data):
 if isinstance(data.get("output_text"),str): return data["output_text"]
 parts=[]
 for block in data.get("output",[]):
  for part in block.get("content",[]):
   if part.get("type")=="output_text": parts.append(part.get("text",""))
 return "\n".join(parts)
def main():
 key=os.environ.get("OPENAI_API_KEY","").strip()
 if not key:
  raise RuntimeError("OPENAI_API_KEY is missing. Add it under Settings > Secrets and variables > Actions as OPENAI_API_KEY; refusing to report a successful run with stale briefing data.")
 items=[]
 for name,url in FEEDS:
  try: items.extend(get_items(name,url))
  except Exception as exc: print("Feed skipped:",name,str(exc),file=sys.stderr)
 unique=[]; seen=set()
 for item in items:
  k=item["url"].split("?")[0]
  if k not in seen: seen.add(k); unique.append(item)
 if not unique: raise RuntimeError("No RSS items fetched; live content preserved.")
 old=json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {}
 previous=[x.get("title","") for x in old.get("briefings",[])[:25]]
 now=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).strftime("%Y-%m-%d %H:%M MYT")
 instructions="""你是时局通国际政治新闻编辑。根据RSS线索并使用web_search核实重大事件。简体中文，覆盖马来西亚、中国、台湾、美国，并分析对马来西亚与东南亚影响。只写过去48小时内有实质意义的新进展，避免重复。严格区分confirmed_facts事实、parties_claims各方说法、analysis分析判断、malaysia_impact影响。每条简报必须至少有一个真实HTTPS来源链接；无法核实则不写成事实，不编造数字、引语、日期或来源。宁缺毋滥。只输出JSON：{"updated_at":"时间","briefings":[{"region":"区域","title":"标题","summary":"摘要","confirmed_facts":["事实"],"parties_claims":["说法"],"analysis":["分析"],"malaysia_impact":"影响","published_at":"日期","sources":[{"name":"来源","url":"https://...","published_at":"日期"}]}],"watch_next":[{"title":"事项","detail":"说明"}],"sources":[{"name":"来源","url":"https://..."}]}。"""
 payload={"model":(os.environ.get("OPENAI_MODEL") or "gpt-6.3-astra"),"tools":[{"type":"web_search"}],"input":[{"role":"developer","content":[{"type":"input_text","text":instructions}]},{"role":"user","content":[{"type":"input_text","text":json.dumps({"current_malaysia_time":now,"previous_titles_to_avoid":previous,"rss_items":unique[:60]},ensure_ascii=False)}]}]}
 req=urllib.request.Request("https://api.openai.com/v1/responses",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
 with urllib.request.urlopen(req,timeout=180) as response: result=json.loads(response.read())
 raw=get_output_text(result).strip()
 raw=raw.removeprefix(chr(96)*3+"json").removesuffix(chr(96)*3).strip()
 generated=json.loads(raw)
 valid=[]
 for brief in generated.get("briefings",[]):
  sources=[s for s in brief.get("sources",[]) if str(s.get("url","")).startswith("https://")]
  if brief.get("title") and sources: brief["sources"]=sources; valid.append(brief)
 if not valid: raise RuntimeError("No sourced briefings returned; live data preserved.")
 new_titles={x.get("title","").lower() for x in valid}
 merged=valid+[b for b in old.get("briefings",[]) if b.get("title","").lower() not in new_titles]
 sources=[]; known=set()
 for brief in merged:
  for source in brief.get("sources",[]):
   url=source["url"]
   if url not in known: known.add(url); sources.append({"name":source.get("name","Source"),"url":url})
 output={"updated_at":generated.get("updated_at",now),"briefings":merged[:24],"watch_next":generated.get("watch_next",[])[:12],"sources":sources[:40]}
 DATA.parent.mkdir(parents=True,exist_ok=True)
 DATA.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
 print("Prepared",len(valid),"new sourced briefings.")
if __name__=="__main__": main()
