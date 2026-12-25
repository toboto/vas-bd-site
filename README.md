# 米米智能外呼推广页

[vas-bd-site](https://github.com/toboto/vas-bd-site) 是面向汽车服务门店的产品展示和场景录音试听站。使用 Next.js、React 和 TypeScript，构建后只需静态文件服务器。页面不调用真实外呼接口。

## 参与开发

请先阅读 [协作规范](CONTRIBUTING.md) 和 [Agent 说明](AGENTS.md)。使用自己的账号和完整的干净克隆，在 fork 的任务分支提交修改。项目负责人审核后才能合并到 `main`。不要授权 Agent 使用项目负责人的 Git 凭据或生产服务器账户。

仅在核对过本项目的钩子内容后，启用仓库级推送前检查。已有本地钩子时请先整合，避免覆盖。

```sh
git config --local core.hooksPath .githooks
python3 -I -B scripts/audio_policy.py --head "$(git rev-parse HEAD)"
```

## 本地开发

使用 Node.js 22 或 24 和 npm。在项目根目录运行以下命令。

```sh
npm ci
npm run dev
```

打开 [本地开发页](http://127.0.0.1:3000)。要验证静态导出，运行以下命令并访问 [静态预览](http://127.0.0.1:8080)。

```sh
npm run build
npm run preview
```

预览服务支持 HTTP Range。端口已占用时可使用 `PORT=8088 npm run preview`。所有资源均使用域名根路径，网页保留原来的 `noindex, nofollow` 设置。

## 更新内容

| 内容 | 位置 |
| --- | --- |
| 介绍、优势、使用流程及常见问题 | [src/app/page.tsx](src/app/page.tsx) |
| 样式和响应式布局 | [src/app/globals.css](src/app/globals.css) |
| 录音播放器 | [src/components/RecordingStudio.tsx](src/components/RecordingStudio.tsx) |
| 场景标题、分类、路径、秒数和波形 | [src/data/recordings.json](src/data/recordings.json) |
| 产品图和产品介绍 | `public/images/product-hero.webp`、`public/product-introduction.pdf` |

录音单独管理。克隆后无需录音即可构建。开发和 CI 只使用运行时生成的合成样本，真实通话不要放进工作区。试听时可在独立的临时预览目录映射合成样本，检查切换、暂停、拖动进度和倍速播放。

不要分享本地 `out/`。发布包只接受批准的静态资源和录音清单，包含音频时会失败。录音审批台账保留在服务器。参见[录音交接与校验](docs/recordings.md)。

## 发布

推送到 `main` 或提交 PR 会运行 [Site 工作流](.github/workflows/site.yml) 的 `audio-policy` 和 `build`。默认不自动发布。服务器准备、手动发布和回滚步骤见[部署说明](docs/deploy.md)。
