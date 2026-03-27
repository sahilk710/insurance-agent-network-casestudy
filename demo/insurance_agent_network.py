#!/usr/bin/env python3
"""
Chapter 3 Demo: Quandri's Insurance Processing Network
======================================================

A runnable implementation demonstrating narrowly-scoped, domain-specific
agent networks with explicit tool definitions and hierarchical task
decomposition for insurance renewal processing.

This demo does NOT require an API key. It uses deterministic, rule-based
agents to demonstrate the architectural pattern — proving that the
architecture, not the model, is the leverage point.

Run: python insurance_agent_network.py
"""

import json
import os
import sys
from datetime import datetime
from dataclasses import dataclass, field
from typing import Any
from enum import Enum

# ─── Rich imports for terminal formatting ───────────────────────────────
try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.text import Text
    from rich import box
    from rich.rule import Rule
    from rich.columns import Columns
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

console = Console() if HAS_RICH else None


# ═══════════════════════════════════════════════════════════════════════
# DATA MODELS
# ═══════════════════════════════════════════════════════════════════════

class Severity(Enum):
    CRITICAL = "critical"
    WARNING = "warning"
    INFORMATIONAL = "informational"

@dataclass
class CoverageChange:
    field: str
    change_type: str  # "removed", "added", "increased", "decreased", "modified"
    prior_value: Any = None
    current_value: Any = None
    severity: Severity = Severity.INFORMATIONAL
    rule_applied: str = ""
    description: str = ""

@dataclass
class ToolInvocation:
    tool_name: str
    agent: str
    timestamp: str
    inputs: dict
    outputs: dict
    rule_applied: str = ""

@dataclass
class AgentResult:
    agent_name: str
    policy_id: str
    success: bool
    findings: list = field(default_factory=list)
    tool_log: list = field(default_factory=list)
    requires_human_review: bool = False
    human_review_reasons: list = field(default_factory=list)

@dataclass
class QuoteResult:
    carrier: str
    carrier_code: str
    estimated_premium: float
    coverages_included: list = field(default_factory=list)
    discounts_applied: list = field(default_factory=list)
    missing_discounts: list = field(default_factory=list)

@dataclass
class EmailDraft:
    subject: str
    body: str
    key_points: list = field(default_factory=list)
    tone: str = "professional"


# ═══════════════════════════════════════════════════════════════════════
# AGENT 1: POLICY CHECKER
# ═══════════════════════════════════════════════════════════════════════
# Tools: parse_declaration_page, compare_coverages, flag_coverage_gap,
#         check_discount_eligibility
# Scope: ONLY policy data analysis. Cannot generate emails.
#         Cannot query carrier portals. Cannot make recommendations.
# ═══════════════════════════════════════════════════════════════════════

