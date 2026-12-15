# Terraform provisioner 能做什么，为什么常被替代为 cloud-init？

# 题目：Terraform provisioner 能做什么，为什么常被替代为 cloud-init？

## 面试官考察点

- 是否知道 provisioner 用于资源创建或销毁阶段执行附加动作。
- 是否能列举文件复制、远程脚本、配置管理触发等典型用途。
- 是否理解 provisioner 非声明式、可观测性差，常被 cloud-init 或镜像流水线替代。

## 回答思路

1. 先定义 provisioner 是 Terraform 资源生命周期上的命令执行补充。
2. 再说明它能完成哪些初始化或集成动作。
3. 最后解释为什么生产中优先使用 cloud-init、Packer、Ansible 或云原生机制。

## 标准答案

Terraform provisioner 用来在资源创建或销毁时执行额外动作，例如把文件复制到新建虚拟机、通过 SSH 执行初始化命令、调用本地脚本通知外部系统，或触发 Ansible、Chef、Puppet 等配置管理。它适合处理 provider 没有原生资源模型覆盖的少量收尾动作，尤其是临时实验或迁移阶段。

但 provisioner 不是 Terraform 的主干能力。Terraform 的强项是声明资源期望状态，而 provisioner 执行的是命令副作用；plan 阶段通常无法准确展示脚本会改什么，失败重试和幂等性也依赖脚本自己保证。网络连通、SSH 密钥、主机启动时间、包仓库波动都会让 apply 变得不稳定。创建成功但 provisioner 失败时，资源还可能被标记为 tainted，下一次 apply 触发替换。

因此虚拟机初始化更常用 cloud-init、user data、镜像流水线或配置管理工具。cloud-init 在实例首次启动时由云平台注入，生命周期更贴近操作系统启动，不要求 Terraform runner 能 SSH 到主机；Packer 可以预烘焙镜像，减少上线时安装软件；Ansible 等工具可在 Terraform 之后单独处理配置。只有在确实没有更合适机制时，才把 provisioner 作为最后手段。

## 简短回答

provisioner 可以在资源创建或销毁时复制文件、执行本地或远程命令。但它的副作用难以在 plan 中表达，失败和重试也不稳定，所以生产初始化通常优先用 cloud-init、镜像或配置管理工具。

## 实战场景

早期项目用 `remote-exec` 在新 VM 上安装 Nginx，后来因为 SSH 偶发失败导致 apply 不稳定。团队改为把启动脚本放进 `user_data`，基础软件进 Packer 镜像，Terraform 只负责创建实例和注入参数。

## 常见追问

### 追问 1：provisioner 是否完全不能用？

不是。临时迁移、一次性外部通知、实验环境或 provider 缺失能力时可以使用。但要控制范围，保证脚本幂等，并明确失败后的恢复路径。

### 追问 2：cloud-init 比 remote-exec 稳在哪里？

cloud-init 由实例启动流程执行，不依赖 Terraform runner 到实例的 SSH 连通性。日志也在实例内，可与镜像和启动模板结合，更符合云主机初始化模型。

### 追问 3：provisioner 失败后为什么会影响下一次 apply？

如果资源已创建但配置步骤失败，Terraform 可能认为该资源不完整，将其标记为需要替换。下一次 apply 可能销毁重建，而不是只重跑脚本。

## 易错点

- 把应用部署和长期配置管理都塞进 Terraform provisioner。
- 脚本不幂等，重复 apply 时创建重复用户、重复写配置或重复注册服务。
- 没有收集实例内日志，只看 Terraform 输出排查初始化失败。

## 相关命令 / 配置 / 示例

```hcl
resource "aws_instance" "web" {
  ami           = var.ami_id
  instance_type = "t3.micro"

  user_data = <<-CLOUD_INIT
    #cloud-config
    packages:
      - nginx
    runcmd:
      - systemctl enable --now nginx
  CLOUD_INIT
}
```
