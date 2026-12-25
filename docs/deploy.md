# 把推广页发布到 bd.akimimi.com

默认只构建和检查。首次发布前，确认录音可公开试听。MP3 不进入 Git 和 Actions 产物，**上线后任何访客仍可直接访问或下载录音**。以下用 `/data0/htdocs/vas-bd-site` 举例，最终路径只需在服务器的 SSH 配置、目录和 Nginx 中同步替换。

## 1. 准备服务器和录音

服务器需要 Nginx、OpenSSH 和 Python 3.6+ 标准库，建议使用系统仍维护的版本。Runner 需要能直接访问服务器的 SSH 端口。仅内网可达时应使用已有的受控网络通道。

用管理员账号准备一个无 sudo 权限、有正常 shell 的独立用户（示例为 `bddeploy`，同名组），把 `scripts/release.py` 传到服务器后执行以下命令。请选用全新的独立站点目录，不使用软链接。

```sh
root=/data0/htdocs/vas-bd-site
sudo install -d -m 755 -o bddeploy -g bddeploy "$root" "$root/releases"
sudo install -d -m 755 "$root/shared" "$root/shared/audio" /usr/local/libexec
sudo install -m 644 -o root -g root scripts/release.py /usr/local/libexec/vas-bd-site.py
```

首次使用平时的运维账号从本地项目目录上传审核过的录音。将示例中的 SSH 别名换成实际配置，若运维账号无权写入目标目录，先上传至个人目录，再由管理员用 `install -m 644` 放入目标目录。

```sh
scp public/audio/*.mp3 ops-host:/data0/htdocs/vas-bd-site/shared/audio/
```

部署用户和 Nginx 进程都需要有权读取这 7 个文件、遍历上级目录和访问软链接。发布时按 `src/data/recordings.json` 逐一检查文件存在、非空且部署用户可读，缺失会中止切换。替换同名录音会立即影响所有版本。

## 2. 配置受限的发布密钥

在可信电脑上生成专用密钥，私钥放在仓库外，供 Actions 非交互使用。

```sh
ssh-keygen -t ed25519 -N '' -f ~/.ssh/vas-bd-actions
```

把以下内容作为一整行写入 `bddeploy` 的 `~/.ssh/authorized_keys`，用生成的公钥完整替换末尾占位部分。确认 `.ssh` 目录和文件的权限分别为 700 和 600，所有者为该用户。此密钥[只能调用接收脚本](https://man.openbsd.org/sshd.8#AUTHORIZED_KEYS_FILE_FORMAT)，不能用于上传录音或开 shell。

```text
restrict,command="/usr/bin/python3 -I /usr/local/libexec/vas-bd-site.py deploy /data0/htdocs/vas-bd-site" ssh-ed25519 AAAA... vas-bd-actions
```

在 GitHub 仓库 Settings → Environments 新建 [production 环境](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)，只允许 `main` 分支部署，可加人工审批。添加以下 Environment secrets。

| 名称 | 填写内容 |
| --- | --- |
| `DEPLOY_HOST` | Runner 可访问的 SSH 主机名或 IP |
| `DEPLOY_PORT` | 实际 SSH 端口，默认 22 |
| `DEPLOY_USER` | `bddeploy` |
| `DEPLOY_KEY` | `~/.ssh/vas-bd-actions` 的私钥全文，保留换行 |
| `DEPLOY_KNOWN_HOSTS` | 经可信控制台核实的主机公钥行。标准端口用 `主机 ssh-ed25519 AAAA...`，其他端口用 `[主机]:端口 ssh-ed25519 AAAA...`。主机名与 `DEPLOY_HOST` 一致，公钥取自服务器 `/etc/ssh/ssh_host_ed25519_key.pub` |

## 3. 发布和验收

1. 在 Actions → Site → Run workflow 选择 `main`。通过构建、静态资源校验和服务器录音检查后，脚本将 `current` 原子切换到新版本。脚本本身升级时需由管理员重新安装。
2. 将 `bd.akimimi.com` 的 A 记录指向站点公网入口，确认 80、443 可达。把 [Nginx 示例](nginx.conf.example) 加入现有配置，确认 `http` 已加载 `mime.types`，执行 `sudo nginx -t && sudo nginx -s reload`。配置已有证书和 HTTPS 跳转，或使用 [Certbot](https://eff-certbot.readthedocs.io/en/stable/using.html) 的 `sudo certbot --nginx --redirect -d bd.akimimi.com`。
3. 执行以下检查。首页和 PDF 应为 200，音频为 206 和 `audio/mpeg`。用手机打开网页，逐段测试播放和拖动。
4. 验收通过后，如希望每次推送到 `main` 都发布，在 Settings → Secrets and variables → Actions → Variables 新增**仓库变量** `AUTO_DEPLOY=true`。删除它即可恢复手动发布。PR 始终只做构建检查。

```sh
curl -fsSI https://bd.akimimi.com/
curl -fsSI https://bd.akimimi.com/product-introduction.pdf
curl -fsS -D - -o /dev/null -r 0-1 https://bd.akimimi.com/audio/insurance-wechat.mp3
```

## 回滚

暂时停用自动发布，确认没有正在部署的任务。在服务器用运维账号选择 `releases/` 下已验证的版本，执行以下命令。历史版本保留在服务器，可按磁盘用量清理未使用的版本。

```sh
cd /data0/htdocs/vas-bd-site
ls -lt releases
version='替换为旧版本目录名'
test -f "releases/$version/index.html" &&
  sudo -u bddeploy ln -s "releases/$version" current.rollback &&
  sudo -u bddeploy mv -Tf current.rollback current
```