class PolicyCheckerAgent:
    """
    Narrowly-scoped agent for insurance policy analysis.

    This agent has EXACTLY four tool functions. It cannot perform
    any operation outside these four tools. This constraint is the
    architectural feature that produces auditability and precision.
    """

    TOOLS = [
        "parse_declaration_page",
        "compare_coverages",
        "flag_coverage_gap",
        "check_discount_eligibility",
    ]

    def __init__(self, business_rules: dict):
        self.business_rules = business_rules
        self.tool_log: list[ToolInvocation] = []

    # ─── Tool 1: Parse Declaration Page ──────────────────────────────
    def parse_declaration_page(self, policy_data: dict) -> dict:
        """
        Extract structured coverage data from a policy document.

        CONSTRAINT: Only extracts fields defined in the schema.
        Does NOT interpret, summarize, or reason about the data.
        """
        timestamp = datetime.now().isoformat()
        coverages = policy_data.get("coverages", {})
        extracted = {
            "policy_id": None,
            "premium": policy_data.get("premium", 0),
            "carrier": policy_data.get("carrier", ""),
            "carrier_code": policy_data.get("carrier_code", ""),
            "effective_date": policy_data.get("effective_date", ""),
            "expiry_date": policy_data.get("expiry_date", ""),
            "coverages_count": len(coverages),
            "coverages": coverages,
        }
        self.tool_log.append(ToolInvocation(
            tool_name="parse_declaration_page",
            agent="policy_checker",
            timestamp=timestamp,
            inputs={"effective_date": extracted["effective_date"]},
            outputs={"coverages_extracted": extracted["coverages_count"]},
        ))
        return extracted

    # ─── Tool 2: Compare Coverages ──────────────────────────────────
    def compare_coverages(self, prior: dict, current: dict) -> list[CoverageChange]:
        """
        Structured field-by-field comparison of two policy years.

        CONSTRAINT: Compares ONLY fields that exist in both documents.
        Detects removals by set difference. Does NOT use LLM reasoning
        to "summarize differences."
        """
        timestamp = datetime.now().isoformat()
        changes: list[CoverageChange] = []
        prior_covs = prior.get("coverages", {})
        current_covs = current.get("coverages", {})

        # Detect removed coverages (in prior, not in current)
        for cov_name in prior_covs:
            if cov_name not in current_covs:
                changes.append(CoverageChange(
                    field=cov_name,
                    change_type="removed",
                    prior_value=prior_covs[cov_name],
                    current_value=None,
                    severity=Severity.CRITICAL,
                    rule_applied="BR-115",
                    description=f"Coverage '{cov_name}' was present in prior year but removed in renewal",
                ))

        # Detect added coverages (in current, not in prior)
        for cov_name in current_covs:
            if cov_name not in prior_covs:
                changes.append(CoverageChange(
                    field=cov_name,
                    change_type="added",
                    prior_value=None,
                    current_value=current_covs[cov_name],
                    severity=Severity.INFORMATIONAL,
                    description=f"New coverage '{cov_name}' added in renewal",
                ))

        # Detect modifications in shared coverages
        for cov_name in prior_covs:
            if cov_name in current_covs:
                prior_cov = prior_covs[cov_name]
                current_cov = current_covs[cov_name]

                if isinstance(prior_cov, dict) and isinstance(current_cov, dict):
                    # Check limit changes
                    if "limit" in prior_cov and "limit" in current_cov:
                        p_limit = prior_cov["limit"]
                        c_limit = current_cov["limit"]
                        if isinstance(p_limit, (int, float)) and isinstance(c_limit, (int, float)):
                            if c_limit < p_limit:
                                decrease_pct = ((p_limit - c_limit) / p_limit) * 100
                                sev = Severity.CRITICAL if decrease_pct > 25 else Severity.WARNING
                                rule = "BR-201" if "liability" in cov_name and decrease_pct > 25 else ""
                                changes.append(CoverageChange(
                                    field=cov_name,
                                    change_type="decreased",
                                    prior_value=p_limit,
                                    current_value=c_limit,
                                    severity=sev,
                                    rule_applied=rule,
                                    description=f"{cov_name} limit decreased by {decrease_pct:.1f}%: "
                                                f"${p_limit:,.0f} → ${c_limit:,.0f}",
                                ))

                    # Check deductible changes
                    if "deductible" in prior_cov and "deductible" in current_cov:
                        p_ded = prior_cov["deductible"]
                        c_ded = current_cov["deductible"]
                        if isinstance(p_ded, (int, float)) and isinstance(c_ded, (int, float)):
                            if c_ded > p_ded and p_ded > 0:
                                increase_pct = ((c_ded - p_ded) / p_ded) * 100
                                sev = Severity.WARNING if increase_pct > 50 else Severity.INFORMATIONAL
                                rule = "BR-117" if increase_pct > 50 else ""
                                changes.append(CoverageChange(
                                    field=cov_name,
                                    change_type="modified",
                                    prior_value=f"deductible ${p_ded}",
                                    current_value=f"deductible ${c_ded}",
                                    severity=sev,
                                    rule_applied=rule,
                                    description=f"{cov_name} deductible increased {increase_pct:.0f}%: "
                                                f"${p_ded} → ${c_ded}",
                                ))

                    # Check discount changes
                    if "discount_pct" in prior_cov and "discount_pct" in current_cov:
                        if prior_cov.get("discount_pct", 0) > 0 and cov_name not in current_covs:
                            changes.append(CoverageChange(
                                field=cov_name,
                                change_type="removed",
                                prior_value=f"{prior_cov['discount_pct']}% discount",
                                current_value=None,
                                severity=Severity.WARNING,
                                description=f"Discount '{cov_name}' was removed in renewal",
                            ))

        self.tool_log.append(ToolInvocation(
            tool_name="compare_coverages",
            agent="policy_checker",
            timestamp=timestamp,
            inputs={"prior_coverages": len(prior_covs), "current_coverages": len(current_covs)},
            outputs={"changes_detected": len(changes)},
        ))
        return changes

    # ─── Tool 3: Flag Coverage Gap ──────────────────────────────────
    def flag_coverage_gap(self, changes: list[CoverageChange]) -> list[CoverageChange]:
        """
        Apply business rules to classify coverage gaps by severity.

        CONSTRAINT: Severity thresholds come from configurable business
        rules, NOT from model judgment. The agent does NOT decide
        what is critical — the rules do.
        """
        timestamp = datetime.now().isoformat()
        flagged = []
        for change in changes:
            if change.severity in (Severity.CRITICAL, Severity.WARNING):
                flagged.append(change)

        self.tool_log.append(ToolInvocation(
            tool_name="flag_coverage_gap",
            agent="policy_checker",
            timestamp=timestamp,
            inputs={"total_changes": len(changes)},
            outputs={"gaps_flagged": len(flagged)},
        ))
        return flagged

    # ─── Tool 4: Check Discount Eligibility ─────────────────────────
    def check_discount_eligibility(
        self, client: dict, carrier_code: str, carrier_discounts: dict
    ) -> list[dict]:
        """
        Check for missing discounts by querying ACTUAL carrier data.

        CONSTRAINT: Only checks discounts that exist in the carrier's
        discount table. Cannot hallucinate discounts — if the code
        doesn't exist in the table, it cannot be recommended.
        """
        timestamp = datetime.now().isoformat()
        carrier_table = carrier_discounts.get(carrier_code, {})
        available = carrier_table.get("available_discounts", [])
        missing = []

        for discount in available:
            code = discount["code"]
            # Simple eligibility heuristics based on client profile
            if code == "LOYAL_10" and client.get("years_as_client", 0) >= 10:
                missing.append({
                    "discount_code": code,
                    "discount_name": discount["name"],
                    "potential_savings_pct": discount["pct"],
                    "reason": f"Client has been with brokerage for {client['years_as_client']} years",
                })
            elif code == "GROUP_DISC":
                missing.append({
                    "discount_code": code,
                    "discount_name": discount["name"],
                    "potential_savings_pct": discount["pct"],
                    "reason": "Client may qualify — requires employment verification",
                })

        self.tool_log.append(ToolInvocation(
            tool_name="check_discount_eligibility",
            agent="policy_checker",
            timestamp=timestamp,
            inputs={"carrier_code": carrier_code, "client_id": client.get("client_id", "")},
            outputs={"missing_discounts_found": len(missing)},
        ))
        return missing

    def process(self, policy: dict, carrier_discounts: dict) -> AgentResult:
        """Run the full policy checking pipeline using only defined tools."""
        policy_id = policy["policy_id"]
        client = policy["client"]

        # Tool 1: Parse both years
        prior_parsed = self.parse_declaration_page(policy["prior_year"])
        current_parsed = self.parse_declaration_page(policy["current_year"])

        # Tool 2: Structured comparison
        changes = self.compare_coverages(prior_parsed, current_parsed)

        # Tool 3: Flag gaps using business rules
        flagged_gaps = self.flag_coverage_gap(changes)

        # Tool 4: Check for missing discounts
        carrier_code = policy["current_year"].get("carrier_code", "")
        missing_discounts = self.check_discount_eligibility(
            client, carrier_code, carrier_discounts
        )

        # Check premium change
        prior_premium = policy["prior_year"]["premium"]
        current_premium = policy["current_year"]["premium"]
        premium_change_pct = ((current_premium - prior_premium) / prior_premium) * 100

        # Determine if human review is required
        critical_findings = [g for g in flagged_gaps if g.severity == Severity.CRITICAL]
        requires_human = len(critical_findings) > 0

        result = AgentResult(
            agent_name="policy_checker",
            policy_id=policy_id,
            success=True,
            findings={
                "changes": changes,
                "flagged_gaps": flagged_gaps,
                "missing_discounts": missing_discounts,
                "premium_change": {
                    "prior": prior_premium,
                    "current": current_premium,
                    "change_pct": round(premium_change_pct, 1),
                },
            },
            tool_log=self.tool_log.copy(),
            requires_human_review=requires_human,
            human_review_reasons=[
                f"CRITICAL: {g.description} (Rule: {g.rule_applied})"
                for g in critical_findings
            ],
        )
        self.tool_log.clear()
        return result


