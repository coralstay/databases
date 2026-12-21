# ---
# title: tests/test_mutation_score.py
# description: scripts/*.sh 6종 비동치 변이 48종을 실제 행위 테스트 스위트로 사살 검증하는 변이 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-12'
# updated_date: '2026-12-12'
# ---
# [왜] 사설 전용 프로브(_kill_*)만으로 변이 사살률을 측정하는 순환 변이 테스트는 실제 행위 테스트 스위트의
#   사각지대(생존 변이 13종, 실제 사살률 40.91%)를 은폐한다. 이를 해소하기 위해 격리 복사본에 변이를 주입하고
#   실제 행위 테스트 스위트(test_script_edge_contracts·test_scripts_idempotency·test_advanced_quality·
#   test_differential_metamorphic)를 직접 실행해 정적 린트·SSOT 테스트 배제 상태에서 100% 사살률을 검증한다.
#   참고 도서: 『유닛 테스팅 단위 테스트』 Ch.1·Ch.4, 『소프트웨어 아키텍처 The Hard Parts』,
#   『Code Complete 2』 Ch.8·11, 『읽기 쉬운 코드』 Ch.2.
#   참고 표준·논문: Papadakis et al. 2019 (DOI:10.1016/bs.adcom.2018.03.015),
#   Jia & Harman Mutation Testing (IEEE TSE 2011), ISO/IEC/IEEE 29119-4, ISTQB CTFL v4.0.1 §4.3,
#   MITRE CWE-22/CWE-59/CWE-367 (https://cwe.mitre.org/data/definitions/22.html),
#   OpenJDK JEP 330 (https://openjdk.org/jeps/330), POSIX.1-2024 grep/trap, NO_COLOR, PEP 257.
# [동작] 준비: 6종 스크립트 원본을 격리 디렉터리에 복제하고 실제 행위 테스트 기준선 통과 확인 →
#   실행: 48종 비동치 변이를 개별 주입한 뒤 FREERIDE_MUTATION_SCRIPTS_DIR로 실제 행위 unittest 스위트(failfast) 실행 →
#   단언: 모든 변이가 test_mutation_score 외부 실제 행위 테스트에 의해 사살(사살률 100%, 생존 0건)됨을 검증
# [확인] unittest, pytest, arch-fitness.py --strict tests, ruff check, source-header lint --strict 통과
# [한계] 정적 문법·SSOT 드리프트 테스트는 행위 사살에서 의도적으로 제외하며,
#   실행 시간 단축을 위해 failfast로 첫 사살 시 중단한다.

"""Real-suite mutation testing verifying 100% kill rate across all six track scripts."""

# ruff: noqa: ERA001

from __future__ import annotations

import concurrent.futures
import shutil
import sys
import tempfile
import unittest
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

try:
    from tests.quality_support import (
        SCRIPT_NAMES,
        SCRIPTS_DIR,
        reset_scripts_dir_override,
        set_scripts_dir_override,
    )
except ImportError:
    from quality_support import (
        SCRIPT_NAMES,
        SCRIPTS_DIR,
        reset_scripts_dir_override,
        set_scripts_dir_override,
    )


MIN_REQUIRED_MUTATION_SCORE = 85.0
MUTATION_WORKER_COUNT = 8


@dataclass(frozen=True)
class ShellMutantSpec:
    """Declarative specification for one non-equivalent shell-script mutant."""

    mutant_id: str
    script_name: str
    original_fragment: str
    mutated_fragment: str
    description: str
    occurrence: int = 1


