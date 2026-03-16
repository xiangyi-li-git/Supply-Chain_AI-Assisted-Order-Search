#!/usr/bin/env python3
"""
Order Search CLI

Usage:
    python cli.py "find SOs in CN with no SO issued"
    python cli.py "cancelled GPU orders in Singapore" --execute
    python cli.py "WO20231010000003 not released" -e -v
    python cli.py --demo
"""

import argparse
import json
import sys
import time

from dotenv import load_dotenv

load_dotenv()

# ── ANSI colours ──────────────────────────────────────────────────────────────
RESET   = "\033[0m"
BOLD    = "\033[1m"
DIM     = "\033[2m"
CYAN    = "\033[36m"
GREEN   = "\033[32m"
YELLOW  = "\033[33m"
RED     = "\033[31m"
BLUE    = "\033[34m"
MAGENTA = "\033[35m"
WHITE   = "\033[37m"


def _hline(char="─", width=72, color=DIM):
    print(f"{color}{char * width}{RESET}")


def _header(text: str):
    _hline("═")
    print(f"{BOLD}{CYAN}  {text}{RESET}")
    _hline("═")


def _print_filters(filters):
    """Print parsed filters in a readable colour table."""
    print(f"\n{BOLD}{YELLOW}  Parsed Filters:{RESET}")
    _hline()

    # Build display dict — skip None and default pagination
    display = {
        k: v for k, v in filters.model_dump().items()
        if v is not None and k not in ("page_num", "page_size")
    }

    if not display:
        print(f"  {DIM}(no filters extracted){RESET}")
    else:
        for key, val in display.items():
            label = key.replace("_", " ").ljust(28)
            print(f"  {CYAN}{label}{RESET} = {GREEN}{val}{RESET}")
    _hline()


def _print_results(records: list, verbose: bool = False):
    """Print SO records in a compact table."""
    if not records:
        print(f"\n  {YELLOW}No results found.{RESET}\n")
        return

    print(f"\n{BOLD}{WHITE}  Results  ({len(records)} records){RESET}")
    _hline()

    header = (
        f"  {'SO ID':<20} {'Status':<10} {'WO ID':<22} "
        f"{'Region':<6} {'Demand Date':<12} {'Released':<9} {'Config'}"
    )
    print(f"{DIM}{header}{RESET}")
    _hline("-")

    for r in records:
        status_color = RED if r.get("status") == 10 else (
            GREEN if r.get("status") == 3 else YELLOW
        )
        print(
            f"  {CYAN}{r.get('soId', ''):<20}{RESET}"
            f" {status_color}{r.get('statusDesc', ''):<10}{RESET}"
            f" {r.get('woId', ''):<22}"
            f" {r.get('woRegion', ''):<6}"
            f" {r.get('soDeliveryDemandDate', ''):<12}"
            f" {'Y' if r.get('isReleased') else 'N':<9}"
            f" {r.get('soConfig', '')}"
        )

        if verbose:
            key_fields = [
                "soEstimatedDeliveryDate", "isSoFrozen", "finalCommitEmptyReason",
                "woStatusDesc", "woSoAllocatedStatusDesc",
            ]
            for f in key_fields:
                if r.get(f) not in (None, "", False):
                    print(f"    {DIM}{f}: {r[f]}{RESET}")

    _hline()
    print(f"  {DIM}{len(records)} result(s){RESET}\n")


def run_search(query: str, execute: bool = False, verbose: bool = False):
    from agent.core import parse_query

    _header(f"Order Search  ·  \"{query}\"")

    # ── Step 1: Parse ─────────────────────────────────────────────────────────
    print(f"\n  {DIM}Parsing query with AI...{RESET}", end="", flush=True)
    t0 = time.time()
    try:
        filters = parse_query(query)
    except Exception as e:
        print(f"\n  {RED}Parse error: {e}{RESET}\n")
        sys.exit(1)
    print(f"  {GREEN}done{RESET} {DIM}({time.time()-t0:.1f}s){RESET}")

    _print_filters(filters)

    if not execute:
        print(f"  {DIM}(use --execute / -e to run the search){RESET}\n")
        return

    # ── Step 2: Search ────────────────────────────────────────────────────────
    from tools.search_tools import search_orders
    import os

    mode = "mock" if os.getenv("USE_MOCK_DATA", "true").lower() != "false" else "API"
    print(f"\n  {DIM}Executing search [{mode}]...{RESET}", end="", flush=True)
    t1 = time.time()
    try:
        records = search_orders(filters)
    except Exception as e:
        print(f"\n  {RED}Search error: {e}{RESET}\n")
        sys.exit(1)
    print(f"  {GREEN}done{RESET} {DIM}({time.time()-t1:.1f}s){RESET}")

    _print_results(records, verbose=verbose)


def main():
    parser = argparse.ArgumentParser(
        description="AI-powered Order Search CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py "find SOs in CN with no SO issued"
  python cli.py "cancelled GPU orders in Singapore" --execute
  python cli.py "WO20231010000003 not released" -e -v
  python cli.py --demo
        """,
    )
    parser.add_argument("query", nargs="?", help="Natural language search query")
    parser.add_argument("--execute", "-e", action="store_true",
                        help="Execute the search after parsing")
    parser.add_argument("--verbose", "-v", action="store_true",
                        help="Show extra SO fields in results")
    parser.add_argument("--demo", action="store_true",
                        help="Run all demo queries")

    args = parser.parse_args()

    if args.demo:
        from data.mock_data import DEMO_QUERIES
        for q in DEMO_QUERIES:
            run_search(q, execute=True, verbose=False)
            print()
        return

    if not args.query:
        parser.print_help()
        sys.exit(1)

    run_search(args.query.strip(), execute=args.execute, verbose=args.verbose)


if __name__ == "__main__":
    main()
