# systemd 服务管理和自定义 unit 如何落地？

# 题目：systemd 服务管理和自定义 unit 如何落地？

## 面试官考察点

- 是否掌握 `systemctl`、`journalctl`、unit 文件、enable/start/restart 的区别。
- 是否能写出生产级 service unit，包含用户、目录、环境、重启、资源和安全限制。
- 是否理解 systemd 相比 sysvinit 的 unit 依赖、并行启动、journald 和 cgroup 管理。

## 回答思路

1. 先说明 systemd 是 PID 1 和服务管理体系，`systemctl` 是管理入口。
2. 再讲 unit 位置、三段结构和常用字段。
3. 最后给出创建、加载、启动、自启、排障和生产风险控制流程。

## 标准答案

systemd 是现代 Linux 常见的系统和服务管理器，作为 PID 1 负责初始化系统、解析 unit 依赖、启动服务、记录日志、通过 cgroup 跟踪服务进程树，并回收孤儿进程。它相比 sysvinit 的顺序脚本更擅长表达依赖、并行启动、按需激活、统一日志和资源限制。日常命令中，`start` 是立即启动，`stop` 是停止，`restart` 是重启，`reload` 是让服务重读配置，`enable` 是设置开机自启，`daemon-reload` 是让 systemd 重新读取 unit 文件。

自定义 service 通常放在 `/etc/systemd/system/app.service`，包自带 unit 多在 `/usr/lib/systemd/system` 或 `/lib/systemd/system`，管理员覆盖建议使用 `systemctl edit app.service` 生成 drop-in。生产 unit 至少要有 `[Unit]`、`[Service]`、`[Install]` 三段：`After=`/`Wants=` 描述依赖和启动顺序；`User=`、`Group=`、`WorkingDirectory=`、`EnvironmentFile=`、`ExecStart=` 描述运行方式；`Restart=on-failure`、`RestartSec=`、`TimeoutStopSec=`、`LimitNOFILE=`、`TasksMax=`、`MemoryMax=`、`NoNewPrivileges=` 等控制恢复、资源和安全。

落地流程是写 unit，执行 `systemd-analyze verify` 校验，`systemctl daemon-reload` 加载，`systemctl enable --now app.service` 设置自启并启动。排障看 `systemctl status` 的 `Loaded`、`Active`、`Main PID`、退出码和最近日志，再用 `journalctl -u app.service -b` 看启动过程。手动运行正常但 service 失败，常见原因是工作目录、环境变量、PATH、权限、运行用户、文件描述符限制和动态库路径不同。

## 简短回答

systemd 用 unit 管服务，`systemctl start/stop/restart/status/enable` 管生命周期，`journalctl -u` 看日志。自定义 service 要写清运行用户、工作目录、启动命令、依赖、重启策略、资源限制和安全限制；改 unit 后先 `daemon-reload`，再 restart 或 reload 服务。

## 实战场景

Go API 最初用 root 和 nohup 启动，崩溃后没人拉起。改成 `app.service`：`User=app`、`WorkingDirectory=/opt/app/current`、`ExecStart=/opt/app/current/bin/app`、`Restart=on-failure`、`LimitNOFILE=65535`、`EnvironmentFile=-/etc/app/app.env`，发布后用 `journalctl -u app.service` 查日志。

## 常见追问

### 追问 1：`After=` 和 `Requires=` 有什么区别？

`After=` 只描述启动顺序，不会自动拉起依赖；`Requires=` 是强依赖，依赖失败会影响当前服务。实际常把 `After=` 与 `Wants=` 或 `Requires=` 组合使用。

### 追问 2：`daemon-reload` 会重启业务吗？

不会。它只让 systemd 重新读取 unit 配置。业务进程仍按旧配置运行，通常还需要 `systemctl restart app.service` 或服务自身支持的 `reload`。

### 追问 3：如何配置崩溃后自动拉起和开机自启？

崩溃拉起用 `[Service]` 里的 `Restart=on-failure`、`RestartSec=`，开机自启用 `[Install] WantedBy=multi-user.target` 并执行 `systemctl enable app.service`。

## 易错点

- 把 `enable` 当成立即启动，把 `start` 当成开机自启。
- 改了 unit 文件忘记 `systemctl daemon-reload`。
- 只写 `ExecStart`，没有运行用户、工作目录、日志、重启和资源限制。
- 认为 `systemctl status active` 就等于业务健康，没看健康接口和业务指标。

## 相关命令 / 配置 / 示例

```ini
[Unit]
Description=Example API
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=app
Group=app
WorkingDirectory=/opt/app/current
EnvironmentFile=-/etc/app/app.env
ExecStart=/opt/app/current/bin/app
Restart=on-failure
RestartSec=5s
TimeoutStopSec=30s
LimitNOFILE=65535
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
```

```bash
systemd-analyze verify /etc/systemd/system/app.service
systemctl daemon-reload
systemctl enable --now app.service
systemctl status app.service --no-pager
systemctl show app.service -p MainPID -p ControlGroup -p Restart -p LimitNOFILE
journalctl -u app.service -b --no-pager
systemctl edit app.service
```
