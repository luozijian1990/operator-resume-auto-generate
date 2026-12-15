# 面试题库

共 916 题。按目录编号定位，路径相对本文件。难度和标签缺失时按题名估算。

- 001 Ansible · 18
- 002 Kubernetes · 131
- 003 AWS · 57
- 004 CI/CD · 41
- 005 Middleware · 15
- 006 Cloud Native · 35
- 007 Docker · 34
- 008 ELK · 23
- 009 Jenkins · 13
- 010 Linux · 66
- 011 MySQL · 48
- 012 网络 · 38
- 013 Nginx · 34
- 014 综合 · 15
- 015 Process · 28
- 016 Prometheus · 42
- 017 Python · 19
- 018 Redis · 16
- 019 Shell · 19
- 020 Vibe Coding · 13
- 021 Website · 16
- 022 Zabbix · 10
- 023 场景题 · 185

## 001 Ansible

### Ansible 基础架构 工具选型与平台边界

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-001-001 | 如何解释 Ansible 的核心架构，以及 Inventory、模块、Task、Playbook、Role 之间的关系？ | 进阶 | Ansible, 架构, Inventory, Task, Playbook, Role | [原题](./001-Ansible/001-Ansible_基础架构_工具选型与平台边界/001-如何解释_Ansible_的核心架构_以及_Inventory_模块_Task_Playbo.md) |
| 001-001-002 | Ansible 与 Puppet、Chef 在架构和运维场景上有什么核心差异？ | 进阶 | Ansible, Puppet, Chef, 架构 | [原题](./001-Ansible/001-Ansible_基础架构_工具选型与平台边界/002-Ansible_与_Puppet_Chef_在架构和运维场景上有什么核心差异.md) |
| 001-001-003 | Ansible 是声明式还是过程式？它和可变基础设施、幂等收敛有什么关系？ | 基础 | Ansible | [原题](./001-Ansible/001-Ansible_基础架构_工具选型与平台边界/003-Ansible_是声明式还是过程式_它和可变基础设施_幂等收.md) |

### Inventory 变量 Facts 与模板配置

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-002-001 | 静态 Inventory 如何定义主机、分组和执行范围，生产中如何避免误操作？ | 进阶 | Ansible, Inventory | [原题](./001-Ansible/002-Inventory_变量_Facts_与模板配置/001-静态_Inventory_如何定义主机_分组和执行范围_生产中如.md) |
| 001-002-003 | 多环境配置和变量传递应如何组织，才能兼顾复用与隔离？ | 进阶 | Ansible | [原题](./001-Ansible/002-Inventory_变量_Facts_与模板配置/003-多环境配置和变量传递应如何组织_才能兼顾复用与隔.md) |
| 001-002-005 | 变量类型导致条件判断异常时，如何做类型转换和排查？ | 进阶 | Ansible, 排查 | [原题](./001-Ansible/002-Inventory_变量_Facts_与模板配置/005-变量类型导致条件判断异常时_如何做类型转换和排查.md) |
| 001-002-007 | 变量优先级冲突时，如何定位最终取值并治理覆盖风险？ | 进阶 | Ansible | [原题](./001-Ansible/002-Inventory_变量_Facts_与模板配置/007-变量优先级冲突时_如何定位最终取值并治理覆盖风险.md) |

### Playbook 结构 任务编排与流程控制

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-003-002 | handlers 和 notify 如何实现“配置变更后才 reload”？ | 进阶 | Ansible, handlers, notify, reload | [原题](./001-Ansible/003-Playbook_结构_任务编排与流程控制/002-handlers_和_notify_如何实现_配置变更后才_reload__.md) |
| 001-003-006 | 如何用 host pattern、组排除和 limit 精确选择目标主机？ | 进阶 | Ansible, host, pattern, limit | [原题](./001-Ansible/003-Playbook_结构_任务编排与流程控制/006-如何用_host_pattern_组排除和_limit_精确选择目标主机_.md) |
| 001-003-007 | include_tasks 和 import_tasks 有什么区别，什么时候分别使用？ | 基础 | Ansible, include_tasks, import_tasks | [原题](./001-Ansible/003-Playbook_结构_任务编排与流程控制/007-include_tasks_和_import_tasks_有什么区别_什么时候分别使用.md) |
| 001-003-009 | 如何设计一个可回滚的 Ansible 应用灰度发布 Playbook？ | 进阶 | Ansible, 回滚, 发布, Playbook | [原题](./001-Ansible/003-Playbook_结构_任务编排与流程控制/009-如何设计一个可回滚的_Ansible_应用灰度发布_Playbook_.md) |

### 模块 集合与插件扩展

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-004-001 | Ansible 模块体系如何理解，常用模块和文档查询怎么用？ | 进阶 | Ansible | [原题](./001-Ansible/004-模块_集合与插件扩展/001-Ansible_模块体系如何理解_常用模块和文档查询怎么用_.md) |
| 001-004-002 | Ansible 过滤器和自定义 filter plugin 如何使用和开发？ | 进阶 | Ansible, filter, plugin | [原题](./001-Ansible/004-模块_集合与插件扩展/002-Ansible_过滤器和自定义_filter_plugin_如何使用和开发_.md) |

### Role 工程化与复用场景

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-005-002 | 一个可复用 Role 应该有哪些目录，如何用于批量加入 K8s 集群？ | 进阶 | Ansible, Role, K8s | [原题](./001-Ansible/005-Role_工程化与复用场景/002-一个可复用_Role_应该有哪些目录_如何用于批量加入_K8s_.md) |

### 执行控制 权限 错误处理与幂等性

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-006-001 | become 和 become_user 如何设计权限提升，生产中有哪些风险？ | 进阶 | Ansible, become, become_user | [原题](./001-Ansible/006-执行控制_权限_错误处理与幂等性/001-become_和_become_user_如何设计权限提升_生产中有哪些风险.md) |
| 001-006-006 | lineinfile 修改配置文件时，如何保证幂等和可回滚？ | 进阶 | Ansible, lineinfile, 回滚 | [原题](./001-Ansible/006-执行控制_权限_错误处理与幂等性/006-lineinfile_修改配置文件时_如何保证幂等和可回滚_.md) |
| 001-006-007 | 如何测试 Ansible 项目，Molecule 和幂等性测试失败代表什么？ | 进阶 | Ansible, Molecule | [原题](./001-Ansible/006-执行控制_权限_错误处理与幂等性/007-如何测试_Ansible_项目_Molecule_和幂等性测试失败代表什.md) |

### Terraform IaC 协同与云资源编排

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 001-007-001 | Terraform 的工作原理是什么，state 在 IaC 中解决什么问题？ | 进阶 | Ansible, Terraform, state, IaC | [原题](./001-Ansible/007-Terraform_IaC_协同与云资源编排/001-Terraform_的工作原理是什么_state_在_IaC_中解决什么问题.md) |

## 002 Kubernetes

### 集群架构 控制面与基础对象

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 002-001-001 | Kubernetes 适合解决什么问题，哪些场景反而不该上 K8s？ | 进阶 | Kubernetes, K8s | [原题](./002-K8s/001-集群架构_控制面与基础对象/001-Kubernetes_适合解决什么问题_哪些场景反而不该上_K8s_.md) |
| 002-001-002 | 从功能和对象两个角度，如何说明 Kubernetes 的核心能力？ | 进阶 | Kubernetes | [原题](./002-K8s/001-集群架构_控制面与基础对象/002-从功能和对象两个角度_如何说明_Kubernetes_的核心能力.md) |
| 002-001-007 | Kubernetes 的优势、短板和应用场景如何系统复盘？ | 进阶 | Kubernetes | [原题](./002-K8s/001-集群架构_控制面与基础对象/007-Kubernetes_的优势_短板和应用场景如何系统复盘_.md) |
| 002-001-010 | Worker 节点如何加入集群，架构图里应重点说明哪些组件？ | 进阶 | Kubernetes, Worker, 架构 | [原题](./002-K8s/001-集群架构_控制面与基础对象/010-Worker_节点如何加入集群_架构图里应重点说明哪些组件.md) |
| 002-001-011 | Kubernetes 核心组件如何支撑高可用集群设计？ | 高级 | Kubernetes, 高可用 | [原题](./002-K8s/001-集群架构_控制面与基础对象/011-Kubernetes_核心组件如何支撑高可用集群设计_.md) |
| 002-001-012 | 生产环境里 K8s 控制面高可用应该怎么落地和验证？ | 高级 | Kubernetes, K8s, 高可用 | [原题](./002-K8s/001-集群架构_控制面与基础对象/012-生产环境里_K8s_控制面高可用应该怎么落地和验证_.md) |
| 002-001-014 | 多集群场景下 kubectl 如何切换上下文和发现资源类型？ | 进阶 | Kubernetes, kubectl | [原题](./002-K8s/001-集群架构_控制面与基础对象/014-多集群场景下_kubectl_如何切换上下文和发现资源类型_.md) |
| 002-001-016 | 如何解读 kubectl 输出，并用 exec 与服务信息辅助排查？ | 进阶 | Kubernetes, kubectl, exec, 排查 | [原题](./002-K8s/001-集群架构_控制面与基础对象/016-如何解读_kubectl_输出_并用_exec_与服务信息辅助排查_.md) |
| 002-001-017 | 声明式管理和 kubectl exec 的工作机制怎么解释？ | 进阶 | Kubernetes, kubectl, exec | [原题](./002-K8s/001-集群架构_控制面与基础对象/017-声明式管理和_kubectl_exec_的工作机制怎么解释_.md) |
| 002-001-018 | 实际排障中如何使用 kubectl exec，并区分命令式和声明式管理？ | 进阶 | Kubernetes, kubectl, exec | [原题](./002-K8s/001-集群架构_控制面与基础对象/018-实际排障中如何使用_kubectl_exec_并区分命令式和声明式.md) |
| 002-001-019 | Kubernetes 各组件如何通过 API Server 通信，kubectl exec 又走哪条链路？ | 进阶 | Kubernetes, API, Server, kubectl, exec | [原题](./002-K8s/001-集群架构_控制面与基础对象/019-Kubernetes_各组件如何通过_API_Server_通信_kubectl_exec_又走.md) |
| 002-001-020 | etcd 在 Kubernetes 中保存什么状态，一致性边界是什么？ | 高级 | Kubernetes, etcd | [原题](./002-K8s/001-集群架构_控制面与基础对象/020-etcd_在_Kubernetes_中保存什么状态_一致性边界是什么_.md) |
| 002-001-021 | 为什么通常只有 API Server 直接访问 etcd，业务数据该不该放进去？ | 进阶 | Kubernetes, API, Server, etcd | [原题](./002-K8s/001-集群架构_控制面与基础对象/021-为什么通常只有_API_Server_直接访问_etcd_业务数据该不该.md) |
| 002-001-023 | etcd 性能调优应该关注哪些参数和指标？ | 基础 | Kubernetes, etcd, 性能 | [原题](./002-K8s/001-集群架构_控制面与基础对象/023-etcd_性能调优应该关注哪些参数和指标_.md) |
| 002-001-025 | 生产中如何设计标签和选择器，避免 Service 或控制器选错对象？ | 进阶 | Kubernetes, Service | [原题](./002-K8s/001-集群架构_控制面与基础对象/025-生产中如何设计标签和选择器_避免_Service_或控制器选.md) |
| 002-001-026 | Namespace 的隔离边界是什么，Annotation 和 Label 怎么区分？ | 基础 | Kubernetes, Namespace, Annotation, Label | [原题](./002-K8s/001-集群架构_控制面与基础对象/026-Namespace_的隔离边界是什么_Annotation_和_Label_怎么区分_.md) |
| 002-001-029 | 如何查询和切换 Namespace，并理解它不等于网络隔离？ | 进阶 | Kubernetes, Namespace, 网络 | [原题](./002-K8s/001-集群架构_控制面与基础对象/029-如何查询和切换_Namespace_并理解它不等于网络隔离_.md) |
| 002-001-031 | 如何确认当前 Namespace，以及 kube-public 这类命名空间的用途？ | 进阶 | Kubernetes, Namespace, kube-public | [原题](./002-K8s/001-集群架构_控制面与基础对象/031-如何确认当前_Namespace_以及_kube-public_这类命名空间的用.md) |
| 002-001-033 | 多团队环境下如何用 Namespace、Label 和 RBAC 做资源可见性治理？ | 进阶 | Kubernetes, Namespace, Label, RBAC | [原题](./002-K8s/001-集群架构_控制面与基础对象/033-多团队环境下如何用_Namespace_Label_和_RBAC_做资源可见性.md) |
| 002-001-034 | 对象组织、标签选择和团队资源治理应该怎么设计？ | 基础 | Kubernetes | [原题](./002-K8s/001-集群架构_控制面与基础对象/034-对象组织_标签选择和团队资源治理应该怎么设计_.md) |
| 002-001-035 | Controller 的控制循环和期望状态机制是什么？ | 进阶 | Kubernetes, Controller | [原题](./002-K8s/001-集群架构_控制面与基础对象/035-Controller_的控制循环和期望状态机制是什么_.md) |
| 002-001-036 | 控制循环在生产故障恢复中是如何工作的？ | 高级 | Kubernetes, 故障, 恢复 | [原题](./002-K8s/001-集群架构_控制面与基础对象/036-控制循环在生产故障恢复中是如何工作的_.md) |
| 002-001-037 | etcd Lease 与 KeepAlive 如何工作，客户端失联时怎样避免错误保活判断？ | 高级 | Kubernetes, etcd, Lease, KeepAlive | [原题](./002-K8s/001-集群架构_控制面与基础对象/037-etcd_Lease_与_KeepAlive_如何工作_客户端失联时怎样避免错.md) |
| 002-001-038 | etcd Watch 遇到 compacted revision 时，客户端如何安全重建状态？ | 高级 | Kubernetes, etcd, Watch, compacted, revision, 安全 | [原题](./002-K8s/001-集群架构_控制面与基础对象/038-etcd_Watch_遇到_compacted_revision_时_客户端如何安全重建状.md) |

### Pod 工作负载与发布生命周期

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 002-002-002 | 多容器 Pod 有哪些典型协作模式，Pod 在调度和网络上有哪些硬边界？ | 基础 | Kubernetes, Pod, 调度, 网络 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/002-多容器_Pod_有哪些典型协作模式_Pod_在调度和网络上有.md) |
| 002-002-003 | Pause 容器在 Pod 内部扮演什么角色，Pod 的设计取舍如何影响生产选型？ | 进阶 | Kubernetes, Pause, Pod | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/003-Pause_容器在_Pod_内部扮演什么角色_Pod_的设计取舍如何.md) |
| 002-002-007 | 如何在实际集群中区分静态 Pod 和普通 Pod，它们的故障排查思路有何不同？ | 进阶 | Kubernetes, Pod, 故障, 排查 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/007-如何在实际集群中区分静态_Pod_和普通_Pod_它们的故障.md) |
| 002-002-008 | 如何用 kubectl 查询和过滤 Pod，多容器场景下怎么看日志？ | 进阶 | Kubernetes, kubectl, Pod, 日志 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/008-如何用_kubectl_查询和过滤_Pod_多容器场景下怎么看日志.md) |
| 002-002-009 | Pod 日志排障有哪些常见场景，静态 Pod 的日志查看有何特殊之处？ | 进阶 | Kubernetes, Pod, 日志 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/009-Pod_日志排障有哪些常见场景_静态_Pod_的日志查看有何.md) |
| 002-002-010 | 怎样在特定命名空间中创建和查找 Pod，标签如何将 Pod 和 Service 联动？ | 进阶 | Kubernetes, Pod, Service | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/010-怎样在特定命名空间中创建和查找_Pod_标签如何将_Pod_.md) |
| 002-002-012 | Pod 删除不是瞬时的——优雅终止窗口内发生了什么？Init Container 如何改变启动语义？ | 进阶 | Kubernetes, Pod, Init, Container | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/012-Pod_删除不是瞬时的__优雅终止窗口内发生了什么_Init_Con.md) |
| 002-002-015 | Pod 删除卡住、生命周期钩子导致的滚动更新故障——如何从现象出发一步步定位？ | 进阶 | Kubernetes, Pod, 故障 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/015-Pod_删除卡住_生命周期钩子导致的滚动更新故障__如何.md) |
| 002-002-016 | Pod 出现的 Running 不等于可用——状态原因分类与 Init Container 的典型模式如何理解？ | 进阶 | Kubernetes, Pod, Running, Init, Container | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/016-Pod_出现的_Running_不等于可用__状态原因分类与_Init_Contai.md) |
| 002-002-017 | 生产 Pod 异常状态的系统性排查——从 STATUS 列出发，如何形成可复用的排障决策树？ | 进阶 | Kubernetes, Pod, 排查, STATUS | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/017-生产_Pod_异常状态的系统性排查__从_STATUS_列出发_如何.md) |
| 002-002-019 | 探针配置错误导致的线上事故——如何从信号、日志、Events 中快速定位 readiness/liveness 失败的根因？ | 进阶 | Kubernetes, 日志, Events, readiness, liveness | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/019-探针配置错误导致的线上事故__如何从信号_日志_Events_.md) |
| 002-002-021 | 重启策略、探针方式与健康检查排障在生产环境中如何落地和排查？ | 进阶 | Kubernetes, 排查 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/021-重启策略_探针方式与健康检查排障在生产环境中如何.md) |
| 002-002-022 | Deployment、StatefulSet、ReplicaSet 和 ReplicationController 在机制上到底有什么区别？ | 进阶 | Kubernetes, Deployment, StatefulSet, ReplicaSet, ReplicationController | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/022-Deployment_StatefulSet_ReplicaSet_和_ReplicationController_在机制上.md) |
| 002-002-023 | 生产环境中怎么决策用 Deployment 还是 StatefulSet？选错了怎么发现和纠正？ | 进阶 | Kubernetes, Deployment, StatefulSet | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/023-生产环境中怎么决策用_Deployment_还是_StatefulSet_选错了.md) |
| 002-002-025 | Deployment 的创建、编辑、删除操作卡住或失败时怎么排查？ | 进阶 | Kubernetes, Deployment, 排查 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/025-Deployment_的创建_编辑_删除操作卡住或失败时怎么排查.md) |
| 002-002-026 | 如何排查和修复一个写错了的 Deployment 清单？副本声明有哪些常见错误？ | 进阶 | Kubernetes, 排查, Deployment | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/026-如何排查和修复一个写错了的_Deployment_清单_副本声明.md) |
| 002-002-028 | Deployment 扩缩容的内部机制是怎样的？ReplicaSet 在其中的角色是什么？删除操作如何级联？ | 进阶 | Kubernetes, Deployment, ReplicaSet | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/028-Deployment_扩缩容的内部机制是怎样的_ReplicaSet_在其中的.md) |
| 002-002-029 | 线上扩缩容操作出问题怎么排查？ReplicaSet 异常怎么定位？ | 进阶 | Kubernetes, 排查, ReplicaSet | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/029-线上扩缩容操作出问题怎么排查_ReplicaSet_异常怎么定位.md) |
| 002-002-031 | ReplicaSet 创建事件、默认副本与选择器规则在生产环境中如何落地和排查？ | 进阶 | Kubernetes, ReplicaSet, 排查 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/031-ReplicaSet_创建事件_默认副本与选择器规则在生产环境中.md) |
| 002-002-032 | ReplicaSet 的标签漂移、孤儿 Pod 与级联删除的机制和边界是什么？ | 进阶 | Kubernetes, ReplicaSet, Pod | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/032-ReplicaSet_的标签漂移_孤儿_Pod_与级联删除的机制和边界.md) |
| 002-002-033 | 生产环境中 ReplicaSet 标签不匹配的排查路径和必填字段校验是如何工作的？ | 进阶 | Kubernetes, ReplicaSet, 排查 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/033-生产环境中_ReplicaSet_标签不匹配的排查路径和必填字段.md) |
| 002-002-034 | ReplicaSet 的删除影响、标签漂移触发机制和状态验证在生产中如何操作？ | 进阶 | Kubernetes, ReplicaSet | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/034-ReplicaSet_的删除影响_标签漂移触发机制和状态验证在生.md) |
| 002-002-036 | 如何将 ReplicaSet 公开为 Service，以及 YAML 清单的常见错误怎么排查修复？ | 进阶 | Kubernetes, ReplicaSet, Service, YAML, 排查 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/036-如何将_ReplicaSet_公开为_Service_以及_YAML_清单的常见错误.md) |
| 002-002-037 | 生产环境下如何排查控制器链路——从 RS 状态异常到 Deployment 命令链的完整排障路径？ | 进阶 | Kubernetes, 排查, RS, Deployment | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/037-生产环境下如何排查控制器链路__从_RS_状态异常到_Deplo.md) |
| 002-002-039 | 生产环境里如何验证控制器关系——Deployment 与 RS 的调谐机制及 RS 与 DaemonSet 的对比？ | 进阶 | Kubernetes, Deployment, RS, DaemonSet | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/039-生产环境里如何验证控制器关系__Deployment_与_RS_的调谐.md) |
| 002-002-040 | `kubectl create deployment` 背后的完整对象创建链路是什么？为什么有 RS 还需要 Deployment？ | 进阶 | Kubernetes, kubectl, create, deployment, RS, Deployment | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/040-_kubectl_create_deployment__背后的完整对象创建链路是什么.md) |
| 002-002-041 | 工作负载控制器选型与副本管理复盘应该如何落地？ | 进阶 | Kubernetes | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/041-工作负载控制器选型与副本管理复盘应该如何落地_.md) |
| 002-002-042 | DaemonSet 解决了什么问题？它的工作方式和典型运维场景是什么？ | 进阶 | Kubernetes, DaemonSet | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/042-DaemonSet_解决了什么问题_它的工作方式和典型运维场景.md) |
| 002-002-043 | StatefulSet、Job、CronJob 三者各自解决什么问题？它们的能力边界在哪里，什么场景下不能互相替代？ | 进阶 | Kubernetes, StatefulSet, Job, CronJob | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/043-StatefulSet_Job_CronJob_三者各自解决什么问题_它们的能力.md) |
| 002-002-044 | CronJob 在 YAML 清单中有哪些常见的配置风险？Job 和 CronJob 的差异如何指导批处理工作负载的选型？ | 进阶 | Kubernetes, CronJob, YAML, Job | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/044-CronJob_在_YAML_清单中有哪些常见的配置风险_Job_和_CronJob.md) |
| 002-002-046 | Deployment 滚动更新卡住（stuck rollout）时，如何系统性地排查和恢复？ | 进阶 | Kubernetes, Deployment, stuck, rollout, 排查, 恢复 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/046-Deployment_滚动更新卡住_stuck_rollout_时_如何系统性地排查.md) |
| 002-002-047 | Deployment 回滚机制的底层原理是什么？蓝绿部署在 K8s 中如何实现，和滚动更新有什么区别？ | 进阶 | Kubernetes, Deployment, 回滚, K8s | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/047-Deployment_回滚机制的底层原理是什么_蓝绿部署在_K8s_中.md) |
| 002-002-049 | 如何控制 Deployment 滚动更新的快慢？回滚操作有什么注意事项？滚动更新、蓝绿、金丝雀三种策略各自适合什么场景？ | 进阶 | Kubernetes, Deployment, 回滚 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/049-如何控制_Deployment_滚动更新的快慢_回滚操作有什么注.md) |
| 002-002-052 | Helm 的部署、版本控制与发布管理的核心机制和边界是什么？ | 进阶 | Kubernetes, Helm, 发布 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/052-Helm_的部署_版本控制与发布管理的核心机制和边界是什.md) |
| 002-002-054 | Helm 的 Chart 查找、Values 覆盖、升级与回滚操作有哪些关键点？ | 基础 | Kubernetes, Helm, Chart, Values, 回滚 | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/054-Helm_的_Chart_查找_Values_覆盖_升级与回滚操作有哪些关键.md) |
| 002-002-056 | Kustomize 解决什么问题，它的 Base / Overlay 模式与 Helm 有什么本质区别？ | 基础 | Kubernetes, Kustomize, Base, Overlay, Helm | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/056-Kustomize_解决什么问题_它的_Base___Overlay_模式与_Helm_有什.md) |
| 002-002-057 | Kustomize build 排障和生产落地中应该关注哪些关键环节？ | 进阶 | Kubernetes, Kustomize, build | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/057-Kustomize_build_排障和生产落地中应该关注哪些关键环节.md) |
| 002-002-061 | CRD 的使用场景、Operator 选型和 Kubernetes 扩展模式应该怎么系统复盘？ | 进阶 | Kubernetes, CRD, Operator | [原题](./002-K8s/002-Pod_工作负载与发布生命周期/061-CRD_的使用场景_Operator_选型和_Kubernetes_扩展模式应该怎.md) |

### 调度 资源 伸缩与容量管理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 002-003-002 | Scheduler 作用、过滤打分与调度流程在生产环境中如何落地和排查？ | 进阶 | Kubernetes, Scheduler, 调度, 排查 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/002-Scheduler_作用_过滤打分与调度流程在生产环境中如何落.md) |
| 002-003-003 | nodeName、自定义调度器与多调度器选择的核心机制和生产边界是什么？ | 进阶 | Kubernetes, nodeName, 调度 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/003-nodeName_自定义调度器与多调度器选择的核心机制和生产.md) |
| 002-003-005 | 节点亲和性 required/preferred 规则实践的核心机制和生产边界是什么？ | 进阶 | Kubernetes, required, preferred | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/005-节点亲和性_required_preferred_规则实践的核心机制和生产.md) |
| 002-003-008 | 污点、容忍度与 NoSchedule 故障修复在生产环境中如何落地和排查？ | 进阶 | Kubernetes, NoSchedule, 故障, 排查 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/008-污点_容忍度与_NoSchedule_故障修复在生产环境中如何落.md) |
| 002-003-010 | 调度方式、节点放置与约束策略复盘在生产环境中如何落地和排查？ | 进阶 | Kubernetes, 调度, 排查 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/010-调度方式_节点放置与约束策略复盘在生产环境中如何.md) |
| 002-003-013 | 资源请求配置、OOM 行为与不可压缩内存的核心机制和生产边界是什么？ | 进阶 | Kubernetes, OOM | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/013-资源请求配置_OOM_行为与不可压缩内存的核心机制和生.md) |
| 002-003-014 | 资源请求配置、OOM 行为与不可压缩内存在生产环境中如何落地和排查？ | 进阶 | Kubernetes, OOM, 排查 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/014-资源请求配置_OOM_行为与不可压缩内存在生产环境中如.md) |
| 002-003-016 | cgroup、QoS 等级与资源限制底层机制在生产环境中如何落地和排查？ | 进阶 | Kubernetes, cgroup, QoS, 排查 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/016-cgroup_QoS_等级与资源限制底层机制在生产环境中如何落.md) |
| 002-003-017 | HPA 作用、自动扩容机制与实现链路的核心原理和生产边界是什么？ | 进阶 | Kubernetes, HPA, 扩容 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/017-HPA_作用_自动扩容机制与实现链路的核心原理和生产边.md) |
| 002-003-018 | Metrics Server、资源指标与监控数据来源应该怎么向面试官讲清楚？ | 基础 | Kubernetes, Metrics, Server, 监控 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/018-Metrics_Server_资源指标与监控数据来源应该怎么向面试官.md) |
| 002-003-019 | 生产环境中如何处理指标驱动扩缩容、采集链路与容量联动？ | 进阶 | Kubernetes, 容量 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/019-生产环境中如何处理指标驱动扩缩容_采集链路与容量.md) |
| 002-003-020 | ResourceQuota 作用、创建方式与团队资源限制的核心机制和生产边界是什么？ | 进阶 | Kubernetes, ResourceQuota | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/020-ResourceQuota_作用_创建方式与团队资源限制的核心机制和.md) |
| 002-003-022 | 对象数量配额、大规模集群容量与多租户治理应该如何落地？ | 进阶 | Kubernetes, 容量 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/022-对象数量配额_大规模集群容量与多租户治理应该如何.md) |
| 002-003-023 | Pending 原因、资源不足与调度失败排查应该如何排查和验证？ | 进阶 | Kubernetes, Pending, 调度, 排查 | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/023-Pending_原因_资源不足与调度失败排查应该如何排查和验.md) |
| 002-003-024 | Evicted、大量驱逐与资源压力处理应该怎么向面试官讲清楚？ | 基础 | Kubernetes, Evicted | [原题](./002-K8s/003-调度_资源_伸缩与容量管理/024-Evicted_大量驱逐与资源压力处理应该怎么向面试官讲清.md) |

### Service Ingress 与集群网络

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 002-004-001 | Service 概念、创建方式与基础暴露能力的核心机制和生产边界是什么？ | 进阶 | Kubernetes, Service | [原题](./002-K8s/004-Service_Ingress_与集群网络/001-Service_概念_创建方式与基础暴露能力的核心机制和生产.md) |
| 002-004-006 | Endpoint、EndpointSlice 与后端关联机制在生产环境中如何落地和排查？ | 进阶 | Kubernetes, Endpoint, EndpointSlice, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/006-Endpoint_EndpointSlice_与后端关联机制在生产环境中如何落.md) |
| 002-004-011 | 负载均衡、服务发现与资源配额关联场景应该如何落地？ | 进阶 | Kubernetes | [原题](./002-K8s/004-Service_Ingress_与集群网络/011-负载均衡_服务发现与资源配额关联场景应该如何落地.md) |
| 002-004-012 | Service 功能、公开类型与 Endpoint 复盘应该如何落地？ | 进阶 | Kubernetes, Service, Endpoint | [原题](./002-K8s/004-Service_Ingress_与集群网络/012-Service_功能_公开类型与_Endpoint_复盘应该如何落地_.md) |
| 002-004-013 | kube-proxy 作用、Service 转发与负载均衡基础应该怎么向面试官讲清楚？ | 基础 | Kubernetes, kube-proxy, Service | [原题](./002-K8s/004-Service_Ingress_与集群网络/013-kube-proxy_作用_Service_转发与负载均衡基础应该怎么向面.md) |
| 002-004-014 | iptables、IPVS 模式与后端分发策略的核心原理和生产边界是什么？ | 进阶 | Kubernetes, iptables, IPVS | [原题](./002-K8s/004-Service_Ingress_与集群网络/014-iptables_IPVS_模式与后端分发策略的核心原理和生产边界.md) |
| 002-004-016 | kube-proxy 代理模式、规则修改与性能差异在生产环境中如何落地和排查？ | 进阶 | Kubernetes, kube-proxy, 性能, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/016-kube-proxy_代理模式_规则修改与性能差异在生产环境中如.md) |
| 002-004-017 | iptables 负载均衡实现与 kube-proxy 功能复盘的核心原理和生产边界是什么？ | 进阶 | Kubernetes, iptables, kube-proxy | [原题](./002-K8s/004-Service_Ingress_与集群网络/017-iptables_负载均衡实现与_kube-proxy_功能复盘的核心原理和.md) |
| 002-004-019 | Ingress 作用、Service 对比与外部访问路径在生产环境中如何落地和排查？ | 进阶 | Kubernetes, Ingress, Service, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/019-Ingress_作用_Service_对比与外部访问路径在生产环境中如.md) |
| 002-004-020 | Ingress 规则、Host、Backend 与通配符风险的核心机制和生产边界是什么？ | 进阶 | Kubernetes, Ingress, Host, Backend | [原题](./002-K8s/004-Service_Ingress_与集群网络/020-Ingress_规则_Host_Backend_与通配符风险的核心机制和生产.md) |
| 002-004-022 | Ingress Controller、默认后端与 TLS 配置的核心机制和生产边界是什么？ | 进阶 | Kubernetes, Ingress, Controller, TLS | [原题](./002-K8s/004-Service_Ingress_与集群网络/022-Ingress_Controller_默认后端与_TLS_配置的核心机制和生产边.md) |
| 002-004-024 | 公网访问、Service/Ingress 差异与控制器选型的核心机制和生产边界是什么？ | 进阶 | Kubernetes, Service, Ingress | [原题](./002-K8s/004-Service_Ingress_与集群网络/024-公网访问_Service_Ingress_差异与控制器选型的核心机制和.md) |
| 002-004-026 | Ingress 故障、客户端 IP 与上传限制处理应该如何排查和验证？ | 进阶 | Kubernetes, Ingress, 故障, IP, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/026-Ingress_故障_客户端_IP_与上传限制处理应该如何排查和.md) |
| 002-004-027 | Gateway 迁移、Traefik 对比与入口流量演进在生产环境中怎么区分？ | 进阶 | Kubernetes, Gateway, Traefik | [原题](./002-K8s/004-Service_Ingress_与集群网络/027-Gateway_迁移_Traefik_对比与入口流量演进在生产环境中怎.md) |
| 002-004-028 | Pod DNS 解析流程与集群内服务寻址应该怎么向面试官讲清楚？ | 基础 | Kubernetes, Pod, DNS | [原题](./002-K8s/004-Service_Ingress_与集群网络/028-Pod_DNS_解析流程与集群内服务寻址应该怎么向面试官讲.md) |
| 002-004-030 | 网络模型、CNI 模型与 Flannel/Calico 基础在生产环境中如何落地和排查？ | 进阶 | Kubernetes, 网络, CNI, Flannel, Calico, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/030-网络模型_CNI_模型与_Flannel_Calico_基础在生产环境中如何.md) |
| 002-004-033 | CRI/CNI/CSI 边界、运行时选择与网络插件复盘在生产环境中怎么区分？ | 进阶 | Kubernetes, CRI, CNI, CSI, 网络 | [原题](./002-K8s/004-Service_Ingress_与集群网络/033-CRI_CNI_CSI_边界_运行时选择与网络插件复盘在生产环境.md) |
| 002-004-034 | NetworkPolicy 概念、默认连通性与流量控制对象应该怎么向面试官讲清楚？ | 基础 | Kubernetes, NetworkPolicy | [原题](./002-K8s/004-Service_Ingress_与集群网络/034-NetworkPolicy_概念_默认连通性与流量控制对象应该怎么向.md) |
| 002-004-035 | 入口/出口策略、用例与冲突判定的核心原理和生产边界是什么？ | 进阶 | Kubernetes | [原题](./002-K8s/004-Service_Ingress_与集群网络/035-入口_出口策略_用例与冲突判定的核心原理和生产边界.md) |
| 002-004-036 | 生产环境中如何处理NetworkPolicy 原理、实现与使用场景复盘？ | 进阶 | Kubernetes, NetworkPolicy | [原题](./002-K8s/004-Service_Ingress_与集群网络/036-生产环境中如何处理NetworkPolicy_原理_实现与使用场景复.md) |
| 002-004-037 | 应用不可访问、Pod 跨节点通信与连通性排查应该如何排查和验证？ | 进阶 | Kubernetes, Pod, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/037-应用不可访问_Pod_跨节点通信与连通性排查应该如何排.md) |
| 002-004-038 | Ingress 暴露失败与访问慢排查链路应该如何排查和验证？ | 进阶 | Kubernetes, Ingress, 排查 | [原题](./002-K8s/004-Service_Ingress_与集群网络/038-Ingress_暴露失败与访问慢排查链路应该如何排查和验证.md) |
| 002-004-039 | Calico Route Reflector 如何降低 BGP 邻居规模，如何设计故障域？ | 高级 | Kubernetes, Calico, Route, Reflector, BGP, 故障 | [原题](./002-K8s/004-Service_Ingress_与集群网络/039-Calico_Route_Reflector_如何降低_BGP_邻居规模_如何设计故障.md) |
| 002-004-040 | Cilium Identity 如何把策略从 IP 地址解耦，身份变化时如何排障？ | 高级 | Kubernetes, Cilium, Identity, IP | [原题](./002-K8s/004-Service_Ingress_与集群网络/040-Cilium_Identity_如何把策略从_IP_地址解耦_身份变化时如何.md) |
| 002-004-041 | Cilium kube-proxy replacement 与 Socket LB 如何工作，兼容边界是什么？ | 高级 | Kubernetes, Cilium, kube-proxy, replacement, Socket, LB | [原题](./002-K8s/004-Service_Ingress_与集群网络/041-Cilium_kube-proxy_replacement_与_Socket_LB_如何工作_兼容边界是.md) |
| 002-004-042 | Multus 如何为 Pod 提供多网卡，并处理多默认路由和 IP 冲突？ | 高级 | Kubernetes, Multus, Pod, IP | [原题](./002-K8s/004-Service_Ingress_与集群网络/042-Multus_如何为_Pod_提供多网卡_并处理多默认路由和_IP_冲.md) |