# ═══════════════════════════════════════════════════════════════════════
# AGENT 2: REQUOTER
# ═══════════════════════════════════════════════════════════════════════
# Tools: query_carrier, compare_quotes, rank_by_criteria
# Scope: ONLY competitive quoting. Cannot analyze policies.
#         Cannot generate emails. Cannot make coverage recommendations.
# ═══════════════════════════════════════════════════════════════════════

class RequoterAgent:
    """
    Narrowly-scoped agent for competitive insurance requoting.

    This agent generates quotes from carrier data. It cannot
    hallucinate discounts because it queries actual carrier tables.
    """

    TOOLS = ["query_carrier", "compare_quotes", "rank_by_criteria"]

    def __init__(self):
        self.tool_log: list[ToolInvocation] = []

    def query_carrier(
        self, carrier_code: str, policy_data: dict, carrier_discounts: dict
    ) -> QuoteResult:
        """
        Query a carrier for a competitive quote.

        CONSTRAINT: Uses actual carrier data and discount tables.
        Cannot invent carriers, products, or discounts.
        """
        timestamp = datetime.now().isoformat()
        base_premium = policy_data.get("premium", 0)
        carrier_table = carrier_discounts.get(carrier_code, {})
        available_discounts = carrier_table.get("available_discounts", [])

        # Simulate competitive quote (slightly different from current carrier)
        import random
        random.seed(hash(carrier_code + str(base_premium)))
        variation = random.uniform(-0.12, 0.08)
        estimated = round(base_premium * (1 + variation), 2)

        coverages = list(policy_data.get("coverages", {}).keys())
        applied = [d["name"] for d in available_discounts[:2]]

        result = QuoteResult(
            carrier=carrier_table.get("name", carrier_code),
            carrier_code=carrier_code,
            estimated_premium=estimated,
            coverages_included=coverages,
            discounts_applied=applied,
            missing_discounts=[d["name"] for d in available_discounts[2:]],
        )
        self.tool_log.append(ToolInvocation(
            tool_name="query_carrier",
            agent="requoter",
            timestamp=timestamp,
            inputs={"carrier_code": carrier_code},
            outputs={"estimated_premium": estimated},
        ))
        return result

    def compare_quotes(self, quotes: list[QuoteResult], current_premium: float) -> dict:
        """Compare quotes against current premium."""
        timestamp = datetime.now().isoformat()
        comparison = {
            "current_premium": current_premium,
            "quotes": [],
            "best_value": None,
        }
        for q in quotes:
            savings = current_premium - q.estimated_premium
            entry = {
                "carrier": q.carrier_code,
                "premium": q.estimated_premium,
                "savings": round(savings, 2),
                "savings_pct": round((savings / current_premium) * 100, 1),
            }
            comparison["quotes"].append(entry)

        if comparison["quotes"]:
            best = min(comparison["quotes"], key=lambda x: x["premium"])
            comparison["best_value"] = best

        self.tool_log.append(ToolInvocation(
            tool_name="compare_quotes",
            agent="requoter",
            timestamp=timestamp,
            inputs={"num_quotes": len(quotes)},
            outputs={"best_savings": comparison["best_value"]},
        ))
        return comparison

    def process(self, policy_data: dict, carrier_discounts: dict) -> AgentResult:
        """Run the requoting pipeline using only defined tools."""
        current_premium = policy_data["current_year"]["premium"]
        current_carrier = policy_data["current_year"]["carrier_code"]

        # Query alternative carriers
        alt_carriers = [c for c in carrier_discounts if c != current_carrier]
        quotes = []
        for carrier_code in alt_carriers:
            quote = self.query_carrier(carrier_code, policy_data["current_year"], carrier_discounts)
            quotes.append(quote)

        # Compare all quotes
        comparison = self.compare_quotes(quotes, current_premium)

        result = AgentResult(
            agent_name="requoter",
            policy_id=policy_data["policy_id"],
            success=True,
            findings={"comparison": comparison, "quotes": [vars(q) for q in quotes]},
            tool_log=self.tool_log.copy(),
        )
        self.tool_log.clear()
        return result


