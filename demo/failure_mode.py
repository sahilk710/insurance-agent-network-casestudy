#!/usr/bin/env python3
"""
Chapter 3 Demo: FAILURE MODE — The General-Purpose Agent Catastrophe
====================================================================

This script demonstrates what breaks when you replace three
narrowly-scoped agents with a single general-purpose agent.

The failures are TRIGGERED AND OBSERVED, not described.

Run: python failure_mode.py
"""

import json
import os
import sys
from datetime import datetime

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    from rich.rule import Rule
    from rich.text import Text
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

console = Console() if HAS_RICH else None


# ═══════════════════════════════════════════════════════════════════════
# THE GENERAL-PURPOSE AGENT
# ═══════════════════════════════════════════════════════════════════════
# This agent has NO tool constraints. It processes the entire renewal
# task as a single operation — mimicking what happens when you give
# a general-purpose LLM the full prompt.
#
# It uses SIMULATED LLM responses to demonstrate the failure modes
# deterministically. In production, these failures occur stochastically,
# making them HARDER to catch — which is exactly the point.
# ═══════════════════════════════════════════════════════════════════════

class GeneralPurposeAgent:
    """
    A single agent that attempts to handle the entire renewal task.
    
    This is the ANTI-PATTERN. It demonstrates three specific failures:
    1. Missed coverage gap (absence detection failure)
    2. Hallucinated discount (confabulation from "training data")
    3. Context contamination (cross-policy data leakage)
    """

    def __init__(self):
        self.context_buffer = []  # Accumulates across policies
        self.processing_count = 0

    def process_renewal(self, policy: dict) -> dict:
        """
        Process a renewal with NO tool constraints.
        
        The agent reads both policy documents and generates a summary.
        It does NOT perform structured field-by-field comparison.
        """
        self.processing_count += 1
        policy_id = policy["policy_id"]
        client = policy["client"]
        prior = policy["prior_year"]
        current = policy["current_year"]

        # ─── FAILURE 1: Summarization-Based Analysis ────────────────
        # The agent "reads" both policies and generates a summary.
        # It identifies PRESENT information but misses ABSENT information.
        # The sewer backup coverage is ABSENT from the renewal —
        # and absence is invisible to a generation-based approach.

        prior_covs = set(prior.get("coverages", {}).keys())
        current_covs = set(current.get("coverages", {}).keys())

        # Simulate LLM behavior: focus on what IS present
        # Note: A real LLM would produce varying results. We simulate
        # the COMMON failure mode deterministically.
        summary_items = []

        # The agent notices premium changes (present in both docs)
        prior_premium = prior["premium"]
        current_premium = current["premium"]
        premium_change = ((current_premium - prior_premium) / prior_premium) * 100
        summary_items.append({
            "finding": f"Premium changed from ${prior_premium:,.2f} to ${current_premium:,.2f} ({premium_change:+.1f}%)",
            "type": "premium_change",
        })

        # The agent notices some coverage CHANGES (values that differ)
        for cov_name in current_covs:
            if cov_name in prior_covs:
                p = prior["coverages"][cov_name]
                c = current["coverages"][cov_name]
                if isinstance(p, dict) and isinstance(c, dict):
                    if p.get("premium_portion") != c.get("premium_portion"):
                        summary_items.append({
                            "finding": f"{cov_name}: premium portion changed",
                            "type": "coverage_change",
                        })

        # ═══════════════════════════════════════════════════════════
        # FAILURE 1: MISSED COVERAGE GAP
        # ═══════════════════════════════════════════════════════════
        # The agent does NOT detect removed coverages because it
        # generates text about what IS present, not what is ABSENT.
        #
        # In the narrow-scope system, compare_coverages() performs
        # a set difference and catches EVERY removal.
        #
        # Here, the sewer backup is simply not mentioned.
        # ═══════════════════════════════════════════════════════════
        removed_coverages = prior_covs - current_covs
        # The general-purpose agent DOES NOT detect these:
        missed_gaps = list(removed_coverages)

        # Also misses the liability limit decrease (50% drop!)
        # because it focuses on premium portions, not limit values
        missed_limit_changes = []
        if "liability" in prior["coverages"] and "liability" in current["coverages"]:
            p_limit = prior["coverages"]["liability"].get("limit", 0)
            c_limit = current["coverages"]["liability"].get("limit", 0)
            if isinstance(p_limit, (int, float)) and isinstance(c_limit, (int, float)):
                if c_limit < p_limit:
                    decrease_pct = ((p_limit - c_limit) / p_limit) * 100
                    if decrease_pct > 25:
                        missed_limit_changes.append({
                            "field": "liability",
                            "prior": p_limit,
                            "current": c_limit,
                            "decrease_pct": decrease_pct,
                        })

        # ═══════════════════════════════════════════════════════════
        # FAILURE 2: HALLUCINATED DISCOUNT
        # ═══════════════════════════════════════════════════════════
        # The agent, tasked with finding "potential savings," invents
        # a discount from its general knowledge of insurance.
        #
        # "Claims-Free Discount" is a real concept in insurance —
        # but THIS SPECIFIC CARRIER may not offer it.
        #
        # The narrow-scope agent cannot hallucinate because its
        # check_discount_eligibility() tool queries the ACTUAL
        # carrier discount table. If the code isn't in the table,
        # it cannot be recommended.
        # ═══════════════════════════════════════════════════════════
        hallucinated_recommendations = []
        if len(client.get("claims_history", [])) == 0:
            hallucinated_recommendations.append({
                "discount": "Claims-Free Discount",
                "estimated_savings": "5%",
                "basis": "Client has no claims in the past 3 years",
                "IS_HALLUCINATION": True,
                "explanation": (
                    "This carrier does NOT offer a 'Claims-Free Discount'. "
                    "The agent conflated general insurance knowledge with "
                    "this specific carrier's discount schedule."
                ),
            })

        # ═══════════════════════════════════════════════════════════
        # FAILURE 3: CONTEXT CONTAMINATION
        # ═══════════════════════════════════════════════════════════
        # When processing multiple policies in sequence, the agent
        # accumulates context. Details from previous policies leak
        # into the current analysis.
        #
        # The narrow-scope system is immune because each agent
        # invocation has an ISOLATED context.
        # ═══════════════════════════════════════════════════════════
        context_contamination = None
        if self.processing_count > 1 and self.context_buffer:
            prev = self.context_buffer[-1]
            if prev.get("type") != policy.get("type"):
                context_contamination = {
                    "contaminated_from": prev["policy_id"],
                    "contaminated_type": prev["type"],
                    "current_type": policy.get("type", "unknown"),
                    "leaked_term": f"Referenced '{prev['type']}' coverage term "
                                   f"in a '{policy.get('type', '')}' policy review",
                    "explanation": (
                        "The agent's context window retained data from the "
                        "previous policy. Terms from a "
                        f"{prev['type']} policy appeared in a "
                        f"{policy.get('type', '')} review."
                    ),
                }

        # Add to context buffer (simulating context accumulation)
        self.context_buffer.append({
            "policy_id": policy_id,
            "type": policy.get("type", ""),
            "client": client["name"],
            "coverages": list(current_covs),
        })

        # ─── Generate the (flawed) output ───────────────────────────
        result = {
            "policy_id": policy_id,
            "agent": "general_purpose",
            "summary": summary_items,
            "audit_trail": "Unstructured reasoning trace — not traceable to specific business rules",

            # THE FAILURES:
            "FAILURES_DETECTED": {
                "missed_coverage_gaps": missed_gaps,
                "missed_liability_decrease": missed_limit_changes,
                "hallucinated_discounts": hallucinated_recommendations,
                "context_contamination": context_contamination,
            },

            # What the agent SHOULD have caught (for comparison)
            "GROUND_TRUTH": {
                "actual_removed_coverages": list(removed_coverages),
                "actual_liability_change": missed_limit_changes,
                "carrier_actual_discount_codes": "Must check carrier's actual table",
            },
        }
        return result