### 存储 配置与安全治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 002-005-001 | 生产环境中如何处理ConfigMap、Secret 作用与配置注入场景？ | 进阶 | Kubernetes, ConfigMap, Secret | [原题](./002-K8s/005-存储_配置与安全治理/001-生产环境中如何处理ConfigMap_Secret_作用与配置注入场景.md) |
| 002-005-002 | Secret 创建方式、类型与安全边界在生产环境中怎么区分？ | 进阶 | Kubernetes, Secret, 安全 | [原题](./002-K8s/005-存储_配置与安全治理/002-Secret_创建方式_类型与安全边界在生产环境中怎么区分.md) |
| 002-005-003 | 生产环境中如何处理Secret 清单风险、Git 加密与 ConfigMap 用法？ | 进阶 | Kubernetes, Secret, Git, ConfigMap | [原题](./002-K8s/005-存储_配置与安全治理/003-生产环境中如何处理Secret_清单风险_Git_加密与_ConfigMap_.md) |
| 002-005-004 | 生产环境中如何处理ConfigMap/Secret 使用方式与敏感信息治理？ | 进阶 | Kubernetes, ConfigMap, Secret | [原题](./002-K8s/005-存储_配置与安全治理/004-生产环境中如何处理ConfigMap_Secret_使用方式与敏感信息.md) |
| 002-005-008 | PV 类型、可用性、PVC 与卷快照在生产环境中如何落地和排查？ | 进阶 | Kubernetes, PV, PVC, 排查 | [原题](./002-K8s/005-存储_配置与安全治理/008-PV_类型_可用性_PVC_与卷快照在生产环境中如何落地和排.md) |
| 002-005-010 | StorageClass、动态供给与访问模式在生产环境中如何落地和排查？ | 进阶 | Kubernetes, StorageClass, 排查 | [原题](./002-K8s/005-存储_配置与安全治理/010-StorageClass_动态供给与访问模式在生产环境中如何落地.md) |
| 002-005-012 | CSI、回收策略与存储生命周期在生产环境中如何落地和排查？ | 进阶 | Kubernetes, CSI, 存储, 排查 | [原题](./002-K8s/005-存储_配置与安全治理/012-CSI_回收策略与存储生命周期在生产环境中如何落地和.md) |
| 002-005-013 | 共享存储、数据持久化方式与 PV 生命周期的核心机制和生产边界是什么？ | 进阶 | Kubernetes, 存储, PV | [原题](./002-K8s/005-存储_配置与安全治理/013-共享存储_数据持久化方式与_PV_生命周期的核心机制和.md) |
| 002-005-015 | 数据库上 K8s、常见存储方案与 CSI 复盘的核心机制和生产边界是什么？ | 进阶 | Kubernetes, K8s, 存储, CSI | [原题](./002-K8s/005-存储_配置与安全治理/015-数据库上_K8s_常见存储方案与_CSI_复盘的核心机制和生.md) |
| 002-005-017 | Volume 基础、卷类型与容器间共享应该怎么向面试官讲清楚？ | 基础 | Kubernetes, Volume | [原题](./002-K8s/005-存储_配置与安全治理/017-Volume_基础_卷类型与容器间共享应该怎么向面试官讲清.md) |
| 002-005-018 | 临时卷、emptyDir、hostPath 与数据边界在生产环境中怎么区分？ | 进阶 | Kubernetes, emptyDir, hostPath | [原题](./002-K8s/005-存储_配置与安全治理/018-临时卷_emptyDir_hostPath_与数据边界在生产环境中怎么区.md) |
| 002-005-021 | ServiceAccount、用户账户与默认账户行为的核心机制和生产边界是什么？ | 进阶 | Kubernetes, ServiceAccount | [原题](./002-K8s/005-存储_配置与安全治理/021-ServiceAccount_用户账户与默认账户行为的核心机制和生产.md) |
| 002-005-022 | ServiceAccount、用户账户与默认账户行为在生产环境中如何落地和排查？ | 进阶 | Kubernetes, ServiceAccount, 排查 | [原题](./002-K8s/005-存储_配置与安全治理/022-ServiceAccount_用户账户与默认账户行为在生产环境中如何.md) |
| 002-005-023 | 安全上下文、集群安全配置与最佳实践的核心机制和生产边界是什么？ | 进阶 | Kubernetes, 安全 | [原题](./002-K8s/005-存储_配置与安全治理/023-安全上下文_集群安全配置与最佳实践的核心机制和生.md) |
| 002-005-024 | 安全上下文、集群安全配置与最佳实践在生产环境中如何落地和排查？ | 进阶 | Kubernetes, 安全, 排查 | [原题](./002-K8s/005-存储_配置与安全治理/024-安全上下文_集群安全配置与最佳实践在生产环境中如.md) |
| 002-005-025 | Gatekeeper、Conftest、Datree 与策略校验的核心机制和生产边界是什么？ | 进阶 | Kubernetes, Gatekeeper, Conftest, Datree | [原题](./002-K8s/005-存储_配置与安全治理/025-Gatekeeper_Conftest_Datree_与策略校验的核心机制和生产边界.md) |
| 002-005-027 | 准入控制、PodSecurityPolicy 与服务网格边界在生产环境中怎么区分？ | 进阶 | Kubernetes, PodSecurityPolicy | [原题](./002-K8s/005-存储_配置与安全治理/027-准入控制_PodSecurityPolicy_与服务网格边界在生产环境中.md) |
| 002-005-028 | kubeconfig 内容、证书续签与访问凭据治理的核心机制和生产边界是什么？ | 进阶 | Kubernetes, kubeconfig | [原题](./002-K8s/005-存储_配置与安全治理/028-kubeconfig_内容_证书续签与访问凭据治理的核心机制和生.md) |
| 002-005-030 | Sealed Secrets 的 sealing key 续期、业务 Secret 轮换和灾备恢复有什么区别？ | 中级 | Kubernetes, Sealed, Secrets, sealing, key, Secret | [原题](./002-K8s/005-存储_配置与安全治理/030-Sealed_Secrets_的_sealing_key_续期_业务_Secret_轮换和灾备恢.md) |

### 运维排障 可观测性与备份恢复

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 002-006-001 | ContainerCreating、ErrImagePull 与镜像策略排查的核心机制和生产边界是什么？ | 进阶 | Kubernetes, ContainerCreating, ErrImagePull, 排查 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/001-ContainerCreating_ErrImagePull_与镜像策略排查的核心机制和.md) |
| 002-006-003 | CrashLoopBackOff、Terminating 与频繁重启排查应该如何排查和验证？ | 进阶 | Kubernetes, CrashLoopBackOff, Terminating, 排查 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/003-CrashLoopBackOff_Terminating_与频繁重启排查应该如何排查和.md) |
| 002-006-004 | kubelet 停止、节点 NotReady 与维护影响应该如何排查和验证？ | 进阶 | Kubernetes, kubelet, NotReady, 排查 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/004-kubelet_停止_节点_NotReady_与维护影响应该如何排查和验.md) |
| 002-006-007 | K8s 日志管理、EFK 与日志采集方案在生产环境中如何落地和排查？ | 进阶 | Kubernetes, K8s, 日志, EFK, 排查 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/007-K8s_日志管理_EFK_与日志采集方案在生产环境中如何落地.md) |
| 002-006-009 | Velero、PVC、etcd 与集群备份恢复应该怎么向面试官讲清楚？ | 基础 | Kubernetes, Velero, PVC, etcd, 备份, 恢复 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/009-Velero_PVC_etcd_与集群备份恢复应该怎么向面试官讲清楚.md) |
| 002-006-010 | AKS、集群联邦、KubeVirt 与多集群平台治理的核心机制和生产边界是什么？ | 进阶 | Kubernetes, AKS, KubeVirt | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/010-AKS_集群联邦_KubeVirt_与多集群平台治理的核心机制和生.md) |
| 002-006-012 | K8s 运维最佳实践、服务验证与故障经验复盘应该如何排查和验证？ | 进阶 | Kubernetes, K8s, 故障, 排查 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/012-K8s_运维最佳实践_服务验证与故障经验复盘应该如何排.md) |
| 002-006-013 | etcd Learner 为什么能降低扩容风险，何时才可以安全晋升？ | 高级 | Kubernetes, etcd, Learner, 扩容, 安全 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/013-etcd_Learner_为什么能降低扩容风险_何时才可以安全晋升.md) |
| 002-006-014 | etcd 触发 NOSPACE 后如何安全恢复写入并验证？ | 高级 | Kubernetes, etcd, NOSPACE, 安全, 恢复 | [原题](./002-K8s/006-运维排障_可观测性与备份恢复/014-etcd_触发_NOSPACE_后如何安全恢复写入并验证_.md) |

## 003 AWS

### AWS 基础架构 账号与全局服务

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-001-003 | 如何解释 区域、可用区、边缘节点、ARN、账号与访问方式 的核心机制和生产限制？ | 进阶 | AWS, ARN | [原题](./003-Aws/001-AWS_基础架构_账号与全局服务/003-如何解释_区域_可用区_边缘节点_ARN_账号与访问方式_的.md) |

### 安全 身份与合规治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-002-001 | Cognito、身份联合与应用访问控制 在生产运维中应该怎么设计、配置和排障？ | 进阶 | AWS, Cognito | [原题](./003-Aws/002-安全_身份与合规治理/001-Cognito_身份联合与应用访问控制_在生产运维中应该怎么.md) |
| 003-002-004 | IAM 用户、角色、策略、MFA 与权限边界（第 3 组）在 IAM 权限治理场景下怎么串成生产级答案？ | 进阶 | AWS, IAM, MFA | [原题](./003-Aws/002-安全_身份与合规治理/004-IAM_用户_角色_策略_MFA_与权限边界_第_3_组_在_IAM_权限治.md) |
| 003-002-014 | 如何讲清 KMS、ACM、CloudHSM 与密钥证书管理 的定位、适用场景和边界？ | 进阶 | AWS, KMS, ACM, CloudHSM | [原题](./003-Aws/002-安全_身份与合规治理/014-如何讲清_KMS_ACM_CloudHSM_与密钥证书管理_的定位_适用场.md) |
| 003-002-015 | 如何解释 KMS、ACM、CloudHSM 与密钥证书管理 的核心机制和生产限制？ | 进阶 | AWS, KMS, ACM, CloudHSM | [原题](./003-Aws/002-安全_身份与合规治理/015-如何解释_KMS_ACM_CloudHSM_与密钥证书管理_的核心机制和.md) |
| 003-002-016 | 如何讲清 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的定位、适用场景和边界？ | 进阶 | AWS, WAF, Shield, GuardDuty, Inspector | [原题](./003-Aws/002-安全_身份与合规治理/016-如何讲清_责任共担_合规_WAF_Shield_GuardDuty_与_Inspector_的.md) |
| 003-002-017 | 如何解释 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的核心机制和生产限制？ | 进阶 | AWS, WAF, Shield, GuardDuty, Inspector | [原题](./003-Aws/002-安全_身份与合规治理/017-如何解释_责任共担_合规_WAF_Shield_GuardDuty_与_Inspector_的.md) |
| 003-002-018 | 如何在生产环境落地 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的配置和变更？ | 进阶 | AWS, WAF, Shield, GuardDuty, Inspector | [原题](./003-Aws/002-安全_身份与合规治理/018-如何在生产环境落地_责任共担_合规_WAF_Shield_GuardDuty_与.md) |
| 003-002-019 | 如何设计 责任共担、合规、WAF、Shield、GuardDuty 与 Inspector 的权限、安全和访问边界？ | 进阶 | AWS, WAF, Shield, GuardDuty, Inspector, 安全 | [原题](./003-Aws/002-安全_身份与合规治理/019-如何设计_责任共担_合规_WAF_Shield_GuardDuty_与_Inspector_的.md) |

### 计算 实例与基础存储

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-003-001 | 如何讲清 Auto Scaling、启动模板、扩缩策略与生命周期钩子 的定位、适用场景和边界？ | 进阶 | AWS, Auto, Scaling | [原题](./003-Aws/003-计算_实例与基础存储/001-如何讲清_Auto_Scaling_启动模板_扩缩策略与生命周期钩子.md) |
| 003-003-002 | 如何解释 Auto Scaling、启动模板、扩缩策略与生命周期钩子 的核心机制和生产限制？ | 进阶 | AWS, Auto, Scaling | [原题](./003-Aws/003-计算_实例与基础存储/002-如何解释_Auto_Scaling_启动模板_扩缩策略与生命周期钩子.md) |
| 003-003-007 | 如何设计 EBS、EFS、Storage Gateway、Snowball 与基础存储 的权限、安全和访问边界？ | 进阶 | AWS, EBS, EFS, Storage, Gateway, Snowball | [原题](./003-Aws/003-计算_实例与基础存储/007-如何设计_EBS_EFS_Storage_Gateway_Snowball_与基础存储_的权限.md) |
| 003-003-008 | 如何排查 EBS、EFS、Storage Gateway、Snowball 与基础存储 的典型故障？ | 进阶 | AWS, 排查, EBS, EFS, Storage, Gateway | [原题](./003-Aws/003-计算_实例与基础存储/008-如何排查_EBS_EFS_Storage_Gateway_Snowball_与基础存储_的典型.md) |
| 003-003-009 | 如何设计 EBS、EFS、Storage Gateway、Snowball 与基础存储 的高可用、备份和恢复方案？ | 高级 | AWS, EBS, EFS, Storage, Gateway, Snowball | [原题](./003-Aws/003-计算_实例与基础存储/009-如何设计_EBS_EFS_Storage_Gateway_Snowball_与基础存储_的高可.md) |
| 003-003-010 | 如何评估 EBS、EFS、Storage Gateway、Snowball 与基础存储 的容量、性能和成本？ | 进阶 | AWS, EBS, EFS, Storage, Gateway, Snowball | [原题](./003-Aws/003-计算_实例与基础存储/010-如何评估_EBS_EFS_Storage_Gateway_Snowball_与基础存储_的容量.md) |
| 003-003-012 | 如何解释 EBS、EFS、实例存储、快照与存储性能 的核心机制和生产限制？ | 进阶 | AWS, EBS, EFS, 存储, 性能 | [原题](./003-Aws/003-计算_实例与基础存储/012-如何解释_EBS_EFS_实例存储_快照与存储性能_的核心机制.md) |
| 003-003-013 | 如何在生产环境落地 EBS、EFS、实例存储、快照与存储性能 的配置和变更？ | 进阶 | AWS, EBS, EFS, 存储, 性能 | [原题](./003-Aws/003-计算_实例与基础存储/013-如何在生产环境落地_EBS_EFS_实例存储_快照与存储性能_.md) |
| 003-003-014 | 如何讲清 EC2 定价、Spot、预留实例、专用主机与容量预留 的定位、适用场景和边界？ | 进阶 | AWS, EC2, Spot, 容量 | [原题](./003-Aws/003-计算_实例与基础存储/014-如何讲清_EC2_定价_Spot_预留实例_专用主机与容量预留_.md) |
| 003-003-016 | 如何在生产环境落地 EC2 定价、Spot、预留实例、专用主机与容量预留 的配置和变更？ | 进阶 | AWS, EC2, Spot, 容量 | [原题](./003-Aws/003-计算_实例与基础存储/016-如何在生产环境落地_EC2_定价_Spot_预留实例_专用主机与.md) |
| 003-003-017 | 如何设计 EC2 定价、Spot、预留实例、专用主机与容量预留 的权限、安全和访问边界？ | 进阶 | AWS, EC2, Spot, 容量, 安全 | [原题](./003-Aws/003-计算_实例与基础存储/017-如何设计_EC2_定价_Spot_预留实例_专用主机与容量预留_.md) |
| 003-003-026 | EC2、AMI、实例类型、启动配置与生命周期（第 9 组）在 EC2 实例生命周期场景下怎么串成生产级答案？ | 进阶 | AWS, EC2, AMI | [原题](./003-Aws/003-计算_实例与基础存储/026-EC2_AMI_实例类型_启动配置与生命周期_第_9_组_在_EC2_实.md) |

### 网络 边缘接入与负载均衡

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-004-001 | CloudFront、Global Accelerator 与边缘加速 在生产运维中应该怎么设计、配置和排障？ | 进阶 | AWS, CloudFront, Global, Accelerator | [原题](./003-Aws/004-网络_边缘接入与负载均衡/001-CloudFront_Global_Accelerator_与边缘加速_在生产运维中应该.md) |
| 003-004-005 | ELB、ALB、NLB、目标组与流量分发（第 4 组）在负载均衡场景下怎么串成生产级答案？ | 进阶 | AWS, ELB, ALB, NLB | [原题](./003-Aws/004-网络_边缘接入与负载均衡/005-ELB_ALB_NLB_目标组与流量分发_第_4_组_在负载均衡场景下.md) |
| 003-004-012 | 如何解释 Route 53、DNS 记录、路由策略与健康检查 的核心机制和生产限制？ | 进阶 | AWS, Route, DNS | [原题](./003-Aws/004-网络_边缘接入与负载均衡/012-如何解释_Route_53_DNS_记录_路由策略与健康检查_的核心.md) |
| 003-004-013 | 如何在生产环境落地 Route 53、DNS 记录、路由策略与健康检查 的配置和变更？ | 进阶 | AWS, Route, DNS | [原题](./003-Aws/004-网络_边缘接入与负载均衡/013-如何在生产环境落地_Route_53_DNS_记录_路由策略与健康检.md) |
| 003-004-017 | 如何设计 VPC、子网、路由表、IGW、NAT 与默认 VPC 的权限、安全和访问边界？ | 进阶 | AWS, VPC, IGW, NAT, 安全 | [原题](./003-Aws/004-网络_边缘接入与负载均衡/017-如何设计_VPC_子网_路由表_IGW_NAT_与默认_VPC_的权限_安全.md) |
| 003-004-018 | 如何排查 VPC、子网、路由表、IGW、NAT 与默认 VPC 的典型故障？ | 进阶 | AWS, 排查, VPC, IGW, NAT, 故障 | [原题](./003-Aws/004-网络_边缘接入与负载均衡/018-如何排查_VPC_子网_路由表_IGW_NAT_与默认_VPC_的典型故障.md) |
| 003-004-019 | 如何设计 VPC、子网、路由表、IGW、NAT 与默认 VPC 的高可用、备份和恢复方案？ | 高级 | AWS, VPC, IGW, NAT, 高可用, 备份 | [原题](./003-Aws/004-网络_边缘接入与负载均衡/019-如何设计_VPC_子网_路由表_IGW_NAT_与默认_VPC_的高可用_备.md) |
| 003-004-020 | 如何讲清 公网 IP、Elastic IP、ENI 与实例网络属性 的定位、适用场景和边界？ | 进阶 | AWS, IP, Elastic, ENI, 网络 | [原题](./003-Aws/004-网络_边缘接入与负载均衡/020-如何讲清_公网_IP_Elastic_IP_ENI_与实例网络属性_的定位_.md) |
| 003-004-021 | 如何解释 公网 IP、Elastic IP、ENI 与实例网络属性 的核心机制和生产限制？ | 进阶 | AWS, IP, Elastic, ENI, 网络 | [原题](./003-Aws/004-网络_边缘接入与负载均衡/021-如何解释_公网_IP_Elastic_IP_ENI_与实例网络属性_的核心机.md) |
| 003-004-023 | 如何解释 安全组、NACL 与网络访问边界 的核心机制和生产限制？ | 进阶 | AWS, 安全, NACL, 网络 | [原题](./003-Aws/004-网络_边缘接入与负载均衡/023-如何解释_安全组_NACL_与网络访问边界_的核心机制和生.md) |
| 003-004-025 | 混合网络、Direct Connect、VPN、Peering 与 PrivateLink 在生产运维中应该怎么设计、配置和排障？ | 进阶 | AWS, 网络, Direct, Connect, VPN, Peering | [原题](./003-Aws/004-网络_边缘接入与负载均衡/025-混合网络_Direct_Connect_VPN_Peering_与_PrivateLink_在生产运维.md) |

### 对象存储 备份与数据生命周期

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-005-004 | 如何设计 S3 存储桶、对象、多部分上传与静态站点 的权限、安全和访问边界？ | 进阶 | AWS, S3, 存储, 安全 | [原题](./003-Aws/005-对象存储_备份与数据生命周期/004-如何设计_S3_存储桶_对象_多部分上传与静态站点_的权.md) |
| 003-005-006 | 如何解释 S3 存储类、生命周期、版本控制与传输加速 的核心机制和生产限制？ | 进阶 | AWS, S3, 存储 | [原题](./003-Aws/005-对象存储_备份与数据生命周期/006-如何解释_S3_存储类_生命周期_版本控制与传输加速_的.md) |
| 003-005-009 | 如何讲清 灾难恢复、RTO/RPO 与跨区域可用性 的定位、适用场景和边界？ | 进阶 | AWS, 恢复, RTO, RPO | [原题](./003-Aws/005-对象存储_备份与数据生命周期/009-如何讲清_灾难恢复_RTO_RPO_与跨区域可用性_的定位_适用.md) |
| 003-005-010 | 如何解释 灾难恢复、RTO/RPO 与跨区域可用性 的核心机制和生产限制？ | 进阶 | AWS, 恢复, RTO, RPO | [原题](./003-Aws/005-对象存储_备份与数据生命周期/010-如何解释_灾难恢复_RTO_RPO_与跨区域可用性_的核心机制.md) |

### 数据库 缓存与数据分析

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-006-001 | 如何讲清 Aurora、Serverless、多主与高可用数据库 的定位、适用场景和边界？ | 高级 | AWS, Aurora, Serverless, 高可用 | [原题](./003-Aws/006-数据库_缓存与数据分析/001-如何讲清_Aurora_Serverless_多主与高可用数据库_的定位_适.md) |
| 003-006-004 | DynamoDB 表、PITR、全局表与 DAX 在生产运维中应该怎么设计、配置和排障？ | 进阶 | AWS, DynamoDB, PITR, DAX | [原题](./003-Aws/006-数据库_缓存与数据分析/004-DynamoDB_表_PITR_全局表与_DAX_在生产运维中应该怎么设计.md) |
| 003-006-005 | 如何讲清 ElastiCache、Redis/Memcached 与缓存架构 的定位、适用场景和边界？ | 进阶 | AWS, ElastiCache, Redis, Memcached, 缓存, 架构 | [原题](./003-Aws/006-数据库_缓存与数据分析/005-如何讲清_ElastiCache_Redis_Memcached_与缓存架构_的定位_适.md) |
| 003-006-010 | 如何设计 RDS、多 AZ、只读副本、备份与加密 的权限、安全和访问边界？ | 进阶 | AWS, RDS, AZ, 备份, 安全 | [原题](./003-Aws/006-数据库_缓存与数据分析/010-如何设计_RDS_多_AZ_只读副本_备份与加密_的权限_安全和.md) |
| 003-006-011 | 如何排查 RDS、多 AZ、只读副本、备份与加密 的典型故障？ | 进阶 | AWS, 排查, RDS, AZ, 备份, 故障 | [原题](./003-Aws/006-数据库_缓存与数据分析/011-如何排查_RDS_多_AZ_只读副本_备份与加密_的典型故障_.md) |
| 003-006-014 | 如何解释 Redshift、Athena、Glue、EMR、Kinesis 与数据分析 的核心机制和生产限制？ | 进阶 | AWS, Redshift, Athena, Glue, EMR, Kinesis | [原题](./003-Aws/006-数据库_缓存与数据分析/014-如何解释_Redshift_Athena_Glue_EMR_Kinesis_与数据分析_的核心.md) |

### Serverless 消息集成与事件架构

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-007-002 | 如何解释 Lambda、API Gateway 与无服务器运行模型 的核心机制和生产限制？ | 进阶 | AWS, Lambda, API, Gateway | [原题](./003-Aws/007-Serverless_消息集成与事件架构/002-如何解释_Lambda_API_Gateway_与无服务器运行模型_的核心机.md) |
| 003-007-004 | 如何解释 SQS、SNS、SWF、队列语义与事件解耦 的核心机制和生产限制？ | 进阶 | AWS, SQS, SNS, SWF | [原题](./003-Aws/007-Serverless_消息集成与事件架构/004-如何解释_SQS_SNS_SWF_队列语义与事件解耦_的核心机制和.md) |
| 003-007-006 | 如何设计 SQS、SNS、SWF、队列语义与事件解耦 的权限、安全和访问边界？ | 进阶 | AWS, SQS, SNS, SWF, 安全 | [原题](./003-Aws/007-Serverless_消息集成与事件架构/006-如何设计_SQS_SNS_SWF_队列语义与事件解耦_的权限_安全和.md) |

### 容器 微服务与编排平台

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-008-002 | 如何解释 ECS、ECR、Fargate、共享存储与容器事件 的核心机制和生产限制？ | 进阶 | AWS, ECS, ECR, Fargate, 存储 | [原题](./003-Aws/008-容器_微服务与编排平台/002-如何解释_ECS_ECR_Fargate_共享存储与容器事件_的核心机制.md) |

### 可观测性 运维与成本治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-009-002 | 如何解释 CloudWatch、CloudTrail、Config、SSM 与审计监控 的核心机制和生产限制？ | 进阶 | AWS, CloudWatch, CloudTrail, Config, SSM, 监控 | [原题](./003-Aws/009-可观测性_运维与成本治理/002-如何解释_CloudWatch_CloudTrail_Config_SSM_与审计监控_的核心.md) |
| 003-009-003 | 如何讲清 Organizations、SCP、资源组与架构最佳实践 的定位、适用场景和边界？ | 进阶 | AWS, Organizations, SCP, 架构 | [原题](./003-Aws/009-可观测性_运维与成本治理/003-如何讲清_Organizations_SCP_资源组与架构最佳实践_的定位.md) |
| 003-009-006 | X-Ray、应用性能诊断与链路追踪 在生产运维中应该怎么设计、配置和排障？ | 进阶 | AWS, X-Ray, 性能 | [原题](./003-Aws/009-可观测性_运维与成本治理/006-X-Ray_应用性能诊断与链路追踪_在生产运维中应该怎么.md) |

### IaC 自动化部署与交付治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-010-002 | 如何解释 CloudFormation 模板、Stack、Change Set、StackSet 与宏 的核心机制和生产限制？ | 进阶 | AWS, CloudFormation, Stack, Change, Set, StackSet | [原题](./003-Aws/010-IaC_自动化部署与交付治理/002-如何解释_CloudFormation_模板_Stack_Change_Set_StackSet_与宏_的.md) |
| 003-010-004 | 如何设计 CloudFormation 模板、Stack、Change Set、StackSet 与宏 的权限、安全和访问边界？ | 进阶 | AWS, CloudFormation, Stack, Change, Set, StackSet | [原题](./003-Aws/010-IaC_自动化部署与交付治理/004-如何设计_CloudFormation_模板_Stack_Change_Set_StackSet_与宏_的.md) |
| 003-010-006 | 如何解释 CodeDeploy、Elastic Beanstalk、CDK、Quick Starts 与交付平台 的核心机制和生产限制？ | 进阶 | AWS, CodeDeploy, Elastic, Beanstalk, CDK, Quick | [原题](./003-Aws/010-IaC_自动化部署与交付治理/006-如何解释_CodeDeploy_Elastic_Beanstalk_CDK_Quick_Starts_与交付平.md) |

### 综合架构 服务选型与场景题

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 003-011-004 | 如何设计 AWS 综合概念、服务边界与未归类题 的权限、安全和访问边界？ | 进阶 | AWS, 安全 | [原题](./003-Aws/011-综合架构_服务选型与场景题/004-如何设计_AWS_综合概念_服务边界与未归类题_的权限_安.md) |
| 003-011-005 | 如何排查 AWS 综合概念、服务边界与未归类题 的典型故障？ | 进阶 | AWS, 排查, 故障 | [原题](./003-Aws/011-综合架构_服务选型与场景题/005-如何排查_AWS_综合概念_服务边界与未归类题_的典型故.md) |
| 003-011-009 | 如何解释 服务选型题与跨服务能力匹配 的核心机制和生产限制？ | 进阶 | AWS | [原题](./003-Aws/011-综合架构_服务选型与场景题/009-如何解释_服务选型题与跨服务能力匹配_的核心机制和.md) |
| 003-011-011 | 如何讲清 高可用、零停机、流量激增与架构排障场景 的定位、适用场景和边界？ | 高级 | AWS, 高可用, 架构 | [原题](./003-Aws/011-综合架构_服务选型与场景题/011-如何讲清_高可用_零停机_流量激增与架构排障场景_的.md) |
| 003-011-012 | 如何解释 高可用、零停机、流量激增与架构排障场景 的核心机制和生产限制？ | 高级 | AWS, 高可用, 架构 | [原题](./003-Aws/011-综合架构_服务选型与场景题/012-如何解释_高可用_零停机_流量激增与架构排障场景_的.md) |

