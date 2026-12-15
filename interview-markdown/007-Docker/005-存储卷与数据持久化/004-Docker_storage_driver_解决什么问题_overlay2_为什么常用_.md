# Docker storage driver 解决什么问题，overlay2 为什么常用？

# 题目：Docker storage driver 解决什么问题，overlay2 为什么常用？

## 面试官考察点

- 是否理解 storage driver 管理镜像只读层和容器可写层，而不是业务持久化。
- 是否能说明 copy-on-write、层复用、写放大和磁盘占用排查。
- 是否知道 overlay2 的主流地位、兼容要求和切换风险。

## 回答思路

1. 先定义 storage driver 的职责：组织本地镜像层和容器可写层。
2. 解释 overlay2 如何通过 OverlayFS 提供联合视图和 copy-on-write。
3. 补充驱动选择、查看方式、切换前备份迁移和数据目录风险。

## 标准答案

Docker storage driver 负责管理本机镜像层和容器可写层。镜像由多层只读文件系统组成，多个镜像和容器可以共享基础层；容器启动后增加自己的可写层，应用对默认文件系统的写入会落到这层。storage driver 把这些层组合成容器看到的统一目录视图，并处理 copy-on-write、删除标记和层复用。

`overlay2` 是现代 Linux 上最常见的 Docker storage driver，它基于内核 OverlayFS，结构相对简单，性能、稳定性和发行版支持都比较好。相比旧时代的 aufs、devicemapper loop-lvm 等方案，overlay2 的运维复杂度低，通常也是主流发行版默认推荐选择。不过它仍依赖内核和底层文件系统特性，生产要以当前 Docker 与发行版支持矩阵为准。

storage driver 不等于 volume。它管理 Docker 内部层，容器可写层仍跟容器生命周期绑定；数据库、日志高频写入、大文件随机写应走 volume、bind mount 或外部存储。切换 storage driver 是高风险操作，不同驱动的数据结构不兼容，不能在已有 `/var/lib/docker` 上随便改配置重启。迁移前要备份 volume、记录镜像和容器来源，规划停机、重拉镜像或重建容器，并保留回滚方案。

## 简短回答

storage driver 负责镜像层和容器可写层的联合视图，overlay2 是现代 Linux 上常用方案。它省空间、支持层复用，但不是持久化数据盘；生产不能随意切换驱动。

## 实战场景

旧主机使用 devicemapper loop-lvm，Docker IO 抖动且磁盘占用异常。迁移时先用 `docker info` 确认驱动，再在新主机用 overlay2 重建运行环境，业务数据通过 volume 备份恢复，而不是直接改旧主机 storage-driver。

## 常见追问

### 追问 1：怎么查看当前 storage driver？

用 `docker info` 查看 `Storage Driver`，同时关注 Docker Root Dir、Backing Filesystem 和相关告警。

### 追问 2：为什么数据库不适合写容器可写层？

copy-on-write 对高频随机写和大文件修改不友好，可写层也随容器删除而丢失，运维和恢复都不可靠。

### 追问 3：切换 storage driver 后原容器为什么可能看不到？

不同驱动的数据结构不同，新驱动无法直接识别旧驱动管理的镜像层和容器层，需要迁移或重建。

## 易错点

- 把 storage driver 当成应用持久化方案。
- 只背驱动名称，不知道 overlay2 是当前常见主流。
- 在生产节点直接修改 `storage-driver` 后重启 Docker。

## 相关命令 / 配置 / 示例

```bash
docker info | grep -E 'Storage Driver|Docker Root Dir|Backing Filesystem'
docker system df -v
docker container ls -s
docker inspect app --format '{{json .GraphDriver}}'
```

```json
{
  "storage-driver": "overlay2"
}
```
