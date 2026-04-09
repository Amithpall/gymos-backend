"""Utility functions for generating unique IDs."""
import random
import string
from typing import Set


def generate_unique_numeric_id(existing_ids: Set[int], min_length: int = 4) -> int:
    """Generate a unique random numeric ID with at least min_length digits.
    
    Args:
        existing_ids: Set of existing IDs to avoid duplicates
        min_length: Minimum number of digits (default 4, max 6)
    
    Returns:
        A unique random numeric ID
    """
    # Use 6 digits to ensure good uniqueness
    length = max(min_length, 4)
    length = min(length, 6)  # Cap at 6 digits (max 999999)
    
    max_attempts = 1000
    for _ in range(max_attempts):
        # Generate a random number with the specified number of digits
        min_val = 10 ** (length - 1)  # e.g., 1000 for length 4
        max_val = 10 ** length - 1     # e.g., 9999 for length 4
        new_id = random.randint(min_val, max_val)
        if new_id not in existing_ids:
            return new_id
    raise ValueError(f"Could not generate unique ID after {max_attempts} attempts")


def generate_unique_gym_code(existing_codes: Set[str], min_length: int = 4) -> str:
    """Generate a unique random gym code with at least min_length digits.
    
    Args:
        existing_codes: Set of existing codes to avoid duplicates
        min_length: Minimum number of digits (default 4)
    
    Returns:
        A unique random gym code
    """
    # Use 6 digits for good uniqueness
    length = max(min_length, 4)
    max_attempts = 1000
    for _ in range(max_attempts):
        new_code = ''.join([str(random.randint(0, 9)) for _ in range(length)])
        if new_code not in existing_codes:
            return new_code
    raise ValueError(f"Could not generate unique gym code after {max_attempts} attempts")


def generate_unique_member_id(existing_ids: Set[str], min_length: int = 4) -> str:
    """Generate a unique random member ID with at least min_length digits.
    
    Args:
        existing_ids: Set of existing IDs to avoid duplicates
        min_length: Minimum number of digits (default 4)
    
    Returns:
        A unique random member ID with at least min_length digits
    """
    # Use 6 digits for good uniqueness
    length = max(min_length, 4)
    max_attempts = 1000
    for _ in range(max_attempts):
        new_id = ''.join([str(random.randint(0, 9)) for _ in range(length)])
        if new_id not in existing_ids:
            return new_id
    raise ValueError(f"Could not generate unique member ID after {max_attempts} attempts")


def generate_qr_code_data(gym_id: int, member_id: str, member_name: str) -> str:
    """Generate QR code data string.
    
    Args:
        gym_id: The gym ID
        member_id: The unique member ID
        member_name: The member's name
    
    Returns:
        JSON string for QR code
    """
    import json
    return json.dumps({
        "gym_id": gym_id,
        "member_id": member_id,
        "member_name": member_name
    })
