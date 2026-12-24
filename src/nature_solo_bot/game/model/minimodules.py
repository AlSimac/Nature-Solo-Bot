"""Identifiers and display names for supported mini-modules."""

from __future__ import annotations

from enum import Enum


class Minimodules(Enum):
    ELEPHANT_GRAVEYARD = "Elephant Graveyard"
    SPRING = "Spring"

    @classmethod
    def normalize(cls, value: str | "Minimodules") -> str:
        """Return the internal identifier for a mini-module value or display name."""
        if isinstance(value, cls):
            return value.name.lower()

        for minimodule in cls:
            if value in (minimodule.value, minimodule.name.lower()):
                return minimodule.name.lower()

        return value