SHELL_MUTANT_SPECS: tuple[ShellMutantSpec, ...] = (
    ShellMutantSpec(
        "MT-01",
        "reset.sh",
        'if [ -L "$skeleton_dir" ]; then',
        "if false; then",
        "Disable .skeleton directory symlink escape guard",
    ),
    ShellMutantSpec(
        "MT-02",
        "reset.sh",
        'if [ -L "$source_file" ]; then',
        "if false; then",
        "Disable .skeleton source file symlink escape guard",
    ),
    ShellMutantSpec(
        "MT-03",
        "reset.sh",
        (
            'perl -e \'rename(shift(@ARGV), shift(@ARGV)) or die "rename failed\\n"\''
            ' -- "$source_temp_file" "$destination_file"'
        ),
        'cat -- "$source_temp_file" > "$destination_file" && rm -f -- "$source_temp_file"',
        "Replace atomic rename with in-place write (clobbers symlinks/hardlinks)",
    ),
    ShellMutantSpec(
        "MT-04",
        "reset.sh",
        'chmod -- "$preserved_mode" "$target_temp_file"',
        'chmod -- 444 "$target_temp_file"',
        "Corrupt restored working copy permission mode",
    ),
    ShellMutantSpec(
        "MT-05",
        "reset.sh",
        'atomic_replace_file "$temp_file" "$destination_file"',
        'mv -f -- "$temp_file" "$destination_file"',
        "Disable atomic non-following replacement for destination symlink-to-directory",
    ),
    ShellMutantSpec(
        "MT-15",
        "reset.sh",
        'if [ -L "$current_probe" ]; then',
        "if false; then",
        "Disable top-level target symlink guard in reset.sh (CWE-59)",
    ),
    ShellMutantSpec(
        "MT-16",
        "reset.sh",
        "((source_bits & 8#755) | 8#600)",
        "((source_bits & 8#644) | 8#600)",
        "Disable executable permission bit preservation (0755) in reset.sh",
    ),
    ShellMutantSpec(
        "MT-19",
        "reset.sh",
        "*) return 1 ;;",
        "*) return 0 ;;",
        "Disable physical pwd -P workspace confinement in reset.sh (CWE-59)",
    ),
    ShellMutantSpec(
        "MT-26",
        "reset.sh",
        '"$root_canonical"|"$root_canonical"/*) return 0 ;;',
        '"$root_canonical"*) return 0 ;;',
        "Allow CWE-22 sibling-prefix directory bypass in reset.sh",
    ),
    ShellMutantSpec(
        "MT-29",
        "reset.sh",
        'rm -f -- "$find_raw_file" "$recursive_list_file"',
        ": # mutated recursive temp cleanup removed",
        "Remove recursive find temp-file cleanup in reset.sh (recursive failure leak)",
    ),
    ShellMutantSpec(
        "M_R_SKEL_PERM",
        "reset.sh",
        'if [ ! -r "$skeleton_dir" ] || [ ! -x "$skeleton_dir" ]; then',
        "if false; then",
        "Disable unreadable/unsearchable .skeleton permission pre-check",
    ),
    ShellMutantSpec(
        "M_R_SKEL_PERM_X",
        "reset.sh",
        'if [ ! -r "$skeleton_dir" ] || [ ! -x "$skeleton_dir" ]; then',
        'if [ ! -r "$skeleton_dir" ]; then',
        "Drop executable bit check on .skeleton directory permission guard",
    ),
    ShellMutantSpec(
        "M_R_RO_KATA",
        "reset.sh",
        'if [ ! -w "$kata_dir" ]; then',
        "if false; then",
        "Disable read-only kata directory writeability guard",
    ),
    ShellMutantSpec(
        "M_R_PREVAL_SRC",
        "reset.sh",
        'if [ ! -r "$source_file" ]; then',
        "if false; then",
        "Disable unreadable .skeleton source file prevalidation guard",
    ),
    ShellMutantSpec(
        "M_R_DS_STORE_PREVAL",
        "reset.sh",
        '[ "$base_name" = ".DS_Store" ] && continue',
        ": # mutated DS_Store prevalidate skip",
        "Disable .DS_Store skip during prevalidation loop",
        occurrence=1,
    ),
    ShellMutantSpec(
        "M_R_DS_STORE",
        "reset.sh",
        '[ "$base_name" = ".DS_Store" ] && continue',
        ": # mutated DS_Store restore skip",
        "Disable .DS_Store skip during restore loop",
        occurrence=2,
    ),
    ShellMutantSpec(
        "M_R_TMPDIR",
        "reset.sh",
        'if [ ! -d "$candidate_root" ]; then',
        "if false; then",
        "Disable missing TMPDIR directory validation in reset.sh",
    ),
    ShellMutantSpec(
        "MT-06",
        "run.sh",
        "trap 'handle_signal TERM' TERM",
        ": # mutated TERM trap removed",
        "Remove SIGTERM cleanup trap in run.sh (zsh leak)",
    ),
    ShellMutantSpec(
        "MT-07",
        "run.sh",
        'exec python3 -B -- "$source_file" "$@"',
        'exec python3 -- "$source_file" "$@"',
        "Remove -B bytecode suppression in run.sh",
    ),
    ShellMutantSpec(
        "MT-08",
        "run.sh",
        "-*|@*)",
        "-*)",
        "Remove OpenJDK @argfile defense in run.sh",
    ),
    ShellMutantSpec(
        "M_U_TMPDIR",
        "run.sh",
        'if [ ! -d "$candidate_root" ]; then',
        "if false; then",
        "Disable missing TMPDIR directory validation in run.sh",
    ),
    ShellMutantSpec(
        "MT-09",
        "test.sh",
        "trap 'handle_signal TERM' TERM",
        ": # mutated TERM trap removed",
        "Remove SIGTERM cleanup trap in test.sh (zsh leak)",
    ),
    ShellMutantSpec(
        "MT-10",
        "test.sh",
        'exec python3 -B -- "$source_file"',
        'exec python3 -- "$source_file"',
        "Remove -B bytecode suppression in test.sh",
    ),
    ShellMutantSpec(
        "MT-11",
        "test.sh",
        'if strip_sql_comments "$source_file"',
        'if cat -- "$source_file"',
        "Disable SQL line/block comment stripping in test.sh",
    ),
    ShellMutantSpec(
        "MT-20",
        "test.sh",
        'if (pair == "/*") { block_depth = 1;',
        "if (0) { block_depth = 1;",
        "Disable SQL /* ... */ block comment stripping in test.sh",
    ),
    ShellMutantSpec(
        "MT-21",
        "test.sh",
        "unset GREP_OPTIONS",
        ": # mutated GREP_OPTIONS",
        "Remove GREP_OPTIONS sanitization in test.sh",
    ),
    ShellMutantSpec(
        "MT-27",
        "test.sh",
        "-*|@*)",
        "-*)",
        "Remove OpenJDK @argfile defense in test.sh",
    ),
    ShellMutantSpec(
        "MT-28",
        "test.sh",
        "(^|[^[:alnum:]_])(SELECT|WITH|CREATE|INSERT|UPDATE|DELETE|ALTER|DROP|EXPLAIN|PRAGMA|VALUES)([^[:alnum:]_]|$)",
        "(SELECT|WITH|CREATE|INSERT|UPDATE|DELETE|ALTER|DROP|EXPLAIN|PRAGMA|VALUES)",
        "Remove SQL keyword word-boundary anchors in test.sh",
    ),
    ShellMutantSpec(
        "M_T_SQL_QUOTE",
        "test.sh",
        "in_single_quote = 1",
        "in_single_quote = 0",
        "Disable single-quoted SQL string protection in comment stripper",
    ),
    ShellMutantSpec(
        "M_T_SQL_QUOTE_CLOSE",
        "test.sh",
        "in_single_quote = 0",
        "in_single_quote = 1",
        "Disable closing single-quoted SQL string transition in comment stripper",
        occurrence=2,
    ),
    ShellMutantSpec(
        "M_T_SQL_ALLKW",
        "test.sh",
        "|DELETE|ALTER|DROP|EXPLAIN|PRAGMA|VALUES",
        "|EXPLAIN",
        "Drop DELETE/ALTER/DROP/PRAGMA/VALUES keywords from SQL verifier",
    ),
    ShellMutantSpec(
        "M_T_SQL_PERM",
        "test.sh",
        'if [ ! -r "$source_file" ]; then',
        "if false; then",
        "Disable unreadable SQL file permission check in test.sh",
    ),
    ShellMutantSpec(
        "M_T_TMPDIR",
        "test.sh",
        'if [ ! -d "$candidate_root" ]; then',
        "if false; then",
        "Disable missing TMPDIR directory validation in test.sh",
    ),
    ShellMutantSpec(
        "MT-12",
        "locate.sh",
        "grep -rnFI -D skip --color=never --",
        "grep -rnF -D skip --color=never --",
        "Remove binary exclusion (-I) in locate.sh",
    ),
    ShellMutantSpec(
        "MT-13",
        "locate.sh",
        '*"$newline_char"*)',
        "NEVER_MATCH_MUTANT)",
        "Disable newline query rejection in locate.sh",
    ),
    ShellMutantSpec(
        "MT-17",
        "locate.sh",
        "grep -rnFI -D skip --color=never --",
        "grep -rnFI --color=never --",
        "Remove -D skip FIFO DoS protection in locate.sh",
    ),
    ShellMutantSpec(
        "MT-22",
        "locate.sh",
        "unset GREP_OPTIONS",
        ": # mutated GREP_OPTIONS",
        "Remove GREP_OPTIONS sanitization in locate.sh",
    ),
    ShellMutantSpec(
        "M_L_GREP_RC2",
        "locate.sh",
        'if [ "$grep_exit_code" -gt 1 ]; then',
        "if false; then",
        "Swallow grep exit code >= 2 errors in locate.sh",
    ),
    ShellMutantSpec(
        "MT-14",
        "snippets.sh",
        "grep -rnFI -D skip --color=never --",
        "grep -rnI -D skip --color=never --",
        "Remove fixed-string (-F) in snippets.sh",
    ),
    ShellMutantSpec(
        "MT-18",
        "snippets.sh",
        "grep -rnFI -D skip --color=never --",
        "grep -rnFI --color=never --",
        "Remove -D skip FIFO DoS protection in snippets.sh",
    ),
    ShellMutantSpec(
        "MT-23",
        "snippets.sh",
        "unset GREP_OPTIONS",
        ": # mutated GREP_OPTIONS",
        "Remove GREP_OPTIONS sanitization in snippets.sh",
    ),
    ShellMutantSpec(
        "MT-24",
        "snippets.sh",
        'exec doctree snippet --path="$normalized_track_root" "$@"',
        'exec doctree snippet "$@"',
        "Disable FREERIDE_TRACK_ROOT --path forwarding in snippets.sh",
    ),
    ShellMutantSpec(
        "MT-25",
        "snippets.sh",
        'validate_snippet_argv "$@"',
        ": # mutated multi-arg flag validation",
        "Disable multi-argument unknown flag validation in snippets.sh",
    ),
    ShellMutantSpec(
        "M_S_GREP_RC2",
        "snippets.sh",
        'if [ "$grep_exit_code" -gt 1 ]; then',
        "if false; then",
        "Swallow grep exit code >= 2 errors in snippets.sh",
    ),
    ShellMutantSpec(
        "M_S_MISSING_VAL",
        "snippets.sh",
        "expect_value=1",
        "expect_value=0",
        "Disable missing option value detection in snippets.sh",
    ),
    ShellMutantSpec(
        "M_S_NEWLINE",
        "snippets.sh",
        '*"$newline_char"*)',
        "NEVER_MATCH_MUTANT)",
        "Disable newline query rejection in snippets.sh",
    ),
    ShellMutantSpec(
        "M_H_EXTRA_ARG",
        "help.sh",
        'if [ "$#" -eq 1 ]; then',
        'if [ "$#" -ge 1 ]; then',
        "Accept trailing extra arguments after -h/--help/-V/--version in help.sh",
    ),
    ShellMutantSpec(
        "M_H_BAD_ARG_RC",
        "help.sh",
        "return 2",
        "return 0",
        "Return exit code 0 on unsupported help.sh argument",
    ),
)


