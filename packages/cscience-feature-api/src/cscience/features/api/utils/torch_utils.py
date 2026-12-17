"""Device selection shared by the Torch-backed features."""

import re

import torch


def resolve_device(preferred_device: str, force_device: bool = False) -> torch.device:
    """Resolve a process-local CUDA ordinal. Pinned workers must never fall back."""
    if preferred_device == "cpu":
        return torch.device("cpu")
    match = re.fullmatch(r"cuda(?::(0|[1-9][0-9]*))?", preferred_device)
    if match is None:
        raise ValueError(f"Expected cpu, cuda or cuda:N, got {preferred_device!r}")
    count = torch.cuda.device_count() if torch.cuda.is_available() else 0
    if int(match[1] or 0) >= count:
        if force_device:
            raise RuntimeError(f"Preferred device {preferred_device} is not available. Visible GPUs: {count}.")
        return torch.device("cpu")
    return torch.device(preferred_device)
