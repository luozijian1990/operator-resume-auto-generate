# XtraBackup 全量、增量备份和恢复原理是什么？

# 题目：XtraBackup 全量、增量备份和恢复原理是什么？

## 面试官考察点

- 能否讲清楚 XtraBackup 全量备份的工作原理：逐页复制 InnoDB 表空间数据文件的同时跟踪 redo log → 复制期间产生的变更持续写入 redo → 备份完成后在 prepare 阶段应用 redo log 使数据页达到一致性状态——整个过程不锁表，只在最后阶段使用短暂的 FTWRL（或备份非 InnoDB 表时）
- 能否说明增量备份的 LSN 机制：每次备份记录开始和结束的 LSN 号，增量备份只复制自上次备份结束 LSN 以来发生变化的物理数据页——恢复时必须按 LSN 先后顺序将每次增量依次应用到全量备份之上，不能跳过或调换顺序
- 能否描述恢复操作中 --apply-log-only 参数的关键作用：在处理全量和前 N-1 个增量时都必须加此参数（阻止 redo 回滚阶段使后续增量可以继续应用），只在最后一个增量或最终 prepare 时不加让 XtraBackup 完成 redo 回滚将数据变为最终一致状态

## 回答思路

- 先讲物理备份与逻辑备份的根本差异：逻辑备份是把数据读出来写成 SQL（瓶颈是 SQL 解析和执行），物理备份是把数据文件原样复制（瓶颈是磁盘 I/O）——TB 级数据必须选后者，恢复速度差 5-10 倍
- 用 LSN 递增线讲清楚增量链：全量（LSN 1000→5000）→ 增量 1（LSN 5000→8000）→ 增量 2（LSN 8000→12000），恢复顺序: prepare 全量到 LSN 5000（--apply-log-only）→ apply 增量 1 到 LSN 8000（--apply-log-only）→ apply 增量 2 到 LSN 12000（最后一次 --apply-log-only）→ 最终 prepare 完成一致性
- 最后讲增量策略的现实取舍：每天增量节省存储但拉长了恢复步骤数量——增量链每增加一环，恢复失败的风险也增加（任一增量文件损坏就中断在那一环），通常建议 3-7 天做一次全量，增量链控制在 6 环以内

## 标准答案

XtraBackup 是物理热备工具，复制 InnoDB 数据文件的同时拷贝 redo，并在 prepare 阶段应用 redo 让数据文件达到一致状态。

增量备份基于 LSN，只备份自上次全量或增量以来变化的数据页。恢复时必须按顺序把增量 apply 到全量，再做最终 prepare。

运维要记录备份链、LSN、binlog 位点、压缩加密参数和恢复命令。增量链越长，恢复复杂度和失败风险越高。

## 简短回答

XtraBackup 物理热备复制数据页和 redo，prepare 后一致。增量按 LSN 备份变化页，恢复要按顺序应用。

## 实战场景

周日全量，周一到周六增量；恢复周四数据时要全量加周一到周四增量顺序 prepare。

## 常见追问

### 追问 1：XtraBackup 如何验证 LSN、增量链和 binlog 位点？

用 XtraBackup 日志、`xtrabackup_checkpoints` 和 `xtrabackup_binlog_info` 验证全量/增量的 LSN 范围和 binlog 位点；恢复时检查每个增量是否按顺序 `--prepare --apply-log-only` 应用，最终 prepare 后再 copy-back。

### 追问 2：全量频率、增量链长度、存储成本和恢复时长怎么取舍？

XtraBackup 适合大库热备，恢复速度快但依赖完整备份链；增量链越长恢复越复杂、风险越高，生产要平衡全量频率、存储成本、备份窗口和恢复时长，并保留 binlog 做时间点恢复。

### 追问 3：XtraBackup 恢复失败时要保留哪些 checkpoint 和 prepare 日志？

保留全量和每个增量目录、checkpoint 文件、LSN、binlog info、备份命令参数、压缩/加密密钥和 prepare 日志；恢复失败时这些信息决定是缺增量、顺序错还是 redo 应用失败。

## 易错点

- 在 apply 增量备份的 prepare 阶段忘记加 --apply-log-only——这个参数阻止 XtraBackup 在做完 redo apply 后执行 undo 回滚，不加的话后续增量无法继续应用到同一个数据文件上，整个增量链从中断开
- 增量链过长（连续做 30 天增量不做全量）——虽然节省了存储空间，但恢复时需要依次处理 30 个增量文件，耗时可能数小时且中间任何一个增量文件损坏都会导致从那个点往后的数据全部丢失
- --copy-back 或 --move-back 时目标数据目录不为空——会导致文件拷贝失败或新旧文件混在一起，MySQL 启动时遇到数据字典版本不一致的致命错误

## 相关命令 / 配置 / 示例

```bash
xtrabackup --backup --target-dir=/backup/full
xtrabackup --backup --target-dir=/backup/inc1 --incremental-basedir=/backup/full
xtrabackup --prepare --apply-log-only --target-dir=/backup/full
xtrabackup --prepare --apply-log-only --target-dir=/backup/full --incremental-dir=/backup/inc1
xtrabackup --copy-back --target-dir=/backup/full
```
