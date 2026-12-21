# ---
# title: tests/quality_support.py
# description: scripts/*.sh 고급 품질 검증 테스트 모듈이 공유하는 실행 컨텍스트 값 객체 및 격리 실행 헬퍼
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] 2,226줄 거대 테스트 모듈(22 imports)을 단일 책임 단위로 분해하고, 7개 위치 인자에 의한
#   위치 결합도(Connascence of Position)를 불변 파라미터 객체(ScriptExecutionConfig)로 제거하기 위해 분리했다.
#   참고 도서: 『소프트웨어 아키텍처 The Hard Parts』(Connascence of Position · 모듈 분해),
#   『리팩터링 2판』 Ch.6(매개변수 객체 만들기), 『클린 소프트웨어』(ADP), 『Code Complete 2』 Ch.7·11,
#   『읽기 쉬운 코드』 Ch.2-3.
#   참고 표준: ISO/IEC 25010:2023 Maintainability, Neal Ford Evolutionary Fitness Functions (https://nealford.com).
# [동작] 입력: 스크립트 경로·인자 목록·ScriptExecutionConfig(작업 디렉터리·TMPDIR·셸·PATH·로캘·환경변수) →
#   처리: 격리 환경(PYTHONDONTWRITEBYTECODE 제거, TMPDIR/LC_ALL 고정)에서 subprocess 실행 및 참조 오라클 제공 →
#   출력: CommandOutcome 불변 값 객체 및 결정적 디렉터리/검색 스냅샷 반환
# [확인] arch-fitness.py --strict tests, ruff check tests, source-header lint, unittest/pytest 통과
# [한계] 테스트 실행 헬퍼 전용 모듈이며 프로덕션 런타임 진입점으로 사용하지 않는다.

"""Shared execution fixtures, value objects, and reference oracles for script tests."""

# ruff: noqa: ERA001

from __future__ import annotations

import contextlib
import contextvars
import os
import signal
import stat
import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPTS_DIR_ENV_VAR = "FREERIDE_MUTATION_SCRIPTS_DIR"
_SCRIPTS_DIR_OVERRIDE: contextvars.ContextVar[Path | None] = contextvars.ContextVar(
    "freeride_scripts_dir_override", default=None
)
SCRIPT_NAMES = (
    "help.sh",
    "locate.sh",
    "reset.sh",
    "run.sh",
    "snippets.sh",
    "test.sh",
)
SIGNAL_CPP_SOURCE = (
    "#include <cstdio>\n"
    "#include <cstdlib>\n"
    "#include <unistd.h>\n"
    "int main() {\n"
    '  const char* pid_path = std::getenv("SIGNAL_PID_FILE");\n'
    "  if (pid_path != nullptr) {\n"
    '    FILE* handle = std::fopen(pid_path, "w");\n'
    "    if (handle != nullptr) {\n"
    '      std::fprintf(handle, "%d\\n", static_cast<int>(getpid()));\n'
    "      std::fclose(handle);\n"
    "    }\n"
    "  }\n"
    "  sleep(30);\n"
    "  return 0;\n"
    "}\n"
)


@dataclass(frozen=True)
class CommandOutcome:
    """Immutable command execution result Value Object."""

    returncode: int
    stdout: str
    stderr: str


@dataclass(frozen=True)
class ScriptExecutionConfig:
    """Parameter object eliminating positional coupling in script execution calls."""

    working_dir: Path
    temp_probe_dir: Path
    shell_binary: str | None = None
    extra_bin_dir: Path | None = None
    locale_name: str = "C"
    extra_env: Mapping[str, str] | None = None
    timeout_sec: float = 20.0


def set_scripts_dir_override(scripts_dir: Path) -> contextvars.Token[Path | None]:
    """Bind a thread/context-local scripts directory override for mutation testing."""
    return _SCRIPTS_DIR_OVERRIDE.set(scripts_dir)


def reset_scripts_dir_override(token: contextvars.Token[Path | None]) -> None:
    """Restore the previous thread/context-local scripts directory override."""
    _SCRIPTS_DIR_OVERRIDE.reset(token)


def resolve_scripts_dir() -> Path:
    """Return active scripts directory, honoring context-local or env mutation override."""
    context_override = _SCRIPTS_DIR_OVERRIDE.get()
    if context_override is not None:
        return context_override
    override_dir = os.environ.get(SCRIPTS_DIR_ENV_VAR)
    return Path(override_dir) if override_dir else SCRIPTS_DIR


def build_isolated_env(config: ScriptExecutionConfig) -> dict[str, str]:
    """Build deterministic subprocess environment isolated to config.temp_probe_dir."""
    environment = os.environ.copy()
    environment.pop("PYTHONDONTWRITEBYTECODE", None)
    environment.pop("FREERIDE_TRACK_ROOT", None)
    environment.pop("GREP_OPTIONS", None)
    environment.pop("NO_COLOR", None)
    base_path = "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"
    if config.extra_bin_dir is not None:
        environment["PATH"] = f"{config.extra_bin_dir}:{base_path}"
    else:
        environment["PATH"] = base_path
    environment["TMPDIR"] = str(config.temp_probe_dir)
    environment["LC_ALL"] = config.locale_name
    if config.extra_env:
        environment.update(config.extra_env)
    return environment


def _terminate_process_group(process: subprocess.Popen[Any]) -> None:
    """Force-terminate an entire process group to avoid orphan FIFO readers."""
    with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
        os.killpg(process.pid, signal.SIGKILL)
    with contextlib.suppress(ProcessLookupError, PermissionError, OSError):
        process.kill()
    with contextlib.suppress(subprocess.TimeoutExpired, OSError):
        process.wait(timeout=2)


