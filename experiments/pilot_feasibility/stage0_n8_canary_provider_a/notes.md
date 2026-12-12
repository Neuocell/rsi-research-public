# Stage 0A: TB2.1 8-Task Heavy Canary (`n=8`, `provider_a` New Group)

- **验收结论**：✅ **通过**（`missing=0`, `infra_errors=0`, `ENOSPC=0`, `Docker network pool=0`, `API 429=0`）。
- **关键结果**：`S = 5/8 (62.5%)`，`C = 549,685`（7 条正 token 记录；`caffe-cifar-10` 2.4M 通过，`adaptive-rejection-sampler` 900s 超时但最终已写出通过产物，`cobol-modernization` / `extract-elf` / `regex-log` 均快速通过），`wall = 3038.4s`，`/var` 剩余 `122.59 → 122.56 GiB`。
- **分组对照教训**：切换前旧低价分组在长输出下曾跌至 `0.3 tok/s`（单步 `448.7s`，导致 `build-cython-ext` 与 `build-pmars` 假 `AgentTimeoutError`）；切换至新分组后 8 路并发流式实测 **p50 = `36.7 tok/s`**（最慢 `23.42s`），`canary_n8` 零基建报错通关，正式放行 `n=8`。