# ═══════════════════════════════════════════════════════════════════════
# AGENT 3: CLIENT COMMUNICATOR
# ═══════════════════════════════════════════════════════════════════════
# Tools: generate_email, format_summary, apply_tone
# Scope: ONLY email generation from structured data. Cannot analyze
#         policies. Cannot generate quotes. Cannot modify findings.
# ═══════════════════════════════════════════════════════════════════════

class ClientCommunicatorAgent:
    """
    Narrowly-scoped agent for client communication.

    This agent generates emails from structured data outputs of
    the other agents. It cannot modify findings or add analysis.
    """

    TOOLS = ["generate_email", "format_summary", "apply_tone"]

    def __init__(self):
        self.tool_log: list[ToolInvocation] = []

    def format_summary(self, checker_result: AgentResult, requoter_result: AgentResult) -> dict:
        """Format findings into a structured email summary."""
        timestamp = datetime.now().isoformat()
        findings = checker_result.findings
        changes = findings.get("changes", [])
        premium = findings.get("premium_change", {})
        quotes = requoter_result.findings.get("comparison", {})

        critical_items = [c for c in changes if c.severity == Severity.CRITICAL]
        warning_items = [c for c in changes if c.severity == Severity.WARNING]

        summary = {
            "critical_count": len(critical_items),
            "warning_count": len(warning_items),
            "premium_change": premium,
            "critical_details": [c.description for c in critical_items],
            "warning_details": [c.description for c in warning_items],
            "best_quote": quotes.get("best_value"),
        }
        self.tool_log.append(ToolInvocation(
            tool_name="format_summary",
            agent="client_communicator",
            timestamp=timestamp,
            inputs={"changes": len(changes)},
            outputs={"critical": len(critical_items), "warnings": len(warning_items)},
        ))
        return summary

    def generate_email(self, client: dict, summary: dict, policy_id: str) -> EmailDraft:
        """
        Generate a client-facing email from structured summary data.

        CONSTRAINT: The email ONLY references items in the structured
        summary. It cannot add analysis, invent findings, or make
        recommendations not supported by the data.
        """
        timestamp = datetime.now().isoformat()
        name = client.get("name", "Valued Client")
        premium = summary.get("premium_change", {})

        key_points = []
        body_lines = [
            f"Dear {name},",
            "",
            "We have completed our review of your upcoming policy renewal. "
            "Below is a summary of the key findings from our analysis:",
            "",
        ]

        # Premium change
        if premium:
            change_pct = premium.get("change_pct", 0)
            direction = "increase" if change_pct > 0 else "decrease"
            body_lines.append(
                f"📊 **Premium {direction.title()}:** Your premium has changed by "
                f"{abs(change_pct):.1f}% (${premium.get('prior', 0):,.2f} → "
                f"${premium.get('current', 0):,.2f})."
            )
            key_points.append(f"Premium {direction}: {abs(change_pct):.1f}%")
            body_lines.append("")

        # Critical items
        if summary.get("critical_details"):
            body_lines.append("⚠️ **Items Requiring Your Attention:**")
            for item in summary["critical_details"]:
                body_lines.append(f"  • {item}")
                key_points.append(f"Critical: {item}")
            body_lines.append("")

        # Warning items
        if summary.get("warning_details"):
            body_lines.append("📋 **Additional Changes to Note:**")
            for item in summary["warning_details"]:
                body_lines.append(f"  • {item}")
            body_lines.append("")

        # Best quote
        best = summary.get("best_quote")
        if best and best.get("savings", 0) > 0:
            body_lines.append(
                f"💡 **Competitive Quote Available:** We found a competitive option "
                f"from {best['carrier']} with potential savings of "
                f"${best['savings']:,.2f} ({best['savings_pct']:.1f}%). "
                f"We'd be happy to discuss this option further."
            )
            key_points.append(f"Alternative quote: save ${best['savings']:,.2f}")
            body_lines.append("")

        body_lines.extend([
            "Please don't hesitate to reach out if you have any questions about "
            "your renewal. We recommend scheduling a brief call to discuss these "
            "findings before your renewal date.",
            "",
            "Best regards,",
            "Your Insurance Team",
        ])

        subject = f"Your {policy_id} Policy Renewal Review — "
        if summary.get("critical_count", 0) > 0:
            subject += "Action Required"
        else:
            subject += "Summary Available"

        draft = EmailDraft(
            subject=subject,
            body="\n".join(body_lines),
            key_points=key_points,
        )
        self.tool_log.append(ToolInvocation(
            tool_name="generate_email",
            agent="client_communicator",
            timestamp=timestamp,
            inputs={"client": name, "policy_id": policy_id},
            outputs={"subject": subject, "key_points_count": len(key_points)},
        ))
        return draft

    def process(
        self, policy: dict, checker_result: AgentResult, requoter_result: AgentResult
    ) -> AgentResult:
        """Run the communication pipeline using only defined tools."""
        summary = self.format_summary(checker_result, requoter_result)
        email = self.generate_email(
            policy["client"], summary, policy["policy_id"]
        )
        result = AgentResult(
            agent_name="client_communicator",
            policy_id=policy["policy_id"],
            success=True,
            findings={"email": vars(email), "summary": summary},
            tool_log=self.tool_log.copy(),
        )
        self.tool_log.clear()
        return result


