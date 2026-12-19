# Game Data Flow Checklist

这是一个通用的本地数据迁移与发布前检查模板，用于把准备、校验、打包、部署和回滚组织成可复用的流程。它不包含任何产品专属说明，也不会自动修改你的数据。

## 使用边界

- 只将本仓库用于你有权备份、迁移或发布的数据。
- 模板中的所有占位符都需要替换成你自己的项目信息；不要把秘密、账号信息或机器专属信息写入仓库。
- 本仓库只提供清单和脚本示例，不负责创建备份、安装依赖、签名、部署或清理生产数据。
- 执行删除、覆盖、部署或发布前，先在隔离目录完成校验，并确认备份和回滚方案可用。

## 快速开始

```sh
cp -R . your-new-repository
cd your-new-repository
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

复制模板后，从 `docs/checklist.md` 开始填写计划，把 `templates/` 中的两个示例文件复制成项目专属文档。

生成与校验清单：

```sh
python scripts/manifest.py build-output --output manifest.json
python scripts/verify_manifest.py manifest.json --root build-output
```

第一条命令会记录 `build-output` 中每个文件的相对路径、大小和 SHA256 值。第二条命令会重新计算这些值；任何缺失、篡改或多余文件都会导致非零退出。

## 目录结构

```text
.
├── README.md
├── docs/checklist.md
├── templates/project-plan.example.md
├── templates/verification.example.md
├── scripts/manifest.py
├── scripts/verify_manifest.py
├── tests/test_manifest.py
├── tests/test_verify_manifest.py
├── pyproject.toml
└── .github/workflows/ci.yml
```

## 复制模板

1. 复制整个仓库到新的项目仓库目录。
2. 阅读 `docs/checklist.md`，按阶段记录负责人、证据和完成状态。
3. 复制并重命名 `templates/project-plan.example.md`，填写目标、范围和回滚条件。
4. 复制并重命名 `templates/verification.example.md`，逐项记录验收证据。
5. 删除不需要的阶段，但保留备份、完整性校验和回滚三项。

## 许可证

项目使用 MIT 许可证，详见 `LICENSE`。
