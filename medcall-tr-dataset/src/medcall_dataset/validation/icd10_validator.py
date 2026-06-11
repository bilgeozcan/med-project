"""ICD-10 code validation for MedCall-TR dataset."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


class ICD10Validator:
    """Validator for ICD-10 medical codes."""

    def __init__(self) -> None:
        """Initialize validator by loading ICD-10 codes from JSON file."""
        self.valid_codes: dict[str, dict[str, str]] = self._load_codes()
        logger.info(f"ICD10Validator initialized with {len(self.valid_codes)} codes")

    def _load_codes(self) -> dict[str, dict[str, str]]:
        """Load ICD-10 codes from bundled JSON file.

        Returns:
            Dictionary mapping ICD-10 codes to their metadata.
        """
        # Get path relative to this module
        module_dir = Path(__file__).parent.parent
        codes_file = module_dir / "data" / "icd10_codes.json"

        if not codes_file.exists():
            logger.warning(f"ICD-10 codes file not found at {codes_file}")
            return {}

        try:
            with open(codes_file, "r", encoding="utf-8") as f:
                codes = json.load(f)
            return codes
        except (json.JSONDecodeError, IOError) as e:
            logger.error(f"Failed to load ICD-10 codes from {codes_file}: {e}")
            return {}

    def is_valid(self, code: str) -> bool:
        """Check if a code exists in the official ICD-10 list.

        Args:
            code: ICD-10 code to validate (e.g., 'G43.9')

        Returns:
            True if code is in the list, False otherwise.
        """
        if not code:
            return False
        normalized = code.strip().upper()
        return normalized in self.valid_codes

    def get_name(self, code: str) -> str:
        """Get the official name for an ICD-10 code.

        Args:
            code: ICD-10 code (e.g., 'G43.9')

        Returns:
            The name of the condition, or "Unknown" if code not found.
        """
        if not code:
            return "Unknown"
        normalized = code.strip().upper()
        code_info = self.valid_codes.get(normalized, {})
        return code_info.get("name", "Unknown")

    def get_branch(self, code: str) -> str:
        """Get the medical branch for an ICD-10 code.

        Args:
            code: ICD-10 code (e.g., 'G43.9')

        Returns:
            The medical branch (e.g., 'Neurology'), or empty string if not found.
        """
        if not code:
            return ""
        normalized = code.strip().upper()
        code_info = self.valid_codes.get(normalized, {})
        return code_info.get("branch", "")

    def get_description(self, code: str) -> str:
        """Get the description for an ICD-10 code.

        Args:
            code: ICD-10 code (e.g., 'G43.9')

        Returns:
            The description, or empty string if not found.
        """
        if not code:
            return ""
        normalized = code.strip().upper()
        code_info = self.valid_codes.get(normalized, {})
        return code_info.get("description", "")

    def get_info(self, code: str) -> dict[str, Any]:
        """Get all metadata for an ICD-10 code.

        Args:
            code: ICD-10 code (e.g., 'G43.9')

        Returns:
            Dictionary with keys: is_valid, name, branch, description
        """
        if not code:
            return {
                "is_valid": False,
                "name": "Unknown",
                "branch": "",
                "description": "",
            }
        normalized = code.strip().upper()
        code_info = self.valid_codes.get(normalized, {})
        return {
            "is_valid": normalized in self.valid_codes,
            "name": code_info.get("name", "Unknown"),
            "branch": code_info.get("branch", ""),
            "description": code_info.get("description", ""),
        }

    def get_codes_by_branch(self, branch: str) -> list[tuple[str, str]]:
        """Get all codes for a specific medical branch.

        Args:
            branch: Medical branch name (e.g., 'Neurology')

        Returns:
            List of (code, name) tuples for that branch.
        """
        result = []
        for code, info in self.valid_codes.items():
            if info.get("branch") == branch:
                result.append((code, info.get("name", "Unknown")))
        return sorted(result)

    def get_all_branches(self) -> set[str]:
        """Get all unique medical branches in the dataset.

        Returns:
            Set of branch names.
        """
        branches = set()
        for info in self.valid_codes.values():
            branch = info.get("branch", "").strip()
            if branch:
                branches.add(branch)
        return branches


__all__ = ["ICD10Validator"]
