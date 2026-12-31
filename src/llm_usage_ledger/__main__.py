import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

def load_jsonl(path):
    with Path(path).open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream if line.strip()]


def load_csv(path):
    required = {"model", "input_tokens", "output_tokens"}
    events = []
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        columns = reader.fieldnames or []
        missing = required.difference(columns)
        if missing:
            raise ValueError("Missing CSV columns: " + ", ".join(sorted(missing)))
        if len(set(columns)) != len(columns):
            raise ValueError("Duplicate CSV column names")
        for row in reader:
            line = reader.line_num
            if None in row or None in row.values():
                raise ValueError(f"CSV line {line}: field count does not match header")
            event = {"model": row["model"].strip()}
            if not event["model"]:
                raise ValueError(f"CSV line {line}: missing model")
            for key in ("input_tokens", "output_tokens"):
                value = row[key].strip()
                if not value.isdecimal():
                    raise ValueError(f"CSV line {line}: {key} must be a non-negative integer")
                event[key] = int(value)
            event["project"] = row.get("project", "").strip() or "default"
            if row.get("timestamp", "").strip():
                event["timestamp"] = row["timestamp"].strip()
            events.append(event)
    return events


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
    for key, v in sorted(groups.items()):
        label = "<br>".join(key.splitlines()).replace("|", r"\|")
        lines.append(f"| {label} | {v['requests']} | {v['input_tokens']:,} | {v['output_tokens']:,} | ${v['cost']:.4f} |")
    if budget is not None: lines += ["",f"Budget: ${budget:.2f} — {'⚠️ exceeded' if total>budget else '✅ within budget'}"]
    return "\n".join(lines)+"\n"

def main(argv=None):
    p=argparse.ArgumentParser(description="Track LLM usage and estimated cost locally"); sub=p.add_subparsers(dest="cmd",required=True)
    r = sub.add_parser("report")
    r.add_argument("events", help="usage events in CSV or JSONL format")
    r.add_argument("--pricing", required=True)
    r.add_argument("--budget", type=float)
    r.add_argument("--output")
    a = p.parse_args(argv)
    if Path(a.events).suffix.lower() == ".csv":
        try:
            events = load_csv(a.events)
        except (ValueError, csv.Error) as exc:
            p.error(str(exc))
    else:
        events = load_jsonl(a.events)
    pricing = json.loads(Path(a.pricing).read_text(encoding="utf-8"))
    text = markdown(summarize(calculate(events, pricing)), a.budget)
    if a.output: Path(a.output).write_text(text, encoding="utf-8")
    else: print(text)

if __name__ == "__main__": main()
