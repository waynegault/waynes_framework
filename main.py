#!/usr/bin/env python3

"""
Main Entry Point - Framework CLI and Action Orchestrator.

Provides a menu-driven interface for executing registered actions
with integrated session management and error handling.
"""

import logging
import sys

from core.action_registry import ActionRegistry, ActionMetadata
from core.session_manager import SessionManager
from testing.test_framework import Colors, Icons

# Import example actions to auto-register them
try:
    import actions.example_actions  # noqa: F401
except ImportError:
    pass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger("main")


def display_menu(registry: ActionRegistry) -> None:
    """Display the action menu."""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'=' * 60}{Colors.RESET}")
    print(
        f"{Colors.BOLD}{Colors.CYAN}{Icons.ROCKET} Wayne's Framework - Action Menu{Colors.RESET}"
    )
    print(f"{Colors.CYAN}{'=' * 60}{Colors.RESET}")

    actions = registry.get_all_actions()
    # Sort by category then ID
    sorted_actions = sorted(actions.values(), key=lambda x: (x.category.value, x.id))

    current_category = ""
    for action in sorted_actions:
        action_category_str = action.category.value
        if action_category_str != current_category:
            current_category = action_category_str
            print(
                f"\n{Colors.BOLD}{Colors.YELLOW}[ {current_category.upper()} ]{Colors.RESET}"
            )

        print(f"  {Colors.GREEN}{action.id:>2}{Colors.RESET}: {action.name}")
        if action.description:
            print(f"      {Colors.GRAY}{action.description}{Colors.RESET}")

    print(f"\n{Colors.CYAN}{'=' * 60}{Colors.RESET}")
    print(f" {Colors.BOLD}Enter choice (or 'q' to quit):{Colors.RESET} ", end="")


def main() -> None:
    """Main execution loop."""
    session_manager = SessionManager()
    # Use the global registry which has example actions registered
    from core.action_registry import get_action_registry

    registry = get_action_registry()

    try:
        while True:
            display_menu(registry)
            choice = input().strip().lower()

            if choice in {"q", "quit", "exit"}:
                break

            action = registry.get_action(choice)
            if not action:
                print(
                    f"\n{Colors.RED}{Icons.FAIL} Invalid choice: {choice}{Colors.RESET}"
                )
                continue

            print(
                f"\n{Colors.BOLD}{Colors.BLUE}{Icons.GEAR} Executing: {action.name}...{Colors.RESET}"
            )

            try:
                # Ensure session is ready if action requires it
                if not session_manager.ensure_session_ready(action.name):
                    print(
                        f"{Colors.RED}{Icons.FAIL} Failed to initialize session for {action.name}{Colors.RESET}"
                    )
                    continue

                # Execute the action
                if action.function:
                    success = action.function(session_manager)
                    if success:
                        print(
                            f"\n{Colors.GREEN}{Icons.PASS} Action completed successfully.{Colors.RESET}"
                        )
                    else:
                        print(
                            f"\n{Colors.RED}{Icons.FAIL} Action failed.{Colors.RESET}"
                        )
                else:
                    print(
                        f"\n{Colors.YELLOW}{Icons.WARNING} Action has no function defined.{Colors.RESET}"
                    )

            except Exception as e:
                logger.exception(f"Unhandled error executing action {action.name}: {e}")
                print(
                    f"\n{Colors.RED}{Icons.FAIL} An error occurred: {e}{Colors.RESET}"
                )

    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}{Icons.WARNING} Interrupted by user.{Colors.RESET}")
    finally:
        session_manager.close()
        print(f"\n{Colors.CYAN}Goodbye!{Colors.RESET}\n")


if __name__ == "__main__":
    main()
