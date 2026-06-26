import json
import sys
import webbrowser
from pathlib import Path

import click
import yaml

from cardsense.converter import convert_all
from cardsense.parser import (
    detect_card_from_text,
    detect_card_with_claude,
    parse_transactions_with_claude,
    CARD_REGISTRY,
)
from cardsense.analyzer import flag_misroutes, compute_summary
from cardsense.dashboard import render_dashboard


def load_config():
    config_path = Path.home() / "CardSense" / "config.yaml"
    with open(config_path) as f:
        return yaml.safe_load(f)


def get_statements_dir():
    config = load_config()
    p = Path(config.get("statements_dir", "~/CardSense/statements")).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_output_dir():
    config = load_config()
    p = Path(config.get("output_dir", "~/CardSense/output")).expanduser()
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_history_path():
    return get_output_dir() / "history.json"


def load_history():
    hp = get_history_path()
    if hp.exists():
        with open(hp) as f:
            return json.load(f)
    return {"version": "1.0", "months": {}}


def save_history(history: dict):
    hp = get_history_path()
    with open(hp, "w") as f:
        json.dump(history, f, indent=2)


def two_most_recent_months(statements_dir: Path):
    """Return the two most recent YYYY/MM folders as (current, previous)."""
    months = sorted(
        [p for p in statements_dir.rglob("*") if p.is_dir() and p.name.isdigit()
         and len(p.name) == 2],
        key=lambda p: str(p),
        reverse=True,
    )
    if len(months) < 1:
        return None, None
    current = months[0]
    previous = months[1] if len(months) > 1 else None
    return current, previous


@click.group()
def cli():
    """CardSense — Canadian credit card statement analyzer."""
    pass


@cli.command()
def setup():
    """First-time setup wizard."""
    click.echo("\n CardSense Setup\n" + "─" * 40)

    config_path = Path.home() / "CardSense" / "config.yaml"
    config_path.parent.mkdir(parents=True, exist_ok=True)

    # API key
    api_key = click.prompt(
        "\nAnthropic API key (get one at console.anthropic.com)",
        hide_input=True
    )

    config = {
        "anthropic_api_key": api_key,
        "statements_dir": str(Path.home() / "CardSense" / "statements"),
        "output_dir": str(Path.home() / "CardSense" / "output"),
        "model": "claude-sonnet-4-6",
        "max_tokens": 4096,
    }

    with open(config_path, "w") as f:
        yaml.dump(config, f)

    click.echo(f"\n✓ Config saved to {config_path}")
    click.echo(f"✓ Drop your PDF statements into: {config['statements_dir']}/YYYY/MM/")
    click.echo("\nNext steps:")
    click.echo("  1. cardsense convert   — converts new PDFs to markdown")
    click.echo("  2. cardsense analyze   — runs analysis and opens dashboard\n")


@cli.command()
def convert():
    """Convert new PDF statements to markdown."""
    statements_dir = get_statements_dir()
    click.echo(f"\nScanning: {statements_dir}")
    converted = convert_all(statements_dir)
    if converted:
        click.echo(f"\n✓ Converted {len(converted)} file(s)")
    else:
        click.echo("✓ Nothing new to convert")


@cli.command()
@click.option("--month", default=None,
              help="Specific month to analyze, e.g. 2026/05")
def analyze(month):
    """Run analysis and open the dashboard."""
    statements_dir = get_statements_dir()
    output_dir = get_output_dir()
    history = load_history()

    # Determine which months to analyze
    if month:
        parts = month.split("/")
        current_dir = statements_dir / parts[0] / parts[1]
        # Previous month
        year, mo = int(parts[0]), int(parts[1])
        if mo == 1:
            prev_month_str = f"{year-1}/12"
        else:
            prev_month_str = f"{year}/{mo-1:02d}"
        prev_parts = prev_month_str.split("/")
        previous_dir = statements_dir / prev_parts[0] / prev_parts[1]
    else:
        current_dir, previous_dir = two_most_recent_months(statements_dir)
        if not current_dir:
            click.echo("No month folders found. Add statements first.")
            sys.exit(1)

    current_key = str(current_dir.relative_to(statements_dir))
    prev_key = str(previous_dir.relative_to(statements_dir)) if previous_dir and previous_dir.exists() else None

    click.echo(f"\nAnalyzing: {current_key} vs {prev_key or 'no previous month'}")

    def process_month(month_dir: Path, month_key: str) -> dict:
        """Parse all .md files in a month folder."""
        if month_key in history["months"]:
            click.echo(f"  Using cached data for {month_key}")
            return history["months"][month_key]

        all_transactions = []
        card_ids_found = []

        for md_file in sorted(month_dir.glob("*.md")):
            click.echo(f"  Parsing: {md_file.name} ...", end=" ", flush=True)
            text = md_file.read_text(encoding="utf-8")

            # Detect card
            card_id = detect_card_from_text(text)
            if not card_id:
                click.echo("card not recognized, asking Claude ...", end=" ", flush=True)
                response = detect_card_with_claude(text)
                if response:
                    click.echo(f"detected as {response}")
                    # For now, default to first card in registry
                    card_id = list(CARD_REGISTRY.keys())[0]
                else:
                    card_id = "td-infinite-visa"

            if card_id not in card_ids_found:
                card_ids_found.append(card_id)

            transactions = parse_transactions_with_claude(text, card_id)
            click.echo(f"{len(transactions)} transactions")
            all_transactions.extend(transactions)

        # Flag misroutes and compute summary
        all_transactions = flag_misroutes(all_transactions)
        summary = compute_summary(all_transactions, card_ids_found)
        summary["transactions"] = all_transactions

        history["months"][month_key] = summary
        save_history(history)
        return summary

    current_data = process_month(current_dir, current_key)
    prev_data = (
        process_month(previous_dir, prev_key)
        if previous_dir and previous_dir.exists() and prev_key
        else {"total": 0.0, "by_card": {}, "by_category": {}, "by_merchant": {}}
    )

    # Render dashboard
    dashboard_path = output_dir / "dashboard.html"
    misroutes = [t for t in current_data.get("transactions", []) if t.get("is_misrouted")]

    render_dashboard(
        current_month=current_key,
        prev_month=prev_key or "N/A",
        current=current_data,
        prev=prev_data,
        current_misroutes=misroutes,
        cards=CARD_REGISTRY,
        output_path=dashboard_path,
    )

    click.echo(f"\n✓ Dashboard saved: {dashboard_path}")
    click.echo("  Opening in browser...")
    webbrowser.open(f"file://{dashboard_path}")


@cli.command()
def status():
    """Show what's in your history."""
    history = load_history()
    months = list(history.get("months", {}).keys())
    if not months:
        click.echo("No history yet. Run `cardsense analyze` first.")
        return
    click.echo(f"\nHistory: {len(months)} month(s)")
    for m in sorted(months):
        data = history["months"][m]
        click.echo(f"  {m}  —  ${data.get('total', 0):.2f}")