def execute_script(
    script_path: Path,
    arguments: Sequence[str],
    config: ScriptExecutionConfig,
) -> CommandOutcome:
    """Run a track script directly or under an explicit shell binary."""
    command: list[str] = (
        [config.shell_binary, str(script_path), *arguments]
        if config.shell_binary is not None
        else [str(script_path), *arguments]
    )
    process = subprocess.Popen(
        command,
        cwd=str(config.working_dir),
        env=build_isolated_env(config),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        stdout_text, stderr_text = process.communicate(timeout=config.timeout_sec)
    except subprocess.TimeoutExpired:
        _terminate_process_group(process)
        close_process_handles(process)
        raise
    return CommandOutcome(
        returncode=process.returncode,
        stdout=stdout_text,
        stderr=stderr_text,
    )


def create_executable_stub(bin_dir: Path, command_name: str, body: str) -> Path:
    """Create an executable helper stub inside an isolated PATH directory."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    stub_path = bin_dir / command_name
    stub_path.write_text(body, encoding="utf-8")
    stub_path.chmod(0o755)
    return stub_path


def snapshot_directory(root_dir: Path) -> dict[str, tuple[str, object, int]]:
    """Capture deterministic snapshot of dirs, symlinks, file bytes, and modes."""
    snapshot: dict[str, tuple[str, object, int]] = {}
    if not root_dir.exists():
        return snapshot
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames.sort()
        filenames.sort()
        current_dir = Path(dirpath)
        _record_snapshot_entries(root_dir, current_dir, dirnames, True, snapshot)
        _record_snapshot_entries(root_dir, current_dir, filenames, False, snapshot)
    return snapshot


def _record_snapshot_entries(
    root_dir: Path,
    current_dir: Path,
    entry_names: Sequence[str],
    is_dir_group: bool,
    snapshot: dict[str, tuple[str, object, int]],
) -> None:
    """Record directory or file metadata entries into snapshot dictionary."""
    for entry_name in entry_names:
        entry_path = current_dir / entry_name
        relative_path = entry_path.relative_to(root_dir).as_posix()
        if entry_path.is_symlink():
            snapshot[relative_path] = ("symlink", os.readlink(entry_path), 0)
        elif is_dir_group:
            mode_bits = stat.S_IMODE(entry_path.lstat().st_mode)
            snapshot[relative_path] = ("dir", b"", mode_bits)
        else:
            mode_bits = stat.S_IMODE(entry_path.lstat().st_mode)
            snapshot[relative_path] = ("file", entry_path.read_bytes(), mode_bits)


def discover_available_shells() -> list[str]:
    """Return available bash/zsh interpreters for cross-shell verification."""
    candidates = ["/bin/bash", "/opt/homebrew/bin/bash", "/bin/zsh"]
    return [
        shell_path
        for shell_path in candidates
        if os.path.isfile(shell_path) and os.access(shell_path, os.X_OK)
    ]


def wait_for_child_pid(pid_file: Path, timeout_sec: float = 10.0) -> int:
    """Poll pid_file until the spawned C++ binary writes its OS process ID."""
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        if pid_file.exists():
            content = pid_file.read_text(encoding="utf-8").strip()
            if content.isdigit():
                return int(content)
        time.sleep(0.02)
    raise AssertionError(f"Timed out waiting for child PID file: {pid_file}")


def wait_for_process_exit(child_pid: int, timeout_sec: float = 2.0) -> bool:
    """Return True once child_pid no longer exists in the OS process table."""
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            os.kill(child_pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            return False
        time.sleep(0.02)
    return False


def force_kill_pid(target_pid: int) -> None:
    """Force-kill a stray child PID if it survived signal handling."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.kill(target_pid, signal.SIGKILL)


def close_process_handles(child_process: subprocess.Popen[Any]) -> None:
    """Ensure child process is reaped and PIPE descriptors are closed."""
    if child_process.poll() is None:
        child_process.kill()
        child_process.wait(timeout=2)
    if child_process.stdout:
        child_process.stdout.close()
    if child_process.stderr:
        child_process.stderr.close()


def _collect_file_matches(
    workspace_dir: Path,
    file_path: Path,
    query_bytes: bytes,
) -> list[str]:
    """Return fixed-string grep-formatted lines for one non-binary file."""
    raw_bytes = file_path.read_bytes()
    if b"\x00" in raw_bytes:
        return []
    relative_posix = file_path.relative_to(workspace_dir).as_posix()
    matches: list[str] = []
    for line_number, line_bytes in enumerate(raw_bytes.splitlines(), start=1):
        if query_bytes in line_bytes:
            decoded = line_bytes.decode("utf-8", errors="surrogateescape")
            matches.append(f"{relative_posix}:{line_number}:{decoded}")
    return matches


def python_reference_fixed_search(
    workspace_dir: Path,
    root_names: Sequence[str],
    search_query: str,
) -> list[str]:
    """Pure-Python reference oracle for grep -rnFI sorted by LC_ALL=C bytes."""
    matched_lines: list[str] = []
    query_bytes = search_query.encode("utf-8")
    for root_name in root_names:
        root_path = workspace_dir / root_name
        if not root_path.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root_path):
            dirnames.sort()
            filenames.sort()
            for filename in filenames:
                file_path = Path(dirpath) / filename
                matched_lines.extend(
                    _collect_file_matches(workspace_dir, file_path, query_bytes)
                )
    matched_lines.sort(key=lambda text: text.encode("utf-8", errors="surrogateescape"))
    return matched_lines
