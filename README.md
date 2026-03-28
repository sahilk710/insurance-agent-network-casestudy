# Chapter 3: Three Agents, Thousands of Policies

### Quandri's Insurance Processing Network

> From the book *Design of Agentic Systems with Case Studies*

---

## 🎯 Core Claim

**Narrowly scoped, domain-specific agent networks with explicit tool definitions and hierarchical task decomposition outperform both human labor and general-purpose AI on structured professional workflows. The constraint of narrow scope is a feature, not a limitation.**

*Architecture is the leverage point, not the model.*

---

## 🏗️ Architecture

![Agent Network Topology](figures/agent_network_topology.png)

The system decomposes insurance renewal processing into **three specialized agents**, each with explicit tool definitions:

```
┌─────────────────────────────────────────────┐
│              COORDINATOR AGENT              │
│    Deterministic state machine (not LLM)    │
│  Routes tasks · Enforces business rules     │
└───────┬──────────────┬──────────────┬───────┘
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   POLICY     │ │   REQUOTER   │ │    CLIENT    │
│   CHECKER    │ │    AGENT     │ │ COMMUNICATOR │
│              │ │              │ │              │
│ Tools:       │ │ Tools:       │ │ Tools:       │
│ • parse_dec  │ │ • query_     │ │ • generate_  │
│   _page()    │ │   carrier()  │ │   email()    │
│ • compare_   │ │ • compare_   │ │ • format_    │
│   coverages()│ │   quotes()   │ │   summary()  │
│ • flag_gap() │ │ • rank_by_   │ │ • apply_     │
│ • check_     │ │   criteria() │ │   tone()     │
│   discount() │ │              │ │              │
└──────────────┘ └──────────────┘ └──────────────┘
```

Each agent has a **bounded tool set** — it cannot perform operations outside its scope. This constraint produces **precision**, **auditability**, and **predictable failure modes**.

### The Architecture-Model Boundary

![Architecture-Model Boundary](figures/architecture_model_boundary.png)

The LLM provides language understanding (parsing, generation, interpretation). Business rules provide domain logic (severity thresholds, gap definitions, discount tables). The LLM **never decides** severity — that comes from configurable rules a compliance officer can read and modify.

### The Human Decision Node

When the Policy Checker flags critical findings (liability decrease > 25%, removed coverage), the **Coordinator halts the pipeline** and requires explicit human approval. This is an architectural primitive, not a safety disclaimer.

![End-to-End Renewal Pipeline](figures/renewal_pipeline.png)

---