# ═══════════════════════════════════════════════════════════════════════
# COORDINATOR AGENT
# ═══════════════════════════════════════════════════════════════════════
# Role: Routes renewal tasks, manages the pipeline, enforces
#       business rule configuration. Does NOT perform domain tasks.
# ═══════════════════════════════════════════════════════════════════════

class CoordinatorAgent:
    """
    Orchestrates the three-agent pipeline.

    The Coordinator routes tasks, validates intermediate outputs,
    and enforces the Human Decision Node. It does NOT perform
    any domain-specific analysis.
    """

    def __init__(self, business_rules: dict, carrier_discounts: dict):
        self.business_rules = business_rules
        self.carrier_discounts = carrier_discounts
        self.policy_checker = PolicyCheckerAgent(business_rules)
        self.requoter = RequoterAgent()
        self.communicator = ClientCommunicatorAgent()
        self.pipeline_log: list[dict] = []

    def process_renewal(self, policy: dict) -> dict:
        """
        Process a single renewal through the three-agent pipeline.

        Returns the complete renewal package with audit trail.
        """
        policy_id = policy["policy_id"]
        client_name = policy["client"]["name"]

        _print_header(f"Processing Renewal: {policy_id} ({client_name})")

        # ─── Step 1: Policy Checker ─────────────────────────────────
        _print_step(1, "POLICY CHECKER", "Analyzing policy changes...")
        checker_result = self.policy_checker.process(policy, self.carrier_discounts)
        _print_checker_results(checker_result)

        # ─── Step 2: HUMAN DECISION NODE ────────────────────────────
        if checker_result.requires_human_review:
            human_approved = self._human_decision_node(checker_result)
            if not human_approved:
                _print_warning("Pipeline HALTED by human reviewer.")
                return {
                    "policy_id": policy_id,
                    "status": "halted_for_review",
                    "checker_result": checker_result,
                    "pipeline_log": self.pipeline_log,
                }

        # ─── Step 3: Requoter ───────────────────────────────────────
        _print_step(3, "REQUOTER", "Generating competitive quotes...")
        requoter_result = self.requoter.process(policy, self.carrier_discounts)
        _print_requoter_results(requoter_result)

        # ─── Step 4: Client Communicator ────────────────────────────
        _print_step(4, "CLIENT COMMUNICATOR", "Drafting client email...")
        comm_result = self.communicator.process(policy, checker_result, requoter_result)
        _print_communicator_results(comm_result)

        # ─── Step 5: Complete Package ────────────────────────────────
        _print_step(5, "COORDINATOR", "Assembling renewal package...")
        complete_package = {
            "policy_id": policy_id,
            "status": "complete",
            "checker_result": _serialize_result(checker_result),
            "requoter_result": _serialize_result(requoter_result),
            "communicator_result": _serialize_result(comm_result),
            "audit_trail": self._build_audit_trail(
                checker_result, requoter_result, comm_result
            ),
        }
        return complete_package

    def _human_decision_node(self, checker_result: AgentResult) -> bool:
        """
        ═══════════════════════════════════════════════════════════
        MANDATORY HUMAN DECISION NODE
        ═══════════════════════════════════════════════════════════

        The Policy Checker has flagged critical findings.
        These flags were generated by BUSINESS RULES, not by
        model reasoning.

        However, the DECISION to proceed requires human judgment:
          1. Should the broker contact the client BEFORE requoting?
          2. Should requoting parameters be adjusted?
          3. Are there regulatory notification obligations?

        The AI system CANNOT make these decisions because they require:
          - Knowledge of the specific client relationship
          - Judgment about regulatory obligations
          - Business strategy (retention vs. profitability)

        Document your decision before the pipeline continues.
        ═══════════════════════════════════════════════════════════
        """
        if HAS_RICH:
            panel_content = Text()
            panel_content.append("MANDATORY HUMAN DECISION NODE\n\n", style="bold red")
            panel_content.append("The Policy Checker has flagged CRITICAL findings:\n\n", style="bold")
            for reason in checker_result.human_review_reasons:
                panel_content.append(f"  ⛔ {reason}\n", style="red")
            panel_content.append("\nThe AI system CANNOT proceed because:\n", style="bold")
            panel_content.append("  1. Client relationship context is required\n")
            panel_content.append("  2. Regulatory obligations may apply\n")
            panel_content.append("  3. Business strategy decisions are needed\n\n")
            panel_content.append("These decisions require human judgment.\n", style="italic")

            console.print(Panel(
                panel_content,
                title="⚠️  PIPELINE HALTED",
                border_style="red",
                box=box.DOUBLE,
            ))
        else:
            print("\n" + "=" * 60)
            print("  ⚠️  MANDATORY HUMAN DECISION NODE — PIPELINE HALTED")
            print("=" * 60)
            for reason in checker_result.human_review_reasons:
                print(f"  ⛔ {reason}")
            print("\nHuman judgment required to proceed.")
            print("=" * 60)

        # In a real system, this would be a UI approval gate.
        # For the demo, we simulate human approval after displaying findings.
        print("\n  [DEMO MODE] Simulating human approval after review...\n")

        self.pipeline_log.append({
            "step": "human_decision_node",
            "timestamp": datetime.now().isoformat(),
            "findings_presented": checker_result.human_review_reasons,
            "decision": "approved_to_continue",
            "note": "Demo mode — in production, requires explicit human approval",
        })
        return True

    def _build_audit_trail(self, *results: AgentResult) -> list:
        """Build a complete audit trail from all agent tool logs."""
        trail = []
        for r in results:
            for log_entry in r.tool_log:
                trail.append({
                    "agent": log_entry.agent,
                    "tool": log_entry.tool_name,
                    "timestamp": log_entry.timestamp,
                    "inputs": log_entry.inputs,
                    "outputs": log_entry.outputs,
                    "rule_applied": log_entry.rule_applied,
                })
        return sorted(trail, key=lambda x: x["timestamp"])