## 004 CI/CD

### CI CD 基础与流水线

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-001-003 | 一次代码提交到生产发布，标准 CI/CD 流水线应如何设计？ | 进阶 | CI/CD, 发布, CI, CD | [原题](./004-Ci_Cd/001-CI_CD_基础与流水线/003-一次代码提交到生产发布_标准_CI_CD_流水线应如何设计.md) |
| 004-001-005 | 一个应用依赖多个服务时，CD 流水线应该怎样设计？ | 基础 | CI/CD, CD | [原题](./004-Ci_Cd/001-CI_CD_基础与流水线/005-一个应用依赖多个服务时_CD_流水线应该怎样设计_.md) |
| 004-001-006 | 流水线为什么要代码化管理，Webhook 触发链路如何设计？ | 进阶 | CI/CD, Webhook | [原题](./004-Ci_Cd/001-CI_CD_基础与流水线/006-流水线为什么要代码化管理_Webhook_触发链路如何设计_.md) |
| 004-001-007 | CI/CD Runner、Agent 和队列容量应该如何规划和优化？ | 进阶 | CI/CD, CI, CD, Runner, Agent, 容量 | [原题](./004-Ci_Cd/001-CI_CD_基础与流水线/007-CI_CD_Runner_Agent_和队列容量应该如何规划和优化_.md) |

### DevOps 价值 组织与协作实践

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-002-001 | 你如何理解 DevOps，它解决了开发和运维之间的什么问题？ | 进阶 | CI/CD, DevOps | [原题](./004-Ci_Cd/002-DevOps_价值_组织与协作实践/001-你如何理解_DevOps_它解决了开发和运维之间的什么问题.md) |
| 004-002-005 | DevOps 工具和 CI/CD 平台应该如何选型或迁移？ | 进阶 | CI/CD, DevOps, CI, CD | [原题](./004-Ci_Cd/002-DevOps_价值_组织与协作实践/005-DevOps_工具和_CI_CD_平台应该如何选型或迁移_.md) |
| 004-002-008 | 开源协作模型对 DevOps 团队有什么启发，如何说明贡献经验？ | 进阶 | CI/CD, DevOps | [原题](./004-Ci_Cd/002-DevOps_价值_组织与协作实践/008-开源协作模型对_DevOps_团队有什么启发_如何说明贡献经.md) |
| 004-002-009 | 常见 DevOps 反模式有哪些，如何系统提升研发效能？ | 进阶 | CI/CD, DevOps | [原题](./004-Ci_Cd/002-DevOps_价值_组织与协作实践/009-常见_DevOps_反模式有哪些_如何系统提升研发效能_.md) |

### Git 分支协作与代码资产治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-003-001 | 为什么 CI/CD 必须依赖版本控制，Git 提交应如何治理？ | 进阶 | CI/CD, CI, CD, Git | [原题](./004-Ci_Cd/003-Git_分支协作与代码资产治理/001-为什么_CI_CD_必须依赖版本控制_Git_提交应如何治理_.md) |
| 004-003-005 | QA 团队在 DevOps 中如何参与质量门禁和发布验收？ | 进阶 | CI/CD, QA, DevOps, 发布 | [原题](./004-Ci_Cd/003-Git_分支协作与代码资产治理/005-QA_团队在_DevOps_中如何参与质量门禁和发布验收_.md) |
| 004-003-006 | GitLab 仓库代码如何备份、恢复和保护？ | 进阶 | CI/CD, GitLab, 备份, 恢复 | [原题](./004-Ci_Cd/003-Git_分支协作与代码资产治理/006-GitLab_仓库代码如何备份_恢复和保护_.md) |

### CI CD 工具平台与流水线语法

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-004-001 | Jenkins 适合什么 CI/CD 场景，它的优势和限制是什么？ | 进阶 | CI/CD, Jenkins, CI, CD | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/001-Jenkins_适合什么_CI_CD_场景_它的优势和限制是什么_.md) |
| 004-004-002 | Jenkins 的核心对象、作业类型和插件生态如何理解？ | 进阶 | CI/CD, Jenkins | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/002-Jenkins_的核心对象_作业类型和插件生态如何理解_.md) |
| 004-004-003 | 如何设计 Jenkinsfile 流水线，并支持阶段控制和失败恢复？ | 进阶 | CI/CD, Jenkinsfile, 恢复 | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/003-如何设计_Jenkinsfile_流水线_并支持阶段控制和失败恢复.md) |
| 004-004-008 | GitHub Actions Runner 和 job 依赖关系如何设计？ | 进阶 | CI/CD, GitHub, Actions, Runner, job | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/008-GitHub_Actions_Runner_和_job_依赖关系如何设计_.md) |
| 004-004-010 | GitLab Runner 在生产中可以从哪些方面优化？ | 进阶 | CI/CD, GitLab, Runner | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/010-GitLab_Runner_在生产中可以从哪些方面优化_.md) |
| 004-004-013 | Travis CI 如何做多语言和多版本构建矩阵测试？ | 进阶 | CI/CD, Travis, CI | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/013-Travis_CI_如何做多语言和多版本构建矩阵测试_.md) |
| 004-004-014 | Azure DevOps 如何覆盖从需求到制品的 CI/CD 管理？ | 进阶 | CI/CD, Azure, DevOps, CI, CD | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/014-Azure_DevOps_如何覆盖从需求到制品的_CI_CD_管理_.md) |
| 004-004-016 | Tekton 的 Task、Pipeline、TaskRun、PipelineRun、Workspace 和 Result 如何组成执行链？ | 中级 | CI/CD, Tekton, Task, Pipeline, TaskRun, PipelineRun | [原题](./004-Ci_Cd/004-CI_CD_工具平台与流水线语法/016-Tekton_的_Task_Pipeline_TaskRun_PipelineRun_Workspace_和_Result_如何.md) |

### 构建 制品 分发与基础工程能力

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-005-002 | 软件分发有哪些方式，不同分发渠道如何选择？ | 进阶 | CI/CD | [原题](./004-Ci_Cd/005-构建_制品_分发与基础工程能力/002-软件分发有哪些方式_不同分发渠道如何选择_.md) |
| 004-005-003 | 构建缓存为什么能加速 CI，缓存失效和污染如何控制？ | 进阶 | CI/CD, 缓存, CI | [原题](./004-Ci_Cd/005-构建_制品_分发与基础工程能力/003-构建缓存为什么能加速_CI_缓存失效和污染如何控制_.md) |
| 004-005-004 | 无状态和有状态服务会如何影响 CI/CD 和部署架构？ | 进阶 | CI/CD, CI, CD, 架构 | [原题](./004-Ci_Cd/005-构建_制品_分发与基础工程能力/004-无状态和有状态服务会如何影响_CI_CD_和部署架构_.md) |
| 004-005-005 | 部署 Web 服务器时应如何说明安装、配置、启动和验证流程？ | 进阶 | CI/CD, Web | [原题](./004-Ci_Cd/005-构建_制品_分发与基础工程能力/005-部署_Web_服务器时应如何说明安装_配置_启动和验证流.md) |
| 004-005-006 | 如何在 Ubuntu、RHEL 等不同系统上做幂等包安装自动化？ | 进阶 | CI/CD, Ubuntu, RHEL, 自动化 | [原题](./004-Ci_Cd/005-构建_制品_分发与基础工程能力/006-如何在_Ubuntu_RHEL_等不同系统上做幂等包安装自动化_.md) |

### 部署策略 环境配置与发布治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-006-002 | 如何描述一个生产网站从构建到灰度再到回滚的真实发版流程？ | 进阶 | CI/CD, 回滚 | [原题](./004-Ci_Cd/006-部署策略_环境配置与发布治理/002-如何描述一个生产网站从构建到灰度再到回滚的真实发.md) |
| 004-006-003 | 多集群发布如何做到逐个集群晋级、暂停和回退？ | 进阶 | CI/CD, 发布 | [原题](./004-Ci_Cd/006-部署策略_环境配置与发布治理/003-多集群发布如何做到逐个集群晋级_暂停和回退_.md) |
| 004-006-006 | 声明式和过程式自动化有什么区别，CI/CD 中如何选用？ | 进阶 | CI/CD, 自动化, CI, CD | [原题](./004-Ci_Cd/006-部署策略_环境配置与发布治理/006-声明式和过程式自动化有什么区别_CI_CD_中如何选用_.md) |
| 004-006-007 | 应用配置和基础设施代码放同仓还是独立仓，如何设计权限边界？ | 进阶 | CI/CD | [原题](./004-Ci_Cd/006-部署策略_环境配置与发布治理/007-应用配置和基础设施代码放同仓还是独立仓_如何设计.md) |

### Argo CD 与 GitOps 交付

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-007-001 | 什么是 GitOps，为什么 Git 仓库能成为交付的事实来源？ | 进阶 | CI/CD, GitOps, Git | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/001-什么是_GitOps_为什么_Git_仓库能成为交付的事实来源_.md) |
| 004-007-003 | 使用 ArgoCD 的 GitOps 工作流如何支撑日常发布和灾难恢复？ | 进阶 | CI/CD, ArgoCD, GitOps, 发布, 恢复 | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/003-使用_ArgoCD_的_GitOps_工作流如何支撑日常发布和灾难恢.md) |
| 004-007-004 | ArgoCD 如何处理漂移、同步、自愈和自动修剪？ | 进阶 | CI/CD, ArgoCD | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/004-ArgoCD_如何处理漂移_同步_自愈和自动修剪_.md) |
| 004-007-009 | ArgoCD 应用状态异常或命名空间未创建时如何排障？ | 进阶 | CI/CD, ArgoCD | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/009-ArgoCD_应用状态异常或命名空间未创建时如何排障_.md) |
| 004-007-011 | ArgoCD 如何管理多集群，并隔离 dev、staging、prod？ | 进阶 | CI/CD, ArgoCD, dev, staging, prod | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/011-ArgoCD_如何管理多集群_并隔离_dev_staging_prod_.md) |
| 004-007-013 | ArgoCD 如何判断应用健康状态，并为 CRD 配置自定义健康检查？ | 进阶 | CI/CD, ArgoCD, CRD | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/013-ArgoCD_如何判断应用健康状态_并为_CRD_配置自定义健康.md) |
| 004-007-014 | Argo CD Image Updater 如何选择镜像版本，并在 Application 更新与 Git 回写之间取舍？ | 中级 | CI/CD, Argo, CD, Image, Updater, Application | [原题](./004-Ci_Cd/007-Argo_CD_与_GitOps_交付/014-Argo_CD_Image_Updater_如何选择镜像版本_并在_Application_更新.md) |

### 08 Rollback Observability Sre Improvement

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 004-008-002 | Argo Rollouts 回滚新版本时发生什么，如何操作？ | 进阶 | CI/CD, Argo, Rollouts, 回滚 | [原题](./004-Ci_Cd/008-08_Rollback_Observability_Sre_Improvement/002-Argo_Rollouts_回滚新版本时发生什么_如何操作_.md) |
| 004-008-008 | 错误预算如何约束发布节奏，SRE KPI 应如何使用？ | 进阶 | CI/CD, 发布, SRE, KPI | [原题](./004-Ci_Cd/008-08_Rollback_Observability_Sre_Improvement/008-错误预算如何约束发布节奏_SRE_KPI_应如何使用_.md) |
| 004-008-009 | MTTF、MTTR 能衡量什么，如何提升恢复能力？ | 进阶 | CI/CD, MTTF, MTTR, 恢复 | [原题](./004-Ci_Cd/008-08_Rollback_Observability_Sre_Improvement/009-MTTF_MTTR_能衡量什么_如何提升恢复能力_.md) |
| 004-008-010 | CI/CD 和 SRE 中应该如何设计监控、追踪和反馈闭环？ | 进阶 | CI/CD, CI, CD, SRE, 监控 | [原题](./004-Ci_Cd/008-08_Rollback_Observability_Sre_Improvement/010-CI_CD_和_SRE_中应该如何设计监控_追踪和反馈闭环_.md) |
| 004-008-012 | 事故复盘和无责文化如何帮助团队持续改进？ | 进阶 | CI/CD | [原题](./004-Ci_Cd/008-08_Rollback_Observability_Sre_Improvement/012-事故复盘和无责文化如何帮助团队持续改进_.md) |
| 004-008-013 | 混沌工程如何做故障注入，并保证实验安全？ | 进阶 | CI/CD, 故障, 安全 | [原题](./004-Ci_Cd/008-08_Rollback_Observability_Sre_Improvement/013-混沌工程如何做故障注入_并保证实验安全_.md) |

## 005 Middleware

### 消息中间件定位与产品选型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-001-001 | 什么时候应该引入消息中间件，生产上要同步补哪些治理能力？ | 进阶 | Middleware | [原题](./005-Middleware/001-消息中间件定位与产品选型/001-什么时候应该引入消息中间件_生产上要同步补哪些治.md) |
| 005-001-002 | Kafka、RabbitMQ、RocketMQ 在运维选型上怎么取舍？ | 基础 | Middleware, Kafka, RabbitMQ, RocketMQ | [原题](./005-Middleware/001-消息中间件定位与产品选型/002-Kafka_RabbitMQ_RocketMQ_在运维选型上怎么取舍_.md) |

### Kafka 架构模型与核心对象

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-002-001 | Kafka 核心组件和常用术语如何串成一条完整数据链路？ | 进阶 | Middleware, Kafka | [原题](./005-Middleware/002-Kafka_架构模型与核心对象/001-Kafka_核心组件和常用术语如何串成一条完整数据链路_.md) |
| 005-002-002 | Broker 在 Kafka 集群中承担哪些职责，故障时会影响什么？ | 基础 | Middleware, Broker, Kafka, 故障 | [原题](./005-Middleware/002-Kafka_架构模型与核心对象/002-Broker_在_Kafka_集群中承担哪些职责_故障时会影响什么_.md) |
| 005-002-003 | Topic、Partition、Replica 三者关系如何影响吞吐、顺序和容灾？ | 进阶 | Middleware, Topic, Partition, Replica | [原题](./005-Middleware/002-Kafka_架构模型与核心对象/003-Topic_Partition_Replica_三者关系如何影响吞吐_顺序和容灾.md) |

### Kafka 写入 存储与性能机制

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-003-001 | Kafka 从 Producer 到 Broker 的写入链路如何描述？ | 进阶 | Middleware, Kafka, Producer, Broker | [原题](./005-Middleware/003-Kafka_写入_存储与性能机制/001-Kafka_从_Producer_到_Broker_的写入链路如何描述_.md) |
| 005-003-003 | Kafka 的消息在磁盘上如何组织，保留策略如何影响运维？ | 进阶 | Middleware, Kafka | [原题](./005-Middleware/003-Kafka_写入_存储与性能机制/003-Kafka_的消息在磁盘上如何组织_保留策略如何影响运维.md) |
| 005-003-004 | Kafka 为什么吞吐高，调优时不能只盯零拷贝？ | 进阶 | Middleware, Kafka | [原题](./005-Middleware/003-Kafka_写入_存储与性能机制/004-Kafka_为什么吞吐高_调优时不能只盯零拷贝_.md) |

### Kafka 副本复制 高可用与消息语义

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-004-001 | Kafka 如何降低消息丢失风险，同时为什么还要处理重复消费？ | 进阶 | Middleware, Kafka | [原题](./005-Middleware/004-Kafka_副本复制_高可用与消息语义/001-Kafka_如何降低消息丢失风险_同时为什么还要处理重复.md) |
| 005-004-002 | ISR、AR、OSR 分别是什么，ISR 伸缩对生产写入有什么影响？ | 进阶 | Middleware, ISR, AR, OSR | [原题](./005-Middleware/004-Kafka_副本复制_高可用与消息语义/002-ISR_AR_OSR_分别是什么_ISR_伸缩对生产写入有什么影响_.md) |

### Kafka 消费 Rebalance 与堆积排查

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-005-003 | Kafka 消息堆积时如何定位瓶颈并安全恢复？ | 进阶 | Middleware, Kafka, 安全, 恢复 | [原题](./005-Middleware/005-Kafka_消费_Rebalance_与堆积排查/003-Kafka_消息堆积时如何定位瓶颈并安全恢复_.md) |
| 005-005-004 | Kafka 重平衡风暴如何用协作式重平衡和静态成员治理？ | 中级 | Middleware, Kafka | [原题](./005-Middleware/005-Kafka_消费_Rebalance_与堆积排查/004-Kafka_重平衡风暴如何用协作式重平衡和静态成员治理_.md) |

### RabbitMQ 运维与高可用

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-006-003 | RabbitMQ 消息堆积时如何区分 ready 和 unacked 并恢复？ | 进阶 | Middleware, RabbitMQ, ready, unacked, 恢复 | [原题](./005-Middleware/006-RabbitMQ_运维与高可用/003-RabbitMQ_消息堆积时如何区分_ready_和_unacked_并恢复_.md) |
| 005-006-004 | RabbitMQ Khepri 解决什么问题，启用前如何评估迁移与回退？ | 高级 | Middleware, RabbitMQ, Khepri | [原题](./005-Middleware/006-RabbitMQ_运维与高可用/004-RabbitMQ_Khepri_解决什么问题_启用前如何评估迁移与回退.md) |

### RocketMQ 集群高可用

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 005-007-002 | 多主多从加 DLedger 的写入复制和故障切换流程是什么？ | 基础 | Middleware, DLedger, 故障 | [原题](./005-Middleware/007-RocketMQ_集群高可用/002-多主多从加_DLedger_的写入复制和故障切换流程是什么_.md) |

## 006 Cloud Native

### Terraform 基础 IaC 价值与执行工作流

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-001-001 | Terraform 在云原生 IaC 中解决什么问题，核心机制是什么？ | 进阶 | Cloud Native, Terraform, IaC | [原题](./006-Cloud_Navite/001-Terraform_基础_IaC_价值与执行工作流/001-Terraform_在云原生_IaC_中解决什么问题_核心机制是什么.md) |
| 006-001-002 | 为什么生产环境要用 IaC，哪些操作仍可以保留手工边界？ | 进阶 | Cloud Native, IaC | [原题](./006-Cloud_Navite/001-Terraform_基础_IaC_价值与执行工作流/002-为什么生产环境要用_IaC_哪些操作仍可以保留手工边界.md) |
| 006-001-004 | Terraform 和 CloudFormation 在多云与 AWS 原生场景下如何选型？ | 进阶 | Cloud Native, Terraform, CloudFormation, AWS | [原题](./006-Cloud_Navite/001-Terraform_基础_IaC_价值与执行工作流/004-Terraform_和_CloudFormation_在多云与_AWS_原生场景下如何选.md) |
| 006-001-005 | 从 main.tf 到生产变更，Terraform init、plan、apply 应如何落地？ | 进阶 | Cloud Native, main.tf, Terraform, init, plan, apply | [原题](./006-Cloud_Navite/001-Terraform_基础_IaC_价值与执行工作流/005-从_main_tf_到生产变更_Terraform_init_plan_apply_应如何落地_.md) |

### Terraform Provider 依赖关系与 HCL 输入输出建模

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-002-001 | Terraform 如何通过资源引用推导依赖和创建顺序？ | 进阶 | Cloud Native, Terraform | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/001-Terraform_如何通过资源引用推导依赖和创建顺序_.md) |
| 006-002-004 | terraform init 安装 Provider 时发生了什么，如何治理版本和来源？ | 进阶 | Cloud Native, terraform, init, Provider | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/004-terraform_init_安装_Provider_时发生了什么_如何治理版本和.md) |
| 006-002-005 | Terraform variable 如何提升配置复用，类型和默认值应该怎么设计？ | 进阶 | Cloud Native, Terraform, variable | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/005-Terraform_variable_如何提升配置复用_类型和默认值应该怎.md) |
| 006-002-006 | 生产流水线中如何给 Terraform 变量赋值并避免交互式提示？ | 进阶 | Cloud Native, Terraform | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/006-生产流水线中如何给_Terraform_变量赋值并避免交互式提.md) |
| 006-002-011 | 不重新 apply 时如何查询 Terraform 输出，适合哪些自动化场景？ | 进阶 | Cloud Native, apply, Terraform, 自动化 | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/011-不重新_apply_时如何查询_Terraform_输出_适合哪些自动化.md) |
| 006-002-012 | locals 和 input variables 有什么区别，生产配置中怎么使用？ | 进阶 | Cloud Native, locals, input, variables | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/012-locals_和_input_variables_有什么区别_生产配置中怎么使用.md) |
| 006-002-014 | 什么时候需要组合多个 data source，它会带来哪些耦合风险？ | 基础 | Cloud Native, data, source | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/014-什么时候需要组合多个_data_source_它会带来哪些耦合风.md) |
| 006-002-017 | for_each 和 dynamic block 如何表达差异化多实例配置？ | 进阶 | Cloud Native, for_each, dynamic, block | [原题](./006-Cloud_Navite/002-Terraform_Provider_依赖关系与_HCL_输入输出建模/017-for_each_和_dynamic_block_如何表达差异化多实例配置_.md) |

### Terraform 状态 后端 工作空间与协作治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-003-003 | 为什么 tfstate 不能随意本地存放或提交到 Git？ | 进阶 | Cloud Native, tfstate, Git | [原题](./006-Cloud_Navite/003-Terraform_状态_后端_工作空间与协作治理/003-为什么_tfstate_不能随意本地存放或提交到_Git_.md) |
| 006-003-005 | Terraform 如何管理 dev、stage、prod 的状态和配置隔离？ | 进阶 | Cloud Native, Terraform, dev, stage, prod | [原题](./006-Cloud_Navite/003-Terraform_状态_后端_工作空间与协作治理/005-Terraform_如何管理_dev_stage_prod_的状态和配置隔离_.md) |
| 006-003-006 | Terraform workspace 如何隔离状态，适合哪些环境场景？ | 进阶 | Cloud Native, Terraform, workspace | [原题](./006-Cloud_Navite/003-Terraform_状态_后端_工作空间与协作治理/006-Terraform_workspace_如何隔离状态_适合哪些环境场景_.md) |
| 006-003-007 | 为什么 workspace 不一定适合强隔离生产环境？ | 进阶 | Cloud Native, workspace | [原题](./006-Cloud_Navite/003-Terraform_状态_后端_工作空间与协作治理/007-为什么_workspace_不一定适合强隔离生产环境_.md) |
| 006-003-009 | 使用远程 backend 后 apply 工作流有什么变化，如何安全迁移回本地？ | 进阶 | Cloud Native, backend, apply, 安全 | [原题](./006-Cloud_Navite/003-Terraform_状态_后端_工作空间与协作治理/009-使用远程_backend_后_apply_工作流有什么变化_如何安全迁.md) |
| 006-003-013 | Terraform 代码如何纳入版本控制、评审和回滚治理？ | 进阶 | Cloud Native, Terraform, 回滚 | [原题](./006-Cloud_Navite/003-Terraform_状态_后端_工作空间与协作治理/013-Terraform_代码如何纳入版本控制_评审和回滚治理_.md) |

### Terraform 模块 生命周期 Provisioner 与多云实践

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-004-001 | Terraform 更新资源时如何决定原地修改或替换，lifecycle 怎么控制风险？ | 进阶 | Cloud Native, Terraform, lifecycle | [原题](./006-Cloud_Navite/004-Terraform_模块_生命周期_Provisioner_与多云实践/001-Terraform_更新资源时如何决定原地修改或替换_lifecycle_怎.md) |
| 006-004-002 | Terraform provisioner 能做什么，为什么常被替代为 cloud-init？ | 进阶 | Cloud Native, Terraform, provisioner, cloud-init | [原题](./006-Cloud_Navite/004-Terraform_模块_生命周期_Provisioner_与多云实践/002-Terraform_provisioner_能做什么_为什么常被替代为_cloud-init.md) |
| 006-004-005 | Terraform module 如何设计复用边界并传递跨模块依赖？ | 进阶 | Cloud Native, Terraform, module | [原题](./006-Cloud_Navite/004-Terraform_模块_生命周期_Provisioner_与多云实践/005-Terraform_module_如何设计复用边界并传递跨模块依赖_.md) |

### 云原生架构 应用形态与韧性设计

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-005-003 | 云原生应用如何设计弹性扩展和高可用？ | 高级 | Cloud Native, 高可用 | [原题](./006-Cloud_Navite/005-云原生架构_应用形态与韧性设计/003-云原生应用如何设计弹性扩展和高可用_.md) |
| 006-005-004 | 微服务要如何设计，才能真正适配云原生运行环境？ | 进阶 | Cloud Native | [原题](./006-Cloud_Navite/005-云原生架构_应用形态与韧性设计/004-微服务要如何设计_才能真正适配云原生运行环境_.md) |
| 006-005-006 | Service Mesh 如何做流量拆分、熔断、故障注入和金丝雀？ | 进阶 | Cloud Native, Service, Mesh, 故障 | [原题](./006-Cloud_Navite/005-云原生架构_应用形态与韧性设计/006-Service_Mesh_如何做流量拆分_熔断_故障注入和金丝雀_.md) |
| 006-005-010 | Consul 中已注册、健康和可发现为什么不是同一状态？ | 中级 | Cloud Native, Consul | [原题](./006-Cloud_Navite/005-云原生架构_应用形态与韧性设计/010-Consul_中已注册_健康和可发现为什么不是同一状态_.md) |
| 006-005-012 | Consul Gossip 加密和 ACL 分别保护什么，如何安全启用与轮换？ | 高级 | Cloud Native, Consul, Gossip, ACL, 安全 | [原题](./006-Cloud_Navite/005-云原生架构_应用形态与韧性设计/012-Consul_Gossip_加密和_ACL_分别保护什么_如何安全启用与轮.md) |

### 云原生交付 可观测性与安全治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-006-003 | Metrics、Tracing、Logging 三大信号如何统一落地？ | 进阶 | Cloud Native, Metrics, Tracing, Logging | [原题](./006-Cloud_Navite/006-云原生交付_可观测性与安全治理/003-Metrics_Tracing_Logging_三大信号如何统一落地_.md) |
| 006-006-004 | OpenTelemetry 的架构是什么，如何设计接入和采样策略？ | 进阶 | Cloud Native, OpenTelemetry, 架构 | [原题](./006-Cloud_Navite/006-云原生交付_可观测性与安全治理/004-OpenTelemetry_的架构是什么_如何设计接入和采样策略_.md) |
| 006-006-009 | Azure Monitor 能提供哪些托管可观测能力，如何接入告警闭环？ | 进阶 | Cloud Native, Azure, Monitor, 告警 | [原题](./006-Cloud_Navite/006-云原生交付_可观测性与安全治理/009-Azure_Monitor_能提供哪些托管可观测能力_如何接入告警闭.md) |
| 006-006-010 | Kubernetes/GitOps 开发反馈循环为什么变慢，本地、代理和远程容器开发如何选型？ | 中级 | Cloud Native, Kubernetes, GitOps | [原题](./006-Cloud_Navite/006-云原生交付_可观测性与安全治理/010-Kubernetes_GitOps_开发反馈循环为什么变慢_本地_代理和远.md) |

### 云平台资源 数据与消息服务

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 006-007-003 | Azure App Services 适合托管哪些应用，生产运维关注点是什么？ | 进阶 | Cloud Native, Azure, App, Services | [原题](./006-Cloud_Navite/007-云平台资源_数据与消息服务/003-Azure_App_Services_适合托管哪些应用_生产运维关注点是什.md) |
| 006-007-004 | Azure Storage Account 和 Blob 静态网站托管如何设计与治理？ | 进阶 | Cloud Native, Azure, Storage, Account, Blob | [原题](./006-Cloud_Navite/007-云平台资源_数据与消息服务/004-Azure_Storage_Account_和_Blob_静态网站托管如何设计与治理.md) |
| 006-007-006 | Azure Cosmos DB 的全球复制、一致性和 RU 模型如何影响设计？ | 高级 | Cloud Native, Azure, Cosmos, DB, RU | [原题](./006-Cloud_Navite/007-云平台资源_数据与消息服务/006-Azure_Cosmos_DB_的全球复制_一致性和_RU_模型如何影响设计.md) |
| 006-007-007 | GCP BigQuery 和 Bigtable 如何按分析与低延迟场景选型？ | 进阶 | Cloud Native, GCP, BigQuery, Bigtable, 延迟 | [原题](./006-Cloud_Navite/007-云平台资源_数据与消息服务/007-GCP_BigQuery_和_Bigtable_如何按分析与低延迟场景选型_.md) |
| 006-007-010 | GCP Pub/Sub 如何实现发布订阅，消费端怎样保证幂等？ | 进阶 | Cloud Native, GCP, Pub, Sub, 发布 | [原题](./006-Cloud_Navite/007-云平台资源_数据与消息服务/010-GCP_Pub_Sub_如何实现发布订阅_消费端怎样保证幂等_.md) |

## 007 Docker

### 容器基础与运行时架构

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-001-001 | 如何向面试官讲清容器的本质、目标和收益？ | 进阶 | Docker | [原题](./007-Docker/001-容器基础与运行时架构/001-如何向面试官讲清容器的本质_目标和收益_.md) |
| 007-001-002 | Docker Engine、镜像、容器和仓库如何协同工作？ | 进阶 | Docker, Engine | [原题](./007-Docker/001-容器基础与运行时架构/002-Docker_Engine_镜像_容器和仓库如何协同工作_.md) |
| 007-001-004 | 容器和虚拟机在架构、隔离和资源开销上有什么差异？ | 基础 | Docker, 架构 | [原题](./007-Docker/001-容器基础与运行时架构/004-容器和虚拟机在架构_隔离和资源开销上有什么差异_.md) |
| 007-001-008 | namespace、cgroups 和 rootfs 如何共同实现容器隔离？ | 进阶 | Docker, namespace, cgroups, rootfs | [原题](./007-Docker/001-容器基础与运行时架构/008-namespace_cgroups_和_rootfs_如何共同实现容器隔离_.md) |
| 007-001-012 | containerd-shim 为什么存在，dockerd 异常会不会杀掉容器？ | 进阶 | Docker, containerd-shim, dockerd | [原题](./007-Docker/001-容器基础与运行时架构/012-containerd-shim_为什么存在_dockerd_异常会不会杀掉容器_.md) |

### 镜像 Dockerfile 仓库与 Harbor

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-002-004 | `latest` 标签到底表示什么，生产为什么不该依赖它？ | 进阶 | Docker, latest | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/004-_latest__标签到底表示什么_生产为什么不该依赖它_.md) |
| 007-002-008 | 镜像 digest 和分发哈希如何保证可重复拉取？ | 进阶 | Docker, digest | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/008-镜像_digest_和分发哈希如何保证可重复拉取_.md) |
| 007-002-009 | 多架构镜像如何工作，怎样避免架构不匹配？ | 进阶 | Docker, 架构 | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/009-多架构镜像如何工作_怎样避免架构不匹配_.md) |
| 007-002-010 | 如何查看镜像默认启动命令和环境变量元数据？ | 进阶 | Docker | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/010-如何查看镜像默认启动命令和环境变量元数据_.md) |
| 007-002-011 | Dockerfile、commit 和调试镜像分别适合什么场景？ | 进阶 | Docker, Dockerfile, commit | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/011-Dockerfile_commit_和调试镜像分别适合什么场景_.md) |
| 007-002-019 | Docker 构建缓存如何命中，哪些指令会生成新层？ | 进阶 | Docker, 缓存 | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/019-Docker_构建缓存如何命中_哪些指令会生成新层_.md) |
| 007-002-020 | 多阶段构建为什么能缩小运行镜像并提升安全性？ | 进阶 | Docker, 安全 | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/020-多阶段构建为什么能缩小运行镜像并提升安全性_.md) |
| 007-002-021 | 如何系统优化 Docker 镜像体积，压缩镜像有什么取舍？ | 进阶 | Docker | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/021-如何系统优化_Docker_镜像体积_压缩镜像有什么取舍_.md) |
| 007-002-022 | Dockerfile 和镜像构建有哪些生产级最佳实践？ | 进阶 | Docker, Dockerfile | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/022-Dockerfile_和镜像构建有哪些生产级最佳实践_.md) |
| 007-002-027 | Harbor 高可用架构应该如何设计？ | 高级 | Docker, Harbor, 高可用, 架构 | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/027-Harbor_高可用架构应该如何设计_.md) |
| 007-002-028 | Docker daemon 配置文件在哪里，修改后如何安全生效？ | 进阶 | Docker, daemon, 安全 | [原题](./007-Docker/002-镜像_Dockerfile_仓库与_Harbor/028-Docker_daemon_配置文件在哪里_修改后如何安全生效_.md) |

