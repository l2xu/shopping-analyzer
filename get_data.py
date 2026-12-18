"""
Lidl Receipt Data Updater - Entry Point

This is the main entry point for the shopping analyzer application.
For first-time setup, use the 'initial' command.
For monthly updates (adds only new data and sorts by date), use the 'update' command.
To read all stored receipts again after an update of this tool, use 'initial --refresh'.

Usage:
    python get_data.py                             # Interactive menu
    python get_data.py initial --browser firefox   # Non-interactive initial setup
    python get_data.py update --browser safari     # Non-interactive update
    python get_data.py initial --refresh           # Re-read and replace all stored receipts
    python get_data.py update --country bg --browser chromium  # Bulgaria

Supported browsers: firefox, chrome, chromium, edge, brave, safari (macOS only).
You have to be logged in to Lidl Plus on the Lidl website in that browser.
"""

import argparse
import sys

from cli import main
from config import LidlConfig
from workflows import initial_setup, update_data


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="get_data.py",
        description="Extract and manage Lidl receipt data from your online purchase history.",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Common arguments for both subcommands
    def add_common_args(subparser: argparse.ArgumentParser) -> None:
        subparser.add_argument(
            "--browser",
            choices=list(LidlConfig.get_available_browsers()),
            help="Browser in which you are logged in to Lidl Plus (non-interactive mode)",
        )
        subparser.add_argument(
            "--country",
            metavar="CODE",
            help="Two-letter country code (e.g., 'de', 'bg', 'nl'). Default: de",
        )

    # Initial setup subcommand
    initial_parser = subparsers.add_parser(
        "initial",
        help="Extract all historical receipt data (first-time setup)",
    )
    add_common_args(initial_parser)
    initial_parser.add_argument(
        "--refresh",
        action="store_true",
        help="Read all receipts again and replace the stored ones "
        "(after an update of this tool). Makes a backup first.",
    )

    # Update subcommand
    update_parser = subparsers.add_parser(
        "update",
        help="Add only new receipts since last run",
    )
    add_common_args(update_parser)

    return parser


def run_workflow(args: argparse.Namespace, workflow_func, **kwargs) -> bool:
    """Run a workflow with the browser given on the command line."""
    # Set country if provided
    if args.country:
        LidlConfig.set_country(args.country)

    # Without --browser the user is asked interactively
    return workflow_func(browser=args.browser, **kwargs)


if __name__ == "__main__":
    parser = create_parser()
    args = parser.parse_args()

    if args.command == "initial":
        success = run_workflow(args, initial_setup, refresh=args.refresh)
        if success:
            print("✓ Initial Setup erfolgreich abgeschlossen!")
        else:
            print("✗ Initial Setup fehlgeschlagen!")
            sys.exit(1)

    elif args.command == "update":
        success = run_workflow(args, update_data)
        if success:
            print("✓ Update erfolgreich abgeschlossen!")
        else:
            print("✗ Update fehlgeschlagen!")
            sys.exit(1)

    else:
        # No subcommand - run interactive menu
        main()
