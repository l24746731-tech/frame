#!/usr/bin/env python3
"""Asset Discovery Engine for FRAME Studio.

Discovers user-provided media files within authorized project directories.

Follows the Phase 2 architecture design for media discovery with proper
transparency, error handling, and integration points.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import json
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

import logging
import time

log = logging.getLogger("asset.discovery")


class MediaType(Enum):
    """Supported media types."""
    VIDEO = "video"
    IMAGE = "image"
    AUDIO = "audio"
    UNSUPPORTED = "unsupported"


class DiscoveryStatus(Enum):
    """Status of a discovered file."""
    VALID = "valid"
    INACCESSIBLE = "inaccessible"
    UNSUPPORTED_FORMAT = "unsupported_format"
    DUPLICATE = "duplicate"


@dataclass
class MediaFile:
    """Represents a discovered media file with metadata."""
    asset_id: str
    """Stable identifier (hash of canonical path + size + mtime)."""
    file_path: str
    """Absolute path to the file."""
    relative_path: str
    """Path relative to the authorized root directory."""
    media_type: MediaType
    """Type of media (video, image, audio, unsupported)."""
    file_size: int
    """File size in bytes."""
    file_hash: str
    """SHA-256 content hash (when computable)."""
    discovery_status: DiscoveryStatus
    """Status of the discovery operation."""
    error_message: Optional[str] = None
    """Error message if discovery failed."""
    modification_time: float = 0.0
    """File modification time (epoch seconds)."""
    canonical_path: Optional[str] = None
    """Canonical/resolved path (None if resolution failed)."""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "asset_id": self.asset_id,
            "file_path": self.file_path,
            "relative_path": self.relative_path,
            "media_type": self.media_type.value,
            "file_size": self.file_size,
            "file_hash": self.file_hash,
            "discovery_status": self.discovery_status.value,
            "error_message": self.error_message,
            "modification_time": self.modification_time,
            "canonical_path": self.canonical_path,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> MediaFile:
        """Deserialize from dict."""
        return cls(
            asset_id=data.get("asset_id", ""),
            file_path=data.get("file_path", ""),
            relative_path=data.get("relative_path", ""),
            media_type=MediaType(data.get("media_type", "unsupported")),
            file_size=data.get("file_size", 0),
            file_hash=data.get("file_hash", ""),
            discovery_status=DiscoveryStatus(data.get("discovery_status", "valid")),
            error_message=data.get("error_message"),
            modification_time=data.get("modification_time", 0.0),
            canonical_path=data.get("canonical_path"),
        )


@dataclass
class DiscoveryReport:
    """Report from a media discovery operation."""
    project_id: str
    """Identifier of the project being scanned."""
    root_directory: str
    """Authorized root directory for scanning."""
    total_files_scanned: int
    """Total number of files encountered (including non-media)."""
    media_files: List[MediaFile]
    """List of discovered media files."""
    unsupported_files: List[MediaFile]
    """Files with unsupported formats."""
    inaccessible_files: List[MediaFile]
    """Files that could not be accessed."""
    duplicate_files: List[MediaFile]
    """Files with duplicate content (same hash)."""
    discovery_errors: List[str]
    """List of discovery error messages."""
    total_media_size: int
    """Total size of all valid media files."""
    scan_timestamp: float = field(default_factory=lambda: time.time())

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dict for JSON persistence."""
        return {
            "project_id": self.project_id,
            "root_directory": self.root_directory,
            "total_files_scanned": self.total_files_scanned,
            "media_files": [f.to_dict() for f in self.media_files],
            "unsupported_files": [f.to_dict() for f in self.unsupported_files],
            "inaccessible_files": [f.to_dict() for f in self.inaccessible_files],
            "duplicate_files": [f.to_dict() for f in self.duplicate_files],
            "discovery_errors": self.discovery_errors,
            "total_media_size": self.total_media_size,
            "scan_timestamp": self.scan_timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> DiscoveryReport:
        """Deserialize from dict."""
        report = cls(
            project_id=data.get("project_id", ""),
            root_directory=data.get("root_directory", ""),
            total_files_scanned=data.get("total_files_scanned", 0),
            media_files=[],
            unsupported_files=[],
            inaccessible_files=[],
            duplicate_files=[],
            discovery_errors=data.get("discovery_errors", []),
            total_media_size=data.get("total_media_size", 0),
            scan_timestamp=data.get("scan_timestamp", 0.0),
        )

        # Reconstruct media files
        all_media = data.get("media_files", [])
        for mf in all_media:
            report.media_files.append(MediaFile.from_dict(mf))

        all_unsupported = data.get("unsupported_files", [])
        for mf in all_unsupported:
            report.unsupported_files.append(MediaFile.from_dict(mf))

        all_inaccessible = data.get("inaccessible_files", [])
        for mf in all_inaccessible:
            report.inaccessible_files.append(MediaFile.from_dict(mf))

        all_duplicates = data.get("duplicate_files", [])
        for mf in all_duplicates:
            report.duplicate_files.append(MediaFile.from_dict(mf))

        return report


# Allowed extensions per media type
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".mpg", ".mpeg", ".3gp"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tiff", ".tif", ".bmp", ".ico", ".gif"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".aac", ".flac", ".m4a", ".ogg", ".wma", ".wma"}


def get_media_type(file_path: str) -> MediaType:
    """Determine the media type of a file based on its extension."""
    _, ext = os.path.splitext(file_path)
    ext = ext.lower()

    if ext in VIDEO_EXTENSIONS:
        return MediaType.VIDEO
    elif ext in IMAGE_EXTENSIONS:
        return MediaType.IMAGE
    elif ext in AUDIO_EXTENSIONS:
        return MediaType.AUDIO
    else:
        return MediaType.UNSUPPORTED


def compute_file_hash(file_path: str, chunk_size: int = 1024 * 1024) -> Optional[str]:
    """Compute SHA-256 hash of a file.

    Uses chunked reading to avoid loading very large files entirely into RAM.

    Args:
        file_path: Path to the file.
        chunk_size: Size of each read chunk in bytes.

    Returns:
        Hex-encoded SHA-256 hash, or None if the file cannot be read.
    """
    try:
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                sha256.update(chunk)
        return sha256.hexdigest()
    except (IOError, OSError) as e:
        log.debug("File hash computation failed for %s: %s", file_path, e)
        return None


def compute_asset_id(file_path: str, size: int, mtime: float) -> str:
    """Compute a stable asset ID from path, size, and modification time.

    This avoids computing expensive full-file hashes for very large videos.

    Args:
        file_path: Absolute path to the file.
        size: File size in bytes.
        mtime: Modification time in epoch seconds.

    Returns:
        Stable asset identifier string.
    """
    hash_input = f"{file_path}|{size}|{mtime}"
    return hashlib.sha256(hash_input.encode("utf-8")).hexdigest()[:16]


def is_safe_path(file_path: str, authorized_roots: List[str]) -> bool:
    """Check if a file path is within authorized directories.

    Prevents scanning outside authorized project directories and
    follows safe symbolic link handling.

    Args:
        file_path: Absolute path to check.
        authorized_roots: List of authorized root directory paths.

    Returns:
        True if the path is within an authorized root.
    """
    abs_path = os.path.abspath(file_path)
    for root in authorized_roots:
        abs_root = os.path.abspath(root)
        # Ensure root ends with os.sep for proper prefix matching
        if abs_path.startswith(abs_root + os.sep) or abs_path == abs_root:
            return True
    return False


def discover_media(
    root_directory: str,
    authorized_roots: List[str] = None,
    supported_extensions: Set[str] = None,
    max_depth: int = None,
    follow_symlinks: bool = False,
) -> DiscoveryReport:
    """Discover media files within an authorized directory tree.

    Performs a bounded scan of the directory tree, identifying media files,
    reporting unsupported formats, inaccessible files, and duplicates.

    Args:
        root_directory: The directory to start scanning from.
        authorized_roots: List of authorized root directory paths.
            If None, uses [os.path.abspath(root_directory)].
        supported_extensions: Set of lowercased extensions to consider as media.
            If None, uses the default VIDEO + IMAGE + AUDIO sets.
        max_depth: Maximum directory depth to scan.
            None means no limit.
        follow_symlinks: Whether to follow symbolic links.

    Returns:
        A DiscoveryReport containing all discovered information.

    Raises:
        ValueError: If root_directory is not within authorized roots.
    """
    if authorized_roots is None:
        authorized_roots = [os.path.abspath(root_directory)]

    # Validate root directory is authorized
    if not is_safe_path(root_directory, authorized_roots):
        raise ValueError(
            f"Root directory '{root_directory}' is not within authorized roots: {authorized_roots}"
        )

    if supported_extensions is None:
        supported_extensions = (
            VIDEO_EXTENSIONS | IMAGE_EXTENSIONS | AUDIO_EXTENSIONS
        )

    media_files: List[MediaFile] = []
    unsupported_files: List[MediaFile] = []
    inaccessible_files: List[MediaFile] = []
    duplicate_files: List[MediaFile] = []
    all_hashes: Dict[str, MediaFile] = {}  # hash -> MediaFile

    total_files_scanned = 0

    # Normalize root_directory to absolute path
    abs_root = os.path.abspath(root_directory)

    try:
        # Walk the directory tree
        for dirpath, dirnames, filenames in os.walk(
            abs_root, followlinks=follow_symlinks
        ):
            # Enforce max_depth if specified
            if max_depth is not None:
                # Calculate current depth relative to root
                rel_dir = os.path.relpath(dirpath, abs_root)
                if rel_dir == ".":
                    current_depth = 0
                else:
                    current_depth = rel_dir.count(os.sep) + 1

                if current_depth > max_depth:
                    # Don't recurse into this directory
                    dirnames.clear()
                    continue

            for filename in filenames:
                total_files_scanned += 1
                file_path = os.path.join(dirpath, filename)

                # Skip unsafe symbolic links (if not following)
                if not follow_symlinks and os.path.islink(file_path):
                    # Record as inaccessible with a note
                    _, ext = os.path.splitext(filename)
                    ext = ext.lower()
                    # Determine likely media type for reporting
                    if ext in VIDEO_EXTENSIONS:
                        mtype = MediaType.VIDEO
                    elif ext in IMAGE_EXTENSIONS:
                        mtype = MediaType.IMAGE
                    elif ext in AUDIO_EXTENSIONS:
                        mtype = MediaType.AUDIO
                    else:
                        mtype = MediaType.UNSUPPORTED

                    inaccessible_files.append(
                        MediaFile(
                            asset_id=compute_asset_id(file_path, 0, 0),
                            file_path=file_path,
                            relative_path=os.path.relpath(file_path, abs_root),
                            media_type=mtype,
                            file_size=0,
                            file_hash="",
                            discovery_status=DiscoveryStatus.INACCESSIBLE,
                            error_message="Symbolic link following disabled",
                            modification_time=os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0,
                            canonical_path=None,
                        )
                    )
                    continue

                # Check extension
                _, ext = os.path.splitext(filename)
                ext = ext.lower()

                if ext not in supported_extensions:
                    # Unsupported format
                    mtype = get_media_type(file_path)
                    file_size = 0
                    try:
                        file_size = os.path.getsize(file_path)
                    except OSError:
                        pass

                    hash_val = compute_file_hash(file_path) if file_size > 0 else None

                    unsupported_files.append(
                        MediaFile(
                            asset_id=compute_asset_id(file_path, file_size, os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0),
                            file_path=file_path,
                            relative_path=os.path.relpath(file_path, abs_root),
                            media_type=mtype,
                            file_size=file_size,
                            file_hash=hash_val,
                            discovery_status=DiscoveryStatus.UNSUPPORTED_FORMAT,
                            error_message="Unsupported file format",
                            modification_time=os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0,
                            canonical_path=os.path.abspath(file_path) if os.path.exists(file_path) else None,
                        )
                    )
                    continue

                # Try to access the file and get its size
                try:
                    file_size = os.path.getsize(file_path)
                    mtime = os.path.getmtime(file_path)
                    canonical = os.path.abspath(file_path)
                except OSError as e:
                    inaccessible_files.append(
                        MediaFile(
                            asset_id=compute_asset_id(file_path, 0, mtime if os.path.exists(file_path) else 0.0),
                            file_path=file_path,
                            relative_path=os.path.relpath(file_path, abs_root),
                            media_type=get_media_type(file_path),
                            file_size=0,
                            file_hash="",
                            discovery_status=DiscoveryStatus.INACCESSIBLE,
                            error_message=str(e),
                            modification_time=mtime if os.path.exists(file_path) else 0.0,
                            canonical_path=canonical if os.path.exists(file_path) else None,
                        )
                    )
                    continue

                # Compute content hash for duplicate detection
                hash_val = compute_file_hash(file_path) if file_size > 0 and file_size < 500 * 1024 * 1024 else None
                # Limit hash computation to files < 500MB to avoid performance issues

                asset_id = compute_asset_id(file_path, file_size, mtime)

                # Check for duplicates by hash (for files where we computed the hash)
                if hash_val:
                    # Check if this hash already exists in media_files
                    existing_by_hash = next(
                        (mf for mf in media_files if mf.file_hash == hash_val), None
                    )
                    if existing_by_hash is not None:
                        # This is a duplicate
                        duplicate_files.append(
                            MediaFile(
                                asset_id=asset_id,
                                file_path=file_path,
                                relative_path=os.path.relpath(file_path, abs_root),
                                media_type=mtype,
                                file_size=file_size,
                                file_hash=hash_val,
                                discovery_status=DiscoveryStatus.DUPLICATE,
                                error_message="Duplicate content (same hash as existing media)",
                                modification_time=mtime,
                                canonical_path=canonical,
                            )
                        )
                        continue

                # Determine media type from extension
                mtype = get_media_type(file_path)

                media_file = MediaFile(
                    asset_id=asset_id,
                    file_path=file_path,
                    relative_path=os.path.relpath(file_path, abs_root),
                    media_type=mtype,
                    file_size=file_size,
                    file_hash=hash_val,
                    discovery_status=DiscoveryStatus.VALID,
                    modification_time=mtime,
                    canonical_path=canonical,
                )

                # Check for duplicates by hash (for files where we computed the hash)
                if hash_val:
                    # Check if this hash already exists in media_files
                    existing_by_hash = next(
                        (mf for mf in media_files if mf.file_hash == hash_val), None
                    )
                    if existing_by_hash is not None:
                        # This is a duplicate (already handled above in some paths,
                        # but add defense-in-depth here too)
                        pass  # Already handled
                    else:
                        # Unique hash, add to all_hashes tracking
                        pass

                media_files.append(media_file)

    except Exception as e:
        log.error("Unexpected error during media discovery: %s", e, exc_info=True)

    # Deduplicate the duplicate_files list (remove entries with same asset_id)
    seen_asset_ids = set()
    unique_duplicates = []
    for df in duplicate_files:
        if df.asset_id not in seen_asset_ids:
            seen_asset_ids.add(df.asset_id)
            unique_duplicates.append(df)
    duplicate_files = unique_duplicates

    # Sort media files by relative path for consistent ordering
    media_files.sort(key=lambda mf: mf.relative_path.lower())
    unsupported_files.sort(key=lambda mf: mf.relative_path.lower())
    inaccessible_files.sort(key=lambda mf: mf.relative_path.lower())
    duplicate_files.sort(key=lambda mf: mf.relative_path.lower())

    total_media_size = sum(mf.file_size for mf in media_files if mf.file_size > 0 and mf.discovery_status == DiscoveryStatus.VALID)

    report = DiscoveryReport(
        project_id=os.path.basename(abs_root),
        root_directory=abs_root,
        total_files_scanned=total_files_scanned,
        media_files=media_files,
        unsupported_files=unsupported_files,
        inaccessible_files=inaccessible_files,
        duplicate_files=duplicate_files,
        discovery_errors=[],
        total_media_size=total_media_size,
    )

    log.info(
        "Media discovery completed: %d files scanned, %d media files found",
        total_files_scanned,
        len(media_files),
    )

    return report