### 容器生命周期与命令

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-003-001 | `docker run` 常见参数如何组织，前台和后台运行有什么区别？ | 进阶 | Docker, docker, run | [原题](./007-Docker/003-容器生命周期与命令/001-_docker_run__常见参数如何组织_前台和后台运行有什么区.md) |
| 007-003-007 | 如何在不牺牲可观测性的前提下优化容器启动时间？ | 进阶 | Docker | [原题](./007-Docker/003-容器生命周期与命令/007-如何在不牺牲可观测性的前提下优化容器启动时间_.md) |
| 007-003-008 | 容器和宿主机、容器之间如何安全复制数据？ | 进阶 | Docker, 安全 | [原题](./007-Docker/003-容器生命周期与命令/008-容器和宿主机_容器之间如何安全复制数据_.md) |

### Docker 网络

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-004-004 | 容器内如何访问宿主机上的 localhost 服务？ | 进阶 | Docker, localhost | [原题](./007-Docker/004-Docker_网络/004-容器内如何访问宿主机上的_localhost_服务_.md) |
| 007-004-006 | veth、bridge、iptables 和 namespace 如何实现 Docker 网络？ | 进阶 | Docker, veth, bridge, iptables, namespace, 网络 | [原题](./007-Docker/004-Docker_网络/006-veth_bridge_iptables_和_namespace_如何实现_Docker_网络_.md) |
| 007-004-007 | CNM、libnetwork、sandbox、endpoint 和 network 如何对应？ | 进阶 | Docker, CNM, libnetwork, sandbox, endpoint, network | [原题](./007-Docker/004-Docker_网络/007-CNM_libnetwork_sandbox_endpoint_和_network_如何对应_.md) |

### 存储卷与数据持久化

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-005-003 | bind mount 权限不足时如何从 UID/GID 和 SELinux 排查？ | 进阶 | Docker, bind, mount, UID, GID, SELinux | [原题](./007-Docker/005-存储卷与数据持久化/003-bind_mount_权限不足时如何从_UID_GID_和_SELinux_排查_.md) |
| 007-005-004 | Docker storage driver 解决什么问题，overlay2 为什么常用？ | 进阶 | Docker, storage, driver, overlay2 | [原题](./007-Docker/005-存储卷与数据持久化/004-Docker_storage_driver_解决什么问题_overlay2_为什么常用_.md) |
| 007-005-006 | 如何迁移 Docker 默认数据目录，风险点有哪些？ | 进阶 | Docker | [原题](./007-Docker/005-存储卷与数据持久化/006-如何迁移_Docker_默认数据目录_风险点有哪些_.md) |

### Compose Swarm 与编排

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-006-005 | 如何用 Docker Swarm 部署高可用集群？ | 高级 | Docker, Swarm, 高可用 | [原题](./007-Docker/006-Compose_Swarm_与编排/005-如何用_Docker_Swarm_部署高可用集群_.md) |
| 007-006-006 | Docker Interlock 如何为容器服务动态配置入口流量？ | 进阶 | Docker, Interlock | [原题](./007-Docker/006-Compose_Swarm_与编排/006-Docker_Interlock_如何为容器服务动态配置入口流量_.md) |

### 资源限制 安全与 Rootless

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-007-002 | Docker 容器 CPU 和内存限制如何配置并验证？ | 进阶 | Docker, CPU | [原题](./007-Docker/007-资源限制_安全与_Rootless/002-Docker_容器_CPU_和内存限制如何配置并验证_.md) |
| 007-007-005 | 容器内 root 和宿主机 root 是什么关系，风险在哪里？ | 基础 | Docker, root | [原题](./007-Docker/007-资源限制_安全与_Rootless/005-容器内_root_和宿主机_root_是什么关系_风险在哪里_.md) |
| 007-007-007 | Rootless 模式下网络和分层文件系统如何实现？ | 进阶 | Docker, Rootless, 网络 | [原题](./007-Docker/007-资源限制_安全与_Rootless/007-Rootless_模式下网络和分层文件系统如何实现_.md) |

### 日志 监控与排障

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-008-002 | 容器启动报 exec format error 应该如何排查？ | 进阶 | Docker, exec, format, error, 排查 | [原题](./007-Docker/008-日志_监控与排障/002-容器启动报_exec_format_error_应该如何排查_.md) |
| 007-008-006 | Docker 服务器磁盘超过阈值时如何定位和清理？ | 进阶 | Docker | [原题](./007-Docker/008-日志_监控与排障/006-Docker_服务器磁盘超过阈值时如何定位和清理_.md) |
| 007-008-007 | 误删 `/var/run/netns` 下网络命名空间文件后如何恢复？ | 进阶 | Docker, var, run, netns, 网络, 恢复 | [原题](./007-Docker/008-日志_监控与排障/007-误删___var_run_netns__下网络命名空间文件后如何恢复_.md) |

### 生产最佳实践与平台运维

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 007-009-002 | Docker 健康检查、自愈和重启策略如何设计？ | 进阶 | Docker | [原题](./007-Docker/009-生产最佳实践与平台运维/002-Docker_健康检查_自愈和重启策略如何设计_.md) |

## 008 ELK

### ELK 总体架构与生态选型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-001-002 | ELK 架构中为什么要引入消息队列？ | 进阶 | ELK, 架构 | [原题](./008-Elk/001-ELK_总体架构与生态选型/002-ELK_架构中为什么要引入消息队列_.md) |
| 008-001-004 | 每天百 GB 日志量的 ELK 架构如何设计？ | 进阶 | ELK, GB, 日志, 架构 | [原题](./008-Elk/001-ELK_总体架构与生态选型/004-每天百_GB_日志量的_ELK_架构如何设计_.md) |
| 008-001-005 | Fleet Server 架构和传统 ELK 架构的适用边界是什么？ | 基础 | ELK, Fleet, Server, 架构 | [原题](./008-Elk/001-ELK_总体架构与生态选型/005-Fleet_Server_架构和传统_ELK_架构的适用边界是什么_.md) |

### Elasticsearch 核心概念与集群模型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-002-001 | Elasticsearch 的基础术语和数据模型如何串起来讲？ | 进阶 | ELK, Elasticsearch | [原题](./008-Elk/002-Elasticsearch_核心概念与集群模型/001-Elasticsearch_的基础术语和数据模型如何串起来讲_.md) |
| 008-002-003 | Elasticsearch 集群架构和读写工作原理是什么？ | 进阶 | ELK, Elasticsearch, 架构 | [原题](./008-Elk/002-Elasticsearch_核心概念与集群模型/003-Elasticsearch_集群架构和读写工作原理是什么_.md) |
| 008-002-004 | Elasticsearch 主节点选举机制如何保证不脑裂？ | 进阶 | ELK, Elasticsearch | [原题](./008-Elk/002-Elasticsearch_核心概念与集群模型/004-Elasticsearch_主节点选举机制如何保证不脑裂_.md) |
| 008-002-005 | 业务搜索型 ES 和日志检索型 ES 架构有什么差异？ | 基础 | ELK, ES, 日志, 架构 | [原题](./008-Elk/002-Elasticsearch_核心概念与集群模型/005-业务搜索型_ES_和日志检索型_ES_架构有什么差异_.md) |

### Elasticsearch 索引 读写与检索原理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-003-001 | 日志索引的 Mapping 应该如何设计，为什么它会影响查询和聚合？ | 进阶 | ELK, 日志, Mapping | [原题](./008-Elk/003-Elasticsearch_索引_读写与检索原理/001-日志索引的_Mapping_应该如何设计_为什么它会影响查询.md) |
| 008-003-003 | ES 底层存储和 Lucene Segment 机制如何影响日志平台运维？ | 进阶 | ELK, ES, 存储, Lucene, Segment, 日志 | [原题](./008-Elk/003-Elasticsearch_索引_读写与检索原理/003-ES_底层存储和_Lucene_Segment_机制如何影响日志平台运维.md) |
| 008-003-006 | 全文检索和精确搜索在日志查询里有什么区别？ | 基础 | ELK, 日志 | [原题](./008-Elk/003-Elasticsearch_索引_读写与检索原理/006-全文检索和精确搜索在日志查询里有什么区别_.md) |
| 008-003-009 | ILM 如何管理日志索引生命周期并自动删除历史数据？ | 进阶 | ELK, ILM, 日志 | [原题](./008-Elk/003-Elasticsearch_索引_读写与检索原理/009-ILM_如何管理日志索引生命周期并自动删除历史数据_.md) |

### Elasticsearch 运维治理 性能优化与数据保护

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-004-001 | ES 集群磁盘快满时如何扩容和治理容量？ | 进阶 | ELK, ES, 扩容, 容量 | [原题](./008-Elk/004-Elasticsearch_运维治理_性能优化与数据保护/001-ES_集群磁盘快满时如何扩容和治理容量_.md) |
| 008-004-002 | ES 集群数据如何做快照备份和恢复？ | 进阶 | ELK, ES, 备份, 恢复 | [原题](./008-Elk/004-Elasticsearch_运维治理_性能优化与数据保护/002-ES_集群数据如何做快照备份和恢复_.md) |
| 008-004-006 | ES 查询性能如何优化？ | 进阶 | ELK, ES, 性能 | [原题](./008-Elk/004-Elasticsearch_运维治理_性能优化与数据保护/006-ES_查询性能如何优化_.md) |
| 008-004-008 | ES JVM 调优要关注哪些经验和边界？ | 基础 | ELK, ES, JVM | [原题](./008-Elk/004-Elasticsearch_运维治理_性能优化与数据保护/008-ES_JVM_调优要关注哪些经验和边界_.md) |

### Elasticsearch 故障排查与健康恢复

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-005-002 | ES 集群 red 状态如何恢复？ | 进阶 | ELK, ES, red, 恢复 | [原题](./008-Elk/005-Elasticsearch_故障排查与健康恢复/002-ES_集群_red_状态如何恢复_.md) |
| 008-005-004 | ES 查询慢和写入慢如何分层排查？ | 进阶 | ELK, ES, 排查 | [原题](./008-Elk/005-Elasticsearch_故障排查与健康恢复/004-ES_查询慢和写入慢如何分层排查_.md) |
| 008-005-006 | ES Young GC、Old GC 和 Full GC 如何理解并排查？ | 进阶 | ELK, ES, Young, GC, Old, Full | [原题](./008-Elk/005-Elasticsearch_故障排查与健康恢复/006-ES_Young_GC_Old_GC_和_Full_GC_如何理解并排查_.md) |

### Logstash 采集处理与性能

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-006-001 | Logstash 的工作流程和架构模型如何说明？ | 进阶 | ELK, Logstash, 架构 | [原题](./008-Elk/006-Logstash_采集处理与性能/001-Logstash_的工作流程和架构模型如何说明_.md) |
| 008-006-005 | Logstash 如何提升吞吐并定位性能瓶颈？ | 进阶 | ELK, Logstash, 性能 | [原题](./008-Elk/006-Logstash_采集处理与性能/005-Logstash_如何提升吞吐并定位性能瓶颈_.md) |

### Filebeat 与容器日志采集

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-007-002 | Filebeat 如何保证可靠投递、断点续传和连续发送？ | 进阶 | ELK, Filebeat | [原题](./008-Elk/007-Filebeat_与容器日志采集/002-Filebeat_如何保证可靠投递_断点续传和连续发送_.md) |
| 008-007-004 | ELK 如何采集 Kubernetes 和容器日志？ | 进阶 | ELK, Kubernetes, 日志 | [原题](./008-Elk/007-Filebeat_与容器日志采集/004-ELK_如何采集_Kubernetes_和容器日志_.md) |

### Kibana 查询分析与告警

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 008-008-002 | Kibana Dashboard 应该如何设计日志图表和可视化？ | 进阶 | ELK, Kibana, Dashboard, 日志 | [原题](./008-Elk/008-Kibana_查询分析与告警/002-Kibana_Dashboard_应该如何设计日志图表和可视化_.md) |

## 009 Jenkins

### Jenkins 定位 选型与插件生态

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-001-002 | Jenkins 与 GitLab CI/CD 的架构和选型差异是什么？ | 基础 | Jenkins, GitLab, CI, CD, 架构 | [原题](./009-Jenkins/001-Jenkins_定位_选型与插件生态/002-Jenkins_与_GitLab_CI_CD_的架构和选型差异是什么_.md) |
| 009-001-003 | Jenkins 插件生态在生产环境应该怎么使用和治理？ | 进阶 | Jenkins | [原题](./009-Jenkins/001-Jenkins_定位_选型与插件生态/003-Jenkins_插件生态在生产环境应该怎么使用和治理_.md) |

### Pipeline Jenkinsfile 与脚本模型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-002-001 | 如何设计一条生产可用的 Jenkins Pipeline 覆盖构建、测试和部署？ | 进阶 | Jenkins, Pipeline | [原题](./009-Jenkins/002-Pipeline_Jenkinsfile_与脚本模型/001-如何设计一条生产可用的_Jenkins_Pipeline_覆盖构建_测试.md) |
| 009-002-004 | Jenkins Pipeline 从触发到阶段执行的工作原理是什么？ | 进阶 | Jenkins, Pipeline | [原题](./009-Jenkins/002-Pipeline_Jenkinsfile_与脚本模型/004-Jenkins_Pipeline_从触发到阶段执行的工作原理是什么_.md) |
| 009-002-006 | Shared Library 如何复用公共流水线逻辑并控制风险？ | 进阶 | Jenkins, Shared, Library | [原题](./009-Jenkins/002-Pipeline_Jenkinsfile_与脚本模型/006-Shared_Library_如何复用公共流水线逻辑并控制风险_.md) |

### SCM 触发器与分支自动化

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-003-002 | Git 提交后如何通过 Webhook 自动触发 Jenkins CI？ | 进阶 | Jenkins, Git, Webhook, CI | [原题](./009-Jenkins/003-SCM_触发器与分支自动化/002-Git_提交后如何通过_Webhook_自动触发_Jenkins_CI_.md) |

### Agent 架构 队列与规模化运行

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-004-001 | Jenkins Controller/Agent 分布式构建架构如何协同工作？ | 进阶 | Jenkins, Controller, Agent, 架构 | [原题](./009-Jenkins/004-Agent_架构_队列与规模化运行/001-Jenkins_Controller_Agent_分布式构建架构如何协同工作_.md) |
| 009-004-002 | Jenkins 高可用应该如何设计，Controller 故障恢复的边界是什么？ | 高级 | Jenkins, 高可用, Controller, 故障, 恢复 | [原题](./009-Jenkins/004-Agent_架构_队列与规模化运行/002-Jenkins_高可用应该如何设计_Controller_故障恢复的边界是.md) |
| 009-004-005 | Jenkins 大规模构建环境如何做容量、隔离和平台化治理？ | 进阶 | Jenkins, 容量 | [原题](./009-Jenkins/004-Agent_架构_队列与规模化运行/005-Jenkins_大规模构建环境如何做容量_隔离和平台化治理_.md) |

### 安全 权限与凭据治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-005-002 | Jenkins 用户权限、RBAC 和凭据隔离应该如何设计？ | 进阶 | Jenkins, RBAC | [原题](./009-Jenkins/005-安全_权限与凭据治理/002-Jenkins_用户权限_RBAC_和凭据隔离应该如何设计_.md) |

### 环境 参数与部署工具集成

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-006-001 | Jenkins 如何与 Docker 集成实现容器化 CI/CD？ | 进阶 | Jenkins, Docker, CI, CD | [原题](./009-Jenkins/006-环境_参数与部署工具集成/001-Jenkins_如何与_Docker_集成实现容器化_CI_CD_.md) |
| 009-006-004 | Jenkins 如何在上下游 Job 和多项目发布链路中传递参数、制品和状态？ | 进阶 | Jenkins, Job, 发布 | [原题](./009-Jenkins/006-环境_参数与部署工具集成/004-Jenkins_如何在上下游_Job_和多项目发布链路中传递参数.md) |

### 质量 通知与排障闭环

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 009-007-003 | Jenkins 构建失败时如何按阶段、日志、环境和依赖逐层排查？ | 进阶 | Jenkins, 日志, 排查 | [原题](./009-Jenkins/007-质量_通知与排障闭环/003-Jenkins_构建失败时如何按阶段_日志_环境和依赖逐层排.md) |

## 010 Linux

### Linux 基础与系统启动

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-001-001 | Linux、发行版和 GPL 如何关联？ | 进阶 | Linux, GPL | [原题](./010-Linux/001-Linux_基础与系统启动/001-Linux_发行版和_GPL_如何关联_.md) |
| 010-001-002 | CPU 如何执行指令，补码和 MESI 解决什么问题？ | 进阶 | Linux, CPU, MESI | [原题](./010-Linux/001-Linux_基础与系统启动/002-CPU_如何执行指令_补码和_MESI_解决什么问题_.md) |
| 010-001-006 | sysctl 如何查看、修改和持久化内核运行时参数？ | 进阶 | Linux, sysctl | [原题](./010-Linux/001-Linux_基础与系统启动/006-sysctl_如何查看_修改和持久化内核运行时参数_.md) |
| 010-001-008 | /proc 为什么是内核信息入口？ | 进阶 | Linux, proc | [原题](./010-Linux/001-Linux_基础与系统启动/008-_proc_为什么是内核信息入口_.md) |
| 010-001-011 | GRUB、/boot 和内核启动参数如何配合？ | 进阶 | Linux, GRUB, boot | [原题](./010-Linux/001-Linux_基础与系统启动/011-GRUB__boot_和内核启动参数如何配合_.md) |
| 010-001-013 | FHS 目录结构中关键目录如何分工？ | 进阶 | Linux, FHS | [原题](./010-Linux/001-Linux_基础与系统启动/013-FHS_目录结构中关键目录如何分工_.md) |
| 010-001-015 | Linux namespace 有哪些类型，隔离边界是什么？ | 基础 | Linux, namespace | [原题](./010-Linux/001-Linux_基础与系统启动/015-Linux_namespace_有哪些类型_隔离边界是什么_.md) |
| 010-001-017 | KVM、QEMU 和 libvirt 如何组成 Linux 虚拟化栈？ | 进阶 | Linux, KVM, QEMU, libvirt | [原题](./010-Linux/001-Linux_基础与系统启动/017-KVM_QEMU_和_libvirt_如何组成_Linux_虚拟化栈_.md) |
| 010-001-018 | 虚拟内存、地址空间、分页、分段和 swap 如何工作？ | 进阶 | Linux, swap | [原题](./010-Linux/001-Linux_基础与系统启动/018-虚拟内存_地址空间_分页_分段和_swap_如何工作_.md) |

### Shell 与命令实践

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-002-001 | 常用 Linux 命令怎样按运维场景选择并解释输出？ | 进阶 | Linux | [原题](./010-Linux/002-Shell_与命令实践/001-常用_Linux_命令怎样按运维场景选择并解释输出_.md) |
| 010-002-004 | 命令路径、PATH 和 `command not found` 应该怎么排查？ | 进阶 | Linux, PATH, command, not, found, 排查 | [原题](./010-Linux/002-Shell_与命令实践/004-命令路径_PATH_和__command_not_found__应该怎么排查_.md) |
| 010-002-006 | 管道如何组合命令并保留失败信号？ | 进阶 | Linux | [原题](./010-Linux/002-Shell_与命令实践/006-管道如何组合命令并保留失败信号_.md) |
| 010-002-008 | 历史命令和退出码如何用于排障与脚本控制？ | 进阶 | Linux | [原题](./010-Linux/002-Shell_与命令实践/008-历史命令和退出码如何用于排障与脚本控制_.md) |
| 010-002-010 | `grep` 文本匹配和正则边界怎样用于日志排查？ | 进阶 | Linux, grep, 日志, 排查 | [原题](./010-Linux/002-Shell_与命令实践/010-_grep__文本匹配和正则边界怎样用于日志排查_.md) |
| 010-002-012 | 环境变量、Shell 启动文件和 `cd -` 的行为怎么解释？ | 基础 | Linux, Shell, cd | [原题](./010-Linux/002-Shell_与命令实践/012-环境变量_Shell_启动文件和__cd_-__的行为怎么解释_.md) |
| 010-002-016 | `awk` 字段处理如何用于配置和日志分析？ | 进阶 | Linux, awk, 日志 | [原题](./010-Linux/002-Shell_与命令实践/016-_awk__字段处理如何用于配置和日志分析_.md) |
| 010-002-017 | `sed` 提取和批量替换怎样控制范围与风险？ | 基础 | Linux, sed | [原题](./010-Linux/002-Shell_与命令实践/017-_sed__提取和批量替换怎样控制范围与风险_.md) |
| 010-002-020 | 远程复制和服务器间同步如何选择 `scp`、`rsync`、`tar`？ | 进阶 | Linux, scp, rsync, tar | [原题](./010-Linux/002-Shell_与命令实践/020-远程复制和服务器间同步如何选择__scp___rsync___tar__.md) |
| 010-002-021 | `dd`、`/dev/null` 和特定大小文件分别适合什么场景？ | 进阶 | Linux, dd, dev, null | [原题](./010-Linux/002-Shell_与命令实践/021-_dd____dev_null__和特定大小文件分别适合什么场景_.md) |

### 文件 权限与用户

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-003-001 | 文件权限、属主属组与 chmod/chown/chgrp 如何设计、修改和验证？ | 进阶 | Linux, chmod, chown, chgrp | [原题](./010-Linux/003-文件_权限与用户/001-文件权限_属主属组与_chmod_chown_chgrp_如何设计_修改和验.md) |
| 010-003-003 | sudo、root 与超级用户权限如何授权、审计和收敛？ | 进阶 | Linux, sudo, root | [原题](./010-Linux/003-文件_权限与用户/003-sudo_root_与超级用户权限如何授权_审计和收敛_.md) |
| 010-003-004 | ACL 适合哪些场景，权限排查时如何确认它生效？ | 进阶 | Linux, ACL, 排查 | [原题](./010-Linux/003-文件_权限与用户/004-ACL_适合哪些场景_权限排查时如何确认它生效_.md) |
| 010-003-005 | 创建文件失败和误执行 chmod -x 时如何定位并恢复？ | 进阶 | Linux, chmod, x, 恢复 | [原题](./010-Linux/003-文件_权限与用户/005-创建文件失败和误执行_chmod_-x_时如何定位并恢复_.md) |
| 010-003-008 | 密码设置、/etc/shadow 与 root 密码恢复如何处理？ | 进阶 | Linux, etc, shadow, root, 恢复 | [原题](./010-Linux/003-文件_权限与用户/008-密码设置__etc_shadow_与_root_密码恢复如何处理_.md) |
| 010-003-009 | /etc/passwd 字段如何解释，账号异常怎么排查？ | 进阶 | Linux, etc, passwd, 排查 | [原题](./010-Linux/003-文件_权限与用户/009-_etc_passwd_字段如何解释_账号异常怎么排查_.md) |

### 进程 服务与系统调用

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-004-001 | 如何查看、筛选和管理线上进程？ | 进阶 | Linux | [原题](./010-Linux/004-进程_服务与系统调用/001-如何查看_筛选和管理线上进程_.md) |
| 010-004-002 | 进程、线程和协程在 Linux 上有什么区别？ | 基础 | Linux | [原题](./010-Linux/004-进程_服务与系统调用/002-进程_线程和协程在_Linux_上有什么区别_.md) |
| 010-004-003 | 进程状态、D 状态和不可中断等待怎么排查？ | 进阶 | Linux, D, 排查 | [原题](./010-Linux/004-进程_服务与系统调用/003-进程状态_D_状态和不可中断等待怎么排查_.md) |
| 010-004-006 | systemd 服务管理和自定义 unit 如何落地？ | 进阶 | Linux, systemd, unit | [原题](./010-Linux/004-进程_服务与系统调用/006-systemd_服务管理和自定义_unit_如何落地_.md) |
| 010-004-008 | crontab 定时任务无法执行怎么排查？ | 进阶 | Linux, crontab, 排查 | [原题](./010-Linux/004-进程_服务与系统调用/008-crontab_定时任务无法执行怎么排查_.md) |
| 010-004-010 | 进程优先级、CFS 和调度算法怎么回答？ | 基础 | Linux, CFS, 调度 | [原题](./010-Linux/004-进程_服务与系统调用/010-进程优先级_CFS_和调度算法怎么回答_.md) |
| 010-004-013 | 文件和目录相关系统调用如何串起 `ls`、读文件和执行程序？ | 进阶 | Linux, ls | [原题](./010-Linux/004-进程_服务与系统调用/013-文件和目录相关系统调用如何串起__ls__读文件和执行程.md) |
| 010-004-014 | 文件描述符、打开文件数和线程上限怎么排查与调整？ | 进阶 | Linux, 排查 | [原题](./010-Linux/004-进程_服务与系统调用/014-文件描述符_打开文件数和线程上限怎么排查与调整_.md) |
| 010-004-018 | socket 调用和网络连接生命周期如何串起来？ | 进阶 | Linux, socket, 网络 | [原题](./010-Linux/004-进程_服务与系统调用/018-socket_调用和网络连接生命周期如何串起来_.md) |
| 010-004-020 | 运行中脚本被删除和误删除文件如何恢复？ | 进阶 | Linux, 恢复 | [原题](./010-Linux/004-进程_服务与系统调用/020-运行中脚本被删除和误删除文件如何恢复_.md) |
| 010-004-021 | 动态链接库缺失和 ldd 排查怎么做？ | 进阶 | Linux, ldd, 排查 | [原题](./010-Linux/004-进程_服务与系统调用/021-动态链接库缺失和_ldd_排查怎么做_.md) |

### 磁盘 文件系统与存储

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-005-001 | inode、block 与目录链接计数怎样影响容量和排障？ | 基础 | Linux, inode, block, 容量 | [原题](./010-Linux/005-磁盘_文件系统与存储/001-inode_block_与目录链接计数怎样影响容量和排障_.md) |
| 010-005-002 | 软链接与硬链接在生产中怎样使用和验证？ | 进阶 | Linux | [原题](./010-Linux/005-磁盘_文件系统与存储/002-软链接与硬链接在生产中怎样使用和验证_.md) |
| 010-005-003 | 如何查看挂载信息、df 输出和文件系统类型？ | 进阶 | Linux, df | [原题](./010-Linux/005-磁盘_文件系统与存储/003-如何查看挂载信息_df_输出和文件系统类型_.md) |
| 010-005-007 | 磁盘空间满、inode 满与 df/du 不一致如何排查？ | 进阶 | Linux, inode, df, du, 排查 | [原题](./010-Linux/005-磁盘_文件系统与存储/007-磁盘空间满_inode_满与_df_du_不一致如何排查_.md) |
| 010-005-009 | LVM 如何划分、扩容和验证？ | 进阶 | Linux, LVM, 扩容 | [原题](./010-Linux/005-磁盘_文件系统与存储/009-LVM_如何划分_扩容和验证_.md) |
| 010-005-012 | fsck、只读文件系统与启动恢复如何处理？ | 进阶 | Linux, fsck, 恢复 | [原题](./010-Linux/005-磁盘_文件系统与存储/012-fsck_只读文件系统与启动恢复如何处理_.md) |
| 010-005-013 | 磁盘配额如何限制用户、组或目录容量？ | 进阶 | Linux, 容量 | [原题](./010-Linux/005-磁盘_文件系统与存储/013-磁盘配额如何限制用户_组或目录容量_.md) |

### 网络 DNS 与防火墙

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-006-001 | SSH 远程登录、密钥、known_hosts 与隧道如何排查？ | 进阶 | Linux, SSH, known_hosts, 排查 | [原题](./010-Linux/006-网络_DNS_与防火墙/001-SSH_远程登录_密钥_known_hosts_与隧道如何排查_.md) |
| 010-006-002 | 静态 IP、nmcli 与主机名配置如何落地并验证？ | 进阶 | Linux, IP, nmcli | [原题](./010-Linux/006-网络_DNS_与防火墙/002-静态_IP_nmcli_与主机名配置如何落地并验证_.md) |
| 010-006-004 | 路由表、默认网关与 Linux 路由器如何配置和排查？ | 进阶 | Linux, 排查 | [原题](./010-Linux/006-网络_DNS_与防火墙/004-路由表_默认网关与_Linux_路由器如何配置和排查_.md) |
| 010-006-005 | DNS 解析、resolv.conf 与解析失败如何排查？ | 进阶 | Linux, DNS, resolv.conf, 排查 | [原题](./010-Linux/006-网络_DNS_与防火墙/005-DNS_解析_resolv_conf_与解析失败如何排查_.md) |
| 010-006-011 | VIP、bonding、bridge 与 Keepalived 如何保障高可用网络？ | 高级 | Linux, VIP, bonding, bridge, Keepalived, 高可用 | [原题](./010-Linux/006-网络_DNS_与防火墙/011-VIP_bonding_bridge_与_Keepalived_如何保障高可用网络_.md) |
| 010-006-013 | IPv6 邻居发现如何触发和排查？ | 进阶 | Linux, IPv6, 排查 | [原题](./010-Linux/006-网络_DNS_与防火墙/013-IPv6_邻居发现如何触发和排查_.md) |
| 010-006-015 | NTP 时间同步为什么影响运维排障？ | 进阶 | Linux, NTP | [原题](./010-Linux/006-网络_DNS_与防火墙/015-NTP_时间同步为什么影响运维排障_.md) |

### 性能分析与故障排查

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-007-001 | 常用性能分析诊断命令如何按资源维度使用？ | 进阶 | Linux, 性能 | [原题](./010-Linux/007-性能分析与故障排查/001-常用性能分析诊断命令如何按资源维度使用_.md) |
| 010-007-002 | top/htop 中哪些字段能快速判断资源瓶颈？ | 基础 | Linux, top, htop | [原题](./010-Linux/007-性能分析与故障排查/002-top_htop_中哪些字段能快速判断资源瓶颈_.md) |
| 010-007-003 | load average、CPU 使用率和高负载如何区分？ | 进阶 | Linux, load, average, CPU | [原题](./010-Linux/007-性能分析与故障排查/003-load_average_CPU_使用率和高负载如何区分_.md) |
| 010-007-006 | iostat、磁盘 I/O 和 iowait 高如何排查？ | 进阶 | Linux, iostat, I, O, iowait, 排查 | [原题](./010-Linux/007-性能分析与故障排查/006-iostat_磁盘_I_O_和_iowait_高如何排查_.md) |
| 010-007-008 | 内存泄漏、JVM 内存和系统内存持续升高如何排查？ | 进阶 | Linux, JVM, 排查 | [原题](./010-Linux/007-性能分析与故障排查/008-内存泄漏_JVM_内存和系统内存持续升高如何排查_.md) |
| 010-007-009 | OOM Killer 与进程被杀如何排查？ | 进阶 | Linux, OOM, Killer, 排查 | [原题](./010-Linux/007-性能分析与故障排查/009-OOM_Killer_与进程被杀如何排查_.md) |
| 010-007-011 | strace、ltrace 和二进制调试如何定位程序问题？ | 进阶 | Linux, strace, ltrace | [原题](./010-Linux/007-性能分析与故障排查/011-strace_ltrace_和二进制调试如何定位程序问题_.md) |
| 010-007-014 | Linux 服务器调优应该从哪些证据开始？ | 基础 | Linux | [原题](./010-Linux/007-性能分析与故障排查/014-Linux_服务器调优应该从哪些证据开始_.md) |

### 日志与安全

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-008-003 | SELinux 机制与作用如何排查和验证？ | 进阶 | Linux, SELinux, 排查 | [原题](./010-Linux/008-日志与安全/003-SELinux_机制与作用如何排查和验证_.md) |
| 010-008-004 | Kerberos 认证机制如何解释和排障？ | 进阶 | Linux, Kerberos | [原题](./010-Linux/008-日志与安全/004-Kerberos_认证机制如何解释和排障_.md) |
| 010-008-007 | chroot 隔离场景如何使用和限制？ | 进阶 | Linux, chroot | [原题](./010-Linux/008-日志与安全/007-chroot_隔离场景如何使用和限制_.md) |

### 包管理 服务交付与运维场景

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 010-009-001 | 包管理器、DNF/YUM/APT 与安装删除如何落地？ | 进阶 | Linux, DNF, YUM, APT | [原题](./010-Linux/009-包管理_服务交付与运维场景/001-包管理器_DNF_YUM_APT_与安装删除如何落地_.md) |
| 010-009-003 | 包内容、文件归属和仓库查询怎么排查？ | 进阶 | Linux, 排查 | [原题](./010-Linux/009-包管理_服务交付与运维场景/003-包内容_文件归属和仓库查询怎么排查_.md) |
| 010-009-007 | 上线网站时如何设计高可用、高并发架构？ | 高级 | Linux, 高可用, 架构 | [原题](./010-Linux/009-包管理_服务交付与运维场景/007-上线网站时如何设计高可用_高并发架构_.md) |
| 010-009-008 | 故障经历、复盘和团队接手怎么讲得可信？ | 基础 | Linux, 故障 | [原题](./010-Linux/009-包管理_服务交付与运维场景/008-故障经历_复盘和团队接手怎么讲得可信_.md) |
| 010-009-009 | Paxos/Raft 与分布式一致性在运维中解决什么问题？ | 高级 | Linux, Paxos, Raft | [原题](./010-Linux/009-包管理_服务交付与运维场景/009-Paxos_Raft_与分布式一致性在运维中解决什么问题_.md) |

