# ---
# title: tests/test_script_edge_contracts.py
# description: scripts/*.sh 6종의 권한·TMPDIR·SQL 인용/전체키워드·grep rc=2·옵션 값 누락·초과 인자 경계 계약 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] 기존 행위 테스트가 누락했던 13종 비동치 변이(M_R_SKEL_PERM·M_R_RO_KATA·M_R_PREVAL_SRC·M_R_DS_STORE·
#   M_R_TMPDIR·M_U_TMPDIR·M_T_SQL_QUOTE·M_T_SQL_ALLKW·M_T_SQL_PERM·M_L_GREP_RC2·M_S_GREP_RC2·
#   M_S_MISSING_VAL·M_H_EXTRA_ARG)를 실제 행위 테스트로 영구 봉쇄해 변이 사살률을 100%로 끌어올린다.
#   참고 도서: 『유닛 테스팅 단위 테스트』 Ch.4(회귀 방지·리팩터링 내성), 『Code Complete 2』 Ch.7·8,
#   『읽기 쉬운 코드』 Ch.2-3, 『Efficient Linux at the Command Line』.
#   참고 표준·논문: Papadakis et al. 2019 (DOI:10.1016/bs.adcom.2018.03.015), ISO/IEC/IEEE 29119-4,
#   ISTQB CTFL v4.0.1 §4.3, POSIX.1-2024 §12.2 / grep(1) / test(1)
#   (https://pubs.opengroup.org/onlinepubs/9799919799/), MITRE CWE-22/CWE-59/CWE-367
#   (https://cwe.mitre.org/data/definitions/22.html), OpenJDK JEP 330 (https://openjdk.org/jeps/330),
#   NO_COLOR (https://no-color.org/), PEP 257.
# [동작] 준비: 격리 임시 워크스페이스·권한 경계(000/111/444/555)·TMPDIR 변형·SQL 단일따옴표/11키워드·FIFO 구성 →
#   실행: resolve_scripts_dir() 경유 scripts/*.sh 6종 실제 subprocess 호출 →
#   단언: 정확한 종료 코드(0/1/2), 오류 진단 메시지, 원자적 미변경, 임시파일 누수 0건 검증
# [확인] unittest, pytest, arch-fitness.py --strict tests, ruff check, source-header lint --strict 통과
# [한계] 권한 테스트(chmod 000/111/444/555)는 비루트(non-root) 사용자 권한 환경에서 실행되어야 유효하다.

"""Behavioral edge-contract tests closing all 13 surviving non-equivalent mutants across 6 scripts."""

# ruff: noqa: ERA001

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

try:
    from tests.quality_support import (
        ScriptExecutionConfig,
        build_isolated_env,
        create_executable_stub,
        execute_script,
        resolve_scripts_dir,
    )
except ImportError:
    from quality_support import (
        ScriptExecutionConfig,
        build_isolated_env,
        create_executable_stub,
        execute_script,
        resolve_scripts_dir,
    )


USAGE_EXIT_CODE = 2
GREP_ERROR_EXIT_CODE = 2
DIRECTORY_WRITABLE_MODE = 0o755
FILE_READABLE_MODE = 0o644

ISOLATED_SQL_KEYWORD_SAMPLES: tuple[tuple[str, str], ...] = (
    ("SELECT", "SELECT 1;\n"),
    ("WITH", "WITH cte AS (tbl) alias_name;\n"),
    ("CREATE", "CREATE TABLE tbl (id INT);\n"),
    ("INSERT", "INSERT INTO tbl (id) DEFAULT;\n"),
    ("UPDATE", "UPDATE tbl SET flag = 1;\n"),
    ("DELETE", "DELETE FROM tbl WHERE id = 1;\n"),
    ("ALTER", "ALTER TABLE tbl ADD COLUMN extra INT;\n"),
    ("DROP", "DROP TABLE tbl;\n"),
    ("EXPLAIN", "EXPLAIN QUERY PLAN tbl;\n"),
    ("PRAGMA", "PRAGMA foreign_keys = ON;\n"),
    ("VALUES", "VALUES (1, 2);\n"),
)


