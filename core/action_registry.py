#!/usr/bin/env python3

"""
Action Registry - Centralized Action Metadata Registry.

Provides a unified registry for all application actions with typed metadata,
providing a single source of truth for action management.
"""

import logging
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

logger = logging.getLogger(__name__)


class ActionCategory(Enum):
    """Categories of actions based on their primary function."""

    DATABASE = "database"
    WORKFLOW = "workflow"
    BROWSER = "browser"
    ANALYTICS = "analytics"
    UTILITY = "utility"


class ActionRequirement(Enum):
    """Browser requirements for actions."""

    NONE = "none"
    DRIVER_ONLY = "driver"
    FULL_SESSION = "session"


@dataclass
class ActionMetadata:
    """
    Comprehensive metadata for application actions.
    """

    id: str
    name: str
    description: str
    category: ActionCategory
    browser_requirement: ActionRequirement
    function: Optional[Callable[..., object]] = None
    requires_confirmation: bool = False
    confirmation_message: Optional[str] = None
    close_session_after: bool = False
    enable_caching: bool = False
    max_args: int = 0
    menu_order: int = 999
    is_test_action: bool = False
    is_meta_action: bool = False
    input_hint: Optional[str] = None


class ActionRegistry:
    """
    Centralized registry for all application actions.
    """

    def __init__(self) -> None:
        self._actions: dict[str, ActionMetadata] = {}
        self._menu_actions: list[ActionMetadata] = []
        self._test_actions: list[ActionMetadata] = []
        self._meta_actions: list[ActionMetadata] = []
        self._initialized = False

    def register(self, action: ActionMetadata) -> None:
        """Register a new action with the registry."""
        if action.id in self._actions:
            raise ValueError(f"Action with ID '{action.id}' already registered")

        self._actions[action.id] = action

        if action.is_test_action:
            self._test_actions.append(action)
            self._test_actions.sort(key=lambda x: x.menu_order)
        elif action.is_meta_action:
            self._meta_actions.append(action)
            self._meta_actions.sort(key=lambda x: x.menu_order)
        else:
            self._menu_actions.append(action)
            self._menu_actions.sort(key=lambda x: x.menu_order)

    def set_action_function(
        self, action_id: str, function: Callable[..., object]
    ) -> None:
        """Assign the executable function for a registered action."""
        action = self._actions.get(action_id)
        if action is None:
            logger.error(
                "Attempted to assign function to unknown action_id '%s'", action_id
            )
            return
        action.function = function

    def get_action(self, action_id: str) -> Optional[ActionMetadata]:
        """Get action metadata by ID."""
        return self._actions.get(action_id)

    def get_all_actions(self) -> dict[str, ActionMetadata]:
        """Get all registered actions."""
        return self._actions.copy()

    def get_menu_actions(self) -> list[ActionMetadata]:
        """Get all menu actions in display order."""
        return self._menu_actions.copy()

    def get_test_actions(self) -> list[ActionMetadata]:
        """Get all test actions."""
        return self._test_actions.copy()

    def get_meta_actions(self) -> list[ActionMetadata]:
        """Get all meta actions."""
        return self._meta_actions.copy()

    def initialize_default_actions(self) -> None:
        """Initialize the registry with default application actions."""
        if self._initialized:
            return

        # Register core utility actions
        self.register(
            ActionMetadata(
                id="q",
                name="Exit",
                description="Exit the application",
                category=ActionCategory.UTILITY,
                browser_requirement=ActionRequirement.NONE,
                is_meta_action=True,
                menu_order=999,
            )
        )

        self._initialized = True


# Global registry instance
_action_registry: Optional[ActionRegistry] = None


def get_action_registry() -> ActionRegistry:
    """Get the global action registry instance."""
    global _action_registry
    if _action_registry is None:
        _action_registry = ActionRegistry()
        _action_registry.initialize_default_actions()
    return _action_registry


def register_action(action: ActionMetadata) -> None:
    """Register a new action with the global registry."""
    get_action_registry().register(action)


def get_action(action_id: str) -> Optional[ActionMetadata]:
    """Get action metadata by ID from global registry."""
    return get_action_registry().get_action(action_id)
