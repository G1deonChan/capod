#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""CAPod Personal FOSS CI 静态与合规校验。

运行方式：
    python -B -X utf8 scripts/verify_personal_foss_ci.py

脚本只读取仓库与 Git 元数据，不修改任何文件。
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Iterable

try:
    import yaml
except ImportError:
    print("[FAIL] 缺少 PyYAML，请先安装：python -m pip install pyyaml")
    raise SystemExit(1)


ROOT = Path(__file__).resolve().parents[1]

WORKFLOW_REL = Path(".github/workflows/personal-foss-sync-release.yml")
README_REL = Path("README.personal-foss.md")
SCRIPT_REL = Path("scripts/verify_personal_foss_ci.py")
PERSONAL_FOSS_REL = Path("buildSrc/src/main/java/PersonalFoss.kt")
APP_BUILD_REL = Path("app/build.gradle.kts")
STRINGS_REL = Path("app/src/personalFoss/res/values/personal_strings.xml")
ENGLISH_STRINGS_REL = Path("app/src/main/res/values/strings.xml")
CHINESE_STRINGS_REL = Path("app/src/personalFoss/res/values-zh-rCN/strings.xml")
PROJECT_CONFIG_REL = Path("buildSrc/src/main/java/ProjectConfig.kt")
VERSIONS_REL = Path("buildSrc/src/main/java/Versions.kt")
WRAPPER_REL = Path("gradle/wrapper/gradle-wrapper.properties")
ROOT_BUILD_REL = Path("build.gradle.kts")
BUILD_SRC_BUILD_REL = Path("buildSrc/build.gradle.kts")

WORKFLOW_POSIX = WORKFLOW_REL.as_posix()
README_POSIX = README_REL.as_posix()
SCRIPT_POSIX = SCRIPT_REL.as_posix()

MAIN_SHA = "da103053cc0d239cfcb0ba1332f804d5446a498d"
STAGE1_SHA = "10911c122b7b5d0fc66959ebe7c306439d16d547"
APP_ID = "eu.darken.capod.foss.personal"
APP_NAME = "CAPod Personal"
UNIT_TASK = ":app:testFossDebugUnitTest"
RELEASE_TASK = ":app:assembleFossRelease"
APK_PATTERN = "eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk"
SIGNING_ENV = [
    "CAPOD_KEYSTORE_PATH",
    "CAPOD_KEYSTORE_PASSWORD",
    "CAPOD_KEY_ALIAS",
    "CAPOD_KEY_PASSWORD",
]
SECRETS = [
    "CAPOD_KEYSTORE_BASE64",
    "CAPOD_KEYSTORE_PASSWORD",
    "CAPOD_KEY_ALIAS",
    "CAPOD_KEY_PASSWORD",
]


class Report:
    def __init__(self) -> None:
        self.passed = 0
        self.failures: list[str] = []

    def check(self, condition: bool, label: str, detail: str = "") -> None:
        if condition:
            self.passed += 1
            print(f"[PASS] {label}")
            return
        message = f"{label}：{detail}" if detail else label
        self.failures.append(message)
        print(f"[FAIL] {message}")

    def finish(self) -> int:
        print()
        print(f"检查通过：{self.passed} 项；失败：{len(self.failures)} 项")
        if self.failures:
            print("失败列表：")
            for failure in self.failures:
                print(f"  - {failure}")
            return 1
        print("ALL CHECKS PASSED")
        return 0


def run_git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    command = [
        "git",
        "-c",
        f"safe.directory={ROOT.as_posix()}",
        "-c",
        "core.quotepath=false",
        *args,
    ]
    result = subprocess.run(
        command,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} 失败（{result.returncode}）：{result.stderr.strip()}"
        )
    return result


def read_text(rel: Path) -> str:
    path = ROOT / rel
    if not path.is_file():
        raise FileNotFoundError(str(rel))
    return path.read_text(encoding="utf-8", errors="replace")


def get_on(workflow: dict[str, Any]) -> Any:
    if "on" in workflow:
        return workflow["on"]
    # PyYAML follows YAML 1.1 and parses the unquoted key `on` as True.
    return workflow.get(True)


def iter_steps(workflow: dict[str, Any]) -> Iterable[dict[str, Any]]:
    jobs = workflow.get("jobs") or {}
    if not isinstance(jobs, dict):
        return
    for job in jobs.values():
        if not isinstance(job, dict):
            continue
        steps = job.get("steps") or []
        if not isinstance(steps, list):
            continue
        for step in steps:
            if isinstance(step, dict):
                yield step


def find_step(workflow: dict[str, Any], step_id: str) -> dict[str, Any] | None:
    for step in iter_steps(workflow):
        if step.get("id") == step_id:
            return step
    return None


