# JCHENG Agent Harness

**1.0.0rc3 · 本地试用**　[离线包快速入门](docs/rc.md) · [源码安装](docs/install.md)

[三级验证](docs/assurance.md) 支持 L1 本地自检、L2 隔离重跑、L3 原生正式判定。前两级不授予正式验收。

安装后直接检查任务或数据。示例使用合成元数据，无需密钥、网络或常驻服务。

```bash
.venv/bin/jah assurance l1 --suite --format text
.venv/bin/jah check --task examples/task.json --format text
.venv/bin/jah qc --input examples/qc.json --format text
```

本地 RC 未发布，原冻结候选和正式门禁保持独立。

开发分支支持[多相机批次质检与报告解读](docs/rc.md)。用新安装的 CLI 执行 `jah qc --input examples/qc-batch.json --records examples/qc-views.jsonl --format text`。示例有 1 个回合待审核，预期退出 4。旧 RC3 包保留用于历史回放。

## 已托管版本

**v0.1.1 · Engineering Preview（工程预览版）** · 组织私有仓库 · [English](README.md)

JAH 定位为 JCHENG-Robotics 的 **Engineering Infrastructure Layer（工程基础设施层）**。它校验工程任务契约、选择已锁定的审查流程、从 Git 对象导出受限检查输入，并依据冻结标准核对签名证据。独立检出后即可在组织之外使用。

|正式门禁|状态|仍需的证据|
|---|---|---|
|Phase 11 独立复验|**BLOCKED**|独立受保护身份、针对同一候选的干净复验和签发的逐项发现|
|Phase 21 真实业务试点|**BLOCKED**|仓主批准的接入、独立复验、可信判定和可复核回滚|
|v1.0 正式发布|**HOLD**|全部强制阶段与系统门禁、可信 CI、许可证决策及明确发布授权|

[试点](docs/pilot.md)使用真实业务仓的校验入口和合成离线数据。开发者自测与建议性 CI 均不能授予正式验收。独立审核和业务试点通过、各仓所有者批准前，禁止强制接入其他生态仓库。

## 工程边界

JAH 拥有独立的源码、版本、CI、安装卸载和发布周期。机器人运行时组件不得强制依赖 JAH。CLI 与 JSON 契约不绑定模型厂商、托管平台、ROS 服务、API 密钥、Paperclip、Noodle 或其他常驻编排器。适配器按需使用。当前受限执行后端面向 Linux，具体边界见[职责与平台说明](docs/ecosystem.md)。

## 独立使用

使用可信的源码检出、x86-64 Linux、CPython 3.12、venv、Git、OpenSSL 3 和支持用户命名空间的 bubblewrap。按[安装指南](docs/install.md)准备七个锁定的依赖包，将 `WHEELHOUSE` 设为该目录的绝对路径。无需相邻业务仓或开发机的证据目录。

```bash
python3 -I -B tools/supply.py "$WHEELHOUSE"
bash tools/install.sh .venv "$WHEELHOUSE"
.venv/bin/jah doctor --repo .
.venv/bin/jah task validate --task tests/fixtures/task.json
.venv/bin/jah route --task tests/fixtures/task.json
.venv/bin/jah domain --kind playbook --input tests/fixtures/task.json
.venv/bin/python -I -B -m unittest discover -s tests -v
```

测试会生成仅供本地测试的临时提交和身份。输出请留在受限环境。若曾获批接入，先回滚受管文件，再在专用虚拟环境执行 `.venv/bin/python -I -m pip uninstall -y jcheng-agent-harness` 卸载。

## 版本与使用范围

冻结的 JAH 源码提交为 `8ed0e92b18cada4e452cb39597085ba7c523baf5`。后续文档与打包辅助工具保留该提交。学习仓候选在[试点记录](docs/pilot.md)中单独标识。原始日志、独立复验包、签发材料和业务仓检出均留在仓外。历史报告里的本地路径对应原构建环境。

项目自身尚无获批的对外开源许可证，当前仅限内部使用。第三方条款见[归属说明](third_party/NOTICE.md)、[来源登记](third_party/sources.lock.json)和[依赖许可](third_party/licenses)。

[架构](docs/architecture.md) · [CLI](docs/user.md) · [开发与技能编写](docs/development.md) · [接入](docs/integration.md) · [安全](docs/security.md) · [上游参考](docs/adr/0001-upstream.md) · [验证报告](docs/verification.md) · [发布准备度](docs/release/readiness.md)

[计划](MASTER_PLAN.md) · [实施状态](IMPLEMENTATION_STATUS.yaml) · [需求](REQUIREMENTS_TRACEABILITY.yaml) · [验证矩阵](VERIFICATION_MATRIX.yaml) · [风险](RISK_REGISTER.md) · [阻塞](BLOCKERS.md) · [决策](DECISIONS.md) · [交接](HANDOFF.md)
