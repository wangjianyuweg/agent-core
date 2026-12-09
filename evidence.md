# Agent stream subscription measurements

Captured 2026-12-09 using CPython 3.11.18 and in-memory session state. This checks the published stream API against a deterministic pair of fixture messages.

| Source | Verified identity | Three default controls | Six explicit subscriptions |
| --- | --- | ---: | ---: |
| Installed downstream package | 0.1.20 | 3 passed | 6 failed |
| Official PyPI wheel | 0.1.20, SHA-256 `51c5b256450d54c0bfd06cf0228d9f101e8487a7723e6e894d59733627a3271d` | 3 passed | 6 failed |
| Latest official PyPI wheel | 0.1.22, SHA-256 `57ae5b77fae757d1ef7091a6e0dccc460a265bdfc457bc8320a3ee0f7b9ec9ea` | 3 passed | 6 failed |
| Upstream `develop` | `e98ccc30fd2b41e6f94f92e3753e97c5eeee9bb1` | 3 passed | 6 failed |

Each matrix exercises `ReActAgent.stream`, single-round `DeepAgent.stream`, and task-loop `DeepAgent.stream`. Each path uses a fresh SDK `Session`, `StreamWriterManager`, `StreamEmitter`, and the two actual SDK writers. The producer writes one `OutputSchema` and one `TraceSchema` in order with the same `type` value. The synthetic invoke and round producer replace model and tool work. Each row records only the names of classes delivered by the iterator. For each affected baseline, both frames arrived with any of the three requests, including OUTPUT-only and TRACE-only.

`probe.py` is the measurement program. `0.1.20.jsonl`, `0.1.22.jsonl`, `installed20.jsonl`, and `develop.jsonl` carry the per-case observations. The latest release tag is `v0.1.22` at `296c5d54f5377ca6a6c6e2e977506c5d6523c058`. The two wheel digests were compared with the official PyPI JSON metadata before extracting the SDK for each fresh subprocess. To run the probe in an environment with the desired SDK and import dependencies installed, use `python probe.py VERSION_LABEL`.
