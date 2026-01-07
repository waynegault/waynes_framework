"""
Actions Package.

This package contains user-defined actions that can be executed through
the framework's menu system. Each action should:

1. Be a function that accepts a SessionManager as its first argument
2. Return True on success, False on failure
3. Be registered with the ActionRegistry using ActionMetadata

Example:
    from core import register_action, ActionMetadata, ActionCategory, ActionRequirement

    def my_action(session_manager):
        print("Hello from my action!")
        return True

    register_action(ActionMetadata(
        id="1",
        name="My Action",
        description="Example action",
        category=ActionCategory.UTILITY,
        browser_requirement=ActionRequirement.NONE,
        function=my_action,
    ))
"""

# Import example actions when available
try:
    from actions import example_actions  # noqa: F401
except ImportError:
    pass

__all__: list[str] = []

