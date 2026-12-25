# 米米智能外呼推广页

[vas-bd-site](https://github.com/toboto/vas-bd-site) 是面向汽车服务门店的产品展示和场景录音试听站。使用 Next.js、React 和 TypeScript，构建后只需静态文件服务器。页面不调用真实外呼接口。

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

录音单独管理。要在本机试听，将审核过的 MP3 按清单放入 `public/audio/`，再构建或启动开发服务。仅克隆仓库不含这 7 个文件，页面可以构建，试听需要另备录音。替换内容时同步更新时长和波形，试听时检查切换、暂停、拖动进度和倍速播放。

不要提交录音或直接分享本机构建的 `out/`，其中会包含本地录音。正式发布由脚本打包，发布包只包含网页、图片、PDF 和所需音频的文件名。

## 发布

推送到 `main` 或提交 PR 会运行 [Site 工作流](.github/workflows/site.yml)。默认不自动发布。服务器准备、手动发布、开启自动发布和回滚步骤见[部署说明](docs/deploy.md)。
