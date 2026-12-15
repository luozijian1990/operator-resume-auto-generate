# GitHub Actions Runner 和 job 依赖关系如何设计？

# 题目：GitHub Actions Runner 和 job 依赖关系如何设计？

## 面试官考察点

- 围绕“GitHub Actions Runner 与作业依赖编排”，是否能说明 workflow、job、step、runner、action、needs、matrix 和 environment。
- 是否知道 GitHub-hosted runner 与自建 runner 的权限和隔离差异。
- 能否写出 pull_request、push、tag 发布和审批相关 YAML。

## 回答思路

1. 先讲 Runner 选型决策树：测试和编译优先用 GitHub-hosted runner（免运维、标准化、安全隔离好）；当需要内网访问、专用硬件（GPU/大内存）、或私有构建缓存时再用自建 runner。自建 runner 要按信任等级打 label，避免外部 PR 碰到内网。
2. 再讲 job 依赖编排：默认 job 是并行运行的，只有通过 `needs` 才形成顺序依赖。测试类 job 用 `matrix` 横向覆盖版本/OS 组合，构建类 job 等待测试通过后执行，部署类 job 等待构建完成后加 `environment` 审批再执行。画出典型的依赖 DAG 而非一字排开。
3. 最后讲并行和 matrix 的边界控制：matrix 组合数会膨胀，要和构建配额、反馈时间均衡。用 `fail-fast: false` 避免一个版本失败停掉所有并行 job；用 `max-parallel` 限制并发数保护 runner 池水位。

## 标准答案

Runner 是 GitHub Actions job 的实际执行环境。通用编译和测试优先用 GitHub-hosted runner，减少维护成本；需要访问内网、专用硬件或私有构建缓存时才使用自建 runner。自建 runner 要按信任等级和网络能力打标签，例如 `self-hosted`、`linux`、`prod-deploy`，并避免让外部 PR 任务接触内网和长期密钥。

job 默认并行，只有通过 `needs` 才形成依赖链。测试类 job 可以用 `matrix` 横向展开，构建、扫描、部署要用 `needs` 串起质量门禁。生产部署 job 通常依赖测试和镜像构建结果，绑定 `environment` 审批，并使用专用 runner 或 OIDC 临时凭据。

## 简短回答

Runner 设计看“任务信任等级和资源位置”，job 依赖设计看“哪些任务能并行，哪些必须被门禁阻断”。测试可用 matrix 并行，部署必须 `needs` 前置校验并隔离 runner 和凭据。

## 实战场景

仓库在 pull_request 上使用 GitHub-hosted runner 跑 Node 18/20 matrix 测试；main 分支通过后构建镜像；生产部署 job `needs: [test, image]`，只在受保护环境中运行到带内网权限的自建 runner。

## 常见追问

### 追问 1：自建 Runner 被恶意 PR 利用能造成多大影响？

如果 Runner 部署在内网且未隔离，攻击者可以通过 PR 中的恶意脚本扫描内网服务、访问挂载的密钥文件、利用 Runner 机器作为跳板横向移动。必须为公开仓库或 fork PR 使用 GitHub-hosted runner，或严格限制自建 runner 的网络和文件系统权限。

### 追问 2：job 默认并行还是串行？

job 默认并行，需要 needs 才形成依赖顺序。

### 追问 3：自建 runner 最大风险是什么？

它可能访问内网和密钥，必须隔离不可信 PR 并清理工作区。

## 易错点

- 回答“GitHub Actions Runner 与作业依赖编排”时只背定义，没有落到生产约束。
- 不可信 PR 使用高权限自建 runner。
- 未最小化 GITHUB_TOKEN 权限。

## 相关命令 / 配置 / 示例

```yaml
name: ci
on: [pull_request, push]
permissions: { contents: read }
jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        node: [18, 20]
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: ${{ matrix.node }}
      - run: npm ci && npm test
  image:
    needs: test
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - run: docker build -t ghcr.io/org/app:${{ github.sha }} .
  deploy:
    needs: image
    if: github.ref == 'refs/heads/main'
    environment: production
    runs-on: [self-hosted, linux, prod-deploy]
    steps:
      - run: ./deploy.sh
```
