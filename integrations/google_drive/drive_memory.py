"""Backward-compatible facade over integrations.google_drive.transport and services.memory_service."""

from __future__ import annotations

from integrations.google_drive.exceptions import (
    CheckpointError,
    ConcurrencyConflictError,
    DriveMemoryError,
    DriveUnavailableError,
    PermissionDeniedError,
    WriteVerificationError,
)
from integrations.google_drive.transport import (
    DriveTransport,
    GDriveCliTransport,
    InMemoryTestDriveTransport,
)
from services.memory_service import DrivePathBuilder, MemoryService, WriteResult

DriveMemoryClient = MemoryService

__all__ = [
    "CheckpointError",
    "ConcurrencyConflictError",
    "DriveMemoryClient",
    "DriveMemoryError",
    "DrivePathBuilder",
    "DriveTransport",
    "DriveUnavailableError",
    "GDriveCliTransport",
    "InMemoryTestDriveTransport",
    "MemoryService",
    "PermissionDeniedError",
    "WriteResult",
    "WriteVerificationError",
]
