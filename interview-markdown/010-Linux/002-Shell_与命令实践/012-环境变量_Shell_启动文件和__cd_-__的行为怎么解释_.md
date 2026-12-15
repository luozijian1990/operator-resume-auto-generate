# 环境变量、Shell 启动文件和 `cd -` 的行为怎么解释？

# 题目：环境变量、Shell 启动文件和 `cd -` 的行为怎么解释？

## 面试官考察点

- 是否能区分 shell 变量和环境变量。
- 是否理解 `/etc/profile`、`~/.bash_profile`、`~/.bashrc`、`/etc/bashrc` 的常见加载时机。
- 是否知道 `cd -` 依赖 `OLDPWD`，并能解释登录后变量覆盖顺序。

## 回答思路

1. 先说明 `name=value` 是 shell 变量，`export name=value` 才会传给子进程。
2. 再按登录/非登录、交互/非交互说明启动文件。
3. 最后结合 PATH、代理、应用配置给出生产注意事项。

## 标准答案

环境变量是进程环境的一部分，会传给子进程。`x=2` 只是当前 shell 变量，`export x=2` 后子进程才能通过环境看到。查看环境变量可用 `env`、`printenv`，查看 shell 当前变量可用 `set`。创建变量可写 `export APP_ENV=prod`，临时只给一个命令使用可写 `APP_ENV=prod /opt/app/bin/start`。

Bash 启动文件加载顺序和模式有关。登录 shell 通常读取 `/etc/profile`，再读取用户的 `~/.bash_profile`、`~/.bash_login` 或 `~/.profile` 之一；交互非登录 shell 读取 `~/.bashrc`，很多发行版会让 `~/.bash_profile` 再 source `~/.bashrc`。`/etc/bashrc` 或 `/etc/bash.bashrc` 常被 `~/.bashrc` 间接加载。若 `/etc/bashrc` 定义 `x=2`，`~/.bashrc` 后定义 `x=6`，在后者确实被加载的交互 Bash 中最终通常是 6；但登录方式和发行版脚本会影响结果，应用 `echo "$x"` 和 `declare -p x` 验证。

`cd -` 会切换到上一个目录并打印路径，核心依赖 shell 维护的 `PWD` 和 `OLDPWD`。执行 `cd /var/log` 后，原目录进入 `OLDPWD`；再 `cd -` 就回到 `OLDPWD`。生产脚本不要依赖人工 shell 的 `cd -` 状态，应用 `pushd/popd` 或保存变量 `old=$PWD; cd "$workdir"; ...; cd "$old"`，并处理 `cd` 失败。

## 简短回答

shell 变量只在当前 shell 内，`export` 后才是子进程可见的环境变量。启动文件加载取决于 shell 模式。`cd -` 使用 `OLDPWD` 回到上一个目录，脚本中应显式保存目录并检查 `cd` 结果。

## 实战场景

systemd 服务读取不到登录 shell 中的 `JAVA_HOME`，因为服务不加载 `~/.bashrc`。应在 unit 的 `Environment=`、`EnvironmentFile=` 或应用配置文件中显式声明，而不是依赖用户登录环境。

## 常见追问

### 追问 1：`VAR=value cmd` 和 `export VAR=value; cmd` 有什么区别？

前者只给这一条命令及其子进程设置变量；后者会影响当前 shell 后续启动的所有子进程。

### 追问 2：为什么 cron 中环境变量不生效？

cron 不会加载完整登录环境，PATH 和自定义变量都很少；应在 crontab 或脚本中显式设置。

### 追问 3：`cd -` 为什么会打印路径？

Bash 的 `cd -` 等价于切换到 `$OLDPWD`，并把切换后的目录打印到 stdout，便于交互确认。

## 易错点

- 在脚本中只写 `APP_ENV=prod`，却期待子进程读取到。
- 把 `.bashrc` 当成所有执行环境都会加载的配置。
- `cd "$dir"` 失败后继续在错误目录执行删除或生成文件。

## 相关命令 / 配置 / 示例

```bash
env | sort
printenv PATH
export APP_ENV=prod
APP_ENV=prod /opt/app/bin/start
declare -p PWD OLDPWD
cd /var/log && cd -
```