def find_upload_step(
    workflow: dict[str, Any], name_part: str
) -> dict[str, Any] | None:
    for step in iter_steps(workflow):
        if not str(step.get("uses", "")).startswith("actions/upload-artifact@v4"):
            continue
        with_ = step.get("with") or {}
        if name_part in str(with_.get("name", "")):
            return step
    return None


def step_run(step: dict[str, Any] | None) -> str:
    if not step:
        return ""
    return str(step.get("run", ""))


def load_workflow(report: Report) -> tuple[dict[str, Any] | None, str]:
    try:
        text = read_text(WORKFLOW_REL)
    except FileNotFoundError:
        report.check(False, "工作流文件存在", str(WORKFLOW_REL))
        return None, ""
    try:
        workflow = yaml.safe_load(text)
    except yaml.YAMLError as error:
        report.check(False, "工作流 YAML 合法", str(error))
        return None, text
    if not isinstance(workflow, dict):
        report.check(False, "工作流 YAML 根节点为映射", type(workflow).__name__)
        return None, text
    report.check(True, "工作流 YAML 合法")
    return workflow, text


def check_workflow_structure(report: Report, workflow: dict[str, Any], text: str) -> None:
    on = get_on(workflow)
    report.check(isinstance(on, dict), "工作流包含 on 触发器")
    if not isinstance(on, dict):
        return

    schedule = on.get("schedule")
    schedule_ok = isinstance(schedule, list) and any(
        isinstance(entry, dict) and str(entry.get("cron", "")) == "0 2 * * *"
        for entry in schedule
    )
    report.check(schedule_ok, "schedule 每日 02:00 UTC 触发")

    dispatch = on.get("workflow_dispatch")
    inputs = dispatch.get("inputs") if isinstance(dispatch, dict) else None
    expected_inputs = {
        "sync_upstream": True,
        "publish_release": True,
        "force_release": False,
    }
    inputs_ok = isinstance(inputs, dict)
    if inputs_ok:
        for name, default in expected_inputs.items():
            entry = inputs.get(name)
            if not isinstance(entry, dict):
                inputs_ok = False
                continue
            inputs_ok = inputs_ok and entry.get("default") is default
    report.check(inputs_ok, "workflow_dispatch 包含 3 个布尔输入及默认值")

    push = on.get("push")
    branches = push.get("branches") if isinstance(push, dict) else None
    if isinstance(branches, str):
        branches = [branches]
    report.check(
        isinstance(branches, list) and "personal-foss" in branches,
        "push 只校验 personal-foss 分支",
    )

    concurrency = workflow.get("concurrency")
    concurrency_ok = (
        isinstance(concurrency, dict)
        and "group" in concurrency
        and concurrency.get("cancel-in-progress") is False
    )
    report.check(concurrency_ok, "concurrency 防止并发推送冲突")

    permissions = workflow.get("permissions")
    report.check(
        isinstance(permissions, dict) and permissions.get("contents") == "write",
        "permissions.contents 为 write",
    )

    checkout = next(
        (
            step
            for step in iter_steps(workflow)
            if str(step.get("uses", "")).startswith("actions/checkout@v4")
        ),
        None,
    )
    report.check(checkout is not None, "使用 actions/checkout@v4")
    if checkout:
        with_ = checkout.get("with") or {}
        report.check(str(with_.get("fetch-depth")) == "0", "checkout fetch-depth 为 0")
        report.check(with_.get("ref") == "personal-foss", "checkout ref 为 personal-foss")
        token = str(with_.get("token", ""))
        report.check(
            "CAPOD_SYNC_TOKEN" in token and "GITHUB_TOKEN" in token,
            "checkout token 优先 CAPOD_SYNC_TOKEN 并回退 GITHUB_TOKEN",
        )

    setup_java = next(
        (
            step
            for step in iter_steps(workflow)
            if str(step.get("uses", "")).startswith("actions/setup-java@")
        ),
        None,
    )
    report.check(
        setup_java is not None
        and str(setup_java.get("uses")) == "actions/setup-java@v5",
        "使用 actions/setup-java@v5",
        str(setup_java.get("uses")) if setup_java else "缺失",
    )

    setup_gradle = next(
        (
            step
            for step in iter_steps(workflow)
            if str(step.get("uses", "")).startswith("gradle/actions/setup-gradle@")
        ),
        None,
    )
    report.check(
        setup_gradle is not None
        and str(setup_gradle.get("uses")) == "gradle/actions/setup-gradle@v5",
        "使用 gradle/actions/setup-gradle@v5",
        str(setup_gradle.get("uses")) if setup_gradle else "缺失",
    )

    mirror = find_step(workflow, "robolectric_mirror")
    report.check(mirror is not None, "存在 Robolectric Maven Central 镜像配置步骤")
    if mirror:
        run = step_run(mirror)
        report.check(
            "curl" in run
            and "https://maven-central.storage-download.googleapis.com/maven2" in run,
            "镜像步骤使用 curl 探测 Google Maven Central 镜像",
        )
        report.check(
            "android-all-instrumented/13-robolectric-9030017-i7" in run,
            "镜像探测覆盖云端失败的 Robolectric 坐标",
        )
        report.check(
            "init.d" in run
            and "capod-personal-robolectric-mirror.gradle" in run
            and "robolectric.dependency.repo.url" in run
            and "tasks.withType(Test).configureEach" in run,
            "镜像可达时写入 Gradle init 脚本并设置 Robolectric 仓库",
        )
        report.check(
            "::warning::" in run,
            "镜像不可达时仅警告并回退",
        )

    restore = find_step(workflow, "robolectric_cache_restore")
    report.check(restore is not None, "存在 Robolectric jar 缓存恢复步骤")
    if restore:
        report.check(
            str(restore.get("uses", "")) == "actions/cache/restore@v4",
            "Robolectric 缓存使用 actions/cache/restore@v4",
        )
        with_ = restore.get("with") or {}
        report.check(
            str(with_.get("path", "")) == "~/.m2/repository/org/robolectric",
            "Robolectric 缓存恢复路径正确",
        )
        key = str(with_.get("key", ""))
        restore_keys = str(with_.get("restore-keys", ""))
        report.check(
            "${{ runner.os }}-capod-robolectric-" in key
            and "${{ runner.os }}-capod-robolectric-" in restore_keys,
            "Robolectric 缓存按 runner.os 前缀恢复",
        )

    list_restored = find_step(workflow, "robolectric_cache_list")
    report.check(list_restored is not None, "测试前记录已恢复的 Robolectric jar 清单")
    if list_restored:
        report.check(
            "robolectric-jars-restored.txt" in step_run(list_restored),
            "测试前记录已恢复 jar 清单",
        )

    new_jars = find_step(workflow, "robolectric_new_jars")
    report.check(new_jars is not None, "测试后检测新增 Robolectric jar")
    if new_jars:
        run = step_run(new_jars)
        report.check(
            "comm -13" in run and "ROBOLECTRIC_JARS_ADDED" in run,
            "仅统计本次新增的 Robolectric jar",
        )

    save = find_step(workflow, "robolectric_cache_save")
    report.check(save is not None, "存在 Robolectric jar 缓存保存步骤")
    if save:
        report.check(
            str(save.get("uses", "")) == "actions/cache/save@v4",
            "Robolectric 缓存使用 actions/cache/save@v4",
        )
        with_ = save.get("with") or {}
        report.check(
            str(with_.get("path", "")) == "~/.m2/repository/org/robolectric",
            "Robolectric 缓存保存路径正确",
        )
        save_if = str(save.get("if", ""))
        report.check(
            "always()" in save_if
            and "SKIP_RUN" in save_if
            and "ROBOLECTRIC_JARS_ADDED != '0'" in save_if,
            "Robolectric 缓存仅在测试后新增 jar 时保存",
        )

    step_ids = {
        step.get("id"): index
        for index, step in enumerate(iter_steps(workflow))
        if step.get("id")
    }
    order = [
        "robolectric_mirror",
        "robolectric_cache_restore",
        "robolectric_cache_list",
        "unit_tests",
        "robolectric_new_jars",
        "robolectric_cache_save",
    ]
    order_ok = all(step_ids.get(step_id, -1) >= 0 for step_id in order) and all(
        step_ids[order[index]] < step_ids[order[index + 1]]
        for index in range(len(order) - 1)
    )
    report.check(
        order_ok,
        "Robolectric 步骤顺序正确（镜像/恢复 → 测试 → 增量保存）",
    )

    run_text = "\n".join(step_run(step) for step in iter_steps(workflow))
    workflow_text = text

    report.check("git fetch upstream main" in run_text, "上游 fetch main")
    report.check(
        "git merge-base --is-ancestor" in run_text,
        "使用 merge-base --is-ancestor 判断上游是否已合入",
    )
    report.check(
        "git merge --no-edit upstream/main" in run_text,
        "使用 git merge --no-edit 合并上游",
    )
    report.check(
        "upstream/main:main" in run_text and "git push origin" in run_text,
        "fast-forward origin/main",
    )
    report.check("CAPOD_SYNC_TOKEN" in run_text, "同步失败提示 CAPOD_SYNC_TOKEN")
    report.check("merge-conflict.log" in run_text, "冲突日志写入 merge-conflict.log")
    report.check("git status" in run_text, "冲突日志包含 git status")
    report.check("--diff-filter=U" in run_text, "冲突日志包含冲突文件列表")
    report.check("git diff" in run_text, "冲突日志包含完整冲突 diff")
    report.check("git log --oneline" in run_text, "冲突日志包含上游提交列表")
    report.check("git merge --abort" in run_text, "冲突后执行 git merge --abort")
    report.check("unit-test.log" in run_text, "单元测试日志写入 unit-test.log")
    report.check(
        ":app:testFossDebugUnitTest" in run_text,
        "运行 :app:testFossDebugUnitTest",
    )
    report.check("--stacktrace" in run_text, "测试与构建带 --stacktrace")
    report.check(
        "tee" in run_text,
        "测试/构建日志通过 tee 留存",
    )
    report.check(
        "base64 --decode" in run_text or "base64 -d" in run_text,
        "Base64 解码 keystore",
    )
    report.check("chmod 600" in run_text, "keystore 权限 600")
    report.check(
        "CAPOD_KEYSTORE_PATH" in run_text and "RUNNER_TEMP" in run_text,
        "keystore 绝对路径传入 CAPOD_KEYSTORE_PATH",
    )
    report.check("aapt2 dump badging" in run_text, "aapt2 dump badging 校验包名/应用名")
    report.check(
        "aapt2 dump permissions" in run_text,
        "aapt2 dump permissions 校验权限",
    )
    report.check(
        "com.android.vending.BILLING" in run_text,
        "显式检查 BILLING 权限",
    )
    report.check(
        "apksigner verify --verbose --print-certs" in run_text,
        "apksigner 严格验签",
    )
    report.check("sha256sum" in run_text and ".sha256" in run_text, "生成 .sha256")
    report.check(
        "find " in run_text
        and "FOSS-RELEASE.apk" in run_text
        and ("!= 1" in run_text or "-ne 1" in run_text),
        "严格校验唯一 APK 匹配",
    )
    report.check(
        "build-tools/36.0.0" in run_text and "build-tools/36." in run_text,
        "探测 build-tools 36.*（优先 36.0.0）",
    )
    report.check(
        "gh release create" in run_text,
        "使用 gh release create 发布",
    )
    report.check("personal-v" in run_text, "Release Tag 使用 personal-v 前缀")
    report.check(
        "--notes-file" in run_text,
        "Release 使用中文 Notes 文件",
    )
    report.check(
        "GPL-3.0" in run_text and "d4rken" in run_text and "源码" in run_text,
        "Release Notes 包含 GPL-3.0、d4rken 与源码声明",
    )
    report.check(
        "https://github.com/G1deonChan/capod" in run_text
        and "https://github.com/d4rken-org/capod" in run_text,
        "Release Notes 包含 Fork 与上游源码链接",
    )
    report.check(
        workflow_text.count("GITHUB_STEP_SUMMARY") >= 3,
        "多个关键阶段写入 GITHUB_STEP_SUMMARY",
    )
    report.check(
        workflow_text.count("if: failure()") >= 2,
        "冲突与测试失败使用 if: failure()",
    )

    merge_upload = find_upload_step(workflow, "capod-merge-conflict")
    report.check(merge_upload is not None, "冲突日志使用 upload-artifact 上传")
    if merge_upload:
        with_ = merge_upload.get("with") or {}
        report.check(
            "merge-conflict.log" in str(with_.get("path", "")),
            "冲突 Artifact 路径正确",
        )
        report.check(
            str(with_.get("retention-days")) == "30",
            "冲突 Artifact 保留 30 天",
        )
        report.check(
            "failure()" in str(merge_upload.get("if", "")),
            "冲突 Artifact 使用 if: failure()",
        )

    test_upload = find_upload_step(workflow, "capod-unit-test-failure")
    report.check(test_upload is not None, "测试失败报告使用 upload-artifact 上传")
    if test_upload:
        with_ = test_upload.get("with") or {}
        path = str(with_.get("path", ""))
        report.check(
            "app/build/reports/tests/" in path
            and "app/build/test-results/" in path
            and "capod-ci-logs" in path,
            "测试失败 Artifact 包含报告与日志",
        )
        report.check(
            "failure()" in str(test_upload.get("if", "")),
            "测试失败 Artifact 使用 if: failure()",
        )

    fallback_upload = find_upload_step(workflow, "capod-ci-failure")
    report.check(fallback_upload is not None, "存在兜底失败日志 Artifact 上传步骤")
    if fallback_upload:
        with_ = fallback_upload.get("with") or {}
        report.check(
            str(with_.get("name", "")) == "capod-ci-failure-${{ github.run_id }}",
            "兜底失败日志 Artifact 名称正确",
        )
        report.check(
            str(with_.get("path", "")) == "${{ runner.temp }}/capod-ci-logs/",
            "兜底失败日志 Artifact 路径正确",
        )
        report.check(
            str(with_.get("retention-days")) == "14",
            "兜底失败日志 Artifact 保留 14 天",
        )
        fallback_if = str(fallback_upload.get("if", ""))
        report.check(
            "failure()" in fallback_if
            and "steps.merge_upstream.outcome != 'failure'" in fallback_if
            and "steps.unit_tests.outcome != 'failure'" in fallback_if,
            "兜底失败日志排除合并冲突与单元测试失败",
        )

    signing = find_step(workflow, "signing")
    report.check(signing is not None, "存在签名 Secrets 校验步骤")
    if signing:
        run = step_run(signing)
        report.check(
            all(name in run for name in SECRETS),
            "签名校验覆盖 4 个必需 Secrets",
        )
        report.check(
            "SIGNING_ENABLED" in run
            and "PUBLISH_RELEASE" in run
            and "::error" in run,
            "发布模式缺签名 Secret 时立即失败",
        )
        report.check(
            "unsigned" in run.lower() or "未签名" in run,
            "非发布验证模式允许 unsigned 构建",
        )

    keystore = find_step(workflow, "keystore")
    report.check(keystore is not None, "存在 keystore 解码步骤")
    if keystore:
        run = step_run(keystore)
        report.check(
            "base64" in run
            and "capod-personal.jks" in run
            and "chmod 600" in run
            and "CAPOD_KEYSTORE_PATH" in run,
            "keystore 解码、chmod 600 并传入路径",
        )

    build = find_step(workflow, "build")
    report.check(build is not None, "存在 Release 构建步骤")
    if build:
        run = step_run(build)
        report.check(
            ":app:assembleFossRelease" in run
            and "--stacktrace" in run
            and "tee" in run
            and "release-build.log" in run,
            "构建 :app:assembleFossRelease 并留存日志",
        )

    verify = find_step(workflow, "verify")
    report.check(verify is not None, "存在 APK 产物核验步骤")
    if verify:
        run = step_run(verify)
        report.check(
            "aapt2 dump badging" in run and "aapt2 dump permissions" in run,
            "核验步骤包含 aapt2 badging/permissions",
        )
        report.check(
            "com.android.vending.BILLING" in run,
            "核验步骤拒绝 BILLING 权限",
        )
        report.check(
            "apksigner verify --verbose --print-certs" in run,
            "核验步骤包含严格验签",
        )
        report.check(
            "sha256sum" in run and ".sha256" in run,
            "核验步骤生成 .sha256",
        )

    release = find_step(workflow, "release")
    report.check(release is not None, "存在 GitHub Release 发布步骤")
    if release:
        run = step_run(release)
        report.check(
            "gh release create" in run
            and '--repo "${GITHUB_REPOSITORY}"' in run
            and "personal-v" in text
            and "--notes-file" in run,
            "发布步骤显式指向当前 Fork 仓库、创建唯一 Tag 并上传 Notes",
        )
        report.check(
            "GPL-3.0" in run and "d4rken" in run and "源码" in run,
            "发布步骤生成合规中文 Notes",
        )

    cleanup = next(
        (
            step
            for step in iter_steps(workflow)
            if "always()" in str(step.get("if", ""))
            and "rm -f" in step_run(step)
            and "capod-personal.jks" in step_run(step)
        ),
        None,
    )
    report.check(cleanup is not None, "存在 if: always() 清理步骤")
    if cleanup:
        run = step_run(cleanup)
        report.check(
            "rm -f" in run and "capod-personal.jks" in run,
            "if: always() 强制删除临时 keystore",
        )


