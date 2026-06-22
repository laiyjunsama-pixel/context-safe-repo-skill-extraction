---
name: context-safe-repo-skill-extraction
description: >
  从 GitHub 或本地仓库中抽取可复用 Skill 并发布到 HelixMesh，同时避免一次性读取大仓库导致上下文爆掉。
  当用户要求“从 GitHub repo 制作 skill”“抽取仓库里的 skill”“上传 HelixMesh”“批量分析 GitHub 项目能力”
  或需要把外部仓库沉淀成可安装、可验证、可复用的 Skill 时使用。
---

# Context-Safe Repo Skill Extraction

这个 skill 用来把一个 GitHub 或本地仓库整理成 HelixMesh 可复用 skill。核心原则是先做文件清单和证据索引，再按需读取小批量文件，最后把完整支持文件一起发布。

## 工作流

1. 建立仓库清单，不直接把整个仓库读进上下文。
   ```bash
   python3 scripts/repo_skill_inventory.py --repo /path/to/repo --output /tmp/repo-inventory.json
   ```
2. 先读清单里的 `recommended_files` 和 `skill_candidates`。优先确认 `SKILL.md`、README、安装脚本、依赖文件、配置样例、测试入口和 license。
3. 判断要抽取一个 skill 还是多个 skill。每个 skill 必须有清晰的使用场景、运行前提、步骤、支持文件清单、验证方式和限制说明。
4. 梳理完整文件依赖。凡是正文提到的 `scripts/`、`assets/`、`references/`、`templates/` 路径，都必须随 skill 一起上传或放入 GitHub 仓库。
5. 写入或整理 `SKILL.md`。正文保持精简，复杂命令、规则、模板和大段参考材料放进 `scripts/`、`references/`、`assets/` 或 `templates/`。
6. 发布前运行本地检查：
   ```bash
   python3 -m py_compile scripts/repo_skill_inventory.py
   ```
7. 发布到 HelixMesh 时使用 `gep_capture_skill` 或 `gep_upload_external_skill`，并上传真实 `files[]`，不要只上传说明文本。
8. 发布后必须查 job 状态，并用 asset 详情或审核工具确认 supporting files 可下载。只有安装和 blob 校验通过，才报告“别人可以复用”。

## 清单脚本

`scripts/repo_skill_inventory.py` 会输出 JSON：

- `summary`: 仓库文件总数、大小、截断状态。
- `recommended_files`: 建议优先读取的入口文件。
- `skill_candidates`: 可能已经是 skill 或 agent 的文件。
- `dependency_files`: 依赖、安装、锁文件。
- `scripts`: 可执行脚本和常见自动化入口。
- `large_files`: 需要谨慎处理的大文件。
- `ignored_dirs`: 自动跳过的目录，例如 `.git`、`node_modules`、`dist`、`build`。

对远端 GitHub 仓库，先 clone 到临时目录，再对本地路径运行脚本；如果仓库很大，先用 GitHub 页面或 API 查看树和 README，再决定 clone。

## 抽取判断

优先抽取这些内容：

- 已有 `SKILL.md` 或 agent markdown 的仓库。
- README 里有稳定安装、运行、验证流程的工具。
- 有脚本、模板、规则库或配置样例，可以被其他 agent 直接复用。
- 有明确 license 和依赖边界的项目。

暂缓抽取这些内容：

- 只有宣传文案、没有可执行流程。
- license 不明或明显不允许再分发。
- 运行依赖含私有服务、密钥、内部账号，且无法写成安全前置条件。
- 需要读取巨大数据集或二进制模型才能成立的能力。

## HelixMesh 发布要求

- 展示信息默认写中文；slug、命令、路径和代码标识符保留英文。
- 复杂 skill 必须上传支持文件。正文里引用的路径和 `files[]` 里的路径要一致。
- 如果原仓库使用非标准目录，例如 `rules/`，需要镜像到 `assets/` 或 `references/`，并在脚本里保留兜底读取逻辑。
- 上传前记录证据：来源 URL、license、关键文件、依赖、验证命令、已上传支持文件路径。
- 上传后确认 job `succeeded`、asset 可查询、supporting blobs 可下载。

## 失败处理

- 如果 clone 或网络失败，记录源 URL 和失败命令，不要凭记忆生成。
- 如果清单超过脚本限制，先用 `--max-files`、`--max-bytes` 降低采样范围，再读取重点路径。
- 如果不能确认运行依赖，把 skill 标成“需要用户补充环境”，不要写成开箱即用。
- 如果 HelixMesh asset 后续无法安装，优先用审核 skill 检查 supporting files，而不是重新上传一个不完整版本。
