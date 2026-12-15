# GitLab Runner 在生产中可以从哪些方面优化？

# 题目：GitLab Runner 在生产中可以从哪些方面优化？

## 面试官考察点

- 围绕“GitLab Runner 优化”，是否能解释 stages、jobs、rules、cache、artifacts、environment、include 和 Runner executor。
- 是否知道 cache 与 artifacts、protected variables 与 protected environment 的区别。
- 能否从镜像、并发、缓存、标签和权限上优化 Runner。

## 回答思路

1. 先讲 executor 选型的三条路：Docker executor（默认推荐，job 在干净容器中运行、隔离好可复现），Kubernetes executor（适合弹性扩容、大规模多租户场景），Shell executor（无隔离、易污染，仅限受控的非常规场景如访问宿主机特定设备）。
2. 再讲构建加速的工程手段：cache 缓存依赖目录（key 绑定 lockfile hash + 语言版本）、基础镜像预装工具链减少每次 `apt/pip install`、Docker 构建用 BuildKit + registry mirror 就近拉取、测试按模块 split 并行缩短墙钟时间、设置 workspace 清理策略避免磁盘撑满。
3. 最后讲安全隔离的硬约束：普通分支的 job 只能跑在 `ci-trusted` 标签的 Runner 上，生产部署 job 跑在 `prod-only` 标签的 Runner 上。protected variables 和 protected environment 配合防止开发者绕过审批访问生产密钥。

## 标准答案

GitLab Runner 优化从 executor、镜像、缓存、并发和安全隔离入手。Docker executor 适合通用构建，Kubernetes executor 适合弹性扩容，shell executor 只能用于受控环境。基础镜像应预装稳定工具链，减少每次安装依赖。

性能上使用 cache、Docker layer cache、BuildKit、并行测试、按 tag 路由专用 Runner、自动清理 workspace、设置 concurrent 和 timeout。安全上使用 protected runner、protected variables 和 protected environment，避免普通分支访问生产部署能力。

## 简短回答

围绕“GitLab Runner 优化”，重点说明它在交付链路中的位置、生产落地方式、风险控制和可验证结果。回答要落到具体工具、命令、配置或指标。

## 实战场景

项目通过 .gitlab-ci.yml 拆出 test、build、deploy 三段，Runner 使用缓存加速依赖安装，artifacts 保存测试报告，prod environment 要求手动审批和受保护变量。

## 常见追问

### 追问 1：Runner 并发开太高会出现什么问题？

并发过高会耗尽 Runner 机器的 CPU、内存、磁盘 I/O 和网络带宽，导致所有构建变慢、超时甚至 OOM 被 kill。不同项目互相抢占资源造成不可预期的构建失败。解决：按团队和任务类型拆分 Runner 池，设置 concurrent 上限，监控机器资源水位，关键项目分配专用 Runner。

### 追问 2：Docker、Kubernetes、Shell executor 怎么选？

Docker executor 是通用默认，每个 job 在干净容器里跑，隔离好、可复现，适合大多数构建。Kubernetes executor 用 Pod 承载 job，能按需弹性扩容，适合流量波动大、需要水平扩展的规模化场景。Shell executor 直接在 Runner 宿主机执行，没有隔离、易污染环境且有安全风险，只能用于受控的特殊场景（如必须访问宿主特定资源）。选型核心是隔离性和弹性需求，常态优先 Docker，规模化上 Kubernetes，Shell 谨慎使用。

### 追问 3：怎么优化构建缓存和镜像，让 Runner 跑得更快？

依赖层面用 cache 缓存 npm/Maven/Gradle 目录，按 lock 文件做 cache key 提高命中率。镜像构建用 BuildKit + layer cache，把不常变的依赖安装层前置以复用缓存；基础镜像预装稳定工具链，避免每次现装。测试可并行拆分缩短墙钟时间。再配合就近的缓存/镜像仓库（如私有 registry、本地缓存代理）减少拉取耗时，整体把“每次都从零开始”的浪费降到最低。

## 易错点

- 回答“GitLab Runner 优化”时只背定义，没有落到生产约束。
- 把 cache 当发布制品。
- 普通分支能访问生产变量。

## 相关命令 / 配置 / 示例

```yaml
stages: [test, build, deploy]
cache:
  key: { files: [package-lock.json] }
  paths: [.npm/]
test:
  stage: test
  script: npm ci --cache .npm && npm test
build:
  stage: build
  script: docker build -t $CI_REGISTRY_IMAGE:$CI_COMMIT_SHA .
deploy-prod:
  stage: deploy
  environment: production
  when: manual
  rules:
    - if: '$CI_COMMIT_BRANCH == "main"'
```
