"""Check classes for PySentinel system monitoring."""

import math
import os
import shutil

BYTES_PER_MB = 1024 * 1024
BYTES_PER_GB = 1024 * 1024 * 1024
FOLDER_WARN_RATIO = 0.8


def _is_valid_number(value: object) -> bool:
    """Return True if value is a finite int or float (excluding booleans)."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _validate_folders(folders_to_watch: object) -> tuple[list[str], str | None, str | None]:
    """Validate folder list and return (folders, status_if_error, error_detail)."""
    if isinstance(folders_to_watch, str):
        folders = [folders_to_watch]
    elif isinstance(folders_to_watch, list) and all(
        isinstance(path, str) for path in folders_to_watch
    ):
        folders = folders_to_watch
    else:
        return [], "FAIL", "Invalid configuration: folders_to_watch must be a list of paths."

    if not folders:
        return [], "WARN", "No folders configured in folders_to_watch."

    invalid_paths = [
        path for path in folders
        if not path.strip() or not os.path.isdir(path)
    ]
    if invalid_paths:
        formatted = ", ".join(repr(p) for p in invalid_paths)
        return [], "FAIL", f"Invalid folder path(s): {formatted}"

    return folders, None, None


def _scan_folder_files(folder_path: str) -> tuple[list[tuple[str, int]], int]:
    """Walk folder_path excluding __pycache__, returning (files, inaccessible_count)."""
    files: list[tuple[str, int]] = []
    inaccessible_count = 0

    def _on_walk_error(_error: OSError) -> None:
        nonlocal inaccessible_count
        inaccessible_count += 1

    for root, dirnames, filenames in os.walk(folder_path, onerror=_on_walk_error):
        dirnames[:] = [name for name in dirnames if name != "__pycache__"]
        for filename in filenames:
            file_path = os.path.join(root, filename)
            try:
                size_bytes = os.path.getsize(file_path)
                files.append((file_path, size_bytes))
            except OSError:
                inaccessible_count += 1

    return files, inaccessible_count


class Check:
    """Base class for all PySentinel checks."""

    def __init__(self, name: str) -> None:
        self.name = name

    def run(self) -> dict[str, str]:
        """Run the check and return a dictionary with name, status, and detail."""
        raise NotImplementedError("Subclasses must implement the run() method.")

    def _result(self, status: str, detail: str) -> dict[str, str]:
        """Build a standardized result dictionary."""
        return {
            "name": self.name,
            "status": status,
            "detail": detail,
        }


class DiskSpaceCheck(Check):
    """Check free disk space percentage against warning and failure thresholds."""

    def __init__(
        self,
        disk_path: str,
        min_free_percent: float,
        fail_free_percent: float,
        name: str = "DiskSpaceCheck",
    ) -> None:
        super().__init__(name)
        self.disk_path = disk_path
        self.min_free_percent = min_free_percent
        self.fail_free_percent = fail_free_percent

    def run(self) -> dict[str, str]:
        """Check available disk space at disk_path."""
        if not isinstance(self.disk_path, str) or not self.disk_path.strip():
            return self._result("FAIL", "Invalid disk_path: path must be a non-empty string.")

        if not (
            _is_valid_number(self.min_free_percent)
            and _is_valid_number(self.fail_free_percent)
            and 0 <= self.fail_free_percent <= self.min_free_percent <= 100
        ):
            return self._result(
                "FAIL",
                (
                    f"Invalid disk thresholds: min_free_percent={self.min_free_percent!r}, "
                    f"fail_free_percent={self.fail_free_percent!r} "
                    "(expected 0 <= fail_free_percent <= min_free_percent <= 100)."
                ),
            )

        if not os.path.exists(self.disk_path):
            return self._result("FAIL", f"Invalid disk path: '{self.disk_path}' does not exist.")

        try:
            total, _used, free = shutil.disk_usage(self.disk_path)
        except OSError as exc:
            return self._result("FAIL", f"Unable to inspect disk '{self.disk_path}': {exc}")

        if total <= 0:
            return self._result("FAIL", f"Disk '{self.disk_path}' reported zero total capacity.")

        free_percent = (free / total) * 100
        free_gb = free / BYTES_PER_GB
        total_gb = total / BYTES_PER_GB

        if free_percent < self.fail_free_percent:
            status = "FAIL"
        elif free_percent < self.min_free_percent:
            status = "WARN"
        else:
            status = "OK"

        detail = (
            f"{free_percent:.1f}% free on '{self.disk_path}' "
            f"({free_gb:.1f} GB / {total_gb:.1f} GB) "
            f"[warn < {self.min_free_percent}%, fail < {self.fail_free_percent}%]"
        )
        return self._result(status, detail)


class FolderSizeCheck(Check):
    """Check total size of watched folders against max_folder_mb."""

    def __init__(
        self,
        folders_to_watch: list[str],
        max_folder_mb: float,
        name: str = "FolderSizeCheck",
    ) -> None:
        super().__init__(name)
        self.folders_to_watch = folders_to_watch
        self.max_folder_mb = max_folder_mb

    def run(self) -> dict[str, str]:
        """Scan watched folders (excluding __pycache__) and compare size to limit."""
        if not _is_valid_number(self.max_folder_mb) or self.max_folder_mb <= 0:
            return self._result(
                "FAIL",
                f"Invalid folder threshold: max_folder_mb={self.max_folder_mb!r} (must be > 0).",
            )

        folders, error_status, error_detail = _validate_folders(self.folders_to_watch)
        if error_status is not None and error_detail is not None:
            return self._result(error_status, error_detail)

        warn_limit_mb = self.max_folder_mb * FOLDER_WARN_RATIO
        exceeded: list[str] = []
        warnings: list[str] = []
        largest_folder = ""
        largest_mb = -1.0
        total_inaccessible = 0

        for folder in folders:
            files, inaccessible = _scan_folder_files(folder)
            total_inaccessible += inaccessible
            size_mb = sum(size for _, size in files) / BYTES_PER_MB

            if size_mb > largest_mb:
                largest_mb = size_mb
                largest_folder = folder

            if size_mb > self.max_folder_mb:
                exceeded.append(f"'{folder}' ({size_mb:.2f} MB)")
            elif size_mb >= warn_limit_mb:
                warnings.append(f"'{folder}' ({size_mb:.2f} MB)")

        inaccessible_note = (
            f"; skipped {total_inaccessible} inaccessible item(s)"
            if total_inaccessible > 0
            else ""
        )

        if exceeded:
            return self._result(
                "FAIL",
                f"Folder(s) exceed {self.max_folder_mb} MB: {', '.join(exceeded)}{inaccessible_note}",
            )

        if warnings:
            return self._result(
                "WARN",
                f"Folder(s) nearing {self.max_folder_mb} MB limit: {', '.join(warnings)}{inaccessible_note}",
            )

        if total_inaccessible > 0:
            return self._result(
                "WARN",
                (
                    f"Largest folder '{largest_folder}' is {largest_mb:.2f} MB / "
                    f"{self.max_folder_mb} MB{inaccessible_note}"
                ),
            )

        return self._result(
            "OK",
            (
                f"All {len(folders)} folder(s) within {self.max_folder_mb} MB limit "
                f"(largest: '{largest_folder}' at {largest_mb:.2f} MB)"
            ),
        )


class LargeFileCheck(Check):
    """Scan watched folders for files exceeding warning or failure size thresholds."""

    def __init__(
        self,
        folders_to_watch: list[str],
        max_file_mb: float,
        fail_file_mb: float,
        name: str = "LargeFileCheck",
    ) -> None:
        super().__init__(name)
        self.folders_to_watch = folders_to_watch
        self.max_file_mb = max_file_mb
        self.fail_file_mb = fail_file_mb

    def run(self) -> dict[str, str]:
        """Scan watched folders (excluding __pycache__) for oversized files."""
        if not (
            _is_valid_number(self.max_file_mb)
            and _is_valid_number(self.fail_file_mb)
            and 0 < self.max_file_mb <= self.fail_file_mb
        ):
            return self._result(
                "FAIL",
                (
                    f"Invalid file thresholds: max_file_mb={self.max_file_mb!r}, "
                    f"fail_file_mb={self.fail_file_mb!r} "
                    "(expected 0 < max_file_mb <= fail_file_mb)."
                ),
            )

        folders, error_status, error_detail = _validate_folders(self.folders_to_watch)
        if error_status is not None and error_detail is not None:
            return self._result(error_status, error_detail)

        fail_files: list[tuple[str, float]] = []
        warn_files: list[tuple[str, float]] = []
        total_files = 0
        total_inaccessible = 0

        for folder in folders:
            files, inaccessible = _scan_folder_files(folder)
            total_inaccessible += inaccessible
            total_files += len(files)
            for file_path, size_bytes in files:
                size_mb = size_bytes / BYTES_PER_MB
                if size_mb > self.fail_file_mb:
                    fail_files.append((file_path, size_mb))
                elif size_mb > self.max_file_mb:
                    warn_files.append((file_path, size_mb))

        inaccessible_note = (
            f"; skipped {total_inaccessible} inaccessible item(s)"
            if total_inaccessible > 0
            else ""
        )

        if fail_files:
            fail_files.sort(key=lambda item: item[1], reverse=True)
            preview = ", ".join(f"{os.path.basename(p)} ({s:.2f} MB)" for p, s in fail_files[:3])
            return self._result(
                "FAIL",
                f"{len(fail_files)} file(s) exceed {self.fail_file_mb} MB: {preview}{inaccessible_note}",
            )

        if warn_files:
            warn_files.sort(key=lambda item: item[1], reverse=True)
            preview = ", ".join(f"{os.path.basename(p)} ({s:.2f} MB)" for p, s in warn_files[:3])
            return self._result(
                "WARN",
                f"{len(warn_files)} file(s) exceed {self.max_file_mb} MB: {preview}{inaccessible_note}",
            )

        if total_inaccessible > 0:
            return self._result(
                "WARN",
                f"Scanned {total_files} file(s) with no oversized files{inaccessible_note}",
            )

        return self._result(
            "OK",
            f"Scanned {total_files} file(s) across {len(folders)} folder(s); all <= {self.max_file_mb} MB",
        )
