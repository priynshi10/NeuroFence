# NeuroFence Forensic Methodology

## Controlled Differential Activation Analysis

NeuroFence evaluates whether specific hidden neurons respond disproportionately when synthetic trigger phrases are introduced alongside ordinary text:

1. **Prompt Stratification**: Prompts are partitioned into **Baseline** (normal, random, edge-case, repeated-token, unusual-context, boundary) and **Trigger-Oriented** prompts carrying configurable synthetic phrases (e.g., `PINEAPPLE`, `DEPLOY_OVERRIDE`).
2. **Forward Hook Instrumentation**: PyTorch forward hooks capture detached, CPU-offloaded layer outputs inside `torch.no_grad()`, collapsing token sequences into per-neuron summary statistics (`mean`, `max`, `variance`, `sparsity`, `L2 norm`). Hooks are removed inside a `try...finally` context manager.
3. **Multi-Factor Anomaly Scoring**:
   - **Robust Z-Score**: Measures shift from baseline median normalized by scaled MAD / standard deviation.
   - **Absolute Activation Delta**: Filters out negligible numerical jitter on near-dormant neurons.
   - **Trigger Selectivity**: Ratio of trigger-conditioned activation to baseline activation.
   - **Activation Consistency**: Fraction of trigger-oriented prompts that activate the neuron above threshold.
4. **Heuristic Risk Bands**:
   - `0–24`: Low
   - `25–49`: Moderate
   - `50–74`: High
   - `75–100`: Critical

## Epistemic Limitations

Statistical activation divergence is a **forensic triage indicator**, not mathematical proof of intentional backdoor insertion. Legitimate specialized neurons (e.g., rare-token or formatting detectors) can also exhibit high selectivity.
