# ---
# title: tests/test_advanced_quality.py
# description: scripts/*.sh 6종 피트니스 게이트·동시성/TOCTOU·시그널·CWE-22/59·결함주입 검증
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] 거대 단일 테스트 모듈의 임포트 과다(FF-06)와 사각지대 자작 AST 검사기 한계를 해소하고,
#   reset.sh 103줄 God 함수·SSOT 드리프트·소문자 상수 회귀·CWE-22 형제 접두 탈출·zsh chmod 000 누수를 막는다.
#   모듈을 책임별로 분해하고 공식 arch-fitness.py --strict 게이트·셸 함수 길이(<=65L)·readonly 상수·
#   doctree SSOT 수렴·확장 CWE-22/59·동시성·시그널·다중 셸 무누수 회귀 검증을 고정한다.
#   참고 도서: 『소프트웨어 아키텍처 The Hard Parts』(Neal Ford Fitness Functions · Connascence),
#   『Building Evolutionary Architectures 2nd Ed.』, 『켄트 벡의 Tidy First』, 『클린 소프트웨어』(ADP),
#   『리팩터링 2판』, 『Code Complete 2』 Ch.7·8·11, 『데이터 중심 어플리케이션 설계』 Ch.7-8,
#   『Efficient Linux at the Command Line』, 『읽기 쉬운 코드』 Ch.2-3.
#   참고 표준·논문: MITRE CWE-22/CWE-59/CWE-367 (https://cwe.mitre.org/data/definitions/22.html),
#   Papadakis et al. Mutation Testing Advances (arXiv:1808.05969), ISTQB CTFL v4.0.1 §4.3,
#   OpenJDK JEP 330 (https://openjdk.org/jeps/330),
#   POSIX.1-2024 §12.2 (https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap12.html),
#   ISO/IEC 25010:2023 Maintainability & Security, clig.dev (https://clig.dev/),
#   Google Shell Style Guide (https://google.github.io/styleguide/shellguide.html), PEP 8, PEP 257.
# [동작] 준비: 격리 임시 워크스페이스·외부/형제 접두 희생자 디렉터리·스텁 PATH 구성 →
#   실행: 아키텍처 피트니스(arch-fitness·cli-audit·source-header·셸 식별자/길이/상수/SSOT 수렴),
#   동시성 8프로세스·TOCTOU 심링크 스왑, SIGTERM·zsh chmod 000 무누수, CWE-22/59 탈출 및 FIFO 검증 →
#   단언: 피트니스 위반 0건, SSOT 드리프트 0건, 동시 실패 0건, 임시파일 누수 0건, CWE-22/59 100% 차단
# [확인] unittest, pytest, arch-fitness.py --strict, cli-audit --strict, ruff check, source-header lint 통과
# [한계] 차분·변형·쌍대조합·상태머신·변이 테스트는 단일 책임 원칙에 따라 동반 테스트 모듈로 분리했다.

"""Architectural fitness, concurrency, TOCTOU, signal, and CWE-22/59 tests for track scripts."""

# ruff: noqa: ERA001

from __future__ import annotations

import concurrent.futures
import os
import re
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

try:
    from tests.quality_support import (
        REPO_ROOT,
        SCRIPT_NAMES,
        SCRIPTS_DIR,
        SIGNAL_CPP_SOURCE,
        CommandOutcome,
        ScriptExecutionConfig,
        build_isolated_env,
        close_process_handles,
        create_executable_stub,
        discover_available_shells,
        execute_script,
        force_kill_pid,
        resolve_scripts_dir,
        wait_for_child_pid,
        wait_for_process_exit,
    )
except ImportError:
    from quality_support import (
        REPO_ROOT,
        SCRIPT_NAMES,
        SCRIPTS_DIR,
        SIGNAL_CPP_SOURCE,
        CommandOutcome,
        ScriptExecutionConfig,
        build_isolated_env,
        close_process_handles,
        create_executable_stub,
        discover_available_shells,
        execute_script,
        force_kill_pid,
        resolve_scripts_dir,
        wait_for_child_pid,
        wait_for_process_exit,
    )

MAX_SHELL_FUNCTION_LINES = 65
MAX_RESTORE_KATA_LINES = 50
MIN_AVAILABLE_SHELLS = 2
REGULAR_FILE_MODE = 0o644
EXECUTABLE_FILE_MODE = 0o755
STRICT_PRIVATE_MODE = 0o600
RESET_ZSH_HOTFIX_BLOCKS: tuple[tuple[str, str], ...] = (
    (
        '  cleanup_temp_files\n  if [ -n "${ZSH_VERSION:-}" ]; then\n    trap - ZERR\n  fi\n',
        "  cleanup_temp_files\n",
    ),
    (
        "trap 'handle_signal HUP' HUP  # ---- 1\n"
        'if [ -n "${ZSH_VERSION:-}" ]; then\n'
        "  trap 'cleanup_temp_files' ZERR\n"
        "fi\n",
        "trap 'handle_signal HUP' HUP  # ---- 1\n",
    ),
    (
        '  if [ "$recursive_find_exit_code" -ne 0 ]; then\n'
        '    rm -f -- "$find_raw_file" "$recursive_list_file"\n'
        '    find_raw_file=""\n'
        '    recursive_list_file=""\n',
        '  if [ "$recursive_find_exit_code" -ne 0 ]; then\n',
    ),
    (
        '  done < "$recursive_list_file"\n'
        '  rm -f -- "$recursive_list_file"\n'
        '  recursive_list_file=""\n'
        "}\n",
        '  done < "$recursive_list_file"\n}\n',
    ),
)

