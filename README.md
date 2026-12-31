<p align="center"><img src="assets/banner.svg" alt="LLM Usage Ledger" width="100%"></p>

# LLM Usage Ledger

> Track model tokens and costs from local JSONL or CSV logs without sending usage data anywhere.

[![CI](https://github.com/zchstime/llm-usage-ledger/actions/workflows/ci.yml/badge.svg)](https://github.com/zchstime/llm-usage-ledger/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](pyproject.toml)
[![Zero dependencies](https://img.shields.io/badge/runtime_dependencies-0-16a34a)](pyproject.toml)
[![MIT](https://img.shields.io/badge/license-MIT-f59e0b)](LICENSE)

LLM Usage Ledger is a focused, privacy-friendly command-line tool that solves one recurring problem without an account, API key, or opaque cloud workflow. The core is intentionally small enough to audit and useful enough to run immediately.

## Why this exists

Track model tokens and costs from local JSONL or CSV logs without sending usage data anywhere. Most tools in this category either upload sensitive inputs or hide simple logic behind a subscription. This project keeps the workflow local, the output portable, and every decision explainable.

## Highlights

- Provider-neutral JSONL and CSV event formats
- User-controlled pricing configuration
- Cost breakdown by model and project
- Daily and monthly aggregation
- Budget warnings without network access
- Python standard library only at runtime

## Quick start

```bash
git clone https://github.com/zchstime/llm-usage-ledger.git
cd llm-usage-ledger
python -m pip install -e .

llm-ledger report examples/usage.jsonl --pricing examples/pricing.json
```

Try the safe synthetic data under [`examples/`](examples/) or run `llm-ledger --help` for every option.

## Import CSV events

Run `llm-ledger report examples/usage.csv --pricing examples/pricing.json`.
Files ending in `.csv` use a UTF-8 header row and one request per record.
The columns can appear in any order:

- `model`: a nonempty model name matching your pricing file.
- `input_tokens` and `output_tokens`: non-negative integer counts.
- `project` (optional): the group label, defaulting to `default` when omitted or blank.
- `timestamp` (optional): recorded as text.

Extra columns are ignored. Quote values containing commas or double quotes
using standard CSV quoting. Other filenames still use the JSONL reader.

## How it works

```text
local input → deterministic analysis → evidence-rich report → portable output
```

The default path performs no network requests. Rules live in ordinary Python and reports point back to the evidence that triggered them, making the tool easy to understand, fork, and improve.

## Who it is for

- People who want a useful result in under a minute
- Developers adding a lightweight quality gate to CI
- Privacy-conscious users who prefer inspectable local tools
- Contributors looking for a compact, approachable Python project

## Test

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

CI tests Python 3.11, 3.12, and 3.13. The repository includes synthetic fixtures so contributors can reproduce behavior without private data.

## Privacy and limitations

Inputs stay on your machine in the default workflow. Generated reports can still contain excerpts from source files, so review them before sharing. Heuristics favor transparent, conservative results over pretending to be infallible.

## Roadmap

- More import and export formats
- A documented rule/plugin interface
- Optional local-model enrichment behind an explicit flag
- Community fixtures for additional real-world edge cases

Have an idea that would make this part of your daily workflow? Open a feature request. If the project saves you time, **star it so you can find it again**.

## Community

Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a change. By participating, you agree to [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md). Security issues belong in the private process described by [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE) © 2026 zchstime
