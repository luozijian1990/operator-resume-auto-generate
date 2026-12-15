# 如何用 Python 采集 CPU、内存、磁盘和网络指标？

# 题目：如何用 Python 采集 CPU、内存、磁盘和网络指标？

## 面试官考察点

- 是否知道 `psutil` 是主机资源采集常用库。
- 是否能说明指标含义、采样窗口和平台差异。
- 是否能把采集结果输出给监控系统或日志。

## 回答思路

1. 先列出 CPU、内存、磁盘、网络采集 API。
2. 再解释采样间隔和指标单位。
3. 最后补充异常处理、权限和监控上报。

## 标准答案

Python 采集主机资源常用 `psutil`。CPU 可以用 `cpu_percent(interval=1)`，内存用 `virtual_memory()`，磁盘用 `disk_usage()` 和 `disk_io_counters()`，网络用 `net_io_counters()`。这些指标要明确单位和采样窗口，例如网络速率需要两次采样求差值。

生产采集脚本要处理权限、挂载点不存在、容器内视图和平台差异。结果应结构化输出到 stdout、日志、Prometheus textfile collector、Pushgateway 或监控 API，并记录采集耗时和错误，避免采集失败时静默丢数据。

## 简短回答

`psutil` 可采集 CPU、内存、磁盘和网络。要注意采样窗口、单位、权限、容器视图和结构化上报。

## 实战场景

轻量巡检 agent 每分钟采集主机资源，用 JSON 输出给中心端汇总并设置阈值告警。

## 常见追问

### 追问 1：网络使用率怎么计算？

用两次 `net_io_counters()` 的字节差除以时间间隔。

### 追问 2：容器里采到的是宿主机还是容器指标？

取决于运行环境和 cgroup 支持，必须验证采集口径。

### 追问 3：采集失败怎么处理？

记录错误、返回明确状态，并避免影响其他指标采集。

## 易错点

- 把累计网络字节数当成实时速率。
- 不记录采集失败原因。
- 忽略容器和宿主机指标口径差异。

## 相关命令 / 配置 / 示例

```python
import psutil

                    def collect():
                        return {
                            "cpu_percent": psutil.cpu_percent(interval=1),
                            "mem_percent": psutil.virtual_memory().percent,
                            "root_percent": psutil.disk_usage("/").percent,
                        }
```
