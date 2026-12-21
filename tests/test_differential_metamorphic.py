# ---
# title: tests/test_differential_metamorphic.py
# description: scripts/*.sh 6종의 다중 셸 차분·참조 오라클·변형관계·쌍대조합·환경위생 검증
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] bash 3.2/5.3·zsh 간 동작 편차, SQL 블록 주석·단어경계(SELECTOR) 거짓 통과 및 GREP_OPTIONS 반전,
#   test.sh @argfile(JEP 330) 인자 주입, NO_COLOR ANSI 누출, FREERIDE_TRACK_ROOT 무시,
#   쌍대조합 stdout 미검증을 차분·변형·쌍대조합 테스트로 영구 차단한다.
#   참고 도서: 『소프트웨어 아키텍처 The Hard Parts』, 『유닛 테스팅 단위 테스트』 Ch.1·4,
#   『Code Complete 2』 Ch.7·8, 『Efficient Linux at the Command Line』.
#   참고 표준·논문: ISO/IEC 25010:2023 Maintainability & Functional Suitability,
#   OpenJDK JEP 330 (https://openjdk.org/jeps/330), ISTQB CTFL v4.0.1 §4.3,
#   POSIX.1-2024 grep/sed/awk (https://pubs.opengroup.org/onlinepubs/9799919799/),
#   NO_COLOR (https://no-color.org/), clig.dev (https://clig.dev/),
#   NIST SP 800-142 Pairwise Testing (https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software),
#   T.Y. Chen et al. Metamorphic Testing (ACM CSUR 2018), W.M. McKeeman Differential Testing (1998).
# [동작] 준비: 다중 언어(.py/.c/.cpp/.java/.ts/.js/.sh/.sql) 워크스페이스 및 격리 환경변수 구성 →
#   실행: 3개 셸 차분 비교, Python 참조 오라클 대조, NO_COLOR/GREP_OPTIONS/FREERIDE_TRACK_ROOT 회귀,
#   경로·순열·로캘·NFC/NFD·SQL 주석/단어경계 변형관계, NIST 2-way 쌍대조합(stdout 포함) 실행 →
#   단언: 셸 간 100% 일치, ANSI 누출 0건, 2-way 쌍대 100% 커버리지 및 TMPDIR 누수 0건 검증
# [확인] unittest, pytest, arch-fitness.py --strict tests, ruff check, source-header lint 통과
# [한계] JVM/Node/TS 런타임 미설치 환경 분리를 위해 .java/.ts/.js는 격리 PATH 스텁으로 위임 인자를 검증한다.

"""Cross-shell differential, reference-oracle, metamorphic, and pairwise tests for track scripts."""

# ruff: noqa: ERA001

from __future__ import annotations

import itertools
import os
import sys
import tempfile
import unicodedata
import unittest
from collections.abc import Sequence
from pathlib import Path

try:
    from tests.quality_support import (
        ScriptExecutionConfig,
        create_executable_stub,
        discover_available_shells,
        execute_script,
        python_reference_fixed_search,
        resolve_scripts_dir,
        snapshot_directory,
    )
except ImportError:
    from quality_support import (
        ScriptExecutionConfig,
        create_executable_stub,
        discover_available_shells,
        execute_script,
        python_reference_fixed_search,
        resolve_scripts_dir,
        snapshot_directory,
    )


def _build_all_two_way_pairs(
    factor_levels: Sequence[tuple[str, Sequence[str]]],
) -> set[tuple[int, str, int, str]]:
    """Enumerate all 2-way (factor_i, level_i, factor_j, level_j) pairs."""
    pairs: set[tuple[int, str, int, str]] = set()
    factor_count = len(factor_levels)
    for left_index in range(factor_count):
        for right_index in range(left_index + 1, factor_count):
            for left_level, right_level in itertools.product(
                factor_levels[left_index][1], factor_levels[right_index][1]
            ):
                pairs.add((left_index, left_level, right_index, right_level))
    return pairs


def _extract_combo_pairs(
    combination: tuple[str, ...],
) -> set[tuple[int, str, int, str]]:
    """Return all 2-way (factor_i, level_i, factor_j, level_j) tuples in combination."""
    pairs: set[tuple[int, str, int, str]] = set()
    total = len(combination)
    for left_index in range(total):
        for right_index in range(left_index + 1, total):
            pairs.add(
                (left_index, combination[left_index], right_index, combination[right_index])
            )
    return pairs