def _run_without_tmpdir(
    script_path: Path,
    arguments: list[str],
    workspace_dir: Path,
) -> subprocess.CompletedProcess[str]:
    """Execute script with TMPDIR explicitly removed from the environment."""
    dummy_probe = workspace_dir / "_unused_probe"
    dummy_probe.mkdir(exist_ok=True)
    env_map = build_isolated_env(ScriptExecutionConfig(workspace_dir, dummy_probe))
    env_map.pop("TMPDIR", None)
    return subprocess.run(
        [str(script_path), *arguments],
        cwd=str(workspace_dir),
        env=env_map,
        capture_output=True,
        text=True,
        timeout=20.0,
        check=False,
    )


class TestResetEdgeContracts(unittest.TestCase):
    """Edge-contract behavioral tests for reset.sh permissions, atomicity, .DS_Store, and TMPDIR."""

    def test_reset_rejects_unreadable_or_unsearchable_skeleton_dir(self) -> None:
        """Verify reset.sh rejects .skeleton dirs lacking read (0111), exec (0444), or both (0000)."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / "perm_skel"
            skeleton_dir = kata_dir / ".skeleton"
            skeleton_dir.mkdir(parents=True)
            (skeleton_dir / "main.py").write_text("print('ok')\n", encoding="utf-8")

            for denied_mode in (0o111, 0o444, 0o000):
                skeleton_dir.chmod(denied_mode)
                try:
                    outcome = execute_script(
                        resolve_scripts_dir() / "reset.sh", [str(kata_dir)], config
                    )
                    self.assertEqual(outcome.returncode, 1, f"mode={oct(denied_mode)}")
                    self.assertIn("권한 오류", outcome.stderr, f"mode={oct(denied_mode)}")
                    self.assertNotIn("보안 오류", outcome.stderr, f"mode={oct(denied_mode)}")
                    self.assertNotIn("탐색 오류", outcome.stderr, f"mode={oct(denied_mode)}")
                    self.assertEqual(os.listdir(temp_probe_dir), [])
                finally:
                    skeleton_dir.chmod(DIRECTORY_WRITABLE_MODE)

    def test_reset_rejects_readonly_kata_dir_with_empty_and_populated_skeleton(self) -> None:
        """Verify read-only kata dirs fail with permission error even when .skeleton is empty."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)

            empty_kata = workspace_dir / "practice" / "ro_empty"
            (empty_kata / ".skeleton").mkdir(parents=True)
            empty_kata.chmod(0o555)
            try:
                empty_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", [str(empty_kata)], config
                )
                self.assertEqual(empty_outcome.returncode, 1, empty_outcome.stdout)
                self.assertIn("권한 오류", empty_outcome.stderr)
                self.assertNotIn("초기화 완료", empty_outcome.stdout)
            finally:
                empty_kata.chmod(DIRECTORY_WRITABLE_MODE)

            populated_kata = workspace_dir / "practice" / "ro_populated"
            (populated_kata / ".skeleton").mkdir(parents=True)
            (populated_kata / ".skeleton" / "main.py").write_text("x = 1\n", encoding="utf-8")
            populated_kata.chmod(0o555)
            try:
                pop_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", [str(populated_kata)], config
                )
                self.assertEqual(pop_outcome.returncode, 1)
                self.assertIn("권한 오류", pop_outcome.stderr)
                self.assertNotIn("mktemp", pop_outcome.stderr.lower())
            finally:
                populated_kata.chmod(DIRECTORY_WRITABLE_MODE)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def test_reset_prevalidates_unreadable_source_and_dir_collision_atomically(self) -> None:
        """Verify prevalidation prevents partial overwrite on unreadable source or dir collision."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)

            src_kata = workspace_dir / "practice" / "atomic_unreadable"
            (src_kata / ".skeleton").mkdir(parents=True)
            (src_kata / ".skeleton" / "aaa_first.py").write_text("FRESH\n", encoding="utf-8")
            locked_source = src_kata / ".skeleton" / "zzz_locked.py"
            locked_source.write_text("LOCKED\n", encoding="utf-8")
            (src_kata / "aaa_first.py").write_text("USER_WORK\n", encoding="utf-8")
            locked_source.chmod(0o000)
            try:
                src_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", [str(src_kata)], config
                )
                self.assertEqual(src_outcome.returncode, 1)
                self.assertIn("권한 오류", src_outcome.stderr)
                self.assertEqual((src_kata / "aaa_first.py").read_text(encoding="utf-8"), "USER_WORK\n")
            finally:
                locked_source.chmod(FILE_READABLE_MODE)

            clash_kata = workspace_dir / "practice" / "atomic_collision"
            (clash_kata / ".skeleton").mkdir(parents=True)
            (clash_kata / ".skeleton" / "aaa_first.py").write_text("FRESH\n", encoding="utf-8")
            (clash_kata / ".skeleton" / "zzz_clash.py").write_text("CLASH\n", encoding="utf-8")
            (clash_kata / "aaa_first.py").write_text("USER_WORK\n", encoding="utf-8")
            (clash_kata / "zzz_clash.py").mkdir()
            clash_outcome = execute_script(
                resolve_scripts_dir() / "reset.sh", [str(clash_kata)], config
            )
            self.assertEqual(clash_outcome.returncode, 1)
            self.assertIn("복원 오류", clash_outcome.stderr)
            self.assertEqual((clash_kata / "aaa_first.py").read_text(encoding="utf-8"), "USER_WORK\n")
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def test_reset_skips_ds_store_in_prevalidation_and_restore(self) -> None:
        """Verify reset.sh ignores .DS_Store in both prevalidation and restore loops."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)

            plain_kata = workspace_dir / "practice" / "ds_plain"
            (plain_kata / ".skeleton").mkdir(parents=True)
            (plain_kata / ".skeleton" / ".DS_Store").write_bytes(b"\x00\x00\x00\x01Bud1")
            (plain_kata / ".skeleton" / "main.py").write_text("print('ds_ok')\n", encoding="utf-8")
            plain_outcome = execute_script(
                resolve_scripts_dir() / "reset.sh", [str(plain_kata)], config
            )
            self.assertEqual(plain_outcome.returncode, 0, plain_outcome.stderr)
            self.assertEqual((plain_kata / "main.py").read_text(encoding="utf-8"), "print('ds_ok')\n")
            self.assertFalse((plain_kata / ".DS_Store").exists())

            strict_kata = workspace_dir / "practice" / "ds_unreadable"
            (strict_kata / ".skeleton").mkdir(parents=True)
            locked_ds = strict_kata / ".skeleton" / ".DS_Store"
            locked_ds.write_bytes(b"junk")
            (strict_kata / ".skeleton" / "main.py").write_text("print('skip_preval')\n", encoding="utf-8")
            (strict_kata / ".DS_Store").mkdir()
            locked_ds.chmod(0o000)
            try:
                strict_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", [str(strict_kata)], config
                )
                self.assertEqual(strict_outcome.returncode, 0, strict_outcome.stderr)
                self.assertTrue((strict_kata / ".DS_Store").is_dir())
                self.assertEqual(
                    (strict_kata / "main.py").read_text(encoding="utf-8"),
                    "print('skip_preval')\n",
                )
            finally:
                locked_ds.chmod(FILE_READABLE_MODE)

    def test_reset_validates_missing_readonly_relative_and_unset_tmpdir(self) -> None:
        """Verify reset.sh validates missing/read-only TMPDIR and supports relative/unset TMPDIR."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            kata_dir = workspace_dir / "practice" / "tmpdir_kata"
            (kata_dir / ".skeleton").mkdir(parents=True)
            (kata_dir / ".skeleton" / "main.py").write_text("print('tmp')\n", encoding="utf-8")

            missing_temp_dir = workspace_dir / "does_not_exist_tmpdir"
            missing_outcome = execute_script(
                resolve_scripts_dir() / "reset.sh",
                [str(kata_dir)],
                ScriptExecutionConfig(workspace_dir, missing_temp_dir),
            )
            self.assertEqual(missing_outcome.returncode, 1)
            self.assertIn("임시 디렉터리 오류", missing_outcome.stderr)

            readonly_temp_dir = workspace_dir / "ro_tmpdir"
            readonly_temp_dir.mkdir()
            readonly_temp_dir.chmod(0o555)
            try:
                readonly_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh",
                    [str(kata_dir)],
                    ScriptExecutionConfig(workspace_dir, readonly_temp_dir),
                )
                self.assertNotEqual(readonly_outcome.returncode, 0)
            finally:
                readonly_temp_dir.chmod(DIRECTORY_WRITABLE_MODE)

            relative_temp_dir = workspace_dir / "rel_tmpdir"
            relative_temp_dir.mkdir()
            for relative_value in ("rel_tmpdir", "./rel_tmpdir"):
                relative_config = ScriptExecutionConfig(
                    workspace_dir, relative_temp_dir, extra_env={"TMPDIR": relative_value}
                )
                relative_outcome = execute_script(
                    resolve_scripts_dir() / "reset.sh", [str(kata_dir)], relative_config
                )
                self.assertEqual(relative_outcome.returncode, 0, relative_outcome.stderr)
                self.assertEqual(os.listdir(relative_temp_dir), [])

            unset_outcome = _run_without_tmpdir(
                resolve_scripts_dir() / "reset.sh", [str(kata_dir)], workspace_dir
            )
            self.assertEqual(unset_outcome.returncode, 0, unset_outcome.stderr)

    def test_reset_rejects_extra_args_after_help_version_and_double_dash(self) -> None:
        """Verify reset.sh rejects extra args after -h/-V and malformed -- invocations."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            for invalid_args in (
                ["-h", "extra"],
                ["--help", "extra"],
                ["-V", "extra"],
                ["--version", "extra"],
                ["--"],
                ["--", ""],
                ["--", "a", "b"],
            ):
                outcome = execute_script(resolve_scripts_dir() / "reset.sh", invalid_args, config)
                self.assertEqual(outcome.returncode, USAGE_EXIT_CODE, f"args={invalid_args}")
                self.assertTrue(outcome.stderr.strip(), f"args={invalid_args}")


