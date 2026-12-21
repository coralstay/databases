# ---
# title: tests/test_stateful_model.py
# description: reset.sh·run.sh 워크스페이스 불변식을 검증하는 상태기반 모델 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] 단발성 호출 테스트만으로는 편집·삭제·읽기전용화·심링크 주입·비추적 파일 추가·복원·실행의 임의 시퀀스 사이에서
#   외부 센티넬 보존·스켈레톤 불변성·임시 파일 0건·__pycache__ 무오염 불변식이 유지되는지 증명할 수 없다.
#   참고 도서: 『유닛 테스팅 단위 테스트』 Ch.4, 『데이터 중심 어플리케이션 설계』 Ch.7(멱등·원자성),
#   『소프트웨어 아키텍처 The Hard Parts』(단일 책임 모듈 분해), 『Code Complete 2』 Ch.7·8.
#   참고 표준: ISO/IEC 25010:2023 Reliability & Maintainability, Hypothesis Stateful Testing Docs.
# [동작] 준비: 인메모리 참조 모델(KataWorkspaceOracleModel)과 격리 워크스페이스 생성 →
#   실행: Hypothesis RuleBasedStateMachine(미설치 시 결정적 시드 stdlib 상태머신 폴백)으로 상태 전이 시퀀스 실행 →
#   단언: 매 단계 후 외부 센티넬 무손상·스켈레톤 불변·사용자 파일 보존·.reset.* 잔류 0건·TMPDIR 누수 0건 검증
# [확인] unittest, pytest+Hypothesis, arch-fitness.py --strict tests, ruff check, source-header lint 통과
# [한계] 실행 시간 제약을 위해 max_examples=12, stateful_step_count=12 범위의 상태 전이 길이를 검증한다.

"""Stateful model-based lifecycle tests for reset.sh and run.sh."""

# ruff: noqa: ERA001

from __future__ import annotations

import os
import random
import stat
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path

try:
    from hypothesis import settings as hypothesis_settings
    from hypothesis import strategies as hypothesis_strategies
    from hypothesis.stateful import (
        RuleBasedStateMachine,
        invariant,
        rule,
        run_state_machine_as_test,
    )

    HAS_HYPOTHESIS = True
except ImportError:
    HAS_HYPOTHESIS = False

try:
    from tests.quality_support import (
        CommandOutcome,
        ScriptExecutionConfig,
        execute_script,
        resolve_scripts_dir,
        snapshot_directory,
    )
except ImportError:
    from quality_support import (
        CommandOutcome,
        ScriptExecutionConfig,
        execute_script,
        resolve_scripts_dir,
        snapshot_directory,
    )


REGULAR_FILE_MODE = 0o644