def check_sources(report: Report, workflow_text: str) -> None:
    try:
        personal_foss = read_text(PERSONAL_FOSS_REL)
        app_build = read_text(APP_BUILD_REL)
        strings = read_text(STRINGS_REL)
        project_config = read_text(PROJECT_CONFIG_REL)
        versions = read_text(VERSIONS_REL)
        wrapper = read_text(WRAPPER_REL)
        root_build = read_text(ROOT_BUILD_REL)
        build_src_build = read_text(BUILD_SRC_BUILD_REL)
        readme = read_text(README_REL)
    except FileNotFoundError as error:
        report.check(False, "读取契约源文件", str(error))
        return

    app_id_match = re.search(
        r'const val PERSONAL_FOSS_APP_ID\s*=\s*"([^"]+)"', personal_foss
    )
    source_app_id = app_id_match.group(1) if app_id_match else ""
    report.check(
        source_app_id == APP_ID,
        "PersonalFoss.kt 的 Application ID 与契约一致",
        source_app_id,
    )

    keys_match = re.search(
        r"val keys\s*=\s*listOf\((.*?)\)", personal_foss, re.DOTALL
    )
    source_keys = (
        re.findall(r'"([^"]+)"', keys_match.group(1)) if keys_match else []
    )
    report.check(
        source_keys == SIGNING_ENV,
        "PersonalFoss.kt 的 4 个签名环境变量与契约一致",
        ", ".join(source_keys),
    )
    report.check(
        "environmentVariable" in personal_foss
        and "keystore.isAbsolute" in personal_foss
        and "keystore.canRead()" in personal_foss,
        "PersonalFoss.kt 校验绝对路径与可读性",
    )

    app_name_match = re.search(
        r'<string name="app_name">([^<]+)</string>', strings
    )
    source_app_name = app_name_match.group(1) if app_name_match else ""
    report.check(
        source_app_name == APP_NAME,
        "personal_strings.xml 的应用名与契约一致",
        source_app_name,
    )

    report.check(
        'create("foss")' in app_build,
        "app/build.gradle.kts 定义 foss flavor",
    )
    report.check(
        "applicationId = PERSONAL_FOSS_APP_ID" in app_build,
        "foss flavor 使用 PERSONAL_FOSS_APP_ID",
    )
    report.check(
        'signingConfig = signingConfigs.findByName("releasePersonalFoss")'
        in app_build,
        "foss release 使用 releasePersonalFoss 签名配置",
    )
    report.check(
        "val outputFileName = "
        '"${packageName.get()}-v${element.versionName}-${element.versionCode}-'
        '$formattedVariantName.apk"'
        in app_build,
        "APK 命名规则与契约一致",
    )
    report.check(
        'replace(Regex("([a-z])([A-Z])"), "$1-$2")' in app_build
        and ".uppercase()" in app_build,
        "fossRelease 变体名格式化为 FOSS-RELEASE",
    )
    report.check(
        "release {" in app_build,
        "app/build.gradle.kts 定义 release build type",
    )
    report.check(
        "JavaVersion.VERSION_17" in app_build and 'jvmTarget = "17"' in app_build,
        "Java/Kotlin target 为 17",
    )

    report.check(
        "val minSdk = 26" in project_config
        and "val compileSdk = 36" in project_config
        and "val targetSdk = 36" in project_config,
        "ProjectConfig 的 minSdk/compileSdk/targetSdk 与契约一致",
    )
    report.check(
        'const val core = "2.2.10"' in versions,
        "Kotlin 版本为 2.2.10",
    )
    report.check(
        "gradle-9.3.1-bin.zip" in wrapper,
        "Gradle wrapper 为 9.3.1",
    )
    report.check(
        "com.android.tools.build:gradle:9.1.0" in root_build
        or "com.android.tools.build:gradle:9.1.0" in build_src_build,
        "AGP 版本为 9.1.0",
    )

    for term in (APP_ID, APP_NAME, UNIT_TASK, RELEASE_TASK, APK_PATTERN):
        report.check(term in workflow_text, f"工作流包含契约值：{term}")
    for name in SIGNING_ENV:
        report.check(name in workflow_text, f"工作流包含签名变量：{name}")
    for name in SECRETS:
        report.check(name in workflow_text, f"工作流包含 Secret：{name}")

    required_readme_terms = {
        "项目概述": "项目概述",
        "官方差异": "与官方版的差异",
        "GPL-3.0": "GPL-3.0",
        "非 GPL 隔离": "非 GPL",
        "第三方许可": "第三方许可",
        "d4rken 版权": "d4rken",
        "keytool": "keytool",
        "离线备份": "离线备份",
        "同机共存": "同机共存",
        "AirPods Pro 3": "AirPods Pro 3",
        "验收清单": "验收清单",
        "默认分支": "默认分支",
        "合并冲突": "合并冲突",
        "Artifact": "Artifact",
        "unit-test.log": "unit-test.log",
        "merge-conflict.log": "merge-conflict.log",
        "aapt2": "aapt2",
        "apksigner": "apksigner",
        "BILLING": "BILLING",
        "CAPOD_SYNC_TOKEN": "CAPOD_SYNC_TOKEN",
        "Robolectric 镜像": "maven-central.storage-download.googleapis.com",
        "Robolectric 缓存": "~/.m2/repository/org/robolectric",
        "兜底日志 Artifact": "capod-ci-failure",
        "setup-java v5": "actions/setup-java@v5",
        "setup-gradle v5": "gradle/actions/setup-gradle@v5",
        "APK 模式": APK_PATTERN,
        "Application ID": APP_ID,
        "应用名": APP_NAME,
        "单元测试任务": UNIT_TASK,
        "Release 任务": RELEASE_TASK,
        "main 基线": MAIN_SHA,
        "阶段 1 基线": STAGE1_SHA,
    }
    missing = [
        label for label, term in required_readme_terms.items() if term not in readme
    ]
    report.check(not missing, "README 关键章节与契约信息完整", ", ".join(missing))
    for name in SIGNING_ENV:
        report.check(name in readme, f"README 包含签名变量：{name}")
    for name in SECRETS:
        report.check(name in readme, f"README 包含 Secret：{name}")

    for term in ("9.3.1", "9.1.0", "2.2.10", "36.0.0"):
        report.check(term in readme, f"README 记录构建版本：{term}")
    report.check(
        "compileSdk" in readme and "targetSdk" in readme and "minSdk" in readme,
        "README 记录 SDK 契约",
    )



