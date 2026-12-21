# ---
# title: tests/test_scripts_idempotency.py
# description: scripts/*.sh 6종의 실행·멱등성·임시 파일 무누수·회귀·프로퍼티 기반 테스트
# authors: [coralstay]
# license: AGPL-3.0-only
# status: draft
# created_date: '2026-12-11'
# updated_date: '2026-12-12'
# ---
# [왜] handcrafted 트랙 공통 scripts/*.sh에서 발생한 mktemp 임시 디렉토리 누수,
#   공백·특수문자 경로 처리 결함, 옵션 주입·미지원 플래그(POSIX §12.2)·pipefail 실패,
#   CWE-22 형제 접두·CWE-59 심링크 탈출, 실행 비트(0755) 손실, .c/.ts/.js/.sh 디스패치 누락,
#   test.sh @argfile(JEP 330), SQL 블록 주석·단어경계(SELECTOR)·GREP_OPTIONS·NO_COLOR·FREERIDE_TRACK_ROOT,
#   .book-sources/ 무시 누락을 회귀·프로퍼티 테스트로 영구 고정하고 arch-fitness --strict를 준수한다.
#   참고 도서: 『Code Complete 2』 Ch.7·8·11·19, 『리팩터링 2판』 Ch.6(매개변수 객체 만들기),
#   『소프트웨어 아키텍처 The Hard Parts』(Connascence of Position), 『읽기 쉬운 코드』 Ch.2-3,
#   『Efficient Linux at the Command Line』.
#   참고 표준: POSIX.1-2024 §12.2 (https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap12.html),
#   ISO/IEC 25010:2023 Maintainability & Security, OpenJDK JEP 330 (https://openjdk.org/jeps/330),
#   ISTQB CTFL v4.0.1 §4.3, NO_COLOR (https://no-color.org/), clig.dev (https://clig.dev/),
#   MITRE CWE-22/CWE-59 (https://cwe.mitre.org/data/definitions/22.html), PEP 8, PEP 257.
# [동작] 준비: 격리된 임시 작업 공간·TMPDIR·스텁 PATH 및 불변 파라미터 객체 생성 →
#   실행: scripts/*.sh 6종을 실제 subprocess로 2회 연속 실행 및 bash -n/shellcheck/git check-ignore 수행 →
#   단언: 종료 코드·출력·파일 바이트/권한(0755/0644) 멱등성(f(f(x))==f(x))과 TMPDIR 누수 0건 검증
# [확인] unittest(stdlib 100회 시드 폴백), pytest+Hypothesis, arch-fitness.py --strict tests,
#   ruff check, source-header lint --strict scripts tests 통과
# [한계] 격리 실행 환경에서 java/node/tsx 직접 실행이 제한되므로 격리 PATH 스텁으로 위임을 검증한다.

"""Regression, idempotency, and property-based tests for all six track scripts."""

# ruff: noqa: ERA001

from __future__ import annotations

import json
import os
import random
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

try:
    from hypothesis import given, settings
    from hypothesis import strategies as hypothesis_strategies

    HAS_HYPOTHESIS = True
except ImportError:
    HAS_HYPOTHESIS = False


try:
    from tests.quality_support import resolve_scripts_dir
except ImportError:
    from quality_support import resolve_scripts_dir


REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SCRIPT_NAMES = (
    "help.sh",
    "locate.sh",
    "reset.sh",
    "run.sh",
    "snippets.sh",
    "test.sh",
)
FALLBACK_ITERATIONS = 100
PYTHON_SAMPLE_PROBABILITY = 0.1

SAFE_DIR_ALPHABET = (
    "abcdefghijklmnopqrstuvwxyz0123456789 _-()[]가나다라마바사실습과제"
)
KEYWORD_ALPHABET = (
    "abcdefghijklmnopqrstuvwxyz0123456789 _-.*+?[]()가나다실습"
)


@dataclass(frozen=True)
class ScriptRunContext:
    """Parameter object capturing isolated subprocess execution settings."""

    working_dir: Path
    temp_probe_dir: Path
    extra_bin_dir: Path | None = None
    extra_env: Mapping[str, str] | None = None


@dataclass(frozen=True)
class ResetMutationScenario:
    """Parameter object grouping PBT reset corruption parameters."""

    dir_names: tuple[str, ...]
    skeleton_payloads: Mapping[str, bytes]
    mutation_kind: str
    corrupt_bytes: bytes
    sentinel_path: Path


def _clean_env(run_context: ScriptRunContext) -> dict[str, str]:
    environment = os.environ.copy()
    environment.pop("FREERIDE_TRACK_ROOT", None)
    environment.pop("GREP_OPTIONS", None)
    environment.pop("NO_COLOR", None)
    base_path = "/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"
    environment["PATH"] = (
        f"{run_context.extra_bin_dir}:{base_path}"
        if run_context.extra_bin_dir is not None
        else base_path
    )
    environment["TMPDIR"] = str(run_context.temp_probe_dir)
    environment["LC_ALL"] = "C"
    if run_context.extra_env:
        environment.update(run_context.extra_env)
    return environment


def _run_script(
    script_name: str,
    arguments: list[str],
    run_context: ScriptRunContext,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(resolve_scripts_dir() / script_name), *arguments],
        cwd=str(run_context.working_dir),
        env=_clean_env(run_context),
        capture_output=True,
        text=True,
        check=False,
    )


def _snapshot_tree(root_dir: Path) -> dict[str, tuple[str, bytes | str, int]]:
    snapshot: dict[str, tuple[str, bytes | str, int]] = {}
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames.sort()
        filenames.sort()
        current_dir = Path(dirpath)
        for dir_name in dirnames:
            entry_path = current_dir / dir_name
            relative_path = entry_path.relative_to(root_dir).as_posix()
            if entry_path.is_symlink():
                snapshot[relative_path] = ("symlink", os.readlink(entry_path), 0)
            else:
                snapshot[relative_path] = ("dir", b"", stat.S_IMODE(entry_path.lstat().st_mode))
        for file_name in filenames:
            entry_path = current_dir / file_name
            relative_path = entry_path.relative_to(root_dir).as_posix()
            if entry_path.is_symlink():
                snapshot[relative_path] = ("symlink", os.readlink(entry_path), 0)
            else:
                snapshot[relative_path] = (
                    "file",
                    entry_path.read_bytes(),
                    stat.S_IMODE(entry_path.lstat().st_mode),
                )
    return snapshot


def _make_stub_executable(bin_dir: Path, command_name: str, body: str) -> Path:
    bin_dir.mkdir(parents=True, exist_ok=True)
    stub_path = bin_dir / command_name
    stub_path.write_text(body, encoding="utf-8")
    stub_path.chmod(0o755)
    return stub_path


def _rand_dir_name(random_generator: random.Random) -> str:
    prefixes = ["", " ", "-", "한글 ", "kata "]
    suffixes = ["", " ", " 실습", "_01"]
    core = "".join(
        random_generator.choice(SAFE_DIR_ALPHABET)
        for _ in range(random_generator.randint(2, 10))
    )
    candidate_name = f"{random_generator.choice(prefixes)}{core}{random_generator.choice(suffixes)}"
    candidate_name = candidate_name.replace("/", "_").replace("\x00", "")
    if (
        not candidate_name.strip()
        or candidate_name in {".", "..", ".skeleton"}
        or candidate_name.startswith(".")
    ):
        candidate_name = f"kata {random_generator.randint(1, 9999)}"
    return candidate_name


