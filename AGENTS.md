# vas-bd-site 协作规则

1. 开工前读 [CONTRIBUTING.md](CONTRIBUTING.md)。仅在贡献者自己的 fork 和任务分支工作，向上游 `main` 提 PR。使用贡献者身份，禁止调用项目负责人的账号、令牌、SSH 凭据或生产连接。未经明确授权不要推送或提 PR。
2. 本项目的开发和 CI 只使用临时生成的合成测试音频。禁止读取、下载或上传真实通话，禁止将音频放入 Git、Git LFS、PR、Issue、聊天、日志、截图附件和构建产物。测试文件在运行时生成，结束时清理。
3. 所有可公开的录音条目集中在 `src/data/recordings.json`。只使用管理员交付的元数据。禁止猜测校验值、外链、临时下载地址以及同名替换。缺少元数据时，报告待交接的 ID 和版本，暂停该条变更。
4. 推送前核对所有新增提交及大文件，不能仅查看最终文件列表。发现误提交时停止推送并通知负责人，不要把敏感内容贴进报告。不得跳过检查或擅自降低保护。
5. 运行 `npm ci`、`npm run build`、`python3 scripts/release.py pack site.zip` 和 `python3 -B -m unittest discover -s scripts -p 'test_*.py'`。按 [录音校验说明](docs/recordings.md) 运行推送前检查。说明失败或未运行的项。
6. 更新工作流、CODEOWNERS、发布逻辑或录音策略时，单独列出影响供审核。生成 PR 后等待 @toboto 审批，不代替用户审批、合并或部署。