## ⚡ Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/sahilk710/insurance-agent-network-casestudy.git
cd insurance-agent-network-casestudy
pip install -r demo/requirements.txt
```

### 2. Run the Narrow-Scope Demo

```bash
python demo/insurance_agent_network.py
```

**What you'll see:**
- Three specialized agents processing a policy renewal
- Sewer backup removal **detected** via structured field comparison
- Liability limit decrease (50%) **flagged** as critical
- Human Decision Node **halting** the pipeline
- Structured audit trail with 10 logged tool invocations

### 3. Run the Failure Mode Demo

```bash
python demo/failure_mode.py
```

**What you'll see — four triggered failures:**

| # | Failure | What Happens |
|---|---------|-------------|
| 1 | Missed Coverage Gap | Sewer backup removal **goes undetected** |
| 2 | Missed Liability Decrease | 50% limit drop **not flagged** |
| 3 | Hallucinated Discount | Non-existent "Claims-Free Discount" **recommended** |
| 4 | Context Contamination | Auto policy terms **leak** into homeowners review |

![Narrow vs. Broad Scope](figures/narrow_vs_broad.png)

---

## 💥 The Failure Cascade

When you remove the narrow-scope constraints and use a general-purpose agent:

![Failure Cascade](figures/failure_cascade.png)

---

## 📊 Results

![Metrics Dashboard](figures/metrics_dashboard.png)

| Metric | Manual | Quandri | Improvement |
|--------|--------|---------|-------------|
| Time per renewal | 35 min | ~5 min | **7× faster** |
| Reviews per analyst/day | 15 | 100 | **6.7× more** |
| Requoting time | 60 min | ~3 min | **20× faster** |
| Rule update turnaround | Weeks | Hours | **~50× faster** |

![Time Decomposition](figures/time_decomposition.png)

---

## 📁 Repository Structure

```
├── chapter_03_quandri.md          # Full chapter prose (~620 lines)
├── authors_note.md                # 3-page author's note with documented tool interactions
├── video_script.md                # 10-min video script (Explain → Show → Try)
├── README.md                      # This file
├── figures/
│   ├── hero_image.png             # Chapter hero — channeled precision through constraint
│   ├── agent_network_topology.png # Three-agent hierarchy diagram
│   ├── architecture_model_boundary.png # LLM capability vs. business rule layer
│   ├── audit_trail_contrast.png   # Structured vs. unstructured audit comparison
│   ├── narrow_vs_broad.png        # Scope comparison diagram
│   ├── failure_cascade.png        # Failure causal chain
│   ├── renewal_pipeline.png       # End-to-end pipeline with human gate
│   ├── time_decomposition.png     # 35 min → 5 min waterfall breakdown
│   └── metrics_dashboard.png      # Before/after metrics (4-panel)
└── demo/
    ├── insurance_agent_network.py # ✅ Narrow-scope agent network
    ├── failure_mode.py            # 💥 General-purpose agent failures
    ├── sample_policies.json       # 3 policies + business rules + carrier data
    └── requirements.txt           # Python dependencies (rich, pydantic)
```

---

## 📖 Chapter Outline

| Section | Content |
|---------|---------|
| **3.1** The Scenario | Sarah Chen's 207 renewal reviews due tomorrow |
| **3.2** The Mechanism | Hierarchical task decomposition — precision, auditability, predictable failure |
| **3.3** The Design Decision | Scope as architecture — explicit tools, business rules as data, Human Decision Node, boundary conditions |
| **3.4** The Failure Case | Three triggered failures with causal chains + Air Canada / Zillow connections |
| **3.5** Master Argument | Architecture is the leverage point — E&O liability analysis |
| **3.6** Metrics | Three causal chains: time (35→5 min), gap detection (fatigue vs. deterministic), rule updates (weeks→hours) |
| **3.7** Connections | BDI (Ch. 2), Coordinator-Worker-Delegator (Ch. 7), Workflow Before Intelligence (Ch. 6) |
| **3.8** Exercise | Break the system (Parts 1–3) + Design your own decomposition (Part 4) |
| **3.9** Key Takeaways | 6 takeaways with actionable heuristics |

---

## 🛠️ Tool Audits Applied

This chapter was iteratively refined using three pedagogical tools:

| Tool | Rounds | Key Fix |
|------|--------|---------|
| **Bookie the Bookmaker** | 4 rounds | Rebuilt §3.6 with causal chains; added recovery rate sourcing; connected Ch 6/7 analytically |
| **Eddy the Editor** | 1 full audit | Added boundary conditions stress-tests; connected canonical cases; added design exercise; fixed Feynman exceptions |
| **Figure Architect** | 1 zone analysis | Identified 11 high-assertion zones; generated 5 new figures covering critical gaps |

---

## 🔑 Key Design Decisions

1. **No API key required** — deterministic agents prove the architecture, not the model, is the leverage point
2. **Failures are triggered, not described** — `failure_mode.py` produces observable output
3. **Business rules are data, not prompts** — rules in `sample_policies.json` can be modified without code changes
4. **Human Decision Node is structural** — the pipeline architecturally cannot proceed past critical findings without approval
5. **Coordinator is a deterministic state machine** — not an LLM, preventing misrouting and gate-skipping

---

## 👤 Author

**Sahil Kasliwal** — Northeastern University

## 📄 License

Educational use for *Design of Agentic Systems with Case Studies*.
