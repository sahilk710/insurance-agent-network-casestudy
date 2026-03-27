# Chapter 3: Three Agents, Thousands of Policies — Quandri's Insurance Processing Network

---

> **Core Claim:** Narrowly scoped, domain-specific agent networks with explicit tool definitions and hierarchical task decomposition outperform both human labor and general-purpose AI on structured professional workflows. The constraint of narrow scope is a feature, not a limitation.

---

## Learning Outcomes

After completing this chapter, students will be able to:

1. **Analyze** why hierarchical task decomposition with narrow-scope agents produces superior accuracy and auditability compared to general-purpose AI on structured professional workflows (Bloom's: Analyze)
2. **Design** a domain-specific agent network with explicit tool definitions that constrains each agent to a bounded task scope (Bloom's: Create)
3. **Evaluate** when narrow scope is an architectural advantage versus a limitation by identifying the structural properties of the workflow (Bloom's: Evaluate)
4. **Diagnose** the specific failure modes that emerge when general-purpose agents are deployed on compliance-sensitive, structured tasks (Bloom's: Analyze)
5. **Implement** a Mandatory Human Decision Node that halts automated processing at architecturally critical junctures (Bloom's: Apply)

---

## 3.1 The Scenario: 200 Renewals Before Tomorrow

It is 4:47 PM on a Tuesday in March. Sarah Chen, a personal lines account manager at a mid-sized Canadian insurance brokerage, opens her queue. There are 207 policy renewals due for review before end of business tomorrow. Each renewal requires:

1. **Policy checking** — comparing last year's coverage against this year's renewal terms, line by line. Identifying premium changes, dropped coverages, new exclusions, and missing discounts.
2. **Requoting** — logging into three to five carrier portals, entering the client's data into each, pulling competitive quotes, and comparing them against the renewal offer.
3. **Client communication** — drafting a personalized email to the policyholder summarizing what changed, what they should know, and whether a better option exists.

Each renewal takes Sarah between 25 and 45 minutes. At 35 minutes average, 207 renewals require 120 hours of focused work. Sarah has 16 hours. The math does not close.

This is not Sarah's fault. This is the structural reality of personal lines insurance. Policies renew annually. Renewals cluster seasonally. The work is precise, repetitive, and compliance-critical — every missed coverage gap is a potential Errors & Omissions liability claim. And every brokerage in North America faces the same bottleneck.

**This is where most AI stories begin and end.** The temptation is obvious: give an LLM the policy documents and ask it to "review the renewal." GPT-4 can read PDFs. It can compare numbers. It can draft emails. Problem solved?

No. The problem has barely been stated. The question is not whether an AI *can* read a policy document. The question is: **what architecture ensures it reads the right fields, applies the right business rules, catches the right gaps, and stops before it makes a recommendation it is not qualified to make?**

Quandri's answer to this question — three narrowly scoped agents, each with explicit tool definitions, operating within a hierarchical coordinator — is not just one possible architecture. It is an architectural argument that the constraint of narrow scope is *the mechanism* that produces reliability in structured professional workflows.

---

## 3.2 The Mechanism: Hierarchical Task Decomposition with Narrow-Scope Agents

### Why Not One Agent?

Consider what happens when you hand a general-purpose LLM the full renewal task:

> "Here is a 47-page auto insurance policy renewal document and last year's policy. Review the renewal, identify coverage changes, requote with three carriers, and draft a client email summarizing your findings."

The model receives a single, compound task with four distinct operations, each requiring different data sources, different business rules, and different output formats. The model must:

- Parse structured insurance data (tables, coverage codes, endorsement numbers)
- Apply domain-specific business logic (is a $200 premium increase on a $1,400 policy significant? It depends on the coverage type, the client's claims history, and the regional market trend)
- Navigate external systems (carrier quoting portals)
- Generate natural language output calibrated to a specific client relationship

A general-purpose agent treats this as a single reasoning chain. Every step competes for the same context window. Policy data from page 3 must remain accessible while the model reasons about requoting on page 47. Business rules that a human underwriter knows implicitly must be inferred from the document or hallucinated when they are absent. And because the entire task is one continuous generation, there is no checkpoint where the system can halt, verify an intermediate result, or ask for human review.

**The architectural problem is not intelligence. It is scope.**

### Quandri's Three-Agent Architecture

Quandri's Renewal Intelligence Platform decomposes the renewal workflow into three specialized agents, each operating within strict boundaries:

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

**Figure 3.1: Quandri's Three-Agent Hierarchy.** Each agent has an explicit tool list. The Policy Checker cannot generate emails. The Communicator cannot parse declaration pages. The Coordinator routes, but does not execute domain tasks.

This is not a design convenience. It is the core architectural decision. Each agent's narrow scope produces three specific properties that a general-purpose agent cannot provide:

#### Property 1: Precision Through Constraint

The Policy Checker agent has exactly four tools:

| Tool | Input | Output | Constraint |
|------|-------|--------|------------|
| `parse_declaration_page()` | Raw policy document | Structured coverage data | Only extracts fields defined in the schema |
| `compare_coverages()` | This year's data, last year's data | List of changes | Only compares fields that exist in both documents |
| `flag_coverage_gap()` | Coverage comparison | Flagged gaps with severity | Severity thresholds are configurable business rules, not model judgments |
| `check_discount_eligibility()` | Client profile, carrier rules | Missing discounts | Rules come from the carrier's underwriting manual, not the model's training data |

Each tool function has a defined input schema, a defined output schema, and a defined constraint. The agent cannot "reason freely" about what a coverage gap means — it applies the brokerage's configured rules. When a coverage gap is flagged as "critical" versus "informational," that classification comes from a lookup table, not from the LLM's opinion.

**This is the mechanism by which narrow scope produces accuracy.** The agent's intelligence is channeled through structured tools rather than open-ended generation. The model provides the language understanding to parse unstructured policy documents into structured data; the tools provide the domain logic that ensures the analysis is correct.

#### Property 2: Auditability Through Separation

In insurance, every decision must be auditable. If a client's claim is denied because a coverage gap was not flagged during renewal review, the brokerage faces an Errors & Omissions (E&O) liability claim. The regulatory question is: *who reviewed this policy, what did they check, and why did they miss the gap?*

With a general-purpose agent, the answer is a 4,000-token reasoning trace — an unstructured chain of thought that a compliance officer cannot meaningfully audit. The model's reasoning is entangled: policy analysis, quoting logic, and email drafting all occur in the same generation.

With Quandri's architecture, each agent produces a separate, structured output:

```json
{
  "agent": "policy_checker",
  "policy_id": "PL-2024-00847",
  "timestamp": "2024-03-15T16:52:03Z",
  "tools_invoked": [
    {
      "tool": "parse_declaration_page",
      "input_hash": "a7f3c9...",
      "output": { "coverages_extracted": 12 }
    },
    {
      "tool": "compare_coverages",
      "changes_detected": 3,
      "details": [
        {
          "field": "liability_limit",
          "previous": 1000000,
          "current": 500000,
          "severity": "critical",
          "rule_applied": "BR-201: Liability decrease >25% = critical"
        }
      ]
    },
    {
      "tool": "flag_coverage_gap",
      "gaps_flagged": 1,
      "details": [
        {
          "gap": "sewer_backup_removed",
          "severity": "critical",
          "rule_applied": "BR-115: Removed coverage = critical"
        }
      ]
    }
  ]
}
```

Every tool invocation is logged with its input, output, and the business rule that drove the decision. When a compliance officer asks "why was this flagged as critical?", the answer is: "Business Rule BR-201: liability decrease greater than 25% is classified as critical." The rule is traceable. The decision is auditable. The agent did not *decide* — it *applied*.

#### Property 3: Predictable Failure Modes

A general-purpose agent fails unpredictably. It might hallucinate a discount that doesn't exist. It might conflate two clients' data in a long context window. It might generate a confident email about a coverage that was actually dropped.

A narrow-scope agent fails in predictable, bounded ways:

| Failure | Cause | Detection | Impact |
|---------|-------|-----------|--------|
| Parsing error | Unusual document format | Schema validation catches missing fields | One policy re-queued for manual review |
| Missing coverage code | Code not in lookup table | Unknown code triggers fallback | Flagged for human review |
| Carrier portal timeout | Network issue | Retry logic with exponential backoff | Quote delayed, not fabricated |
| Email tone mismatch | Unusual client context | Template-based generation constrains range | Slightly generic, never inappropriate |

**The narrow-scope architecture does not eliminate failure. It makes failure observable, bounded, and recoverable.** The system knows when it has failed — because each tool has a defined success condition. A tool that cannot parse a declaration page returns a parsing error, not a hallucinated coverage list.

---

## 3.3 The Design Decision: Scope as Architecture

### The Quandri Design Principle

Quandri's architectural decision can be stated as a design principle:

> **Each agent should be scoped to the smallest task boundary that is independently valuable and independently auditable.**

This principle has three operative constraints:

1. **Independently valuable**: The Policy Checker's output is useful on its own — a broker can review flagged gaps without requoting. The Requoter's output is useful on its own — competitive quotes have value even without a client email. Each agent produces a deliverable, not an intermediate computation.

2. **Independently auditable**: Each agent's output can be reviewed by a compliance officer without understanding the other agents' work. The Policy Checker's audit log does not reference the Requoter's logic. This is not a modularity convenience — it is a regulatory requirement.

3. **Smallest boundary**: The temptation is to combine related functions. Why not have the Policy Checker also generate the client email about its findings? Because that merges two different skill requirements (data analysis and natural language generation), two different failure modes (parsing errors and tone errors), and two different audit trails. Every added capability to an agent is an added failure surface.

### How the Coordinator Enables Narrow Scope

The agents do not coordinate themselves. The Coordinator agent manages the pipeline:

```
COORDINATOR receives renewal task for Policy PL-2024-00847

Step 1: Route to POLICY CHECKER
        Input: raw policy documents (current + prior year)
        Wait for: structured comparison output
        Validate: all required fields present in output

Step 2: [HUMAN DECISION NODE]
        If any coverage gap flagged as "critical":
            HALT. Present findings to human reviewer.
            Require explicit approval to continue.

Step 3: Route to REQUOTER
        Input: structured policy data from Step 1
        Wait for: competitive quote comparison
        Validate: minimum 2 carrier quotes received

Step 4: Route to CLIENT COMMUNICATOR
        Input: comparison data (Step 1) + quote data (Step 3)
        + brokerage communication templates
        Wait for: draft client email
        Validate: all flagged items referenced in email

Step 5: Present complete renewal package for human review
```

The Coordinator's role is routing, validation, and orchestration — it does not perform any domain task. This separation is critical because it means the routing logic can be tested independently of the domain logic. A bug in the Policy Checker does not affect the routing. A change to the communication templates does not require retesting the quoting logic.

### The Human Decision Node

Step 2 above is the **Mandatory Human Decision Node** — the architectural feature that distinguishes a production agentic system from a demo.

When the Policy Checker flags a critical coverage gap (a liability limit decrease of more than 25%, a removed coverage, or a new exclusion that fundamentally changes the policy's protection), the Coordinator halts the pipeline. It does not proceed to requoting. It does not generate a client email. It waits.

```python
# ═══════════════════════════════════════════════════════════════
# MANDATORY HUMAN DECISION NODE
# ═══════════════════════════════════════════════════════════════
# The Policy Checker has flagged the following as CRITICAL:
#
#   - Liability limit decreased from $1,000,000 to $500,000
#   - Sewer backup coverage removed from renewal
#
# These flags were generated by business rules BR-201 and BR-115,
# not by model reasoning. However, the DECISION to proceed
# with requoting based on these findings is an architectural
# choice that requires human judgment:
#
#   1. Should the broker contact the client BEFORE requoting
#      to discuss the coverage changes?
#   2. Should the requoting parameters be adjusted based on
#      the coverage gaps (e.g., require sewer backup in all quotes)?
#   3. Is there a regulatory obligation to notify the client
#      of a liability decrease of this magnitude?
#
# The AI system CANNOT make these decisions because they require:
#   - Knowledge of the specific client relationship
#   - Judgment about regulatory obligations in this jurisdiction
#   - Business strategy (retention vs. profitability trade-off)
#
# Document your decision below before the pipeline continues:
# ═══════════════════════════════════════════════════════════════
```

This is not a safety disclaimer. It is an architectural requirement. The system is designed so that certain decisions *cannot* be automated — not because the model lacks capability, but because the decision requires context the model does not have (client relationship history, regulatory nuance, business strategy) and accountability the model cannot bear (E&O liability attaches to the human who approved the recommendation, not to the software that generated it).

### Configurable Business Rules: The Architecture-Model Boundary

A crucial design detail in Quandri's architecture is where business logic lives. In a general-purpose agent, business rules are embedded in the prompt:

```
# Fragile: Business logic in prompt
"Flag any premium increase greater than 15% as significant.
 Coverage drops should be marked as critical.
 Missing discounts should be checked against the carrier's
 current discount schedule."
```

In Quandri's architecture, business rules are data — configurable parameters that the operations team maintains without modifying the agent's code or prompts:

```json
{
  "business_rules": {
    "BR-201": {
      "name": "Liability Decrease Alert",
      "condition": "liability_limit_change_pct < -25",
      "severity": "critical",
      "action": "halt_for_human_review"
    },
    "BR-115": {
      "name": "Removed Coverage Alert",
      "condition": "coverage_in_prior AND NOT coverage_in_current",
      "severity": "critical",
      "action": "halt_for_human_review"
    },
    "BR-302": {
      "name": "Premium Increase Alert",
      "condition": "premium_change_pct > 15",
      "severity": "informational",
      "action": "include_in_review_summary"
    },
    "BR-410": {
      "name": "Missing Discount Check",
      "condition": "eligible_discount NOT IN applied_discounts",
      "severity": "informational",
      "action": "flag_for_requoting"
    }
  }
}
```

**This is the architecture-model boundary.** The LLM provides language understanding — parsing unstructured text into structured data. The business rules provide domain logic — determining what the structured data means. The LLM never decides severity. The LLM never determines what constitutes a coverage gap. Those decisions are encoded in rules that a compliance officer can read, audit, and modify.

When the brokerage's regulatory environment changes — when a new provincial regulation requires notification for any liability decrease, not just decreases greater than 25% — the change is a configuration update, not a model retraining or prompt rewrite.

---

## 3.4 The Failure Case: The General-Purpose Agent Catastrophe

This section does not describe a hypothetical risk. It demonstrates a specific, observable failure that occurs when the narrow-scope architecture is replaced with a general-purpose approach.

### The Experiment

We take the same renewal task — Policy PL-2024-00847, a personal auto policy with 12 coverage lines, a $200 premium increase, a removed sewer backup endorsement, and a liability limit decrease — and process it two ways:

**Architecture A (Narrow-Scope):** Three specialized agents with explicit tool definitions, as described above.

**Architecture B (General-Purpose):** A single GPT-4-class agent with the full renewal prompt:

```
You are an insurance renewal analyst. Review the attached policy
documents (current renewal and prior year). Identify all coverage
changes, flag any concerns, generate competitive quotes from at
least two carriers, and draft a client email summarizing your
findings and recommendations.
```

### Failure 1: Missed Coverage Gap (Precision Failure)

The general-purpose agent processes the 47-page policy document in a single pass. It identifies the premium increase ($1,400 → $1,600, +14.3%). It notes several coverage amounts. It drafts a summary.

But it misses the sewer backup removal. Why?

The sewer backup endorsement appears on page 31 of the prior-year policy as endorsement SEF-44R. In the renewal document, it is simply absent — there is no line item saying "sewer backup: REMOVED." The coverage is listed in the prior year and unlisted in the current year.

The narrow-scope Policy Checker catches this because its `compare_coverages()` tool performs a field-by-field comparison. Every coverage line in the prior year is matched against every coverage line in the current year. An unmatched line is, by definition, a removal. The tool does not need to "understand" sewer backup insurance. It needs to detect a set difference.

The general-purpose agent does not perform a field-by-field comparison. It reads both documents and generates a summary. The absence of information is invisible to a generation-based approach — the model produces text about what is present, not about what is missing.

**Observable result:** The narrow-scope system flags `sewer_backup_removed` with severity `critical`. The general-purpose system produces a summary that does not mention sewer backup at all. The client receives a renewal at a higher premium with less coverage, and the brokerage does not know.

### Failure 2: Hallucinated Discount (Confabulation)

The general-purpose agent, tasked with identifying "potential savings," generates a recommendation:

> "Consider applying the Claims-Free Discount (5% reduction) as the policyholder has not filed any claims in the past 3 years."

The problem: this carrier does not offer a "Claims-Free Discount." The term appears in the model's training data because other carriers use it. The general-purpose agent conflated general insurance knowledge with this specific carrier's discount schedule.

The narrow-scope Requoter agent cannot hallucinate discounts because its `check_discount_eligibility()` tool queries against *the specific carrier's discount table*, which is loaded as structured data. If the discount code does not exist in the table, it cannot be recommended. The tool does not infer — it looks up.

**Observable result:** The general-purpose agent recommends a discount that does not exist. If a broker sends this to a client and the client expects the discount, the brokerage faces a professional liability issue — they have made a representation about a product they do not control.

### Failure 3: Context Window Overflow (Scale Failure)

One renewal is manageable. But Sarah has 207 renewals. Many brokerages process batches of 50–100 renewals in a single pipeline run.

The general-purpose agent, processing its 15th consecutive renewal, starts exhibiting context contamination. Details from Policy PL-2024-00832 (a homeowner's policy) appear in the summary for Policy PL-2024-00847 (an auto policy). The agent references "dwelling coverage" in an auto insurance review.

The narrow-scope architecture is immune to this failure because each agent invocation is stateless with respect to other renewals. The Policy Checker processes one policy at a time with a clean context. There is no carryover, no residual context, no cross-contamination. The Coordinator manages the batch loop; the agents see only their current task.

**Observable result:** The general-purpose agent produces a review that conflates two different clients' policies. The narrow-scope system produces 207 independent, correct reviews.

### Summary of Failure Modes

| Failure Mode | General-Purpose Agent | Narrow-Scope Network | Root Cause |
|:---|:---|:---|:---|
| Missed coverage gap | ❌ Silent miss | ✅ Flagged by `compare_coverages()` | Absence detection requires structured comparison, not generation |
| Hallucinated discount | ❌ Confabulated from training data | ✅ Impossible — tool queries actual carrier data | Lookup constrained to real data; cannot invent entries |
| Context contamination | ❌ Cross-policy details leak | ✅ Stateless per-policy processing | Each invocation has isolated context |
| Audit trail | ❌ Unstructured reasoning trace | ✅ Structured tool invocation log | Separation of concerns produces separate audit records |
| Business rule changes | ❌ Requires prompt rewrite + testing | ✅ Configuration update | Rules live in data, not in prompts |

---

## 3.5 The Book's Master Argument: Architecture Is the Leverage Point

Quandri's system does not succeed because it uses a better model. It uses the same class of foundation models available to every competitor. The competitive advantage is entirely architectural:

1. **Hierarchical task decomposition** transforms a compound, failure-prone task into a sequence of bounded, independently verifiable subtasks.
2. **Explicit tool definitions** constrain each agent to operations that are auditable and predictable, eliminating the open-ended reasoning that produces hallucination.
3. **Configurable business rules as data** separate domain logic from model prompts, enabling non-technical stakeholders to modify system behavior without engineering intervention.
4. **The Human Decision Node** ensures that decisions requiring judgment, context, and accountability remain with humans — not as a safety disclaimer, but as a structural property of the pipeline.

The model provides the language understanding layer — the ability to parse unstructured policy documents into structured data, to generate natural language emails from structured inputs, to interpret carrier terminology. This is necessary and nontrivial. But it is not the leverage point.

**The leverage point is the architecture that channels model capability through narrow, auditable, recoverable pathways.** Remove the architecture — deploy the same model as a general-purpose agent — and you get a system that is impressive in demos, dangerous in production, and uninsurable for E&O liability.

This is the book's master claim made concrete: *architecture is the leverage point, not the model.*

---

## 3.6 Quandri by the Numbers: Structure Produces Outcome

Quandri's architectural choices are not theoretical. They produce measurable business outcomes:

| Metric | Before (Manual) | After (Quandri) | Source |
|:---|:---|:---|:---|
| Time per renewal review | 25–45 minutes | ~5 minutes | Quandri customer reports |
| Renewal reviews completed per day per analyst | 12–18 | 80–120 | Derived from time savings |
| Coverage gaps caught | Variable (human fatigue-dependent) | Systematic (rule-based, exhaustive) | Platform design |
| E&O risk from missed gaps | High (undetected omissions) | Low (structured comparison + human review gate) | Architectural property |
| Business rule update turnaround | Weeks (prompt engineering + testing) | Hours (configuration change) | Platform design |
| Revenue growth (Quandri) | — | 15× since 2023 funding round | BusinessWire, 2025 |
| Customer base | — | 100+ agencies across North America | BusinessWire, 2025 |
| Requoting time per policy | ~60 minutes (manual portal entry) | ~3 minutes (automated) | Quandri product data |

These numbers are not the result of better AI. They are the result of better architecture. A general-purpose agent with the same underlying model would process renewals *faster* on any individual case — it would skip the structured decomposition, skip the tool constraints, skip the validation checkpoints. And it would produce errors that Sarah would not catch until a client filed a claim.

**Speed without structure is not productivity. It is risk acceleration.**

---

## 3.7 Architectural Connections

### Connection to Chapter 2: The BDI Framework

The Beliefs-Desires-Intentions (BDI) framework from Chapter 2 maps directly to Quandri's architecture:

- **Beliefs**: The structured data extracted by the Policy Checker — the system's model of the policy's current state
- **Desires**: The renewal goals configured by the brokerage — minimize premium increase, maintain coverage levels, identify cross-sell opportunities
- **Intentions**: The specific actions selected by the Coordinator — which agent to invoke, in what order, with what parameters

The BDI framework explains *why* the narrow-scope architecture works: by separating beliefs (data extraction) from desires (business goals) from intentions (action selection), the system can update any component without disturbing the others. New business goals do not require new data extraction logic. New carrier integrations do not require new business rules.

### Connection to Chapter 7: The Coordinator-Worker-Delegator Model

Quandri's architecture is a specific instance of the Coordinator-Worker-Delegator model examined in Chapter 7. The Coordinator provides strategic oversight. The Policy Checker, Requoter, and Communicator are Workers executing specialized tasks. As the system scales to handle larger brokerages with multiple lines of business (commercial, life, benefits), the Coordinator may delegate to sub-coordinators — becoming a hierarchical system where the architectural principles of narrow scope and explicit tools propagate down through every level.

### Connection to Chapter 6: Workflow Before Intelligence

The chapter title of Chapter 6 — "Workflow Before Intelligence" — is precisely Quandri's design philosophy. The workflow (sequential processing with human gates) was designed before the intelligence (the LLM-powered parsing and generation). Oracle Health's clinical documentation agent and Quandri's renewal system face the same fundamental constraint: in regulated domains, the wrong workflow structure produces systems that are fast but dangerous.

---

## 3.8 Exercise: Break the System

### Setup

Clone the demo repository and install dependencies:

```bash
git clone <repository-url>
cd demo/
pip install -r requirements.txt
```

### Part 1: Observe the Narrow-Scope System

Run the narrow-scope agent network:

```bash
python insurance_agent_network.py
```

Observe:
- The Coordinator routes the renewal task through three agents
- The Policy Checker flags the sewer backup removal and liability decrease
- The Human Decision Node halts the pipeline and presents findings
- After approval, requoting and communication proceed with constrained tools
- The final output includes a structured audit log

### Part 2: Trigger the Failure

Run the general-purpose agent failure demonstration:

```bash
python failure_mode.py
```

Observe:
- The general-purpose agent processes the same policy data
- The sewer backup removal is **not flagged**
- A non-existent discount is **recommended**
- The audit log is an unstructured reasoning trace

### Part 3: Your Turn — Remove a Constraint

Open `insurance_agent_network.py` and find the Policy Checker's tool definitions. Modify the `compare_coverages()` function to remove the field-by-field comparison logic. Instead, have it use the LLM to "summarize the differences."

```python
# ORIGINAL (narrow-scope):
def compare_coverages(prior_policy, current_policy):
    """Structured field-by-field comparison."""
    changes = []
    for field in prior_policy.coverages:
        if field not in current_policy.coverages:
            changes.append({"type": "removed", "field": field, "severity": "critical"})
        elif prior_policy.coverages[field] != current_policy.coverages[field]:
            changes.append({"type": "changed", "field": field, ...})
    return changes

# MODIFIED (broad-scope): Replace with this
def compare_coverages(prior_policy, current_policy):
    """Ask the LLM to summarize differences."""
    prompt = f"Compare these two policies and list what changed:\n"
    prompt += f"Prior: {prior_policy}\nCurrent: {current_policy}"
    return llm.generate(prompt)
```

Run the system again. The sewer backup removal will no longer be reliably detected. The tool's output is no longer structured. The audit log is no longer traceable to specific business rules.

**You have just replicated the architectural error this chapter is designed to prevent.**

### Reflection Questions

1. At what point did the system stop being auditable? Was it when the tool lost its structured output, or when the business rule could no longer be traced to the decision?
2. Could you detect the failure without knowing the correct answer in advance? What would a compliance officer see?
3. If the brokerage operates in a jurisdiction that requires notification for any liability decrease, how does the narrow-scope architecture handle the regulatory change versus the broad-scope approach?

---

## 3.9 Key Takeaways

1. **Narrow scope is an architectural feature, not a limitation.** Each agent's inability to do things outside its scope is what makes its outputs reliable and auditable.

2. **Explicit tool definitions are the mechanism.** The difference between a narrow-scope agent and a general-purpose agent is not what the model can do — it is what the architecture *lets* it do. Tool constraints channel model capability into predictable, verifiable pathways.

3. **Hierarchical task decomposition transforms compound failures into independent, recoverable failures.** A general-purpose agent that fails produces an undiagnosable wrong answer. A narrow-scope agent that fails produces a specific, bounded error in a specific stage that can be retried or escalated.

4. **Business rules belong in data, not in prompts.** When domain logic is encoded as configurable rules rather than prompt instructions, the system can adapt to regulatory changes without engineering intervention, and every decision is traceable to a specific rule.

5. **The Human Decision Node is an architectural primitive, not a safety feature.** Some decisions require context, judgment, and accountability that models cannot provide. The architecture must structurally prevent the system from making those decisions, not merely advise a human to review them.

6. **Architecture is the leverage point, not the model.** Quandri's competitive advantage is not a better model. It is a better architecture that makes an ordinary model reliable enough for a compliance-critical, high-volume professional workflow.

---

## References

1. Quandri. "Renewal Intelligence Platform." quandri.io, 2025.
2. BusinessWire. "Quandri Raises Series B to Scale AI-Enabled Insurance Platform." 2025.
3. Fregeau, J. and Fregeau, J. "Building Domain-Specific AI for Insurance Workflows." Quandri Engineering Blog.
4. AIthority. "Quandri Launches Renewal Intelligence Platform for Insurance Brokerages." 2024.
5. FinTech Global. "Quandri Expands AI-Powered Requoting to US Market." 2024.
6. Brooks, R. "Intelligence Without Representation." *Artificial Intelligence* 47 (1991): 139–159.
7. Rao, A.S. and Georgeff, M.P. "BDI Agents: From Theory to Practice." *Proceedings of the First International Conference on Multi-Agent Systems* (1995).