FORBIDDEN_SHELL_IDENTIFIERS = frozenset(
    {
        "kdir",
        "sdir",
        "skel",
        "src",
        "dest",
        "base",
        "rc",
        "out",
        "tmp_dir",
        "tmp_base",
        "dir",
        "file",
        "query",
        "target",
        "roots",
        "candidate",
        "usage",
        "reset_kata_dir",
        "run_cpp",
        "run_file",
        "fp",
        "fn",
        "tok",
        "dlen",
        "elen",
        "excl",
    }
)
REQUIRED_READABLE_SHELL_IDENTIFIERS = frozenset(
    {
        "target_path",
        "kata_dir",
        "skeleton_dir",
        "source_file",
        "base_name",
        "destination_file",
        "temp_dir",
        "temp_file",
        "compiled_binary",
        "exit_code",
        "search_query",
        "root_dir",
        "search_roots",
    }
)


def extract_shell_identifiers(script_text: str) -> set[str]:
    """Extract assigned shell variable and defined function names."""
    identifiers: set[str] = set()
    patterns = (
        re.compile(r"^\s*(?:local\s+)?([A-Za-z_][A-Za-z0-9_]*)="),
        re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*\(\)\s*\{"),
        re.compile(r"^\s*for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in\b"),
        re.compile(r"\bread\b[^;]*\s+([A-Za-z_][A-Za-z0-9_]*)\s*;"),
    )
    for raw_line in script_text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        for pattern in patterns:
            matched = pattern.search(raw_line)
            if matched:
                identifiers.add(matched.group(1))
    return identifiers


def extract_shell_function_lengths(script_text: str) -> dict[str, int]:
    """Return line counts for every top-level shell function definition."""
    function_lengths: dict[str, int] = {}
    header_pattern = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*\(\)\s*\{")
    active_name: str | None = None
    start_line = 0
    for line_number, raw_line in enumerate(script_text.splitlines(), start=1):
        matched = header_pattern.match(raw_line)
        if matched:
            active_name = matched.group(1)
            start_line = line_number
        elif active_name is not None and raw_line == "}":
            function_lengths[active_name] = line_number - start_line + 1
            active_name = None
    return function_lengths


def render_doctree_canonical_script(templates_dir: Path, script_name: str) -> str:
    """Render a canonical script from doctree scaffold_templates and fragments."""
    fragment_placeholders = (
        ("{{COMMON_KATA_RUNNER}}", "common_kata_runner.sh.frag"),
        ("{{COMMON_SEARCH_RUNNER}}", "common_search_runner.sh.frag"),
    )
    rendered = (templates_dir / f"{script_name}.tmpl").read_text(encoding="utf-8")
    for placeholder, fragment_filename in fragment_placeholders:
        if placeholder in rendered:
            fragment_body = (templates_dir / fragment_filename).read_text(encoding="utf-8").rstrip(
                "\n"
            )
            rendered = rendered.replace(placeholder, fragment_body)
    return rendered


def strip_local_reset_zsh_hotfix(script_text: str) -> str:
    """Strip the bounded zsh ZERR/cleanup hotfix blocks from reset.sh for SSOT comparison."""
    normalized = script_text
    for patched_block, upstream_block in RESET_ZSH_HOTFIX_BLOCKS:
        normalized = normalized.replace(patched_block, upstream_block, 1)
    return normalized


class TestArchitecturalFitnessFunctions(unittest.TestCase):
    """Neal Ford automated architectural fitness gates for shell and test modules."""

    def test_shell_scripts_eliminate_abbreviations_and_use_canonical_names(self) -> None:
        """Verify all scripts avoid abbreviated identifiers and use canonical readable names."""
        observed_identifiers: set[str] = set()
        for script_name in SCRIPT_NAMES:
            script_text = (SCRIPTS_DIR / script_name).read_text(encoding="utf-8")
            script_ids = extract_shell_identifiers(script_text)
            forbidden_hits = sorted(script_ids & FORBIDDEN_SHELL_IDENTIFIERS)
            self.assertEqual(
                forbidden_hits,
                [],
                f"{script_name} still uses forbidden abbreviated names: {forbidden_hits}",
            )
            single_letter_hits = sorted(ident for ident in script_ids if len(ident) == 1)
            self.assertEqual(
                single_letter_hits,
                [],
                f"{script_name} uses single-letter shell identifiers: {single_letter_hits}",
            )
            observed_identifiers.update(script_ids)
        missing_canonical = sorted(REQUIRED_READABLE_SHELL_IDENTIFIERS - observed_identifiers)
        self.assertEqual(
            missing_canonical,
            [],
            f"Missing canonical readable identifiers across scripts: {missing_canonical}",
        )

    def test_shell_scripts_forbid_zsh_breaking_shopt_and_pass_all_shells(self) -> None:
        """Verify no script uses bash-only shopt and every script passes shell -n checks."""
        available_shells = discover_available_shells()
        self.assertGreaterEqual(len(available_shells), MIN_AVAILABLE_SHELLS)
        for script_name in SCRIPT_NAMES:
            script_path = SCRIPTS_DIR / script_name
            script_text = script_path.read_text(encoding="utf-8")
            self.assertNotIn("shopt ", script_text, f"{script_name} uses bash-only shopt")
            for shell_binary in available_shells:
                syntax_check = subprocess.run(
                    [shell_binary, "-n", str(script_path)],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                self.assertEqual(
                    syntax_check.returncode,
                    0,
                    f"{shell_binary} -n failed on {script_name}: {syntax_check.stderr}",
                )

    def test_python_tests_pass_arch_fitness_strict(self) -> None:
        """Verify all test modules satisfy arch-fitness.py --strict (FF-01~FF-07)."""
        arch_fitness_script = (
            Path.home() / "githubs" / "dev-tools" / "engineering-baselines" / "arch-fitness.py"
        )
        if not arch_fitness_script.is_file():
            self.skipTest("arch-fitness.py baseline tool not installed")
        fitness_result = subprocess.run(
            [
                sys.executable,
                "-B",
                str(arch_fitness_script),
                "--repo-root",
                str(REPO_ROOT),
                "--strict",
                "tests",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            fitness_result.returncode,
            0,
            f"arch-fitness.py --strict failed:\n{fitness_result.stdout}\n{fitness_result.stderr}",
        )

    def test_source_header_strict_lint_on_all_scripts_and_tests(self) -> None:
        """Verify every script and test file passes source-header lint --strict."""
        source_header_bin = Path.home() / "githubs" / "bin" / "source-header"
        if not source_header_bin.exists():
            self.skipTest("source-header CLI not installed")
        target_paths = [str(SCRIPTS_DIR / name) for name in SCRIPT_NAMES]
        target_paths.extend(str(path) for path in sorted((REPO_ROOT / "tests").glob("*.py")))
        lint_result = subprocess.run(
            [str(source_header_bin), "lint", "--strict", *target_paths],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            lint_result.returncode,
            0,
            f"source-header lint --strict failed:\n{lint_result.stdout}\n{lint_result.stderr}",
        )

    def test_all_scripts_pass_cli_audit_strict(self) -> None:
        """Verify all six track scripts satisfy cli-audit --strict (CLI-01~CLI-05)."""
        cli_audit_bin = Path.home() / "githubs" / "bin" / "cli-audit"
        if not cli_audit_bin.exists():
            self.skipTest("cli-audit CLI not installed")
        target_paths = [str(SCRIPTS_DIR / name) for name in SCRIPT_NAMES]
        audit_result = subprocess.run(
            [str(cli_audit_bin), "--strict", *target_paths],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            audit_result.returncode,
            0,
            f"cli-audit --strict failed:\n{audit_result.stdout}\n{audit_result.stderr}",
        )

    def test_shell_functions_obey_fitness_line_limit_and_readonly_constants(self) -> None:
        """Verify shell functions obey the 65-line limit and declare readonly version constants."""
        for script_name in SCRIPT_NAMES:
            script_text = (SCRIPTS_DIR / script_name).read_text(encoding="utf-8")
            self.assertNotIn("script_version=", script_text, f"{script_name} uses mutable lowercase version")
            self.assertIn(
                f'readonly SCRIPT_VERSION="{script_name} 2.0.0"',
                script_text,
                f"{script_name} missing readonly SCRIPT_VERSION 2.0.0",
            )
            self.assertIn('readonly SCRIPT_NAME="$0"', script_text)
            function_lengths = extract_shell_function_lengths(script_text)
            oversized = {
                name: length
                for name, length in function_lengths.items()
                if length > MAX_SHELL_FUNCTION_LINES
            }
            self.assertEqual(oversized, {}, f"{script_name} functions exceed 65L limit: {oversized}")
            if script_name == "reset.sh":
                self.assertLessEqual(
                    function_lengths["restore_kata_from_skeleton"], MAX_RESTORE_KATA_LINES
                )

    def test_scripts_converge_with_doctree_ssot_templates(self) -> None:
        """Verify all track scripts converge with doctree SSOT templates without unintended drift."""
        templates_dir = (
            REPO_ROOT.parent / "doctree" / "src" / "doctree" / "runtime_env" / "scaffold_templates"
        )
        if not templates_dir.is_dir():
            self.skipTest("sibling doctree SSOT templates directory not present")
        for script_name in SCRIPT_NAMES:
            expected_text = render_doctree_canonical_script(templates_dir, script_name)
            actual_text = (SCRIPTS_DIR / script_name).read_text(encoding="utf-8")
            if (
                script_name == "reset.sh"
                and actual_text != expected_text
                and "trap 'cleanup_temp_files' ZERR" not in expected_text
            ):
                actual_text = strip_local_reset_zsh_hotfix(actual_text)
            self.assertEqual(
                actual_text,
                expected_text,
                f"scripts/{script_name} drifted from doctree SSOT template",
            )


class TestConcurrencyAndToctou(unittest.TestCase):
    """Concurrency stress and CWE-367 TOCTOU symlink-swap resilience tests."""

    def _run_concurrent_reset_round(
        self,
        kata_dir: Path,
        config: ScriptExecutionConfig,
        worker_count: int,
        round_index: int,
    ) -> list[str]:
        """Run one synchronized barrier wave of parallel reset.sh invocations."""
        barrier = threading.Barrier(worker_count)

        def invoke_reset(worker_index: int) -> CommandOutcome:
            _ = worker_index
            barrier.wait(timeout=10)
            return execute_script(resolve_scripts_dir() / "reset.sh", [str(kata_dir)], config)

        with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
            outcomes = list(executor.map(invoke_reset, range(worker_count)))
        return [
            f"round {round_index}: rc={outcome.returncode} err={outcome.stderr}"
            for outcome in outcomes
            if outcome.returncode != 0
        ]

    def test_eight_concurrent_resets_on_readonly_skeleton_zero_failures(self) -> None:
        """Verify eight concurrent reset.sh workers restore readonly skeletons with zero failures."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / "concurrent_kata"
            skeleton_dir = kata_dir / ".skeleton"
            skeleton_dir.mkdir(parents=True)

            expected_payloads: dict[str, bytes] = {}
            for file_index in range(15):
                filename = f"module_{file_index:02d}.py"
                payload = f"# readonly skeleton {file_index}\nVALUE = {file_index}\n".encode()
                skeleton_file = skeleton_dir / filename
                skeleton_file.write_bytes(payload)
                skeleton_file.chmod(0o444)
                expected_payloads[filename] = payload

            failures: list[str] = []
            for round_index in range(6):
                failures.extend(
                    self._run_concurrent_reset_round(kata_dir, config, 8, round_index)
                )

            self.assertEqual(failures, [], f"Concurrent reset failures: {failures[:5]}")
            leftover_temps = [
                entry.name for entry in kata_dir.iterdir() if entry.name.startswith(".reset.")
            ]
            self.assertEqual(leftover_temps, [], f"Leftover temp files: {leftover_temps}")
            for filename, expected_bytes in expected_payloads.items():
                restored_path = kata_dir / filename
                self.assertEqual(restored_path.read_bytes(), expected_bytes)
                self.assertEqual(stat.S_IMODE(restored_path.stat().st_mode), REGULAR_FILE_MODE)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def test_toctou_symlink_swap_attack_never_clobbers_outside_sentinel(self) -> None:
        """Verify concurrent symlink swapping during reset never clobbers outside sentinel."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            outside_victim = workspace_dir / "outside_victim.txt"
            outside_victim.write_bytes(b"IMMUTABLE_OUTSIDE_SECRET")
            outside_victim.chmod(STRICT_PRIVATE_MODE)

            kata_dir = workspace_dir / "practice" / "toctou_kata"
            skeleton_dir = kata_dir / ".skeleton"
            skeleton_dir.mkdir(parents=True)
            (skeleton_dir / "main.py").write_bytes(b"print('clean')\n")

            stop_event = threading.Event()
            target_file = kata_dir / "main.py"
            attacker_thread = threading.Thread(
                target=self._run_symlink_swap_loop,
                args=(target_file, outside_victim, stop_event),
                daemon=True,
            )
            attacker_thread.start()
            try:
                for _ in range(12):
                    execute_script(resolve_scripts_dir() / "reset.sh", [str(kata_dir)], config)
            finally:
                stop_event.set()
                attacker_thread.join(timeout=5)

            final_reset = execute_script(resolve_scripts_dir() / "reset.sh", [str(kata_dir)], config)
            self.assertEqual(final_reset.returncode, 0, final_reset.stderr)
            self.assertEqual(outside_victim.read_bytes(), b"IMMUTABLE_OUTSIDE_SECRET")
            self.assertEqual(stat.S_IMODE(outside_victim.stat().st_mode), STRICT_PRIVATE_MODE)
            self.assertFalse(target_file.is_symlink())
            self.assertEqual(target_file.read_bytes(), b"print('clean')\n")

    def _run_symlink_swap_loop(
        self, target_file: Path, outside_victim: Path, stop_event: threading.Event
    ) -> None:
        """Continuously replace target_file with a symlink to outside_victim."""
        while not stop_event.is_set():
            try:
                if target_file.exists() or target_file.is_symlink():
                    target_file.unlink()
                os.symlink(str(outside_victim), target_file)
            except OSError:
                pass
            time.sleep(0.001)

    def test_parallel_cpp_run_and_test_share_tmpdir_without_interference_or_leaks(self) -> None:
        """Verify parallel C++ run.sh and test.sh invocations share TMPDIR with zero leaks."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / "parallel_cpp"
            kata_dir.mkdir(parents=True)
            (kata_dir / "main.cpp").write_text(
                '#include <cstdio>\nint main() { std::puts("RUN_OK"); return 0; }\n',
                encoding="utf-8",
            )
            (kata_dir / "test.cpp").write_text(
                '#include <cstdio>\nint main() { std::puts("TEST_OK"); return 0; }\n',
                encoding="utf-8",
            )

            jobs = [("run.sh", "RUN_OK\n")] * 4 + [("test.sh", "TEST_OK\n")] * 4
            barrier = threading.Barrier(len(jobs))

            def run_job(job_pair: tuple[str, str]) -> tuple[CommandOutcome, str]:
                script_name, expected_stdout = job_pair
                barrier.wait(timeout=10)
                outcome = execute_script(resolve_scripts_dir() / script_name, [str(kata_dir)], config)
                return outcome, expected_stdout

            with concurrent.futures.ThreadPoolExecutor(max_workers=len(jobs)) as executor:
                results = list(executor.map(run_job, jobs))

            for outcome, expected_stdout in results:
                self.assertEqual(outcome.returncode, 0, outcome.stderr)
                self.assertEqual(outcome.stdout, expected_stdout)
            self.assertEqual(os.listdir(temp_probe_dir), [])


class TestFaultInjectionAndSignalChaos(unittest.TestCase):
    """Signal interruption, CWE-59 symlink escape, permission fault, and FIFO chaos tests."""

    def _assert_sigterm_zero_leak(
        self,
        script_path: Path,
        source_filename: str,
        expected_prefix: str,
        shell_binary: str,
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            kata_dir = workspace_dir / "practice" / "signal_cpp"
            kata_dir.mkdir(parents=True)
            (kata_dir / source_filename).write_text(SIGNAL_CPP_SOURCE, encoding="utf-8")
            pid_file = workspace_dir / "child.pid"

            config = ScriptExecutionConfig(
                working_dir=workspace_dir,
                temp_probe_dir=temp_probe_dir,
                extra_env={"SIGNAL_PID_FILE": str(pid_file)},
            )
            child_process = subprocess.Popen(
                [shell_binary, str(script_path), str(kata_dir)],
                cwd=str(workspace_dir),
                env=build_isolated_env(config),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            child_pid: int | None = None
            try:
                child_pid = wait_for_child_pid(pid_file)
                before_entries = os.listdir(temp_probe_dir)
                self.assertTrue(
                    any(entry.startswith(expected_prefix) for entry in before_entries),
                    f"Negative control failed ({shell_binary}): TMPDIR unused: {before_entries}",
                )
                child_process.send_signal(signal.SIGTERM)
                child_process.wait(timeout=4)
            finally:
                close_process_handles(child_process)

            assert child_pid is not None
            child_reaped = wait_for_process_exit(child_pid)
            if not child_reaped:
                force_kill_pid(child_pid)
            self.assertTrue(
                child_reaped,
                f"Orphan C++ child survived SIGTERM under {shell_binary}",
            )
            self.assertEqual(
                os.listdir(temp_probe_dir),
                [],
                f"TMPDIR leaked after SIGTERM under {shell_binary}",
            )

    def test_sigterm_cleans_tmpdir_and_kills_child_for_run_sh(self) -> None:
        """Verify run.sh SIGTERM reaps native child processes and cleans TMPDIR in bash and zsh."""
        for shell_binary in discover_available_shells():
            with self.subTest(shell=shell_binary, script="run.sh"):
                self._assert_sigterm_zero_leak(
                    resolve_scripts_dir() / "run.sh", "main.cpp", "kata-run.", shell_binary
                )

    def test_sigterm_cleans_tmpdir_and_kills_child_for_test_sh(self) -> None:
        """Verify test.sh SIGTERM reaps native child processes and cleans TMPDIR in bash and zsh."""
        for shell_binary in discover_available_shells():
            with self.subTest(shell=shell_binary, script="test.sh"):
                self._assert_sigterm_zero_leak(
                    resolve_scripts_dir() / "test.sh", "test.cpp", "kata-test.", shell_binary
                )

    def test_symlink_escape_vectors_and_hardlink_protection_in_reset(self) -> None:
        """Verify CWE-22 sibling-prefix and CWE-59 symlink/hardlink escapes are blocked."""
        with tempfile.TemporaryDirectory() as sandbox_root:
            sandbox_dir = Path(sandbox_root)
            workspace_dir = sandbox_dir / "workspace"
            temp_probe_dir = sandbox_dir / "temp_probe"
            workspace_dir.mkdir()
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            self._assert_target_and_ancestor_escapes_rejected(sandbox_dir, workspace_dir, config)
            self._assert_skeleton_symlinks_rejected(workspace_dir, config)
            self._assert_dest_dir_symlink_and_hardlink_safe(workspace_dir, config)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def _assert_target_and_ancestor_escapes_rejected(
        self, sandbox_dir: Path, workspace_dir: Path, config: ScriptExecutionConfig
    ) -> None:
        external_one = sandbox_dir / "outside_one" / "kata"
        external_two = sandbox_dir / "outside_two" / "kata"
        sibling_prefix = sandbox_dir / "workspace_evil" / "kata"
        internal_target = workspace_dir / "outside_target" / "kata"
        victims = (external_one, external_two, sibling_prefix, internal_target)
        for victim_dir in victims:
            (victim_dir / ".skeleton").mkdir(parents=True)
            (victim_dir / ".skeleton" / "main.py").write_text("OVERWRITTEN\n", encoding="utf-8")
            (victim_dir / "main.py").write_text("ORIGINAL\n", encoding="utf-8")

        (workspace_dir / "practice").mkdir(exist_ok=True)
        internal_container = workspace_dir / "real_container"
        internal_container.mkdir()
        os.symlink(str(internal_container), workspace_dir / "link_container")
        os.symlink(str(internal_target), workspace_dir / "link_kata")
        os.symlink(str(internal_target), workspace_dir / "practice" / "shortcut_link_kata")
        os.symlink("/nonexistent/outside/path", workspace_dir / "broken_link_kata")
        os.symlink(str(sandbox_dir / "outside_one"), workspace_dir / "practice" / "escape_dir")
        os.symlink(str(sandbox_dir / "workspace_evil"), workspace_dir / "practice" / "sibling_link")
        absolute_link_kata = sandbox_dir / "absolute_link_kata"
        os.symlink(str(external_one), absolute_link_kata)
        absolute_outside_link_dir = sandbox_dir / "absolute_outside_link_dir"
        os.symlink(str(sandbox_dir / "outside_one"), absolute_outside_link_dir)

        attack_paths = (
            "link_container",
            "link_kata",
            "link_kata/",
            "shortcut_link_kata",
            "broken_link_kata",
            "practice/escape_dir/kata",
            "practice/escape_dir/kata/.",
            "escape_dir/kata",
            "../outside_two/kata",
            "../workspace_evil/kata",
            "practice/sibling_link/kata",
            "sibling_link/kata",
            str(sibling_prefix),
            str(external_one),
            str(absolute_link_kata),
            str(absolute_outside_link_dir / "kata"),
        )
        for attack_arg in attack_paths:
            outcome = execute_script(resolve_scripts_dir() / "reset.sh", [attack_arg], config)
            self.assertEqual(outcome.returncode, 1, f"expected CWE-22/59 reject for {attack_arg}")
            self.assertTrue(outcome.stderr.strip(), f"missing stderr diagnostic for {attack_arg}")
        for victim_dir in victims:
            self.assertEqual((victim_dir / "main.py").read_text(encoding="utf-8"), "ORIGINAL\n")

    def _assert_skeleton_symlinks_rejected(
        self, workspace_dir: Path, config: ScriptExecutionConfig
    ) -> None:
        secret_file = workspace_dir / "top_secret.env"
        secret_file.write_text("TOP_SECRET_KEY=123\n", encoding="utf-8")
        secret_dir = workspace_dir / "secret_dir"
        secret_dir.mkdir()
        (secret_dir / "leak.py").write_text("SECRET=1\n", encoding="utf-8")

        kata_source_symlink = workspace_dir / "practice" / "source_symlink"
        (kata_source_symlink / ".skeleton").mkdir(parents=True)
        (kata_source_symlink / ".skeleton" / "aaa_safe.py").write_text("SAFE=1\n", encoding="utf-8")
        os.symlink(str(secret_file), kata_source_symlink / ".skeleton" / "zzz_main.py")
        source_symlink_outcome = execute_script(
            resolve_scripts_dir() / "reset.sh", [str(kata_source_symlink)], config
        )
        self.assertNotEqual(source_symlink_outcome.returncode, 0)
        self.assertFalse((kata_source_symlink / "aaa_safe.py").exists())
        self.assertFalse((kata_source_symlink / "zzz_main.py").exists())

        kata_directory_symlink = workspace_dir / "practice" / "directory_symlink"
        kata_directory_symlink.mkdir(parents=True)
        os.symlink(str(secret_dir), kata_directory_symlink / ".skeleton")
        directory_symlink_outcome = execute_script(
            resolve_scripts_dir() / "reset.sh", [str(kata_directory_symlink)], config
        )
        self.assertNotEqual(directory_symlink_outcome.returncode, 0)
        self.assertFalse((kata_directory_symlink / "leak.py").exists())

    def _assert_dest_dir_symlink_and_hardlink_safe(
        self, workspace_dir: Path, config: ScriptExecutionConfig
    ) -> None:
        external_dir = workspace_dir / "external_dir"
        external_dir.mkdir()
        kata_destination_dir_symlink = workspace_dir / "practice" / "destination_dir_link"
        (kata_destination_dir_symlink / ".skeleton").mkdir(parents=True)
        (kata_destination_dir_symlink / ".skeleton" / "main.py").write_text("ok\n", encoding="utf-8")
        os.symlink(str(external_dir), kata_destination_dir_symlink / "main.py")
        destination_symlink_outcome = execute_script(
            resolve_scripts_dir() / "reset.sh", [str(kata_destination_dir_symlink)], config
        )
        self.assertEqual(
            destination_symlink_outcome.returncode, 0, destination_symlink_outcome.stderr
        )
        self.assertEqual(os.listdir(external_dir), [])
        self.assertFalse((kata_destination_dir_symlink / "main.py").is_symlink())
        self.assertEqual(
            (kata_destination_dir_symlink / "main.py").read_text(encoding="utf-8"), "ok\n"
        )

        shared_file = workspace_dir / "shared_hardlink.txt"
        shared_file.write_text("SHARED_ORIGINAL\n", encoding="utf-8")
        kata_hardlink = workspace_dir / "practice" / "hardlink_kata"
        (kata_hardlink / ".skeleton").mkdir(parents=True)
        (kata_hardlink / ".skeleton" / "main.py").write_text("RESET_COPY\n", encoding="utf-8")
        os.link(shared_file, kata_hardlink / "main.py")
        hardlink_outcome = execute_script(
            resolve_scripts_dir() / "reset.sh", [str(kata_hardlink)], config
        )
        self.assertEqual(hardlink_outcome.returncode, 0, hardlink_outcome.stderr)
        self.assertEqual(shared_file.read_text(encoding="utf-8"), "SHARED_ORIGINAL\n")
        self.assertEqual((kata_hardlink / "main.py").read_text(encoding="utf-8"), "RESET_COPY\n")

    def test_permission_faults_fifo_and_missing_compiler_zero_leaks(self) -> None:
        """Verify permission faults, FIFOs, and missing compilers leave zero temp files."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            self._assert_locked_and_fifo_reset_faults(workspace_dir, config)
            self._assert_missing_compiler_and_sigpipe_clean(workspace_dir, temp_probe_dir)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def test_reset_recursive_faults_zero_temp_leaks_across_bash_and_zsh(self) -> None:
        """Verify recursive chmod 000 and locked-kata faults leak zero temp files in bash and zsh."""
        available_shells = discover_available_shells()
        self.assertIn("/bin/zsh", available_shells)
        for shell_binary in available_shells:
            with self.subTest(shell=shell_binary):
                self._assert_recursive_reset_faults_clean_for_shell(shell_binary)

    def _assert_recursive_reset_faults_clean_for_shell(self, shell_binary: str) -> None:
        """Run recursive reset.sh failure scenarios under one shell and verify zero TMPDIR leaks."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, shell_binary=shell_binary)

            blocked_dir = workspace_dir / "practice" / "unreadable_tree" / "blocked"
            blocked_dir.mkdir(parents=True)
            blocked_dir.chmod(0o000)
            try:
                chmod_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", ["practice"], config
                )
                self.assertNotEqual(chmod_outcome.returncode, 0)
                self.assertTrue(chmod_outcome.stderr.strip())
                self.assertEqual(
                    os.listdir(temp_probe_dir),
                    [],
                    f"chmod 000 leaked temp files under {shell_binary}",
                )
            finally:
                blocked_dir.chmod(EXECUTABLE_FILE_MODE)

            locked_kata = workspace_dir / "practice" / "locked_kata"
            (locked_kata / ".skeleton").mkdir(parents=True)
            (locked_kata / ".skeleton" / "main.py").write_text("x = 1\n", encoding="utf-8")
            locked_kata.chmod(0o555)
            try:
                locked_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", ["practice"], config
                )
                self.assertNotEqual(locked_outcome.returncode, 0)
                self.assertTrue(locked_outcome.stderr.strip())
                self.assertEqual(
                    os.listdir(temp_probe_dir),
                    [],
                    f"locked kata recursive reset leaked temp files under {shell_binary}",
                )
            finally:
                locked_kata.chmod(EXECUTABLE_FILE_MODE)

            failing_sort_bin = workspace_dir / "failing_sort_bin"
            create_executable_stub(failing_sort_bin, "sort", "#!/usr/bin/env bash\nexit 1\n")
            sort_fault_config = ScriptExecutionConfig(
                workspace_dir,
                temp_probe_dir,
                shell_binary=shell_binary,
                extra_bin_dir=failing_sort_bin,
            )
            sort_outcome = execute_script(
                resolve_scripts_dir() / "reset.sh", ["practice"], sort_fault_config
            )
            self.assertNotEqual(sort_outcome.returncode, 0)
            self.assertEqual(
                os.listdir(temp_probe_dir),
                [],
                f"sort ERR_EXIT fault leaked temp files under {shell_binary}",
            )

    def _assert_locked_and_fifo_reset_faults(
        self, workspace_dir: Path, config: ScriptExecutionConfig
    ) -> None:
        locked_kata = workspace_dir / "practice" / "locked_kata"
        (locked_kata / ".skeleton").mkdir(parents=True)
        (locked_kata / ".skeleton" / "main.py").write_text("x = 1\n", encoding="utf-8")
        locked_kata.chmod(0o555)
        try:
            outcome_locked = execute_script(
                resolve_scripts_dir() / "reset.sh", [str(locked_kata)], config
            )
            self.assertNotEqual(outcome_locked.returncode, 0)
            self.assertTrue(outcome_locked.stderr.strip())
        finally:
            locked_kata.chmod(0o755)

        unreadable_subdir = workspace_dir / "practice" / "unreadable_tree" / "blocked"
        unreadable_subdir.mkdir(parents=True)
        unreadable_subdir.chmod(0o000)
        try:
            outcome_find = execute_script(
                resolve_scripts_dir() / "reset.sh", ["practice/unreadable_tree"], config
            )
            self.assertNotEqual(outcome_find.returncode, 0)
            self.assertTrue(outcome_find.stderr.strip())
        finally:
            unreadable_subdir.chmod(0o755)

        fifo_kata = workspace_dir / "practice" / "fifo_kata"
        (fifo_kata / ".skeleton").mkdir(parents=True)
        os.mkfifo(fifo_kata / ".skeleton" / "pipe_trap")
        (fifo_kata / ".skeleton" / "main.py").write_text("print('fifo_safe')\n", encoding="utf-8")
        outcome_fifo = execute_script(resolve_scripts_dir() / "reset.sh", [str(fifo_kata)], config)
        self.assertEqual(outcome_fifo.returncode, 0, outcome_fifo.stderr)
        self.assertFalse((fifo_kata / "pipe_trap").exists())

    def _assert_missing_compiler_and_sigpipe_clean(
        self, workspace_dir: Path, temp_probe_dir: Path
    ) -> None:
        cpp_kata = workspace_dir / "practice" / "missing_clang"
        cpp_kata.mkdir(parents=True)
        (cpp_kata / "main.cpp").write_text("int main() { return 0; }\n", encoding="utf-8")
        stub_bin = workspace_dir / "no_clang_bin"
        create_executable_stub(stub_bin, "clang++", "#!/usr/bin/env bash\nexit 127\n")
        no_clang_config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, extra_bin_dir=stub_bin)
        outcome_no_clang = execute_script(
            resolve_scripts_dir() / "run.sh", [str(cpp_kata)], no_clang_config
        )
        self.assertNotEqual(outcome_no_clang.returncode, 0)

        help_config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
        help_process = subprocess.Popen(
            [str(resolve_scripts_dir() / "help.sh")],
            cwd=str(workspace_dir),
            env=build_isolated_env(help_config),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        assert help_process.stdout is not None
        first_line = help_process.stdout.readline()
        help_process.stdout.close()
        help_process.wait(timeout=3)
        if help_process.stderr:
            help_process.stderr.close()
        self.assertTrue(first_line)

    def test_locate_and_snippets_skip_fifos_and_reset_preserves_exec_bits(self) -> None:
        """Verify locate/snippets skip FIFOs without hanging and reset preserves executable bits."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, timeout_sec=2.0)
            for root_name in ("practice", "content_data", "tips"):
                root_dir = workspace_dir / root_name
                root_dir.mkdir(parents=True)
                os.mkfifo(root_dir / "trap.fifo")
                (root_dir / "note.txt").write_text(
                    f"needle @snippet in {root_name}\n", encoding="utf-8"
                )

            locate_outcome = execute_script(resolve_scripts_dir() / "locate.sh", ["needle"], config)
            snippets_outcome = execute_script(
                resolve_scripts_dir() / "snippets.sh", ["@snippet"], config
            )
            self.assertEqual(locate_outcome.returncode, 0, locate_outcome.stderr)
            self.assertIn("practice/note.txt:1:needle @snippet", locate_outcome.stdout)
            self.assertEqual(snippets_outcome.returncode, 0, snippets_outcome.stderr)
            self.assertIn("tips/note.txt:1:needle @snippet", snippets_outcome.stdout)

            exec_kata = workspace_dir / "practice" / "exec_mode_kata"
            (exec_kata / ".skeleton").mkdir(parents=True)
            exec_script = exec_kata / ".skeleton" / "helper.sh"
            exec_script.write_text("#!/bin/sh\necho ok\n", encoding="utf-8")
            exec_script.chmod(0o555)
            plain_file = exec_kata / ".skeleton" / "main.py"
            plain_file.write_text("print('ok')\n", encoding="utf-8")
            plain_file.chmod(0o444)

            first_reset = execute_script(resolve_scripts_dir() / "reset.sh", [str(exec_kata)], config)
            second_reset = execute_script(
                resolve_scripts_dir() / "reset.sh", [str(exec_kata)], config
            )
            self.assertEqual(first_reset.returncode, 0, first_reset.stderr)
            self.assertEqual(second_reset.returncode, 0, second_reset.stderr)
            self.assertEqual(stat.S_IMODE((exec_kata / "helper.sh").stat().st_mode), 0o755)
            self.assertEqual(stat.S_IMODE((exec_kata / "main.py").stat().st_mode), 0o644)


if __name__ == "__main__":
    sys.exit(unittest.main())
