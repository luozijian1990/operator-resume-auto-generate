# 两个 Tekton PipelineRun 重叠 7 分钟，2/4 个镜像混入另一提交

# 题目：两个 Tekton PipelineRun 重叠 7 分钟，2/4 个镜像混入另一提交

## 使用说明

本题考察并发 PipelineRun 共享 Workspace 时的构建输入污染、制品可信性和安全恢复。重点是用时间线与 provenance 区分源码 Workspace、构建缓存、脚本固定目录、依赖漂移和 Registry 覆盖，而不是看到共享 PVC 就直接宣布唯一根因。

并发时长、镜像数量和验证次数均为教学构造，不代表 Tekton 或存储系统的通用阈值。

## 元信息

- 分类目录：scenario
- 技术主题：Tekton 并发 Workspace 隔离与制品可信性
- 难度：中级
- 高频程度：中
- 适合岗位：CI/CD 平台工程师 / Kubernetes 平台工程师 / SRE / 供应链工程师
- 建议面试层级：中级工程师
- 参考经验范围：3～5 年，仅供参考
- 难度判断依据：需要把 Tekton 运行对象、PVC 目录、并发时间线、构建上下文、镜像 provenance 和可复现构建串成证据链，并在保留现场与冻结生产的约束下恢复发布。

## 面试官考察点

- 是否先冻结新构建和生产发布并保存 PVC、日志和错误制品。
- 是否按 PipelineRun/TaskRun、commit、目录、镜像和 digest 建立对账。
- 是否区分 Workspace 文件共享与 Results 小型值传递。
- 是否能在动态 PVC、唯一 subPath 和缓存分离之间说明取舍。

## 回答思路

1. 先确认 2/4 个制品和预发布 1 个实例的影响，冻结生产和共享目录上的新运行。
2. 保存 PipelineRun/TaskRun、PVC 快照、构建日志、镜像 manifest/SBOM/provenance。
3. 对齐两个运行 7 分钟重叠窗口与 clone/build/push 文件变化。
4. 在独占、干净 Workspace 中按锁定依赖重建，逐项排除缓存、脚本和 Registry 假设。
5. 用运行级存储隔离、缓存分离和发布前 provenance 对账防复发。

## 标准答案

共享 PVC 且没有唯一 subdirectory，使跨 PipelineRun 并发写入成为最高优先级假设，但不能只凭配置下结论。Registry 每个 tag 只推送一次降低了“同 tag 被覆盖”的可能；干净 Workspace 重建 digest 不同证明原构建不可复现，却仍可能来自共享源码、缓存污染、固定目录脚本、未锁定依赖或错误 provenance 标签。

第一步止损：保持生产发布冻结，暂停会绑定该共享 PVC 的新 PipelineRun；预发布中已部署的错误镜像从流量中摘除或回退到可信 digest。不要删除两个 PipelineRun、TaskRun、PVC 内容、错误镜像或日志。对 PVC 做一致性快照，记录四个镜像的 manifest、digest、source revision label、SBOM、provenance 和推送审计。

第二步建立对账矩阵：每个 PipelineRun 的 UID、提交 SHA、Workspace binding、PVC/subPath、TaskRun Pod、clone 开始/结束、前后端构建开始/结束、push 时间、构建上下文文件哈希和镜像 digest。将两个运行重叠 7 分钟的窗口与共享目录中文件 mtime/哈希变化对齐。重点检查 clone Task 是否在同一路径执行 clean/reset，构建脚本是否引用固定绝对目录，前后端并行 Task 是否读到同一正在变化的目录。

第三步分别验证其他假设。缓存应与源码 Workspace 分开盘点，检查 cache key 是否含 commit、架构和依赖锁摘要；使用禁用缓存或全新缓存的构建对照。依赖应使用 lockfile 和固定基础镜像，排除网络下载漂移。source revision label 不能单独作为可信证据，要与受信构建步骤记录的 commit、实际文件哈希、SBOM 和 provenance 对账。Registry 审计验证每个 tag 是否确实只上传一次以及 manifest 是否变化。

恢复时为两个提交分别创建独占 Workspace，在锁定工具链、依赖和基础镜像条件下重建。只有 commit、构建上下文哈希、SBOM/provenance、镜像 digest 和功能测试均一致的制品才能重新晋级。预发布替换为干净重建制品，验证后再开放生产。题目要求连续两次 digest 一致，可以作为本题的再开放门之一；现实中还要确认构建过程是否具备确定性，若存在合法时间戳等非确定输入，应使用等价的 provenance 与内容验证，不能机械要求所有镜像位完全一致。

长期设计优先让每个 PipelineRun 使用动态 PVC/VolumeClaimTemplate 或至少以 PipelineRun UID、commit 绑定唯一 subPath。源码、输出和缓存分为不同 Workspace；缓存 key 显式包含依赖与平台维度并限制写入者；commit SHA、digest、报告 URL 等小型值使用 Results 传递，不通过共享文件猜测；构建脚本禁止固定全局工作目录。发布门校验 source commit、SBOM、签名和 digest，并增加并发 PipelineRun 回归测试。

## 简短回答

先冻结生产和绑定共享 PVC 的新 PipelineRun，保留两个运行、PVC 快照、日志和 4 个镜像证据；预发布的错误镜像回退到可信 digest。

