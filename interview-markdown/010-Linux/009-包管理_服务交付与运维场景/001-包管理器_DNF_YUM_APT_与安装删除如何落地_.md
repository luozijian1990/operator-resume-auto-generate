# 包管理器、DNF/YUM/APT 与安装删除如何落地？

# 题目：包管理器、DNF/YUM/APT 与安装删除如何落地？

## 面试官考察点

- 是否能区分 RPM/DEB 包格式、rpm/dpkg 底层工具和 yum/dnf/apt 高层包管理器。
- 是否知道包管理器解决依赖、仓库、签名、升级、删除、事务记录和回滚线索。
- 是否能把安装删除动作放进生产发布、变更窗口、依赖冲突和服务验证流程里。

## 回答思路

1. 先按发行版识别包管理体系：RHEL/Rocky/Alma/Fedora 用 RPM/DNF/YUM，Debian/Ubuntu 用 DEB/APT。
2. 再说明包管理器相对归档包的价值：依赖解析、文件归属、签名校验、生命周期和事务历史。
3. 最后落到生产操作：查版本、查仓库、模拟或评估依赖、安装/升级/删除、重启服务、验证和回滚。

## 标准答案

Linux 上安装软件要先确认发行版和包体系。RHEL、CentOS Stream、Rocky Linux、AlmaLinux、Fedora 常见是 RPM 包格式，底层用 `rpm` 查询本机数据库，在线安装、升级和删除通常用 `dnf` 或旧系统上的 `yum`。Debian、Ubuntu 使用 DEB 包格式，底层用 `dpkg`，日常安装和依赖解析用 `apt` 或 `apt-get`。SUSE 系还会使用 zypper。

包管理器的价值不只是把文件复制到系统里。它会从仓库元数据里解析依赖关系，检查版本约束和冲突，校验包签名，执行安装前后脚本，登记文件清单和包元数据，并保留事务历史。用一个 `tar.gz` 直接展开也能放文件，但不会自动处理依赖、冲突、升级路径、卸载清单、配置文件保护和安全更新。生产环境需要能回答“这个文件是谁装的、这个版本来自哪个仓库、升级改了哪些包、失败后怎么回退”，这就是包管理器的边界。

安装前我会先查系统和仓库状态，例如 `cat /etc/os-release`、`dnf repolist`、`yum list available nginx`、`apt-cache policy nginx`。RHEL 系安装可用 `dnf install nginx`，旧系统用 `yum install nginx`；Ubuntu 用 `apt update` 后 `apt install nginx`。删除时 RHEL 系用 `dnf remove nginx` 或 `yum remove nginx`，Debian 系用 `apt remove nginx`，如果要连配置文件一起清掉才考虑 `apt purge nginx`。高风险升级前要看依赖变更和历史记录，RHEL 系可以用 `yum history`、`dnf history` 追踪事务，Ubuntu 可看 `/var/log/apt/history.log`。

生产安装删除不能只看命令退出码。服务类软件装完要确认配置文件、监听端口、systemd unit、日志和健康检查，例如 `systemctl status nginx`、`ss -lntp`、`journalctl -u nginx`。删除前要确认有没有业务进程、定时任务、配置引用、共享库依赖和回滚包。涉及核心库、OpenSSL、glibc、systemd、内核、数据库客户端这类包时，必须进入变更窗口，先灰度一台或一组，确认依赖和业务探活，再扩大范围。

## 简短回答

RHEL 系用 RPM 包和 `dnf/yum`，Debian/Ubuntu 用 DEB 包和 `apt`。包管理器负责依赖解析、仓库来源、签名校验、文件清单、安装脚本、升级删除和事务历史，比直接解压归档更适合生产。安装删除前要查版本和仓库，执行后用 `systemctl`、日志、端口和业务健康检查验证。

## 实战场景

要在 50 台 Rocky Linux 上升级 Nginx，先在灰度机器执行 `dnf info nginx` 和 `dnf repoquery --requires nginx` 看来源与依赖，再 `dnf upgrade nginx`。升级后验证 `nginx -t`、`systemctl reload nginx`、`curl -I` 和错误率。如果新包依赖和内部模块不兼容，暂停批量发布，用 `dnf history info <ID>` 确认事务并按预案回退。

## 常见追问

### 追问 1：`rpm` 和 `dnf/yum` 有什么区别？

`rpm` 直接操作本机 RPM 数据库和单个 rpm 包，适合查询、校验、安装本地包；`dnf/yum` 是高层包管理器，会访问仓库、解析依赖、处理事务和记录历史。生产在线安装优先用 `dnf/yum`，不要拿一堆 rpm 手工乱装。

### 追问 2：APT 里 `remove` 和 `purge` 有什么区别？

`apt remove` 删除软件包主体，通常保留配置文件；`apt purge` 会删除包和系统级配置文件。生产上如果只是回退或重装，先不要随意 `purge`，避免丢失可恢复配置。

### 追问 3：为什么直接解压 tar 包发布有风险？

解压归档不会登记文件归属、依赖、签名、脚本和卸载清单，也不会进入系统补丁和漏洞管理流程。它适合源码包、中间制品或独立应用目录，但系统级软件和共享库更应该进入包管理或受控发布流程。

## 易错点

- 不确认发行版就混用 `yum`、`dnf`、`apt`、`rpm`、`dpkg`。
- 在生产直接升级核心库，没有依赖评估、灰度、维护窗口和回滚包。
- 删除服务包前不确认 systemd unit、配置、数据目录、定时任务和业务引用。

## 相关命令 / 配置 / 示例

```bash
cat /etc/os-release
rpm -qa | head
rpm -qi nginx
dnf repolist
dnf info nginx
dnf install nginx
dnf remove nginx
yum history
dnf history
apt update
apt-cache policy nginx
apt install nginx
apt remove nginx
systemctl status nginx --no-pager
journalctl -u nginx -n 100 --no-pager
```