class TestRunAndTestEdgeContracts(unittest.TestCase):
    """Edge-contract behavioral tests for run.sh and test.sh TMPDIR, bytecode, SQL, and CLI."""

    def _assert_native_tmpdir_contract(self, script_name: str, source_filename: str) -> None:
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            kata_dir = workspace_dir / "practice" / "native_tmp"
            kata_dir.mkdir(parents=True)
            (kata_dir / source_filename).write_text(
                '#include <stdio.h>\n'
                'int main(int argc, char** argv) {\n'
                '  (void)argc;\n'
                '  puts(argv[0][0] == \'/\' ? "TMP_OK" : "TMP_REL");\n'
                '  return 0;\n'
                '}\n',
                encoding="utf-8",
            )
            script_path = resolve_scripts_dir() / script_name

            missing_temp_dir = workspace_dir / "missing_native_tmp"
            missing_outcome = execute_script(
                script_path, [str(kata_dir)], ScriptExecutionConfig(workspace_dir, missing_temp_dir)
            )
            self.assertEqual(missing_outcome.returncode, 1)
            self.assertIn("임시 디렉터리 오류", missing_outcome.stderr)

            readonly_temp_dir = workspace_dir / "ro_native_tmp"
            readonly_temp_dir.mkdir()
            readonly_temp_dir.chmod(0o555)
            try:
                readonly_outcome = execute_script(
                    script_path,
                    [str(kata_dir)],
                    ScriptExecutionConfig(workspace_dir, readonly_temp_dir),
                )
                self.assertNotEqual(readonly_outcome.returncode, 0)
            finally:
                readonly_temp_dir.chmod(DIRECTORY_WRITABLE_MODE)

            relative_temp_dir = workspace_dir / "rel_native_tmp"
            relative_temp_dir.mkdir()
            relative_outcome = execute_script(
                script_path,
                [str(kata_dir)],
                ScriptExecutionConfig(
                    workspace_dir, relative_temp_dir, extra_env={"TMPDIR": "./rel_native_tmp"}
                ),
            )
            self.assertEqual(relative_outcome.returncode, 0, relative_outcome.stderr)
            self.assertEqual(relative_outcome.stdout, "TMP_OK\n")
            self.assertEqual(os.listdir(relative_temp_dir), [])

            unset_outcome = _run_without_tmpdir(script_path, [str(kata_dir)], workspace_dir)
            self.assertEqual(unset_outcome.returncode, 0, unset_outcome.stderr)
            self.assertEqual(unset_outcome.stdout, "TMP_OK\n")

    def test_run_validates_missing_readonly_relative_and_unset_tmpdir(self) -> None:
        """Verify run.sh validates missing/read-only TMPDIR and supports relative/unset TMPDIR."""
        self._assert_native_tmpdir_contract("run.sh", "main.c")

    def test_test_validates_missing_readonly_relative_and_unset_tmpdir(self) -> None:
        """Verify test.sh validates missing/read-only TMPDIR and supports relative/unset TMPDIR."""
        self._assert_native_tmpdir_contract("test.sh", "test.c")

    def test_run_and_test_suppress_bytecode_protect_at_argfile_and_reject_extra_flags(self) -> None:
        """Verify python3 -B, OpenJDK @argfile defense, and extra flag arg rejection for run/test."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            stub_bin = workspace_dir / "stub_bin"
            create_executable_stub(stub_bin, "java", '#!/usr/bin/env bash\nprintf "%s\\n" "$1"\n')
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, extra_bin_dir=stub_bin)

            kata_dir = workspace_dir / "practice" / "py_clean"
            kata_dir.mkdir(parents=True)
            (kata_dir / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
            py_body = "import sys, helper\nprint(sys.dont_write_bytecode, helper.VALUE)\n"
            (kata_dir / "main.py").write_text(py_body, encoding="utf-8")
            (kata_dir / "test.py").write_text(py_body, encoding="utf-8")
            (workspace_dir / "@demo.java").write_text("class Demo {}\n", encoding="utf-8")

            for script_name in ("run.sh", "test.sh"):
                script_path = resolve_scripts_dir() / script_name
                py_outcome = execute_script(script_path, [str(kata_dir)], config)
                self.assertEqual(py_outcome.returncode, 0, py_outcome.stderr)
                self.assertEqual(py_outcome.stdout.strip(), "True 1")
                self.assertFalse((kata_dir / "__pycache__").exists())

                java_outcome = execute_script(script_path, ["@demo.java"], config)
                self.assertEqual(java_outcome.returncode, 0, java_outcome.stderr)
                self.assertEqual(java_outcome.stdout.strip(), "./@demo.java")

                for invalid_args in (
                    ["-h", "extra"],
                    ["--help", "extra"],
                    ["-V", "extra"],
                    ["--version", "extra"],
                    ["--"],
                    ["--", ""],
                ):
                    bad = execute_script(script_path, invalid_args, config)
                    self.assertEqual(bad.returncode, USAGE_EXIT_CODE, f"{script_name} {invalid_args}")

    def test_sql_comment_stripper_preserves_single_quoted_strings_and_escapes(self) -> None:
        """Verify test.sh SQL comment stripper preserves '--' and '/*' inside single quotes."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            sql_file = workspace_dir / "practice" / "sql_quotes" / "test.sql"
            sql_file.parent.mkdir(parents=True)

            valid_quoted_samples = (
                "('literal -- not a comment') SELECT 1;\n",
                "('/* not a block comment');\nSELECT 1;\n",
                "('it''s -- still quoted /* not block');\nSELECT 1;\n",
            )
            for sample_sql in valid_quoted_samples:
                sql_file.write_text(sample_sql, encoding="utf-8")
                outcome = execute_script(resolve_scripts_dir() / "test.sh", [str(sql_file)], config)
                self.assertEqual(outcome.returncode, 0, f"quoted SQL rejected: {sample_sql!r}")

            invalid_after_quote_samples = (
                "'closed string' -- SELECT 1;\n",
                "'closed string' /* SELECT 1; */\n",
                "'''' /* SELECT 1; */\n",
            )
            for sample_sql in invalid_after_quote_samples:
                sql_file.write_text(sample_sql, encoding="utf-8")
                outcome = execute_script(resolve_scripts_dir() / "test.sh", [str(sql_file)], config)
                self.assertEqual(outcome.returncode, 1, f"commented SQL false-passed: {sample_sql!r}")

    def test_sql_verifier_accepts_every_supported_keyword_individually(self) -> None:
        """Verify test.sh accepts each of the 11 SQL keywords in isolation (upper & lower case)."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            sql_file = workspace_dir / "practice" / "sql_allkw" / "test.sql"
            sql_file.parent.mkdir(parents=True)

            for keyword_name, upper_statement in ISOLATED_SQL_KEYWORD_SAMPLES:
                for variant_label, statement_text in (
                    ("upper", upper_statement),
                    ("lower", upper_statement.lower()),
                ):
                    sql_file.write_text(statement_text, encoding="utf-8")
                    outcome = execute_script(
                        resolve_scripts_dir() / "test.sh", [str(sql_file)], config
                    )
                    self.assertEqual(
                        outcome.returncode,
                        0,
                        f"keyword {keyword_name} ({variant_label}) rejected: {outcome.stderr}",
                    )
                    self.assertIn("SQL test verified:", outcome.stdout)

    def test_sql_verifier_rejects_unreadable_sql_file_with_permission_error(self) -> None:
        """Verify test.sh fails closed with explicit permission error on unreadable test.sql."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / "sql_perm"
            kata_dir.mkdir(parents=True)
            sql_file = kata_dir / "test.sql"
            sql_file.write_text("SELECT 1;\n", encoding="utf-8")
            sql_file.chmod(0o000)
            try:
                for target_arg in (str(kata_dir), str(sql_file)):
                    outcome = execute_script(resolve_scripts_dir() / "test.sh", [target_arg], config)
                    self.assertEqual(outcome.returncode, 1, f"target={target_arg}")
                    self.assertEqual(outcome.stdout, "")
                    self.assertIn("권한 오류", outcome.stderr)
                    self.assertNotIn("SQL test failed", outcome.stderr)
            finally:
                sql_file.chmod(FILE_READABLE_MODE)


