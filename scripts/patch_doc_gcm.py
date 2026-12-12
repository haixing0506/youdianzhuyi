# -*- coding: utf-8 -*-
import io

p = 'docs/GitHub上传指南.md'
t = io.open(p, encoding='utf-8').read()

add = '''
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
'''

if 'CredentialHelperSelector' not in t:
    t = t + add
    io.open(p, 'w', encoding='utf-8').write(t)
    print('doc updated')
else:
    print('already there')
