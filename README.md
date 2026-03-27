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
│  Routes renewal tasks · Manages pipeline    │
│  Enforces business rule configuration       │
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

Each agent has a **bounded tool set** — it cannot perform operations outside its scope. This constraint is the mechanism that produces **precision**, **auditability**, and **predictable failure modes**.

### The Human Decision Node

When the Policy Checker flags critical findings (e.g., liability decrease > 25%, removed coverage), the **Coordinator halts the pipeline** and requires explicit human approval before continuing. This is an architectural primitive, not a safety disclaimer.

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

## 📁 Repository Structure

```
├── chapter_03_quandri.md          # Full chapter prose (~3,500 words)
├── authors_note.md                # 3-page author's note
├── README.md                      # This file
├── figures/
│   ├── agent_network_topology.png # Three-agent hierarchy diagram
│   ├── narrow_vs_broad.png        # Scope comparison diagram
│   ├── failure_cascade.png        # Failure causal chain
│   └── renewal_pipeline.png       # End-to-end pipeline with human gate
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
| **3.1** The Scenario | A broker with 207 renewal reviews due tomorrow |
| **3.2** The Mechanism | Hierarchical task decomposition with narrow-scope agents |
| **3.3** The Design Decision | Scope as architecture — explicit tools, business rules as data, Human Decision Node |
| **3.4** The Failure Case | Three triggered failures: missed gaps, hallucinated discounts, context contamination |
| **3.5** Master Argument | Architecture is the leverage point, not the model |
| **3.6** Metrics | Structure produces outcome — Quandri by the numbers |
| **3.7** Connections | Links to BDI (Ch. 2), Coordinator-Worker-Delegator (Ch. 7), Workflow Before Intelligence (Ch. 6) |
| **3.8** Exercise | Break the system by removing tool constraints |

---

## 🔑 Key Design Decisions

1. **No API key required** — deterministic agents prove the architecture, not the model, is the leverage point
2. **Failures are triggered, not described** — `failure_mode.py` produces observable output
3. **Business rules are data, not prompts** — rules in `sample_policies.json` can be modified without code changes
4. **Human Decision Node is structural** — the pipeline architecturally cannot proceed past critical findings without approval

---

## 👤 Author

**Sahil Kasliwal** — Northeastern University

## 📄 License

Educational use for *Design of Agentic Systems with Case Studies*.