然后按 PipelineRun UID、commit、Workspace/subPath、TaskRun 时间、构建上下文哈希和镜像 digest 建立对账，把 7 分钟重叠与文件变化对齐。同时分别用干净 Workspace、禁用缓存、锁定依赖和 Registry 审计排除其他假设。恢复后使用运行级独立 PVC 或唯一 subPath，源码与缓存分离，小值用 Results 传递，并在发布前校验 provenance。

## 实战场景

### 环境

- Tekton Pipeline 包含 clone、前端构建、后端构建和 push Tasks。
- 所有 PipelineRun 绑定同一个 PVC，使用默认空 subdirectory。
- 前后端构建在 clone 后并行。

### 异常现象

- 两个提交的 PipelineRun 重叠 7 分钟。
- 4 个不可变 tag 镜像中，2 个的 source revision 与镜像内文件版本不一致。
- 预发布已部署 1 个错误镜像，生产尚未发布。

### 已知条件

- Registry 中 4 个 tag 均只推送一次、digest 不同。
- 共享目录出现来自两个 commit 的文件修改时间。
- 干净独占 Workspace 重建后的 digest 与错误镜像不同。

### 排除条件

- 单次 push 降低 tag 覆盖假设，但仍需核对 manifest 审计。
- 干净重建不同只证明不可复现，不能单独证明是共享目录污染。
- 源码仓提交完整，排除仓库中提交本身损坏。

### 业务约束

- 不能删除 PipelineRun、PVC 快照、错误镜像和日志。
- 生产保持冻结；预发布可以重建但要保留错误制品。
- 修复后要求两个提交各连续两次可复现构建通过。

### 要求做出的处理判断

说明如何定位污染层、怎样判断哪些制品可信、如何隔离运行并恢复预发布、如何验证，以及如何重构 Workspace、缓存和 Results。

### 数据与阈值说明

| 数据项 | 来源状态 | 对判断的作用 |
|---|---|---|
| 2 个运行重叠 7 分钟 | 模拟构造值 | 用于对齐并发写入与 Task 时间线。 |
| 4 个镜像中 2 个异常 | 模拟构造值 | 要求逐个制品对账，不做全盘猜测。 |
| 预发布 1 个、生产 0 个 | 模拟构造值 | 决定止损为预发布隔离和生产冻结。 |
| 每个 tag 仅 1 次 push | 模拟构造值 | 降低 Registry 覆盖假设优先级。 |
| 连续两次验证 | 模拟构造值 | 作为本题重新开放发布的验证条件之一。 |

这些数据只定义本题；实际存储访问模式、构建确定性和发布标准必须按环境与 SLO 验证。

## 常见追问

### 追问 1：为什么不可变 tag 仍不能证明制品可信？

不可变 tag 只能防止同名引用被覆盖。若构建输入在 push 前已被污染，它会把错误内容稳定地固定下来。还需验证 commit、文件哈希、SBOM、provenance 和签名。

### 追问 2：动态 PVC 与唯一 subPath 如何取舍？

每次运行动态 PVC 隔离更强、生命周期清晰，但增加存储申请和清理成本；共享 PVC 加唯一 subPath 成本较低，但仍依赖访问模式、目录生成、权限和垃圾回收正确。高可信构建优先强隔离。

### 追问 3：哪些数据应该用 Results 而不是 Workspace？

commit SHA、镜像 digest、测试报告 URL 等小型明确值适合 Results；源码、构建上下文和输出文件适合 Workspace。Results 还能形成显式数据依赖。

### 追问 4：两次构建 digest 不同一定表示仍有污染吗？

不一定。时间戳、包顺序、基础镜像标签或工具链可能造成非确定输出。应先消除非确定输入，并结合文件内容、SBOM 和 provenance 判断；本题把连续两次一致作为修复后的明确门槛。

## 易错点

- 看到共享 PVC 就跳过证据直接定根因。
- 删除 Workspace 或重跑，破坏并发现场。
- 只看 source revision label，不验证实际文件和 provenance。
- 把源码和缓存混在同一目录，修复 subPath 后仍有污染。
- 用可变基础镜像或未锁依赖做“可复现”验证。
- 恢复预发布后直接开放生产，没有制品对账。

## 相关命令 / 配置 / 示例

```bash
kubectl get pipelinerun,taskrun -n <namespace> -o wide
kubectl describe pipelinerun <run-name> -n <namespace>
kubectl get taskrun -n <namespace> -l tekton.dev/pipelineRun=<run-name>
kubectl get pvc -n <namespace>
kubectl rollout status deployment/<deployment> -n <namespace>
```

```yaml
apiVersion: tekton.dev/v1
kind: PipelineRun
metadata:
  generateName: isolated-build-
spec:
  pipelineRef:
    name: build-image
  workspaces:
    - name: source
      volumeClaimTemplate:
        spec:
          accessModes: [ReadWriteOnce]
          resources:
            requests:
              storage: 5Gi
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：流程 / 状态变化 / 故障恢复
- 动画说明：展示两个 PipelineRun 在同一目录交错 clone/build、部分镜像混入错误文件，再切换到独占 Workspace、provenance 对账和发布恢复。
