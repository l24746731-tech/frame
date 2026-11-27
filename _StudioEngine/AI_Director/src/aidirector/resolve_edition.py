"""Resolve edition detection for FRAME Studio.

Detects whether the installed DaVinci Resolve is Free or Studio edition
using evidence-based methods. Results are structured with evidence,
weak indicators, detection methods, and limitations.

Never treat Fusion availability or version heuristics as definitive
evidence of Studio licensing.
"""

from __future__ import annotations

import logging
import os
import subprocess
from typing import Any, Dict, List, Optional

log = logging.getLogger("resolve.edition")

EDITION_FREE = "FREE"
EDITION_STUDIO = "STUDIO"
EDITION_UNKNOWN = "UNKNOWN"


def _default_result() -> Dict[str, Any]:
    return {
        "edition": EDITION_UNKNOWN,
        "confidence": 0.0,
        "evidence": [],  # List of (description, source, weight) tuples
        "weak_indicators": [],  # Potentially suggestive but not definitive
        "detection_methods": [],  # Ordered list of methods attempted
        "limitations": [],  # Known constraints on the detection
        "detected_version": None,
    }


def _find_resolve_executable(
    resolve_path: str = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe",
) -> Optional[str]:
    if not os.path.exists(resolve_path):
        return None
    if not os.path.isfile(resolve_path):
        return None
    try:
        with open(resolve_path, "rb") as _f:
            pass
    except PermissionError:
        return None
    return resolve_path


def _detect_from_registry() -> Dict[str, Any]:
    """Method 1: Check Windows registry for edition."""
    try:
        import winreg
    except ImportError:
        return {}

    results: Dict[str, Any] = {}
    key_paths = [
        r"SOFTWARE\Blackmagic Design\DaVinci Resolve",
        r"SOFTWARE\WOW6432Node\Blackmagic Design\DaVinci Resolve",
    ]

    for key_path in key_paths:
        try:
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path)
            try:
                edition, _ = winreg.QueryValueEx(key, "Edition")
                results["registry_edition"] = edition
                results["detection_method"] = "registry"
                edition_lower = edition.lower().strip()
                if "studio" in edition_lower:
                    results["edition"] = EDITION_STUDIO
                    results["confidence"] = 0.95
                elif "free" in edition_lower:
                    results["edition"] = EDITION_FREE
                    results["confidence"] = 0.95
                else:
                    results["edition"] = EDITION_UNKNOWN
                    results["confidence"] = 0.3
                results["evidence"].append((
                    "Windows registry Edition value",
                    f"key={key_path}, value={edition}",
                    0.9,
                ))
            except FileNotFoundError:
                pass
            winreg.CloseKey(key)
        except Exception as exc:
            log.debug("Registry read failed for %s: %s", key_path, exc)

    return results if results else {}