def _rand_keyword(random_generator: random.Random, forbidden: set[str]) -> str:
    prefixes = ["", "-", "--", "[", "한글-"]
    for _ in range(50):
        core = "".join(
            random_generator.choice(KEYWORD_ALPHABET)
            for _ in range(random_generator.randint(2, 12))
        )
        keyword_token = f"{random_generator.choice(prefixes)}{core}".strip("\r\n")
        if keyword_token and keyword_token not in forbidden:
            return keyword_token
    return "fallback-token"


def _dual_property(
    *,
    strategies_factory: Callable[[], dict[str, object]],
    fallback_generator: Callable[[random.Random], dict[str, object]],
    max_examples: int = 25,
    seed: int = 20261211,
) -> Callable[[Callable[..., None]], Callable[..., None]]:
    """Run with Hypothesis @given when available, else seeded stdlib loop."""

    def decorator(test_func: Callable[..., None]) -> Callable[..., None]:
        if HAS_HYPOTHESIS:
            strategy_kwargs = strategies_factory()

            @settings(max_examples=max_examples, deadline=None, database=None)
            @given(**strategy_kwargs)
            def wrapped_hypothesis(self: unittest.TestCase, **kwargs: object) -> None:
                test_func(self, **kwargs)

            wrapped_hypothesis.__name__ = test_func.__name__
            return wrapped_hypothesis

        def wrapped_fallback(self: unittest.TestCase) -> None:
            random_generator = random.Random(seed)
            for iteration_index in range(FALLBACK_ITERATIONS):
                kwargs = fallback_generator(random_generator)
                with self.subTest(iteration=iteration_index):
                    test_func(self, **kwargs)

        wrapped_fallback.__name__ = test_func.__name__
        return wrapped_fallback

    return decorator


def _hyp_dir_name() -> object:
    return (
        hypothesis_strategies.text(alphabet=SAFE_DIR_ALPHABET, min_size=1, max_size=14)
        .filter(lambda candidate: candidate not in {".", "..", ".skeleton"})
        .filter(lambda candidate: not candidate.startswith(".") and bool(candidate.strip()))
    )


def _hyp_keyword(forbidden: set[str]) -> object:
    return hypothesis_strategies.text(
        alphabet=KEYWORD_ALPHABET, min_size=1, max_size=14
    ).filter(lambda candidate: candidate not in forbidden)