class TestSearchAndHelpEdgeContracts(unittest.TestCase):
    """Edge-contract behavioral tests for locate.sh, snippets.sh, and help.sh."""

    def _assert_grep_rc2_and_nomatch_contract(
        self, script_name: str, secondary_dir_name: str, query_token: str
    ) -> None:
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            script_path = resolve_scripts_dir() / script_name

            practice_dir = workspace_dir / "practice"
            secondary_dir = workspace_dir / secondary_dir_name
            practice_dir.mkdir()
            secondary_dir.mkdir()
            (practice_dir / "visible.txt").write_text(f"{query_token} match\n", encoding="utf-8")

            no_match = execute_script(script_path, ["definitely_absent_token_999"], config)
            self.assertEqual(no_match.returncode, 0, no_match.stderr)
            self.assertEqual(no_match.stdout, "")
            self.assertEqual(no_match.stderr, "")

            unreadable_file = practice_dir / "secret.txt"
            unreadable_file.write_text(f"{query_token} secret\n", encoding="utf-8")
            unreadable_file.chmod(0o000)
            try:
                file_err = execute_script(script_path, [query_token], config)
                self.assertEqual(file_err.returncode, GREP_ERROR_EXIT_CODE)
                self.assertTrue(file_err.stderr.strip())
            finally:
                unreadable_file.chmod(FILE_READABLE_MODE)

            locked_dir = secondary_dir / "blocked_subdir"
            locked_dir.mkdir()
            locked_dir.chmod(0o000)
            try:
                dir_err = execute_script(script_path, [query_token], config)
                self.assertEqual(dir_err.returncode, GREP_ERROR_EXIT_CODE)
                self.assertIn(query_token, dir_err.stdout)
                self.assertTrue(dir_err.stderr.strip())
            finally:
                locked_dir.chmod(DIRECTORY_WRITABLE_MODE)

    def test_locate_propagates_grep_error_rc2_and_returns_zero_on_no_match(self) -> None:
        """Verify locate.sh propagates grep rc>=2, returns 0 on no match, and rejects bad CLI args."""
        self._assert_grep_rc2_and_nomatch_contract("locate.sh", "content_data", "locate_needle")
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            script_path = resolve_scripts_dir() / "locate.sh"

            for invalid_args in (
                ["-h", "extra"],
                ["--help", "extra"],
                ["-V", "extra"],
                ["--version", "extra"],
                ["--tree", "extra"],
                ["--", "a", "b"],
                ["", "extra"],
                ["bad\nquery"],
            ):
                bad = execute_script(script_path, invalid_args, config)
                self.assertEqual(bad.returncode, USAGE_EXIT_CODE, f"args={invalid_args}")
                self.assertTrue(bad.stderr.strip())

            dash_root = workspace_dir / "-dash-track"
            (dash_root / "practice").mkdir(parents=True)
            (dash_root / "practice" / "hit.txt").write_text("dash_root_hit\n", encoding="utf-8")
            dash_config = ScriptExecutionConfig(
                workspace_dir,
                temp_probe_dir,
                extra_env={"FREERIDE_TRACK_ROOT": "-dash-track///"},
            )
            dash_outcome = execute_script(script_path, ["dash_root_hit"], dash_config)
            self.assertEqual(dash_outcome.returncode, 0, dash_outcome.stderr)
            self.assertIn("dash_root_hit", dash_outcome.stdout)

    def test_snippets_propagates_grep_error_rc2_and_returns_zero_on_no_match(self) -> None:
        """Verify snippets.sh propagates grep rc>=2, returns 0 on no match, and rejects newlines."""
        self._assert_grep_rc2_and_nomatch_contract("snippets.sh", "tips", "@snippet")
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            newline_outcome = execute_script(
                resolve_scripts_dir() / "snippets.sh", ["bad\nquery"], config
            )
            self.assertEqual(newline_outcome.returncode, USAGE_EXIT_CODE)
            self.assertTrue(newline_outcome.stderr.strip())

    def test_snippets_rejects_missing_option_values_and_extra_flag_args(self) -> None:
        """Verify snippets.sh rejects missing values for all 5 value options offline and online."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            mock_bin = workspace_dir / "mock_bin"
            create_executable_stub(
                mock_bin, "doctree", '#!/usr/bin/env bash\nprintf "DELEGATED:%s\\n" "$*"\n'
            )
            offline_config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            online_config = ScriptExecutionConfig(
                workspace_dir, temp_probe_dir, extra_bin_dir=mock_bin
            )
            script_path = resolve_scripts_dir() / "snippets.sh"

            missing_value_cases = (
                ["--verify"],
                ["--reviewer"],
                ["--path"],
                ["--export-path"],
                ["--export-blog-dir"],
                ["--list", "--verify"],
            )
            for config_label, active_config in (
                ("offline", offline_config),
                ("online", online_config),
            ):
                for missing_args in missing_value_cases:
                    outcome = execute_script(script_path, missing_args, active_config)
                    self.assertEqual(
                        outcome.returncode,
                        USAGE_EXIT_CODE,
                        f"{config_label} args={missing_args} stderr={outcome.stderr}",
                    )
                    self.assertIn("값이 필요", outcome.stderr)
                    self.assertEqual(outcome.stdout, "")

            dash_value_outcome = execute_script(
                script_path, ["--reviewer", "-alice"], online_config
            )
            self.assertEqual(dash_value_outcome.returncode, 0, dash_value_outcome.stderr)
            self.assertEqual(dash_value_outcome.stdout, "DELEGATED:snippet --reviewer -alice\n")

            for extra_args in (
                ["-h", "extra"],
                ["--help", "extra"],
                ["-V", "extra"],
                ["--version", "extra"],
            ):
                extra_outcome = execute_script(script_path, extra_args, offline_config)
                self.assertEqual(extra_outcome.returncode, USAGE_EXIT_CODE, f"args={extra_args}")

    def test_help_rejects_extra_arguments_and_emits_no_ansi_sequences(self) -> None:
        """Verify help.sh rejects extra arguments after -h/--help/-V/--version and stays ANSI-free."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(
                workspace_dir, temp_probe_dir, extra_env={"NO_COLOR": "1"}
            )
            script_path = resolve_scripts_dir() / "help.sh"

            for extra_args in (
                ["-h", "extra"],
                ["--help", "extra"],
                ["-V", "extra"],
                ["--version", "extra"],
                ["first", "second"],
            ):
                rejected = execute_script(script_path, extra_args, config)
                self.assertEqual(rejected.returncode, USAGE_EXIT_CODE, f"args={extra_args}")
                self.assertEqual(rejected.stdout, "", f"args={extra_args}")
                self.assertTrue(rejected.stderr.strip(), f"args={extra_args}")

            for valid_args in ([], ["-h"], ["--help"], ["-V"], ["--version"]):
                valid = execute_script(script_path, valid_args, config)
                self.assertEqual(valid.returncode, 0, valid.stderr)
                self.assertNotIn("\x1b[", valid.stdout)

    def test_locate_skips_fifo_without_hanging(self) -> None:
        """Verify locate.sh skips named pipes (-D skip) without blocking."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            practice_dir = workspace_dir / "practice"
            practice_dir.mkdir()
            os.mkfifo(practice_dir / "trap.fifo")
            (practice_dir / "ok.txt").write_text("fifo_needle\n", encoding="utf-8")
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, timeout_sec=1.5)
            outcome = execute_script(resolve_scripts_dir() / "locate.sh", ["fifo_needle"], config)
            self.assertEqual(outcome.returncode, 0, outcome.stderr)
            self.assertIn("fifo_needle", outcome.stdout)

    def test_snippets_skips_fifo_without_hanging(self) -> None:
        """Verify snippets.sh skips named pipes (-D skip) without blocking."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            practice_dir = workspace_dir / "practice"
            practice_dir.mkdir()
            os.mkfifo(practice_dir / "trap.fifo")
            (practice_dir / "ok.txt").write_text("@snippet fifo_safe\n", encoding="utf-8")
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, timeout_sec=1.5)
            outcome = execute_script(resolve_scripts_dir() / "snippets.sh", ["@snippet"], config)
            self.assertEqual(outcome.returncode, 0, outcome.stderr)
            self.assertIn("fifo_safe", outcome.stdout)


if __name__ == "__main__":
    sys.exit(unittest.main())