class KataWorkspaceOracleModel:
    """In-memory reference model for stateful testing of reset.sh and run.sh."""

    def __init__(self, workspace_dir: Path) -> None:
        """Initialize an isolated kata workspace and immutable outside sentinel."""
        self.workspace_dir = workspace_dir
        self.temp_probe_dir = workspace_dir / "temp_probe"
        self.temp_probe_dir.mkdir()
        self.execution_config = ScriptExecutionConfig(workspace_dir, self.temp_probe_dir)
        self.outside_sentinel = workspace_dir / "outside_sentinel.txt"
        self.outside_sentinel.write_bytes(b"MODEL_SENTINEL_BYTES")
        self.kata_dir = workspace_dir / "practice" / "stateful_kata"
        self.skeleton_dir = self.kata_dir / ".skeleton"
        self.skeleton_dir.mkdir(parents=True)
        self.skeleton_bytes: dict[str, bytes] = {
            "main.py": b"print('STATEFUL_OK')\n",
            "helper.py": b"ANSWER = 42\n",
            "test.sql": b"SELECT 42;\n",
        }
        self.untracked_files: dict[str, bytes] = {}
        self.is_synchronized = False
        for filename, payload in self.skeleton_bytes.items():
            skeleton_file = self.skeleton_dir / filename
            skeleton_file.write_bytes(payload)
            skeleton_file.chmod(0o444)

    def edit_working_file(self, filename: str, payload: bytes) -> None:
        """Overwrite a working copy file with arbitrary bytes."""
        target = self.kata_dir / filename
        if target.is_symlink():
            target.unlink()
        elif target.exists():
            target.chmod(REGULAR_FILE_MODE)
        target.write_bytes(payload)
        self.is_synchronized = False

    def delete_working_file(self, filename: str) -> None:
        """Remove a working copy file or symlink if present."""
        target = self.kata_dir / filename
        if target.is_symlink() or target.exists():
            target.unlink()
        self.is_synchronized = False

    def make_working_file_readonly(self, filename: str) -> None:
        """Set a working copy file to read-only permissions (0444)."""
        target = self.kata_dir / filename
        if target.exists() and not target.is_symlink():
            target.chmod(0o444)
            self.is_synchronized = False

    def replace_with_dest_symlink(self, filename: str) -> None:
        """Replace a working file with a symlink targeting the outside sentinel."""
        target = self.kata_dir / filename
        if target.is_symlink() or target.exists():
            target.unlink()
        os.symlink(str(self.outside_sentinel), target)
        self.is_synchronized = False

    def write_untracked_file(self, filename: str, payload: bytes) -> None:
        """Create or update a user-owned non-skeleton file in the kata directory."""
        (self.kata_dir / filename).write_bytes(payload)
        self.untracked_files[filename] = payload

    def apply_reset(self) -> CommandOutcome:
        """Run reset.sh on the kata directory and update synchronization state."""
        outcome = execute_script(
            resolve_scripts_dir() / "reset.sh", [str(self.kata_dir)], self.execution_config
        )
        self.is_synchronized = outcome.returncode == 0
        return outcome

    def apply_run_python(self) -> tuple[CommandOutcome, bool]:
        """Run run.sh on the kata directory and report whether directory bytes stayed unchanged."""
        before_snapshot = snapshot_directory(self.kata_dir)
        outcome = execute_script(
            resolve_scripts_dir() / "run.sh", [str(self.kata_dir)], self.execution_config
        )
        after_snapshot = snapshot_directory(self.kata_dir)
        return outcome, before_snapshot == after_snapshot

    def verify_invariants(self) -> None:
        """Assert sentinel integrity, skeleton immutability, zero leaks, and restored bytes."""
        assert self.outside_sentinel.read_bytes() == b"MODEL_SENTINEL_BYTES"
        assert os.listdir(self.temp_probe_dir) == []
        for filename, expected in self.skeleton_bytes.items():
            assert (self.skeleton_dir / filename).read_bytes() == expected
        for filename, expected in self.untracked_files.items():
            assert (self.kata_dir / filename).read_bytes() == expected
        leftovers = [
            entry.name for entry in self.kata_dir.iterdir() if entry.name.startswith(".reset.")
        ]
        assert leftovers == []
        if self.is_synchronized:
            for filename, expected in self.skeleton_bytes.items():
                restored = self.kata_dir / filename
                assert not restored.is_symlink()
                assert restored.read_bytes() == expected
                assert stat.S_IMODE(restored.stat().st_mode) == REGULAR_FILE_MODE


