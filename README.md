# disk-cleanup

给 Codex 使用的磁盘清理 skill，适用于 Windows、WSL 和 Linux。按实际磁盘占用找出大文件、闲置应用、项目环境和构建缓存，生成可离线打开的勾选清单。用户选定后，Codex 按编号处理并报告各盘实际空间变化。

## 安装

把仓库克隆到当前用户的 Codex skills 目录。在 Bash 或 WSL 中运行：

```bash
git clone https://github.com/gry1024/disk-cleanup.git ~/.codex/skills/disk-cleanup
```

如果已有同名 skill，可先比较版本。自定义了 Codex 主目录时，将仓库放在该目录的 `skills/disk-cleanup` 下。

## 使用

> 调用 disk-cleanup，我要清理 C、D、E 盘，优先找 1 GiB 以上且长期不用的项目。

勾选页支持按盘筛选、路径搜索、保存选择和复制编号。可用 Windows 原生 Python 或 Linux Python 3 单独运行只读扫描器，按行输出 JSON。

```bash
python scripts/scan.py /path/to/review --min-gib 1 > inventory.jsonl
```

将输出文件放在扫描目录外。扫描器记录文件的已分配大小，将同一文件的多个硬链接归入共同上级。扫描期间的写入、访问权限和文件系统的空间共享均会影响测量结果。
