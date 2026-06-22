# Context-Safe Repo Skill Extraction

从 GitHub 或本地仓库抽取可复用 Skill，并上传到 HelixMesh，同时避免一次性读取大仓库导致上下文爆掉。

## 安装

```bash
git clone https://github.com/laiyjunsama-pixel/context-safe-repo-skill-extraction.git
mkdir -p ~/.codex/skills
ln -s "$PWD/context-safe-repo-skill-extraction" ~/.codex/skills/context-safe-repo-skill-extraction
```

也可以把仓库目录复制到 `~/.codex/skills/context-safe-repo-skill-extraction`。

## 使用

```bash
python3 scripts/repo_skill_inventory.py --repo /path/to/repo --output /tmp/repo-inventory.json
```

先阅读 `/tmp/repo-inventory.json` 中的 `recommended_files`、`skill_candidates`、`dependency_files`，再按需打开具体文件，避免把整个仓库塞进上下文。

## 验证

```bash
python3 -m py_compile scripts/repo_skill_inventory.py
python3 -m pytest tests
```

如果没有安装 `pytest`，可以先运行语法检查；脚本本身只依赖 Python 标准库。

## License

MIT
