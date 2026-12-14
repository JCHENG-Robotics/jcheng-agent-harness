# 三级验证

按目的选择命令。日常开发用 L1。希望另一个模型独立重跑时用 L2。正式验收只认原有受保护流程。三个等级不会自动晋级。下面的 jah 指向本版安装目录中的 bin/jah。

| 等级 | 实际执行 | 结果边界 |
|---|---|---|
| L1 开发自检 | 本地或 CI 运行指定检查 | 无需身份或密钥，只报告所选范围 |
| L2 独立重跑 | 固定输入和程序版本，另一套隔离安装重新计算，再对照返回记录 | 身份由操作者声明，无签名，不授予正式验收 |
| L3 正式判定 | 原始冻结、签名证据、独立重放、签名审查和原生 verdict | 受原门禁约束，不直接授权发布 |

## L1

```bash
jah assurance l1 --suite --format text
jah assurance l1 --input examples/qc.json --format text
jah assurance l1 --task examples/task.json --format text
```

三选一。suite 是 8 项合成检查，覆盖正常计划、硬件拒绝、未知分类、正常批次、布尔帧编号、重复编号、时钟偏差、标准摘要不符。完整工程测试仍用 make test。input 核查标准化元数据，可加 --standard-pin 和独立取得的标准摘要。task 只预检计划，可加 --repo 和 --candidate 核对已登记的 Git 差异，绝不执行候选。用 --out 保存新文件。

## L2

开发方准备一次请求。下例只包含内置合成用例的摘要，不包含开发方结果。

```bash
jah assurance prepare --suite --author codex --expected-reviewer deepseek --out request.json
```

通过单独可信渠道把命令输出的 request_pin 和安装包 SHA-256 交给复验者。请审核后再转移请求文件。--input 会内嵌整份合成或构造元数据，--task 会内嵌整份任务。不得放入密钥、私有实验数据或受限描述。涉及仓库时需要双方持有获准的同一 Git 对象，各自在命令中指定 --repo。真实业务签发走原流程。

RC3 使用第 2 版 L2 格式。旧记录只能交给原版本核对。请求生成后 7 天内可执行，历史结果可在到期后核对。复验时间应落在请求窗口内且不得晚于核对时钟。建议用 --expected-reviewer 预先指定复验者标签。未指定时无法校验具体模型名。标签、时间和环境都是自报信息。identity_attested 与 environment_attested 均为 false。更换结果和外部摘要仍不能建立身份信任。

仅当任务路由允许且 data_class 明确为 synthetic 或 constructed 时，才允许导出或重跑任务。请先审查目标文本及路径，避免在允许的任务中手工加入敏感内容。拒绝的任务不能通过导出接口传输。元数据负例仍允许复跑，异常结果仍为 rejected。

**复验方** 使用独立 Linux x86_64 环境、CPython 3.12 和 venv。使用无管理员权限、无有效 capabilities、仅回环网络的普通用户，保持全新工作区，不挂载开发目录、密钥、设备或容器管理套接字。请先核对归档摘要并解压。脚本检查当前条件，隔离环境由运行者准备。模型只能通过获准的本地执行渠道参与。没有独立环境时记录 BLOCKED。

在解压目录执行。将 REQUEST_SHA256 设为独立收到的摘要，deepseek 改为实际参加的模型标识。

```bash
bash run-l2.sh request.json "$REQUEST_SHA256" deepseek observations.json
```

如果固定请求包含 Git 候选，可将批准的仓库路径作为第五个参数。脚本会在安装前、执行前后检查进程权限、回环接口、可见的宿主目录、常用控制套接字及设备。要求 CapEff、CapPrm、CapBnd 全为 0，不读取凭证。操作员仍需提供隔离环境，这些检查不构成宿主证明。

脚本在临时虚拟环境中离线安装，运行后清理安装，仅保留指定结果。已独立安装时可直接运行以下命令，两种方式任选其一。

```bash
jah assurance l2 --request request.json --pin "$REQUEST_SHA256" \
  --reviewer deepseek --out observations.json
```