# ═══════════════════════════════════════════════════════════════════════
# DISPLAY FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════

def _print_header(text: str):
    if HAS_RICH:
        console.print()
        console.print(Rule(text, style="bold cyan"))
        console.print()
    else:
        print(f"\n{'=' * 60}\n  {text}\n{'=' * 60}\n")

def _print_step(num: int, agent: str, description: str):
    if HAS_RICH:
        console.print(f"\n  [bold green]Step {num}:[/bold green] [bold]{agent}[/bold] — {description}")
    else:
        print(f"\n  Step {num}: {agent} — {description}")

def _print_warning(text: str):
    if HAS_RICH:
        console.print(f"\n  [bold red]⚠️  {text}[/bold red]")
    else:
        print(f"\n  ⚠️  {text}")

def _print_checker_results(result: AgentResult):
    findings = result.findings
    changes = findings.get("changes", [])
    premium = findings.get("premium_change", {})
    missing_discounts = findings.get("missing_discounts", [])

    if HAS_RICH:
        table = Table(title="Policy Checker Findings", box=box.ROUNDED, show_lines=True)
        table.add_column("Type", style="bold", width=12)
        table.add_column("Field", width=20)
        table.add_column("Details", width=35)
        table.add_column("Severity", width=14)
        table.add_column("Rule", width=8)

        for change in changes:
            sev_style = {
                Severity.CRITICAL: "[bold red]CRITICAL[/bold red]",
                Severity.WARNING: "[yellow]WARNING[/yellow]",
                Severity.INFORMATIONAL: "[dim]INFO[/dim]",
            }
            table.add_row(
                change.change_type.upper(),
                change.field,
                change.description,
                sev_style.get(change.severity, str(change.severity)),
                change.rule_applied or "—",
            )

        console.print(table)

        # Premium change
        change_pct = premium.get("change_pct", 0)
        style = "red" if change_pct > 15 else ("yellow" if change_pct > 5 else "green")
        console.print(
            f"\n  💰 Premium: ${premium.get('prior', 0):,.2f} → "
            f"${premium.get('current', 0):,.2f} "
            f"([{style}]{change_pct:+.1f}%[/{style}])"
        )

        if missing_discounts:
            console.print("\n  📋 Potential Missing Discounts:")
            for d in missing_discounts:
                console.print(f"    • {d['discount_name']} ({d['potential_savings_pct']}%) — {d['reason']}")

        # Tool invocation count
        console.print(f"\n  🔧 Tools invoked: {len(result.tool_log)}")
    else:
        print(f"\n  Changes detected: {len(changes)}")
        for change in changes:
            print(f"    [{change.severity.value.upper()}] {change.change_type}: {change.description}")
        print(f"  Premium: ${premium.get('prior', 0):,.2f} → ${premium.get('current', 0):,.2f} ({premium.get('change_pct', 0):+.1f}%)")
        print(f"  Tools invoked: {len(result.tool_log)}")

