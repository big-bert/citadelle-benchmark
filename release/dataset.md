---
pretty_name: Citadelle Benchmark
license: cc-by-4.0
language:
  - en
size_categories:
  - n<1K
tags:
  - benchmark
  - haiti
  - cultural-heritage
  - blender
  - 3d-generation
  - coding-agents
configs:
  - config_name: default
    data_files:
      - split: test
        path: prompts.jsonl
---

# Citadelle Benchmark

**What can an AI agent build in Blender from a place name and a single prompt?**
The first task asks for the Citadelle Henry in northern Haiti, including its mountaintop.
The second asks for a Haitian Tap-Tap whose paintwork and lettering survive export to 3D.

[Explore the benchmark](https://huggingface.co/spaces/bigberty/citadelle-benchmark) ·
[Source and runner](https://github.com/big-bert/citadelle-benchmark) ·
[Research on haiti.la](https://haiti.la/citadellebenchmark/)

## What is available

This release contains **two evaluation prompts** and the planned model roster.
The roster describes the study design. No model outputs, scores or session traces are included.

Each row contains the subject ID, name, exact English prompt, SHA-256 digest, time limit
in minutes and reasoning effort. The digest covers the UTF-8 prompt after trimming outer
whitespace, exactly as the runner sends it. The original Markdown files are included for review.

```python
from datasets import load_dataset
import hashlib

tasks = load_dataset("bigberty/citadelle-benchmark", split="test")
for task in tasks:
    assert hashlib.sha256(task["prompt"].encode()).hexdigest() == task["prompt_sha256"]
    print(task["subject"], task["prompt"])
```

## Why two names?

A model may recognize a monument under one name and miss it under another.
The same first-round prompt gives every agent both *Citadelle Henry* and *Citadelle Laferrière*.
This design cannot isolate the effect of naming. A separate study could vary the name alone
and ask reviewers to compare the resulting geometry without seeing which wording was used.

Read [the historical context and proposed experiment](https://haiti.la/citadellebenchmark/#names)
and [Marlene Daut’s interview about Henry Christophe](https://news.yale.edu/2025/04/07/recalling-life-henry-christophe-haitis-first-and-last-king).

## Interpretation and reuse

Each agent has 45 minutes to produce a Blender script, a GLB up to 15 MB, a render and a three.js page.
A single sample cannot establish a reliable ranking. The rules prohibit downloaded assets.
They do not establish that agents worked entirely from memory. Differences in tools,
vision access and provider settings can affect outcomes. Use the prompts for evaluation
and disclose any changes, including changes to permitted tools or network access.

Credit Bertrand Martin and MMPB Studio, [Citadelle Benchmark](https://haiti.la/citadellebenchmark/),
under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
The prompts adapt the format and rules of Caleb Fahlgren’s
[One-Shot 3D Bench](https://huggingface.co/datasets/cfahlgren1/oneshot-3d-bench)
(CC BY 4.0) for Haitian subjects. The runner is available under the MIT license.
