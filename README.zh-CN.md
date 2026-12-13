# JCHENG Agent Harness

实验版 · 0.1.1 本地预览 · 2026-12-13。[English](README.md)

JAH 校验结构化工程契约，选择已锁定的技能与流程，从指定 Git 提交导出文件，在隔离环境中执行有界检查，核对签名证据。运行不需要模型 API、常驻编排器、ROS 或机器人。**独立验收和发布仍阻断**。详见[验证报告](docs/verification.md)和[真实仓试点](docs/pilot.md)。

## 本地使用

在仓根执行以下命令。离线依赖包位于同级工作区，请使用新的虚拟环境。

```bash
bash tools/install.sh .venv ../.local/wheels
.venv/bin/jah doctor --repo .
.venv/bin/jah task validate --task tests/fixtures/task.json
.venv/bin/jah route --task tests/fixtures/task.json
.venv/bin/jah domain --kind playbook --input tests/fixtures/task.json
.venv/bin/python -B -m unittest discover -s tests -v
```

示例任务里的摘要只供格式验证。测试会创建真实本地提交、临时密钥，并绑定实际检查脚本的摘要。完整比较流程见[试点说明](docs/pilot.md)。试点输出仅限本地，示例文档没有授权效力。

## 文档

[架构](docs/architecture.md) · [安装及回滚](docs/install.md) · [CLI 和领域接口](docs/user.md) · [开发及技能编写](docs/development.md) · [接入](docs/integration.md) · [安全](docs/security.md) · [上游参考](docs/adr/0001-upstream.md) · [归属说明](third_party/NOTICE.md) · [发布准备度](docs/release/readiness.md)

本地恢复材料包括[计划](MASTER_PLAN.md)、[实施状态](IMPLEMENTATION_STATUS.yaml)、[需求](REQUIREMENTS_TRACEABILITY.yaml)、[验证矩阵](VERIFICATION_MATRIX.yaml)、[风险](RISK_REGISTER.md)、[阻塞](BLOCKERS.md)、[决策](DECISIONS.md)和[交接](HANDOFF.md)。项目自身许可证待仓主决定。