## 011 MySQL

### 数据库基础 选型与应用边界

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-001-002 | SQL 和 NoSQL 在生产选型中怎么比较？ | 进阶 | MySQL, SQL, NoSQL | [原题](./011-Mysql/001-数据库基础_选型与应用边界/002-SQL_和_NoSQL_在生产选型中怎么比较_.md) |
| 011-001-003 | 如何评价 MySQL 的产品定位以及和 Oracle、国产数据库的差异？ | 进阶 | MySQL, Oracle | [原题](./011-Mysql/001-数据库基础_选型与应用边界/003-如何评价_MySQL_的产品定位以及和_Oracle_国产数据库的差.md) |
| 011-001-004 | 什么是 OLTP，MySQL 在在线事务场景中承担什么角色？ | 进阶 | MySQL, OLTP | [原题](./011-Mysql/001-数据库基础_选型与应用边界/004-什么是_OLTP_MySQL_在在线事务场景中承担什么角色_.md) |

### 数据建模 表结构 数据类型与数据库对象

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-002-001 | 数据库规范化和三大范式在 MySQL 表设计中如何取舍？ | 进阶 | MySQL | [原题](./011-Mysql/002-数据建模_表结构_数据类型与数据库对象/001-数据库规范化和三大范式在_MySQL_表设计中如何取舍_.md) |
| 011-002-003 | MySQL 建表设计需要重点检查哪些维度？ | 基础 | MySQL | [原题](./011-Mysql/002-数据建模_表结构_数据类型与数据库对象/003-MySQL_建表设计需要重点检查哪些维度_.md) |
| 011-002-004 | DDL 是什么，线上 MySQL 结构变更为什么要谨慎？ | 进阶 | MySQL, DDL | [原题](./011-Mysql/002-数据建模_表结构_数据类型与数据库对象/004-DDL_是什么_线上_MySQL_结构变更为什么要谨慎_.md) |
| 011-002-005 | 逻辑删除、DELETE、TRUNCATE 和 DROP 在 MySQL 中有什么区别？ | 基础 | MySQL, DELETE, TRUNCATE, DROP | [原题](./011-Mysql/002-数据建模_表结构_数据类型与数据库对象/005-逻辑删除_DELETE_TRUNCATE_和_DROP_在_MySQL_中有什么区别_.md) |
| 011-002-009 | 为什么不建议把大文件直接存 MySQL，中文乱码如何排查？ | 进阶 | MySQL, 排查 | [原题](./011-Mysql/002-数据建模_表结构_数据类型与数据库对象/009-为什么不建议把大文件直接存_MySQL_中文乱码如何排查.md) |

### SQL 查询 函数 JOIN 与分页

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-003-003 | MySQL ORDER BY 是如何执行的，什么时候会 filesort？ | 进阶 | MySQL, ORDER, BY, filesort | [原题](./011-Mysql/003-SQL_查询_函数_JOIN_与分页/003-MySQL_ORDER_BY_是如何执行的_什么时候会_filesort_.md) |
| 011-003-005 | EXISTS 和 IN 在 MySQL 中如何选择？ | 进阶 | MySQL, EXISTS, IN | [原题](./011-Mysql/003-SQL_查询_函数_JOIN_与分页/005-EXISTS_和_IN_在_MySQL_中如何选择_.md) |
| 011-003-007 | 笛卡尔积和复杂多表 JOIN 在生产中有什么风险？ | 进阶 | MySQL, JOIN | [原题](./011-Mysql/003-SQL_查询_函数_JOIN_与分页/007-笛卡尔积和复杂多表_JOIN_在生产中有什么风险_.md) |
| 011-003-009 | MySQL 常用函数怎么分类使用，为什么函数也可能拖慢 SQL？ | 进阶 | MySQL, SQL | [原题](./011-Mysql/003-SQL_查询_函数_JOIN_与分页/009-MySQL_常用函数怎么分类使用_为什么函数也可能拖慢_SQL.md) |
| 011-003-010 | 数据库游标、Cursor 分页和深度分页优化有什么区别？ | 进阶 | MySQL, Cursor | [原题](./011-Mysql/003-SQL_查询_函数_JOIN_与分页/010-数据库游标_Cursor_分页和深度分页优化有什么区别_.md) |

### 索引结构 索引设计与访问路径

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-004-004 | 哪些场景不适合给 MySQL 字段建索引？ | 进阶 | MySQL | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/004-哪些场景不适合给_MySQL_字段建索引_.md) |
| 011-004-005 | 联合索引的最左前缀原则如何影响查询、排序和范围条件？ | 进阶 | MySQL | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/005-联合索引的最左前缀原则如何影响查询_排序和范围条.md) |
| 011-004-007 | 三层 B+ 树能存多少数据，一次索引查询如何走完整路径？ | 进阶 | MySQL, B+ | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/007-三层_B__树能存多少数据_一次索引查询如何走完整路径.md) |
| 011-004-008 | InnoDB 聚簇索引和非聚簇索引有什么区别？ | 基础 | MySQL, InnoDB | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/008-InnoDB_聚簇索引和非聚簇索引有什么区别_.md) |
| 011-004-010 | 覆盖索引如何避免回表，设计时有什么取舍？ | 进阶 | MySQL | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/010-覆盖索引如何避免回表_设计时有什么取舍_.md) |
| 011-004-011 | Index Condition Pushdown 是什么，为什么能减少回表？ | 进阶 | MySQL, Index, Condition, Pushdown | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/011-Index_Condition_Pushdown_是什么_为什么能减少回表_.md) |
| 011-004-012 | 使用索引一定有效吗，如何排查索引没有按预期生效？ | 进阶 | MySQL, 排查 | [原题](./011-Mysql/004-索引结构_索引设计与访问路径/012-使用索引一定有效吗_如何排查索引没有按预期生效_.md) |

### 事务 隔离 锁 MVCC 与一致性

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-005-002 | MySQL 隔离级别有哪些，生产为什么常在 RR 和 RC 间取舍？ | 进阶 | MySQL, RR, RC | [原题](./011-Mysql/005-事务_隔离_锁_MVCC_与一致性/002-MySQL_隔离级别有哪些_生产为什么常在_RR_和_RC_间取舍_.md) |
| 011-005-004 | InnoDB 是如何实现事务的？ | 进阶 | MySQL, InnoDB | [原题](./011-Mysql/005-事务_隔离_锁_MVCC_与一致性/004-InnoDB_是如何实现事务的_.md) |
| 011-005-005 | redo log 和 binlog 的二阶段提交为什么必要？ | 进阶 | MySQL, redo, log, binlog | [原题](./011-Mysql/005-事务_隔离_锁_MVCC_与一致性/005-redo_log_和_binlog_的二阶段提交为什么必要_.md) |
| 011-005-006 | MVCC、ReadView 和 undo 版本链如何支撑并发读写？ | 进阶 | MySQL, MVCC, ReadView, undo | [原题](./011-Mysql/005-事务_隔离_锁_MVCC_与一致性/006-MVCC_ReadView_和_undo_版本链如何支撑并发读写_.md) |
| 011-005-008 | MySQL 常见锁类型和表锁、行锁、间隙锁如何区分？ | 进阶 | MySQL | [原题](./011-Mysql/005-事务_隔离_锁_MVCC_与一致性/008-MySQL_常见锁类型和表锁_行锁_间隙锁如何区分_.md) |

### InnoDB 存储引擎 缓存与日志

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-006-003 | InnoDB 的核心特性如何系统说明？ | 进阶 | MySQL, InnoDB | [原题](./011-Mysql/006-InnoDB_存储引擎_缓存与日志/003-InnoDB_的核心特性如何系统说明_.md) |
| 011-006-005 | Change Buffer 是什么，为什么主要作用于二级索引写入？ | 进阶 | MySQL, Change, Buffer | [原题](./011-Mysql/006-InnoDB_存储引擎_缓存与日志/005-Change_Buffer_是什么_为什么主要作用于二级索引写入_.md) |
| 011-006-006 | Doublewrite Buffer 如何解决页部分写问题？ | 进阶 | MySQL, Doublewrite, Buffer | [原题](./011-Mysql/006-InnoDB_存储引擎_缓存与日志/006-Doublewrite_Buffer_如何解决页部分写问题_.md) |
| 011-006-009 | binlog 有什么作用，STATEMENT、ROW、MIXED 如何选择？ | 进阶 | MySQL, binlog, STATEMENT, ROW, MIXED | [原题](./011-Mysql/006-InnoDB_存储引擎_缓存与日志/009-binlog_有什么作用_STATEMENT_ROW_MIXED_如何选择_.md) |
| 011-006-010 | MySQL 常见日志有哪些，分别用于什么场景？ | 进阶 | MySQL, 日志 | [原题](./011-Mysql/006-InnoDB_存储引擎_缓存与日志/010-MySQL_常见日志有哪些_分别用于什么场景_.md) |

### 性能优化 监控与故障排查

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-007-001 | 用户访问慢时如何判断是不是 MySQL 瓶颈并排查慢查询？ | 进阶 | MySQL, 排查 | [原题](./011-Mysql/007-性能优化_监控与故障排查/001-用户访问慢时如何判断是不是_MySQL_瓶颈并排查慢查询.md) |
| 011-007-002 | MySQL 查询优化和 SQL 调优有哪些常用方法？ | 进阶 | MySQL, SQL | [原题](./011-Mysql/007-性能优化_监控与故障排查/002-MySQL_查询优化和_SQL_调优有哪些常用方法_.md) |
| 011-007-003 | MySQL 优化器如何选择执行计划，为什么有时选错索引？ | 进阶 | MySQL | [原题](./011-Mysql/007-性能优化_监控与故障排查/003-MySQL_优化器如何选择执行计划_为什么有时选错索引_.md) |
| 011-007-005 | 如何建立慢 SQL 监控、分析和优化闭环？ | 进阶 | MySQL, SQL, 监控 | [原题](./011-Mysql/007-性能优化_监控与故障排查/005-如何建立慢_SQL_监控_分析和优化闭环_.md) |
| 011-007-007 | SHOW PROCESSLIST 能排查哪些 MySQL 问题？ | 进阶 | MySQL, SHOW, PROCESSLIST, 排查 | [原题](./011-Mysql/007-性能优化_监控与故障排查/007-SHOW_PROCESSLIST_能排查哪些_MySQL_问题_.md) |
| 011-007-012 | 高并发场景下 MySQL 如何系统优化？ | 进阶 | MySQL | [原题](./011-Mysql/007-性能优化_监控与故障排查/012-高并发场景下_MySQL_如何系统优化_.md) |

### 复制 高可用 备份恢复 迁移和分库分表

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 011-008-002 | 如果主导分库分表项目，实施流程怎么设计？ | 基础 | MySQL | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/002-如果主导分库分表项目_实施流程怎么设计_.md) |
| 011-008-009 | MySQL 主从复制原理和基础配置步骤是什么？ | 进阶 | MySQL | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/009-MySQL_主从复制原理和基础配置步骤是什么_.md) |
| 011-008-011 | 主从复制常见问题和延迟如何处理？ | 进阶 | MySQL, 延迟 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/011-主从复制常见问题和延迟如何处理_.md) |
| 011-008-012 | 如何判断 MySQL 主从延迟，Seconds_Behind 是否可靠？ | 进阶 | MySQL, 延迟, Seconds_Behind | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/012-如何判断_MySQL_主从延迟_Seconds_Behind_是否可靠_.md) |
| 011-008-013 | 主从数据一致性如何校验和修复？ | 高级 | MySQL | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/013-主从数据一致性如何校验和修复_.md) |
| 011-008-014 | MySQL 主从模式如何尽量保证强一致性，代价是什么？ | 高级 | MySQL | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/014-MySQL_主从模式如何尽量保证强一致性_代价是什么_.md) |
| 011-008-016 | MySQL 如何避免单点故障，主流高可用方案有哪些？ | 高级 | MySQL, 故障, 高可用 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/016-MySQL_如何避免单点故障_主流高可用方案有哪些_.md) |
| 011-008-017 | MHA 的故障切换原理是什么？ | 进阶 | MySQL, MHA, 故障 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/017-MHA_的故障切换原理是什么_.md) |
| 011-008-020 | 一主多从中从库宕机或复制中断如何恢复？ | 进阶 | MySQL, 恢复 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/020-一主多从中从库宕机或复制中断如何恢复_.md) |
| 011-008-021 | MySQL 备份方案如何设计，恢复流程怎么验证？ | 进阶 | MySQL, 备份, 恢复 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/021-MySQL_备份方案如何设计_恢复流程怎么验证_.md) |
| 011-008-022 | XtraBackup 全量、增量备份和恢复原理是什么？ | 进阶 | MySQL, XtraBackup, 备份, 恢复 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/022-XtraBackup_全量_增量备份和恢复原理是什么_.md) |
| 011-008-023 | 误执行 DROP 后如何用备份和 binlog 恢复？ | 进阶 | MySQL, DROP, 备份, binlog, 恢复 | [原题](./011-Mysql/008-复制_高可用_备份恢复_迁移和分库分表/023-误执行_DROP_后如何用备份和_binlog_恢复_.md) |

## 012 网络

### 网络模型 链路层与地址基础

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-001-002 | 公网地址、DHCP 分配流程和多 DHCP 场景怎么解释？ | 进阶 | 网络, DHCP | [原题](./012-Network/001-网络模型_链路层与地址基础/002-公网地址_DHCP_分配流程和多_DHCP_场景怎么解释_.md) |
| 012-001-003 | IPv6、APIPA 和地址自动配置在故障现场怎么判断？ | 基础 | 网络, IPv6, APIPA, 故障 | [原题](./012-Network/001-网络模型_链路层与地址基础/003-IPv6_APIPA_和地址自动配置在故障现场怎么判断_.md) |
| 012-001-005 | 从一次跨网段访问看 MAC 和 IP 如何配合转发？ | 进阶 | 网络, MAC, IP | [原题](./012-Network/001-网络模型_链路层与地址基础/005-从一次跨网段访问看_MAC_和_IP_如何配合转发_.md) |
| 012-001-007 | TCP/IP 协议栈中封装、解封装和层间职责如何工作？ | 进阶 | 网络, TCP, IP | [原题](./012-Network/001-网络模型_链路层与地址基础/007-TCP_IP_协议栈中封装_解封装和层间职责如何工作_.md) |
| 012-001-008 | 如何用分层思维解释常见 TCP/IP 协议和排障路径？ | 进阶 | 网络, TCP, IP | [原题](./012-Network/001-网络模型_链路层与地址基础/008-如何用分层思维解释常见_TCP_IP_协议和排障路径_.md) |
| 012-001-010 | 一次网络通信需要哪些条件，为什么不能把可靠性都放在 IP 层？ | 进阶 | 网络, IP | [原题](./012-Network/001-网络模型_链路层与地址基础/010-一次网络通信需要哪些条件_为什么不能把可靠性都放.md) |
| 012-001-012 | 互联网、万维网、ISP、网络层协议和 MTU 问题如何联系到生产访问？ | 进阶 | 网络, ISP, MTU | [原题](./012-Network/001-网络模型_链路层与地址基础/012-互联网_万维网_ISP_网络层协议和_MTU_问题如何联系到生.md) |

### TCP UDP 传输层机制

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-002-001 | TCP 如何保证可靠传输，拥塞控制和超时重传分别解决什么？ | 进阶 | 网络, TCP | [原题](./012-Network/002-TCP_UDP_传输层机制/001-TCP_如何保证可靠传输_拥塞控制和超时重传分别解决什.md) |
| 012-002-002 | TCP 滑动窗口、SACK、快速重传和连接容量怎么理解？ | 基础 | 网络, TCP, SACK, 容量 | [原题](./012-Network/002-TCP_UDP_传输层机制/002-TCP_滑动窗口_SACK_快速重传和连接容量怎么理解_.md) |
| 012-002-006 | 生产中如何配置和观察 TCP 握手、挥手与 TIME_WAIT？ | 进阶 | 网络, TCP, TIME_WAIT | [原题](./012-Network/002-TCP_UDP_传输层机制/006-生产中如何配置和观察_TCP_握手_挥手与_TIME_WAIT_.md) |
| 012-002-007 | TCP 各状态在网络排障中分别提示什么问题？ | 基础 | 网络, TCP | [原题](./012-Network/002-TCP_UDP_传输层机制/007-TCP_各状态在网络排障中分别提示什么问题_.md) |
| 012-002-009 | 怎样选择 TCP/UDP，并纠正常见的 ping、报文格式和 socket 误区？ | 基础 | 网络, TCP, UDP, ping, socket | [原题](./012-Network/002-TCP_UDP_传输层机制/009-怎样选择_TCP_UDP_并纠正常见的_ping_报文格式和_socket_误.md) |

### HTTP HTTPS 与应用层协议

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-003-001 | Cookie、Session、JWT Token 等登录鉴权方式如何选型和排障？ | 进阶 | 网络, Cookie, Session, JWT, Token | [原题](./012-Network/003-HTTP_HTTPS_与应用层协议/001-Cookie_Session_JWT_Token_等登录鉴权方式如何选型和排障_.md) |
| 012-003-003 | HTTP 请求由哪些部分组成，GET/POST 和状态码如何回答？ | 进阶 | 网络, HTTP, GET, POST | [原题](./012-Network/003-HTTP_HTTPS_与应用层协议/003-HTTP_请求由哪些部分组成_GET_POST_和状态码如何回答_.md) |
| 012-003-006 | SSL 隧道、TLS 终止和 HSTS 在入口架构中怎么落地？ | 基础 | 网络, SSL, TLS, HSTS, 架构 | [原题](./012-Network/003-HTTP_HTTPS_与应用层协议/006-SSL_隧道_TLS_终止和_HSTS_在入口架构中怎么落地_.md) |
| 012-003-007 | 长连接、短连接和 WebSocket 的区别及适用场景是什么？ | 进阶 | 网络, WebSocket | [原题](./012-Network/003-HTTP_HTTPS_与应用层协议/007-长连接_短连接和_WebSocket_的区别及适用场景是什么_.md) |

### DNS CDN 代理与应用入口

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-004-001 | CDN 如何加速访问，运维需要关注哪些缓存和回源边界？ | 进阶 | 网络, CDN, 缓存 | [原题](./012-Network/004-DNS_CDN_代理与应用入口/001-CDN_如何加速访问_运维需要关注哪些缓存和回源边界_.md) |
| 012-004-004 | 如何拆解 FQDN，并用它定位域名委派和解析问题？ | 进阶 | 网络, FQDN | [原题](./012-Network/004-DNS_CDN_代理与应用入口/004-如何拆解_FQDN_并用它定位域名委派和解析问题_.md) |
| 012-004-008 | MX、NS 和杂项 DNS 问题如何排查到权威边界？ | 进阶 | 网络, MX, NS, DNS, 排查 | [原题](./012-Network/004-DNS_CDN_代理与应用入口/008-MX_NS_和杂项_DNS_问题如何排查到权威边界_.md) |
| 012-004-009 | DNS 使用 TCP 还是 UDP，区域和记录在生产变更中如何整体复盘？ | 进阶 | 网络, DNS, TCP, UDP | [原题](./012-Network/004-DNS_CDN_代理与应用入口/009-DNS_使用_TCP_还是_UDP_区域和记录在生产变更中如何整体.md) |
| 012-004-010 | 正向代理、反向代理在网络入口链路中有什么区别？ | 基础 | 网络 | [原题](./012-Network/004-DNS_CDN_代理与应用入口/010-正向代理_反向代理在网络入口链路中有什么区别_.md) |

### 交换 路由与数据中心网络

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-005-001 | NAT 的工作原理是什么，它在家庭路由器和云网络中解决什么问题？ | 进阶 | 网络, NAT | [原题](./012-Network/005-交换_路由与数据中心网络/001-NAT_的工作原理是什么_它在家庭路由器和云网络中解决.md) |
| 012-005-004 | GRE、VXLAN 等覆盖网络和 Spine-Leaf 架构如何支撑数据中心网络？ | 进阶 | 网络, GRE, VXLAN, Spine-Leaf, 架构 | [原题](./012-Network/005-交换_路由与数据中心网络/004-GRE_VXLAN_等覆盖网络和_Spine-Leaf_架构如何支撑数据中心.md) |
| 012-005-006 | 广播域、VLAN 和 STP 如何防止二层网络失控？ | 进阶 | 网络, VLAN, STP | [原题](./012-Network/005-交换_路由与数据中心网络/006-广播域_VLAN_和_STP_如何防止二层网络失控_.md) |
| 012-005-007 | 交换机转发、链路聚合和 VLAN 故障如何在现场排查？ | 进阶 | 网络, VLAN, 故障, 排查 | [原题](./012-Network/005-交换_路由与数据中心网络/007-交换机转发_链路聚合和_VLAN_故障如何在现场排查_.md) |
| 012-005-009 | Linux 添加路由、traceroute 原理和转发路径排查怎么做？ | 进阶 | 网络, Linux, traceroute, 排查 | [原题](./012-Network/005-交换_路由与数据中心网络/009-Linux_添加路由_traceroute_原理和转发路径排查怎么做_.md) |

### 负载均衡 LVS 与高可用

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-006-001 | Keepalived 和 VRRP 如何实现 VIP 高可用？ | 高级 | 网络, Keepalived, VRRP, VIP, 高可用 | [原题](./012-Network/006-负载均衡_LVS_与高可用/001-Keepalived_和_VRRP_如何实现_VIP_高可用_.md) |
| 012-006-004 | LVS 由哪些组件和术语组成，为什么性能高？ | 进阶 | 网络, LVS, 性能 | [原题](./012-Network/006-负载均衡_LVS_与高可用/004-LVS_由哪些组件和术语组成_为什么性能高_.md) |
| 012-006-005 | LVS-NAT 和 LVS-DR 模式的原理、特性和配置要点是什么？ | 进阶 | 网络, LVS-NAT, LVS-DR | [原题](./012-Network/006-负载均衡_LVS_与高可用/005-LVS-NAT_和_LVS-DR_模式的原理_特性和配置要点是什么_.md) |
| 012-006-006 | LVS 三种模式、调度算法和与 Nginx 的差异如何排障说明？ | 进阶 | 网络, LVS, 调度, Nginx | [原题](./012-Network/006-负载均衡_LVS_与高可用/006-LVS_三种模式_调度算法和与_Nginx_的差异如何排障说明_.md) |

### 网络安全 访问控制与隧道

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-007-002 | VPN 和 IPSec 如何工作，运维要排查哪些隧道问题？ | 进阶 | 网络, VPN, IPSec, 排查 | [原题](./012-Network/007-网络安全_访问控制与隧道/002-VPN_和_IPSec_如何工作_运维要排查哪些隧道问题_.md) |
| 012-007-003 | 防火墙基本原理是什么，Linux iptables 和 Windows 规则如何配置排查？ | 进阶 | 网络, Linux, iptables, Windows, 排查 | [原题](./012-Network/007-网络安全_访问控制与隧道/003-防火墙基本原理是什么_Linux_iptables_和_Windows_规则如何.md) |

### 性能容量 QoS 与网络体验

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-008-002 | 延迟、带宽、吞吐量和影响网络性能的因素如何区分？ | 进阶 | 网络, 延迟, 性能 | [原题](./012-Network/008-性能容量_QoS_与网络体验/002-延迟_带宽_吞吐量和影响网络性能的因素如何区分_.md) |
| 012-008-003 | 搜索查询和视频上传场景中，延迟与吞吐量哪个更重要？ | 进阶 | 网络, 延迟 | [原题](./012-Network/008-性能容量_QoS_与网络体验/003-搜索查询和视频上传场景中_延迟与吞吐量哪个更重要.md) |

### 系统网络配置 工具与故障排查

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 012-009-002 | Linux 服务器网络不通、丢包和网络慢应该如何分层排查？ | 进阶 | 网络, Linux, 排查 | [原题](./012-Network/009-系统网络配置_工具与故障排查/002-Linux_服务器网络不通_丢包和网络慢应该如何分层排查.md) |
| 012-009-003 | SNMP 的工作原理是什么，网络设备监控如何落地？ | 进阶 | 网络, SNMP, 监控 | [原题](./012-Network/009-系统网络配置_工具与故障排查/003-SNMP_的工作原理是什么_网络设备监控如何落地_.md) |
| 012-009-005 | ping 和 traceroute 的原理是什么，如何用于网络故障排查？ | 进阶 | 网络, ping, traceroute, 故障, 排查 | [原题](./012-Network/009-系统网络配置_工具与故障排查/005-ping_和_traceroute_的原理是什么_如何用于网络故障排查_.md) |
| 012-009-007 | 常用网络故障排查工具如何组合成一条完整排障链路？ | 进阶 | 网络, 故障, 排查 | [原题](./012-Network/009-系统网络配置_工具与故障排查/007-常用网络故障排查工具如何组合成一条完整排障链路_.md) |

## 013 Nginx

### 基础定位与选型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-001-001 | Nginx 在生产架构里解决什么问题，边界在哪里？ | 进阶 | Nginx, 架构 | [原题](./013-Nginx/001-基础定位与选型/001-Nginx_在生产架构里解决什么问题_边界在哪里_.md) |
| 013-001-002 | Nginx、Apache 和 Tomcat 在架构选型上怎么区分？ | 基础 | Nginx, Apache, Tomcat, 架构 | [原题](./013-Nginx/001-基础定位与选型/002-Nginx_Apache_和_Tomcat_在架构选型上怎么区分_.md) |

### 架构模型与请求生命周期

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-002-001 | Nginx 为什么能抗高并发，和 C10K 问题有什么关系？ | 进阶 | Nginx, C10K | [原题](./013-Nginx/002-架构模型与请求生命周期/001-Nginx_为什么能抗高并发_和_C10K_问题有什么关系_.md) |
| 013-002-003 | Nginx 为什么采用多进程模型，而不是每连接一个线程？ | 进阶 | Nginx | [原题](./013-Nginx/002-架构模型与请求生命周期/003-Nginx_为什么采用多进程模型_而不是每连接一个线程_.md) |

### 配置结构与基础站点

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-003-003 | 如何用 include 管理多虚拟主机配置？ | 进阶 | Nginx, include | [原题](./013-Nginx/003-配置结构与基础站点/003-如何用_include_管理多虚拟主机配置_.md) |
| 013-003-005 | 如何阻断未定义域名或直接 IP 访问？ | 进阶 | Nginx, IP | [原题](./013-Nginx/003-配置结构与基础站点/005-如何阻断未定义域名或直接_IP_访问_.md) |
| 013-003-007 | root 和 alias 有什么区别，静态资源如何正确配置？ | 进阶 | Nginx, root, alias | [原题](./013-Nginx/003-配置结构与基础站点/007-root_和_alias_有什么区别_静态资源如何正确配置_.md) |
| 013-003-008 | try_files 如何做静态文件和应用路由回退？ | 进阶 | Nginx, try_files | [原题](./013-Nginx/003-配置结构与基础站点/008-try_files_如何做静态文件和应用路由回退_.md) |
| 013-003-011 | Nginx 常用变量怎么用，如何在日志或配置里取值？ | 进阶 | Nginx, 日志 | [原题](./013-Nginx/003-配置结构与基础站点/011-Nginx_常用变量怎么用_如何在日志或配置里取值_.md) |
| 013-003-013 | Nginx 如何按语言做内容分发或国际化入口？ | 进阶 | Nginx | [原题](./013-Nginx/003-配置结构与基础站点/013-Nginx_如何按语言做内容分发或国际化入口_.md) |

### 反向代理与协议转发

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-004-002 | proxy_pass 怎么配置，后面加斜杠和不加斜杠有什么区别？ | 基础 | Nginx, proxy_pass | [原题](./013-Nginx/004-反向代理与协议转发/002-proxy_pass_怎么配置_后面加斜杠和不加斜杠有什么区别_.md) |
| 013-004-003 | 反向代理时如何正确透传客户端信息和自定义 Header？ | 进阶 | Nginx, Header | [原题](./013-Nginx/004-反向代理与协议转发/003-反向代理时如何正确透传客户端信息和自定义_Header_.md) |
| 013-004-004 | 如何通过 Nginx 处理前端跨域和预检请求？ | 进阶 | Nginx | [原题](./013-Nginx/004-反向代理与协议转发/004-如何通过_Nginx_处理前端跨域和预检请求_.md) |
| 013-004-009 | Nginx 支持哪些协议，HTTP/2 如何与代理协同？ | 进阶 | Nginx, HTTP | [原题](./013-Nginx/004-反向代理与协议转发/009-Nginx_支持哪些协议_HTTP_2_如何与代理协同_.md) |

### 负载均衡与高可用

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-005-005 | Nginx 如何发现和处理后端服务故障？ | 进阶 | Nginx, 故障 | [原题](./013-Nginx/005-负载均衡与高可用/005-Nginx_如何发现和处理后端服务故障_.md) |
| 013-005-006 | Nginx stream 如何做四层代理，和七层代理有什么区别？ | 进阶 | Nginx, stream | [原题](./013-Nginx/005-负载均衡与高可用/006-Nginx_stream_如何做四层代理_和七层代理有什么区别_.md) |
| 013-005-007 | Nginx 和 LVS 在负载均衡架构里怎么分工？ | 基础 | Nginx, LVS, 架构 | [原题](./013-Nginx/005-负载均衡与高可用/007-Nginx_和_LVS_在负载均衡架构里怎么分工_.md) |
| 013-005-008 | Nginx 服务高可用应该怎么设计？ | 高级 | Nginx, 高可用 | [原题](./013-Nginx/005-负载均衡与高可用/008-Nginx_服务高可用应该怎么设计_.md) |

### 缓存 压缩与内容分发

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-006-001 | Nginx 如何配置静态文件缓存和过期策略？ | 进阶 | Nginx, 缓存 | [原题](./013-Nginx/006-缓存_压缩与内容分发/001-Nginx_如何配置静态文件缓存和过期策略_.md) |
| 013-006-002 | proxy_cache 和 fastcgi_cache 分别怎么用，风险是什么？ | 基础 | Nginx, proxy_cache, fastcgi_cache | [原题](./013-Nginx/006-缓存_压缩与内容分发/002-proxy_cache_和_fastcgi_cache_分别怎么用_风险是什么_.md) |
| 013-006-003 | Nginx gzip 如何启用，哪些参数最关键？ | 进阶 | Nginx, gzip | [原题](./013-Nginx/006-缓存_压缩与内容分发/003-Nginx_gzip_如何启用_哪些参数最关键_.md) |

### 安全访问控制与限流

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-007-002 | 如何禁止敏感目录访问并配置防盗链？ | 进阶 | Nginx | [原题](./013-Nginx/007-安全访问控制与限流/002-如何禁止敏感目录访问并配置防盗链_.md) |
| 013-007-006 | 如何限制每个 IP 的并发连接数？ | 进阶 | Nginx, IP | [原题](./013-Nginx/007-安全访问控制与限流/006-如何限制每个_IP_的并发连接数_.md) |
| 013-007-007 | Nginx 限流底层机制和常见算法怎么理解？ | 进阶 | Nginx | [原题](./013-Nginx/007-安全访问控制与限流/007-Nginx_限流底层机制和常见算法怎么理解_.md) |
| 013-007-008 | Nginx 如何配置 HTTPS，生产要关注哪些安全项？ | 进阶 | Nginx, HTTPS, 安全 | [原题](./013-Nginx/007-安全访问控制与限流/008-Nginx_如何配置_HTTPS_生产要关注哪些安全项_.md) |

### 性能调优与容量优化

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-008-003 | Nginx 性能优化应该按什么方法论推进？ | 进阶 | Nginx, 性能 | [原题](./013-Nginx/008-性能调优与容量优化/003-Nginx_性能优化应该按什么方法论推进_.md) |
| 013-008-004 | 哪些 Linux 内核参数会影响 Nginx 容量？ | 基础 | Nginx, Linux, 容量 | [原题](./013-Nginx/008-性能调优与容量优化/004-哪些_Linux_内核参数会影响_Nginx_容量_.md) |
| 013-008-005 | Nginx FastCGI 参数如何优化，PHP-FPM 场景要看什么？ | 进阶 | Nginx, FastCGI, PHP-FPM | [原题](./013-Nginx/008-性能调优与容量优化/005-Nginx_FastCGI_参数如何优化_PHP-FPM_场景要看什么_.md) |