交回原始 observations.json。通过独立渠道返回 result_pin 及复验者自己的审查结论。复验者应核对每项预期、实测值和遗漏，不能仅凭退出码判断。保留负例，禁止修改记录再交接。

**开发方** 使用最初留存的 REQUEST_SHA256 和返回的 RESULT_SHA256 对照。

```bash
jah assurance compare --request request.json --pin "$REQUEST_SHA256" \
  --result observations.json --result-pin "$RESULT_SHA256"
```

程序逐项重算。consistency=matched 只表示观察一致，双方都发现缺陷时仍返回 rejected。两份 SHA-256 都必须从可信渠道核实。输入和结果均使用规范 JSON 加换行，禁止重新格式化。文件一旦生成不得覆盖，再试请使用新文件名。

程序拒绝同名作者和复验者，比较加盐后的工作区标识与网络命名空间，并检测联网、root 和有效权限。它无法证明真实模型、管理员独立性或主机完整性。匿名标签、伪造记录及双方串通无法仅靠摘要排除。L2 不会签名，不导入正式验收记录，不改变 Phase 11、Phase 21 或发布状态。

## 核实源码

在交接包根目录运行以下命令，EXPECTED_COMMIT 从可信渠道获得。工具读取原始提交对象和归档文件，重算 Git SHA-1 的 blob 和 tree，逐层核对提交摘要与文件内容。无需导入 Git 历史。原始提交对象包含该提交的作者与提交者信息，限获准内部交接。

```bash
python3.12 -IB kit/verify-source.py source.tar.gz commit.raw "$EXPECTED_COMMIT"
```

通过 package-rc.sh 构建的安装包会在请求及结果中记录 source_commit。源码开发环境可能显示 null。结果还记录 Python、平台和 requirements.lock 摘要。这些字段没有单独签发。依赖文件需额外核对 kit/SHA256SUMS。

**核对安装包生成的请求** 时，使用生成请求的原始离线包。即使版本号和资源摘要相同，源码目录和普通源码安装缺少对应的 SOURCE_COMMIT 时也会拒绝核对。请勿手填提交号、修改原始请求或改用其他构建。以下命令在已核验的交接包根目录运行，核对方提供原始回传文件路径 RESULT 和两个独立留存的摘要。

```bash
unset PYTHONPATH PYTHONHOME
work=$(mktemp -d)
bash kit/install.sh "$work/venv" &&
  "$work/venv/bin/jah" assurance compare --request request.json --pin "$REQUEST_SHA256" \
    --result "$RESULT" --result-pin "$RESULT_SHA256"
```

**RC3 复验后的开发分支** 仅接受 Linux x86_64、CPython 3.12.x 和相同依赖锁摘要。不同补丁版本可重算，命令摘要中的 runtime_attested=false 表示运行环境仍由复验方声明。启动前和运行时都拒绝挂载整个 /etc、暴露 /etc/ssh，以及非空、不可读或链接形式的 /home 和 /root。操作者仍须提供无敏感挂载的隔离环境。这些补丁未包含在冻结的 RC3 中。

## L3

持有适用当前候选的合法签发材料后，以下入口转交原有判定器。原始 verify、review replay、review validate、verdict 接口保持可用。

```bash
jah assurance l3 --repo "$REPO" --freeze "$FREEZE" --candidate "$CANDIDATE" \
  --bundle "$BUNDLE" --replay "$REPLAY" --review "$REVIEW"
```

L1、L2 的记录不能作为上述任何签发材料。正式判定需要同一候选、有效权限和原签名链，旧版本收据不可移用。本命令不发布版本、不授予正式发布许可。原有业务和正式发布条件继续独立适用。

成功运行返回 0。无效输入 2，权限拒绝 3，检查未通过 4，缺少条件或正式判定阻断 5，文件与进程错误 6。prepare 返回 prepared 仅表示请求已写入。

RC3 在新修订中携带前一版已签名冻结记录。验签逐层核对 task_id、相邻修订号、时间、父摘要和签名。历史授权不延续到当前任务。缺失父记录、超出既有文档大小或嵌套上限的链会被拒绝。旧版冻结记录保持原样。探针启动器在隔离环境内核实仅有回环接口后才启动检查，网络字段仍是生产者声明。