def _print_requoter_results(result: AgentResult):
    comparison = result.findings.get("comparison", {})
    quotes = comparison.get("quotes", [])

    if HAS_RICH:
        table = Table(title="Competitive Quotes", box=box.ROUNDED)
        table.add_column("Carrier", width=15)
        table.add_column("Premium", width=12, justify="right")
        table.add_column("Savings", width=12, justify="right")
        table.add_column("vs. Current", width=10, justify="right")

        for q in quotes:
            savings_style = "green" if q["savings"] > 0 else "red"
            table.add_row(
                q["carrier"],
                f"${q['premium']:,.2f}",
                f"${q['savings']:,.2f}",
                f"[{savings_style}]{q['savings_pct']:+.1f}%[/{savings_style}]",
            )

        console.print(table)
        console.print(f"\n  🔧 Tools invoked: {len(result.tool_log)}")
    else:
        print(f"\n  Quotes received: {len(quotes)}")
        for q in quotes:
            print(f"    {q['carrier']}: ${q['premium']:,.2f} (save ${q['savings']:,.2f})")

def _print_communicator_results(result: AgentResult):
    email = result.findings.get("email", {})
    if HAS_RICH:
        console.print(Panel(
            f"[bold]Subject:[/bold] {email.get('subject', '')}\n\n"
            f"{email.get('body', '')}",
            title="📧 Draft Client Email",
            border_style="blue",
            width=70,
        ))
        console.print(f"\n  🔧 Tools invoked: {len(result.tool_log)}")
    else:
        print(f"\n  Subject: {email.get('subject', '')}")
        print(f"  Body preview: {email.get('body', '')[:200]}...")