REAL_BEHAVIORAL_TESTS_BY_SCRIPT: dict[str, tuple[str, ...]] = {
    "reset.sh": (
        "test_scripts_idempotency.TestScriptsRegressionAndIdempotency.test_reset_sh_special_paths_symlinks_and_errors",
        "test_advanced_quality.TestFaultInjectionAndSignalChaos.test_symlink_escape_vectors_and_hardlink_protection_in_reset",
        "test_script_edge_contracts.TestResetEdgeContracts.test_reset_rejects_unreadable_or_unsearchable_skeleton_dir",
        "test_script_edge_contracts.TestResetEdgeContracts.test_reset_rejects_readonly_kata_dir_with_empty_and_populated_skeleton",
        "test_script_edge_contracts.TestResetEdgeContracts.test_reset_prevalidates_unreadable_source_and_dir_collision_atomically",
        "test_script_edge_contracts.TestResetEdgeContracts.test_reset_skips_ds_store_in_prevalidation_and_restore",
        "test_script_edge_contracts.TestResetEdgeContracts.test_reset_validates_missing_readonly_relative_and_unset_tmpdir",
        "test_script_edge_contracts.TestResetEdgeContracts.test_reset_rejects_extra_args_after_help_version_and_double_dash",
        "test_advanced_quality.TestFaultInjectionAndSignalChaos.test_reset_recursive_faults_zero_temp_leaks_across_bash_and_zsh",
    ),
    "run.sh": (
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_run_and_test_suppress_bytecode_protect_at_argfile_and_reject_extra_flags",
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_run_validates_missing_readonly_relative_and_unset_tmpdir",
        "test_advanced_quality.TestFaultInjectionAndSignalChaos.test_sigterm_cleans_tmpdir_and_kills_child_for_run_sh",
    ),
    "test.sh": (
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_run_and_test_suppress_bytecode_protect_at_argfile_and_reject_extra_flags",
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_sql_comment_stripper_preserves_single_quoted_strings_and_escapes",
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_sql_verifier_accepts_every_supported_keyword_individually",
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_sql_verifier_rejects_unreadable_sql_file_with_permission_error",
        "test_differential_metamorphic.TestMetamorphicRelations.test_metamorphic_unicode_nfc_nfd_and_sql_comment_invariance",
        "test_differential_metamorphic.TestDifferentialExecution.test_no_color_grep_options_and_track_root_contracts",
        "test_script_edge_contracts.TestRunAndTestEdgeContracts.test_test_validates_missing_readonly_relative_and_unset_tmpdir",
        "test_advanced_quality.TestFaultInjectionAndSignalChaos.test_sigterm_cleans_tmpdir_and_kills_child_for_test_sh",
    ),
    "locate.sh": (
        "test_script_edge_contracts.TestSearchAndHelpEdgeContracts.test_locate_propagates_grep_error_rc2_and_returns_zero_on_no_match",
        "test_differential_metamorphic.TestDifferentialExecution.test_locate_and_snippets_match_python_reference_oracle",
        "test_differential_metamorphic.TestDifferentialExecution.test_no_color_grep_options_and_track_root_contracts",
        "test_script_edge_contracts.TestSearchAndHelpEdgeContracts.test_locate_skips_fifo_without_hanging",
    ),
    "snippets.sh": (
        "test_script_edge_contracts.TestSearchAndHelpEdgeContracts.test_snippets_propagates_grep_error_rc2_and_returns_zero_on_no_match",
        "test_script_edge_contracts.TestSearchAndHelpEdgeContracts.test_snippets_rejects_missing_option_values_and_extra_flag_args",
        "test_scripts_idempotency.TestScriptsRegressionAndIdempotency.test_snippets_sh_fallback_and_doctree_delegation",
        "test_differential_metamorphic.TestDifferentialExecution.test_locate_and_snippets_match_python_reference_oracle",
        "test_differential_metamorphic.TestDifferentialExecution.test_no_color_grep_options_and_track_root_contracts",
        "test_script_edge_contracts.TestSearchAndHelpEdgeContracts.test_snippets_skips_fifo_without_hanging",
    ),
    "help.sh": (
        "test_script_edge_contracts.TestSearchAndHelpEdgeContracts.test_help_rejects_extra_arguments_and_emits_no_ansi_sequences",
        "test_scripts_idempotency.TestScriptsRegressionAndIdempotency.test_help_sh_idempotency_and_flags",
    ),
}


