# JAH 1.0.0rc4 本地试用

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

## 只读批次质检（RC4）

用本分支新安装的 `jah` 运行。旧版 RC3 仍用于原始收据复算。普通单视图文件可以继续用 `jah qc --input examples/qc.json --format text`。需要跨回合、跨相机核对时，传入整批清单和逐行视图文件。

```bash
jah qc --input examples/qc-batch.json --records examples/qc-views.jsonl \
  --pin 5286d23b37a4e815b8bf98b80499a4fb9aa8681c6c45d8083fb499e86aa27782 \
  --format text --out new-report.json
```

示例是合成数据。2 回合、4 条视图，1 回合待审核，已发现错误 0，隔离 1。预期退出 4。文本只给汇总，`--out` 独占创建完整 JSON，包含逐回合原因、视图问题、人工复核队列和来源摘要。输入保持只读。省略 `--out` 不会生成文件。业务清单需通过独立渠道核对标准摘要，不能套用示例值。

### 如何组织输入

- `split` 原样保留来源分区，可用 train、dev、validation、test。`context` 是可选的顶层观察环境，例如 dev，不能代替来源分区。若行里还声明了 `source_split`，它必须等于 `split`。不创建或重新划分数据集。
- 单文件沿用 `standard`、`digest` 和 `episodes`。标准可增加 `partitions` 绑定分区及组。按批次声明全部 ID。单独提交一个回合无法证明其他回合没有冲突。
- 多视图清单使用 `standard.sources` 绑定每个回合的 SHA-256，`standard.partitions` 逐 ID 绑定 `group` 和 `split`，`standard.views` 为每个相机指定独立的流、坐标系、标定和时间标准。组应使用来源记录中的采集组，不得用相机名或临时行号拆分同组。每一行是含 `view` 和 `episode` 的 JSON 对象。每个回合和视图组合恰好出现一次，同一回合共享来源、整回合摘要、起点、长度、动作类型、完成和审核声明。
- 可选的 `standard.content_sha256` 要覆盖所有 ID。适配器按同一规则给出剔除 ID 后的内容摘要，并另行记录范围。来源摘要或内容摘要任一重复，均标记全部关联回合。只比较提供的精确摘要，无法推断相似视频或不同编码下的像素等价。跨分区出现的同一组会标记该组的全部回合。
- 每个文档、JSONL 单行和完整收据仍受 1 MiB 和 20,000 个 JSON 值的限制。逐行检查只保留摘要和诊断，不合并原始帧数组。Python 适配器可用 `jah.qc.view_batch(header, records, pin)` 直接传入记录迭代器。
- 只比较进入清单的范围。缺回合、重复视图、未授权、摘要或分区冲突会使输入无效，退出 2，不写部分通过的收据。任一隔离项仍退出 4。退出 0 仅说明在声明范围内元数据符合要求。

### 读懂报告

`kind=jah-metadata-qc-v2`。每回合分别给出 `failures` 和 `unverified`，`reasons` 合并两者。每个原因按回合计数，`view_issues` 可定位相机。`summary.failed` 和 `summary.unverified` 可以重叠，隔离数等于二者之和减去 `both`。

| 状态 | 本报告的含义 |
|---|---|
| VERIFIED | 已核对的元数据符合所给标准，声明真实性由上游负责 |
| FAILED | 有明确错误，如完成标志为 false、审核拒绝、标定 ID 不符、索引或时间错误、重复、组泄漏 |
| UNVERIFIED | 缺完成证据、审核、标定或动作确认。即使同时发现错误，也保留全部缺项 |
| NOT_APPLICABLE | 只有一个回合时不比较回合重复，只有一个分区时不判断跨分区泄漏 |
| QUARANTINED | 当前批次含需隔离回合，详见 quarantine。隔离不表示实际机器人任务失败 |

媒体解码、帧像素比较、源文件哈希验证及时间轴对齐由外部读取器负责，需单独保存其输入范围、方法与证据。JAH 不打开图像，`media_verified` 恒为 false。相机时间戳与派生时间网格一致无法证明物理同步。相机坐标系字符串、动作声明、成功标签也不能证明光学标定、实际执行或独立审核。真实数据的 `eligible_for_training_review` 恒为 false。训练、签发、发布和真实数据 L2 导出持续受原门禁约束。

历史 RC3 的 `completion-or-review` 本身无法区分两种情况。只用原提交、原安装及冻结标准重放旧收据，保留原字节。要得到新版原因，必须从原始元数据另行计算。禁止据旧原因猜测、改写旧收据或跨构建转移结论。

## 更新与移除

每版单独解包，也可用 `bash install.sh /全新绝对路径`。先检查新版本，再切换使用的 bin/jah 路径。回滚时切回旧路径。卸载程序可在本版目录运行 `.venv/bin/python -m pip uninstall -y jcheng-agent-harness`，独立环境里的依赖仍会保留。

JAH 采用 Apache-2.0 许可，全文见 LICENSE。sbom.json 记录本包的依赖、来源与摘要。这是未签名的内部候选。manifest.json 记录代码提交和各安装包摘要，SHA256SUMS 用于检查文件完整性。原 0.1.1 的冻结记录和签发均不适用于这个新版本。正式发布仍需独立复验、业务试点和发布授权。
