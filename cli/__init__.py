"""CLI module for command-line interface."""

from .menu import main
from .prompts import select_browser

__all__ = [
    "main",
    "select_browser",
]