def mutate_non_comment_line(
    script_text: str,
    original_fragment: str,
    mutated_fragment: str,
    occurrence: int = 1,
) -> tuple[str, bool]:
    """Replace the Nth executable (non-comment) line containing original_fragment."""
    output_lines: list[str] = []
    seen_matches = 0
    replaced = False
    for raw_line in script_text.splitlines(keepends=True):
        stripped = raw_line.lstrip()
        if not replaced and not stripped.startswith("#") and original_fragment in raw_line:
            seen_matches += 1
            if seen_matches == occurrence:
                output_lines.append(raw_line.replace(original_fragment, mutated_fragment, 1))
                replaced = True
                continue
        output_lines.append(raw_line)
    return "".join(output_lines), replaced


def _resolve_test_names(relative_names: Sequence[str]) -> list[str]:
    """Qualify relative test names with package prefix when imported under tests.*."""
    package_prefix = "tests." if __package__ == "tests" else ""
    return [f"{package_prefix}{name}" for name in relative_names]


def _copy_all_scripts(destination_dir: Path) -> None:
    """Copy all six track scripts into an isolated directory with executable mode preserved."""
    destination_dir.mkdir(parents=True, exist_ok=True)
    for script_name in SCRIPT_NAMES:
        target_path = destination_dir / script_name
        shutil.copy2(SCRIPTS_DIR / script_name, target_path)
        target_path.chmod(0o755)


