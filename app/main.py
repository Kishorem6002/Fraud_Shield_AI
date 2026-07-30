# FinGuard AI — Main Entry Point

import argparse
import sys

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich import box
from rich.text import Text

from app.config.config import configure_logging, get_settings
from app.models.decision_models import DecisionReport, Verdict
from app.providers import get_provider
from app.agent.registration_agent import RegistrationAgent
from app.services.gemini_service import LLMService
from app.services.risk_engine import RiskEngine
from app.services.report_generator import ReportGenerator
from app.tools.app_info_tool import AppInfoTool
from app.tools.permission_tool import PermissionTool
from app.tools.developer_tool import DeveloperTool
from app.tools.certificate_tool import CertificateTool
from app.tools.reputation_tool import ReputationTool
from app.tools.risk_scoring_tool import RiskScoringTool
from app.tools.gemini_decision_tool import GeminiDecisionTool

console = Console()


# ------------------------------------------------------------------
# CLI
# ------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="fingaurd",
        description="FinGuard AI — Android Financial App Security Investigator",
    )
    parser.add_argument(
        "package_name",
        help="Android package name to investigate e.g. com.phonepe.fake.upi",
    )
    parser.add_argument(
        "--mode",
        choices=["auto", "adb", "json"],
        default="auto",
        help="Data source mode (default: auto)",
    )
    return parser.parse_args()


# ------------------------------------------------------------------
# Dependency wiring
# ------------------------------------------------------------------

def build_agent() -> RegistrationAgent:
    """Instantiate and wire all dependencies."""
    provider = get_provider()
    gemini_service = LLMService()
    risk_engine = RiskEngine()

    return RegistrationAgent(
        provider=provider,
        app_info_tool=AppInfoTool(),
        permission_tool=PermissionTool(),
        developer_tool=DeveloperTool(),
        certificate_tool=CertificateTool(),
        reputation_tool=ReputationTool(),
        risk_scoring_tool=RiskScoringTool(risk_engine=risk_engine),
        gemini_decision_tool=GeminiDecisionTool(gemini_service=gemini_service),
        report_generator=ReportGenerator(),
    )


# ------------------------------------------------------------------
# Display
# ------------------------------------------------------------------

def display_report(report: DecisionReport) -> None:
    """Render the final DecisionReport to the terminal using Rich."""

    # Verdict colour
    verdict_colors = {
        Verdict.SAFE: "bold green",
        Verdict.SUSPICIOUS: "bold yellow",
        Verdict.HIGH_RISK: "bold red",
    }
    verdict_color = verdict_colors[report.verdict]

    console.print()
    console.rule("[bold cyan]FinGuard AI — Security Investigation Report[/bold cyan]")
    console.print()

    # ── Application Identity ──────────────────────────────────────────
    id_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    id_table.add_column("Field", style="cyan")
    id_table.add_column("Value")
    id_table.add_row("App Name", report.app_info.app_name)
    id_table.add_row("Package", report.app_info.package_name)
    id_table.add_row("Version", f"{report.app_info.version_name} (code: {report.app_info.version_code})")
    id_table.add_row("Install Source", report.app_info.install_source or "Unknown")
    console.print(Panel(id_table, title="[bold]Application Identity[/bold]", border_style="cyan"))

    # ── Risk Score ────────────────────────────────────────────────────
    score = report.risk_report.overall_risk_score
    bd = report.risk_report.score_breakdown
    score_table = Table(box=box.SIMPLE, show_header=False, padding=(0, 2))
    score_table.add_column("Component", style="cyan")
    score_table.add_column("Score")
    score_table.add_row("Permission Risk", f"{bd.permission_score}/40")
    score_table.add_row("Developer Risk", f"{bd.developer_score}/20")
    score_table.add_row("Certificate Risk", f"{bd.certificate_score}/20")
    score_table.add_row("Reputation Risk", f"{bd.reputation_score}/20")
    score_table.add_row("[bold]TOTAL[/bold]", f"[bold]{score}/100[/bold]")
    console.print(Panel(score_table, title="[bold]Risk Score Breakdown[/bold]", border_style="yellow"))

    # ── Permissions ───────────────────────────────────────────────────
    perm = report.permission_report
    perm_text = (
        f"Total: {perm.total_permissions}  |  "
        f"Dangerous: [red]{perm.dangerous_count}[/red]  |  "
        f"Sensitive: [yellow]{perm.sensitive_count}[/yellow]  |  "
        f"Normal: [green]{perm.normal_count}[/green]\n"
    )
    if perm.dangerous_permissions:
        perm_text += "\n[red]Dangerous:[/red] " + ", ".join(
            p.split(".")[-1] for p in perm.dangerous_permissions
        )
    if perm.high_risk_combinations:
        perm_text += "\n\n[bold red]High-Risk Combinations:[/bold red]"
        for combo in perm.high_risk_combinations:
            perm_text += f"\n  • {combo}"
    console.print(Panel(perm_text, title="[bold]Permission Analysis[/bold]", border_style="red"))

    # ── Gemini Analysis ───────────────────────────────────────────────
    analysis_label = "AI Analysis (Groq)" if report.is_gemini_analysis else "Rule-Based Analysis (LLM Unavailable)"
    gemini_text = f"[bold]Threat Summary:[/bold]\n{report.threat_summary}\n\n"
    gemini_text += f"[bold]Reasoning:[/bold]\n{report.reasoning}\n\n"
    if report.evidence:
        gemini_text += "[bold]Evidence:[/bold]\n"
        for ev in report.evidence:
            gemini_text += f"  • {ev}\n"
    gemini_text += f"\n[bold]Recommendation:[/bold]\n{report.recommendation}"
    console.print(Panel(gemini_text, title=f"[bold]{analysis_label}[/bold]", border_style="blue"))

    # ── Final Verdict ─────────────────────────────────────────────────
    verdict_text = Text(
        f"  {report.verdict.value}  (confidence: {report.confidence:.0%})",
        style=verdict_color,
        justify="center",
    )
    console.print(Panel(verdict_text, title="[bold]Final Verdict[/bold]", border_style=verdict_color))
    console.print()


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------

def main() -> None:
    """Load config, build agent, run investigation, display report."""
    settings = get_settings()
    configure_logging(settings)

    args = parse_args()

    console.print(
        Panel(
            f"[bold cyan]FinGuard AI v{settings.app_version}[/bold cyan]\n"
            f"Investigating: [yellow]{args.package_name}[/yellow]",
            border_style="cyan",
        )
    )

    try:
        agent = build_agent()
        report = agent.investigate(args.package_name)
        display_report(report)
        sys.exit(0 if report.verdict.value == "SAFE" else 1)

    except Exception as exc:
        console.print(f"[bold red]Investigation failed:[/bold red] {exc}")
        sys.exit(2)


if __name__ == "__main__":
    main()