### 日志 监控与故障排查

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-009-001 | Nginx access_log 和 error_log 如何配置才利于排障？ | 进阶 | Nginx, access_log, error_log | [原题](./013-Nginx/009-日志_监控与故障排查/001-Nginx_access_log_和_error_log_如何配置才利于排障_.md) |
| 013-009-004 | 如何统计热点页面和响应内容总大小？ | 进阶 | Nginx | [原题](./013-Nginx/009-日志_监控与故障排查/004-如何统计热点页面和响应内容总大小_.md) |
| 013-009-008 | Nginx 502 Bad Gateway 常见原因和排查步骤是什么？ | 进阶 | Nginx, Bad, Gateway, 排查 | [原题](./013-Nginx/009-日志_监控与故障排查/008-Nginx_502_Bad_Gateway_常见原因和排查步骤是什么_.md) |
| 013-009-009 | Nginx 499 状态码常见原因是什么，怎么排查？ | 进阶 | Nginx, 排查 | [原题](./013-Nginx/009-日志_监控与故障排查/009-Nginx_499_状态码常见原因是什么_怎么排查_.md) |
| 013-009-011 | Nginx error_page 如何定义错误页和替换错误码？ | 进阶 | Nginx, error_page | [原题](./013-Nginx/009-日志_监控与故障排查/011-Nginx_error_page_如何定义错误页和替换错误码_.md) |

### 模块扩展与 OpenResty

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 013-010-002 | Nginx 如何新增模块，静态编译和动态加载有什么区别？ | 进阶 | Nginx | [原题](./013-Nginx/010-模块扩展与_OpenResty/002-Nginx_如何新增模块_静态编译和动态加载有什么区别_.md) |

## 014 综合

### Windows 与跨平台系统运维

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 014-001-005 | Windows 磁盘分区、清理和系统优化如何做才不影响业务？ | 进阶 | 综合, Windows | [原题](./014-Other/001-Windows_与跨平台系统运维/005-Windows_磁盘分区_清理和系统优化如何做才不影响业务_.md) |
| 014-001-008 | Windows 设备驱动程序如何安装、更新、回滚和控制变更风险？ | 进阶 | 综合, Windows, 回滚 | [原题](./014-Other/001-Windows_与跨平台系统运维/008-Windows_设备驱动程序如何安装_更新_回滚和控制变更风.md) |
| 014-001-009 | Windows 计划任务如何可靠运行脚本，并排查没有执行的问题？ | 进阶 | 综合, Windows, 排查 | [原题](./014-Other/001-Windows_与跨平台系统运维/009-Windows_计划任务如何可靠运行脚本_并排查没有执行的问.md) |
| 014-001-010 | 如何用事件查看器串起一次 Windows 常见故障排查？ | 进阶 | 综合, Windows, 故障, 排查 | [原题](./014-Other/001-Windows_与跨平台系统运维/010-如何用事件查看器串起一次_Windows_常见故障排查_.md) |

### Python 运维脚本与自动化开发

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 014-002-002 | Python 做文件复制、移动和批量重命名时，如何设计 dry-run、日志和回滚？ | 进阶 | 综合, Python, dry-run, 日志, 回滚 | [原题](./014-Other/002-Python_运维脚本与自动化开发/002-Python_做文件复制_移动和批量重命名时_如何设计_dry-run.md) |
| 014-002-006 | argparse 如何把运维脚本做成可维护的命令行工具？ | 进阶 | 综合, argparse | [原题](./014-Other/002-Python_运维脚本与自动化开发/006-argparse_如何把运维脚本做成可维护的命令行工具_.md) |
| 014-002-008 | Python 读写 JSON 配置或接口数据时，如何处理格式、编码和兼容性？ | 进阶 | 综合, Python, JSON | [原题](./014-Other/002-Python_运维脚本与自动化开发/008-Python_读写_JSON_配置或接口数据时_如何处理格式_编码和.md) |
| 014-002-010 | 如何用 Python 设计一个可恢复、可校验的增量备份脚本？ | 进阶 | 综合, Python, 恢复, 备份 | [原题](./014-Other/002-Python_运维脚本与自动化开发/010-如何用_Python_设计一个可恢复_可校验的增量备份脚本_.md) |
| 014-002-011 | Python 简单 HTTP 服务器适合哪些调试场景，为什么不能直接当生产服务？ | 进阶 | 综合, Python, HTTP | [原题](./014-Other/002-Python_运维脚本与自动化开发/011-Python_简单_HTTP_服务器适合哪些调试场景_为什么不能直.md) |

### Puppet 与 Chef 配置管理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 014-003-007 | Chef Cookbook、Recipe、Resource 和 Provider 分别是什么，如何保证幂等？ | 进阶 | 综合, Chef, Cookbook, Recipe, Resource, Provider | [原题](./014-Other/003-Puppet_与_Chef_配置管理/007-Chef_Cookbook_Recipe_Resource_和_Provider_分别是什么_如何保证.md) |
| 014-003-008 | Chef Node 和 Environment 如何表达节点差异、版本约束和环境隔离？ | 进阶 | 综合, Chef, Node, Environment | [原题](./014-Other/003-Puppet_与_Chef_配置管理/008-Chef_Node_和_Environment_如何表达节点差异_版本约束和环境.md) |
| 014-003-009 | 如何用 Chef 实现一次可验证、可回滚的应用自动化部署？ | 进阶 | 综合, Chef, 回滚, 自动化 | [原题](./014-Other/003-Puppet_与_Chef_配置管理/009-如何用_Chef_实现一次可验证_可回滚的应用自动化部署.md) |

### MongoDB 与 NoSQL 运维基础

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 014-004-004 | MongoDB 分片机制如何工作，分片键选择和扩容风险有哪些？ | 进阶 | 综合, MongoDB, 扩容 | [原题](./014-Other/004-MongoDB_与_NoSQL_运维基础/004-MongoDB_分片机制如何工作_分片键选择和扩容风险有哪些.md) |

### 运维价值 成长与面试表达

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 014-005-001 | 面试中如何表达当前业务规模和个人负责边界，既具体又不夸大？ | 进阶 | 综合 | [原题](./014-Other/005-运维价值_成长与面试表达/001-面试中如何表达当前业务规模和个人负责边界_既具体.md) |
| 014-005-003 | 如何讲一个有意义的运维工作案例，并体现对公司的真实价值？ | 进阶 | 综合 | [原题](./014-Other/005-运维价值_成长与面试表达/003-如何讲一个有意义的运维工作案例_并体现对公司的真.md) |

## 015 Process

### 运维流程治理与协作体系

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-001-002 | 如何设计变更、发布和上线流程，避免一次发布拖垮服务？ | 进阶 | Process, 发布 | [原题](./015-Process/001-运维流程治理与协作体系/002-如何设计变更_发布和上线流程_避免一次发布拖垮服务.md) |
| 015-001-007 | 如何提升运维效率，同时控制自动化误操作和 Toil？ | 进阶 | Process, 自动化, Toil | [原题](./015-Process/001-运维流程治理与协作体系/007-如何提升运维效率_同时控制自动化误操作和_Toil_.md) |

### SRE 可靠性目标与效能治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-002-001 | SRE 和传统运维的核心差异是什么，如何落到工程实践？ | 进阶 | Process, SRE | [原题](./015-Process/002-SRE_可靠性目标与效能治理/001-SRE_和传统运维的核心差异是什么_如何落到工程实践_.md) |
| 015-002-002 | 如何设计 SLI/SLO/SLA，并用自动化率衡量运维成熟度？ | 进阶 | Process, SLI, SLO, SLA, 自动化 | [原题](./015-Process/002-SRE_可靠性目标与效能治理/002-如何设计_SLI_SLO_SLA_并用自动化率衡量运维成熟度_.md) |

### 故障 事件与韧性恢复

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-003-001 | 生产故障从发现到复盘，完整处理链路应该怎么讲？ | 进阶 | Process, 故障 | [原题](./015-Process/003-故障_事件与韧性恢复/001-生产故障从发现到复盘_完整处理链路应该怎么讲_.md) |
| 015-003-002 | 人为误操作造成故障时，如何止损、恢复和预防复发？ | 进阶 | Process, 故障, 恢复 | [原题](./015-Process/003-故障_事件与韧性恢复/002-人为误操作造成故障时_如何止损_恢复和预防复发_.md) |
| 015-003-004 | 应急响应和备份恢复如何一起保障 RTO/RPO？ | 进阶 | Process, 备份, 恢复, RTO, RPO | [原题](./015-Process/003-故障_事件与韧性恢复/004-应急响应和备份恢复如何一起保障_RTO_RPO_.md) |

### 安全治理与 DevSecOps 风险管理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-004-004 | 如何把安全情报转成可执行的安全架构基线？ | 进阶 | Process, 安全, 架构 | [原题](./015-Process/004-安全治理与_DevSecOps_风险管理/004-如何把安全情报转成可执行的安全架构基线_.md) |
| 015-004-005 | 自动处置如何按爆炸半径分级，并把审批、试点和停止线绑定到动作？ | 高级 | Process | [原题](./015-Process/004-安全治理与_DevSecOps_风险管理/005-自动处置如何按爆炸半径分级_并把审批_试点和停止线.md) |

### 身份访问 凭证与会话安全

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-005-002 | 认证、授权和认证因素应该如何区分并落到系统设计？ | 进阶 | Process | [原题](./015-Process/005-身份访问_凭证与会话安全/002-认证_授权和认证因素应该如何区分并落到系统设计_.md) |
| 015-005-006 | 敏感信息、密码攻击和加盐哈希应如何统一治理？ | 进阶 | Process | [原题](./015-Process/005-身份访问_凭证与会话安全/006-敏感信息_密码攻击和加盐哈希应如何统一治理_.md) |
| 015-005-007 | Cookie 会话认证为什么是有状态机制，生产中如何保护？ | 进阶 | Process, Cookie | [原题](./015-Process/005-身份访问_凭证与会话安全/007-Cookie_会话认证为什么是有状态机制_生产中如何保护_.md) |

### 密码学 PKI 与传输安全

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-006-005 | SSH 用非对称机制做服务器身份验证和用户公钥认证，用协商出的对称密钥加密会话数据，哈希用于完整性、签名和密钥派生。 | 进阶 | Process, SSH | [原题](./015-Process/006-密码学_PKI_与传输安全/005-SSH_用非对称机制做服务器身份验证和用户公钥认证_用.md) |
| 015-006-006 | TLS 终止把解密放在网关，SNI 让同一 IP 能按域名选择证书。设计时要同时考虑后端链路加密、证书轮换、真实客户端 IP 和 reload 风险。 | 基础 | Process, TLS, SNI, IP, reload | [原题](./015-Process/006-密码学_PKI_与传输安全/006-TLS_终止把解密放在网关_SNI_让同一_IP_能按域名选择证.md) |

### Web 网络攻击与隔离架构

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-007-004 | 格式化字符串和缓冲区溢出漏洞为什么危险？ | 进阶 | Process | [原题](./015-Process/007-Web_网络攻击与隔离架构/004-格式化字符串和缓冲区溢出漏洞为什么危险_.md) |
| 015-007-006 | 缓存投毒、缓存 DoS 和 Web 缓存欺骗如何治理？ | 进阶 | Process, 缓存, DoS, Web | [原题](./015-Process/007-Web_网络攻击与隔离架构/006-缓存投毒_缓存_DoS_和_Web_缓存欺骗如何治理_.md) |
| 015-007-007 | 防火墙和 DMZ 如何构建边界隔离，而不是制造安全幻觉？ | 进阶 | Process, DMZ, 安全 | [原题](./015-Process/007-Web_网络攻击与隔离架构/007-防火墙和_DMZ_如何构建边界隔离_而不是制造安全幻觉_.md) |
| 015-007-008 | DDoS 和端口洪水应该如何分层防护和应急？ | 进阶 | Process, DDoS | [原题](./015-Process/007-Web_网络攻击与隔离架构/008-DDoS_和端口洪水应该如何分层防护和应急_.md) |
| 015-007-011 | TCP/UDP 风险、VLAN 和气隙网络如何看待边界隔离？ | 进阶 | Process, TCP, UDP, VLAN, 网络 | [原题](./015-Process/007-Web_网络攻击与隔离架构/011-TCP_UDP_风险_VLAN_和气隙网络如何看待边界隔离_.md) |

### 软件供应链与依赖安全

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-008-001 | 软件供应链治理为什么是稳定交付的一部分？ | 进阶 | Process | [原题](./015-Process/008-软件供应链与依赖安全/001-软件供应链治理为什么是稳定交付的一部分_.md) |
| 015-008-002 | 第三方包和开源依赖如何被攻击者利用？ | 进阶 | Process | [原题](./015-Process/008-软件供应链与依赖安全/002-第三方包和开源依赖如何被攻击者利用_.md) |

### 微分割与零信任网络落地

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-009-004 | Consul Connect 如何用服务身份、mTLS 和 intentions 实现服务间授权？ | 高级 | Process, Consul, Connect, mTLS, intentions | [原题](./015-Process/009-微分割与零信任网络落地/004-Consul_Connect_如何用服务身份_mTLS_和_intentions_实现服务间.md) |

### 软件开发方法 设计原则与评审

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-010-004 | SOLID、YAGNI 和 DRY 如何避免运维平台过度设计？ | 进阶 | Process, SOLID, YAGNI, DRY | [原题](./015-Process/010-软件开发方法_设计原则与评审/004-SOLID_YAGNI_和_DRY_如何避免运维平台过度设计_.md) |
| 015-010-006 | 设计模式如何解决真实工程问题，而不是只背名字？ | 进阶 | Process | [原题](./015-Process/010-软件开发方法_设计原则与评审/006-设计模式如何解决真实工程问题_而不是只背名字_.md) |

### 编程语言基础 算法与数据结构

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 015-011-005 | 二分搜索为什么要求有序数据，边界条件怎么处理？ | 进阶 | Process | [原题](./015-Process/011-编程语言基础_算法与数据结构/005-二分搜索为什么要求有序数据_边界条件怎么处理_.md) |
| 015-011-007 | 最基础的循环输出题如何体现边界意识？ | 进阶 | Process | [原题](./015-Process/011-编程语言基础_算法与数据结构/007-最基础的循环输出题如何体现边界意识_.md) |
| 015-011-008 | 常见数据结构操作复杂度如何影响日志和资产处理程序？ | 进阶 | Process, 日志 | [原题](./015-Process/011-编程语言基础_算法与数据结构/008-常见数据结构操作复杂度如何影响日志和资产处理程序.md) |
| 015-011-012 | 三数之和如何用排序和双指针写到可面试水平？ | 进阶 | Process | [原题](./015-Process/011-编程语言基础_算法与数据结构/012-三数之和如何用排序和双指针写到可面试水平_.md) |

## 016 Prometheus

### 可观测性 APM 与监控对象

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-001-002 | 设计监控时如何选择输出形式、监控对象和关键指标？ | 进阶 | Prometheus, 监控 | [原题](./016-Prometheus/001-可观测性_APM_与监控对象/002-设计监控时如何选择输出形式_监控对象和关键指标_.md) |
| 016-001-004 | APM 和基础监控有什么区别，通常采集哪些数据？ | 基础 | Prometheus, APM, 监控 | [原题](./016-Prometheus/001-可观测性_APM_与监控对象/004-APM_和基础监控有什么区别_通常采集哪些数据_.md) |
| 016-001-006 | Pod WSS/RSS、kubectl top 和 Linux free 的内存口径为什么会不一致？ | 进阶 | Prometheus, Pod, WSS, RSS, kubectl, top | [原题](./016-Prometheus/001-可观测性_APM_与监控对象/006-Pod_WSS_RSS_kubectl_top_和_Linux_free_的内存口径为什么会不一.md) |
| 016-001-007 | 指标缺失、延迟与重复如何影响 AIOps 判断，信号质量应怎样建模？ | 高级 | Prometheus, 延迟, AIOps | [原题](./016-Prometheus/001-可观测性_APM_与监控对象/007-指标缺失_延迟与重复如何影响_AIOps_判断_信号质量应怎.md) |

### Prometheus 架构 核心组件与采集模型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-002-001 | Prometheus 适合解决什么问题，生产使用有哪些最佳实践？ | 进阶 | Prometheus | [原题](./016-Prometheus/002-Prometheus_架构_核心组件与采集模型/001-Prometheus_适合解决什么问题_生产使用有哪些最佳实践_.md) |
| 016-002-002 | Prometheus 架构中各组件如何分工，数据如何流转？ | 进阶 | Prometheus, 架构 | [原题](./016-Prometheus/002-Prometheus_架构_核心组件与采集模型/002-Prometheus_架构中各组件如何分工_数据如何流转_.md) |
| 016-002-003 | Prometheus 从发现目标到告警通知的工作流程是什么？ | 基础 | Prometheus, 告警 | [原题](./016-Prometheus/002-Prometheus_架构_核心组件与采集模型/003-Prometheus_从发现目标到告警通知的工作流程是什么_.md) |
| 016-002-006 | Pushgateway 解决什么问题，为什么不能滥用？ | 进阶 | Prometheus, Pushgateway | [原题](./016-Prometheus/002-Prometheus_架构_核心组件与采集模型/006-Pushgateway_解决什么问题_为什么不能滥用_.md) |

### 指标类型 标签治理与 PromQL

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-003-002 | PromQL 常用函数有哪些，生产查询时怎么分类使用？ | 进阶 | Prometheus, PromQL | [原题](./016-Prometheus/003-指标类型_标签治理与_PromQL/002-PromQL_常用函数有哪些_生产查询时怎么分类使用_.md) |
| 016-003-003 | PromQL 中如何计算窗口请求总量、速率和 CPU 使用率？ | 进阶 | Prometheus, PromQL, CPU | [原题](./016-Prometheus/003-指标类型_标签治理与_PromQL/003-PromQL_中如何计算窗口请求总量_速率和_CPU_使用率_.md) |
| 016-003-005 | 如何查询 Prometheus 标签值，并把它用于 Grafana 变量和元数据探索？ | 进阶 | Prometheus, Grafana | [原题](./016-Prometheus/003-指标类型_标签治理与_PromQL/005-如何查询_Prometheus_标签值_并把它用于_Grafana_变量和元.md) |
| 016-003-006 | 什么时候使用 relabel_configs，和 metric_relabel_configs 有什么区别？ | 基础 | Prometheus, relabel_configs, metric_relabel_configs | [原题](./016-Prometheus/003-指标类型_标签治理与_PromQL/006-什么时候使用_relabel_configs_和_metric_relabel_configs_有什么.md) |

### 服务发现 Exporter 与接入实践

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-004-002 | Exporter 是什么，常见 Exporter 如何选型和使用？ | 进阶 | Prometheus, Exporter | [原题](./016-Prometheus/004-服务发现_Exporter_与接入实践/002-Exporter_是什么_常见_Exporter_如何选型和使用_.md) |
| 016-004-003 | 自研 Exporter 时应该如何设计指标、采集器和运行方式？ | 进阶 | Prometheus, Exporter | [原题](./016-Prometheus/004-服务发现_Exporter_与接入实践/003-自研_Exporter_时应该如何设计指标_采集器和运行方式_.md) |
| 016-004-005 | 新增 100 台服务器时，Prometheus 如何实现自动化监控接入？ | 进阶 | Prometheus, 自动化, 监控 | [原题](./016-Prometheus/004-服务发现_Exporter_与接入实践/005-新增_100_台服务器时_Prometheus_如何实现自动化监控接入.md) |
| 016-004-007 | Prometheus Operator 如何管理 targets 和告警规则？ | 进阶 | Prometheus, Operator, targets, 告警 | [原题](./016-Prometheus/004-服务发现_Exporter_与接入实践/007-Prometheus_Operator_如何管理_targets_和告警规则_.md) |
| 016-004-008 | Target down 或 Exporter 停止工作时如何排查和监控？ | 进阶 | Prometheus, Target, down, Exporter, 排查, 监控 | [原题](./016-Prometheus/004-服务发现_Exporter_与接入实践/008-Target_down_或_Exporter_停止工作时如何排查和监控_.md) |

### 告警规则 Alertmanager 与告警体系

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-005-001 | Prometheus Alert 是如何定义、评估和发送的？ | 进阶 | Prometheus, Alert | [原题](./016-Prometheus/005-告警规则_Alertmanager_与告警体系/001-Prometheus_Alert_是如何定义_评估和发送的_.md) |
| 016-005-002 | Prometheus 告警从异常发生到收到通知的延迟来自哪里，如何缩短？ | 进阶 | Prometheus, 告警, 延迟 | [原题](./016-Prometheus/005-告警规则_Alertmanager_与告警体系/002-Prometheus_告警从异常发生到收到通知的延迟来自哪里_如.md) |
| 016-005-003 | Alertmanager 如何通过分组、去重、静默和抑制减少告警噪声？ | 进阶 | Prometheus, Alertmanager, 告警 | [原题](./016-Prometheus/005-告警规则_Alertmanager_与告警体系/003-Alertmanager_如何通过分组_去重_静默和抑制减少告警噪声.md) |
| 016-005-004 | Alertmanager 高可用和告警链路 HA 应该怎么设计？ | 高级 | Prometheus, Alertmanager, 高可用, 告警, HA | [原题](./016-Prometheus/005-告警规则_Alertmanager_与告警体系/004-Alertmanager_高可用和告警链路_HA_应该怎么设计_.md) |
| 016-005-007 | 一个成熟的 Prometheus 告警监控体系应该如何设计？ | 进阶 | Prometheus, 告警, 监控 | [原题](./016-Prometheus/005-告警规则_Alertmanager_与告警体系/007-一个成熟的_Prometheus_告警监控体系应该如何设计_.md) |

### 存储 容量 性能与查询排障

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-006-001 | Prometheus 本地 TSDB 的写入、Block、WAL 和保留机制是什么？ | 进阶 | Prometheus, TSDB, Block, WAL | [原题](./016-Prometheus/006-存储_容量_性能与查询排障/001-Prometheus_本地_TSDB_的写入_Block_WAL_和保留机制是什么_.md) |
| 016-006-002 | Prometheus 数据压缩和持久化大致如何实现？ | 进阶 | Prometheus | [原题](./016-Prometheus/006-存储_容量_性能与查询排障/002-Prometheus_数据压缩和持久化大致如何实现_.md) |
| 016-006-005 | 大规模 Prometheus 环境如何优化采集、查询和规则性能？ | 进阶 | Prometheus, 性能 | [原题](./016-Prometheus/006-存储_容量_性能与查询排障/005-大规模_Prometheus_环境如何优化采集_查询和规则性能_.md) |
| 016-006-007 | 如何评估 Prometheus 集群的容量和资源需求？ | 进阶 | Prometheus, 容量 | [原题](./016-Prometheus/006-存储_容量_性能与查询排障/007-如何评估_Prometheus_集群的容量和资源需求_.md) |

### HA 远程存储与 Thanos VictoriaMetrics

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-007-002 | Thanos 架构中 Sidecar、Querier、Store、Compactor、Ruler 等组件如何分工？ | 进阶 | Prometheus, Thanos, 架构, Sidecar, Querier, Store | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/002-Thanos_架构中_Sidecar_Querier_Store_Compactor_Ruler_等组件如何.md) |
| 016-007-006 | VictoriaMetrics 如何实现高可用和大规模指标存储？ | 高级 | Prometheus, VictoriaMetrics, 高可用, 存储 | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/006-VictoriaMetrics_如何实现高可用和大规模指标存储_.md) |
| 016-007-007 | Thanos 和 VictoriaMetrics 在架构、成本和运维上如何比较？ | 进阶 | Prometheus, Thanos, VictoriaMetrics, 架构 | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/007-Thanos_和_VictoriaMetrics_在架构_成本和运维上如何比较_.md) |
| 016-007-008 | VictoriaMetrics 备份与恢复如何保证一致性，并验证数据可查询？ | 高级 | Prometheus, VictoriaMetrics, 备份, 恢复 | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/008-VictoriaMetrics_备份与恢复如何保证一致性_并验证数据可.md) |
| 016-007-009 | vmauth 如何实现多租户路由、鉴权和限流，如何防止租户串读？ | 高级 | Prometheus, vmauth | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/009-vmauth_如何实现多租户路由_鉴权和限流_如何防止租户串.md) |
| 016-007-010 | vmagent 如何用持久队列和 relabeling 保护远程写入链路？ | 高级 | Prometheus, vmagent, relabeling | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/010-vmagent_如何用持久队列和_relabeling_保护远程写入链路_.md) |
| 016-007-011 | VictoriaMetrics 高基数如何定位、限制并避免误伤关键指标？ | 高级 | Prometheus, VictoriaMetrics | [原题](./016-Prometheus/007-HA_远程存储与_Thanos_VictoriaMetrics/011-VictoriaMetrics_高基数如何定位_限制并避免误伤关键指标.md) |

### Grafana 配置 数据源 仪表板与组织协作

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-008-002 | Grafana 默认端口是什么，如何配置 HTTPS 和安全访问？ | 进阶 | Prometheus, Grafana, HTTPS, 安全 | [原题](./016-Prometheus/008-Grafana_配置_数据源_仪表板与组织协作/002-Grafana_默认端口是什么_如何配置_HTTPS_和安全访问_.md) |
| 016-008-004 | Grafana 数据源是什么，如何用 Prometheus 构建可视化看板？ | 进阶 | Prometheus, Grafana | [原题](./016-Prometheus/008-Grafana_配置_数据源_仪表板与组织协作/004-Grafana_数据源是什么_如何用_Prometheus_构建可视化看板_.md) |
| 016-008-005 | Grafana 默认配置和自定义配置如何生效，容器化部署要注意什么？ | 进阶 | Prometheus, Grafana | [原题](./016-Prometheus/008-Grafana_配置_数据源_仪表板与组织协作/005-Grafana_默认配置和自定义配置如何生效_容器化部署要注.md) |
| 016-008-007 | Grafana 仪表板如何导入，Dashboard JSON 中哪些字段需要关注？ | 进阶 | Prometheus, Grafana, Dashboard, JSON | [原题](./016-Prometheus/008-Grafana_配置_数据源_仪表板与组织协作/007-Grafana_仪表板如何导入_Dashboard_JSON_中哪些字段需要关注.md) |
| 016-008-009 | Grafana 中如何组织团队、用户、文件夹和仪表板权限？ | 进阶 | Prometheus, Grafana | [原题](./016-Prometheus/008-Grafana_配置_数据源_仪表板与组织协作/009-Grafana_中如何组织团队_用户_文件夹和仪表板权限_.md) |
| 016-008-010 | Grafana 图表不显示数据时如何排查？ | 进阶 | Prometheus, Grafana, 排查 | [原题](./016-Prometheus/008-Grafana_配置_数据源_仪表板与组织协作/010-Grafana_图表不显示数据时如何排查_.md) |

### Nagios SNMP 与传统监控实践

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 016-009-001 | Nagios 的基本架构和监控机制是什么，和 Prometheus 有什么差异？ | 进阶 | Prometheus, Nagios, 架构, 监控 | [原题](./016-Prometheus/009-Nagios_SNMP_与传统监控实践/001-Nagios_的基本架构和监控机制是什么_和_Prometheus_有什么.md) |
| 016-009-002 | Nagios 中如何监控一个自定义服务？ | 进阶 | Prometheus, Nagios, 监控 | [原题](./016-Prometheus/009-Nagios_SNMP_与传统监控实践/002-Nagios_中如何监控一个自定义服务_.md) |
| 016-009-005 | Nagios 如何通过 SNMP 监控网络设备或系统指标？ | 进阶 | Prometheus, Nagios, SNMP, 监控, 网络 | [原题](./016-Prometheus/009-Nagios_SNMP_与传统监控实践/005-Nagios_如何通过_SNMP_监控网络设备或系统指标_.md) |

## 017 Python

### Python 对象模型与核心数据结构

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-001-001 | Python 的对象模型和引用语义在运维脚本里为什么重要？ | 进阶 | Python | [原题](./017-Python/001-Python_对象模型与核心数据结构/001-Python_的对象模型和引用语义在运维脚本里为什么重要.md) |
| 017-001-005 | Set 的去重、哈希约束和主机清单场景怎么回答？ | 进阶 | Python, Set | [原题](./017-Python/001-Python_对象模型与核心数据结构/005-Set_的去重_哈希约束和主机清单场景怎么回答_.md) |

### 函数式语法 作用域与流式处理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-002-001 | `*args`、`**kwargs` 在通用脚本封装里怎么设计？ | 基础 | Python, args, kwargs | [原题](./017-Python/002-函数式语法_作用域与流式处理/001-__args_____kwargs__在通用脚本封装里怎么设计_.md) |
| 017-002-006 | 迭代器、生成器和惰性处理有什么生产价值？ | 进阶 | Python | [原题](./017-Python/002-函数式语法_作用域与流式处理/006-迭代器_生成器和惰性处理有什么生产价值_.md) |
| 017-002-007 | GB 级日志文件如何流式读取并控制内存？ | 进阶 | Python, GB, 日志 | [原题](./017-Python/002-函数式语法_作用域与流式处理/007-GB_级日志文件如何流式读取并控制内存_.md) |

### 面向对象 资源管理与运行时机制

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-003-004 | `hasattr()`、`getattr()` 如何实现反射和动态调度？ | 进阶 | Python, hasattr, getattr, 调度 | [原题](./017-Python/003-面向对象_资源管理与运行时机制/004-_hasattr_____getattr____如何实现反射和动态调度_.md) |
| 017-003-005 | `super()`、MRO 和多继承协作机制怎么解释？ | 进阶 | Python, super, MRO | [原题](./017-Python/003-面向对象_资源管理与运行时机制/005-_super____MRO_和多继承协作机制怎么解释_.md) |
| 017-003-008 | Python 垃圾回收和内存管理如何支撑泄漏排查？ | 进阶 | Python, 排查 | [原题](./017-Python/003-面向对象_资源管理与运行时机制/008-Python_垃圾回收和内存管理如何支撑泄漏排查_.md) |

### 运维自动化与系统交互脚本

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-004-002 | 本地 Shell 和 100 台服务器批量执行怎么设计才可靠？ | 基础 | Python, Shell | [原题](./017-Python/004-运维自动化与系统交互脚本/002-本地_Shell_和_100_台服务器批量执行怎么设计才可靠_.md) |
| 017-004-007 | 运维自动化脚本常用模块如何按能力边界选型？ | 进阶 | Python, 自动化 | [原题](./017-Python/004-运维自动化与系统交互脚本/007-运维自动化脚本常用模块如何按能力边界选型_.md) |
| 017-004-008 | 如何统计 Nginx 日志 Top IP 并兼顾大文件性能？ | 进阶 | Python, Nginx, 日志, Top, IP, 性能 | [原题](./017-Python/004-运维自动化与系统交互脚本/008-如何统计_Nginx_日志_Top_IP_并兼顾大文件性能_.md) |
| 017-004-009 | 如何用 Python 采集 CPU、内存、磁盘和网络指标？ | 进阶 | Python, CPU, 网络 | [原题](./017-Python/004-运维自动化与系统交互脚本/009-如何用_Python_采集_CPU_内存_磁盘和网络指标_.md) |

### Web 平台 Django DRF 与工程规范

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-005-001 | Python Web 框架如何选型，Django MVT 架构怎么讲？ | 进阶 | Python, Web, Django, MVT, 架构 | [原题](./017-Python/005-Web_平台_Django_DRF_与工程规范/001-Python_Web_框架如何选型_Django_MVT_架构怎么讲_.md) |
| 017-005-006 | DRF 认证、权限和限流如何治理内部 API？ | 进阶 | Python, DRF, API | [原题](./017-Python/005-Web_平台_Django_DRF_与工程规范/006-DRF_认证_权限和限流如何治理内部_API_.md) |
| 017-005-007 | Celery 异步任务适合哪些运维平台场景？ | 进阶 | Python, Celery | [原题](./017-Python/005-Web_平台_Django_DRF_与工程规范/007-Celery_异步任务适合哪些运维平台场景_.md) |
| 017-005-008 | Django CSRF 防护原理和 API 边界怎么讲？ | 进阶 | Python, Django, CSRF, API | [原题](./017-Python/005-Web_平台_Django_DRF_与工程规范/008-Django_CSRF_防护原理和_API_边界怎么讲_.md) |

