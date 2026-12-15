# 镜像 digest 和分发哈希如何保证可重复拉取？

# 题目：镜像 digest 和分发哈希如何保证可重复拉取？

## 面试官考察点

- 能否说清 digest 是内容寻址哈希，从机制上解决 tag 可变带来的不可复现。
- 是否分得清 manifest digest（镜像 digest）和单个 layer 的 distribution digest。
- 知不知道用 digest 部署后如何回查它对应哪个版本号。

## 回答思路

1. 先点出问题：tag 可变 → 同名不同物 → 不可复现。
2. 用内容寻址解释 digest 为什么能保证一致。
3. 区分 manifest digest 和 layer digest，再讲如何溯源回版本号。

## 标准答案

digest 要解决的是 tag 的"善变"。tag 是个可变指针，仓库可以随时把它重新指向新内容，不同时间、不同节点 pull 同一个 tag 完全可能拿到不同镜像。digest 是对内容本身做哈希得到的引用（`sha256:...`），内容变一个字节哈希就变，所以 `image@sha256:...` 是内容寻址、结果确定的——只有它能保证各节点拉到完全一致的内容。锁 tag 做不到，只有锁 digest 才行。

要注意 digest 有两层，别混。我们平时说的"镜像 digest"指的是 manifest 的哈希，manifest 是描述这个镜像配置和各层引用的清单；而每个 layer 自己还有一个 distribution digest，用于 blob 的传输和完整性校验。两者是包含关系：改动任意一层会改变该 layer 的 digest，进而改变整个 manifest 的 digest。这也是为什么 push 时 registry 能按 layer digest 判断哪些层已存在、只传缺失层。

生产用 digest 部署很安全，但要解决"事后只剩一串哈希、不知道是哪版"的溯源问题。`docker inspect` 的 `RepoTags`/`RepoDigests` 能把本地 tag 和 digest 关联起来；更可靠的是在发布时就把 tag↔digest 的映射记进部署记录或 Harbor，这样既享受 digest 的确定性，又保留版本可读性。

## 简短回答

tag 可变会同名不同物，digest 是内容寻址哈希，内容变哈希就变，所以只有锁 digest 才能保证各节点拉到一致内容。digest 分两层：镜像 digest 是 manifest 的哈希，每个 layer 另有自己的 distribution digest。用 digest 部署要在发布时记下 tag↔digest 映射以便溯源。

## 实战场景

灰度发布要求三个机房的同一服务镜像必须字节一致，但运维发现各机房 pull 同一 tag 后 image ID 不同——原来 CI 在窗口期重推过那个 tag。改成在部署清单里写 `app@sha256:...` 锁 digest，三机房再 pull 就完全一致，同时把该 digest 与版本号记入发布单方便回查。

## 常见追问

### 追问 1：锁定 tag 和锁定 digest，哪个才能保证各节点拉到完全一致的内容？

只有锁 digest 才能保证一致。tag 可被仓库重新指向新内容，不同时间或不同节点 pull 同一 tag 可能得到不同镜像；`image@sha256:...` 按内容寻址，结果确定可复现。

### 追问 2：manifest 的 digest 和某个 layer 的 digest 是一回事吗？

不是。镜像 digest 是 manifest（描述配置和各层引用的清单）的哈希；layer 各自有自己的 distribution digest 用于传输和校验。改动任一层都会改变其 layer digest，进而改变 manifest digest。

### 追问 3：用 digest 部署后还能回头知道它对应哪个版本号吗？

能。`docker inspect` 的 `RepoTags`/`RepoDigests` 可把 digest 与本地 tag 关联；更可靠的是在发布时把 tag↔digest 映射记入部署记录或 Harbor，避免只剩一串哈希无法溯源。

## 易错点

- 以为锁定 tag 就能保证多节点一致，忽略 tag 可被重新指向。
- 把镜像 digest 和某个 layer 的 digest 当成同一个值去比对。
- 全程只用 digest 部署却不记 tag 映射，事后无法溯源版本。

## 相关命令 / 配置 / 示例

```bash
docker image inspect nginx:1.25 --format '{{json .RepoDigests}}'
docker pull nginx@sha256:<digest>
docker manifest inspect nginx:1.25 --verbose | head
docker buildx imagetools inspect nginx:1.25
```
