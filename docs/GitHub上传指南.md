# 上传到自己的 GitHub 仓库（一步步照做）

> 当前状态（已完成）：项目目录已建独立 Git 仓库、分支 `main`、首次提交 `1f49bbe`。
> 剩下就是：**在 GitHub 建空仓库 → 关联远程 → 推送**。

---

## 0. 先避开一个坑

你的用户主目录 `C:\Users\pengd` 里也有一个 `git init` 出来的仓库（`master`、无提交）。
**不要在那个目录执行 `git add .`**，否则会把整个用户目录（下载、桌面、缓存）加进去。
本文所有命令都要先进入项目目录：

```bash
cd "C:/Users/pengd/WorkBuddy/“游点主意”微信小程序项目开发"
```

---

## 1. 在 GitHub 网页建一个空仓库

1. 浏览器打开 https://github.com/new （先登录你的账号 `haixing0506`）
2. **Repository name**：填 `youdianzhuyi-miniprogram`（或你喜欢的名字，建议英文/短横线）
3. **Description**：`微信小程序 · 旅游路线规划与景点推荐（课程实训）`
4. 可见性：**Private**（推荐，答辩前别公开）或 Public 都行
5. ⚠️ **不要勾** Add a README / Add .gitignore / Choose a license —— 保持空仓库，否则推送会冲突
6. 点 **Create repository**
7. 创建成功后页面会显示仓库地址，形如：
   - HTTPS：`https://github.com/haixing0506/youdianzhuyi-miniprogram.git`
   - SSH：`git@github.com:haixing0506/youdianzhuyi-miniprogram.git`

---

## 2. 关联远程仓库（二选一）

### 方案 A：HTTPS（最简单，推荐新手）

```bash
cd "C:/Users/pengd/WorkBuddy/“游点主意”微信小程序项目开发"
git remote add origin https://github.com/haixing0506/youdianzhuyi-miniprogram.git
git remote -v          # 确认 origin 已加上
```

### 方案 B：SSH（免每次输 token，需先配密钥）

```bash
ssh-keygen -t ed25519 -C "pdx15625935031@qq.com"     # 一路回车即可
cat ~/.ssh/id_ed25519.pub                            # 复制输出的整行
```

把公钥粘到 GitHub：Settings → SSH and GPG keys → New SSH key → 粘贴 → Add。
然后：

```bash
git remote add origin git@github.com:haixing0506/youdianzhuyi-miniprogram.git
```

---

## 3. 推送（这一步会要你认证）

```bash
git push -u origin main
```

### HTTPS 认证怎么填
- **Username**：`haixing0506`
- **Password**：**不是登录密码**，要填 Personal Access Token（PAT）

**生成 PAT**：GitHub 头像 → Settings → Developer settings → Personal access tokens →
**Tokens (classic)** → Generate new token (classic) →
- Note：`youdianzhuyi-push`
- Expiration：30 days（够答辩用）
- 勾选 **repo**（全部 repo 权限）
- 生成后**立刻复制**（页面关掉就看不到了）

> Windows 一般会弹出 Git Credential Manager 窗口，可直接选 “Sign in with browser” 登录，更省事；
> 若弹出命令行账号密码框，就按上面填 用户名 + PAT。

### SSH 认证
直接 `git push -u origin main` 即可，不用输密码。

---

## 4. 验证

1. 刷新 GitHub 仓库页面，能看到 `app.js`、`pages/`、`cloudfunctions/` 等文件
2. 本地再执行：

```bash
git status          # 应显示 "working tree clean"
git remote -v       # 显示 origin 指向你的仓库
```

---

## 5. 之后每天怎么用（3 条命令）

```bash
cd "C:/Users/pengd/WorkBuddy/“游点主意”微信小程序项目开发"
git add .
git commit -m "feat: 描述你这次改了什么"
git push
```

---

## 6. 常见错误对照

| 报错 | 原因 | 处理 |
|---|---|---|
| `Authentication failed` | 密码位置填了登录密码 | 改用 PAT（勾 repo 权限） |
| `remote origin already exists` | 已加过远程 | `git remote set-url origin <新地址>` |
| `failed to push some refs / non-fast-forward` | 远程仓库不是空的（建库时勾了 README） | `git pull --rebase origin main` 再 push，或删库重建空仓库 |
| `Recv failure: Connection reset` / 443 超时 | 网络问题 | 换网络/开代理；或改用 SSH |
| `src refspec main does not match any` | 本地还没有提交 | `git add . && git commit -m "init"` |
| 提示文件过大 | 误加了 node_modules/图片 | 检查 `.gitignore`，`git rm -r --cached node_modules` |

---

## 7. 这个仓库为什么是安全的

- `.gitignore` 已排除：`node_modules/`、`miniprogram_npm/`、`.workbuddy/`、`project.private.config.json`、系统文件、临时脚本产物
- 全项目**没有 API Key 明文**（`DEEPSEEK_API_KEY` 只存在于云函数环境变量）
- AppID 是公开标识，可以入库
- 已排除 WorkBuddy 的记忆目录（里面有开发日志，不适合公开）

---

## 8. 弹出「CredentialHelperSelector / Select a credential helper」怎么办

这是 Git Credential Manager 发现本机配了多个凭据存储，让你选一个，**不是报错**。

**处理**：
1. 选 **`manager`**
2. 勾上 **`Always use this from now on`**
3. 点 **Select**

之后一般会弹出 GCM 窗口，选 **Sign in with browser** 走浏览器授权最省事。

如果反复弹窗，先看有没有重复配置：

```bash
git config --global --get-all credential.helper
git config --global --unset-all credential.helper
git config --global credential.helper manager
```

若之前存过错误密码，清掉再重试（Windows 凭据管理器）：

```
cmdkey /delete:git:https://github.com
```
