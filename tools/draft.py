"""Optional Ollama draft helper: reviewed sources in, untrusted draft out."""
import argparse, json, urllib.request
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("notes",type=Path,help="Local reviewed research notes with source identifiers")
p.add_argument("output",type=Path)
p.add_argument("--model",required=True,help="Installed Ollama model tag")
a=p.parse_args()
prompt=("Draft a historical documentary outline, narration and illustrative shot suggestions. "
        "Use only the supplied notes for factual claims; cite their IDs; mark gaps and disputes. "
        "Do not invent quotations. Output is an unreviewed draft. Notes follow:\n"+a.notes.read_text(encoding="utf-8"))
req=urllib.request.Request("http://127.0.0.1:11434/api/generate",data=json.dumps({"model":a.model,"prompt":prompt,"stream":False}).encode(),headers={"Content-Type":"application/json"})
with urllib.request.urlopen(req,timeout=1800) as f:
    response=json.load(f)["response"]
with a.output.open("x",encoding="utf-8") as f:
    f.write("UNREVIEWED LLM DRAFT\n\n"+response+"\n")
