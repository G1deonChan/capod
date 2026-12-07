# CAPod Personal FOSS 构建说明

> 本文档只描述个人使用的 CAPod FOSS 自定义构建，**不替换、不修改上游 `README.md`**。上游文档、品牌与下载渠道仍以 [d4rken-org/capod](https://github.com/d4rken-org/capod) 为准。

## 1. 项目概述

本项目基于 [d4rken-org/capod](https://github.com/d4rken-org/capod) 构建个人使用的 FOSS 版本，Fork 地址为 [G1deonChan/capod](https://github.com/G1deonChan/capod)。目标是在不引入 Google Play Billing、不要求赞助、不伪造购买记录的前提下，保留 CAPod 的完整功能（包括 AirPods Pro 3），并使用独立包名与官方版同机共存。

个人 FOSS 版的核心特征：

- 仅构建 `foss` flavor，不依赖 Google Play Billing。
- 个人构建在本地启用全部高级功能（Pro/Supporter 能力），不要求赞助，也不写入虚假购买记录。
- 独立 Application ID：`eu.darken.capod.foss.personal`。
- 独立应用名：`CAPod Personal`。
- 与官方 `eu.darken.capod` 可同机共存，数据与签名相互独立。
- 保留 AirPods Pro 3 的型号识别、电量、充电状态、ANC、佩戴检测、弹窗、小组件等能力。
- 个人 UI 资源隔离在 `app/src/personalFoss/res`，不覆盖上游 `README.md` 或上游工作流。
- 通过 GitHub Actions 自动同步上游、运行单元测试、构建并验签 Release APK、发布 GitHub Release。

### 1.1 固定构建契约

| 项目 | 契约值 |
| --- | --- |
| JDK | 17（Temurin） |
| Gradle | 9.3.1（以 `gradle/wrapper/gradle-wrapper.properties` 为准） |
| Android Gradle Plugin | 9.1.0 |
| Kotlin | 2.2.10 |
| compileSdk | 36 |
| targetSdk | 36 |
| minSdk | 26（Android 8.0） |
| Build Tools | 36.0.0（CI 优先探测 `build-tools/36.0.0`，其次 `build-tools/36.*`） |
| Application ID | `eu.darken.capod.foss.personal` |
| 应用名 | `CAPod Personal` |
| 单元测试任务 | `./gradlew :app:testFossDebugUnitTest` |
| Release 构建任务 | `./gradlew :app:assembleFossRelease` |
| APK 匹配模式 | `app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk` |
| 签名环境变量 | `CAPOD_KEYSTORE_PATH`、`CAPOD_KEYSTORE_PASSWORD`、`CAPOD_KEY_ALIAS`、`CAPOD_KEY_PASSWORD` |
| 必需 GitHub Secrets | `CAPOD_KEYSTORE_BASE64`、`CAPOD_KEYSTORE_PASSWORD`、`CAPOD_KEY_ALIAS`、`CAPOD_KEY_PASSWORD` |
| 可选 GitHub Secret | `CAPOD_SYNC_TOKEN`（PAT，用于推送含 `.github/workflows/` 变更的上游同步） |
| Release Tag 形式 | `personal-v<versionName>-<shortSha>`，冲突时追加 `-rN` |

当前版本来源为仓库根目录 `VERSION` 与 `version.properties`，当前值为 `5.7.0-rc0` / `50700000`。版本号由阶段 1 的上游构建配置读取，本文档不另行硬编码 Gradle 内部版本逻辑。

### 1.2 分支与提交基线

| 分支 | 提交 | 用途 |
| --- | --- | --- |
| `main` | `da103053cc0d239cfcb0ba1332f804d5446a498d` | 上游镜像基线，禁止个人定制提交；仅允许 CI 以 fast-forward 方式同步上游 |
| `personal-foss` | `10911c122b7b5d0fc66959ebe7c306439d16d547` | 个人 FOSS 定制分支；阶段 1 已完成，阶段 2 新增 CI、文档与校验脚本 |

阶段 1 已完成：FOSS 默认 Pro 启用、无赞助门槛、无 Play Billing、无伪造购买记录、独立包名、应用名、GPLv3 非自由资源白名单隔离、AirPods Pro 3 完整保留、纯环境变量签名配置。

阶段 2 的首次 CI 交付涉及以下 3 个文件。之后的个人功能与资源改动仍须通过本分支的合规校验。

- `.github/workflows/personal-foss-sync-release.yml`
- `README.personal-foss.md`
- `scripts/verify_personal_foss_ci.py`

## 2. 与官方版的差异

| 项目 | 官方版 | 本个人 FOSS 版 |
| --- | --- | --- |
| 构建 flavor | `foss` 与 `gplay` | 只使用 `foss` |
| 高级功能 | 通过 Google Play 内购或赞助解锁 | 本地启用全部高级功能，不要求赞助 |
| Play Billing | `gplay` flavor 使用 | 不引入 Billing 依赖，不声明 `com.android.vending.BILLING` |
| 购买记录 | 官方商店/本地记录 | 不伪造购买记录；以本地 FOSS entitlement 运行 |
| Application ID | `eu.darken.capod` | `eu.darken.capod.foss.personal` |
| 应用名 | `CAPod` | `CAPod Personal` |
| 与官方版共存 | — | 可与官方版同机共存，数据独立 |
| AirPods Pro 3 | 官方支持 | 完整保留 |
| 更新渠道 | Google Play、GitHub、F-Droid 等 | 本 Fork 的 GitHub Releases |
| 签名 | 上游发布密钥 | 个人固定密钥，仅从环境变量/Secrets 注入 |
| CI | 上游测试与发布工作流 | 每日同步上游、测试、验签、自动发布个人 Release |
| 资源 | 上游完整资源 | 个人资源隔离在 `app/src/personalFoss/res`，功能资源在构建时从 GPLv3 上游生成 |
| 支持 | 上游作者与社区 | 个人构建，不承诺官方支持 |

### 2.1 功能边界

- 本构建不是 d4rken 的官方发行版，不代表上游作者立场。
- 不包含 Google Play 内购、订阅、赞助回执或任何伪造的购买凭证。
- 不提供 Play Store 自动更新；升级通过本 Fork 的 GitHub Releases 手动或由 CI 生成。
- 不保证与官方版数据互通；两个包名的应用数据、设置和签名完全独立。
- 不修改上游 `README.md`、上游既有 `.github/workflows/*.yml` 或 `main` 分支的个人内容。

## 3. 许可证、非 GPL 资源隔离与第三方许可

### 3.1 GPL-3.0

CAPod 上游代码以 GNU General Public License v3.0（GPL-3.0）发布，完整文本见仓库根目录 `LICENSE`。本个人构建的修改同样以 GPL-3.0 分发。

- 原始版权：Copyright (C) d4rken 及 CAPod 贡献者。
- 个人定制：由本 Fork 维护者完成，按 GPL-3.0 提供对应源码。
- 对应源码：<https://github.com/G1deonChan/capod/tree/personal-foss>。
- 上游源码：<https://github.com/d4rken-org/capod>。
- 任何再分发都必须保留 GPLv3 许可证、版权声明，并提供对应源码。
- 本构建不提供任何担保，详见 GPL-3.0 的免责条款。

### 3.2 上游非 GPL 排除项审查与本分支补齐对照表

个人版内置英语与原创 GPL-3.0 简体中文界面。简体中文逐项译自上游的默认英文 `app/src/main/res/values/strings.xml` 和个人英文 `app/src/personalFoss/res/values/personal_strings.xml`，未复用上游非 GPL Crowdin 翻译。Android 13 及以上可通过系统的应用语言设置切换中英文；两种语言的桌面应用名均为 CAPod Personal。

| 上游 `README.md:69–78` 排除项 | 仓库位置 | 对 APK 运行的影响 | 个人 FOSS 处理 |
| --- | --- | --- | --- |
| 图标、标志、设备图、启动图和营销素材 | `app/src/main/res/drawable*`、`mipmap*`、`.assets/` | 桌面、启动、设备、通知和控制界面需要对应资源 ID | 个人版以 GPL-3.0-only 原创矢量填充运行所需资源，保留既有 ID。桌面图标由午夜青蓝渐变、陶瓷短柄耳机和声波构成，并提供 Material You 单色层。启动页采用同一视觉主题，设备图分出硅胶入耳式、半入耳式、左右耳、充电盒和头戴式。ANC、电池和菜单图标支持主题着色。营销素材留在上游目录。 |
| 动画和视频 | 以 Git 路径盘点 `app/src/*/res/{anim*,raw*}/`、`app/src/*/assets/` 及仓库常见视频扩展名，未发现受此项影响的运行时文件 | 应用内转场、设置和弹窗动效由 Compose 源代码实现 | 保留源码动效，启动图使用原创静态矢量。 |
| 翻译 | 上游各 flavor 的 `res/values-*` 本地化目录，以及 Crowdin 配置 | 影响应用的本地化文字与语言选择 | 简体中文只放在个人 flavor 的 `values-zh-rCN/strings.xml`。个人 APK 提供默认英文和简体中文。 |
| 文档 | `docs/`、`tooling/docs/` 和上游仓库说明 | APK 可打开上游帮助链接；文档文件本身无需入包 | 保留作者的上游链接。此文件为个人分支新增的中文维护说明。 |
| Google Play 截图 | `fastlane/metadata/android/*/images/` 以及上游文档图片 | 面向商店或文档展示 | 排除在个人 APK 和发布素材之外。个人版图标预览从本分支 XML 在临时目录渲染。 |
| Google Play 文案与描述 | `fastlane/metadata/android/*/{title,short_description,full_description}.txt` | 面向商店，无运行时依赖 | 个人版 GitHub 发布使用独立说明，商店文案留在上游目录。 |

`PersonalFossResources` 只复制白名单内的功能布局、XML 和默认值。白名单还包含六个功能性主题文件，分别来自 `values-night/`、`values-night-v31/`、`values-v31/` 和 `values-v37/`，用于深色 Material 3 主题、Android 12+ 通知动态配色及版本相关的通知尺寸。生成任务移除已被个人英文资源覆盖的同名字符串。第三方许可随 APK 放在 `META-INF/capod-personal/`。

### 3.3 第三方许可

当前仓库中与个人构建直接相关的第三方许可文本：

| 组件 | 许可证 | 文本位置 |
| --- | --- | --- |
| `desugar_jdk_libs` | GPL-2.0 with Classpath Exception | `app/src/foss/resources/META-INF/capod-personal/LICENSE-desugar-jdk-libs.txt` |
| `desugar_jdk_libs` 通知 | 见文件 | `app/src/foss/resources/META-INF/capod-personal/NOTICE-desugar-jdk-libs.txt` |
| Protocol Buffers | BSD-3-Clause | `app/src/foss/resources/META-INF/capod-personal/LICENSE-protobuf.txt` |

其他依赖（如 AndroidX、Kotlin、Compose、Okio、Dagger/Hilt 等）通常使用 Apache-2.0 或各自声明的许可证；具体版本与许可证以 Gradle 依赖声明及其发布物为准。新增第三方资源或依赖时，必须同时补充许可证文本与本文档说明，不得把不兼容许可证的素材混入 GPLv3 代码目录。

### 3.4 商标

AirPods、Apple 及相关商标归 Apple Inc. 所有。CAPod 与 Apple 无关联；本项目只是个人使用的第三方 Android 客户端。

## 4. Android 安装、同机共存与 AirPods Pro 3 验收

### 4.1 安装

系统要求：Android 8.0（API 26）及以上，支持 Bluetooth LE。targetSdk 为 36。

安装步骤：

1. 从本 Fork 的 GitHub Releases 下载 `eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk` 与对应 `.sha256`。
2. 校验 SHA-256：

   ```bash
   sha256sum -c eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk.sha256
   ```

3. 在 Android 上允许该来源安装未知应用，然后安装 APK。
4. 首次启动授予通知、附近设备/蓝牙、后台运行等必要权限。
5. 升级时必须使用同一签名密钥；不同密钥无法覆盖安装。

可通过 adb 验证包名：

```bash
adb shell pm list packages | grep eu.darken.capod.foss.personal
```

通过 `aapt2` 验证应用名与包名：

```bash
aapt2 dump badging app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk \
  | grep -E "^package:|^application-label"
```

### 4.2 与官方版同机共存

- 官方版包名：`eu.darken.capod`。
- 个人版包名：`eu.darken.capod.foss.personal`。
- 两者是不同应用，可同时安装；桌面图标、应用数据、设置、签名均独立。
- 同一副 AirPods 可以同时被两个应用读取蓝牙广播，但建议只保留一个应用负责弹窗与自动连接，避免重复提示或重复控制。
- 卸载其中一个不会删除另一个的数据。
- 不能把官方版“覆盖升级”为个人版，反之亦然；包名不同，必须单独安装。

### 4.3 AirPods Pro 3 验收清单

在真机与 AirPods Pro 3 上逐项确认：

- [ ] 应用能扫描并连接 AirPods Pro 3，型号识别正确。
- [ ] 左耳、右耳、充电盒电量分别显示，数值刷新正常。
- [ ] 充电状态（充电中/未充电/未知）显示正确。
- [ ] ANC 模式可切换：降噪、通透、关闭；切换后耳机状态同步。
- [ ] 佩戴检测正常：摘下自动暂停，戴上自动恢复（以系统/应用设置为准）。
- [ ] 自动连接与断开正常，重启手机后仍能工作。
- [ ] 开盖弹窗正常显示，关闭后不残留。
- [ ] 电池小组件与 ANC 小组件可添加、刷新、点击切换。
- [ ] 快捷设置磁贴可切换 ANC。
- [ ] 应用重启、手机重启后设置保持。
- [ ] 高级功能全部可用，不出现购买、赞助或 Play Billing 页面。
- [ ] `aapt2 dump permissions` 输出中不含 `com.android.vending.BILLING`。
- [ ] `aapt2 dump badging` 的包名为 `eu.darken.capod.foss.personal`，应用名为 `CAPod Personal`。
- [ ] `apksigner verify --verbose --print-certs` 通过，证书指纹与个人密钥一致。
- [ ] 使用同一签名的新 APK 可以覆盖升级，数据保留。

## 5. 个人签名密钥

### 5.1 使用 keytool 生成固定密钥

在离线或受控机器上生成一次，之后长期复用同一密钥。不要把密钥、密码或 Base64 内容提交到 Git。

```bash
keytool -genkeypair -v \
  -keystore capod-personal.jks \
  -alias capod-personal \
  -keyalg RSA \
  -keysize 4096 \
  -validity 10000 \
  -storetype PKCS12 \
  -storepass '<强密码>' \
  -keypass '<强密码>' \
  -dname "CN=CAPod Personal, OU=Personal, O=Personal, L=Hong Kong, ST=Hong Kong, C=HK"
```

说明：

- `-alias capod-personal` 是默认别名，可自定义，但必须与 `CAPOD_KEY_ALIAS` 一致。
- PKCS12 keystore 的 store password 与 key password 通常相同；如果工具要求不同，请分别设置。
- `-validity 10000` 约 27 年，避免短期过期导致无法升级。
- 生成后立即验证：

  ```bash
  keytool -list -v -keystore capod-personal.jks -alias capod-personal
  ```

### 5.2 离线备份规范

- 至少保留 3 份副本，使用 2 种不同介质，其中 1 份离线保存（3-2-1 原则）。
- 备份文件应放在加密容器或加密压缩包中，密码存入密码管理器。
- 至少保留一份离线副本在异地或保险柜中。
- 不要把 `.jks`、`.keystore`、`.p12`、`.pem`、密码、Base64 内容提交到 Git、Issue、PR、日志或聊天记录。
- 仓库 `.gitignore` 已忽略 `*.jks`；提交前仍应执行 `git status` 与本文档第 9 节的校验脚本。
- 如果密钥丢失，已安装用户无法覆盖升级，只能卸载后重装（会丢失应用数据）。因此备份比重新生成更重要。

### 5.3 GitHub Secrets 配置

在 Fork 仓库的 **Settings → Secrets and variables → Actions → Repository secrets** 中添加：

| Secret | 必需 | 内容 |
| --- | --- | --- |
| `CAPOD_KEYSTORE_BASE64` | 是 | 个人 keystore 的 Base64 编码（单行，不含换行） |
| `CAPOD_KEYSTORE_PASSWORD` | 是 | keystore store password |
| `CAPOD_KEY_ALIAS` | 是 | 密钥别名，例如 `capod-personal` |
| `CAPOD_KEY_PASSWORD` | 是 | 密钥 password |
| `CAPOD_SYNC_TOKEN` | 否 | 具备 Contents 与 Workflows 写权限的 PAT；未配置时回退 `GITHUB_TOKEN` |

生成 Base64：

```bash
# Linux / macOS（GNU/BSD 均可用）
base64 < capod-personal.jks | tr -d '\n' > capod-personal.jks.b64
```

```powershell
# Windows PowerShell
[Convert]::ToBase64String([IO.File]::ReadAllBytes('capod-personal.jks')) |
  Set-Content -NoNewline capod-personal.jks.b64
```

把 `capod-personal.jks.b64` 的完整内容填入 `CAPOD_KEYSTORE_BASE64`。工作流会把它解码到 `$RUNNER_TEMP/capod-personal.jks`，执行 `chmod 600`，并在 `if: always()` 步骤中删除。

`CAPOD_SYNC_TOKEN` 的作用：

- 当上游合并包含 `.github/workflows/` 变更时，默认 `GITHUB_TOKEN` 可能因缺少 workflow 权限而无法推送。
- 推荐使用 fine-grained PAT，至少授予目标仓库：
  - **Contents: Read and write**
  - **Workflows: Read and write**
- 未配置时工作流自动回退到 `${{ secrets.GITHUB_TOKEN }}`；如果推送失败，日志会提示配置 `CAPOD_SYNC_TOKEN`。
- PAT 只放在 GitHub Secrets 中，不要写入仓库文件。

同时确认 **Settings → Actions → General → Workflow permissions** 允许工作流读写仓库内容（Read and write permissions）。

### 5.4 将 Fork 默认分支设为 personal-foss

GitHub 的 `schedule` 触发器只在仓库默认分支上运行。要让每日同步任务生效，请把 Fork 的默认分支设为 `personal-foss`：

1. 打开 Fork 仓库 **Settings → General → Default branch**。
2. 切换到 `personal-foss` 并保存。
3. 或使用 GitHub CLI：

   ```bash
   gh repo edit G1deonChan/capod --default-branch personal-foss
   ```

注意：

- `main` 仍是上游镜像基线，不要向 `main` 提交个人定制内容；工作流只会在同步上游时把 `main` fast-forward 到 `upstream/main`。
- 默认分支切换到 `personal-foss` 后，GitHub Actions 的定时任务才能读取并使用本工作流。
- 如果默认分支仍是 `main`，`schedule` 不会按预期运行；可以先用 `workflow_dispatch` 手动验证。

## 6. 自动化工作流

工作流文件：`.github/workflows/personal-foss-sync-release.yml`。

### 6.1 触发器

| 触发方式 | 行为 |
| --- | --- |
| `schedule`（每日 `0 2 * * *`，UTC） | 同步上游、跑单元测试、构建/验签、推送并发布 Release |
| `workflow_dispatch` | 手动触发；可控制 `sync_upstream`、`publish_release`、`force_release` |
| `push` 到 `personal-foss` | CI 验证模式：只跑单元测试与 FOSS Release 构建检查，不同步上游、不发布 Release |

手动输入：

- `sync_upstream`：默认 `true`。是否检查并合并上游 `d4rken-org/capod` 的 `main`。
- `publish_release`：默认 `true`。是否在验证通过后推送 `personal-foss` 并发布 GitHub Release。
- `force_release`：默认 `false`。即使没有上游更新、或当前提交已有 Release Tag，也强制发布一个新 Tag。

并发控制：`concurrency` 组为 `personal-foss-sync-release`，`cancel-in-progress: false`，避免多个运行同时推送或发布。

权限：`permissions: contents: write`，用于推送分支和创建 Release。

### 6.2 运行流程

1. **解析运行模式**：根据事件与输入设置 `SYNC_UPSTREAM`、`PUBLISH_RELEASE`、`FORCE_RELEASE`。
2. **Checkout**：`actions/checkout@v4`，`fetch-depth: 0`，`ref: personal-foss`，token 优先 `CAPOD_SYNC_TOKEN`，回退 `GITHUB_TOKEN`。
3. **准备 Git 状态**：配置机器人提交身份、fetch tags、fetch `origin/personal-foss`、配置 `upstream` remote。
4. **上游检查**（仅同步模式）：
   - `git fetch upstream main`。
   - `git rev-list --count origin/main..upstream/main` 判断上游是否有新提交。
   - `git merge-base --is-ancestor upstream/main HEAD` 判断上游是否已合入 `personal-foss`。
   - 若无上游更新、已合入、未强制发布，且当前提交已有 `personal-v*` Tag，则打印跳过信息并正常结束。
5. **fast-forward origin/main**：仅在 `upstream/main` 有新提交时执行 `git push origin upstream/main:main`。失败时输出 `CAPOD_SYNC_TOKEN` 提示与错误日志，立即停止。
6. **合并上游**：`git merge --no-edit upstream/main`。冲突时收集日志、写 Step Summary、上传 Artifact、`git merge --abort`，立即失败。
7. **Robolectric 依赖准备与单元测试**：`actions/setup-java@v5`（Temurin JDK 17）+ `gradle/actions/setup-gradle@v5`。
   - 测试前探测 Google 的 Maven Central 镜像 `https://maven-central.storage-download.googleapis.com/maven2`；可达时写入 `~/.gradle/init.d/capod-personal-robolectric-mirror.gradle`，通过 `robolectric.dependency.repo.url` 让 Robolectric 优先从该镜像下载 `android-all` jar。探测失败只打印 `::warning::`，自动回退官方 Maven Central，不阻断构建。
   - Robolectric 运行时 jar 缓存在 `~/.m2/repository/org/robolectric`：测试前按 `${{ runner.os }}-capod-robolectric-` 前缀恢复，测试后（包括失败）仅在检测到新增 jar 时保存。
   - 运行：

     ```bash
     ./gradlew :app:testFossDebugUnitTest --stacktrace
     ```

   - 日志 `tee` 到 `$RUNNER_TEMP/capod-ci-logs/unit-test.log`。失败时上传测试报告与日志 Artifact，写 Step Summary，并立即阻断后续构建、推送与发布。
8. **签名 Secrets 校验**：发布模式必须 4 项齐全；非发布模式允许 4 项全空（构建 unsigned APK）。缺项或不完整立即失败。
9. **解码 keystore**：Base64 解码到 `$RUNNER_TEMP/capod-personal.jks`，`chmod 600`，把绝对路径写入 `CAPOD_KEYSTORE_PATH`。
10. **构建**：`./gradlew :app:assembleFossRelease --stacktrace`。
11. **产物核验**：
    - 精确匹配唯一 1 个 `eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk`。
    - `aapt2 dump badging` 校验包名 `eu.darken.capod.foss.personal` 与应用名 `CAPod Personal`。
    - `aapt2 dump permissions` 确认不含 `com.android.vending.BILLING`。
    - 签名/发布模式执行 `apksigner verify --verbose --print-certs`。
    - 生成 `.sha256` 校验文件。
12. **推送与发布**（仅发布模式）：验证全部通过后，如有新合并提交则 `git push origin HEAD:personal-foss`；生成唯一 Tag 并 `gh release create` 上传 APK 与 `.sha256`。
13. **清理**：`if: always()` 删除 `$RUNNER_TEMP/capod-personal.jks`。

### 6.3 合并冲突处理

冲突时工作流会：

- 采集 `git status`。
- 采集冲突文件：`git diff --name-only --diff-filter=U`。
- 采集完整冲突 `git diff`。
- 采集上游新增提交：`git log --oneline HEAD..upstream/main`。
- 写入 `$RUNNER_TEMP/capod-ci-logs/merge-conflict.log`。
- 写入 `$GITHUB_STEP_SUMMARY`。
- 上传 Artifact `capod-merge-conflict-<run_id>`，保留 30 天。
- 执行 `git merge --abort` 并非零退出，后续测试、推送、发布全部停止。

本地解决冲突：

```bash
git fetch upstream main
git checkout personal-foss
git merge upstream/main
# 手动解决冲突
git add <冲突文件>
git commit
git push origin personal-foss
```

解决后重新手动触发工作流即可。

### 6.4 单元测试失败

失败时上传 Artifact `capod-unit-test-failure-<run_id>`，包含：

- `app/build/reports/tests/`
- `app/build/test-results/`
- `$RUNNER_TEMP/capod-ci-logs/`

本地复现：

```bash
./gradlew :app:testFossDebugUnitTest --stacktrace
```

### 6.4.1 兜底失败日志

当 `sync_origin_main`、签名校验、`build`、`verify` 或 `release` 等非合并冲突、非单元测试步骤失败时，工作流会上传兜底 Artifact `capod-ci-failure-<run_id>`，包含 `$RUNNER_TEMP/capod-ci-logs/` 下的 `origin-main-sync-error.log`、`release-build.log` 等日志，保留 14 天。合并冲突与单元测试失败仍分别使用 `capod-merge-conflict-<run_id>` 与 `capod-unit-test-failure-<run_id>`。

### 6.5 Release Tag 与 Release Notes

- 默认 Tag：`personal-v<versionName>-<shortSha>`。
- 如果同名 Tag 已存在（例如强制发布同一提交），自动追加 `-r1`、`-r2` 等后缀，保证唯一。
- Release Notes 为中文，包含：
  - versionName、当前提交、上游基线 commit、构建时间。
  - 个人定制提交列表。
  - GPL-3.0 声明、原作者 d4rken 版权、对应源码链接。
  - 非 GPL 第三方组件许可位置。
  - 包名、同机共存、最低系统版本、签名升级注意事项。
  - APK 的 SHA-256。
  - 个人构建免责声明与 Apple 商标声明。

### 6.6 安全与密钥处理

- 仓库中不保存 keystore、密码、PAT 或 Base64 内容。
- keystore 只从 `CAPOD_KEYSTORE_BASE64` 解码到 `$RUNNER_TEMP`，权限 `600`。
- 清理步骤使用 `if: always()`，即使构建失败也会删除临时 keystore。
- 发布模式缺少任一签名 Secret 时直接失败，绝不发布未签名 APK。
- 非发布验证模式在 4 项全空时允许构建 unsigned APK，仅用于验证可构建性。

## 7. 维护与排错

### 7.1 定时任务没有运行

- 确认 Fork 默认分支是 `personal-foss`（见 5.4）。
- 确认 GitHub Actions 已启用。
- 确认工作流文件在默认分支上存在。
- `schedule` 使用 UTC；`0 2 * * *` 对应香港时间约 10:00。
- GitHub 的定时任务可能有数分钟到数十分钟延迟，这是平台行为。

### 7.2 origin/main 同步失败，提示 CAPOD_SYNC_TOKEN

原因通常是本次上游同步包含 `.github/workflows/` 变更，默认 `GITHUB_TOKEN` 没有 workflow 写权限，或分支保护阻止推送。

处理：

1. 创建具备 **Contents: Read and write** 与 **Workflows: Read and write** 的 PAT。
2. 保存为仓库 Secret `CAPOD_SYNC_TOKEN`。
3. 重新运行工作流。

### 7.3 发布模式提示签名 Secrets 缺失

这是有意的阻断：发布模式必须提供全部 4 个签名 Secrets，避免发布未签名 APK。检查：

- `CAPOD_KEYSTORE_BASE64`
- `CAPOD_KEYSTORE_PASSWORD`
- `CAPOD_KEY_ALIAS`
- `CAPOD_KEY_PASSWORD`

如果只是想验证构建，可手动触发并取消勾选 `publish_release`，或使用 `push` 触发的验证模式。

### 7.4 签名或验签失败

- 确认 `CAPOD_KEY_ALIAS` 与 `keytool -list` 中的别名一致。
- 确认 store password 与 key password 正确。
- 确认 Base64 是单行且完整，没有复制换行或截断。
- 本地验证：

  ```bash
  keytool -list -v -keystore capod-personal.jks -alias capod-personal
  apksigner verify --verbose --print-certs app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk
  ```

### 7.5 找不到 build-tools 36.*

工作流优先使用 `$ANDROID_HOME/build-tools/36.0.0`，其次 `36.*`；如果都没有，会尝试用 `sdkmanager` 安装 `build-tools;36.0.0`。如果仍失败：

- 确认 runner 的 Android SDK 完整。
- 本地安装：

  ```bash
  sdkmanager "build-tools;36.0.0"
  ```

### 7.6 APK 匹配数量不是 1

工作流只匹配：

```text
eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk
```

不会匹配同目录的 `app-foss-release*.apk`。如果数量不是 1，检查是否有旧构建产物或手工复制的 APK 留在 `app/build/outputs/apk/foss/release/`。工作流在构建前会删除该目录，本地构建可执行：

```bash
rm -rf app/build/outputs/apk/foss/release
```

### 7.7 当前提交已有 Release Tag

默认会跳过发布。确需重新发布同一提交时，手动触发并勾选 `force_release`；工作流会生成带 `-rN` 后缀的新 Tag，避免覆盖已有 Release。

### 7.8 如何关闭自动发布

- 手动触发时取消 `publish_release`。
- 或只使用 `push` 验证模式。
- 不建议直接删除工作流；如确需停用，可在 GitHub Actions 页面禁用该工作流。

### 7.9 回滚

- 优先下载上一个可用的 GitHub Release APK。
- 如需回滚代码，在 `personal-foss` 上 `git revert` 对应提交，重新跑测试与构建。
- 不要改写 `main` 历史；`main` 只作为上游镜像。

### 7.10 运行静态合规校验

```bash
python -B -X utf8 scripts/verify_personal_foss_ci.py
```

脚本检查工作流与构建和签名契约、密钥残留、干净的工作区、`main` 基线、上游 README、LICENSE 与原有工作流。它也检查原创简体中文的 SPDX 文件头、翻译覆盖和格式化参数。全部通过时输出 `ALL CHECKS PASSED`。

## 8. 本地编译参考

### 8.1 环境准备

- JDK 17
- Android SDK：compileSdk 36、Build Tools 36.0.0
- Python 3（仅校验脚本需要）

设置签名环境变量（示例，不要把真实密码写入 shell 历史或仓库）：

```bash
export CAPOD_KEYSTORE_PATH="/absolute/path/to/capod-personal.jks"
export CAPOD_KEYSTORE_PASSWORD='<强密码>'
export CAPOD_KEY_ALIAS='capod-personal'
export CAPOD_KEY_PASSWORD='<强密码>'
```

Windows PowerShell：

```powershell
$env:CAPOD_KEYSTORE_PATH = 'D:\secure\capod-personal.jks'
$env:CAPOD_KEYSTORE_PASSWORD = '<强密码>'
$env:CAPOD_KEY_ALIAS = 'capod-personal'
$env:CAPOD_KEY_PASSWORD = '<强密码>'
```

### 8.2 单元测试

```bash
./gradlew :app:testFossDebugUnitTest --stacktrace
```

Windows：

```powershell
.\gradlew.bat :app:testFossDebugUnitTest --stacktrace
```

### 8.3 构建签名 Release APK

```bash
./gradlew :app:assembleFossRelease --stacktrace
```

产物：

```text
app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk
```

### 8.4 构建 unsigned APK（仅验证）

清空 4 个 `CAPOD_*` 签名环境变量后执行同一构建任务：

```bash
unset CAPOD_KEYSTORE_PATH CAPOD_KEYSTORE_PASSWORD CAPOD_KEY_ALIAS CAPOD_KEY_PASSWORD
./gradlew :app:assembleFossRelease --stacktrace
```

unsigned APK 只能用于验证可构建性，不能发布。

### 8.5 本地核验 APK

```bash
aapt2 dump badging app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk \
  | grep -E "^package:|^application-label"
aapt2 dump permissions app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk \
  | grep "com.android.vending.BILLING" || echo "BILLING permission absent"
apksigner verify --verbose --print-certs app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk
sha256sum app/build/outputs/apk/foss/release/eu.darken.capod.foss.personal-*-FOSS-RELEASE.apk
```

### 8.6 运行阶段 2 校验

```bash
python -B -X utf8 scripts/verify_personal_foss_ci.py
```

## 9. 阶段 2 验收记录

- 新增文件：
  - `.github/workflows/personal-foss-sync-release.yml`
  - `README.personal-foss.md`
  - `scripts/verify_personal_foss_ci.py`
- 阶段 2 提交范围 `10911c12..HEAD` 仅新增/修改上述 3 个文件；首轮 CI 提交与云端实测修复提交均未越界。
- 已补充 Robolectric Maven Central 镜像探测与回退、`~/.m2/repository/org/robolectric` 缓存，以及 `capod-ci-failure-<run_id>` 兜底失败日志 Artifact。
- 未修改 `main`（仍为 `da103053cc0d239cfcb0ba1332f804d5446a498d`）。
- 未修改上游 `README.md` 与上游既有 `.github/workflows/*.yml`。
- 未修改阶段 1 的 Kotlin/Gradle/资源文件。
- 未提交任何 keystore、密码或 Token。
- 本阶段不执行 `git push`；工作流发布行为在配置 Secrets 与默认分支后生效。
- 校验脚本会验证 `10911c12..HEAD` 的全部提交仅涉及上述 3 个文件，并检查镜像、缓存与兜底日志步骤；静态校验命令：`python -B -X utf8 scripts/verify_personal_foss_ci.py`，要求全部 PASS。

## 10. 免责声明

本构建为个人使用的非官方 CAPod FOSS 版本，不提供任何明示或默示担保，也不代表上游作者 d4rken 或 CAPod 项目。使用本构建造成的任何问题由使用者自行承担。AirPods、Apple 及相关商标归 Apple Inc. 所有。请遵守 GPL-3.0 及所有第三方许可证的要求。
