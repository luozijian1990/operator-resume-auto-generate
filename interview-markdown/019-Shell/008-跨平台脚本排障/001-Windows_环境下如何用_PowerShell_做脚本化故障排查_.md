# Windows 环境下如何用 PowerShell 做脚本化故障排查？

# 题目：Windows 环境下如何用 PowerShell 做脚本化故障排查？

## 面试官考察点

- 是否能用 PowerShell 查看进程、服务、事件日志和网络连接。
- 是否理解 PowerShell 输出对象，不是纯文本管道。
- 是否能把 Windows 排障结果和 Linux Shell 思路对应起来。

## 回答思路

1. 先按进程、服务、日志、网络和系统资源分层排查。
2. 再说明 PowerShell 管道传递对象，可筛选属性。
3. 最后补充权限、执行策略和远程排障边界。

## 标准答案

PowerShell 在 Windows 排障中相当于 Shell 加对象管道。常用入口包括 `Get-Process` 查看进程和 CPU/内存，`Get-Service` 查看服务状态，`Get-EventLog` 或 `Get-WinEvent` 查看系统和应用事件，`Get-NetTCPConnection` 查看网络连接，`Test-NetConnection` 检查端口连通，`Get-ComputerInfo` 查看系统信息。

和 Linux 文本管道不同，PowerShell 管道传递的是对象。可以用 `Where-Object` 过滤，用 `Select-Object` 选择属性，用 `Sort-Object` 排序。例如找 CPU 高的进程：`Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name,Id,CPU,WS`。查看失败服务：`Get-Service | Where-Object Status -ne 'Running'`。

生产排障还要考虑管理员权限、执行策略、远程 WinRM 权限和日志保全。不要随意运行网上脚本；执行前确认签名、来源和影响范围。

## 简短回答

PowerShell 排障用 `Get-Process`、`Get-Service`、`Get-WinEvent`、`Get-NetTCPConnection`、`Test-NetConnection`。它的管道传对象，可用 Where/Select/Sort 精确筛选。

## 实战场景

Windows 业务服务不可用，先用 `Get-Service` 看服务状态，再用 `Get-WinEvent` 查应用错误，用 `Test-NetConnection` 验证依赖端口。

## 常见追问

### 追问 1：PowerShell 管道和 Bash 管道最大区别？

PowerShell 传递对象和属性，Bash 通常传递文本流。

### 追问 2：如何查看端口连通？

使用 `Test-NetConnection host -Port 443`，本机连接可用 `Get-NetTCPConnection`。

### 追问 3：执行策略是不是安全边界？

ExecutionPolicy 是防误操作机制，不是完整安全边界；仍需权限控制、签名和审计。

## 易错点

- 把 PowerShell 输出当纯文本硬 grep，忽略对象属性。
- 没有管理员权限导致排障结果不完整。
- 未经验证执行远程下载脚本。

## 相关命令 / 配置 / 示例

```powershell
Get-Process | Sort-Object CPU -Descending | Select-Object -First 10 Name,Id,CPU,WS
Get-Service | Where-Object {$_.Status -ne 'Running'} | Select-Object Name,Status,StartType
Get-WinEvent -LogName System -MaxEvents 50 | Select-Object TimeCreated,ProviderName,Id,LevelDisplayName,Message
Test-NetConnection db01.example.com -Port 1433
```
