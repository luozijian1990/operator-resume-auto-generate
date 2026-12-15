# `latest` 标签到底表示什么，生产为什么不该依赖它？

# 题目：`latest` 标签到底表示什么，生产为什么不该依赖它？

## 面试官考察点

- 是否清楚 `latest` 只是个普通可变 tag，和"最新发布"没有任何强制关系。
- 能否说出依赖 `latest` 给回滚、审计、多节点一致性带来的具体风险。
- 知不知道本地已有 `latest` 时 daemon 的 pull 行为（按 digest 比对）。

## 回答思路

1. 先纠正认知：`latest` 不是版本，只是默认补全的标签名。
2. 推演它在 CI 反复覆盖下，如何破坏回滚和节点一致性。
3. 给出替代方案：唯一不可变 tag + digest，`latest` 顶多当别名。

## 标准答案

`latest` 是个被严重误解的标签。它不是"最新版本"的语义保证，只是当镜像名不带 tag 时 Docker 默认补上的那个标签名而已。维护者完全可以把一个很旧的镜像打成 `latest`，也可以反复用同一个 `latest` 覆盖不同内容——它本质就是个可变指针。

依赖 `latest` 的真正代价在发布和回滚环节。如果 CI 每次构建都推一个 `latest` 覆盖上去，那么仓库里这个标签的内容一直在变，节点本地缓存和仓库可能指向不同 image ID；真出事要回滚时，你根本找不到"上一版"对应的镜像，因为它的标签早被覆盖了。审计同样困难，事后无法回答"那天线上跑的到底是哪份代码"。

正确做法是发布时打唯一且不可变的 tag（语义化版本、Git SHA、构建号），生产部署进一步用 `image@sha256:...` 锁 digest 保证各节点拉到完全一致的内容，`latest` 最多作为指向当前稳定版的别名。还要注意本地已有 `latest` 时，`docker pull` 会比对远端 digest，digest 不变就不重新下载，所以不强制 pull 或不锁 digest 的节点可能长期跑着旧的 `latest`。

## 简短回答

`latest` 不是"最新版"，只是不带 tag 时默认补全的可变标签。CI 反复覆盖它会让节点和仓库内容不一致、回滚找不到上一版、事后无法审计。发布要用 Git SHA 等不可变 tag，生产锁 digest，`latest` 顶多当别名。

## 实战场景

一次紧急回滚，团队想退回到"昨天那版"，结果发现部署一直用 `app:latest`，而 CI 昨晚又推了一次把 `latest` 覆盖了，仓库里再也没有昨天那份镜像的可追溯引用。只能从某个节点本地缓存里捞出旧 image ID 救急。事后改为每次发布打 Git SHA tag 并记录 digest。

## 常见追问

### 追问 1：CI 每次都 build 一个 `latest` 推上去会带来什么隐患？

同一个 `latest` 被反复覆盖，节点本地缓存和仓库内容会不一致，回滚时根本找不到上一版对应的镜像；应该每次发布打唯一不可变 tag（版本号或 Git SHA），`latest` 最多作为别名。

### 追问 2：已经在用 `latest` 部署了，怎么知道线上实际跑的是哪一版？

用 `docker inspect <container> --format '{{.Image}}'` 拿到运行的 image ID，再 `docker image inspect` 看它的 `RepoDigests`，把 digest 和构建记录对应起来，才能确定真实版本。

### 追问 3：`docker pull nginx:latest` 后本地已有，会不会自动更新到新内容？

不会自动更新。本地已有同名 tag 时 daemon 会比对远端 digest，只有 digest 变化才重新拉；若 CI 不强制 `pull` 或不锁 digest，节点可能长期用着旧的 `latest`。

## 易错点

- 把 `latest` 理解成"仓库里最新的镜像"，实际它和发布时间无关。
- 部署只写 `latest`，回滚时才发现没有可追溯的历史版本。
- 以为重新 `docker run` 会自动用上新 `latest`，其实本地缓存 digest 没变就不更新。

## 相关命令 / 配置 / 示例

```bash
docker pull nginx:latest
docker image inspect nginx:latest --format '{{index .RepoDigests 0}}'
docker pull nginx@sha256:<digest>
docker tag registry.example.com/app/api:git-8f31a2 registry.example.com/app/api:prod
```