### 文本处理 配置管理与项目表达

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-006-003 | JSON/YAML 配置读取、校验和合并优先级怎么设计？ | 基础 | Python, JSON, YAML | [原题](./017-Python/006-文本处理_配置管理与项目表达/003-JSON_YAML_配置读取_校验和合并优先级怎么设计_.md) |

### 生产级脚本可靠性与测试

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 017-007-002 | 生产脚本日志应该如何设计才能排障？ | 进阶 | Python, 日志 | [原题](./017-Python/007-生产级脚本可靠性与测试/002-生产脚本日志应该如何设计才能排障_.md) |
| 017-007-004 | 定时任务、批处理和幂等自动化如何避免重复执行？ | 进阶 | Python, 自动化 | [原题](./017-Python/007-生产级脚本可靠性与测试/004-定时任务_批处理和幂等自动化如何避免重复执行_.md) |

## 018 Redis

### Redis 基础定位与数据模型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-001-001 | 生产环境 Redis 版本应该怎么选，升级前要评估什么？ | 进阶 | Redis | [原题](./018-Redis/001-Redis_基础定位与数据模型/001-生产环境_Redis_版本应该怎么选_升级前要评估什么_.md) |
| 018-001-002 | Redis 适合哪些业务场景，哪些边界不能忽略？ | 进阶 | Redis | [原题](./018-Redis/001-Redis_基础定位与数据模型/002-Redis_适合哪些业务场景_哪些边界不能忽略_.md) |

### 执行模型与性能机制

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-002-002 | Redis 为什么快，什么情况下会从快变慢？ | 进阶 | Redis | [原题](./018-Redis/002-执行模型与性能机制/002-Redis_为什么快_什么情况下会从快变慢_.md) |
| 018-002-003 | Redis 阻塞或卡顿时应该按什么链路排查？ | 进阶 | Redis, 排查 | [原题](./018-Redis/002-执行模型与性能机制/003-Redis_阻塞或卡顿时应该按什么链路排查_.md) |
| 018-002-005 | 生产环境 Redis 性能优化应该从哪些层面入手？ | 进阶 | Redis, 性能 | [原题](./018-Redis/002-执行模型与性能机制/005-生产环境_Redis_性能优化应该从哪些层面入手_.md) |

### 内存治理与持久化

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-003-001 | Redis 内存淘汰策略怎么选，如何保护容量边界？ | 进阶 | Redis, 容量 | [原题](./018-Redis/003-内存治理与持久化/001-Redis_内存淘汰策略怎么选_如何保护容量边界_.md) |
| 018-003-002 | Redis RDB 和 AOF 怎么取舍，生产持久化如何设计？ | 进阶 | Redis, RDB, AOF | [原题](./018-Redis/003-内存治理与持久化/002-Redis_RDB_和_AOF_怎么取舍_生产持久化如何设计_.md) |

### 复制 高可用与集群

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-004-002 | Redis 主从复制延迟过高怎么排查和治理？ | 进阶 | Redis, 延迟, 排查 | [原题](./018-Redis/004-复制_高可用与集群/002-Redis_主从复制延迟过高怎么排查和治理_.md) |
| 018-004-004 | Redis Sentinel 如何判断主库故障并完成切换？ | 进阶 | Redis, Sentinel, 故障 | [原题](./018-Redis/004-复制_高可用与集群/004-Redis_Sentinel_如何判断主库故障并完成切换_.md) |
| 018-004-006 | Redis Cluster 的 hash slot、重定向和故障转移怎么理解？ | 基础 | Redis, Cluster, hash, slot, 故障 | [原题](./018-Redis/004-复制_高可用与集群/006-Redis_Cluster_的_hash_slot_重定向和故障转移怎么理解_.md) |
| 018-004-007 | Redis Cluster 不可用时如何定位槽位、节点和客户端问题？ | 进阶 | Redis, Cluster | [原题](./018-Redis/004-复制_高可用与集群/007-Redis_Cluster_不可用时如何定位槽位_节点和客户端问题_.md) |

### 缓存异常与业务防护

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-005-001 | 缓存雪崩怎么产生，生产上如何做多层防护？ | 进阶 | Redis, 缓存 | [原题](./018-Redis/005-缓存异常与业务防护/001-缓存雪崩怎么产生_生产上如何做多层防护_.md) |
| 018-005-003 | 缓存击穿和热点 key 重建应该如何治理？ | 进阶 | Redis, 缓存, key | [原题](./018-Redis/005-缓存异常与业务防护/003-缓存击穿和热点_key_重建应该如何治理_.md) |

### 可观测性与安全

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-006-002 | Redis 如何做安全加固和访问控制？ | 进阶 | Redis, 安全 | [原题](./018-Redis/006-可观测性与安全/002-Redis_如何做安全加固和访问控制_.md) |

### Memcached 对比与运维

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 018-007-002 | Memcached 适合什么场景，限制在哪里？ | 进阶 | Redis, Memcached | [原题](./018-Redis/007-Memcached_对比与运维/002-Memcached_适合什么场景_限制在哪里_.md) |
| 018-007-003 | Memcached 的多线程、slab 和 LRU 工作机制怎么讲？ | 进阶 | Redis, Memcached, slab, LRU | [原题](./018-Redis/007-Memcached_对比与运维/003-Memcached_的多线程_slab_和_LRU_工作机制怎么讲_.md) |

## 019 Shell

### Shell 基础 边界与工程化

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-001-001 | 脚本第一行如何决定解释器，Bash 与 sh 的边界是什么？ | 进阶 | Shell, Bash, sh | [原题](./019-Shell/001-Shell_基础_边界与工程化/001-脚本第一行如何决定解释器_Bash_与_sh_的边界是什么_.md) |
| 019-001-005 | Shell 脚本如何调试、静态检查和自动化测试？ | 进阶 | Shell, 自动化 | [原题](./019-Shell/001-Shell_基础_边界与工程化/005-Shell_脚本如何调试_静态检查和自动化测试_.md) |
| 019-001-007 | 如何读取用户输入，并正确处理单引号、双引号和反引号？ | 进阶 | Shell | [原题](./019-Shell/001-Shell_基础_边界与工程化/007-如何读取用户输入_并正确处理单引号_双引号和反引号.md) |

### 参数 变量展开与 Bash 数据能力

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-002-001 | 位置参数和特殊变量在生产脚本中如何完整使用？ | 进阶 | Shell | [原题](./019-Shell/002-参数_变量展开与_Bash_数据能力/001-位置参数和特殊变量在生产脚本中如何完整使用_.md) |
| 019-002-005 | 如何用模式删除展开提取扩展名、文件名前缀和路径片段？ | 进阶 | Shell | [原题](./019-Shell/002-参数_变量展开与_Bash_数据能力/005-如何用模式删除展开提取扩展名_文件名前缀和路径片.md) |
| 019-002-008 | Bash 中有哪些三元表达式写法，为什么要慎用 `&& &#124;&#124;`？ | 进阶 | Shell, Bash | [原题](./019-Shell/002-参数_变量展开与_Bash_数据能力/008-Bash_中有哪些三元表达式写法_为什么要慎用_________.md) |
| 019-002-009 | Bash 数组如何支撑批量数据遍历？ | 进阶 | Shell, Bash | [原题](./019-Shell/002-参数_变量展开与_Bash_数据能力/009-Bash_数组如何支撑批量数据遍历_.md) |

### 条件 循环与流程控制

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-003-003 | for、while、until 循环如何安全处理文件和列表？ | 进阶 | Shell, for, while, until, 安全 | [原题](./019-Shell/003-条件_循环与流程控制/003-for_while_until_循环如何安全处理文件和列表_.md) |
| 019-003-005 | `trap` 如何捕捉信号并清理临时资源？ | 进阶 | Shell, trap | [原题](./019-Shell/003-条件_循环与流程控制/005-_trap__如何捕捉信号并清理临时资源_.md) |

### 管道 重定向与文本日志处理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-004-002 | 重定向和文件读写如何处理 stdout、stderr 与日志落盘？ | 进阶 | Shell, stdout, stderr, 日志 | [原题](./019-Shell/004-管道_重定向与文本日志处理/002-重定向和文件读写如何处理_stdout_stderr_与日志落盘_.md) |
| 019-004-003 | `awk` 如何做字段切分、过滤、聚合和格式化输出？ | 进阶 | Shell, awk | [原题](./019-Shell/004-管道_重定向与文本日志处理/003-_awk__如何做字段切分_过滤_聚合和格式化输出_.md) |

### 定时调度 备份清理与文件批处理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-005-002 | 定时备份脚本如何设计目录、压缩、日志、保留周期和告警？ | 进阶 | Shell, 备份, 日志, 告警 | [原题](./019-Shell/005-定时调度_备份清理与文件批处理/002-定时备份脚本如何设计目录_压缩_日志_保留周期和告警.md) |
| 019-005-006 | 批量修改文件名如何处理冲突、回滚和 dry-run？ | 进阶 | Shell, 回滚, dry-run | [原题](./019-Shell/005-定时调度_备份清理与文件批处理/006-批量修改文件名如何处理冲突_回滚和_dry-run_.md) |

### 监控巡检与自愈脚本

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-006-003 | 进程和服务状态监控如何做到自愈但避免重启风暴？ | 进阶 | Shell, 监控 | [原题](./019-Shell/006-监控巡检与自愈脚本/003-进程和服务状态监控如何做到自愈但避免重启风暴_.md) |
| 019-006-004 | 如何批量监控多个网站域名可用性？ | 进阶 | Shell, 监控 | [原题](./019-Shell/006-监控巡检与自愈脚本/004-如何批量监控多个网站域名可用性_.md) |
| 019-006-006 | 目录变化监控、日志记录和实时同步如何设计？ | 进阶 | Shell, 监控, 日志 | [原题](./019-Shell/006-监控巡检与自愈脚本/006-目录变化监控_日志记录和实时同步如何设计_.md) |

### 批量运维 安全处置与部署集成

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-007-005 | Java 项目自动发布到 Tomcat 的脚本流程如何设计？ | 进阶 | Shell, Java, 发布, Tomcat | [原题](./019-Shell/007-批量运维_安全处置与部署集成/005-Java_项目自动发布到_Tomcat_的脚本流程如何设计_.md) |
| 019-007-006 | LNMP 网站环境一键部署脚本如何做到幂等和可验证？ | 进阶 | Shell, LNMP | [原题](./019-Shell/007-批量运维_安全处置与部署集成/006-LNMP_网站环境一键部署脚本如何做到幂等和可验证_.md) |

### 跨平台脚本排障

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 019-008-001 | Windows 环境下如何用 PowerShell 做脚本化故障排查？ | 进阶 | Shell, Windows, PowerShell, 故障, 排查 | [原题](./019-Shell/008-跨平台脚本排障/001-Windows_环境下如何用_PowerShell_做脚本化故障排查_.md) |

## 020 Vibe Coding

### Agentic 编程基础概念

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 020-001-001 | 什么是 slash command，它和 skill 有什么区别？ | 基础 | Vibe Coding, slash, command, skill | [原题](./020-Vibe_Coding/001-Agentic_编程基础概念/001-什么是_slash_command_它和_skill_有什么区别_.md) |
| 020-001-008 | ToolSearch 和 Deferred Tools 为什么要这样设计？ | 进阶 | Vibe Coding, ToolSearch, Deferred, Tools | [原题](./020-Vibe_Coding/001-Agentic_编程基础概念/008-ToolSearch_和_Deferred_Tools_为什么要这样设计_.md) |
| 020-001-012 | 执行 compact 时，哪些上下文会保留，哪些容易丢失？ | 基础 | Vibe Coding, compact | [原题](./020-Vibe_Coding/001-Agentic_编程基础概念/012-执行_compact_时_哪些上下文会保留_哪些容易丢失_.md) |
| 020-001-013 | 子代理委派应如何定义上下文、交付边界与权限，避免能力越权？ | 中级 | Vibe Coding | [原题](./020-Vibe_Coding/001-Agentic_编程基础概念/013-子代理委派应如何定义上下文_交付边界与权限_避免能.md) |

### Claude Code 运行机制与上下文治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 020-002-002 | 设计长期记忆机制时，如何决定记什么和不记什么？ | 进阶 | Vibe Coding | [原题](./020-Vibe_Coding/002-Claude_Code_运行机制与上下文治理/002-设计长期记忆机制时_如何决定记什么和不记什么_.md) |
| 020-002-008 | Agent 的 resume、fork 和 checkpoint 分别恢复什么，边界在哪里？ | 中级 | Vibe Coding, Agent, resume, fork, checkpoint, 恢复 | [原题](./020-Vibe_Coding/002-Claude_Code_运行机制与上下文治理/008-Agent_的_resume_fork_和_checkpoint_分别恢复什么_边界在哪里.md) |
| 020-002-009 | Agent 结构化输出如何用 Schema 建立结果契约，并处理校验失败？ | 中级 | Vibe Coding, Agent, Schema | [原题](./020-Vibe_Coding/002-Claude_Code_运行机制与上下文治理/009-Agent_结构化输出如何用_Schema_建立结果契约_并处理校验.md) |

### Agentic 开发与调试工作流

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 020-003-004 | 多人协作仓库中，如何让 agentic 工作流团队化？ | 进阶 | Vibe Coding, agentic | [原题](./020-Vibe_Coding/003-Agentic_开发与调试工作流/004-多人协作仓库中_如何让_agentic_工作流团队化_.md) |
| 020-003-007 | Agent 写的代码可读性差，应该如何处理？ | 进阶 | Vibe Coding, Agent | [原题](./020-Vibe_Coding/003-Agentic_开发与调试工作流/007-Agent_写的代码可读性差_应该如何处理_.md) |
| 020-003-008 | Agent 并行工具调用的成本如何统计，并避免消息重复和缓存误判？ | 中级 | Vibe Coding, Agent, 缓存 | [原题](./020-Vibe_Coding/003-Agentic_开发与调试工作流/008-Agent_并行工具调用的成本如何统计_并避免消息重复和.md) |

### 企业级平台 架构设计与工程边界

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 020-004-005 | MCP 的 stdio 与 HTTP 传输如何改变认证、隔离和审计边界？ | 高级 | Vibe Coding, MCP, stdio, HTTP | [原题](./020-Vibe_Coding/004-企业级平台_架构设计与工程边界/005-MCP_的_stdio_与_HTTP_传输如何改变认证_隔离和审计边界_.md) |
| 020-004-006 | Agent 写操作部分成功后，如何设计状态对账、语义补偿和人工接管？ | 高级 | Vibe Coding, Agent | [原题](./020-Vibe_Coding/004-企业级平台_架构设计与工程边界/006-Agent_写操作部分成功后_如何设计状态对账_语义补偿和.md) |
| 020-004-010 | 生产级 Agent 自动处置平台如何设计计划版本、租约、补偿和 Kill Switch？ | 高级 | Vibe Coding, Agent, Kill, Switch | [原题](./020-Vibe_Coding/004-企业级平台_架构设计与工程边界/010-生产级_Agent_自动处置平台如何设计计划版本_租约_补偿.md) |

## 021 Website

### Web 协议基础与访问链路

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-001-004 | HTTP 常见状态码如何和网关、应用故障边界对应？ | 进阶 | Website, HTTP, 故障 | [原题](./021-Website/001-Web_协议基础与访问链路/004-HTTP_常见状态码如何和网关_应用故障边界对应_.md) |
| 021-001-006 | HTTP 长连接、短连接和连接生命周期如何影响容量与排障？ | 进阶 | Website, HTTP, 容量 | [原题](./021-Website/001-Web_协议基础与访问链路/006-HTTP_长连接_短连接和连接生命周期如何影响容量与排障.md) |

### HTTPS 安全边界与跨域

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-002-003 | CORS 跨域报错如何定位原因并治理？ | 进阶 | Website, CORS | [原题](./021-Website/002-HTTPS_安全边界与跨域/003-CORS_跨域报错如何定位原因并治理_.md) |

### Apache CGI 与自动化部署

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-003-002 | Apache Worker、Prefork 和 worker 并发容量如何理解？ | 进阶 | Website, Apache, Worker, Prefork, worker, 容量 | [原题](./021-Website/003-Apache_CGI_与自动化部署/002-Apache_Worker_Prefork_和_worker_并发容量如何理解_.md) |
| 021-003-004 | Apache 自定义错误页面如何配置，如何避免二次故障？ | 进阶 | Website, Apache, 故障 | [原题](./021-Website/003-Apache_CGI_与自动化部署/004-Apache_自定义错误页面如何配置_如何避免二次故障_.md) |

### Tomcat 架构 端口与部署

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-004-002 | Tomcat 的 8005、8009、8080 端口分别做什么，如何修改？ | 进阶 | Website, Tomcat | [原题](./021-Website/004-Tomcat_架构_端口与部署/002-Tomcat_的_8005_8009_8080_端口分别做什么_如何修改_.md) |
| 021-004-003 | Tomcat 的工作模式和整体架构如何讲清楚？ | 进阶 | Website, Tomcat, 架构 | [原题](./021-Website/004-Tomcat_架构_端口与部署/003-Tomcat_的工作模式和整体架构如何讲清楚_.md) |

### 会话状态 连接池与 Tomcat 优化

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-005-002 | Session 共享和 Tomcat Session 管理机制如何设计？ | 进阶 | Website, Session, Tomcat | [原题](./021-Website/005-会话状态_连接池与_Tomcat_优化/002-Session_共享和_Tomcat_Session_管理机制如何设计_.md) |
| 021-005-003 | Tomcat 数据源连接池如何配置和排查？ | 进阶 | Website, Tomcat, 排查 | [原题](./021-Website/005-会话状态_连接池与_Tomcat_优化/003-Tomcat_数据源连接池如何配置和排查_.md) |

### 负载均衡 缓存代理与 CDN

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-006-001 | CDN 的工作原理、缓存命中和回源链路怎么讲？ | 进阶 | Website, CDN, 缓存 | [原题](./021-Website/006-负载均衡_缓存代理与_CDN/001-CDN_的工作原理_缓存命中和回源链路怎么讲_.md) |
| 021-006-004 | LVS 支持哪些调度算法，生产如何选择？ | 进阶 | Website, LVS, 调度 | [原题](./021-Website/006-负载均衡_缓存代理与_CDN/004-LVS_支持哪些调度算法_生产如何选择_.md) |

### Web 架构设计 高并发与发布

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-007-001 | 面试中如何介绍自己维护过的网站整体架构？ | 进阶 | Website, 架构 | [原题](./021-Website/007-Web_架构设计_高并发与发布/001-面试中如何介绍自己维护过的网站整体架构_.md) |
| 021-007-004 | 秒杀系统应该如何优化？ | 进阶 | Website | [原题](./021-Website/007-Web_架构设计_高并发与发布/004-秒杀系统应该如何优化_.md) |

### 线上故障排查 监控与指标

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 021-008-001 | 首页白屏、APP 空白和部分用户超时如何排查？ | 进阶 | Website, APP, 排查 | [原题](./021-Website/008-线上故障排查_监控与指标/001-首页白屏_APP_空白和部分用户超时如何排查_.md) |
| 021-008-003 | 网站中文乱码有哪些原因，如何排查？ | 进阶 | Website, 排查 | [原题](./021-Website/008-线上故障排查_监控与指标/003-网站中文乱码有哪些原因_如何排查_.md) |
| 021-008-005 | 网站报 502 Bad Gateway 如何排查？ | 进阶 | Website, Bad, Gateway, 排查 | [原题](./021-Website/008-线上故障排查_监控与指标/005-网站报_502_Bad_Gateway_如何排查_.md) |

## 022 Zabbix

### 基础架构与核心概念

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-001-003 | Zabbix Server 有哪些关键进程，如何判断采集瓶颈？ | 进阶 | Zabbix, Server | [原题](./022-Zabbix/001-基础架构与核心概念/003-Zabbix_Server_有哪些关键进程_如何判断采集瓶颈_.md) |

### 监控对象建模与模板复用

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-002-002 | Zabbix 模板机制如何支撑批量监控复用？ | 进阶 | Zabbix, 监控 | [原题](./022-Zabbix/002-监控对象建模与模板复用/002-Zabbix_模板机制如何支撑批量监控复用_.md) |

### Agent 模式与主机接入

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-003-004 | Zabbix Agent 如何批量安装和统一下发配置？ | 进阶 | Zabbix, Agent | [原题](./022-Zabbix/003-Agent_模式与主机接入/004-Zabbix_Agent_如何批量安装和统一下发配置_.md) |
| 022-003-005 | Windows 主机如何接入 Zabbix 并验证监控数据？ | 进阶 | Zabbix, Windows, 监控 | [原题](./022-Zabbix/003-Agent_模式与主机接入/005-Windows_主机如何接入_Zabbix_并验证监控数据_.md) |

### 监控场景与指标设计

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-004-001 | 生产环境 Zabbix 常见监控指标应该如何设计？ | 进阶 | Zabbix, 监控 | [原题](./022-Zabbix/004-监控场景与指标设计/001-生产环境_Zabbix_常见监控指标应该如何设计_.md) |
| 022-004-002 | Zabbix 如何落地 MySQL 监控并设置关键告警？ | 进阶 | Zabbix, MySQL, 监控, 告警 | [原题](./022-Zabbix/004-监控场景与指标设计/002-Zabbix_如何落地_MySQL_监控并设置关键告警_.md) |

### 自动发现与规模化接入

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-005-001 | Zabbix 自动发现、自动注册和 LLD 分别适合什么场景？ | 进阶 | Zabbix, LLD | [原题](./022-Zabbix/005-自动发现与规模化接入/001-Zabbix_自动发现_自动注册和_LLD_分别适合什么场景_.md) |

### 分布式监控与 Proxy

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-006-001 | Zabbix 分布式监控架构如何设计和落地？ | 进阶 | Zabbix, 监控, 架构 | [原题](./022-Zabbix/006-分布式监控与_Proxy/001-Zabbix_分布式监控架构如何设计和落地_.md) |

### 告警链路与通知治理

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-007-002 | Zabbix 告警机制从事件生成到通知发送是怎么实现的？ | 进阶 | Zabbix, 告警 | [原题](./022-Zabbix/007-告警链路与通知治理/002-Zabbix_告警机制从事件生成到通知发送是怎么实现的_.md) |

### 运维优化 排障与选型

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 022-008-001 | Zabbix 监控图表中断时如何逐层排查？ | 进阶 | Zabbix, 监控, 排查 | [原题](./022-Zabbix/008-运维优化_排障与选型/001-Zabbix_监控图表中断时如何逐层排查_.md) |

## 023 场景题

### Linux 与系统

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-001-001 | Docker 日志撑满根盘？ | 中级 | 场景题, Docker, 日志 | [原题](./023-场景题/001-Linux_与系统/001-Docker_日志撑满根盘_.md) |
| 023-001-002 | Load 90 但 CPU 仍空闲？ | 中级 | 场景题, Load, CPU | [原题](./023-场景题/001-Linux_与系统/002-Load_90_但_CPU_仍空闲_.md) |
| 023-001-003 | CPU 100% 但只在单核？ | 中级 | 场景题, CPU | [原题](./023-场景题/001-Linux_与系统/003-CPU_100__但只在单核_.md) |
| 023-001-004 | 进程被杀是系统 OOM 还是 cgroup OOM？ | 中级 | 场景题, OOM, cgroup | [原题](./023-场景题/001-Linux_与系统/004-进程被杀是系统_OOM_还是_cgroup_OOM_.md) |
| 023-001-005 | 内存上涨是泄漏还是 Page Cache？ | 中级 | 场景题, Page, Cache | [原题](./023-场景题/001-Linux_与系统/005-内存上涨是泄漏还是_Page_Cache_.md) |
| 023-001-007 | 容量有余但 inode 耗尽？ | 初级 | 场景题, 容量, inode | [原题](./023-场景题/001-Linux_与系统/007-容量有余但_inode_耗尽_.md) |
| 023-001-009 | 云盘 await 升高导致应用慢？ | 中级 | 场景题, await | [原题](./023-场景题/001-Linux_与系统/009-云盘_await_升高导致应用慢_.md) |
| 023-001-012 | systemd 服务重启风暴？ | 中级 | 场景题, systemd | [原题](./023-场景题/001-Linux_与系统/012-systemd_服务重启风暴_.md) |
| 023-001-013 | 时间漂移导致 TLS 与认证失败？ | 中级 | 场景题, TLS | [原题](./023-场景题/001-Linux_与系统/013-时间漂移导致_TLS_与认证失败_.md) |
| 023-001-016 | Windows 磁盘延迟导致服务假死？ | 中级 | 场景题, Windows, 延迟 | [原题](./023-场景题/001-Linux_与系统/016-Windows_磁盘延迟导致服务假死_.md) |
| 023-001-017 | Windows 服务账号轮换后无法启动？ | 中级 | 场景题, Windows | [原题](./023-场景题/001-Linux_与系统/017-Windows_服务账号轮换后无法启动_.md) |
| 023-001-019 | 日志清理误删当前文件？ | 中级 | 场景题, 日志 | [原题](./023-场景题/001-Linux_与系统/019-日志清理误删当前文件_.md) |
| 023-001-020 | softirq 打满单核但总 CPU 只有 45%？ | 高级 | 场景题, softirq, CPU | [原题](./023-场景题/001-Linux_与系统/020-softirq_打满单核但总_CPU_只有_45__.md) |
| 023-001-022 | journald RateLimit 吞掉了最关键的错误？ | 中级 | 场景题, journald, RateLimit | [原题](./023-场景题/001-Linux_与系统/022-journald_RateLimit_吞掉了最关键的错误_.md) |
| 023-001-023 | 宿主机 df 满但容器 mount namespace 里看不到？ | 高级 | 场景题, df, mount, namespace | [原题](./023-场景题/001-Linux_与系统/023-宿主机_df_满但容器_mount_namespace_里看不到_.md) |
| 023-001-024 | NFS Stale File Handle 只影响滚动发布后的 Pod？ | 中级 | 场景题, NFS, Stale, File, Handle, 发布 | [原题](./023-场景题/001-Linux_与系统/024-NFS_Stale_File_Handle_只影响滚动发布后的_Pod_.md) |
| 023-001-025 | Dirty Page 回写把应用线程一起卡住？ | 高级 | 场景题, Dirty, Page | [原题](./023-场景题/001-Linux_与系统/025-Dirty_Page_回写把应用线程一起卡住_.md) |
| 023-001-026 | NUMA 远端内存让双路主机性能不稳定？ | 高级 | 场景题, NUMA, 性能 | [原题](./023-场景题/001-Linux_与系统/026-NUMA_远端内存让双路主机性能不稳定_.md) |
| 023-001-027 | THP Compaction 造成周期性长尾？ | 高级 | 场景题, THP, Compaction | [原题](./023-场景题/001-Linux_与系统/027-THP_Compaction_造成周期性长尾_.md) |
| 023-001-028 | Swap 抖动让 CPU 空闲但延迟飙升？ | 高级 | 场景题, Swap, CPU, 延迟 | [原题](./023-场景题/001-Linux_与系统/028-Swap_抖动让_CPU_空闲但延迟飙升_.md) |
| 023-001-030 | 内存充足但 fork 返回 Resource temporarily unavailable？ | 中级 | 场景题, fork, Resource, temporarily, unavailable | [原题](./023-场景题/001-Linux_与系统/030-内存充足但_fork_返回_Resource_temporarily_unavailable_.md) |

### 消息中间件

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-002-001 | Lambda 限流导致 SQS 积压？ | 中级 | 场景题, Lambda, SQS | [原题](./023-场景题/002-消息中间件/001-Lambda_限流导致_SQS_积压_.md) |
| 023-002-002 | Kafka ISR 持续缩小与生产延迟？ | 高级 | 场景题, Kafka, ISR, 延迟 | [原题](./023-场景题/002-消息中间件/002-Kafka_ISR_持续缩小与生产延迟_.md) |
| 023-002-003 | Kafka 单分区热点导致总 Lag 增长？ | 中级 | 场景题, Kafka, Lag | [原题](./023-场景题/002-消息中间件/003-Kafka_单分区热点导致总_Lag_增长_.md) |
| 023-002-004 | Kafka 磁盘满与 Retention 失效？ | 高级 | 场景题, Kafka, Retention | [原题](./023-场景题/002-消息中间件/004-Kafka_磁盘满与_Retention_失效_.md) |
| 023-002-006 | RabbitMQ Memory Alarm 阻塞生产者？ | 中级 | 场景题, RabbitMQ, Memory, Alarm | [原题](./023-场景题/002-消息中间件/006-RabbitMQ_Memory_Alarm_阻塞生产者_.md) |
| 023-002-008 | RocketMQ Broker 切换后消费找不到队列？ | 高级 | 场景题, RocketMQ, Broker | [原题](./023-场景题/002-消息中间件/008-RocketMQ_Broker_切换后消费找不到队列_.md) |
| 023-002-009 | 重试后消息重复与顺序错乱？ | 高级 | 场景题 | [原题](./023-场景题/002-消息中间件/009-重试后消息重复与顺序错乱_.md) |
| 023-002-010 | 毒消息导致 DLQ 暴涨？ | 中级 | 场景题, DLQ | [原题](./023-场景题/002-消息中间件/010-毒消息导致_DLQ_暴涨_.md) |
| 023-002-012 | RabbitMQ Quorum Queue 少数副本持续落后？ | 高级 | 场景题, RabbitMQ, Quorum, Queue | [原题](./023-场景题/002-消息中间件/012-RabbitMQ_Quorum_Queue_少数副本持续落后_.md) |
| 023-002-014 | Kafka KRaft Controller Quorum 延迟导致元数据变更卡住？ | 高级 | 场景题, Kafka, KRaft, Controller, Quorum, 延迟 | [原题](./023-场景题/002-消息中间件/014-Kafka_KRaft_Controller_Quorum_延迟导致元数据变更卡住_.md) |

