# CI/CD Runner、Agent 和队列容量应该如何规划和优化？

# 题目：CI/CD Runner、Agent 和队列容量应该如何规划和优化？

## 面试官考察点

- 能否用具体公式估算 Runner 数量：Runner 数 = (峰值并发 × 平均 job 时长) / (目标排队时长 + 平均 job 时长) × 冗余系数，并说明每个变量的取数来源和最容易估错的变量（峰值并发、缓存命中率对时长的影响）。
- 能否给出队列拥堵的五类根因排查顺序（Runner 资源不足→镜像拉取慢→依赖未缓存→队列未按标签分流→测试超时），并为每类根因给出诊断命令和优化方向。
- 能否设计 Runner 安全隔离策略：生产部署必须用 tagged protected runner（与 CI runner 分离），CI runner 不持有生产集群凭据，特殊硬件（iOS/内核模块）使用裸机 runner 并限制调度范围。

## 回答思路

1. 先给出容量估算公式，说明从监控数据（Prometheus/Grafana）中怎样取峰值并发、P50/P95 job 时长、当前排队时长，代入公式得到基准值再加冗余。
2. 再列出队列拥堵的五类根因排查顺序，按"先看资源利用率→再看网络/IO→再看缓存→再看队列分流→最后看测试代码"的路径，每类给一个诊断命令（如 `docker system df` 看镜像层缓存、`time docker pull` 看拉取耗时）。
3. 最后给出 Runner 隔离的实践：CI runner 用 shared tag、CD runner 用 protected tag 且放在独立节点池、硬件 runner 用裸机且标签窄范围匹配，并说明凭据隔离的配置示例。

## 标准答案

Runner/Agent 选择取决于任务类型、隔离级别和资源需求。普通 lint、单测适合容器 executor；Docker build 可用 DinD、BuildKit 或专用构建机；iOS、内核模块、特殊硬件测试可能需要裸机；生产部署必须用受保护 Runner，只允许受保护分支和环境变量使用。

容量规划按提交峰值、平均 job 时长、并行度和 SLA 估算。优化队列不要只加机器，还要拆分并行 job、缓存依赖和镜像层、取消过期 pipeline、为重任务打专用 tag、设置 job timeout 和团队配额。队列拥堵时要分清是 Runner 不足、锁资源、镜像拉取慢还是测试本身太慢。

## 简短回答

Runner 数 = (峰值并发 × 平均 job 时长) / (目标排队 + 平均时长) × 冗余系数。队列堵了先别加机器——按这个顺序排查：看 Runner CPU/内存是不是满了，看镜像拉取耗时（`docker pull` 一次多久），看 node_modules/Maven 依赖有没有缓存命中，看长任务是否堵了短任务（分 tag 队列），看测试本身是不是超时。CI 和 CD Runner 必须隔离——生产部署用 tagged protected runner，CI job 不能拿生产凭据。iOS 或内核模块测试用裸机 runner。

## 实战场景

团队把"CI/CD 执行资源、Runner 选择与队列容量"纳入标准流水线，明确触发条件、质量门禁、制品版本、审批和回滚路径，避免靠个人经验临场操作。

## 常见追问

### 追问 1：加了 3 台 Runner 队列还是堵。除了 Runner 数量不够，还有哪三种常见根因？怎么排查？

常见三种根因：① 镜像拉取慢——每次 job 都从头拉基础镜像，网络带宽打满，应检查缓存命中率和 registry 带宽；② 依赖下载未缓存——node_modules、Maven 依赖每次全新下载，应启用依赖缓存或分层构建；③ 队列设计不合理——所有 job 挤在同一队列等待，长任务阻塞短任务，应拆分 tag/队列并为不同任务类型设置独立容量。排查顺序：先看 Runner 侧的 CPU/内存/网络利用率，再看 job 时间线中下载和构建各占多少。

### 追问 2：团队用同一批 shared runner 既跑 CI（构建+测试）又跑 CD（生产部署）。安全风险在哪？应该怎么隔离？

风险在于：普通开发者的 CI job 可以和生产部署共享同一执行环境，一个恶意的构建脚本或依赖可能窃取生产凭证、访问生产集群。隔离方案：生产部署必须使用受保护 Runner（tagged runner），只监听受保护分支，并使用独立的环境变量 scope；CI Runner 不应持有任何生产权限。

### 追问 3：从 5 人团队扩展到 50 人，你怎么估算需要多少 Runner？估算公式里哪几个变量最容易估错？

估算公式：Runner 数 = (峰值并发提交数 × 平均 job 时长) / (目标排队时间 + 平均 job 时长) × 冗余系数。最容易估错的变量：① 峰值并发提交数——团队规模增长后提交模式会变，不是线性增长；② 平均 job 时长——新加入的测试和扫描会显著拉长时间；③ 缓存命中率——高估缓存效果导致 Runner 估算不足。建议用当前数据作为基准，按月调整而非一次估算管一年。

## 易错点

- 回答"CI/CD 执行资源、Runner 选择与队列容量"时只背定义，没有落到生产约束。
- 把 CI/CD 等同于某个工具 job。
- 每个环境重新构建，破坏制品一致性。

## 相关命令 / 配置 / 示例

```toml
# /etc/gitlab-runner/config.toml: 分层 Runner 配置
[[runners]]
  name = "ci-shared-runner"
  executor = "docker"
  limit = 10                                  # 单机最大并发
  [runners.docker]
    image = "alpine:latest"
    privileged = false                        # CI runner 不用特权模式
    volumes = ["/cache"]                      # 依赖缓存挂载
    pull_policy = "if-not-present"            # 优先用本地缓存镜像
  [runners.cache]
    Type = "s3"                               # 分布式缓存共享
    Shared = true
    [runners.cache.s3]
      BucketName = "runner-cache"
      BucketLocation = "us-east-1"

[[runners]]
  name = "cd-protected-runner"
  executor = "docker"
  limit = 2                                   # 生产部署限制并发
  tag_list = ["prod-deploy"]                  # 仅匹配受保护 job
  [runners.docker]
    image = "alpine:latest"
    privileged = false
```
```bash
# 队列拥堵诊断命令集
# 1. 看 Runner 资源使用
docker stats --no-stream $(docker ps -q --filter "name=runner")

# 2. 看镜像拉取耗时（测试 registry 延迟）
time docker pull registry.example.com/node:18-alpine

# 3. 看缓存命中率
du -sh /cache/node_modules /cache/.m2 2>/dev/null
find /cache -type f -mtime +7 -ls | head -20   # 找出长期未用的缓存

# 4. 看 GitLab Runner 队列状态
curl -s --header "PRIVATE-TOKEN: $GITLAB_TOKEN" \
  "${CI_API_V4_URL}/runners/${RUNNER_ID}/jobs?status=running" | jq length
```