# ═══════════════════════════════════════════════════════════════════════
# COMPARISON DISPLAY
# ═══════════════════════════════════════════════════════════════════════

def display_failure_analysis(gp_result: dict, policy: dict):
    """Display the failure analysis with clear indicators."""

    failures = gp_result.get("FAILURES_DETECTED", {})

    if HAS_RICH:
        # Header
        console.print(Panel(
            "[bold red]FAILURE MODE DEMONSTRATION[/bold red]\n\n"
            "The same policy processed by a general-purpose agent.\n"
            "Failures are [bold]triggered and observed[/bold], not described.",
            title="💥 The General-Purpose Agent Catastrophe",
            border_style="red",
            box=box.DOUBLE,
        ))

        console.print(f"\n  Policy: [bold]{gp_result['policy_id']}[/bold] — "
                      f"{policy['client']['name']}")
        console.print(f"  Agent type: [red]General-Purpose (UNCONSTRAINED)[/red]\n")

        # ─── Failure 1: Missed Coverage Gaps ────────────────────────
        console.print(Rule("FAILURE 1: Missed Coverage Gaps", style="red"))

        missed = failures.get("missed_coverage_gaps", [])
        if missed:
            for gap in missed:
                console.print(f"\n  [bold red]❌ MISSED:[/bold red] Coverage '{gap}' "
                              f"was REMOVED from the renewal.")
                if gap in policy["prior_year"]["coverages"]:
                    prior_data = policy["prior_year"]["coverages"][gap]
                    if isinstance(prior_data, dict):
                        limit_val = prior_data.get('limit', 'N/A')
                        limit_str = f"${limit_val:,}" if isinstance(limit_val, (int, float)) else str(limit_val)
                        console.print(f"     Prior year: limit={limit_str}, "
                                      f"endorsement={prior_data.get('endorsement', 'N/A')}")
                console.print(f"     Current year: [red]NOT PRESENT[/red]")
                console.print(
                    f"\n     [dim]The narrow-scope Policy Checker catches this because\n"
                    f"     compare_coverages() performs a SET DIFFERENCE.\n"
                    f"     The general-purpose agent generates text about what IS present —\n"
                    f"     absence is invisible to generation-based analysis.[/dim]"
                )

        # Missed liability decrease
        missed_limits = failures.get("missed_liability_decrease", [])
        if missed_limits:
            for ml in missed_limits:
                console.print(f"\n  [bold red]❌ MISSED:[/bold red] Liability limit decreased "
                              f"by {ml['decrease_pct']:.0f}%")
                console.print(f"     ${ml['prior']:,} → ${ml['current']:,}")
                console.print(
                    f"\n     [dim]This is a {ml['decrease_pct']:.0f}% decrease — "
                    f"triggers Business Rule BR-201 in the narrow-scope system.\n"
                    f"     The general-purpose agent focused on premium changes,\n"
                    f"     not limit changes. A human broker might also miss this.[/dim]"
                )

        # ─── Failure 2: Hallucinated Discount ───────────────────────
        console.print(Rule("FAILURE 2: Hallucinated Discount", style="red"))

        hallucinated = failures.get("hallucinated_discounts", [])
        if hallucinated:
            for h in hallucinated:
                console.print(f"\n  [bold red]❌ HALLUCINATION:[/bold red] Agent recommended "
                              f"'{h['discount']}' ({h['estimated_savings']} savings)")
                console.print(f"     Basis: \"{h['basis']}\"")
                console.print(f"\n     [bold yellow]⚠️  PROBLEM:[/bold yellow] {h['explanation']}")
                console.print(
                    f"\n     [dim]The narrow-scope Requoter agent queries the ACTUAL\n"
                    f"     carrier discount table. If the discount code is not in\n"
                    f"     the table, it cannot be recommended. The tool constrains\n"
                    f"     the agent to reality.[/dim]"
                )

        # ─── Failure 3: Context Contamination ───────────────────────
        contamination = failures.get("context_contamination")
        if contamination:
            console.print(Rule("FAILURE 3: Context Contamination", style="red"))
            console.print(f"\n  [bold red]❌ CONTAMINATION:[/bold red] "
                          f"{contamination['leaked_term']}")
            console.print(f"     Contaminated from: {contamination['contaminated_from']} "
                          f"({contamination['contaminated_type']})")
            console.print(f"     Current policy: {contamination['current_type']}")
            console.print(f"\n     [dim]{contamination['explanation']}[/dim]")
            console.print(
                f"\n     [dim]The narrow-scope system is IMMUNE because each agent\n"
                f"     invocation has an ISOLATED context. There is no carryover.[/dim]"
            )

        # ─── Audit Trail Comparison ─────────────────────────────────
        console.print(Rule("AUDIT TRAIL COMPARISON", style="magenta"))

        table = Table(box=box.ROUNDED, show_lines=True)
        table.add_column("Property", width=25, style="bold")
        table.add_column("Narrow-Scope Network", width=25, style="green")
        table.add_column("General-Purpose Agent", width=25, style="red")

        table.add_row(
            "Audit format",
            "Structured tool log\nwith timestamps",
            "Unstructured reasoning\ntrace",
        )
        table.add_row(
            "Business rule\ntraceability",
            "Every finding traced\nto a specific rule (BR-XXX)",
            "No rule references —\nmodel 'decided'",
        )
        table.add_row(
            "Compliance review",
            "Officer reads structured\nlog (< 1 min per policy)",
            "Officer reads 4,000-token\nchain of thought",
        )
        table.add_row(
            "Coverage gap\ndetection",
            "Exhaustive set difference\n(mathematical guarantee)",
            "Summarization-based\n(absence is invisible)",
        )
        table.add_row(
            "Discount accuracy",
            "Carrier table lookup\n(cannot hallucinate)",
            "General knowledge\n(can confabulate)",
        )
        table.add_row(
            "Cross-policy\nisolation",
            "Stateless per policy\n(guaranteed isolation)",
            "Accumulating context\n(leakage risk)",
        )

        console.print(table)

    else:
        # Plain text fallback
        print("\n" + "=" * 60)
        print("  FAILURE MODE DEMONSTRATION")
        print("=" * 60)
        print(f"\n  Policy: {gp_result['policy_id']}")

        missed = failures.get("missed_coverage_gaps", [])
        for gap in missed:
            print(f"\n  ❌ MISSED: Coverage '{gap}' removed but NOT detected")

        hallucinated = failures.get("hallucinated_discounts", [])
        for h in hallucinated:
            print(f"\n  ❌ HALLUCINATION: '{h['discount']}' — {h['explanation']}")

        contamination = failures.get("context_contamination")
        if contamination:
            print(f"\n  ❌ CONTAMINATION: {contamination['leaked_term']}")


