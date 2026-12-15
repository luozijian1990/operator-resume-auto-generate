# 容器内 root 和宿主机 root 是什么关系，风险在哪里？

# 题目：容器内 root 和宿主机 root 是什么关系，风险在哪里？

## 面试官考察点

- 是否理解默认情况下容器内 root 往往映射宿主机 UID 0。
- 能否解释 namespace、capabilities、user namespace remap 对权限边界的影响。
- 是否能把非 root 运行、目录权限、挂载和 SELinux/AppArmor 结合起来排障。

## 回答思路

1. 先说明默认映射关系：未启用 user namespace remap 时，容器内 root 通常就是宿主机 UID 0 的进程。
2. 解释为什么它不是完整宿主机 root：namespace 视图、capability 裁剪、seccomp 和 LSM 仍会限制它。
3. 给出生产做法：镜像使用 `USER`，运行时限制能力和挂载，必要时启用 user namespace 或 Rootless。

## 标准答案

默认 Docker 环境如果没有启用 user namespace remap，容器内 root 的 UID 通常是宿主机上的 0。它运行在容器的 namespace 里，所以看到的是隔离后的文件系统、进程和网络视图；同时 Docker 默认会裁剪部分 capabilities，并应用 seccomp、AppArmor 或 SELinux 策略。因此容器 root 不等于可以直接管理整台主机。

风险在于隔离边界是配置出来的，不是用户名字本身保证的。一旦容器使用 `--privileged`、添加高危 capability、挂载宿主机根目录、设备目录、Docker socket 或敏感数据目录，容器内 root 就可能对宿主机文件、设备和控制面产生实质影响。即使没有逃逸，root 进程写入 bind mount 时也可能在宿主机留下 root 拥有的文件，导致后续应用或备份权限异常。

生产中应尽量在镜像里创建普通用户并用 `USER` 运行应用，宿主机挂载目录提前按 UID/GID 授权。运行时不要用 privileged，按需添加 capability，必要时启用 user namespace remap，把容器 root 映射成宿主机非 0 UID。对需要写入的路径用单独 volume，对不需要写入的挂载加 `:ro`，同时保留 LSM 策略。

## 简短回答

未启用 user namespace remap 时，容器内 root 通常对应宿主机 UID 0，但被 namespace、capabilities、seccomp 和 LSM 限制。它不是完整宿主机 root；可一旦给了 privileged、Docker socket 或敏感挂载，风险会急剧放大。生产应非 root 运行、最小 capability、最小挂载，并按 UID/GID 管理目录权限。

## 实战场景

应用改成非 root 后无法写宿主机挂载的日志目录。处理时先在容器内执行 `id` 确认 UID/GID，再把宿主机目录 owner 调整为对应 UID，或者使用 init 过程创建目录；不通过加 `--privileged` 解决写权限问题。

## 常见追问

### 追问 1：为什么容器 root 有时也写不了挂载目录？

宿主机目录权限、只读挂载、SELinux/AppArmor 策略和 user namespace 映射都会参与判断，容器内显示 root 不代表绕过这些限制。

### 追问 2：Dockerfile 的 `USER` 指令和 `docker run --user` 有什么区别？

`USER` 是镜像默认运行身份，`--user` 是运行时覆盖。生产通常在镜像内声明默认用户，部署时根据挂载权限再做显式覆盖。

### 追问 3：user namespace remap 能消除所有 root 风险吗？

不能。它能降低容器 root 映射到宿主机 root 的风险，但仍要控制 capabilities、挂载、设备访问和 daemon socket。

## 易错点

- 认为“在容器里是 root”必然安全或必然等于宿主机 root，两个极端都不准确。
- 非 root 改造只改 Dockerfile，不处理宿主机挂载目录 UID/GID。
- 遇到权限问题直接加 privileged，扩大了攻击面。

## 相关命令 / 配置 / 示例

```bash
docker exec app id
docker inspect app --format '{{.Config.User}} {{.HostConfig.Privileged}} {{json .HostConfig.Binds}}'
docker run --rm --user 1000:1000 -v /srv/app/logs:/logs:rw app:1.0 sh -c 'id && touch /logs/probe'
```

```Dockerfile
RUN addgroup -S app && adduser -S -G app -u 1000 app
USER app
```
