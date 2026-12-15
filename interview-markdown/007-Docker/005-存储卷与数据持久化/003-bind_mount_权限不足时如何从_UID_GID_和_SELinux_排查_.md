# bind mount 权限不足时如何从 UID/GID 和 SELinux 排查？

# 题目：bind mount 权限不足时如何从 UID/GID 和 SELinux 排查？

## 面试官考察点

- 是否能从容器运行用户、宿主机目录 owner/mode/ACL 和挂载读写属性排查。
- 是否理解 Linux 权限看 UID/GID 数字，不看用户名字符串。
- 是否知道 SELinux/AppArmor、rootless 和只读挂载对 bind mount 的影响。

## 回答思路

1. 先确认报错是读失败、写失败，还是安全策略拒绝。
2. 检查容器内进程 UID/GID、宿主机目录权限、ACL、挂载参数和只读标志。
3. 按最小权限修复，必要时处理 SELinux 标签，避免 `chmod 777` 和 `--privileged`。

## 标准答案

bind mount 把宿主机目录直接挂进容器，权限判断仍由宿主机文件系统和内核安全策略决定。第一步要确认容器里应用以哪个 UID/GID 运行，可以看 `docker exec <container> id`、`docker inspect .Config.User` 或镜像 Dockerfile 的 `USER`。第二步在宿主机看目录 owner、group、mode、ACL，以及容器挂载是否带了 `:ro`。Linux 权限按数字 UID/GID 判断，容器内外用户名相同不代表权限相同。

如果普通权限看起来正确但仍然 `permission denied`，要检查 SELinux/AppArmor。SELinux 环境中，宿主机目录可能缺少允许容器访问的上下文，Docker/Podman 还可能需要 `:z`、`:Z` 或手工 `semanage fcontext`、`restorecon`。rootless 容器还要考虑 user namespace 映射，宿主机上看到的实际 UID 可能不是容器内显示的 UID。

修复应控制在具体目录和具体用户范围内。常见做法是将目录 owner 调整为容器应用 UID/GID、给对应组或 ACL 授权、去掉不必要的只读挂载，或为 SELinux 设置正确标签。不建议用 `chmod -R 777`、把应用改成 root 或加 `--privileged`，这些会把一个权限问题变成宿主机安全问题。

## 简短回答

先看容器进程 UID/GID，再看宿主机目录权限、ACL、`:ro` 和 SELinux/AppArmor。按最小权限调整 owner、组、ACL 或安全标签，不用 777、root、privileged 粗暴解决。

## 实战场景

Nginx 容器挂载 `/data/nginx/cache` 后无法写缓存。检查发现 worker UID 是 101，宿主机目录是 root:root 且 `700`。只对缓存目录授权给 UID 101 或对应组，并验证容器内能创建文件，不改整个 `/data`。

## 常见追问

### 追问 1：为什么容器内外用户名一样仍没权限？

内核看 UID/GID 数字。容器内 `app` 可能是 10001，宿主机 `app` 可能是 1000，名字相同不代表权限匹配。

### 追问 2：SELinux 导致的拒绝怎么判断？

可以查看审计日志或临时验证标签问题；修复时为挂载目录设置适合容器访问的上下文，而不是直接关闭 SELinux。

### 追问 3：只读挂载会表现成什么？

读文件正常，但创建、修改、删除会失败。需要确认业务是否确实需要写入，如果需要，只开放必要目录的读写权限。

## 易错点

- 用 `chmod -R 777` 覆盖业务数据目录。
- 只看用户名，不核对 UID/GID 数字。
- 忽略 `:ro`、SELinux/AppArmor 或 rootless UID 映射。

## 相关命令 / 配置 / 示例

```bash
docker exec app id
docker inspect app --format '{{.Config.User}}'
docker inspect app --format '{{json .Mounts}}'
ls -ldn /data/app
getfacl /data/app

# 示例：只给目标应用目录授权，执行前确认数据归属
chown 10001:10001 /data/app
```

```bash
# SELinux 环境示例，需按发行版工具和策略确认
semanage fcontext -a -t container_file_t '/data/app(/.*)?'
restorecon -Rv /data/app
```
