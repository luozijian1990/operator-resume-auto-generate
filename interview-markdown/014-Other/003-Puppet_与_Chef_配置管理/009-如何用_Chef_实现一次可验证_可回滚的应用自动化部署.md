# 如何用 Chef 实现一次可验证、可回滚的应用自动化部署？

# 题目：如何用 Chef 实现一次可验证、可回滚的应用自动化部署？

## 面试官考察点

- 是否能把依赖安装、包分发、配置渲染、服务管理和健康检查串起来。
- 是否关注幂等、版本、回滚、灰度和部署验证。
- 是否知道 Chef 部署不等于简单执行复制和重启命令。

## 回答思路

1. 先说明 Chef 部署应用的资源链路。
2. 再讲 cookbook、artifact、template、service 和 health check。
3. 最后补充版本管理、灰度、回滚和失败处理。

## 标准答案

Chef 实现应用自动化部署时，应把部署流程拆成幂等资源：安装系统依赖和运行时，创建用户和目录，下载或解压指定版本 artifact，渲染配置模板，管理 systemd 服务，执行数据库迁移或预检查，启动服务并做健康检查。Recipe 里要避免无条件重启，配置或 artifact 变化时再通知服务。

版本管理是部署可靠性的核心。Artifact 应带版本号和校验和，cookbook 或 environment 明确目标版本；配置参数来自 attributes、data bag 或密钥系统；部署前检查磁盘、端口、依赖服务和权限。健康检查可以用 HTTP 接口、端口探测、进程状态和日志关键字综合判断。

回滚要提前设计。保留上一版本 artifact 和配置，服务启动失败时可以恢复 symlink 指向旧版本，或者通过环境约束回退 cookbook/app 版本。生产推广要灰度执行，观察错误率、延迟、CPU、内存和日志，再扩大范围。

## 简短回答

Chef 部署应用要用资源化方式管理依赖、版本包、配置、服务和健康检查。关键是 artifact 版本、幂等、灰度、失败回滚和部署后验证。

## 实战场景

部署 Java 应用时，Chef 下载指定 jar 到版本目录，更新 `current` symlink，渲染 systemd unit 和配置，重启服务后调用健康检查接口。失败则回滚 symlink 到上一版本并恢复配置。

## 常见追问

### 追问 1：如何避免每次 chef-client 都重启应用？

只在 artifact 或配置资源变化时通过 notification 触发重启。

### 追问 2：部署密钥怎么管理？

使用 data bag 加密、Vault 或密钥管理系统，不要写在 cookbook 明文中。

### 追问 3：部署成功怎么定义？

不只是进程启动，还要健康检查、日志无错误、核心接口和监控指标正常。

## 易错点

- Recipe 中无条件重启服务。
- Artifact 没有版本和校验。
- 没有回滚路径和健康检查。

## 相关命令 / 配置 / 示例

```ruby
remote_file "/opt/myapp/releases/#{node['myapp']['version']}.jar" do
  source node['myapp']['artifact_url']
  checksum node['myapp']['checksum']
end

link '/opt/myapp/current.jar' do
  to "/opt/myapp/releases/#{node['myapp']['version']}.jar"
  notifies :restart, 'service[myapp]', :delayed
end

service 'myapp' do
  action [:enable, :start]
end
```
