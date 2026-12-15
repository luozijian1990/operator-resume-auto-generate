# 容器启动报 exec format error 应该如何排查？

# 题目：容器启动报 exec format error 应该如何排查？

## 面试官考察点

- 是否理解 `exec format error` 是内核无法执行入口文件或命令。
- 能否同时排查架构不匹配、脚本 shebang、执行权限、CRLF 和 ENTRYPOINT/CMD。
- 是否知道多架构镜像构建和发布时如何显式指定平台。

## 回答思路

1. 先确认报错发生在容器入口命令执行阶段，保留 `docker logs`、`inspect` 和镜像信息。
2. 先查架构：镜像 OS/Architecture、manifest、构建平台和运行节点架构是否一致。
3. 再查入口文件：shebang、LF 换行、可执行权限、解释器路径和 Dockerfile 的 exec/shell 写法。

## 标准答案

`exec format error` 表示 Linux 内核无法按当前格式执行容器入口文件。最常见原因是镜像架构与宿主机架构不匹配，例如在 arm64 机器构建的镜像被部署到 amd64 节点，或者 manifest 指向了错误平台。排查时先查看宿主机架构和镜像架构，再看镜像是否有多平台 manifest。

如果架构没问题，就检查入口脚本。脚本第一行必须有正确 shebang，例如 `#!/bin/sh` 或 `#!/usr/bin/env bash`；脚本要有执行权限；文件换行不能是 Windows CRLF；解释器路径必须存在。Dockerfile 里 `ENTRYPOINT` 和 `CMD` 的写法也会影响执行，推荐 exec form，例如 `ENTRYPOINT ["/app/entrypoint.sh"]`，避免 shell 解析带来的差异。

处理方式是按原因修复：架构错误就用 `docker buildx build --platform linux/amd64` 或发布多架构镜像；脚本问题就补 shebang、改 LF、加执行权限、确认解释器安装。不要只在运行节点上反复重启容器，入口文件格式不对时重启不会恢复。

## 简短回答

先查镜像架构是否和运行节点一致，再查入口脚本的 shebang、LF 换行、执行权限、解释器路径和 ENTRYPOINT/CMD 写法。架构问题用 buildx 指定 `--platform` 或发布多架构镜像，脚本问题在镜像构建阶段修复。

## 实战场景

开发在 Apple Silicon 上本地构建镜像后推到仓库，x86_64 生产节点启动时报 `exec format error`。排查 `docker image inspect` 显示镜像是 arm64，CI 改为 `docker buildx build --platform linux/amd64` 后恢复。

## 常见追问

### 追问 1：如何不启动入口进容器检查文件？

可以覆盖 entrypoint 启动 shell，例如 `docker run --rm -it --entrypoint sh <image>`，前提是镜像里有 shell。

### 追问 2：CRLF 为什么会导致执行失败？

脚本 shebang 末尾带 `\r` 时，内核会尝试寻找类似 `/bin/sh\r` 的解释器路径，导致无法执行。

### 追问 3：多架构镜像如何发布？

用 buildx 构建并推送 manifest list，例如指定 `linux/amd64,linux/arm64`，让不同架构节点拉到匹配镜像。

## 易错点

- 只查文件权限，不看镜像架构和 manifest。
- 入口脚本没有 shebang，却依赖交互 shell 的行为。
- 在本地构建时没指定平台，把开发机架构带到生产镜像。

## 相关命令 / 配置 / 示例

```bash
uname -m
docker image inspect app:bad --format '{{.Os}}/{{.Architecture}}'
docker buildx imagetools inspect registry.example.com/app:1.0
docker run --rm -it --entrypoint sh app:bad
file entrypoint.sh
sed -n '1p' entrypoint.sh
```

```Dockerfile
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh
ENTRYPOINT ["/app/entrypoint.sh"]
```