if HAS_HYPOTHESIS:

    class KataWorkspaceStateMachine(RuleBasedStateMachine):
        """Hypothesis RuleBasedStateMachine driving KataWorkspaceOracleModel."""

        def __init__(self) -> None:
            """Create a fresh temporary workspace and model instance."""
            super().__init__()
            self._temp_dir_handle = tempfile.TemporaryDirectory()
            self.model = KataWorkspaceOracleModel(Path(self._temp_dir_handle.name))

        def teardown(self) -> None:
            """Clean up the temporary workspace after each state-machine run."""
            self._temp_dir_handle.cleanup()

        @rule(
            filename=hypothesis_strategies.sampled_from(["main.py", "helper.py", "test.sql"]),
            payload=hypothesis_strategies.binary(min_size=0, max_size=40),
        )
        def edit_file(self, filename: str, payload: bytes) -> None:
            """Mutate one working file with generated bytes."""
            self.model.edit_working_file(filename, payload)

        @rule(filename=hypothesis_strategies.sampled_from(["main.py", "helper.py", "test.sql"]))
        def delete_file(self, filename: str) -> None:
            """Delete one working file from the kata directory."""
            self.model.delete_working_file(filename)

        @rule(filename=hypothesis_strategies.sampled_from(["main.py", "helper.py", "test.sql"]))
        def chmod_readonly(self, filename: str) -> None:
            """Mark one working file as read-only."""
            self.model.make_working_file_readonly(filename)

        @rule(filename=hypothesis_strategies.sampled_from(["main.py", "helper.py", "test.sql"]))
        def inject_symlink(self, filename: str) -> None:
            """Replace one working file with a symlink pointing outside the kata."""
            self.model.replace_with_dest_symlink(filename)

        @rule(
            filename=hypothesis_strategies.sampled_from(["notes.txt", "scratch.md"]),
            payload=hypothesis_strategies.binary(min_size=0, max_size=32),
        )
        def add_user_file(self, filename: str, payload: bytes) -> None:
            """Write an untracked user file that reset.sh must preserve."""
            self.model.write_untracked_file(filename, payload)

        @rule()
        def run_reset_command(self) -> None:
            """Invoke reset.sh and verify it succeeds."""
            outcome = self.model.apply_reset()
            assert outcome.returncode == 0, outcome.stderr

        @rule()
        def run_python_when_synchronized(self) -> None:
            """Invoke run.sh when synchronized and assert read-only execution."""
            if not self.model.is_synchronized:
                return
            outcome, unchanged = self.model.apply_run_python()
            assert outcome.returncode == 0, outcome.stderr
            assert outcome.stdout == "STATEFUL_OK\n"
            assert unchanged

        @invariant()
        def check_workspace_invariants(self) -> None:
            """Assert all workspace and sentinel invariants after every transition."""
            self.model.verify_invariants()


class TestStatefulWorkspaceModel(unittest.TestCase):
    """Stateful model-based testing (Hypothesis RuleBasedStateMachine + stdlib fallback)."""

    def test_stateful_kata_lifecycle_invariants(self) -> None:
        """Verify workspace invariants across randomized edit/symlink/reset/run sequences."""
        if HAS_HYPOTHESIS:
            run_state_machine_as_test(
                KataWorkspaceStateMachine,
                settings=hypothesis_settings(
                    max_examples=12,
                    stateful_step_count=12,
                    deadline=None,
                    database=None,
                ),
            )
            return

        random_generator = random.Random(20261212)
        skeleton_names = ("main.py", "helper.py", "test.sql")
        user_names = ("notes.txt", "scratch.md")
        for _ in range(12):
            with tempfile.TemporaryDirectory() as temp_workspace:
                model = KataWorkspaceOracleModel(Path(temp_workspace))
                for _ in range(12):
                    action = random_generator.choice(
                        ["edit", "delete", "readonly", "symlink", "untracked", "reset", "run"]
                    )
                    self._execute_fallback_step(
                        model, random_generator, action, skeleton_names, user_names
                    )
                    model.verify_invariants()

    def _execute_fallback_step(
        self,
        model: KataWorkspaceOracleModel,
        random_generator: random.Random,
        action: str,
        skeleton_names: Sequence[str],
        user_names: Sequence[str],
    ) -> None:
        if action == "edit":
            model.edit_working_file(
                random_generator.choice(skeleton_names), random_generator.randbytes(16)
            )
        elif action == "delete":
            model.delete_working_file(random_generator.choice(skeleton_names))
        elif action == "readonly":
            model.make_working_file_readonly(random_generator.choice(skeleton_names))
        elif action == "symlink":
            model.replace_with_dest_symlink(random_generator.choice(skeleton_names))
        elif action == "untracked":
            model.write_untracked_file(
                random_generator.choice(user_names), random_generator.randbytes(12)
            )
        elif action == "reset":
            outcome = model.apply_reset()
            self.assertEqual(outcome.returncode, 0, outcome.stderr)
        elif action == "run" and model.is_synchronized:
            outcome, unchanged = model.apply_run_python()
            self.assertEqual(outcome.returncode, 0, outcome.stderr)
            self.assertTrue(unchanged)


if __name__ == "__main__":
    sys.exit(unittest.main())
