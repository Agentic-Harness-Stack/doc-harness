# Seed benchmark（本地）

`manifest.json` 里的 10 篇 seed 是**本地工作区文档**，不随仓库提交（涉密/版权/体积）。

运行前：

```bash
export DAE_WORKSPACE=/path/to/workspace
python3 benchmark/run.py
```

如果没有 seed 文档，测试会跳过 `test_manifest_paths_exist`；引擎本身仍可审计任意 docx/md/txt。

Sprint 1 会把 benchmark 迁移到 `packages/doc-benchmark`，并加入可公开发布的合成/授权语料。