FORMAT_TOKEN = re.compile(
    r"%(?:%|(?:\d+\$)?[-#+ 0,(<]*\d*(?:\.\d+)?(?:[tT][A-Za-z]|[A-Za-z]))"
)


def check_personal_translation(report: Report) -> None:
    try:
        chinese_text = read_text(CHINESE_STRINGS_REL)
        chinese_root = ET.fromstring(chinese_text)
        english = {}
        for source in (ENGLISH_STRINGS_REL, STRINGS_REL):
            english.update(
                (entry.attrib["name"], entry)
                for entry in ET.fromstring(read_text(source))
                if entry.tag in {"string", "plurals"}
            )
    except (FileNotFoundError, ET.ParseError, KeyError) as error:
        report.check(False, "个人简体中文与英文资源是有效 XML", str(error))
        return

    report.check(
        chinese_root.tag == "resources"
        and "<!-- SPDX-License-Identifier: GPL-3.0-only -->" in chinese_text.splitlines()[:3],
        "原创简体中文 XML 带 GPL-3.0-only SPDX 文件头",
    )
    expected = {name: entry for name, entry in english.items() if entry.get("translatable") != "false"}
    chinese = {entry.get("name"): entry for entry in chinese_root}
    missing = sorted(expected.keys() - chinese.keys())
    extra = sorted(str(name) for name in chinese.keys() - expected.keys())
    report.check(
        not missing and not extra and len(chinese) == len(chinese_root),
        "简体中文覆盖全部可翻译 string 和 plurals，无额外或重复资源",
        f"缺失 {missing}；额外 {extra}",
    )

    invalid = []
    for name, source in expected.items():
        entry = chinese.get(name)
        if entry is None:
            continue
        reference = source
        target = entry
        if entry.tag != source.tag:
            invalid.append(name)
            continue
        if source.tag == "plurals":
            reference = source.find("item[@quantity='other']")
            target = entry.find("item[@quantity='other']")
            if len(entry) != 1 or reference is None or target is None:
                invalid.append(name)
                continue

        original = "".join(reference.itertext())
        translated = "".join(target.itertext())
        if (
            not translated.strip()
            or FORMAT_TOKEN.findall(translated) != FORMAT_TOKEN.findall(original)
            or "%" in FORMAT_TOKEN.sub("", translated)
            or re.findall(r"\\[nrt]", translated) != re.findall(r"\\[nrt]", original)
            or target.get("formatted") != reference.get("formatted")
        ):
            invalid.append(name)

    report.check(
        not invalid,
        "简体中文格式化参数、转义换行与英文一致，复数使用 other",
        ", ".join(invalid),
    )
    report.check(
        chinese_root.findtext("string[@name='app_name']") == APP_NAME,
        "简体中文应用名仍为 CAPod Personal",
    )
    app_build = read_text(APP_BUILD_REL)
    locale_filters = re.findall(r'localeFilters\.addAll\(([^)]*)\)', app_build)
    report.check(
        len(locale_filters) == 1 and set(re.findall(r'"([^"]+)"', locale_filters[0])) == {"en", "zh-rCN"},
        "FOSS Locale 筛选保留 en 和 zh-rCN",
    )


