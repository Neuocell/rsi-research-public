# Stage 0B: TB4.1 2-Task Image Pull & Harbor Grading Smoke (`provider_a`)

- **验收结论**：✅ **通过**（`missing=0`, `infra_errors=0`, `rc=0`）。
- **关键结果**：`react-lead-form`（`455,122` tokens, `0.0`）与 `vf2-speedup-networkx`（`279,368` tokens, `0.0`）均通过 105 Docker daemon 代理顺利拉取预构建镜像、完成 Terminus-2 推理与自动判分，`wall = 1244.6s`，`/var` 剩余 `116.95 GiB`。
- **额外发现**：两道 TB4.1 题在 `gpt-6-sol` Base 上均 `0.0`，验证了 TB4.1 远未饱和，非常适合作为高区分度跨代 OOD 盲测集；同时紧接的 `0C1_tb21_repair2` 在 `699dd65` 下 `2m 43s` 完成 `bn-fit-modify` + `winning-avg-corewars` **2/2 PASS**，确认 `TB2.1-32` 干净 Base 实际应为 `23/32 (71.88%)`（原 `21/32` 为旧评测器未重试 2 个 `RewardFileNotFoundError` 导致）。
