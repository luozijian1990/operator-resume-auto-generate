# 如何排查 EBS、EFS、Storage Gateway、Snowball 与基础存储 的典型故障？

# 题目：如何排查 EBS、EFS、Storage Gateway、Snowball 与基础存储 的典型故障？

## 面试官考察点

- 媒体处理这类高并行负载该选哪种 EFS 性能模式，能否给出 Max I/O。
- 是否记得 EFS 默认性能模式是 General Purpose。
- 能否列出 EFS 的存储层级以及生命周期策略带来的成本影响。

## 回答思路

1. 针对媒体处理给出 Max I/O 的选择理由。
2. 指明默认是 General Purpose 并说明何时该偏离默认。
3. 梳理 Standard / IA / Archive 三层及自动分层。

## 标准答案

媒体处理（视频转码、大规模图像批处理）通常是大量节点高度并行地读写同一文件系统，瓶颈在聚合吞吐和并发而非单次操作延迟，这种场景应选 Max I/O 性能模式。它通过略微牺牲单操作延迟换来近乎无上限的聚合吞吐和更高的并发能力，能撑住成百上千个客户端同时打。

EFS 的默认性能模式是 General Purpose，它单操作延迟最低，适合绝大多数延迟敏感的通用工作负载（Web、CMS、共享配置）。只有当你确认负载是大规模高并行且 General Purpose 的并发上限成为瓶颈时，才切到 Max I/O，因为 Max I/O 会牺牲一点延迟，对延迟敏感的应用反而不利。

EFS 的存储层级用于成本优化。Standard 存高频访问数据、性能最好但最贵；Infrequent Access（IA）存不常访问的数据、存储便宜但读取按量收费；Archive 存极少访问的归档数据、最便宜。配合生命周期管理策略（如 30 天未访问自动转 IA、90 天转 Archive），可以让冷数据自动沉到便宜层，访问时再读回，显著降低长期存储成本。

## 简短回答

媒体处理这种大规模并行负载选 Max I/O 性能模式，用一点延迟换高聚合吞吐和并发。EFS 默认是 General Purpose，延迟最低、适合大多数场景。存储层级有 Standard、IA、Archive 三层，配生命周期策略让冷数据自动下沉到便宜层省钱。

## 实战场景

一个视频平台用几百个实例并行转码，挂在 General Purpose 的 EFS 上时聚合吞吐撑不住、转码排队。切到 Max I/O 后并发吞吐显著上升；同时给已转码完成、很少再读的源文件配生命周期策略 30 天转 IA，存储账单明显下降。

## 常见追问

### 追问 1：做媒体处理应选哪种 EFS 性能模式？

选 Max I/O，它牺牲单操作延迟换取更高聚合吞吐和并发，适合大量节点高度并行读写的场景。

### 追问 2：EFS 的默认性能模式是什么？

默认是 General Purpose，单操作延迟最低，适合 Web、CMS 等绝大多数延迟敏感的通用工作负载。

### 追问 3：EFS 有哪些存储层级？

Standard（高频、性能最好最贵）、Infrequent Access（不常访问、存储便宜读取收费）、Archive（极少访问、最便宜），可用生命周期策略自动分层。

## 易错点

- 给延迟敏感的 Web 应用盲目选 Max I/O，结果单次操作变慢、用户体验下降。
- 开了生命周期策略转 IA，却忽略 IA 读取按量收费，对仍偶尔批量读的数据反而更贵。
- 以为 General Purpose 是吞吐模式，把性能模式和吞吐模式两组概念搞混。

## 相关命令 / 配置 / 示例

```bash
aws efs create-file-system --performance-mode maxIO --throughput-mode elastic --encrypted
aws efs put-lifecycle-configuration --file-system-id fs-12345678 \
  --lifecycle-policies '[{"TransitionToIA":"AFTER_30_DAYS"},{"TransitionToArchive":"AFTER_90_DAYS"}]'
aws efs describe-file-systems --file-system-id fs-12345678 --query 'FileSystems[0].PerformanceMode'
```