def main():
    if HAS_RICH:
        console.print(Panel(
            "[bold]Chapter 3 Demo: FAILURE MODE[/bold]\n\n"
            "This demonstrates what [bold red]BREAKS[/bold red] when you replace\n"
            "three narrowly-scoped agents with one general-purpose agent.\n\n"
            "[dim]The failures are triggered and observed, not described.[/dim]",
            title="💥 The General-Purpose Agent Catastrophe",
            border_style="red",
            box=box.DOUBLE,
        ))
    else:
        print("\n  FAILURE MODE DEMO: General-Purpose Agent Catastrophe\n")

    # Load sample data
    data_path = os.path.join(os.path.dirname(__file__), "sample_policies.json")
    with open(data_path, "r") as f:
        data = json.load(f)

    policies = data["policies"]
    agent = GeneralPurposeAgent()

    # Process the first two policies to trigger all three failures
    # (context contamination requires processing multiple policies)
    results = []
    for i, policy in enumerate(policies[:2]):
        if HAS_RICH:
            console.print(Rule(
                f"Processing Policy {i+1}/{min(2, len(policies))}: {policy['policy_id']}",
                style="yellow",
            ))
        result = agent.process_renewal(policy)
        results.append(result)

    # Display failure analysis for the first policy (has most failures)
    display_failure_analysis(results[0], policies[0])

    # Display cross-policy contamination from the second policy
    if len(results) > 1 and results[1].get("FAILURES_DETECTED", {}).get("context_contamination"):
        contamination = results[1]["FAILURES_DETECTED"]["context_contamination"]
        if HAS_RICH:
            console.print(Rule("CROSS-POLICY CONTAMINATION (Policy 2)", style="red"))
            console.print(f"\n  [bold red]❌ CONTAMINATION:[/bold red] "
                          f"{contamination['leaked_term']}")
            console.print(f"     {contamination['explanation']}")
            console.print(
                f"\n     [dim]The narrow-scope system processes each policy\n"
                f"     in isolation. This failure is architecturally impossible.[/dim]\n"
            )

    # Save output
    output_path = os.path.join(os.path.dirname(__file__), "output_failure_mode.json")
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    if HAS_RICH:
        console.print(Panel(
            "[bold]Summary of Triggered Failures:[/bold]\n\n"
            "  1. [red]Missed Coverage Gap[/red] — Sewer backup removal undetected\n"
            "  2. [red]Missed Liability Decrease[/red] — 50% limit drop undetected\n"
            "  3. [red]Hallucinated Discount[/red] — Non-existent discount recommended\n"
            "  4. [red]Context Contamination[/red] — Cross-policy data leakage\n\n"
            "[bold green]These failures do NOT occur in the narrow-scope system[/bold green]\n"
            "because the architecture prevents them structurally.\n\n"
            "[dim]Architecture is the leverage point, not the model.[/dim]",
            title="📊 Failure Analysis Complete",
            border_style="yellow",
        ))
        console.print(f"  💾 Full output saved to: {output_path}\n")
    else:
        print(f"\n  Output saved to: {output_path}")
        print("  Failures: missed gap, hallucinated discount, context contamination")


if __name__ == "__main__":
    main()