### Kubernetes 与容器

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-003-001 | 容器 OOMKilled 但宿主机内存充足？ | 中级 | 场景题, OOMKilled | [原题](./023-场景题/003-Kubernetes_与容器/001-容器_OOMKilled_但宿主机内存充足_.md) |
| 023-003-002 | 容器重启循环与健康检查误杀？ | 中级 | 场景题 | [原题](./023-场景题/003-Kubernetes_与容器/002-容器重启循环与健康检查误杀_.md) |
| 023-003-004 | 容器 CPU Throttling 但宿主机 CPU 不高？ | 中级 | 场景题, CPU, Throttling | [原题](./023-场景题/003-Kubernetes_与容器/004-容器_CPU_Throttling_但宿主机_CPU_不高_.md) |
| 023-003-005 | Pod Pending 但集群平均资源充足？ | 中级 | 场景题, Pod, Pending | [原题](./023-场景题/003-Kubernetes_与容器/005-Pod_Pending_但集群平均资源充足_.md) |
| 023-003-006 | ImagePullBackOff 仅生产命名空间失败？ | 中级 | 场景题, ImagePullBackOff | [原题](./023-场景题/003-Kubernetes_与容器/006-ImagePullBackOff_仅生产命名空间失败_.md) |
| 023-003-007 | CrashLoopBackOff 是 OOM 还是探针误杀？ | 中级 | 场景题, CrashLoopBackOff, OOM | [原题](./023-场景题/003-Kubernetes_与容器/007-CrashLoopBackOff_是_OOM_还是探针误杀_.md) |
| 023-003-010 | Volume Multi-Attach 与有状态接管？ | 高级 | 场景题, Volume, Multi-Attach | [原题](./023-场景题/003-Kubernetes_与容器/010-Volume_Multi-Attach_与有状态接管_.md) |
| 023-003-011 | Node NotReady 后是否立即驱逐？ | 高级 | 场景题, Node, NotReady | [原题](./023-场景题/003-Kubernetes_与容器/011-Node_NotReady_后是否立即驱逐_.md) |
| 023-003-013 | HPA 扩缩容震荡？ | 中级 | 场景题, HPA | [原题](./023-场景题/003-Kubernetes_与容器/013-HPA_扩缩容震荡_.md) |
| 023-003-014 | DiskPressure 驱逐与镜像垃圾回收？ | 中级 | 场景题, DiskPressure | [原题](./023-场景题/003-Kubernetes_与容器/014-DiskPressure_驱逐与镜像垃圾回收_.md) |
| 023-003-015 | Admission Webhook 拖慢 APIServer？ | 高级 | 场景题, Admission, Webhook, APIServer | [原题](./023-场景题/003-Kubernetes_与容器/015-Admission_Webhook_拖慢_APIServer_.md) |
| 023-003-016 | 集群证书过期导致控制面异常？ | 高级 | 场景题 | [原题](./023-场景题/003-Kubernetes_与容器/016-集群证书过期导致控制面异常_.md) |
| 023-003-017 | PDB 阻塞节点维护？ | 高级 | 场景题, PDB | [原题](./023-场景题/003-Kubernetes_与容器/017-PDB_阻塞节点维护_.md) |
| 023-003-018 | StatefulSet 故障接管与副本数据安全？ | 高级 | 场景题, StatefulSet, 故障, 安全 | [原题](./023-场景题/003-Kubernetes_与容器/018-StatefulSet_故障接管与副本数据安全_.md) |
| 023-003-019 | Multus 附加网卡抢走默认路由？ | 高级 | 场景题, Multus | [原题](./023-场景题/003-Kubernetes_与容器/019-Multus_附加网卡抢走默认路由_.md) |
| 023-003-020 | CNI IPAM 泄漏让新 Pod 无地址可分？ | 高级 | 场景题, CNI, IPAM, Pod | [原题](./023-场景题/003-Kubernetes_与容器/020-CNI_IPAM_泄漏让新_Pod_无地址可分_.md) |
| 023-003-022 | PVC 已扩容但文件系统容量没变？ | 中级 | 场景题, PVC, 扩容, 容量 | [原题](./023-场景题/003-Kubernetes_与容器/022-PVC_已扩容但文件系统容量没变_.md) |
| 023-003-025 | Aggregated ClusterRole 意外获得 Secret 读取权？ | 高级 | 场景题, Aggregated, ClusterRole, Secret | [原题](./023-场景题/003-Kubernetes_与容器/025-Aggregated_ClusterRole_意外获得_Secret_读取权_.md) |
| 023-003-026 | Projected ServiceAccount Token 的 audience 不匹配？ | 高级 | 场景题, Projected, ServiceAccount, Token, audience | [原题](./023-场景题/003-Kubernetes_与容器/026-Projected_ServiceAccount_Token_的_audience_不匹配_.md) |
| 023-003-027 | Init Container 永久等待已迁移的依赖？ | 中级 | 场景题, Init, Container | [原题](./023-场景题/003-Kubernetes_与容器/027-Init_Container_永久等待已迁移的依赖_.md) |
| 023-003-028 | 优雅终止 30 秒仍出现发布 502？ | 高级 | 场景题, 发布 | [原题](./023-场景题/003-Kubernetes_与容器/028-优雅终止_30_秒仍出现发布_502_.md) |
| 023-003-029 | VPA Eviction 与 PDB 形成升级死锁？ | 高级 | 场景题, VPA, Eviction, PDB | [原题](./023-场景题/003-Kubernetes_与容器/029-VPA_Eviction_与_PDB_形成升级死锁_.md) |
| 023-003-031 | CronJob 控制面恢复后补跑成风暴？ | 高级 | 场景题, CronJob, 恢复 | [原题](./023-场景题/003-Kubernetes_与容器/031-CronJob_控制面恢复后补跑成风暴_.md) |
| 023-003-033 | DaemonSet 因新 Taint 漏掉关键节点？ | 中级 | 场景题, DaemonSet, Taint | [原题](./023-场景题/003-Kubernetes_与容器/033-DaemonSet_因新_Taint_漏掉关键节点_.md) |
| 023-003-035 | TopologySpreadConstraints 让跨 AZ 容量闲置？ | 中级 | 场景题, TopologySpreadConstraints, AZ, 容量 | [原题](./023-场景题/003-Kubernetes_与容器/035-TopologySpreadConstraints_让跨_AZ_容量闲置_.md) |
| 023-003-036 | Scheduler 插件超时让队列越积越多？ | 高级 | 场景题, Scheduler | [原题](./023-场景题/003-Kubernetes_与容器/036-Scheduler_插件超时让队列越积越多_.md) |
| 023-003-037 | Controller Manager Leader Election 反复切换？ | 高级 | 场景题, Controller, Manager, Leader, Election | [原题](./023-场景题/003-Kubernetes_与容器/037-Controller_Manager_Leader_Election_反复切换_.md) |
| 023-003-038 | etcd fsync 变慢但尚未 NOSPACE？ | 高级 | 场景题, etcd, fsync, NOSPACE | [原题](./023-场景题/003-Kubernetes_与容器/038-etcd_fsync_变慢但尚未_NOSPACE_.md) |
| 023-003-040 | APF 限流让控制器写请求排队？ | 高级 | 场景题, APF | [原题](./023-场景题/003-Kubernetes_与容器/040-APF_限流让控制器写请求排队_.md) |

### 网络与入口

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-004-001 | ALB 5xx 与 Target 5xx 分流？ | 中级 | 场景题, ALB, xx, Target | [原题](./023-场景题/004-网络与入口/001-ALB_5xx_与_Target_5xx_分流_.md) |
| 023-004-002 | NAT Gateway 端口耗尽与成本激增？ | 高级 | 场景题, NAT, Gateway | [原题](./023-场景题/004-网络与入口/002-NAT_Gateway_端口耗尽与成本激增_.md) |
| 023-004-003 | Route 53 故障切换未生效？ | 中级 | 场景题, Route, 故障 | [原题](./023-场景题/004-网络与入口/003-Route_53_故障切换未生效_.md) |
| 023-004-005 | 端口已发布但外部无法访问？ | 初级 | 场景题, 发布 | [原题](./023-场景题/004-网络与入口/005-端口已发布但外部无法访问_.md) |
| 023-004-006 | Service 有 ClusterIP 但 EndpointSlice 为空？ | 中级 | 场景题, Service, ClusterIP, EndpointSlice | [原题](./023-场景题/004-网络与入口/006-Service_有_ClusterIP_但_EndpointSlice_为空_.md) |
| 023-004-007 | Ingress 502 只命中新版本 Pod？ | 中级 | 场景题, Ingress, Pod | [原题](./023-场景题/004-网络与入口/007-Ingress_502_只命中新版本_Pod_.md) |
| 023-004-008 | CoreDNS 延迟导致全链路偶发超时？ | 中级 | 场景题, CoreDNS, 延迟 | [原题](./023-场景题/004-网络与入口/008-CoreDNS_延迟导致全链路偶发超时_.md) |
| 023-004-009 | CNI 跨节点通信故障？ | 高级 | 场景题, CNI, 故障 | [原题](./023-场景题/004-网络与入口/009-CNI_跨节点通信故障_.md) |
| 023-004-010 | NetworkPolicy 发布后跨命名空间断流？ | 中级 | 场景题, NetworkPolicy, 发布 | [原题](./023-场景题/004-网络与入口/010-NetworkPolicy_发布后跨命名空间断流_.md) |
| 023-004-012 | conntrack 表满导致新连接丢失？ | 高级 | 场景题, conntrack | [原题](./023-场景题/004-网络与入口/012-conntrack_表满导致新连接丢失_.md) |
| 023-004-013 | 跨 AZ TCP 重传导致尾延迟？ | 高级 | 场景题, AZ, TCP, 延迟 | [原题](./023-场景题/004-网络与入口/013-跨_AZ_TCP_重传导致尾延迟_.md) |
| 023-004-014 | SYN Backlog 满导致新连接超时？ | 中级 | 场景题, SYN, Backlog | [原题](./023-场景题/004-网络与入口/014-SYN_Backlog_满导致新连接超时_.md) |
| 023-004-015 | Ephemeral Port 耗尽？ | 中级 | 场景题, Ephemeral, Port | [原题](./023-场景题/004-网络与入口/015-Ephemeral_Port_耗尽_.md) |
| 023-004-020 | 状态防火墙升级后长连接断开？ | 中级 | 场景题 | [原题](./023-场景题/004-网络与入口/020-状态防火墙升级后长连接断开_.md) |
| 023-004-022 | 带宽未满但应用延迟高？ | 中级 | 场景题, 延迟 | [原题](./023-场景题/004-网络与入口/022-带宽未满但应用延迟高_.md) |
| 023-004-023 | TLS 握手延迟突然升高？ | 中级 | 场景题, TLS, 延迟 | [原题](./023-场景题/004-网络与入口/023-TLS_握手延迟突然升高_.md) |
| 023-004-024 | 代理环境变量让内网请求绕行？ | 中级 | 场景题 | [原题](./023-场景题/004-网络与入口/024-代理环境变量让内网请求绕行_.md) |
| 023-004-025 | 网卡丢包只在单队列？ | 高级 | 场景题 | [原题](./023-场景题/004-网络与入口/025-网卡丢包只在单队列_.md) |
| 023-004-026 | CDN 回源超时与缓存击穿？ | 中级 | 场景题, CDN, 缓存 | [原题](./023-场景题/004-网络与入口/026-CDN_回源超时与缓存击穿_.md) |
| 023-004-027 | Nginx 502 是连接拒绝还是错误响应？ | 中级 | 场景题, Nginx | [原题](./023-场景题/004-网络与入口/027-Nginx_502_是连接拒绝还是错误响应_.md) |
| 023-004-028 | Nginx 504 与上游超时边界？ | 中级 | 场景题, Nginx | [原题](./023-场景题/004-网络与入口/028-Nginx_504_与上游超时边界_.md) |
| 023-004-029 | worker_connections 与 FD 上限？ | 中级 | 场景题, worker_connections, FD | [原题](./023-场景题/004-网络与入口/029-worker_connections_与_FD_上限_.md) |
| 023-004-030 | 上游 Keepalive 复用错误？ | 中级 | 场景题, Keepalive | [原题](./023-场景题/004-网络与入口/030-上游_Keepalive_复用错误_.md) |
| 023-004-032 | Nginx 缓存击穿压垮上游？ | 中级 | 场景题, Nginx, 缓存 | [原题](./023-场景题/004-网络与入口/032-Nginx_缓存击穿压垮上游_.md) |
| 023-004-033 | Nginx 限流误伤 NAT 用户？ | 中级 | 场景题, Nginx, NAT | [原题](./023-场景题/004-网络与入口/033-Nginx_限流误伤_NAT_用户_.md) |
| 023-004-034 | TLS 证书链轮换后部分客户端失败？ | 高级 | 场景题, TLS | [原题](./023-场景题/004-网络与入口/034-TLS_证书链轮换后部分客户端失败_.md) |
| 023-004-036 | Nginx Upstream 重试造成非幂等重复？ | 高级 | 场景题, Nginx, Upstream | [原题](./023-场景题/004-网络与入口/036-Nginx_Upstream_重试造成非幂等重复_.md) |
| 023-004-037 | Tomcat 线程池耗尽？ | 中级 | 场景题, Tomcat | [原题](./023-场景题/004-网络与入口/037-Tomcat_线程池耗尽_.md) |
| 023-004-038 | 负载均衡后 Session 丢失？ | 中级 | 场景题, Session | [原题](./023-场景题/004-网络与入口/038-负载均衡后_Session_丢失_.md) |
| 023-004-040 | CDN 缓存旧前端导致版本不兼容？ | 中级 | 场景题, CDN, 缓存 | [原题](./023-场景题/004-网络与入口/040-CDN_缓存旧前端导致版本不兼容_.md) |
| 023-004-041 | CORS 预检只在生产失败？ | 中级 | 场景题, CORS | [原题](./023-场景题/004-网络与入口/041-CORS_预检只在生产失败_.md) |
| 023-004-042 | Apache 到 Tomcat 发布后 502？ | 中级 | 场景题, Apache, Tomcat, 发布 | [原题](./023-场景题/004-网络与入口/042-Apache_到_Tomcat_发布后_502_.md) |

### MySQL

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-005-002 | MySQL 慢查询与错误索引选择？ | 中级 | 场景题, MySQL | [原题](./023-场景题/005-MySQL/002-MySQL_慢查询与错误索引选择_.md) |
| 023-005-003 | MySQL 锁等待与大事务？ | 中级 | 场景题, MySQL | [原题](./023-场景题/005-MySQL/003-MySQL_锁等待与大事务_.md) |
| 023-005-004 | MySQL 死锁突然增多？ | 中级 | 场景题, MySQL | [原题](./023-场景题/005-MySQL/004-MySQL_死锁突然增多_.md) |
| 023-005-005 | MySQL 连接数耗尽？ | 中级 | 场景题, MySQL | [原题](./023-场景题/005-MySQL/005-MySQL_连接数耗尽_.md) |
| 023-005-006 | MySQL 主从延迟持续增长？ | 高级 | 场景题, MySQL, 延迟 | [原题](./023-场景题/005-MySQL/006-MySQL_主从延迟持续增长_.md) |
| 023-005-007 | MySQL 故障切换后的数据丢失边界？ | 高级 | 场景题, MySQL, 故障 | [原题](./023-场景题/005-MySQL/007-MySQL_故障切换后的数据丢失边界_.md) |
| 023-005-010 | MySQL Redo Log 写入压力？ | 中级 | 场景题, MySQL, Redo, Log | [原题](./023-场景题/005-MySQL/010-MySQL_Redo_Log_写入压力_.md) |
| 023-005-011 | 在线 DDL 被 Metadata Lock 卡住？ | 高级 | 场景题, DDL, Metadata, Lock | [原题](./023-场景题/005-MySQL/011-在线_DDL_被_Metadata_Lock_卡住_.md) |
| 023-005-012 | 备份成功但恢复超过 RTO？ | 高级 | 场景题, 备份, 恢复, RTO | [原题](./023-场景题/005-MySQL/012-备份成功但恢复超过_RTO_.md) |
| 023-005-013 | PITR 恢复到了错误时间点？ | 高级 | 场景题, PITR, 恢复 | [原题](./023-场景题/005-MySQL/013-PITR_恢复到了错误时间点_.md) |
| 023-005-015 | 热点行更新导致吞吐下降？ | 中级 | 场景题 | [原题](./023-场景题/005-MySQL/015-热点行更新导致吞吐下降_.md) |

### Redis

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-006-003 | Redis 内存淘汰导致命中率崩溃？ | 中级 | 场景题, Redis | [原题](./023-场景题/006-Redis/003-Redis_内存淘汰导致命中率崩溃_.md) |
| 023-006-004 | Redis BGSAVE Fork 延迟？ | 高级 | 场景题, Redis, BGSAVE, Fork, 延迟 | [原题](./023-场景题/006-Redis/004-Redis_BGSAVE_Fork_延迟_.md) |
| 023-006-005 | AOF Rewrite 撑满磁盘？ | 高级 | 场景题, AOF, Rewrite | [原题](./023-场景题/006-Redis/005-AOF_Rewrite_撑满磁盘_.md) |
| 023-006-006 | Redis 复制延迟与全量同步风暴？ | 高级 | 场景题, Redis, 延迟 | [原题](./023-场景题/006-Redis/006-Redis_复制延迟与全量同步风暴_.md) |
| 023-006-007 | Redis Sentinel 网络分区后的双主风险？ | 高级 | 场景题, Redis, Sentinel, 网络 | [原题](./023-场景题/006-Redis/007-Redis_Sentinel_网络分区后的双主风险_.md) |
| 023-006-008 | Redis Cluster Slot 迁移期间 MOVED/ASK 激增？ | 高级 | 场景题, Redis, Cluster, Slot, MOVED, ASK | [原题](./023-场景题/006-Redis/008-Redis_Cluster_Slot_迁移期间_MOVED_ASK_激增_.md) |
| 023-006-010 | 缓存雪崩压垮数据库？ | 高级 | 场景题, 缓存 | [原题](./023-场景题/006-Redis/010-缓存雪崩压垮数据库_.md) |

### 可观测性

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-007-001 | Elasticsearch RED 分片恢复？ | 高级 | 场景题, Elasticsearch, RED, 恢复 | [原题](./023-场景题/007-可观测性/001-Elasticsearch_RED_分片恢复_.md) |
| 023-007-003 | Elasticsearch Bulk 429 与采集积压？ | 中级 | 场景题, Elasticsearch, Bulk | [原题](./023-场景题/007-可观测性/003-Elasticsearch_Bulk_429_与采集积压_.md) |
| 023-007-005 | Filebeat Registry 重置造成重复与丢失？ | 中级 | 场景题, Filebeat, Registry | [原题](./023-场景题/007-可观测性/005-Filebeat_Registry_重置造成重复与丢失_.md) |
| 023-007-006 | Elasticsearch Mapping Explosion？ | 中级 | 场景题, Elasticsearch, Mapping, Explosion | [原题](./023-场景题/007-可观测性/006-Elasticsearch_Mapping_Explosion_.md) |
| 023-007-007 | ILM Rollover 卡住导致单索引过大？ | 中级 | 场景题, ILM, Rollover | [原题](./023-场景题/007-可观测性/007-ILM_Rollover_卡住导致单索引过大_.md) |
| 023-007-009 | 告警风暴掩盖真正故障？ | 中级 | 场景题, 告警, 故障 | [原题](./023-场景题/007-可观测性/009-告警风暴掩盖真正故障_.md) |
| 023-007-010 | Prometheus 高基数导致 OOM？ | 高级 | 场景题, Prometheus, OOM | [原题](./023-场景题/007-可观测性/010-Prometheus_高基数导致_OOM_.md) |
| 023-007-011 | Prometheus Targets 大面积 Down？ | 中级 | 场景题, Prometheus, Targets, Down | [原题](./023-场景题/007-可观测性/011-Prometheus_Targets_大面积_Down_.md) |
| 023-007-012 | Remote Write 队列积压？ | 高级 | 场景题, Remote, Write | [原题](./023-场景题/007-可观测性/012-Remote_Write_队列积压_.md) |
| 023-007-013 | Prometheus TSDB 磁盘即将满？ | 高级 | 场景题, Prometheus, TSDB | [原题](./023-场景题/007-可观测性/013-Prometheus_TSDB_磁盘即将满_.md) |
| 023-007-014 | Alertmanager HA 重复告警？ | 中级 | 场景题, Alertmanager, HA, 告警 | [原题](./023-场景题/007-可观测性/014-Alertmanager_HA_重复告警_.md) |
| 023-007-016 | PromQL 查询拖垮监控？ | 高级 | 场景题, PromQL, 监控 | [原题](./023-场景题/007-可观测性/016-PromQL_查询拖垮监控_.md) |
| 023-007-017 | Recording Rule 结果陈旧？ | 中级 | 场景题, Recording, Rule | [原题](./023-场景题/007-可观测性/017-Recording_Rule_结果陈旧_.md) |
| 023-007-018 | 故障期间监控也失明？ | 高级 | 场景题, 故障, 监控 | [原题](./023-场景题/007-可观测性/018-故障期间监控也失明_.md) |
| 023-007-024 | Zabbix Active Check 只有部分主机无数据？ | 中级 | 场景题, Zabbix, Active, Check | [原题](./023-场景题/007-可观测性/024-Zabbix_Active_Check_只有部分主机无数据_.md) |
| 023-007-025 | Zabbix History 表增长拖慢全平台？ | 高级 | 场景题, Zabbix, History | [原题](./023-场景题/007-可观测性/025-Zabbix_History_表增长拖慢全平台_.md) |
| 023-007-027 | VictoriaMetrics Retention 调整触发删除与 Merge 压力？ | 高级 | 场景题, VictoriaMetrics, Retention, Merge | [原题](./023-场景题/007-可观测性/027-VictoriaMetrics_Retention_调整触发删除与_Merge_压力_.md) |
| 023-007-028 | vmauth 路由错误造成租户串读？ | 高级 | 场景题, vmauth | [原题](./023-场景题/007-可观测性/028-vmauth_路由错误造成租户串读_.md) |
| 023-007-029 | VictoriaMetrics 备份成功但恢复后缺最后两小时？ | 高级 | 场景题, VictoriaMetrics, 备份, 恢复 | [原题](./023-场景题/007-可观测性/029-VictoriaMetrics_备份成功但恢复后缺最后两小时_.md) |
| 023-007-030 | vmstorage Merge 积压导致查询和写入互相争抢？ | 高级 | 场景题, vmstorage, Merge | [原题](./023-场景题/007-可观测性/030-vmstorage_Merge_积压导致查询和写入互相争抢_.md) |
| 023-007-031 | 单租户高基数拖慢整套 VictoriaMetrics？ | 高级 | 场景题, VictoriaMetrics | [原题](./023-场景题/007-可观测性/031-单租户高基数拖慢整套_VictoriaMetrics_.md) |
| 023-007-032 | vmagent 远写中断把本地队列磁盘撑满？ | 高级 | 场景题, vmagent | [原题](./023-场景题/007-可观测性/032-vmagent_远写中断把本地队列磁盘撑满_.md) |
| 023-007-033 | 根因查询工具超时却输出了确定结论？ | 高级 | 场景题 | [原题](./023-场景题/007-可观测性/033-根因查询工具超时却输出了确定结论_.md) |

### CI CD 与发布

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-008-001 | Ansible 变量优先级？ | 中级 | 场景题, Ansible | [原题](./023-场景题/008-CI_CD_与发布/001-Ansible_变量优先级_.md) |
| 023-008-003 | Ansible 幂等失效与重启风暴？ | 中级 | 场景题, Ansible | [原题](./023-场景题/008-CI_CD_与发布/003-Ansible_幂等失效与重启风暴_.md) |
| 023-008-007 | 数据库变更不向后兼容导致回滚受阻？ | 高级 | 场景题, 回滚 | [原题](./023-场景题/008-CI_CD_与发布/007-数据库变更不向后兼容导致回滚受阻_.md) |
| 023-008-008 | GitOps 持续回滚人工止损？ | 中级 | 场景题, GitOps, 回滚 | [原题](./023-场景题/008-CI_CD_与发布/008-GitOps_持续回滚人工止损_.md) |
| 023-008-009 | 金丝雀指标冲突是否继续发布？ | 中级 | 场景题, 发布 | [原题](./023-场景题/008-CI_CD_与发布/009-金丝雀指标冲突是否继续发布_.md) |
| 023-008-010 | 构建缓存污染进入生产制品？ | 高级 | 场景题, 缓存 | [原题](./023-场景题/008-CI_CD_与发布/010-构建缓存污染进入生产制品_.md) |
| 023-008-011 | 环境配置漂移导致仅生产失败？ | 中级 | 场景题 | [原题](./023-场景题/008-CI_CD_与发布/011-环境配置漂移导致仅生产失败_.md) |
| 023-008-013 | 回滚成功但业务仍未恢复？ | 中级 | 场景题, 回滚, 恢复 | [原题](./023-场景题/008-CI_CD_与发布/013-回滚成功但业务仍未恢复_.md) |
| 023-008-014 | 生产制品无法追溯到唯一提交？ | 高级 | 场景题 | [原题](./023-场景题/008-CI_CD_与发布/014-生产制品无法追溯到唯一提交_.md) |
| 023-008-015 | 流水线错误被 shell 管道吞掉？ | 中级 | 场景题, shell | [原题](./023-场景题/008-CI_CD_与发布/015-流水线错误被_shell_管道吞掉_.md) |
| 023-008-016 | 服务网格证书轮换后部分调用失败？ | 高级 | 场景题 | [原题](./023-场景题/008-CI_CD_与发布/016-服务网格证书轮换后部分调用失败_.md) |
| 023-008-017 | 同一镜像标签在节点内容不同？ | 中级 | 场景题 | [原题](./023-场景题/008-CI_CD_与发布/017-同一镜像标签在节点内容不同_.md) |
| 023-008-019 | Jenkins 队列积压但 Agent 看似在线？ | 中级 | 场景题, Jenkins, Agent | [原题](./023-场景题/008-CI_CD_与发布/019-Jenkins_队列积压但_Agent_看似在线_.md) |
| 023-008-021 | 共享库升级让大量 Pipeline 失败？ | 中级 | 场景题, Pipeline | [原题](./023-场景题/008-CI_CD_与发布/021-共享库升级让大量_Pipeline_失败_.md) |
| 023-008-022 | Jenkins 并发部署覆盖生产？ | 高级 | 场景题, Jenkins | [原题](./023-场景题/008-CI_CD_与发布/022-Jenkins_并发部署覆盖生产_.md) |
| 023-008-023 | Jenkins 插件升级后 Controller 无法启动？ | 高级 | 场景题, Jenkins, Controller | [原题](./023-场景题/008-CI_CD_与发布/023-Jenkins_插件升级后_Controller_无法启动_.md) |
| 023-008-024 | Jenkins Workspace 磁盘满与旧制品串用？ | 中级 | 场景题, Jenkins, Workspace | [原题](./023-场景题/008-CI_CD_与发布/024-Jenkins_Workspace_磁盘满与旧制品串用_.md) |
| 023-008-025 | Deployment Rollout 卡在 Readiness？ | 中级 | 场景题, Deployment, Rollout, Readiness | [原题](./023-场景题/008-CI_CD_与发布/025-Deployment_Rollout_卡在_Readiness_.md) |
| 023-008-029 | Python 重试风暴压垮外部 API？ | 中级 | 场景题, Python, API | [原题](./023-场景题/008-CI_CD_与发布/029-Python_重试风暴压垮外部_API_.md) |
| 023-008-031 | Python 脚本时区差导致误删日志？ | 中级 | 场景题, Python, 日志 | [原题](./023-场景题/008-CI_CD_与发布/031-Python_脚本时区差导致误删日志_.md) |
| 023-008-032 | Shell 未定义变量扩大删除范围？ | 高级 | 场景题, Shell | [原题](./023-场景题/008-CI_CD_与发布/032-Shell_未定义变量扩大删除范围_.md) |
| 023-008-034 | Cron 环境差异导致任务失败？ | 初级 | 场景题, Cron | [原题](./023-场景题/008-CI_CD_与发布/034-Cron_环境差异导致任务失败_.md) |
| 023-008-035 | 并行 SSH 执行部分成功？ | 高级 | 场景题, SSH | [原题](./023-场景题/008-CI_CD_与发布/035-并行_SSH_执行部分成功_.md) |
| 023-008-036 | Agent 在错误仓库和脏工作树修改？ | 高级 | 场景题, Agent | [原题](./023-场景题/008-CI_CD_与发布/036-Agent_在错误仓库和脏工作树修改_.md) |
| 023-008-037 | Agent 修复通过单测但真实运行仍失败？ | 中级 | 场景题, Agent | [原题](./023-场景题/008-CI_CD_与发布/037-Agent_修复通过单测但真实运行仍失败_.md) |
| 023-008-038 | Agent Structured Output 校验失败仍触发下游写操作？ | 高级 | 场景题, Agent, Structured, Output | [原题](./023-场景题/008-CI_CD_与发布/038-Agent_Structured_Output_校验失败仍触发下游写操作_.md) |
| 023-008-039 | JCasC 重启后覆盖了紧急权限修复？ | 高级 | 场景题, JCasC | [原题](./023-场景题/008-CI_CD_与发布/039-JCasC_重启后覆盖了紧急权限修复_.md) |
| 023-008-040 | 恢复 Agent Session 时沿用了过期审批？ | 高级 | 场景题, 恢复, Agent, Session | [原题](./023-场景题/008-CI_CD_与发布/040-恢复_Agent_Session_时沿用了过期审批_.md) |
| 023-008-041 | 过期 Runbook 让 Agent 使用已废弃参数？ | 高级 | 场景题, Runbook, Agent | [原题](./023-场景题/008-CI_CD_与发布/041-过期_Runbook_让_Agent_使用已废弃参数_.md) |
| 023-008-042 | 两个 Tekton PipelineRun 重叠 7 分钟，2/4 个镜像混入另一提交 | 中级 | 场景题, Tekton, PipelineRun | [原题](./023-场景题/008-CI_CD_与发布/042-两个_Tekton_PipelineRun_重叠_7_分钟_2_4_个镜像混入另一提.md) |
| 023-008-044 | 不可信 PR 运行后 10 分钟出现 47 次 Registry 异常调用，先停什么？ | 高级 | 场景题, PR, Registry | [原题](./023-场景题/008-CI_CD_与发布/044-不可信_PR_运行后_10_分钟出现_47_次_Registry_异常调用_先.md) |

### 云平台与架构

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-009-002 | EC2 CPU Credit 耗尽？ | 中级 | 场景题, EC2, CPU, Credit | [原题](./023-场景题/009-云平台与架构/002-EC2_CPU_Credit_耗尽_.md) |
| 023-009-003 | EBS Burst Balance 与写延迟？ | 中级 | 场景题, EBS, Burst, Balance, 延迟 | [原题](./023-场景题/009-云平台与架构/003-EBS_Burst_Balance_与写延迟_.md) |
| 023-009-005 | IAM Permission Boundary 导致发布 AccessDenied？ | 中级 | 场景题, IAM, Permission, Boundary, 发布, AccessDenied | [原题](./023-场景题/009-云平台与架构/005-IAM_Permission_Boundary_导致发布_AccessDenied_.md) |
| 023-009-006 | 跨 AZ 架构看似高可用但单 AZ 依赖？ | 高级 | 场景题, AZ, 架构, 高可用 | [原题](./023-场景题/009-云平台与架构/006-跨_AZ_架构看似高可用但单_AZ_依赖_.md) |
| 023-009-007 | AWS 数据传输费用异常？ | 高级 | 场景题, AWS | [原题](./023-场景题/009-云平台与架构/007-AWS_数据传输费用异常_.md) |
| 023-009-008 | Terraform State Lock 超时后的并发风险？ | 高级 | 场景题, Terraform, State, Lock | [原题](./023-场景题/009-云平台与架构/008-Terraform_State_Lock_超时后的并发风险_.md) |
| 023-009-009 | Terraform Drift 与手工资源变更？ | 中级 | 场景题, Terraform, Drift | [原题](./023-场景题/009-云平台与架构/009-Terraform_Drift_与手工资源变更_.md) |
| 023-009-010 | Terraform Module 升级扩大爆炸半径？ | 高级 | 场景题, Terraform, Module | [原题](./023-场景题/009-云平台与架构/010-Terraform_Module_升级扩大爆炸半径_.md) |
| 023-009-011 | 多可用区容量不足导致故障转移失败？ | 高级 | 场景题, 容量, 故障 | [原题](./023-场景题/009-云平台与架构/011-多可用区容量不足导致故障转移失败_.md) |
| 023-009-013 | 配置与 Secret 滚动不同步？ | 中级 | 场景题, Secret | [原题](./023-场景题/009-云平台与架构/013-配置与_Secret_滚动不同步_.md) |
| 023-009-014 | MongoDB Replica Set 选主反复？ | 高级 | 场景题, MongoDB, Replica, Set | [原题](./023-场景题/009-云平台与架构/014-MongoDB_Replica_Set_选主反复_.md) |
| 023-009-016 | Consul ACL Token 轮换后服务发现大面积 403？ | 高级 | 场景题, Consul, ACL, Token | [原题](./023-场景题/009-云平台与架构/016-Consul_ACL_Token_轮换后服务发现大面积_403_.md) |
| 023-009-018 | Consul Blocking Query 回退导致配置刷新风暴？ | 高级 | 场景题, Consul, Blocking, Query | [原题](./023-场景题/009-云平台与架构/018-Consul_Blocking_Query_回退导致配置刷新风暴_.md) |

### 综合故障与事故响应

| ID | 题目 | 难度 | 标签 | 路径 |
|---|---|---|---|---|
| 023-010-001 | 事故中多个团队同时操作扩大故障？ | 高级 | 场景题, 故障 | [原题](./023-场景题/010-综合故障与事故响应/001-事故中多个团队同时操作扩大故障_.md) |
| 023-010-002 | 备份存在但恢复演练失败？ | 高级 | 场景题, 备份, 恢复 | [原题](./023-场景题/010-综合故障与事故响应/002-备份存在但恢复演练失败_.md) |
| 023-010-005 | 疑似勒索软件时先隔离还是保留证据？ | 高级 | 场景题 | [原题](./023-场景题/010-综合故障与事故响应/005-疑似勒索软件时先隔离还是保留证据_.md) |
| 023-010-006 | 生产发现高危依赖但无现成补丁？ | 高级 | 场景题 | [原题](./023-场景题/010-综合故障与事故响应/006-生产发现高危依赖但无现成补丁_.md) |
| 023-010-007 | 复盘结论只有重启解决？ | 中级 | 场景题 | [原题](./023-场景题/010-综合故障与事故响应/007-复盘结论只有重启解决_.md) |
| 023-010-008 | Agent 请求执行高风险命令且输出含秘密？ | 高级 | 场景题, Agent | [原题](./023-场景题/010-综合故障与事故响应/008-Agent_请求执行高风险命令且输出含秘密_.md) |
| 023-010-010 | 日志里的提示注入诱导 Agent 删除资源？ | 高级 | 场景题, 日志, Agent | [原题](./023-场景题/010-综合故障与事故响应/010-日志里的提示注入诱导_Agent_删除资源_.md) |
| 023-010-011 | AIOps 面对冲突证据仍被要求自动修复？ | 高级 | 场景题, AIOps | [原题](./023-场景题/010-综合故障与事故响应/011-AIOps_面对冲突证据仍被要求自动修复_.md) |