def generate_pairwise_matrix(
    factor_levels: Sequence[tuple[str, Sequence[str]]],
) -> list[dict[str, str]]:
    """Build a deterministic 2-way covering array via greedy pair coverage."""
    factor_count = len(factor_levels)
    uncovered_pairs = _build_all_two_way_pairs(factor_levels)
    all_candidates = list(itertools.product(*(levels for _, levels in factor_levels)))
    selected_rows: list[dict[str, str]] = []
    while uncovered_pairs:
        best_candidate = max(
            all_candidates,
            key=lambda combo: len(_extract_combo_pairs(combo) & uncovered_pairs),
        )
        uncovered_pairs -= _extract_combo_pairs(best_candidate)
        selected_rows.append(
            {
                factor_levels[index][0]: best_candidate[index]
                for index in range(factor_count)
            }
        )
    return selected_rows


class TestDifferentialExecution(unittest.TestCase):
    """Cross-shell (bash 3.2 / bash 5.3 / zsh) and reference-oracle differential tests."""

    def _create_language_stubs(self, workspace_dir: Path) -> Path:
        stub_bin = workspace_dir / "stub_bin"
        create_executable_stub(
            stub_bin, "java", '#!/usr/bin/env bash\nprintf "JAVA_ARG:%s\\n" "$1"\n'
        )
        create_executable_stub(
            stub_bin,
            "node",
            '#!/usr/bin/env bash\nif [ "${1:-}" = "--" ]; then shift; fi\nprintf "NODE_ARG:%s|%s\\n" "$1" "${2:-}"\n',
        )
        create_executable_stub(
            stub_bin, "tsx", '#!/usr/bin/env bash\nprintf "TSX_ARG:%s|%s\\n" "$1" "${2:-}"\n'
        )
        return stub_bin

    def _run_cross_shell_bundle(
        self, workspace_dir: Path, shell_binary: str
    ) -> dict[str, object]:
        temp_probe_dir = workspace_dir / "temp_probe"
        temp_probe_dir.mkdir(exist_ok=True)
        stub_bin = self._create_language_stubs(workspace_dir)
        config = ScriptExecutionConfig(
            working_dir=workspace_dir,
            temp_probe_dir=temp_probe_dir,
            shell_binary=shell_binary,
            extra_bin_dir=stub_bin,
        )
        cases = (
            ("help_ok", "help.sh", []),
            ("help_ver", "help.sh", ["--version"]),
            ("help_bad", "help.sh", ["--invalid"]),
            ("locate_tree", "locate.sh", ["--tree"]),
            ("locate_double_dash", "locate.sh", ["--", "--tree"]),
            ("locate_bad_flag", "locate.sh", ["--unknown-flag"]),
            ("locate_newline_err", "locate.sh", ["bad\nquery"]),
            ("snippets_default", "snippets.sh", []),
            ("snippets_double_dash", "snippets.sh", ["--", "--status"]),
            ("snippets_bad_flag", "snippets.sh", ["--unknown-flag"]),
            ("reset_all", "reset.sh", ["practice"]),
            ("run_py", "run.sh", ["practice/py_kata", "hello"]),
            ("run_c", "run.sh", ["practice/c_kata"]),
            ("run_ts", "run.sh", ["practice/ts_kata", "ts1"]),
            ("run_js", "run.sh", ["practice/js_kata", "arg1"]),
            ("run_sh", "run.sh", ["practice/sh_kata", "sh1"]),
            ("run_java_at", "run.sh", ["@argfile_demo.java"]),
            ("test_py", "test.sh", ["practice/py_kata"]),
            ("test_c", "test.sh", ["practice/c_kata"]),
            ("test_ts", "test.sh", ["practice/ts_kata"]),
            ("test_js", "test.sh", ["practice/js_kata"]),
            ("test_sh", "test.sh", ["practice/sh_kata"]),
            ("test_java_at", "test.sh", ["@argfile_demo.java"]),
            ("test_sql_comment", "test.sh", ["practice/sql_comment_only"]),
            ("test_sql_block_comment", "test.sh", ["practice/sql_block_comment_only"]),
            ("test_sql_word_boundary", "test.sh", ["practice/sql_word_boundary"]),
            ("test_sql_with", "test.sh", ["practice/sql_with_cte/test.sql"]),
        )
        results: dict[str, object] = {}
        for label, script_name, args in cases:
            outcome = execute_script(resolve_scripts_dir() / script_name, args, config)
            results[label] = (outcome.returncode, outcome.stdout, bool(outcome.stderr.strip()))
        results["pycache_exists"] = (workspace_dir / "practice" / "py_kata" / "__pycache__").exists()
        results["tmpdir_entries"] = os.listdir(temp_probe_dir)
        results["practice_snapshot"] = snapshot_directory(workspace_dir / "practice")
        return results

    def _populate_python_and_text_fixtures(self, workspace_dir: Path) -> None:
        py_kata = workspace_dir / "practice" / "py_kata"
        (py_kata / ".skeleton").mkdir(parents=True)
        (py_kata / ".skeleton" / "helper.py").write_text("VALUE = 7\n", encoding="utf-8")
        (py_kata / ".skeleton" / "main.py").write_text(
            "import sys, helper\nprint(f'{helper.VALUE}:{sys.argv[1]}:{sys.dont_write_bytecode}')\n",
            encoding="utf-8",
        )
        (py_kata / ".skeleton" / "test.py").write_text(
            "import sys, helper\nassert helper.VALUE == 7\nassert sys.dont_write_bytecode\nprint('PY_TEST_OK')\n",
            encoding="utf-8",
        )
        (workspace_dir / "practice" / "empty_skel" / ".skeleton").mkdir(parents=True)
        (workspace_dir / "practice" / "notes.txt").write_text(
            "--tree literal\n--status literal\n@snippet demo_entry\n",
            encoding="utf-8",
        )
        (workspace_dir / "practice" / "binary.png").write_bytes(
            b"\x89PNG\r\n\x1a\n@snippet --tree\n\x00\x01\x02"
        )
        (workspace_dir / "@argfile_demo.java").write_text("class Demo {}\n", encoding="utf-8")

    def _populate_polyglot_and_sql_fixtures(self, workspace_dir: Path) -> None:
        comment_sql = workspace_dir / "practice" / "sql_comment_only"
        comment_sql.mkdir(parents=True)
        (comment_sql / "test.sql").write_text(
            "-- TODO: unselected creative insertion explanation\n", encoding="utf-8"
        )
        block_sql = workspace_dir / "practice" / "sql_block_comment_only"
        block_sql.mkdir(parents=True)
        (block_sql / "test.sql").write_text(
            "/* SELECT 1; */\n/*\nCREATE TABLE x(id INT);\n*/\n", encoding="utf-8"
        )
        boundary_sql = workspace_dir / "practice" / "sql_word_boundary"
        boundary_sql.mkdir(parents=True)
        (boundary_sql / "test.sql").write_text(
            "SELECTOR = 1;\nUNSELECTED_COLUMN = 2;\nUPDATED_AT = 3;\nDROPPED_FLAG = 4;\n",
            encoding="utf-8",
        )
        with_sql = workspace_dir / "practice" / "sql_with_cte"
        with_sql.mkdir(parents=True)
        (with_sql / "test.sql").write_text(
            "WITH cte AS (VALUES (1)) UPDATE accounts SET active = 1;\n", encoding="utf-8"
        )
        c_kata = workspace_dir / "practice" / "c_kata"
        c_kata.mkdir(parents=True)
        (c_kata / "main.c").write_text(
            '#include <stdio.h>\nint main(void){puts("C_MAIN_OK");return 0;}\n', encoding="utf-8"
        )
        (c_kata / "test.c").write_text(
            '#include <stdio.h>\nint main(void){puts("C_TEST_OK");return 0;}\n', encoding="utf-8"
        )
        ts_kata = workspace_dir / "practice" / "ts_kata"
        ts_kata.mkdir(parents=True)
        (ts_kata / "main.ts").write_text("console.log('TS_MAIN');\n", encoding="utf-8")
        (ts_kata / "test.ts").write_text("console.log('TS_TEST');\n", encoding="utf-8")
        js_kata = workspace_dir / "practice" / "js_kata"
        js_kata.mkdir(parents=True)
        (js_kata / "main.js").write_text("console.log('JS_MAIN');\n", encoding="utf-8")
        (js_kata / "test.js").write_text("console.log('JS_TEST');\n", encoding="utf-8")
        sh_kata = workspace_dir / "practice" / "sh_kata"
        sh_kata.mkdir(parents=True)
        (sh_kata / "main.sh").write_text('#!/usr/bin/env bash\nprintf "SH_MAIN:%s\\n" "$1"\n', encoding="utf-8")
        (sh_kata / "test.sh").write_text('#!/usr/bin/env bash\nprintf "SH_TEST_OK\\n"\n', encoding="utf-8")

    def test_bash_and_zsh_produce_identical_outcomes_and_zero_pycache(self) -> None:
        """Verify bash 3.2, bash 5.3, and zsh produce identical results with zero __pycache__."""
        shells = discover_available_shells()
        self.assertIn("/bin/zsh", shells)
        bundles: dict[str, dict[str, object]] = {}
        for shell_binary in shells:
            with tempfile.TemporaryDirectory() as temp_workspace:
                workspace_dir = Path(temp_workspace)
                self._populate_python_and_text_fixtures(workspace_dir)
                self._populate_polyglot_and_sql_fixtures(workspace_dir)
                bundles[shell_binary] = self._run_cross_shell_bundle(workspace_dir, shell_binary)

        baseline_shell = shells[0]
        baseline_bundle = bundles[baseline_shell]
        self.assertFalse(baseline_bundle["pycache_exists"])
        self.assertEqual(baseline_bundle["tmpdir_entries"], [])
        self.assertEqual(baseline_bundle["help_ver"], (0, "help.sh 2.0.0\n", False))
        self.assertEqual(baseline_bundle["run_c"], (0, "C_MAIN_OK\n", False))
        self.assertEqual(baseline_bundle["test_c"], (0, "C_TEST_OK\n", False))
        self.assertEqual(baseline_bundle["run_ts"], (0, "TSX_ARG:practice/ts_kata/main.ts|ts1\n", False))
        self.assertEqual(baseline_bundle["test_ts"], (0, "TSX_ARG:practice/ts_kata/test.ts|\n", False))
        self.assertEqual(baseline_bundle["run_js"], (0, "NODE_ARG:practice/js_kata/main.js|arg1\n", False))
        self.assertEqual(baseline_bundle["test_js"], (0, "NODE_ARG:practice/js_kata/test.js|\n", False))
        self.assertEqual(baseline_bundle["run_sh"], (0, "SH_MAIN:sh1\n", False))
        self.assertEqual(baseline_bundle["test_sh"], (0, "SH_TEST_OK\n", False))
        self.assertEqual(baseline_bundle["run_java_at"], (0, "JAVA_ARG:./@argfile_demo.java\n", False))
        self.assertEqual(baseline_bundle["test_java_at"], (0, "JAVA_ARG:./@argfile_demo.java\n", False))
        self.assertEqual(baseline_bundle["test_sql_comment"][0], 1)
        self.assertEqual(baseline_bundle["test_sql_block_comment"][0], 1)
        self.assertEqual(baseline_bundle["test_sql_word_boundary"], (1, "", True))
        self.assertEqual(baseline_bundle["test_sql_with"][0], 0)
        for other_shell in shells[1:]:
            self.assertEqual(
                bundles[other_shell],
                baseline_bundle,
                f"Shell divergence between {baseline_shell} and {other_shell}",
            )

    def test_locate_and_snippets_match_python_reference_oracle(self) -> None:
        """Verify locate.sh and snippets.sh output matches the pure-Python fixed-search oracle."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            (workspace_dir / "practice" / "한글 폴더").mkdir(parents=True)
            (workspace_dir / "content_data" / "book").mkdir(parents=True)
            (workspace_dir / "tips").mkdir(parents=True)
            (workspace_dir / "practice" / "한글 폴더" / "a.txt").write_text(
                "line1 [unclosed -flag @snippet\nline2 normal\n", encoding="utf-8"
            )
            (workspace_dir / "content_data" / "book" / "b.md").write_text(
                "heading [unclosed -flag\n", encoding="utf-8"
            )
            (workspace_dir / "tips" / "cheats.md").write_text(
                "@snippet -flag [unclosed\n", encoding="utf-8"
            )
            (workspace_dir / "content_data" / "book" / "img.png").write_bytes(
                b"\x89PNG\n[unclosed -flag @snippet\n\x00\x01"
            )

            for search_query in ("[unclosed", "-flag", "@snippet"):
                query_args = ["--", search_query] if search_query.startswith("-") else [search_query]
                locate_outcome = execute_script(resolve_scripts_dir() / "locate.sh", query_args, config)
                expected_locate = python_reference_fixed_search(
                    workspace_dir, ("practice", "content_data"), search_query
                )
                self.assertEqual(locate_outcome.returncode, 0)
                self.assertEqual(locate_outcome.stdout.splitlines(), expected_locate)

                snippets_outcome = execute_script(resolve_scripts_dir() / "snippets.sh", query_args, config)
                expected_snippets = python_reference_fixed_search(
                    workspace_dir, ("practice", "tips"), search_query
                )
                self.assertEqual(snippets_outcome.returncode, 0)
                self.assertEqual(snippets_outcome.stdout.splitlines(), expected_snippets)

            for script_name in ("locate.sh", "snippets.sh"):
                bare_flag = execute_script(resolve_scripts_dir() / script_name, ["-flag"], config)
                self.assertEqual(bare_flag.returncode, 2)

    def test_no_color_grep_options_and_track_root_contracts(self) -> None:
        """Verify NO_COLOR, GREP_OPTIONS hygiene, and FREERIDE_TRACK_ROOT forwarding contracts."""
        with tempfile.TemporaryDirectory() as sandbox_root:
            sandbox_dir = Path(sandbox_root)
            empty_cwd = sandbox_dir / "empty_cwd"
            track_root = sandbox_dir / "remote_track"
            temp_probe_dir = sandbox_dir / "temp_probe"
            empty_cwd.mkdir()
            temp_probe_dir.mkdir()
            (track_root / "practice" / "sql_case").mkdir(parents=True)
            (track_root / "tips").mkdir(parents=True)
            (track_root / "practice" / "sql_case" / "test.sql").write_text("SELECT 1;\n", encoding="utf-8")
            (track_root / "practice" / "note.txt").write_text(
                "hello @snippet remote_token\nnoise_only_line\n", encoding="utf-8"
            )
            (track_root / "tips" / "cheats.md").write_text(
                "@snippet tip_token\nnoise_tip_line\n", encoding="utf-8"
            )

            poisoned_env = {"NO_COLOR": "1", "GREP_OPTIONS": "-v --color=always"}
            sql_config = ScriptExecutionConfig(track_root, temp_probe_dir, extra_env=poisoned_env)
            sql_outcome = execute_script(resolve_scripts_dir() / "test.sh", ["practice/sql_case"], sql_config)
            self.assertEqual(sql_outcome.returncode, 0, sql_outcome.stderr)
            self.assertNotIn("\x1b[", sql_outcome.stdout)

            track_env = {
                "FREERIDE_TRACK_ROOT": str(track_root),
                "NO_COLOR": "1",
                "GREP_OPTIONS": "-v --color=always",
            }
            offline_config = ScriptExecutionConfig(empty_cwd, temp_probe_dir, extra_env=track_env)
            locate_outcome = execute_script(resolve_scripts_dir() / "locate.sh", ["remote_token"], offline_config)
            self.assertEqual(locate_outcome.returncode, 0, locate_outcome.stderr)
            self.assertIn("remote_token", locate_outcome.stdout)
            self.assertNotIn("noise_only_line", locate_outcome.stdout)
            self.assertNotIn("\x1b[", locate_outcome.stdout)

            snippets_offline = execute_script(resolve_scripts_dir() / "snippets.sh", [], offline_config)
            self.assertEqual(snippets_offline.returncode, 0, snippets_offline.stderr)
            self.assertIn("remote_token", snippets_offline.stdout)
            self.assertIn("tip_token", snippets_offline.stdout)
            self.assertNotIn("noise_only_line", snippets_offline.stdout)
            self.assertNotIn("noise_tip_line", snippets_offline.stdout)
            self.assertNotIn("\x1b[", snippets_offline.stdout)

            mock_bin = sandbox_dir / "mock_bin"
            create_executable_stub(
                mock_bin, "doctree", '#!/usr/bin/env bash\nprintf "ARGV:%s\\n" "$*"\n'
            )
            online_config = ScriptExecutionConfig(
                empty_cwd, temp_probe_dir, extra_bin_dir=mock_bin, extra_env=track_env
            )
            delegated = execute_script(resolve_scripts_dir() / "snippets.sh", ["--list"], online_config)
            self.assertEqual(delegated.returncode, 0, delegated.stderr)
            self.assertEqual(delegated.stdout, f"ARGV:snippet --path={track_root} --list\n")

            explicit_path = execute_script(
                resolve_scripts_dir() / "snippets.sh", ["--path", "/custom/track", "--list"], online_config
            )
            self.assertEqual(explicit_path.returncode, 0, explicit_path.stderr)
            self.assertEqual(explicit_path.stdout, "ARGV:snippet --path /custom/track --list\n")


class TestMetamorphicRelations(unittest.TestCase):
    """Metamorphic invariants: path equivalence, permutation/locale, monotonicity, NFC/NFD."""

    def test_metamorphic_path_equivalence_and_single_file_symmetry(self) -> None:
        """Verify directory, shortcut, trailing-slash, and single-file invocations are equivalent."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / "chapter_01"
            (kata_dir / ".skeleton").mkdir(parents=True)
            (kata_dir / ".skeleton" / "main.py").write_text("print('MAIN_OK')\n", encoding="utf-8")
            (kata_dir / ".skeleton" / "test.py").write_text("print('TEST_OK')\n", encoding="utf-8")
            (kata_dir / "main.py").write_text("print('MAIN_OK')\n", encoding="utf-8")
            (kata_dir / "test.py").write_text("print('TEST_OK')\n", encoding="utf-8")

            path_variants = (
                "practice/chapter_01",
                "chapter_01",
                "practice/chapter_01/",
                "practice/chapter_01///",
            )
            single_run = execute_script(resolve_scripts_dir() / "run.sh", ["practice/chapter_01/main.py"], config)
            single_test = execute_script(resolve_scripts_dir() / "test.sh", ["practice/chapter_01/test.py"], config)
            reset_outputs: list[str] = []
            for variant in path_variants:
                self.assertEqual(execute_script(resolve_scripts_dir() / "run.sh", [variant], config), single_run)
                self.assertEqual(execute_script(resolve_scripts_dir() / "test.sh", [variant], config), single_test)
                reset_outcome = execute_script(resolve_scripts_dir() / "reset.sh", [variant], config)
                self.assertEqual(reset_outcome.returncode, 0)
                reset_outputs.append(reset_outcome.stdout)
            self.assertEqual(len(set(reset_outputs)), 1)

    def test_metamorphic_permutation_locale_invariance_and_monotonicity(self) -> None:
        """Verify creation-order/locale invariance and monotonic expansion of locate results."""
        names = ["zeta_kata", "alpha_kata", "한글_카타", "middle_kata"]
        outputs_by_order: list[tuple[str, str, str]] = []
        for ordered_names in (names, list(reversed(names))):
            with tempfile.TemporaryDirectory() as temp_workspace:
                workspace_dir = Path(temp_workspace)
                temp_probe_dir = workspace_dir / "temp_probe"
                temp_probe_dir.mkdir()
                for entry_name in ordered_names:
                    kata_dir = workspace_dir / "practice" / entry_name
                    (kata_dir / ".skeleton").mkdir(parents=True)
                    (kata_dir / ".skeleton" / "main.py").write_text(
                        f"# @snippet {entry_name}\n", encoding="utf-8"
                    )
                config_c = ScriptExecutionConfig(workspace_dir, temp_probe_dir, locale_name="C")
                config_utf8 = ScriptExecutionConfig(
                    workspace_dir, temp_probe_dir, locale_name="en_US.UTF-8"
                )
                reset_c = execute_script(resolve_scripts_dir() / "reset.sh", ["practice"], config_c)
                tree_utf8 = execute_script(resolve_scripts_dir() / "locate.sh", ["--tree"], config_utf8)
                query_c = execute_script(resolve_scripts_dir() / "locate.sh", ["@snippet"], config_c)
                outputs_by_order.append((reset_c.stdout, tree_utf8.stdout, query_c.stdout))
                self._assert_monotonic_expansion(
                    workspace_dir, config_c, tree_utf8.stdout, query_c.stdout
                )
        self.assertEqual(outputs_by_order[0], outputs_by_order[1])

    def _assert_monotonic_expansion(
        self,
        workspace_dir: Path,
        config: ScriptExecutionConfig,
        tree_before: str,
        query_before: str,
    ) -> None:
        """Adding a new file must monotonically expand tree and search results."""
        extra_dir = workspace_dir / "practice" / "extra_monotonic"
        extra_dir.mkdir()
        (extra_dir / "note.txt").write_text("@snippet added\n", encoding="utf-8")
        tree_after = execute_script(resolve_scripts_dir() / "locate.sh", ["--tree"], config)
        query_after = execute_script(resolve_scripts_dir() / "locate.sh", ["@snippet"], config)
        self.assertTrue(set(tree_before.splitlines()).issubset(set(tree_after.stdout.splitlines())))
        self.assertTrue(set(query_before.splitlines()).issubset(set(query_after.stdout.splitlines())))

    def test_metamorphic_unicode_nfc_nfd_and_sql_comment_invariance(self) -> None:
        """Verify Unicode NFC/NFD path invariance and SQL comment/word-boundary rejection."""
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            nfc_name = unicodedata.normalize("NFC", "가나다_실습")
            nfd_name = unicodedata.normalize("NFD", "가나다_실습")
            kata_dir = workspace_dir / "practice" / nfc_name
            (kata_dir / ".skeleton").mkdir(parents=True)
            (kata_dir / ".skeleton" / "main.py").write_text("print('UNICODE_OK')\n", encoding="utf-8")
            (kata_dir / "main.py").write_text("print('UNICODE_OK')\n", encoding="utf-8")

            run_nfc = execute_script(resolve_scripts_dir() / "run.sh", [f"practice/{nfc_name}"], config)
            run_nfd = execute_script(resolve_scripts_dir() / "run.sh", [f"practice/{nfd_name}"], config)
            self.assertEqual(run_nfc.returncode, 0)
            self.assertEqual((run_nfc.returncode, run_nfc.stdout), (run_nfd.returncode, run_nfd.stdout))

            sql_dir = workspace_dir / "practice" / "sql_meta"
            sql_dir.mkdir(parents=True)
            valid_samples = (
                "SELECT 1;\n",
                "-- comment SELECT INSERT\nSELECT 1; -- trailing\n",
                "/* header -- not line */ SELECT /* inline */ 1;\n",
                "-- line comment with /* unclosed block\nSELECT 1;\n",
            )
            for sample_sql in valid_samples:
                (sql_dir / "test.sql").write_text(sample_sql, encoding="utf-8")
                outcome = execute_script(resolve_scripts_dir() / "test.sh", [str(sql_dir)], config)
                self.assertEqual(outcome.returncode, 0, f"valid SQL rejected: {sample_sql!r}")

            invalid_samples = (
                "/* SELECT 1; */\n",
                "/*\nSELECT 1;\nUPDATE t SET a=1;\n*/\n",
                "SEL/* split */ECT 1;\n",
                "SELECTOR 1;\n",
                "UNSELECTED INSERTION UPDATED_AT DROPPED EXPLAINER;\n",
                "MY_SELECT_VALUE = 1;\n",
            )
            for sample_sql in invalid_samples:
                (sql_dir / "test.sql").write_text(sample_sql, encoding="utf-8")
                outcome = execute_script(resolve_scripts_dir() / "test.sh", [str(sql_dir)], config)
                self.assertEqual(outcome.returncode, 1, f"invalid SQL false-passed: {sample_sql!r}")


