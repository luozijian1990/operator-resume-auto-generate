# Multus 如何为 Pod 提供多网卡，并处理多默认路由和 IP 冲突？

# 题目：Multus 如何为 Pod 提供多网卡，并处理多默认路由和 IP 冲突？

## 使用说明

本题考察 Kubernetes 多网卡方案的理解：Multus 作为 Meta CNI 的编排机制、NetworkAttachmentDefinition 的配置模型、多网卡下默认路由冲突的解决（SBR 策略路由），以及跨节点 IP 冲突的规避（Whereabouts 集群级 IPAM）。适合高级岗位，重点是机制与生产权衡，而不是背 YAML。

## 元信息

- 分类目录：k8s
- 技术主题：Kubernetes Multus 多网卡与 IPAM 实践
- 难度：高级
- 高频程度：中
- 适合岗位：云原生运维 / SRE / DevOps
- 建议面试层级：高级工程师
- 参考经验范围：5 年以上，仅供参考
- 难度判断依据：需要理解 CNI 插件调用链、Pod 网络命名空间内的多路由表策略路由机制（ip rule/ip route table）、ICMP Redirect 与 ARP 缓存对策略路由的干扰，以及跨节点 IPAM 冲突的分布式协调；涉及网络路径推理与多个可行方案的权衡，属于跨系统网络架构问题。

## 面试官考察点

- 是否理解 Multus 是 Meta CNI：它不提供网络功能，只协调默认 CNI 与附加 CNI 插件为 Pod 添加多张网卡。
- 是否掌握 NetworkAttachmentDefinition（NAD）与 Pod 注解的关系，以及 `nad-name@interface` 的语法。
- 是否理解多网卡下“只能有一个默认路由”的问题，以及 SBR（源地址路由）如何用 `ip rule` + 多路由表解决非对称路由。
- 是否理解 Whereabouts 等集群级 IPAM 如何防止跨节点 IP 冲突，以及 macvlan/ipvlan 的环境差异。

## 回答思路

1. 先给结论：Multus 是 Meta CNI，通过 NAD 声明附加网络，Pod 用注解挂载；多默认路由用 SBR 策略路由解决，跨节点 IP 冲突用集群级 IPAM 解决。
2. 解释 NAD 的配置模型和 Pod 注解语法，说明附加网卡由哪个插件真实建网。
3. 讲清多默认路由问题：默认路由只有一个出接口，回包走错接口造成非对称路由；SBR 用 `ip rule add from <src> table <n>` 让源地址决定路由表。
4. 补充坑：ICMP Redirect 和 ARP 缓存可能让后续包绕过 SBR、Linux Bridge 与真实交换机行为不同、L2/L3 模式的适用边界、验证时必须 `ping -I` 指定源接口。

## 标准答案

### 结论

Multus 是 CNCF 的 Meta CNI 插件：它本身不建任何网络，而是先调用集群默认 CNI 为 Pod 创建 eth0，再按 NetworkAttachmentDefinition（NAD）调用 macvlan、ipvlan、SR-IOV 等插件创建附加网卡。多网卡引入两个生产问题：多张网卡但 Linux 只能有一个默认路由，流量回程可能走错接口（非对称路由）；附加网络通常直连二层，跨节点容易 IP 冲突。前者用 SBR（Source-Based Routing）策略路由解决，后者用 Whereabouts 等集群级 IPAM 解决。

### NAD 与 Pod 挂载机制

NAD 是 `k8s.cni.cncf.io/v1` 的 CRD，`spec.config` 内嵌一段标准 CNI 配置（type、master、mode、ipam）。Pod 通过注解 `k8s.v1.cni.cncf.io/networks` 引用 NAD，多个网络用数组表示，可用 `nad-name@interface` 显式指定接口名（不指定则自动命名 net1、net2 等）。因此排查多网卡问题时，要同时看三层：Multus 编排是否正常、NAD 配置是否合法、Pod 注解是否指向正确 namespace 的 NAD（NAD 是命名空间级资源，跨 namespace 引用要带前缀）。附加网卡由对应 CNI 插件真实创建，例如 macvlan 为每个子接口分配独立 MAC，ipvlan 子接口共享父接口 MAC，后者在云环境（OpenStack/公有云）更友好，因为云平台安全组通常按端口 MAC 校验流量，macvlan 的独立 MAC 可能被拦截而需要额外的地址对放行。

### 多默认路由与 SBR