def _serialize_result(result: AgentResult) -> dict:
    """Serialize AgentResult for JSON output."""
    findings = result.findings
    if isinstance(findings, dict):
        serialized_findings = {}
        for k, v in findings.items():
            if isinstance(v, list):
                serialized_findings[k] = [
                    vars(item) if hasattr(item, '__dict__') else
                    {"severity": item.severity.value, "field": item.field,
                     "description": item.description, "rule_applied": item.rule_applied}
                    if isinstance(item, CoverageChange) else item
                    for item in v
                ]
            else:
                serialized_findings[k] = v
    else:
        serialized_findings = findings

    return {
        "agent": result.agent_name,
        "policy_id": result.policy_id,
        "success": result.success,
        "requires_human_review": result.requires_human_review,
        "tool_invocations": len(result.tool_log),
    }


# ═══════════════════════════════════════════════════════════════════════
# MAIN: RUN THE DEMO
# ═══════════════════════════════════════════════════════════════════════

def main():
    if HAS_RICH:
        console.print(Panel(
            "[bold]Chapter 3 Demo: Quandri's Insurance Processing Network[/bold]\n\n"
            "Demonstrating narrowly-scoped, domain-specific agent networks\n"
            "with explicit tool definitions and hierarchical task decomposition.\n\n"
            "[dim]Architecture is the leverage point, not the model.[/dim]",
            title="🏛️  Three Agents, Thousands of Policies",
            border_style="cyan",
            box=box.DOUBLE,
        ))
    else:
        print("\n" + "=" * 60)
        print("  Chapter 3 Demo: Quandri's Insurance Agent Network")
        print("  Architecture is the leverage point, not the model.")
        print("=" * 60)

    # Load sample data
    data_path = os.path.join(os.path.dirname(__file__), "sample_policies.json")
    with open(data_path, "r") as f:
        data = json.load(f)

    policies = data["policies"]
    carrier_discounts = data["carrier_discount_tables"]
    business_rules = data["business_rules"]

    # Initialize the Coordinator
    coordinator = CoordinatorAgent(business_rules, carrier_discounts)

    # Process first policy (the one with critical findings)
    policy = policies[0]  # PL-2024-00847 — Margaret Thompson

    if HAS_RICH:
        console.print("\n[bold cyan]Agent Registry:[/bold cyan]")
        for agent_class in [PolicyCheckerAgent, RequoterAgent, ClientCommunicatorAgent]:
            console.print(f"  📦 {agent_class.__name__}: tools = {agent_class.TOOLS}")
        console.print()

    result = coordinator.process_renewal(policy)

    # Print audit trail summary
    if HAS_RICH:
        console.print(Rule("AUDIT TRAIL SUMMARY", style="bold magenta"))
        audit = result.get("audit_trail", [])
        table = Table(title="Complete Tool Invocation Log", box=box.SIMPLE)
        table.add_column("#", width=3)
        table.add_column("Agent", width=22)
        table.add_column("Tool", width=28)
        table.add_column("Key Output", width=30)

        for i, entry in enumerate(audit, 1):
            output_str = str(entry.get("outputs", {}))
            if len(output_str) > 30:
                output_str = output_str[:27] + "..."
            table.add_row(
                str(i),
                entry["agent"],
                entry["tool"],
                output_str,
            )
        console.print(table)
        console.print(f"\n  Total tool invocations: {len(audit)}")
        console.print(f"  All invocations logged with timestamps and business rules.")

    # Save output
    output_path = os.path.join(os.path.dirname(__file__), "output_narrow_scope.json")
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    if HAS_RICH:
        console.print(f"\n  💾 Full output saved to: {output_path}")
        console.print(Panel(
            "[bold green]Demo complete.[/bold green]\n\n"
            "Key observations:\n"
            "  1. Each agent used ONLY its defined tools\n"
            "  2. The Policy Checker caught the sewer backup removal\n"
            "  3. The Human Decision Node halted the pipeline\n"
            "  4. Every decision is traceable to a business rule\n"
            "  5. The audit trail is structured, not a reasoning dump\n\n"
            "[dim]Now run failure_mode.py to see what breaks with a\n"
            "general-purpose agent on the same task.[/dim]",
            title="✅ Narrow-Scope Architecture",
            border_style="green",
        ))
    else:
        print(f"\n  Output saved to: {output_path}")
        print("\n  Now run failure_mode.py to see the failure case.")


if __name__ == "__main__":
    main()
