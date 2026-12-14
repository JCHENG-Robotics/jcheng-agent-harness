# JAH 1.0.0rc3 本地试用

Linux x86_64 需要 CPython 3.12、venv、ensurepip 和 Bash。首次使用前，从可信渠道核对压缩包 SHA-256。解包后进入目录，运行以下命令。全程离线，安装到新的 .venv，已有目录会被保留。

```bash
bash install.sh
.venv/bin/jah assurance l1 --suite --format text
.venv/bin/jah check --task examples/task.json --format text
.venv/bin/jah qc --input examples/qc.json --format text
```

用 `examples/qc-invalid.json` 替换最后一行的输入，可以看到布尔值冒充帧编号 0 被拦截，退出码为 4。去掉 `--format text` 即输出 JSON。增加 `--out 新文件.json` 保存结果，已有文件不会覆盖。

三级验证详见安装包 ASSURANCE.md 或源码 docs/assurance.md。L2 使用独立环境，原 L3 门禁保持有效。

## 自己的数据

- 先复制 `examples/qc.json`。每条记录都需有唯一 id、来源、授权、划分、时钟、标定、帧编号和时间戳，完整字段见样例。单位与时间基准由该批次标准统一规定。标准的 sources 需逐项绑定 id 和原始 SHA-256。需要完整批次，不能跳过异常项。
- digest 是 standard 对象按键的 UTF-16 码元排序、UTF-8、无额外空白的 JSON 的 SHA-256。正式比对已知标准时，另传 `--pin` 指定独立渠道拿到的标准摘要。无 pin 时仅检查输入内部一致性。不可为通过检查而重写原标准。
- 仅核对元数据，不解码视频、不核验原始字节或授权凭证、不移动文件。需隔离项列在 quarantine 和 episodes[].reasons。输出不授予训练资格。
- `check` 仅预检任务。核对已登记的候选时追加 `--repo 仓库目录 --candidate 完整提交SHA`，核验相对任务基线的变更。该操作不会执行候选。普通任务只需任务文件。
- 退出码 0 表示该项检查通过，2 表示输入错误，3 表示拒绝，4 表示有隔离项，5 表示缺少条件，6 表示文件或命令失败。

Ubuntu 需要具备完整 python3.12-venv 支持。缺少 ensurepip 时安装器返回 blocked 和退出码 5。请在有完整 Python 环境的授权机器上重试。脚本不会修改系统包或宿主权限。

未授权的采集通道或来源会使整批输入无效，返回 2。普通质量异常返回 4。L1 忽略部分扩展元数据字段，L2 导出会拒绝未登记的扩展字段。权限或路径策略拒绝的任务返回 3，非祖先候选属于此类。缺失的 Git 对象返回 2。

## 更新与移除

每版单独解包，也可用 `bash install.sh /全新绝对路径`。先检查新版本，再切换使用的 bin/jah 路径。回滚时切回旧路径。卸载程序可在本版目录运行 `.venv/bin/python -m pip uninstall -y jcheng-agent-harness`，独立环境里的依赖仍会保留。

这是未签名的内部候选。manifest.json 记录代码提交和各安装包摘要，SHA256SUMS 用于检查文件完整性。原 0.1.1 的冻结记录和签发均不适用于这个新版本。正式发布仍需独立复验、业务试点和发布授权。