def is_excluded_upstream_asset(rel: Path) -> bool:
    # Secret scanning uses names for these assets, without opening their contents.
    if rel.parts[:2] == ("app", "src") and rel.parts[2:3] != ("personalFoss",):
        if any(part.startswith("values-zh") for part in rel.parts):
            return True
        if len(rel.parts) > 5 and rel.parts[3] == "res":
            if rel.parts[4].startswith(("drawable", "mipmap")):
                return True
    return rel.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico", ".mp4", ".webm"}


def is_placeholder(value: str) -> bool:
    value = value.strip()
    if not value:
        return True
    if value.startswith("${{") or value.startswith("$") or value.startswith("<"):
        return True
    if value[0:1] in {"'", '"'}:
        inner = value[1:]
        if not inner or inner.startswith(("$", "<", "...")):
            return True
    lowered = value.lower()
    return lowered.startswith(
        ("your", "replace", "changeme", "example", "xxx", "todo", "...")
    )


def scan_secrets(report: Report) -> None:
    forbidden_ext = {".jks", ".keystore", ".p12", ".pfx", ".pkcs12", ".pem", ".key"}
    tracked = run_git("ls-files", check=False).stdout.splitlines()
    tracked_hits = [
        path for path in tracked if Path(path).suffix.lower() in forbidden_ext
    ]
    report.check(
        not tracked_hits,
        "Git 跟踪文件中没有密钥库或私钥文件",
        ", ".join(tracked_hits),
    )

    skip_dirs = {
        ".git",
        ".gradle",
        ".idea",
        ".kotlin",
        ".pi",
        "build",
        "node_modules",
        "__pycache__",
        ".venv",
        "venv",
    }
    extension_hits: list[str] = []
    content_hits: list[str] = []
    scanned = 0
    content_patterns = [
        (r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----", "私钥块"),
        (r"\bgh[pousr]_[A-Za-z0-9]{30,}\b", "GitHub PAT"),
        (r"\bgithub_pat_[A-Za-z0-9_]{20,}\b", "GitHub fine-grained PAT"),
        (r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b", "Slack token"),
        (r"\bAKIA[0-9A-Z]{16}\b", "AWS access key"),
    ]
    assignment = re.compile(
        r"(?im)^\s*(?:export\s+)?"
        r"(CAPOD_KEYSTORE_PASSWORD|CAPOD_KEY_PASSWORD|CAPOD_KEYSTORE_BASE64|CAPOD_SYNC_TOKEN)"
        r"\s*[:=]\s*(.*)$"
    )

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [name for name in dirnames if name not in skip_dirs]
        for filename in filenames:
            path = Path(dirpath) / filename
            try:
                rel = path.relative_to(ROOT)
            except ValueError:
                continue
            if rel.as_posix() == SCRIPT_POSIX:
                continue
            if path.suffix.lower() in forbidden_ext:
                extension_hits.append(str(rel))
                continue
            try:
                if is_excluded_upstream_asset(rel) or path.stat().st_size > 1_500_000:
                    continue
                data = path.read_bytes()
            except OSError:
                continue
            if b"\0" in data[:8192]:
                continue
            text = data.decode("utf-8", errors="replace")
            scanned += 1
            for pattern, label in content_patterns:
                if re.search(pattern, text):
                    content_hits.append(f"{rel}（{label}）")
            for match in assignment.finditer(text):
                value = match.group(2)
                if not is_placeholder(value):
                    content_hits.append(f"{rel}（{match.group(1)} 明文赋值）")

    report.check(
        not extension_hits,
        "工作区没有密钥库或私钥文件",
        ", ".join(extension_hits),
    )
    report.check(
        not content_hits,
        f"扫描 {scanned} 个文本文件未发现明文密钥",
        "; ".join(content_hits),
    )


def check_git_state(report: Report) -> None:
    main = run_git("rev-parse", "--verify", "main^{commit}", check=False)
    report.check(
        main.returncode == 0 and main.stdout.strip() == MAIN_SHA,
        "main 分支仍为上游基线",
        main.stdout.strip() or main.stderr.strip(),
    )

    stage1 = run_git(
        "rev-parse", "--verify", f"{STAGE1_SHA}^{{commit}}", check=False
    )
    report.check(
        stage1.returncode == 0 and stage1.stdout.strip() == STAGE1_SHA,
        "阶段 1 提交存在",
        stage1.stdout.strip() or stage1.stderr.strip(),
    )

    branch = run_git("rev-parse", "--abbrev-ref", "HEAD", check=False).stdout.strip()
    if branch == "personal-foss":
        report.check(True, "当前分支为 personal-foss")
    else:
        reachable = (
            run_git(
                "merge-base", "--is-ancestor", "HEAD", "personal-foss", check=False
            ).returncode
            == 0
        )
        report.check(
            reachable,
            "当前 HEAD 可由 personal-foss 到达",
            f"当前分支：{branch}",
        )

    ancestor = run_git(
        "merge-base", "--is-ancestor", STAGE1_SHA, "HEAD", check=False
    )
    report.check(
        ancestor.returncode == 0,
        "阶段 1 是 HEAD 的祖先",
        ancestor.stderr.strip(),
    )

    protected = run_git(
        "diff", "--name-only", MAIN_SHA, "--",
        "README.md", "LICENSE", ".github/workflows",
    ).stdout.splitlines()
    new_protected = run_git(
        "ls-files", "--others", "--exclude-standard", "--",
        "README.md", "LICENSE", ".github/workflows",
    ).stdout.splitlines()
    violations = sorted((set(protected) | set(new_protected)) - {WORKFLOW_POSIX})
    report.check(
        not violations,
        "上游 README.md、LICENSE 和工作流与 main 基线一致",
        ", ".join(violations),
    )

    main_ancestor = run_git(
        "merge-base", "--is-ancestor", "main", "HEAD", check=False
    )
    report.check(
        main_ancestor.returncode == 0,
        "main 仍是 HEAD 的祖先",
        main_ancestor.stderr.strip(),
    )

    status = run_git(
        "status", "--porcelain=v1", "--untracked-files=all", check=False
    ).stdout.strip()
    report.check(not status, "git status 干净", status)


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    report = Report()
    print(f"仓库根目录：{ROOT}")
    print()

    workflow, workflow_text = load_workflow(report)
    if workflow is not None:
        check_workflow_structure(report, workflow, workflow_text)
    else:
        report.check(False, "跳过工作流结构检查（YAML 不可用）")

    check_sources(report, workflow_text)
    check_personal_translation(report)
    scan_secrets(report)
    check_git_state(report)

    return report.finish()


if __name__ == "__main__":
    raise SystemExit(main())
