# `dd`、`/dev/null` 和特定大小文件分别适合什么场景？

# 题目：`dd`、`/dev/null` 和特定大小文件分别适合什么场景？

## 面试官考察点

- 是否理解 `dd` 按块读写，常用于镜像、写零、测速和造测试文件。
- 是否知道 `/dev/null` 是丢弃写入并立即返回 EOF 的字符设备。
- 是否能说明 `dd` 目标写错、块设备覆盖、缓存影响和空间占用风险。

## 回答思路

1. 先说明 `dd if=... of=... bs=... count=...` 的参数含义。
2. 再解释 `/dev/null`、`/dev/zero`、`/dev/urandom` 的不同用途。
3. 最后给出创建特定大小文件、丢弃输出、简单吞吐测试的安全写法。

## 标准答案

`dd` 是低级复制工具，常见参数 `if` 是输入文件，`of` 是输出文件，`bs` 是块大小，`count` 是块数量。创建 1GiB 测试文件可用 `dd if=/dev/zero of=/tmp/test-1g.img bs=1M count=1024 status=progress`；如果只需要逻辑大小且不占满空间，`truncate -s 1G /tmp/test-1g.img` 更快，但生成的是稀疏文件。

`/dev/null` 是特殊字符设备，写进去的数据会被丢弃，读它会立即 EOF。常见用途是丢弃不需要的输出：`command >/dev/null 2>&1`，或测试程序是否只关心退出码。它不同于 `/dev/zero`，后者读取时产生无限零字节；也不同于 `/dev/urandom`，后者产生伪随机字节。

`dd` 的最大风险是写错 `of`。`dd if=image.iso of=/dev/sda` 会覆盖整块盘，生产环境必须先用 `lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT,MODEL` 确认设备，必要时只在测试机执行。做磁盘吞吐测试时可用 `oflag=direct` 降低页缓存影响，例如 `dd if=/dev/zero of=/data/dd.test bs=1M count=1024 oflag=direct status=progress`，测试后删除文件并确认空间释放。

## 简短回答

`dd` 按块复制，适合造文件、写镜像和简单 IO 测试；`/dev/null` 丢弃写入，读取立即 EOF；`/dev/zero` 产生零字节。生产上最重要是确认 `of` 目标，避免覆盖块设备。

## 实战场景

压测前需要临时创建 10GiB 数据文件，可在测试目录运行 `dd if=/dev/zero of=/data/test/blob.10g bs=1M count=10240 status=progress`，并用 `du -h` 确认真实占用；如果只是测试程序处理大文件路径，可改用 `truncate -s 10G`。

## 常见追问

### 追问 1：`/dev/null` 和 `/dev/zero` 区别是什么？

`/dev/null` 丢弃写入、读取为空；`/dev/zero` 读取时持续返回零字节，常用来生成零填充数据。

### 追问 2：为什么 `dd` 测速可能不准？

页缓存、块大小、文件系统、磁盘缓存和后台 IO 都会影响结果；可用 `oflag=direct`，但严肃测试应使用 fio。

### 追问 3：`truncate` 创建的文件为什么 `ls -lh` 大但 `du -h` 小？

它可能是稀疏文件，逻辑大小大，但未写入的块不占实际磁盘空间。

## 易错点

- 把 `of=/dev/sda` 写错导致磁盘被覆盖。
- 用 `>/dev/null 2>&1` 长期吞掉错误，故障时没有日志。
- 用 `truncate` 生成稀疏文件后误以为已经真实占用空间。

## 相关命令 / 配置 / 示例

```bash
dd if=/dev/zero of=/tmp/test-1g.img bs=1M count=1024 status=progress
truncate -s 1G /tmp/sparse-1g.img
ls -lh /tmp/test-1g.img /tmp/sparse-1g.img
du -h /tmp/test-1g.img /tmp/sparse-1g.img
command >/dev/null 2>&1
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT,MODEL
```