def _execute_real_behavioral_suite(
    scripts_override_dir: Path,
    test_names: Sequence[str],
    *,
    failfast: bool,
) -> unittest.TestResult:
    """Execute real behavioral unittest methods pointed at scripts_override_dir."""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromNames(_resolve_test_names(test_names))
    result = unittest.TestResult()
    result.failfast = failfast
    override_token = set_scripts_dir_override(scripts_override_dir)
    try:
        suite.run(result)
    finally:
        reset_scripts_dir_override(override_token)
    return result


def _extract_killer_test_id(result: unittest.TestResult) -> str:
    """Return the first real behavioral test ID that killed a mutant."""
    for test_case, _ in (*result.failures, *result.errors):
        return test_case.id()
    return ""


class TestShellScriptMutationScore(unittest.TestCase):
    """Real-suite mutation testing across all six scripts without private killer probes."""

    def test_real_behavioral_suite_kills_all_forty_eight_mutants(self) -> None:
        """Verify the real behavioral test suite kills 100% (48/48) of non-equivalent mutants."""
        self.assertEqual(set(REAL_BEHAVIORAL_TESTS_BY_SCRIPT), set(SCRIPT_NAMES))
        unique_baseline_tests = list(
            dict.fromkeys(
                test_name
                for script_tests in REAL_BEHAVIORAL_TESTS_BY_SCRIPT.values()
                for test_name in script_tests
            )
        )
        with tempfile.TemporaryDirectory() as sandbox_root:
            sandbox_dir = Path(sandbox_root)
            baseline_scripts_dir = sandbox_dir / "baseline_scripts"
            _copy_all_scripts(baseline_scripts_dir)
            baseline_failures = self._verify_unmutated_baseline(
                baseline_scripts_dir, unique_baseline_tests
            )
            self.assertEqual(
                baseline_failures,
                [],
                f"Unmutated baseline behavioral suite failed: {baseline_failures}",
            )

            with concurrent.futures.ThreadPoolExecutor(
                max_workers=MUTATION_WORKER_COUNT
            ) as executor:
                evaluated = list(
                    executor.map(
                        lambda spec: (spec, self._evaluate_single_mutant(sandbox_dir, spec)),
                        SHELL_MUTANT_SPECS,
                    )
                )

            survived: list[str] = []
            killer_map: dict[str, str] = {}
            for mutant_spec, killer_id in evaluated:
                if not killer_id:
                    survived.append(
                        f"{mutant_spec.mutant_id} ({mutant_spec.script_name}: {mutant_spec.description})"
                    )
                else:
                    self.assertNotIn("test_mutation_score", killer_id)
                    killer_map[mutant_spec.mutant_id] = killer_id

        killed_count = len(SHELL_MUTANT_SPECS) - len(survived)
        mutation_score = (killed_count / len(SHELL_MUTANT_SPECS)) * 100.0
        self.assertGreaterEqual(mutation_score, MIN_REQUIRED_MUTATION_SCORE)
        self.assertEqual(
            survived,
            [],
            f"Real-suite mutation score {mutation_score:.2f}% "
            f"({killed_count}/{len(SHELL_MUTANT_SPECS)}); survived: {survived}",
        )
        self.assertEqual(len(killer_map), len(SHELL_MUTANT_SPECS))

    def _verify_unmutated_baseline(
        self, baseline_scripts_dir: Path, baseline_tests: Sequence[str]
    ) -> list[str]:
        """Run unmutated baseline behavioral tests in parallel and return any failure IDs."""
        with concurrent.futures.ThreadPoolExecutor(max_workers=MUTATION_WORKER_COUNT) as executor:
            results = list(
                executor.map(
                    lambda test_name: (
                        test_name,
                        _execute_real_behavioral_suite(
                            baseline_scripts_dir, (test_name,), failfast=True
                        ),
                    ),
                    baseline_tests,
                )
            )
        return [
            f"{test_name}: {result.failures or result.errors}"
            for test_name, result in results
            if not result.wasSuccessful()
        ]

    def _evaluate_single_mutant(
        self, sandbox_dir: Path, mutant_spec: ShellMutantSpec
    ) -> str:
        """Inject one mutant into an isolated scripts copy and run that script's real suite."""
        mutant_scripts_dir = sandbox_dir / f"mutant_{mutant_spec.mutant_id}"
        _copy_all_scripts(mutant_scripts_dir)
        target_script = mutant_scripts_dir / mutant_spec.script_name
        original_text = target_script.read_text(encoding="utf-8")
        mutated_text, replaced = mutate_non_comment_line(
            original_text,
            mutant_spec.original_fragment,
            mutant_spec.mutated_fragment,
            occurrence=mutant_spec.occurrence,
        )
        self.assertTrue(
            replaced,
            f"{mutant_spec.mutant_id}: fragment not found (occ={mutant_spec.occurrence}) "
            f"in {mutant_spec.script_name}",
        )
        self.assertNotEqual(mutated_text, original_text, f"{mutant_spec.mutant_id}: no-op mutant")
        target_script.write_text(mutated_text, encoding="utf-8")
        target_script.chmod(0o755)

        suite_result = _execute_real_behavioral_suite(
            mutant_scripts_dir,
            REAL_BEHAVIORAL_TESTS_BY_SCRIPT[mutant_spec.script_name],
            failfast=True,
        )
        return "" if suite_result.wasSuccessful() else _extract_killer_test_id(suite_result)


if __name__ == "__main__":
    sys.exit(unittest.main())
