# LNMP 网站环境一键部署脚本如何做到幂等和可验证？

# 题目：LNMP 网站环境一键部署脚本如何做到幂等和可验证？

## 面试官考察点

- 是否理解 LNMP 包含 Linux、Nginx、MySQL/MariaDB、PHP-FPM。
- 是否能处理包安装、配置、启动、开机自启和健康检查。
- 是否知道一键部署要幂等、可重复执行、可审计。

## 回答思路

1. 先确认系统版本、包管理器和组件版本。
2. 再分步骤安装配置并检查当前状态。
3. 最后用端口、服务状态和 PHP 页面验证。

## 标准答案

LNMP 一键部署脚本要先判断系统发行版、包管理器、架构和网络源，然后安装 Nginx、MariaDB/MySQL、PHP-FPM 及常用扩展。脚本应幂等：包已安装则跳过，配置文件存在则备份后按模板更新，服务已启用则不重复添加，数据库初始化只在首次执行。

配置阶段包括 Nginx server block、PHP-FPM socket 或 TCP 监听、权限用户、站点根目录、MySQL 安全初始化、防火墙端口和 SELinux/AppArmor 影响。每一步执行后都要校验：`nginx -t`、`php-fpm -t`、`systemctl is-active`、`ss -lntp`、访问 PHP info 或健康页。

生产中不建议把数据库 root 密码、站点私钥写死在脚本里。更成熟的做法是 Ansible 或镜像化部署；Shell 一键脚本适合实验环境、标准化初始化或离线交付。

## 简短回答

LNMP 部署要识别系统，幂等安装 Nginx/MySQL/PHP-FPM，模板化配置，启动并设置自启，用 `nginx -t`、`php-fpm -t`、端口和健康页验证。

## 实战场景

交付测试环境时，一键脚本在新机器上安装 LNMP，重复执行不会覆盖业务配置，只更新受控模板并输出验证报告。

## 常见追问

### 追问 1：为什么强调幂等？

部署脚本经常因失败重跑或批量执行，幂等能避免重复创建、重复修改和状态漂移。

### 追问 2：如何处理不同发行版？

检测 `/etc/os-release` 和包管理器，按版本分支；复杂差异建议用 Ansible 角色。

### 追问 3：部署后验证哪些点？

服务 active、端口监听、配置语法、PHP-FPM 连通、数据库登录和 HTTP 健康页。

## 易错点

- 脚本重复执行覆盖已有配置和数据。
- 明文数据库密码硬编码。
- 安装完成不做端到端访问验证。

## 相关命令 / 配置 / 示例

```bash
set -euo pipefail

if command -v dnf >/dev/null; then
  dnf install -y nginx mariadb-server php-fpm php-mysqlnd
else
  apt-get update
  apt-get install -y nginx mariadb-server php-fpm php-mysql
fi

nginx -t
systemctl enable --now nginx mariadb php-fpm
systemctl is-active --quiet nginx
ss -lntp | grep -E ':80\b'
```