class TestCombinatorialPairwise(unittest.TestCase):
    """NIST SP 800-142 2-way combinatorial pairwise matrix coverage tests."""

    def test_pairwise_run_and_test_matrix_achieves_full_two_way_coverage(self) -> None:
        """Verify 2-way pairwise matrix for run.sh and test.sh covers all pairs and stdout."""
        factors: Sequence[tuple[str, Sequence[str]]] = (
            ("script", ("run.sh", "test.sh")),
            ("target_style", ("dir", "single_file", "practice_shortcut", "trailing_slash")),
            ("path_kind", ("ascii", "unicode_space", "leading_dash", "leading_at")),
            ("language", ("py", "sql", "cpp", "c", "sh")),
            ("tmpdir_kind", ("normal", "trailing_slashes", "leading_dash")),
        )
        matrix = generate_pairwise_matrix(factors)
        self.assertLess(len(matrix), 45)
        self._assert_full_two_way_coverage(factors, matrix)
        for row in matrix:
            with self.subTest(pairwise_row=row):
                self._execute_run_test_pairwise_row(row)

    def _assert_full_two_way_coverage(
        self,
        factors: Sequence[tuple[str, Sequence[str]]],
        matrix: Sequence[dict[str, str]],
    ) -> None:
        for left_index in range(len(factors)):
            for right_index in range(left_index + 1, len(factors)):
                left_name, left_levels = factors[left_index]
                right_name, right_levels = factors[right_index]
                expected_pairs = set(itertools.product(left_levels, right_levels))
                observed_pairs = {(row[left_name], row[right_name]) for row in matrix}
                self.assertEqual(observed_pairs, expected_pairs)

    def _execute_run_test_pairwise_row(self, row: dict[str, str]) -> None:
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = self._create_pairwise_tmpdir(workspace_dir, row["tmpdir_kind"])
            dir_name_map = {
                "ascii": "kata_alpha",
                "unicode_space": "한글 실습 카타",
                "leading_dash": "-dash-kata",
                "leading_at": "@at-kata",
            }
            kata_name = dir_name_map[row["path_kind"]]
            kata_dir = workspace_dir / "practice" / kata_name
            kata_dir.mkdir(parents=True)
            prefix = "main" if row["script"] == "run.sh" else "test"
            source_file = self._write_language_fixture(kata_dir, prefix, row["language"])
            arg_value = self._format_target_argument(
                row["target_style"], kata_name, kata_dir, source_file
            )
            script_args = ["--", arg_value] if arg_value.startswith("-") else [arg_value]
            extra_env = (
                {"TMPDIR": f"{temp_probe_dir}///"}
                if row["tmpdir_kind"] == "trailing_slashes"
                else None
            )
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir, extra_env=extra_env)
            outcome = execute_script(resolve_scripts_dir() / row["script"], script_args, config)
            self.assertEqual(outcome.returncode, 0, f"row={row} stderr={outcome.stderr}")
            self._assert_pairwise_stdout(row, outcome.stdout)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def _assert_pairwise_stdout(self, row: dict[str, str], stdout_text: str) -> None:
        """Assert expected stdout output for every pairwise script and language combination."""
        if row["language"] == "sql" and row["script"] == "test.sh":
            self.assertTrue(
                stdout_text.startswith("SQL test verified: ") and stdout_text.endswith(".sql\n"),
                f"unexpected SQL test stdout for row={row}: {stdout_text!r}",
            )
            return
        expected_by_language = {
            "py": "PAIRWISE_PY\n",
            "sql": "SELECT 1;\n",
            "sh": "PAIRWISE_SH\n",
            "c": "C\n",
            "cpp": "CPP\n",
        }
        self.assertEqual(
            stdout_text,
            expected_by_language[row["language"]],
            f"unexpected stdout for row={row}",
        )

    def _create_pairwise_tmpdir(self, workspace_dir: Path, tmpdir_kind: str) -> Path:
        probe_name = "-dash-tmpdir" if tmpdir_kind == "leading_dash" else "temp_probe"
        probe_dir = workspace_dir / probe_name
        probe_dir.mkdir()
        return probe_dir

    def _write_language_fixture(self, kata_dir: Path, prefix: str, language: str) -> Path:
        fixtures = {
            "py": (f"{prefix}.py", "print('PAIRWISE_PY')\n"),
            "sql": (f"{prefix}.sql", "SELECT 1;\n"),
            "sh": (f"{prefix}.sh", "#!/usr/bin/env bash\necho PAIRWISE_SH\n"),
            "c": (f"{prefix}.c", '#include <stdio.h>\nint main(void){puts("C");return 0;}\n'),
            "cpp": (f"{prefix}.cpp", '#include <cstdio>\nint main(){std::puts("CPP");return 0;}\n'),
        }
        filename, content = fixtures[language]
        target_path = kata_dir / filename
        target_path.write_text(content, encoding="utf-8")
        return target_path

    def _format_target_argument(
        self, target_style: str, kata_name: str, kata_dir: Path, source_file: Path
    ) -> str:
        if target_style == "single_file":
            return str(source_file)
        if target_style == "practice_shortcut":
            return kata_name
        if target_style == "trailing_slash":
            return f"{kata_dir}/"
        return str(kata_dir)

    def test_pairwise_locate_and_snippets_matrix(self) -> None:
        """Verify 2-way pairwise matrix for locate.sh and snippets.sh across roots and queries."""
        factors: Sequence[tuple[str, Sequence[str]]] = (
            ("script", ("locate.sh", "snippets.sh")),
            ("roots_state", ("both", "practice_only", "none")),
            ("query_kind", ("default", "unicode", "leading_dash", "regex_meta", "double_dash_flag")),
            ("content_kind", ("text_only", "binary_mixed")),
        )
        matrix = generate_pairwise_matrix(factors)
        self._assert_full_two_way_coverage(factors, matrix)
        for row in matrix:
            with self.subTest(pairwise_row=row):
                self._execute_search_pairwise_row(row)

    def _execute_search_pairwise_row(self, row: dict[str, str]) -> None:
        with tempfile.TemporaryDirectory() as temp_workspace:
            workspace_dir = Path(temp_workspace)
            temp_probe_dir = workspace_dir / "temp_probe"
            temp_probe_dir.mkdir()
            secondary_root = "content_data" if row["script"] == "locate.sh" else "tips"
            roots_to_create = (
                ("practice", secondary_root)
                if row["roots_state"] == "both"
                else (("practice",) if row["roots_state"] == "practice_only" else ())
            )
            for root_name in roots_to_create:
                root_dir = workspace_dir / root_name
                root_dir.mkdir(parents=True)
                (root_dir / "doc.txt").write_text(
                    "@snippet 한글토큰 -dash [meta --tree --status\n", encoding="utf-8"
                )
                if row["content_kind"] == "binary_mixed":
                    binary_blob = (
                        b"\x89PNG\n"
                        + "@snippet 한글토큰 -dash [meta --tree --status\n".encode()
                        + b"\x00\x01"
                    )
                    (root_dir / "blob.png").write_bytes(binary_blob)
            args_map = {
                "default": [],
                "unicode": ["한글토큰"],
                "leading_dash": ["--", "-dash"],
                "regex_meta": ["[meta"],
                "double_dash_flag": [
                    "--",
                    "--tree" if row["script"] == "locate.sh" else "--status",
                ],
            }
            config = ScriptExecutionConfig(workspace_dir, temp_probe_dir)
            outcome = execute_script(resolve_scripts_dir() / row["script"], args_map[row["query_kind"]], config)
            self.assertEqual(outcome.returncode, 0, outcome.stderr)
            self.assertNotIn("Binary file", outcome.stdout)
            if roots_to_create:
                self.assertTrue(outcome.stdout.strip())
            else:
                self.assertEqual(outcome.stdout, "")


if __name__ == "__main__":
    sys.exit(unittest.main())