def _detect_from_executable_metadata(
    resolve_path: str,
) -> Dict[str, Any]:
    """Method 2: Inspect executable metadata (product name/token)."""
    results: Dict[str, Any] = {}

    try:
        ps_cmd = '(Get-Item "' + resolve_path + '").VersionInfo.ProductName'
        ps_result = subprocess.run(
            ["powershell", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if ps_result.returncode == 0:
            product_name = ps_result.stdout.strip()
            results["product_name"] = product_name
            results["detection_method"] = "executable_metadata"
            if "studio" in product_name.lower():
                results["edition"] = EDITION_STUDIO
                results["confidence"] = 0.7
                results["evidence"].append((
                    "Product name contains 'Studio'",
                    f"product_name={product_name}",
                    0.7,
                ))
            else:
                results["weak_indicators"].append((
                    "Product name does not contain 'Studio'",
                    f"product_name={product_name}",
                    0.3,
                ))
    except Exception as exc:
        log.debug("Executable metadata read failed: %s", exc)

    return results


def _detect_from_api_availability() -> Dict[str, Any]:
    """Method 3: Check if DaVinciResolveScript Python module is importable."""
    results: Dict[str, Any] = {}

    try:
        import DaVinciResolveScript as dvr
        results["davinci_script_importable"] = True
        results["detection_method"] = "api_available"

        results["weak_indicators"].append((
            "DaVinciResolveScript Python module is importable",
            "may indicate Studio edition but Free may also have it",
            0.35,
        ))

        try:
            resolve = dvr.scriptapp("Resolve")
            if resolve is not None:
                try:
                    version = resolve.GetVersion()
                    results["api_version"] = version
                except Exception:
                    pass
        except Exception:
            pass

    except ImportError:
        results["davinci_script_not_available"] = True

    return results


def _detect_from_fusion_presence(
    resolve_path: str,
) -> Dict[str, Any]:
    """Method 4: Check for Fusion module files.

    **IMPORTANT: Presence of Fusion modules is explicitly NOT treated as
    definitive evidence of Studio licensing. This method only records the
    observation as a weak indicator.

    DaVinci Resolve Free may include Fusion modules in some builds, and
    the licensing model is separate from the Fusion feature set.
    """
    results: Dict[str, Any] = {"weak_indicators": []}

    resolve_dir = os.path.dirname(os.path.abspath(resolve_path))
    fusion_paths = [
        os.path.join(resolve_dir, "Fusion"),
        os.path.join(resolve_dir, "fusion.dll"),
        os.path.join(resolve_dir, "fusion.exe"),
    ]

    found: List[str] = []
    for fp in fusion_paths:
        if os.path.exists(fp):
            found.append(fp)

    if found:
        results["fusion_found"] = found
        results["detection_method"] = "fusion_presence"
        results["weak_indicators"].append((
            "Fusion module files present in Resolve installation directory",
            "; ".join(found),
            0.15,
        ))

    return results


def _detect_from_version_string(
    version: str,
) -> Dict[str, Any]:
    """Method 5: Heuristic analysis of the version string.

    **Explicitly does NOT claim Studio licensing.** Only records whether
    the version string contains the word 'studio' as a very weak indicator.

    Previous versions used build-number heuristics that have been removed.
    """
    results: Dict[str, Any] = {"weak_indicators": []}

    if not version:
        return results

    results["version"] = version
    results["detection_method"] = "version_string"

    if "studio" in version.lower():
        results["weak_indicators"].append((
            "Version string contains 'studio'",
            version,
            0.05,
        ))

    return results


def detect_resolve_edition(
    resolve_path: str = r"C:\Program Files\Blackmagic Design\DaVinci Resolve\Resolve.exe",
) -> Dict[str, Any]:
    """Detect the installed DaVinci Resolve edition.

    Evidence-based classification:
    - FREE — confirmed free edition
    - STUDIO — confirmed studio edition
    - UNKNOWN — insufficient evidence

    Key principles:
    1. Registry edition value is the most reliable single indicator.
    2. Fusion presence alone does NOT prove Studio.
    3. Version/build heuristics do NOT prove Studio licensing.
    4. API availability is a weak indicator only.
    5. Insufficient evidence → UNKNOWN.

    Args:
        resolve_path: Path to the Resolve executable.

    Returns:
        Dict with edition, confidence, evidence, weak_indicators,
        detection_methods, limitations, and detected_version.
    """
    result = _default_result()

    executable = _find_resolve_executable(resolve_path)
    if executable is None:
        result["limitations"].append(
            "Resolve executable not found or not accessible: " + resolve_path
        )
        result["detection_methods"].append("executable_not_found")
        return result

    result["detected_version"] = None
    result["detection_methods"].append("executable_check")
    result["evidence"].append((
        "Resolve executable located",
        executable,
        0.5,
    ))

    # Attempt to retrieve version string for context (not classification)
    try:
        ps_cmd = '(Get-Item "' + executable + '").VersionInfo.FileVersion'
        ps_result = subprocess.run(
            ["powershell", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if ps_result.returncode == 0:
            version = ps_result.stdout.strip()
            result["detected_version"] = version
            result["evidence"].append((
                "File version retrieved",
                version,
                0.3,
            ))
    except Exception:
        pass

    # --- Method 1: Registry edition (most reliable) ---
    registry_results = _detect_from_registry()
    if registry_results.get("edition") is not None:
        result["edition"] = registry_results["edition"]
        result["confidence"] = registry_results["confidence"]
        # Insert registry at the front of detection_methods
        if "registry" not in result["detection_methods"]:
            result["detection_methods"].insert(0, "registry")
        result["evidence"].extend(registry_results.get("evidence", []))
    else:
        result["detection_methods"].append("registry_no_edition_key")
        result["limitations"].append(
            "Windows registry does not contain an 'Edition' key for DaVinci Resolve"
        )

    # --- Method 2: Executable metadata (secondary signal) ---
    metadata_results = _detect_from_executable_metadata(executable)
    if metadata_results.get("edition") == EDITION_STUDIO:
        if result["edition"] == EDITION_UNKNOWN:
            result["edition"] = EDITION_STUDIO
            result["confidence"] = max(result["confidence"], metadata_results["confidence"])
            result["detection_methods"].append("executable_metadata")
            result["evidence"].extend(metadata_results.get("evidence", []))
    elif metadata_results.get("weak_indicators"):
        for item in metadata_results["weak_indicators"]:
            if item not in result["weak_indicators"]:
                result["weak_indicators"].append(item)
        result["detection_methods"].append("executable_metadata")

    # --- Method 3: API availability (weak indicator only) ---
    api_results = _detect_from_api_availability()
    if api_results.get("davinci_script_importable"):
        already_there = any(
            "DaVinciResolveScript" in str(e[0]) for e in result["weak_indicators"]
        )
        if not already_there:
            result["weak_indicators"].append(api_results["weak_indicators"][0])
            # Insert api_available after registry, before fusion
            inserted = False
            for i, m in enumerate(result["detection_methods"]):
                if m == "fusion_presence":
                    result["detection_methods"].insert(i, "api_available")
                    inserted = True
                    break
            if not inserted:
                result["detection_methods"].append("api_available")
        # NEVER change edition or confidence based on API alone

    # --- Method 4: Fusion presence (weak indicator only) ---
    # Per Sprint 12: Fusion presence does NOT prove Studio
    fusion_results = _detect_from_fusion_presence(executable)
    if fusion_results.get("fusion_found"):
        already_there = any(
            "Fusion module files" in str(e[0]) for e in result["weak_indicators"]
        )
        if not already_there:
            result["weak_indicators"].append((
                "Fusion module files present in Resolve installation directory",
                "; ".join(fusion_results["fusion_found"]),
                0.15,
            ))
        result["detection_methods"].append("fusion_presence")
        result["limitations"].append(
            "Fusion module presence recorded as weak indicator only; "
            "does not confirm Studio edition per Sprint 12 requirements"
        )

    # --- Method 5: Version string (very weak) ---
    if result["detected_version"]:
        version_results = _detect_from_version_string(result["detected_version"])
        if version_results.get("weak_indicators"):
            already_there = any(
                "Version string contains 'studio'" in str(e[0]) for e in result["weak_indicators"]
            )
            if not already_there:
                result["weak_indicators"].extend(version_results["weak_indicators"])
            result["detection_methods"].append("version_string")

    # --- Final classification ---

    if result["edition"] != EDITION_UNKNOWN:
        result["limitations"].append(
            "Edition determined from primary evidence (registry/metadata); "
            "secondary signals recorded for completeness"
        )
    else:
        # Insufficient evidence — remain UNKNOWN
        if result["weak_indicators"]:
            result["limitations"].append(
                "Insufficient evidence for FREE or STUDIO classification. "
                "Weak indicators recorded: "
                + "; ".join(e[0] for e in result["weak_indicators"])
                + ". "
                "Registry edition key missing; Fusion presence is a weak indicator only; "
                "version heuristics not used. API availability is a very weak signal."
            )
        if not result["detection_methods"]:
            result["detection_methods"] = ["executable_check"]

    log.info(
        "Resolve edition detection: %s (confidence=%.2f, methods=%s)",
        result["edition"],
        result["confidence"],
        result["detection_methods"],
    )
    return result


def is_studio_compatible() -> Dict[str, Any]:
    """Check if the installed Resolve is Studio edition with evidence.

    Returns a structured result focusing on the is_studio boolean
    and providing the full evidence context.

    Returns:
        Dict with is_studio, edition, confidence, evidence, weak_indicators,
        detection_methods, limitations, and detected_version.
    """
    edition_info = detect_resolve_edition()

    return {
        "is_studio": edition_info["edition"] == EDITION_STUDIO,
        "edition": edition_info["edition"],
        "confidence": edition_info["confidence"],
        "evidence": edition_info["evidence"],
        "weak_indicators": edition_info["weak_indicators"],
        "detection_methods": edition_info["detection_methods"],
        "limitations": edition_info["limitations"],
        "detected_version": edition_info["detected_version"],
    }