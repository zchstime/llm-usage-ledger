import argparse, json
from collections import defaultdict
from pathlib import Path

def load_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]

def calculate(events, pricing):
    rows=[]
    for e in events:
        rate=pricing.get(e["model"],{})
        prompt=int(e.get("input_tokens",0)); output=int(e.get("output_tokens",0))
        cost=prompt/1_000_000*float(rate.get("input_per_million",0))+output/1_000_000*float(rate.get("output_per_million",0))
        rows.append({**e,"cost":round(cost,6)})
    return rows

def summarize(rows):
    groups=defaultdict(lambda:{"requests":0,"input_tokens":0,"output_tokens":0,"cost":0.0})
    for r in rows:
        key=f"{r.get('project','default')} / {r['model']}"; g=groups[key]; g["requests"]+=1; g["input_tokens"]+=r.get("input_tokens",0); g["output_tokens"]+=r.get("output_tokens",0); g["cost"]+=r["cost"]
    return groups

def markdown(groups,budget=None):
    total=sum(x["cost"] for x in groups.values()); lines=["# LLM Usage Report",f"\n**Estimated total: ${total:.4f}**\n","| Project / model | Requests | Input | Output | Cost |","|---|---:|---:|---:|---:|"]
    lines += [f"| {k} | {v['requests']} | {v['input_tokens']:,} | {v['output_tokens']:,} | ${v['cost']:.4f} |" for k,v in sorted(groups.items())]
    if budget is not None: lines += ["",f"Budget: ${budget:.2f} — {'⚠️ exceeded' if total>budget else '✅ within budget'}"]
    return "\n".join(lines)+"\n"

def main(argv=None):
    p=argparse.ArgumentParser(description="Track LLM usage and estimated cost locally"); sub=p.add_subparsers(dest="cmd",required=True)
    r=sub.add_parser("report"); r.add_argument("events"); r.add_argument("--pricing",required=True); r.add_argument("--budget",type=float); r.add_argument("--output")
    a=p.parse_args(argv); pricing=json.loads(Path(a.pricing).read_text()); text=markdown(summarize(calculate(load_jsonl(a.events),pricing)),a.budget)
    if a.output: Path(a.output).write_text(text)
    else: print(text)

if __name__ == "__main__": main()
