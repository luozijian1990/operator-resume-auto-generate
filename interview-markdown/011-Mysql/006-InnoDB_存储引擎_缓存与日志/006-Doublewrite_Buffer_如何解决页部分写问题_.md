# Doublewrite Buffer 如何解决页部分写问题？

# 题目：Doublewrite Buffer 如何解决页部分写问题？

## 面试官考察点

- 能否讲清"部分写(torn page)"的物理原因和后果：InnoDB 页 16KB，但底层存储原子写单位通常 512B-4KB→断电时一个 16KB 页可能只写了一部分→页 checksum 不匹配→页损坏→redo 无法基于损坏页正确重放→数据丢失。
- 能否描述 Doublewrite 的完整工作流程：脏页从 Buffer Pool 准备刷盘→先顺序写入 doublewrite buffer（共享表空间中连续的 128 个页=2MB）→fsync 保证副本完整→再随机写入数据文件实际位置→崩溃恢复时扫描数据页 checksum→失败则从 doublewrite 副本恢复完整页→再用 redo 重放后续修改。
- 能否区分 doublewrite 和 redo 在恢复中的不同角色：doublewrite 保证"页本身是完整的"（物理页完整性），redo 保证"页上的修改不丢失"（逻辑修改重放）——先有完整页，redo 才能工作；页都不完整，redo 重放无意义。

## 回答思路

1. 从"redo 重放的隐藏前提"切入：redo 重放要求数据页的 checksum 正确→如果页因部分写损坏了，checksum 验证失败→redo 无法基于损坏页重放→即使 redo 日志完整，数据也无法恢复。Doublewrite 补上了这个前提。
2. 展开"顺序写+随机写"的设计智慧：doublewrite 区域的 128 个连续页是顺序写（2MB 一次 I/O）→成本很低；数据文件的写入是随机分散在不同位置的→断电时随机写最容易出现部分写→所以用顺序写的 doublewrite 副本兜底。
3. 生产讨论"关不关"的决策依据：Fusion-io/DirectFS 等明确支持原子写（16KB 原子）的存储→可以 `innodb_doublewrite=OFF`；普通云盘/NVMe SSD→不要关；MySQL 8.0.20+ 支持 `innodb_doublewrite_dir` 把 doublewrite 文件放高速存储上减少开销——讲清楚"不是绝对不能关，但要证明关了没问题"。

## 标准答案

InnoDB 页通常是 16KB，而底层存储可能以更小单位写入。断电或系统崩溃时，可能只写了一半页，形成 torn page，redo 也无法基于损坏页正确重放。

Doublewrite Buffer 在脏页写入表空间前，先把页顺序写到 doublewrite 区域，再写到最终位置。恢复时如果发现数据页校验失败，可以用 doublewrite 中的完整副本修复。

它带来额外写入，但通常是顺序批量写，换来崩溃恢复可靠性。只有底层存储明确提供原子写等能力时才考虑关闭。

## 简短回答

Doublewrite 先写完整页副本，再写最终数据文件，用来防止 16KB 页部分写导致崩溃后无法恢复。

## 实战场景

高写入实例断电重启后，InnoDB 通过页 checksum 和 doublewrite 副本修复撕裂页。

## 常见追问

### 追问 1：如何确认 Doublewrite 开关、页大小和页损坏迹象？

先查 `SHOW VARIABLES LIKE 'innodb_doublewrite';` 和 `innodb_page_size`，再看 error log 中是否有 page checksum、torn page 或 recovery 信息；真正验证要结合存储是否支持原子写，不能只凭 doublewrite 开关判断安全性。

### 追问 2：Doublewrite 能否关闭取决于哪些存储可靠性条件？

Doublewrite 的取舍是额外写入换崩溃恢复可靠性：普通云盘、本地盘生产不要轻易关闭；只有底层明确提供原子写、已有厂商验证且有压测和恢复演练时，才讨论关闭带来的写入收益。

### 追问 3：页校验失败或崩溃恢复时要保留哪些证据？

遇到重启恢复、页损坏或校验错误，先保留 error log、InnoDB recovery 输出、doublewrite 配置、存储故障时间线、受影响表空间文件和最近备份；不要急着删除损坏文件或强制恢复到高等级参数，证据会被破坏。

## 易错点

- 以为 SSD 没有部分写问题——SSD 同样有写缓存和最小写入单元（Page/Block），掉电时 SSD 内部 page cache 中的数据仍可能丢失或写一半，和 HDD 的风险本质相同。
- 把 doublewrite 理解成"数据双写长期备份"——它只存临时副本用于崩溃恢复，doublewrite 区域会被持续覆盖，不长期保留数据。和 binlog 备份、数据文件快照是不同层面的概念。
- 在已经有 RAID 卡+BBU 电容的情况下盲目关闭 doublewrite——RAID 卡缓存同样有断电丢失风险（电容老化、缓存未刷完），除非明确验证过存储层提供了 16KB 原子写不丢数据，否则保留 doublewrite 是稳妥选择。

## 相关命令 / 配置 / 示例

```sql
SHOW VARIABLES LIKE 'innodb_doublewrite';
SHOW ENGINE INNODB STATUS\G
SHOW VARIABLES LIKE 'innodb_page_size';
```