一张网卡只应有一条默认路由，多网卡同时上外网时，若 eth0 走管理网关、eth1 走业务网关，只有一条默认路由会导致“从 eth0 进来的 SSH 回包走 eth1 出去”的非对称路由，连接直接失败。SBR 的思路是“按源地址选路由表”：`ip route add default via <gateway> dev eth1 table 100` 建独立路由表，`ip rule add from <src-prefix> table 100` 让来自该网卡源地址的包查表 100。管理网卡（eth0）保留主表默认路由，业务/附加网卡（eth1）走专属路由表 100，回包就会从原接口返回。NAD 里可通过 `plugins` 链式加 `{"type": "sbr"}` 插件在 Pod 启动时自动配置，省去 init 容器手动配置。

### 跨节点 IP 冲突与集群级 IPAM

macvlan/ipvlan 的附加网络直接连物理二层网段，各节点的默认 IPAM 若只在节点内分配，两个节点可能给不同 Pod 分到同一 IP。Whereabouts 把已分配的 IP 以 IPPool/IPReservation 资源记录在 Kubernetes 中，跨节点协调分配，避免冲突。生产上还要注意：为每类网络规划独立网段并配置 `range_start`/`range_end` 防止与其他系统冲突；NAD 的 `master` 必须指向节点实际存在的接口，多网卡节点的接口命名要稳定，否则 Pod 调度到不同节点后附加网卡创建失败。

### 注意事项与验证

SBR 有两个隐蔽坑：网关收到同子网绕路请求时可能发 ICMP Redirect，客户端收到后可能绕过 SBR 直接二层通信；且本端学到对端真实 MAC 后，后续包可能不再走策略路由。Linux Bridge 网关默认发 Redirect，真实交换机通常不发，因此行为要在目标生产环境实测。验证必须用 `ping -I <源IP>` 或 `ping -I <接口>` 指定源地址/接口，多网卡下不带 `-I` 可能走错路径；用 `ip rule show`、`ip route show table <n>` 和 `tcpdump` 核对实际出接口。注意 ipvlan L3 模式下父接口相当于路由器、需要回程路由且默认只支持同节点，跨节点要额外 Underlay 或 BGP 宣告——这些属于不同模式的边界条件，不能混用。

## 简短回答

Multus 是 Meta CNI，先用默认 CNI 建 eth0，再按 NAD 调用 macvlan/ipvlan/SR-IOV 等插件建附加网卡，Pod 用 `k8s.v1.cni.cncf.io/networks` 注解挂载。多网卡多网关的默认路由冲突用 SBR 解决：`ip route add default via <gw> table 100` 加 `ip rule add from <src> table 100`，按源地址选路由表避免非对称路由；NAD 可用 plugins 链加 sbr 插件自动配置。跨节点 IP 冲突用 Whereabouts 这类集群级 IPAM 通过 Kubernetes 资源协调分配。验证要用 `ping -I` 指定源，并注意 ICMP Redirect、ARP 缓存可能让后续包绕过 SBR，Linux Bridge 和真实交换机行为不同，需在生产环境实测。

## 实战场景

某团队给高性能业务 Pod 增加第二张网卡接存储网段，改造后出现两个问题。现象一：从管理网段 SSH 到 Pod 时常断连，抓包发现入站走 eth0、回包从 eth1 出去（非对称路由）。处理：为业务网卡建 SBR——`ip route add default via <storage-gw> dev eth1 table 100` 与 `ip rule add from <storage-prefix> table 100`，验证 `ping -I <管理IP>` 回包仍从 eth0 返回、`ping -I <存储IP>` 走 eth1。现象二：Pod 偶发连不上存储，检查发现另一节点上的 Pod 分到了相同 IP。处理：把附加网络的 IPAM 换成 Whereabouts，规划独立网段（如 192.168.1.0/24 仅给该附加网络）并限制 range；重新创建 Pod 后确认每节点分配互不重叠。验证恢复：清理 ARP 缓存后用 `ip neigh` 与 `ip rule show` 复核，持续抓包确认业务流量稳定走 eth1 且无 IP 冲突告警，最后把 SBR 配置固化到 NAD 的 plugins 链中并回归测试新节点扩容。

## 常见追问

### 追问 1：为什么云环境里 macvlan 可能不通而 ipvlan 能通，如何选择？

云平台的虚拟网络通常按端口 MAC 做二层校验（如 OpenStack 的 allow_address_pair 机制），macvlan 每个子接口有独立 MAC，平台会拦掉“非预期 MAC”的流量，需要额外放行；ipvlan 子接口共享父接口 MAC，天然通过校验。裸机环境两者都可用，macvlan 理解直观、行为传统；选择上：云环境优先 ipvlan，裸机可据团队熟悉度选择，性能都接近直通。此外 ipvlan 对内核版本有要求（L2 模式一般需要较新内核，参考发行版文档），老旧节点内核可能不支持，需以目标节点实际内核为准。