class TestScriptsStaticAndMetadata(unittest.TestCase):
    """Static syntax, shellcheck, gitignore, and manifest metadata checks for track scripts."""

    def test_all_scripts_exist_executable_and_pass_bash_n(self) -> None:
        """Verify all six scripts exist, have executable bits, and pass bash -n."""
        for script_name in SCRIPT_NAMES:
            script_path = SCRIPTS_DIR / script_name
            self.assertTrue(script_path.is_file(), f"missing script: {script_path}")
            self.assertTrue(
                os.access(script_path, os.X_OK), f"script not executable: {script_path}"
            )
            syntax_result = subprocess.run(
                ["bash", "-n", str(script_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(
                syntax_result.returncode,
                0,
                f"bash -n failed for {script_name}: {syntax_result.stderr}",
            )

    def test_all_scripts_pass_shellcheck(self) -> None:
        """Verify all six scripts pass shellcheck with zero warnings."""
        shellcheck = Path.home() / "githubs" / "bin" / "shellcheck"
        if not shellcheck.exists():
            found = shutil.which("shellcheck")
            if not found:
                self.skipTest("shellcheck not found")
            shellcheck = Path(found)
        lint_result = subprocess.run(
            [str(shellcheck), *(str(SCRIPTS_DIR / script_name) for script_name in SCRIPT_NAMES)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(
            lint_result.returncode,
            0,
            f"shellcheck reported issues:\n{lint_result.stdout}\n{lint_result.stderr}",
        )

    def test_gitignore_ignores_book_sources(self) -> None:
        """Verify .gitignore ignores .book-sources/ entries including symlinks."""
        gitignore = REPO_ROOT / ".gitignore"
        self.assertTrue(gitignore.is_file(), ".gitignore missing")
        lines = [line.strip() for line in gitignore.read_text(encoding="utf-8").splitlines()]
        self.assertTrue(
            any(".book-sources/" in line and not line.startswith("#") for line in lines),
            ".gitignore must ignore .book-sources/",
        )
        with tempfile.TemporaryDirectory() as temp_dir_name:
            repo_dir = Path(temp_dir_name)
            subprocess.run(
                ["git", "init", "-q"],
                cwd=str(repo_dir),
                check=True,
                capture_output=True,
            )
            shutil.copy2(gitignore, repo_dir / ".gitignore")
            book_sources_dir = repo_dir / ".book-sources"
            book_sources_dir.mkdir()
            target_dir = repo_dir / "dummy_target"
            target_dir.mkdir()
            os.symlink(str(target_dir), book_sources_dir / "sample-book")
            ignore_check = subprocess.run(
                ["git", "check-ignore", "-q", ".book-sources/sample-book"],
                cwd=str(repo_dir),
                check=False,
            )
            self.assertEqual(
                ignore_check.returncode,
                0,
                ".book-sources symlink not ignored by .gitignore",
            )

    def _assert_linked_package_paths(
        self, oss_dir: Path, linked_packages: list[dict[str, object]]
    ) -> None:
        for package in linked_packages:
            symlink_path = REPO_ROOT / str(package["symlink"])
            expected_target = str(package["target"])
            self.assertTrue(symlink_path.is_symlink(), f"not a symlink: {symlink_path}")
            link_target = os.readlink(symlink_path)
            self.assertFalse(
                os.path.isabs(link_target),
                f"managed manifest symlink must be relative: {symlink_path} -> {link_target}",
            )
            self.assertEqual(link_target, expected_target, str(package["symlink"]))
            self.assertTrue(symlink_path.exists(), str(package["symlink"]))
            self.assertTrue((oss_dir / expected_target).exists(), expected_target)
            doc_paths = package.get("doc_paths", [])
            assert isinstance(doc_paths, list)
            for doc_path in doc_paths:
                self.assertTrue((REPO_ROOT / str(doc_path)).exists(), str(doc_path))

    def _assert_book_bindings_clean(
        self,
        oss_dir: Path,
        bindings: dict[str, dict[str, object]],
        migrated: set[str],
    ) -> None:
        for book, book_info in bindings.items():
            packages = book_info.get("oss_packages", [])
            assert isinstance(packages, list)
            for package in packages:
                self.assertNotIn(
                    package["slug"], migrated, f"{book} still references {package['slug']}"
                )
                self.assertTrue(
                    (REPO_ROOT / package["local_path"]).exists(), package["local_path"]
                )
                self.assertTrue(
                    (oss_dir / package["central_path"]).exists(), package["central_path"]
                )
                self._assert_doc_paths_exist(package.get("doc_paths", []))

    def _assert_doc_paths_exist(self, doc_paths: list[str]) -> None:
        for doc_path in doc_paths:
            self.assertTrue((REPO_ROOT / doc_path).exists(), doc_path)

    def test_migrated_book_sources_manifest_clean(self) -> None:
        """Verify .opensource MANIFEST.json and BOOK_OSS_MAP.json links, targets, and bindings."""
        oss_dir = REPO_ROOT / ".opensource"
        if not (oss_dir / "MANIFEST.json").is_file():
            self.skipTest(".opensource/MANIFEST.json not present in track")
        migrated = {"ostep-code", "tlpi-dist", "Pro-Spring-7"}
        actual_symlinks = sorted(path.name for path in oss_dir.iterdir() if path.is_symlink())
        for manifest_name in ("MANIFEST.json", "BOOK_OSS_MAP.json"):
            manifest_path = oss_dir / manifest_name
            self.assertTrue(manifest_path.is_file(), f"missing {manifest_path}")
            data = json.loads(manifest_path.read_text(encoding="utf-8"))
            slugs = sorted(package["slug"] for package in data["linked_packages"])
            self.assertEqual(data["linked_packages_count"], len(data["linked_packages"]))
            self.assertGreater(len(slugs), 0)
            self.assertTrue(migrated.isdisjoint(slugs), f"migrated slug left in {manifest_name}")
            if REPO_ROOT.name in {"handcrafted-cpp", "handcrafted-java"}:
                self.assertEqual(slugs, actual_symlinks)
            else:
                self.assertTrue(
                    set(slugs).issubset(set(actual_symlinks)),
                    f"missing manifest symlinks: {sorted(set(slugs) - set(actual_symlinks))}",
                )
            self._assert_linked_package_paths(oss_dir, data["linked_packages"])
            self._assert_book_bindings_clean(
                oss_dir, data.get("book_oss_bindings", {}), migrated
            )


class TestScriptsRegressionAndIdempotency(unittest.TestCase):
    """Regression, idempotency, CLI exit-code, and delegation tests for track scripts."""

    def test_help_sh_idempotency_and_flags(self) -> None:
        """Verify help.sh output idempotency, version output, and usage error exit code."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            for args in ([], ["-h"], ["--help"]):
                first_run = _run_script("help.sh", args, run_context)
                second_run = _run_script("help.sh", args, run_context)
                self.assertEqual(first_run.returncode, 0)
                self.assertEqual(first_run.returncode, second_run.returncode)
                self.assertEqual(first_run.stdout, second_run.stdout)
                self.assertEqual(first_run.stderr, "")
                self.assertEqual(second_run.stderr, "")
                self.assertIn("./scripts/run.sh", first_run.stdout)
            for version_args in (["-V"], ["--version"]):
                version_run = _run_script("help.sh", version_args, run_context)
                self.assertEqual(version_run.returncode, 0)
                self.assertEqual(version_run.stdout, "help.sh 2.0.0\n")
                self.assertEqual(version_run.stderr, "")
            bad_run = _run_script("help.sh", ["--unknown-flag"], run_context)
            self.assertEqual(bad_run.returncode, 2)
            self.assertTrue(bad_run.stderr.strip())
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def test_locate_sh_missing_dirs_and_edge_cases(self) -> None:
        """Verify locate.sh handles missing roots, Unicode paths, -- literals, and invalid flags."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)

            empty_result = _run_script("locate.sh", ["--tree"], run_context)
            self.assertEqual(empty_result.returncode, 0)
            self.assertEqual(empty_result.stdout, "")

            kata_dir = workspace_dir / "practice" / "도서 1" / "01 장"
            kata_dir.mkdir(parents=True)
            (kata_dir / "main.py").write_text("print('hello -flag [item]')\n", encoding="utf-8")

            first_tree = _run_script("locate.sh", [], run_context)
            second_tree = _run_script("locate.sh", ["--tree"], run_context)
            self.assertEqual(first_tree.returncode, 0)
            self.assertEqual(first_tree.stdout, second_tree.stdout)
            self.assertIn("practice/도서 1/01 장/main.py", first_tree.stdout)

            first_dash = _run_script("locate.sh", ["--", "-flag"], run_context)
            second_dash = _run_script("locate.sh", ["--", "-flag"], run_context)
            self.assertEqual(first_dash.returncode, 0)
            self.assertEqual(first_dash.stdout, second_dash.stdout)
            self.assertIn("-flag", first_dash.stdout)
            empty_query_tree = _run_script("locate.sh", [""], run_context)
            self.assertEqual(empty_query_tree.returncode, 0)
            self.assertEqual(empty_query_tree.stdout, first_tree.stdout)
            for bad_args in (["-flag"], ["--unknown"], ["--"], ["--", ""], ["a", "b"]):
                self.assertEqual(_run_script("locate.sh", bad_args, run_context).returncode, 2)
            self.assertEqual(_run_script("locate.sh", ["--help"], run_context).returncode, 0)
            version_run = _run_script("locate.sh", ["--version"], run_context)
            self.assertEqual(version_run.returncode, 0)
            self.assertEqual(version_run.stdout, "locate.sh 2.0.0\n")
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def test_snippets_sh_fallback_and_doctree_delegation(self) -> None:
        """Verify snippets.sh offline fallback search, CLI validation, and doctree delegation."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)

            self.assertEqual(_run_script("snippets.sh", [], run_context).returncode, 0)

            practice_dir = workspace_dir / "practice" / "한글 책"
            practice_dir.mkdir(parents=True)
            (practice_dir / "main.py").write_text("# @snippet demo_func -flag\n", encoding="utf-8")

            first_search = _run_script("snippets.sh", [], run_context)
            second_search = _run_script("snippets.sh", [], run_context)
            self.assertEqual(first_search.returncode, 0)
            self.assertEqual(first_search.stdout, second_search.stdout)
            self.assertIn("demo_func", first_search.stdout)

            dash_result = _run_script("snippets.sh", ["--", "-flag"], run_context)
            self.assertEqual(dash_result.returncode, 0)
            self.assertIn("-flag", dash_result.stdout)

            empty_query_search = _run_script("snippets.sh", [""], run_context)
            self.assertEqual(empty_query_search.returncode, 0)
            self.assertEqual(empty_query_search.stdout, first_search.stdout)

            self._assert_snippets_error_and_version_cases(run_context)
            self._assert_snippets_mock_doctree_delegation(workspace_dir, temp_probe_dir)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def _assert_snippets_error_and_version_cases(self, run_context: ScriptRunContext) -> None:
        for flag_args in (
            ["--status"],
            ["--verify", "sym"],
            ["--export"],
            ["--export-path", "out.md"],
            ["--export-blog"],
            ["--export-blog-dir", "blog_out"],
        ):
            bad_run = _run_script("snippets.sh", flag_args, run_context)
            self.assertEqual(bad_run.returncode, 1, f"expected rc=1 for {flag_args}")
            self.assertTrue(bad_run.stderr.strip())
        for usage_args in (
            ["--"],
            ["--", ""],
            ["a", "b"],
            ["--unknown-flag"],
            ["-x"],
            ["--list", "--unknown-flag"],
        ):
            bad_run = _run_script("snippets.sh", usage_args, run_context)
            self.assertEqual(bad_run.returncode, 2, f"expected rc=2 for {usage_args}")
            self.assertTrue(bad_run.stderr.strip())
        self.assertEqual(_run_script("snippets.sh", ["--help"], run_context).returncode, 0)
        version_run = _run_script("snippets.sh", ["--version"], run_context)
        self.assertEqual(version_run.returncode, 0)
        self.assertEqual(version_run.stdout, "snippets.sh 2.0.0\n")

    def _assert_snippets_mock_doctree_delegation(
        self, workspace_dir: Path, temp_probe_dir: Path
    ) -> None:
        mock_bin = workspace_dir / "mock_bin"
        _make_stub_executable(
            mock_bin,
            "doctree",
            '#!/usr/bin/env bash\nprintf \'MOCK:%s\\n\' "$*"\nexit 7\n',
        )
        delegated_context = ScriptRunContext(workspace_dir, temp_probe_dir, extra_bin_dir=mock_bin)
        first_mock = _run_script("snippets.sh", ["--verify", "my_sym"], delegated_context)
        second_mock = _run_script("snippets.sh", ["--verify", "my_sym"], delegated_context)
        self.assertEqual(first_mock.returncode, 7)
        self.assertEqual(first_mock.stdout, "MOCK:snippet --verify my_sym\n")
        self.assertEqual(first_mock.stdout, second_mock.stdout)

        track_context = ScriptRunContext(
            workspace_dir,
            temp_probe_dir,
            extra_bin_dir=mock_bin,
            extra_env={"FREERIDE_TRACK_ROOT": str(workspace_dir)},
        )
        track_mock = _run_script("snippets.sh", ["--list"], track_context)
        self.assertEqual(track_mock.returncode, 7)
        self.assertEqual(track_mock.stdout, f"MOCK:snippet --path={workspace_dir} --list\n")

    def _create_corrupted_special_katas(
        self, workspace_dir: Path, special_names: list[str]
    ) -> None:
        for case_index, name in enumerate(special_names):
            kata_dir = workspace_dir / "practice" / name
            skeleton_dir = kata_dir / ".skeleton"
            skeleton_dir.mkdir(parents=True)
            original_bytes = f"# clean {case_index}\nprint({case_index})\n".encode()
            (skeleton_dir / "main.py").write_bytes(original_bytes)
            (skeleton_dir / "test.sql").write_bytes(b"SELECT 1;\n")
            helper_script = skeleton_dir / "helper.sh"
            helper_script.write_bytes(b"#!/bin/sh\necho ok\n")
            helper_script.chmod(0o755)
            (kata_dir / "main.py").write_bytes(b"BROKEN")
            (kata_dir / "main.py").chmod(0o444)
            outside_path = workspace_dir / f"outside_{case_index}.txt"
            outside_path.write_text("DO NOT OVERWRITE", encoding="utf-8")
            os.symlink(str(outside_path), kata_dir / "test.sql")

    def _assert_special_katas_restored(
        self, workspace_dir: Path, special_names: list[str]
    ) -> None:
        for case_index, name in enumerate(special_names):
            kata_dir = workspace_dir / "practice" / name
            self.assertEqual(
                (kata_dir / "main.py").read_bytes(),
                f"# clean {case_index}\nprint({case_index})\n".encode(),
            )
            self.assertEqual(stat.S_IMODE((kata_dir / "main.py").stat().st_mode), 0o644)
            self.assertEqual(stat.S_IMODE((kata_dir / "helper.sh").stat().st_mode), 0o755)
            self.assertFalse((kata_dir / "test.sql").is_symlink())
            self.assertEqual((kata_dir / "test.sql").read_bytes(), b"SELECT 1;\n")
            self.assertEqual(
                (workspace_dir / f"outside_{case_index}.txt").read_text(), "DO NOT OVERWRITE"
            )

    def _assert_reset_collisions_and_cli_errors(
        self, workspace_dir: Path, run_context: ScriptRunContext
    ) -> None:
        dash_relative_reset = _run_script("reset.sh", ["--", "-dash-kata"], run_context)
        self.assertEqual(dash_relative_reset.returncode, 0, dash_relative_reset.stderr)

        bad_kata = workspace_dir / "practice" / "dir_collision"
        (bad_kata / ".skeleton").mkdir(parents=True)
        (bad_kata / ".skeleton" / "main.py").write_text("ok\n", encoding="utf-8")
        (bad_kata / "main.py").mkdir()
        collision_run = _run_script("reset.sh", [str(bad_kata)], run_context)
        self.assertNotEqual(collision_run.returncode, 0)
        self.assertTrue((bad_kata / "main.py").is_dir())

        outside_dir = workspace_dir / "outside_target_dir"
        (outside_dir / ".skeleton").mkdir(parents=True)
        (outside_dir / ".skeleton" / "main.py").write_text("OVERWRITTEN\n", encoding="utf-8")
        (outside_dir / "main.py").write_text("ORIGINAL\n", encoding="utf-8")
        os.symlink(str(outside_dir), workspace_dir / "link_kata")
        symlink_run = _run_script("reset.sh", ["link_kata"], run_context)
        self.assertEqual(symlink_run.returncode, 1)
        self.assertEqual((outside_dir / "main.py").read_text(encoding="utf-8"), "ORIGINAL\n")

        sibling_prefix = workspace_dir.parent / f"{workspace_dir.name}_evil" / "kata"
        (sibling_prefix / ".skeleton").mkdir(parents=True)
        (sibling_prefix / ".skeleton" / "main.py").write_text("OVERWRITTEN\n", encoding="utf-8")
        (sibling_prefix / "main.py").write_text("ORIGINAL\n", encoding="utf-8")
        sibling_run = _run_script("reset.sh", [f"../{workspace_dir.name}_evil/kata"], run_context)
        self.assertEqual(sibling_run.returncode, 1)
        self.assertEqual((sibling_prefix / "main.py").read_text(encoding="utf-8"), "ORIGINAL\n")

        for usage_args in ([], [""], ["practice", "extra"], ["--unknown-flag"]):
            self.assertEqual(_run_script("reset.sh", usage_args, run_context).returncode, 2)
        self.assertEqual(_run_script("reset.sh", ["nonexistent_xyz"], run_context).returncode, 1)
        self.assertEqual(_run_script("reset.sh", ["--help"], run_context).returncode, 0)
        version_run = _run_script("reset.sh", ["--version"], run_context)
        self.assertEqual(version_run.returncode, 0)
        self.assertEqual(version_run.stdout, "reset.sh 2.0.0\n")

    def test_reset_sh_special_paths_symlinks_and_errors(self) -> None:
        """Verify reset.sh handles special paths, symlinks, CWE-22 sibling prefixes, and errors."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            sandbox_dir = Path(temp_dir_name)
            workspace_dir = sandbox_dir / "workspace"
            workspace_dir.mkdir()
            temp_probe_dir = sandbox_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            special_names = [
                " leading space ",
                "-dash-kata",
                "한글 공백 (실습) [1]",
                "line1\nline2",
            ]
            self._create_corrupted_special_katas(workspace_dir, special_names)
            first_reset = _run_script("reset.sh", ["practice/"], run_context)
            first_snapshot = _snapshot_tree(workspace_dir / "practice")
            second_reset = _run_script("reset.sh", ["practice"], run_context)
            second_snapshot = _snapshot_tree(workspace_dir / "practice")

            self.assertEqual(first_reset.returncode, 0, first_reset.stderr)
            self.assertEqual(second_reset.returncode, 0, second_reset.stderr)
            self.assertEqual(first_reset.stdout, second_reset.stdout)
            self.assertEqual(first_snapshot, second_snapshot)
            self._assert_special_katas_restored(workspace_dir, special_names)
            self._assert_reset_collisions_and_cli_errors(workspace_dir, run_context)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def _verify_run_cpp_and_c_cases(
        self, workspace_dir: Path, run_context: ScriptRunContext
    ) -> None:
        cpp_ok = workspace_dir / "practice" / "한글 C++ 실습"
        cpp_ok.mkdir(parents=True)
        (cpp_ok / "main.cpp").write_text(
            '#include <cstdio>\n'
            'int main(int argc, char** argv) {\n'
            '  std::printf("CPP:%s\\n", argc > 1 ? argv[1] : "none");\n'
            '  return 0;\n'
            '}\n',
            encoding="utf-8",
        )
        first_cpp = _run_script("run.sh", [str(cpp_ok), "arg 1"], run_context)
        self.assertEqual(os.listdir(run_context.temp_probe_dir), [], "TMPDIR leaked after run.sh")
        second_cpp = _run_script("run.sh", [str(cpp_ok), "arg 1"], run_context)
        self.assertEqual(first_cpp.returncode, 0, first_cpp.stderr)
        self.assertEqual(first_cpp.stdout, "CPP:arg 1\n")
        self.assertEqual(
            (first_cpp.returncode, first_cpp.stdout, first_cpp.stderr),
            (second_cpp.returncode, second_cpp.stdout, second_cpp.stderr),
        )

        cpp_exit_code_kata = workspace_dir / "practice" / "-cpp-rc"
        cpp_exit_code_kata.mkdir(parents=True)
        (cpp_exit_code_kata / "main.cpp").write_text("int main() { return 19; }\n", encoding="utf-8")
        dir_run = _run_script("run.sh", ["--", "-cpp-rc"], run_context)
        file_run = _run_script("run.sh", [str(cpp_exit_code_kata / "main.cpp")], run_context)
        self.assertEqual(dir_run.returncode, 19)
        self.assertEqual(file_run.returncode, 19)

        cpp_compile_error_kata = workspace_dir / "practice" / "cpp broken"
        cpp_compile_error_kata.mkdir(parents=True)
        (cpp_compile_error_kata / "main.cpp").write_text("int main( { BROKEN\n", encoding="utf-8")
        self.assertNotEqual(
            _run_script("run.sh", [str(cpp_compile_error_kata)], run_context).returncode, 0
        )

        c_kata = workspace_dir / "practice" / "c_lang_kata"
        c_kata.mkdir(parents=True)
        (c_kata / "main.c").write_text(
            '#include <stdio.h>\nint main(void) { puts("C_RUN_OK"); return 0; }\n',
            encoding="utf-8",
        )
        c_output = _run_script("run.sh", [str(c_kata)], run_context)
        self.assertEqual(c_output.returncode, 0, c_output.stderr)
        self.assertEqual(c_output.stdout, "C_RUN_OK\n")
        self.assertEqual(os.listdir(run_context.temp_probe_dir), [])

    def _verify_run_polyglot_cases(
        self, workspace_dir: Path, temp_probe_dir: Path
    ) -> None:
        mock_bin = workspace_dir / "mock_bin"
        _make_stub_executable(
            mock_bin, "java", '#!/usr/bin/env bash\nprintf \'JAVA:%s|%s\\n\' "$1" "${2:-}"\n'
        )
        _make_stub_executable(
            mock_bin,
            "node",
            '#!/usr/bin/env bash\nif [ "${1:-}" = "--" ]; then shift; fi\nprintf \'NODE:%s|%s\\n\' "$1" "${2:-}"\n',
        )
        _make_stub_executable(
            mock_bin, "tsx", '#!/usr/bin/env bash\nprintf \'TSX:%s|%s\\n\' "$1" "${2:-}"\n'
        )
        stub_context = ScriptRunContext(workspace_dir, temp_probe_dir, extra_bin_dir=mock_bin)
        plain_context = ScriptRunContext(workspace_dir, temp_probe_dir)

        java_dir = workspace_dir / "practice" / "자바 실습"
        java_dir.mkdir(parents=True)
        (java_dir / "main.java").write_text("class Main {}\n", encoding="utf-8")
        first_java = _run_script("run.sh", [str(java_dir), "hello"], stub_context)
        second_java = _run_script("run.sh", [str(java_dir), "hello"], stub_context)
        self.assertEqual(first_java.returncode, 0)
        self.assertEqual(first_java.stdout, second_java.stdout)
        self.assertIn("main.java|hello", first_java.stdout)

        ts_dir = workspace_dir / "practice" / "ts_kata"
        ts_dir.mkdir(parents=True)
        (ts_dir / "main.ts").write_text("console.log('ts');\n", encoding="utf-8")
        ts_output = _run_script("run.sh", [str(ts_dir), "arg"], stub_context)
        self.assertEqual(ts_output.returncode, 0)
        self.assertIn("main.ts|arg", ts_output.stdout)

        js_dir = workspace_dir / "practice" / "mongo_js"
        js_dir.mkdir(parents=True)
        (js_dir / "main.js").write_text("console.log('ok');\n", encoding="utf-8")
        js_output = _run_script("run.sh", [str(js_dir), "agg"], stub_context)
        self.assertEqual(js_output.returncode, 0)
        self.assertIn("main.js|agg", js_output.stdout)

        sh_dir = workspace_dir / "practice" / "shell_kata"
        sh_dir.mkdir(parents=True)
        (sh_dir / "main.sh").write_text('#!/usr/bin/env bash\necho "SH:$1"\n', encoding="utf-8")
        sh_output = _run_script("run.sh", [str(sh_dir), "ping"], plain_context)
        self.assertEqual(sh_output.returncode, 0)
        self.assertEqual(sh_output.stdout, "SH:ping\n")

        py_dir = workspace_dir / "practice" / "파이썬 실습"
        py_dir.mkdir(parents=True)
        (py_dir / "main.py").write_text(
            "import sys\nprint('PY:' + ','.join(sys.argv[1:]))\n", encoding="utf-8"
        )
        py_dir_run = _run_script("run.sh", [str(py_dir), "--help", "-v"], plain_context)
        py_file_run = _run_script("run.sh", [str(py_dir / "main.py"), "--help", "-v"], plain_context)
        self.assertEqual(py_dir_run.returncode, 0)
        self.assertEqual(py_dir_run.stdout, "PY:--help,-v\n")
        self.assertEqual(py_dir_run.stdout, py_file_run.stdout)

    def _verify_run_sql_and_invalid_cases(
        self, workspace_dir: Path, run_context: ScriptRunContext
    ) -> None:
        sql_dir = workspace_dir / "practice" / "SQL 실습"
        sql_dir.mkdir(parents=True)
        (sql_dir / "main.sql").write_text("SELECT 42;\n", encoding="utf-8")
        first_sql = _run_script("run.sh", [str(sql_dir)], run_context)
        second_sql = _run_script("run.sh", [str(sql_dir) + "/"], run_context)
        self.assertEqual(first_sql.returncode, 0)
        self.assertEqual(first_sql.stdout, "SELECT 42;\n")
        self.assertEqual(first_sql.stdout, second_sql.stdout)

        empty_dir = workspace_dir / "practice" / "empty_dir"
        empty_dir.mkdir()
        (empty_dir / "README.txt").write_text("not runnable", encoding="utf-8")
        for usage_args in ([], [""], ["--unknown-flag"]):
            self.assertEqual(_run_script("run.sh", usage_args, run_context).returncode, 2)
        for missing_args in (["missing_dir"], [str(empty_dir)], [str(empty_dir / "README.txt")]):
            self.assertEqual(_run_script("run.sh", missing_args, run_context).returncode, 1)
        self.assertEqual(_run_script("run.sh", ["--help"], run_context).returncode, 0)
        version_run = _run_script("run.sh", ["--version"], run_context)
        self.assertEqual(version_run.returncode, 0)
        self.assertEqual(version_run.stdout, "run.sh 2.0.0\n")

    def test_run_sh_cpp_java_py_sql_and_zero_temp_leaks(self) -> None:
        """Verify run.sh dispatches C/C++/Java/TS/JS/sh/Python/SQL with zero temp leaks."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            self._verify_run_cpp_and_c_cases(workspace_dir, run_context)
            self._verify_run_polyglot_cases(workspace_dir, temp_probe_dir)
            self._verify_run_sql_and_invalid_cases(workspace_dir, run_context)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def _verify_test_cpp_and_c_cases(
        self, workspace_dir: Path, run_context: ScriptRunContext
    ) -> None:
        cpp_pass = workspace_dir / "practice" / "한글 C++ 테스트"
        cpp_pass.mkdir(parents=True)
        (cpp_pass / "test.cpp").write_text(
            '#include <cstdio>\nint main() { std::puts("PASS"); return 0; }\n',
            encoding="utf-8",
        )
        first_cpp = _run_script("test.sh", [str(cpp_pass)], run_context)
        second_cpp = _run_script("test.sh", [str(cpp_pass) + "/"], run_context)
        self.assertEqual(first_cpp.returncode, 0, first_cpp.stderr)
        self.assertEqual(
            (first_cpp.returncode, first_cpp.stdout, first_cpp.stderr),
            (second_cpp.returncode, second_cpp.stdout, second_cpp.stderr),
        )

        cpp_fail = workspace_dir / "practice" / "cpp fail"
        cpp_fail.mkdir(parents=True)
        (cpp_fail / "test.cpp").write_text("int main() { return 5; }\n", encoding="utf-8")
        self.assertEqual(_run_script("test.sh", [str(cpp_fail)], run_context).returncode, 5)

        cpp_syntax_error_kata = workspace_dir / "practice" / "cpp syntax err"
        cpp_syntax_error_kata.mkdir(parents=True)
        (cpp_syntax_error_kata / "test.cpp").write_text("syntax error ;;;\n", encoding="utf-8")
        self.assertNotEqual(
            _run_script("test.sh", [str(cpp_syntax_error_kata)], run_context).returncode, 0
        )

        c_test = workspace_dir / "practice" / "c_test_kata"
        c_test.mkdir(parents=True)
        (c_test / "test.c").write_text(
            '#include <stdio.h>\nint main(void) { puts("C_TEST_OK"); return 0; }\n',
            encoding="utf-8",
        )
        c_output = _run_script("test.sh", [str(c_test)], run_context)
        self.assertEqual(c_output.returncode, 0, c_output.stderr)
        self.assertEqual(c_output.stdout, "C_TEST_OK\n")
        self.assertEqual(os.listdir(run_context.temp_probe_dir), [])

    def _verify_test_polyglot_and_sql_cases(
        self, workspace_dir: Path, temp_probe_dir: Path
    ) -> None:
        mock_bin = workspace_dir / "mock_bin"
        _make_stub_executable(mock_bin, "java", '#!/usr/bin/env bash\nprintf \'JTEST:%s\\n\' "$1"\n')
        _make_stub_executable(
            mock_bin,
            "node",
            '#!/usr/bin/env bash\nif [ "${1:-}" = "--" ]; then shift; fi\nprintf \'JSTEST:%s\\n\' "$1"\n',
        )
        _make_stub_executable(mock_bin, "tsx", '#!/usr/bin/env bash\nprintf \'TSTEST:%s\\n\' "$1"\n')
        stub_context = ScriptRunContext(workspace_dir, temp_probe_dir, extra_bin_dir=mock_bin)
        plain_context = ScriptRunContext(workspace_dir, temp_probe_dir)

        java_dir = workspace_dir / "practice" / "자바 테스트"
        java_dir.mkdir(parents=True)
        (java_dir / "test.java").write_text("class Test {}\n", encoding="utf-8")
        first_java = _run_script("test.sh", [str(java_dir)], stub_context)
        second_java = _run_script("test.sh", [str(java_dir)], stub_context)
        self.assertEqual(first_java.returncode, 0)
        self.assertEqual(first_java.stdout, second_java.stdout)

        (workspace_dir / "@evil.java").write_text("class Evil {}\n", encoding="utf-8")
        at_java = _run_script("test.sh", ["@evil.java"], stub_context)
        self.assertEqual(at_java.returncode, 0, at_java.stderr)
        self.assertEqual(at_java.stdout, "JTEST:./@evil.java\n")

        ts_dir = workspace_dir / "practice" / "ts_test_kata"
        ts_dir.mkdir(parents=True)
        (ts_dir / "test.ts").write_text("console.log('ts');\n", encoding="utf-8")
        ts_output = _run_script("test.sh", [str(ts_dir)], stub_context)
        self.assertEqual(ts_output.returncode, 0)
        self.assertIn("test.ts", ts_output.stdout)

        js_dir = workspace_dir / "practice" / "mongo_js_test"
        js_dir.mkdir(parents=True)
        (js_dir / "test.js").write_text("console.log('ok');\n", encoding="utf-8")
        js_output = _run_script("test.sh", [str(js_dir)], stub_context)
        self.assertEqual(js_output.returncode, 0)
        self.assertIn("test.js", js_output.stdout)

        sh_dir = workspace_dir / "practice" / "sh_test_kata"
        sh_dir.mkdir(parents=True)
        (sh_dir / "test.sh").write_text("#!/usr/bin/env bash\necho SH_TEST_PASS\n", encoding="utf-8")
        sh_output = _run_script("test.sh", [str(sh_dir)], plain_context)
        self.assertEqual(sh_output.returncode, 0)
        self.assertEqual(sh_output.stdout, "SH_TEST_PASS\n")

        self._verify_test_sql_cases(workspace_dir, plain_context)

    def _verify_test_sql_cases(
        self, workspace_dir: Path, plain_context: ScriptRunContext
    ) -> None:
        sql_ok = workspace_dir / "practice" / "SQL 테스트"
        sql_ok.mkdir(parents=True)
        (sql_ok / "test.sql").write_text("explain select 1;\n", encoding="utf-8")
        first_sql = _run_script("test.sh", [str(sql_ok)], plain_context)
        second_sql = _run_script("test.sh", [str(sql_ok) + "/"], plain_context)
        self.assertEqual(first_sql.returncode, 0)
        self.assertEqual(first_sql.stdout, second_sql.stdout)
        self.assertNotIn("//test.sql", second_sql.stdout)

        sql_bad = workspace_dir / "practice" / "SQL 실패"
        sql_bad.mkdir(parents=True)
        (sql_bad / "test.sql").write_text("-- empty comment only\n/* SELECT 1; */\n", encoding="utf-8")
        bad_sql_run = _run_script("test.sh", [str(sql_bad)], plain_context)
        self.assertEqual(bad_sql_run.returncode, 1)
        self.assertTrue(bad_sql_run.stderr.strip())

        sql_boundary = workspace_dir / "practice" / "SQL 단어경계"
        sql_boundary.mkdir(parents=True)
        (sql_boundary / "test.sql").write_text(
            "SELECTOR = 1; UNSELECTED_COL = 2; UPDATED_AT = 3;\n", encoding="utf-8"
        )
        boundary_sql_run = _run_script("test.sh", [str(sql_boundary)], plain_context)
        self.assertEqual(boundary_sql_run.returncode, 1)
        self.assertTrue(boundary_sql_run.stderr.strip())

        for usage_args in ([], [""], [str(sql_ok), "extra"], ["--unknown-flag"]):
            self.assertEqual(_run_script("test.sh", usage_args, plain_context).returncode, 2)
        self.assertEqual(_run_script("test.sh", ["missing_xyz"], plain_context).returncode, 1)
        self.assertEqual(_run_script("test.sh", ["--help"], plain_context).returncode, 0)
        version_run = _run_script("test.sh", ["--version"], plain_context)
        self.assertEqual(version_run.returncode, 0)
        self.assertEqual(version_run.stdout, "test.sh 2.0.0\n")

    def test_test_sh_cpp_java_py_sql_and_zero_temp_leaks(self) -> None:
        """Verify test.sh dispatches all languages, rejects @argfile/word-boundary bugs, zero leaks."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            self._verify_test_cpp_and_c_cases(workspace_dir, run_context)
            self._verify_test_polyglot_and_sql_cases(workspace_dir, temp_probe_dir)
            self.assertEqual(os.listdir(temp_probe_dir), [])


class TestScriptsPropertyBased(unittest.TestCase):
    """Property-based idempotency and invariant tests with Hypothesis and stdlib fallback."""

    @_dual_property(
        strategies_factory=lambda: {
            "args": hypothesis_strategies.lists(
                hypothesis_strategies.text(alphabet=KEYWORD_ALPHABET, min_size=0, max_size=12),
                min_size=1,
                max_size=3,
            ).filter(lambda arg_list: arg_list not in (["-h"], ["--help"], ["-V"], ["--version"]))
        },
        fallback_generator=lambda random_generator: {
            "args": [
                _rand_keyword(random_generator, {"-h", "--help", "-V", "--version"})
                for _ in range(random_generator.randint(1, 3))
            ]
        },
        max_examples=30,
        seed=101,
    )
    def test_pbt_help_rejects_arbitrary_non_help_args(self, args: list[str]) -> None:
        """Property test: help.sh rejects arbitrary non-help/version args with exit code 2."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            first_run = _run_script("help.sh", args, run_context)
            second_run = _run_script("help.sh", args, run_context)
            self.assertEqual(first_run.returncode, 2)
            self.assertEqual(
                (first_run.returncode, first_run.stdout, first_run.stderr),
                (second_run.returncode, second_run.stdout, second_run.stderr),
            )
            self.assertEqual(os.listdir(temp_probe_dir), [])

    @_dual_property(
        strategies_factory=lambda: {
            "dir_name": _hyp_dir_name(),
            "keyword": _hyp_keyword({"-h", "--help", "-V", "--version", "--tree"}),
        },
        fallback_generator=lambda random_generator: {
            "dir_name": _rand_dir_name(random_generator),
            "keyword": _rand_keyword(
                random_generator, {"-h", "--help", "-V", "--version", "--tree"}
            ),
        },
        max_examples=30,
        seed=202,
    )
    def test_pbt_locate_fixed_string_and_idempotency(
        self, dir_name: str, keyword: str
    ) -> None:
        """Property test: locate.sh performs fixed-string lookup idempotently across random paths."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / dir_name
            kata_dir.mkdir(parents=True)
            (kata_dir / "note.txt").write_text(f"prefix {keyword} suffix\n", encoding="utf-8")

            query_args = ["--", keyword] if keyword.startswith("-") else [keyword]
            first_run = _run_script("locate.sh", query_args, run_context)
            second_run = _run_script("locate.sh", query_args, run_context)
            self.assertEqual(first_run.returncode, 0, f"failed for kw={keyword!r}: {first_run.stderr}")
            self.assertEqual(first_run.stdout, second_run.stdout)
            self.assertIn(keyword, first_run.stdout)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    @_dual_property(
        strategies_factory=lambda: {
            "dir_name": _hyp_dir_name(),
            "keyword": _hyp_keyword(
                {
                    "-h",
                    "--help",
                    "-V",
                    "--version",
                    "--status",
                    "--list",
                    "--verify",
                    "--export",
                    "--export-blog",
                }
            ),
        },
        fallback_generator=lambda random_generator: {
            "dir_name": _rand_dir_name(random_generator),
            "keyword": _rand_keyword(
                random_generator,
                {
                    "-h",
                    "--help",
                    "-V",
                    "--version",
                    "--status",
                    "--list",
                    "--verify",
                    "--export",
                    "--export-blog",
                },
            ),
        },
        max_examples=30,
        seed=303,
    )
    def test_pbt_snippets_fallback_fixed_string_and_idempotency(
        self, dir_name: str, keyword: str
    ) -> None:
        """Property test: snippets.sh offline fallback searches fixed strings idempotently."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / dir_name
            kata_dir.mkdir(parents=True)
            (kata_dir / "main.py").write_text(f"# token: {keyword}\n", encoding="utf-8")

            query_args = ["--", keyword] if keyword.startswith("-") else [keyword]
            first_run = _run_script("snippets.sh", query_args, run_context)
            second_run = _run_script("snippets.sh", query_args, run_context)
            self.assertEqual(first_run.returncode, 0, f"failed for kw={keyword!r}: {first_run.stderr}")
            self.assertEqual(first_run.stdout, second_run.stdout)
            self.assertIn(keyword, first_run.stdout)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    def _corrupt_kata_file(
        self,
        destination_path: Path,
        scenario: ResetMutationScenario,
    ) -> None:
        if scenario.mutation_kind == "overwrite":
            destination_path.write_bytes(scenario.corrupt_bytes)
        elif scenario.mutation_kind == "readonly":
            destination_path.write_bytes(scenario.corrupt_bytes)
            destination_path.chmod(0o444)
        elif scenario.mutation_kind == "symlink":
            if destination_path.exists() or destination_path.is_symlink():
                destination_path.unlink()
            os.symlink(str(scenario.sentinel_path), destination_path)
        elif scenario.mutation_kind == "delete" and (
            destination_path.exists() or destination_path.is_symlink()
        ):
            destination_path.unlink()

    def _populate_pbt_reset_katas(
        self,
        workspace_dir: Path,
        scenario: ResetMutationScenario,
    ) -> None:
        for dir_name in scenario.dir_names:
            kata_dir = workspace_dir / "practice" / dir_name
            skeleton_dir = kata_dir / ".skeleton"
            skeleton_dir.mkdir(parents=True, exist_ok=True)
            for file_name, payload in scenario.skeleton_payloads.items():
                (skeleton_dir / file_name).write_bytes(payload)
                self._corrupt_kata_file(kata_dir / file_name, scenario)

    def _assert_pbt_reset_restored(
        self,
        workspace_dir: Path,
        dir_names: list[str],
        skeleton_payloads: dict[str, bytes],
    ) -> None:
        for dir_name in dir_names:
            kata_dir = workspace_dir / "practice" / dir_name
            for file_name, payload in skeleton_payloads.items():
                destination_file = kata_dir / file_name
                self.assertFalse(destination_file.is_symlink())
                self.assertEqual(destination_file.read_bytes(), payload)
                self.assertEqual(stat.S_IMODE(destination_file.stat().st_mode), 0o644)

    @_dual_property(
        strategies_factory=lambda: {
            "dir_names": hypothesis_strategies.lists(
                _hyp_dir_name(), min_size=1, max_size=3, unique=True
            ),
            "skeleton_payloads": hypothesis_strategies.fixed_dictionaries(
                {
                    "main.py": hypothesis_strategies.binary(min_size=0, max_size=80),
                    "test.py": hypothesis_strategies.binary(min_size=0, max_size=80),
                    "main.sql": hypothesis_strategies.binary(min_size=0, max_size=80),
                }
            ),
            "mutation_kind": hypothesis_strategies.sampled_from(
                ["overwrite", "delete", "readonly", "symlink"]
            ),
            "corrupt_bytes": hypothesis_strategies.binary(min_size=0, max_size=60),
        },
        fallback_generator=lambda random_generator: {
            "dir_names": list(
                dict.fromkeys(
                    _rand_dir_name(random_generator)
                    for _ in range(random_generator.randint(1, 3))
                )
            ),
            "skeleton_payloads": {
                "main.py": random_generator.randbytes(random_generator.randint(0, 80)),
                "test.py": random_generator.randbytes(random_generator.randint(0, 80)),
                "main.sql": random_generator.randbytes(random_generator.randint(0, 80)),
            },
            "mutation_kind": random_generator.choice(
                ["overwrite", "delete", "readonly", "symlink"]
            ),
            "corrupt_bytes": random_generator.randbytes(random_generator.randint(0, 60)),
        },
        max_examples=30,
        seed=404,
    )
    def test_pbt_reset_idempotency_and_corruption_recovery(
        self,
        dir_names: list[str],
        skeleton_payloads: dict[str, bytes],
        mutation_kind: str,
        corrupt_bytes: bytes,
    ) -> None:
        """Property test: reset.sh recovers corrupted katas idempotently without clobbering sentinel."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            sentinel = workspace_dir / "sentinel.txt"
            sentinel.write_bytes(b"SENTINEL")
            scenario = ResetMutationScenario(
                dir_names=tuple(dir_names),
                skeleton_payloads=skeleton_payloads,
                mutation_kind=mutation_kind,
                corrupt_bytes=corrupt_bytes,
                sentinel_path=sentinel,
            )

            self._populate_pbt_reset_katas(workspace_dir, scenario)
            first_reset = _run_script("reset.sh", ["practice"], run_context)
            first_snapshot = _snapshot_tree(workspace_dir / "practice")
            second_reset = _run_script("reset.sh", ["practice"], run_context)
            second_snapshot = _snapshot_tree(workspace_dir / "practice")

            self.assertEqual(first_reset.returncode, 0, first_reset.stderr)
            self.assertEqual(second_reset.returncode, 0, second_reset.stderr)
            self.assertEqual(first_reset.stdout, second_reset.stdout)
            self.assertEqual(first_reset.stderr, second_reset.stderr)
            self.assertEqual(first_snapshot, second_snapshot, "reset(reset(x)) != reset(x)")
            self.assertEqual(sentinel.read_bytes(), b"SENTINEL")
            self._assert_pbt_reset_restored(workspace_dir, dir_names, skeleton_payloads)
            self.assertEqual(os.listdir(temp_probe_dir), [])

    @_dual_property(
        strategies_factory=lambda: {
            "dir_name": _hyp_dir_name(),
            "kind": hypothesis_strategies.sampled_from(["sql", "sql", "py"]),
            "payload": hypothesis_strategies.text(
                alphabet=KEYWORD_ALPHABET, min_size=1, max_size=40
            ),
            "exit_code": hypothesis_strategies.integers(min_value=0, max_value=125),
        },
        fallback_generator=lambda random_generator: {
            "dir_name": _rand_dir_name(random_generator),
            "kind": "py" if random_generator.random() < PYTHON_SAMPLE_PROBABILITY else "sql",
            "payload": _rand_keyword(random_generator, set()),
            "exit_code": random_generator.randint(0, 125),
        },
        max_examples=25,
        seed=505,
    )
    def test_pbt_run_sh_idempotency_and_exit_code(
        self, dir_name: str, kind: str, payload: str, exit_code: int
    ) -> None:
        """Property test: run.sh preserves stdout and exit codes idempotently."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / dir_name
            kata_dir.mkdir(parents=True)
            if kind == "sql":
                content = f"-- {payload}\nSELECT 1;\n"
                (kata_dir / "main.sql").write_text(content, encoding="utf-8")
                expected_exit_code = 0
                expected_stdout = content
                args = [str(kata_dir)]
            else:
                (kata_dir / "main.py").write_text(
                    "import sys\n"
                    "print(sys.argv[1])\n"
                    f"sys.exit({exit_code})\n",
                    encoding="utf-8",
                )
                expected_exit_code = exit_code
                expected_stdout = f"{payload}\n"
                args = [str(kata_dir), payload]

            first_run = _run_script("run.sh", args, run_context)
            second_run = _run_script("run.sh", args, run_context)
            self.assertEqual(first_run.returncode, expected_exit_code)
            self.assertEqual(first_run.stdout, expected_stdout)
            self.assertEqual(
                (first_run.returncode, first_run.stdout, first_run.stderr),
                (second_run.returncode, second_run.stdout, second_run.stderr),
            )
            self.assertEqual(os.listdir(temp_probe_dir), [])

    @_dual_property(
        strategies_factory=lambda: {
            "dir_name": _hyp_dir_name(),
            "mode": hypothesis_strategies.sampled_from(["sql_valid", "sql_invalid", "py"]),
            "keyword": hypothesis_strategies.sampled_from(
                ["SELECT", "select", "CREATE", "INSERT", "EXPLAIN", "Explain"]
            ),
            "exit_code": hypothesis_strategies.integers(min_value=0, max_value=125),
        },
        fallback_generator=lambda random_generator: {
            "dir_name": _rand_dir_name(random_generator),
            "mode": "py"
            if random_generator.random() < PYTHON_SAMPLE_PROBABILITY
            else random_generator.choice(["sql_valid", "sql_invalid"]),
            "keyword": random_generator.choice(
                ["SELECT", "select", "CREATE", "INSERT", "EXPLAIN", "Explain"]
            ),
            "exit_code": random_generator.randint(0, 125),
        },
        max_examples=25,
        seed=606,
    )
    def test_pbt_test_sh_idempotency_and_verdict(
        self, dir_name: str, mode: str, keyword: str, exit_code: int
    ) -> None:
        """Property test: test.sh reports deterministic verdicts across SQL and Python katas."""
        with tempfile.TemporaryDirectory() as temp_dir_name:
            workspace_dir = Path(temp_dir_name)
            temp_probe_dir = workspace_dir / "tmp_probe"
            temp_probe_dir.mkdir()
            run_context = ScriptRunContext(workspace_dir, temp_probe_dir)
            kata_dir = workspace_dir / "practice" / dir_name
            kata_dir.mkdir(parents=True)
            if mode == "sql_valid":
                (kata_dir / "test.sql").write_text(f"{keyword} 1;\n", encoding="utf-8")
                expected_exit_code = 0
            elif mode == "sql_invalid":
                (kata_dir / "test.sql").write_text(
                    "-- no ddl or dml here\n/* SELECT 1; */\n", encoding="utf-8"
                )
                expected_exit_code = 1
            else:
                (kata_dir / "test.py").write_text(
                    f"import sys\nsys.exit({exit_code})\n", encoding="utf-8"
                )
                expected_exit_code = exit_code

            first_run = _run_script("test.sh", [str(kata_dir)], run_context)
            second_run = _run_script("test.sh", [str(kata_dir)], run_context)
            self.assertEqual(first_run.returncode, expected_exit_code)
            self.assertEqual(
                (first_run.returncode, first_run.stdout, first_run.stderr),
                (second_run.returncode, second_run.stdout, second_run.stderr),
            )
            self.assertEqual(os.listdir(temp_probe_dir), [])


if __name__ == "__main__":
    sys.exit(unittest.main())
