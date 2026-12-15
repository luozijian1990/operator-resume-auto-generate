# Zabbix Agent 如何批量安装和统一下发配置？

# 题目：Zabbix Agent 如何批量安装和统一下发配置？

## 面试官考察点

- 是否能用自动化工具批量安装 Agent 和下发统一配置。
- 是否能配合自动注册动作完成模板和分组绑定。
- 是否能处理不同环境、Proxy 和 HostMetadata 差异。

## 回答思路

1. 先标准化安装包源和配置模板。
2. 再用 Ansible/Salt/脚本批量下发 Agent。
3. 最后用自动注册、分组和模板验证接入结果。

## 标准答案

Zabbix 客户端批量安装的核心是标准化和自动注册。先准备统一的软件源、Agent 配置模板、Server/ServerActive、HostnameItem 或 HostMetadata，然后通过 Ansible、SaltStack、Puppet、脚本或镜像初始化批量安装 zabbix-agent2。

不同环境要参数化：生产/测试使用不同 Proxy，Linux/Windows 使用不同安装方式，业务角色通过 HostMetadata 或主机标签区分。Zabbix 前端配置自动注册 Action，根据 HostMetadata 自动加入 Host Group、链接 Template、设置权限和告警路由。

批量接入后必须验证覆盖率和数据质量。看自动注册是否创建重复主机、模板是否正确、Latest data 是否更新、Agent 日志是否有拒绝和 Hostname 冲突。

## 简短回答

批量安装 Agent 用 Ansible/Salt/脚本统一下发配置，再通过 HostMetadata 和自动注册 Action 自动分组、链接模板。关键是参数化 Proxy、环境和角色，并验证 Latest data。

## 实战场景

新机初始化时写入 HostMetadata=prod,linux,nginx，Agent 主动连接 Proxy，Zabbix 自动注册后链接 Linux 和 Nginx 模板。

## 常见追问

### 追问 1：批量接入最怕什么？

重复主机、HostMetadata 不规范、模板错挂和无数据未发现。

### 追问 2：为什么推荐主动模式配自动注册？

跨网络和大规模接入更容易穿透网络边界，中心不必主动连每台主机。

### 追问 3：如何验证批量接入成功？

看主机数量、分组模板、Latest data、Agent 日志和未支持 item。

## 易错点

- 每台主机手工创建配置。
- HostMetadata 没规范导致动作匹配错。
- 只看主机创建成功，不看指标入库。

## 相关命令 / 配置 / 示例

```bash
ansible all -m shell -a "systemctl status zabbix-agent2"
grep HostMetadata /etc/zabbix/zabbix_agent2.conf
tail -f /var/log/zabbix/zabbix_agent2.log
# Web UI: Configuration -> Actions -> Autoregistration
```