### 追问 2：SBR 规则会被 ICMP Redirect 绕过，生产上怎么保证流量路径稳定？

分几层处理：其一，禁用客户端对 Redirect 的接受（内核参数层面控制），让后续包始终查策略路由；其二，两端都配置 SBR，避免单边策略导致的路径不对称；其三，在目标生产网络（真实交换机还是 Linux Bridge）实测首包与后续包路径，因为两者行为不同；其四，用 `tcpdump` 在 eth1 上持续验证源地址符合预期，把“SBR 生效”纳入上线检查项，而不是配完就交付。

### 追问 3：多网卡 Pod 滚动升级或扩容时，IPAM 与注解有什么联动坑？

扩容新节点时，NAD 的 `master` 接口在节点上必须存在且命名一致，否则附加网卡创建失败导致 Pod 启动异常；Whereabouts 分配依赖节点可执行 CNI 与 Kubernetes API，节点网络面异常时表现为“IP 分配卡住”而不是网络不通。滚动升级若改变 Pod 注解（例如换 NAD），旧的 IP 释放与新分配存在时间差，高频扩缩容会加剧 IP 池碎片，需要监控池剩余量并预留范围。删除 Pod 后 IP 是否及时释放要用 IPPool 状态核对，避免“僵尸占用”耗尽网段。

## 易错点

- 以为 Multus 是新的网络插件：它是 Meta CNI，实际建网的是默认 CNI 和 NAD 里指定的 macvlan/ipvlan 等插件。
- 多网卡环境下不带 `-I` 直接 ping，包走了错误接口，却把结果当成“网络不通”。
- 忽略 ICMP Redirect 与 ARP 缓存会让后续包绕过 SBR，只在首包验证通过就交付。
- 用节点本地 IPAM 而非集群级 IPAM，跨节点出现 IP 冲突。
- 把 Linux Bridge 环境验证的 SBR 行为直接外推到真实交换机环境。

## 相关命令 / 配置 / 示例

```yaml
# NAD 示例：ipvlan L2 + Whereabouts 集群级 IPAM
apiVersion: "k8s.cni.cncf.io/v1"
kind: NetworkAttachmentDefinition
metadata:
  name: ipvlan-l2-whereabouts-conf
spec:
  config: '{
    "cniVersion": "0.3.1",
    "name": "ipvlan-l2-whereabouts",
    "type": "ipvlan",
    "master": "eth0",
    "mode": "l2",
    "ipam": {
      "type": "whereabouts",
      "range": "192.168.1.0/24",
      "range_start": "192.168.1.200",
      "range_end": "192.168.1.205"
    }
  }'
```

```yaml
# NAD 示例：macvlan + SBR 插件链，自动配置策略路由
apiVersion: "k8s.cni.cncf.io/v1"
kind: NetworkAttachmentDefinition
metadata:
  name: macvlan-sbr
spec:
  config: '{
    "cniVersion": "0.3.1",
    "name": "macvlan-sbr-net",
    "plugins": [
      {
        "type": "macvlan",
        "master": "eth1",
        "mode": "bridge",
        "ipam": {
          "type": "whereabouts",
          "range": "192.168.2.0/24",
          "gateway": "192.168.2.1"
        }
      },
      {"type": "sbr"}
    ]
  }'
```

```yaml
# Pod 注解示例：挂载多个 NAD，并指定接口名
apiVersion: v1
kind: Pod
metadata:
  name: multi-net-pod
  annotations:
    k8s.v1.cni.cncf.io/networks: |
      [
        {"name": "macvlan-conf"},
        {"name": "ipvlan-conf", "interface": "net2"}
      ]
spec:
  containers:
  - name: app
    image: nginx
```

```bash
# 验证策略路由是否生效
ip rule show
ip route show table 100
ping -I <源IP> <目标IP>
tcpdump -i eth1 icmp
```

## 动画讲解预留

- 是否适合动画：是
- 动画类型：网络路径
- 动画说明：适合动画化两条路径：一是 Multus 编排链（Pod 注解 → Multus → 默认 CNI 建 eth0 → NAD 插件建 eth1/eth2 → 完成网络命名空间配置）；二是 SBR 策略路由的包路径（源地址命中 ip rule → 查专属路由表 → 从对应网关/接口发出 → 回包沿原路返回），并叠加 ICMP Redirect 导致后续包绕过 SBR 的对比分支，直观展示路径变化。

## Desktop 复用说明

P2 desktop 可把“NAD 配置 / Pod 注解 / SBR 命令”映射为配置示例折叠块；把 Multus 编排链与 SBR 包路径标记为“网络路径”动画候选；元信息与答案分层可直接进入编辑表单与 draft inbox 预览。
