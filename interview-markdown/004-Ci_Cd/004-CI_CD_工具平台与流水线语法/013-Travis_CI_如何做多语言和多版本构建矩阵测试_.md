# Travis CI 如何做多语言和多版本构建矩阵测试？

# 题目：Travis CI 如何做多语言和多版本构建矩阵测试？

## 面试官考察点

- 围绕“Travis CI 自动构建配置”，是否熟悉 .travis.yml 的 language、before_install、install、before_script、script、after_success、matrix 和 deploy 生命周期。
- 是否能说明多版本构建矩阵、部署条件和失败反馈时间之间的取舍。
- 能否判断老项目维护和迁移到新 CI 平台的取舍。

## 回答思路

1. 先讲 Travis 的构建生命周期如何拆分任务：`before_install`（系统依赖）→ `install`（项目依赖）→ `before_script`（启动服务/迁移）→ `script`（测试）→ `after_success`（上传覆盖率/通知）→ `deploy`。拆开不是为了形式，而是为了失败时快速定位——install 阶段报错是环境问题，script 阶段报错是代码问题。
2. 再讲矩阵设计的三个原则：覆盖关键版本（当前支持和即将发布的版本，EOL 版本移除）、控制组合数（语言版本 x OS x env 的组合直接翻倍，优先缩小 OS 维度）、与反馈时间的平衡（把长时间测试放到 nightly 而非 PR 阻塞路径）。
3. 最后讲老 Travis 项目的维护和迁移判断：如果项目构建环境已停更、缺少安全补丁、排队时间超过 10-15 分钟，应评估迁移。迁移步骤：先在新平台上实现等价矩阵和部署逻辑，两边并行运行一段时间，确认覆盖一致后再下线 Travis。

## 标准答案

Travis CI 的自动构建配置围绕构建生命周期展开：`language` 选择默认镜像和工具链，`before_install` 准备系统依赖，`install` 安装项目依赖，`before_script` 做启动服务或迁移准备，`script` 执行真正的测试命令，`after_success` 上传覆盖率或通知，`deploy` 在满足条件时发布。

构建矩阵可以覆盖语言版本、OS 和环境变量组合，但要控制组合数量，优先覆盖仍受支持的版本。老项目继续维护 Travis 时，要把 `script`、matrix、deploy 条件和密钥边界整理清楚；如果构建环境老化、排队慢或平台成本不合适，应评估迁移到 GitHub Actions 或 GitLab CI。

## 简短回答

这题要落到具体 `.travis.yml` 生命周期：选语言，装依赖，跑测试，按矩阵覆盖关键版本，成功后再按 tag 或分支条件 deploy，同时评估老 Travis 流水线是否值得继续维护。

## 实战场景

一个 Python SDK 仍保留 Travis，matrix 覆盖 Python 3.9、3.10、3.11，`script` 跑单测和 lint，tag 构建通过后 `deploy` 发布到 PyPI；不再支持的 Python 版本从矩阵移除以缩短反馈时间。

## 常见追问

### 追问 1：matrix 里放了 EOL 的语言版本会有什么问题？

EOL 版本的安全漏洞不会被修复，构建镜像可能缺少安全补丁，测试通过不代表生产安全。matrix 膨胀还会延长反馈时间并浪费 CI 配额。应只保留仍受支持的版本，EOL 版本从 matrix 移除但在文档中注明不支持的版本范围。

### 追问 2：install 和 script 怎么分工？

`install` 只安装依赖并准备环境，`script` 执行决定构建成功失败的测试或构建命令。把测试放在 `install` 会让失败语义混乱。

### 追问 3：matrix 越多越好吗？

不是。矩阵要覆盖关键兼容性，同时控制反馈时间。

## 易错点

- 回答“Travis CI 语言支持与构建矩阵”时只背定义，没有落到生产约束。
- 把依赖安装、测试、发布都塞进一个长脚本。
- 矩阵过大导致反馈失效。

## 相关命令 / 配置 / 示例

```yaml
language: python
python:
  - '3.9'
  - '3.10'
  - '3.11'
before_install:
  - python --version
install:
  - pip install -r requirements.txt
  - pip install -r requirements-dev.txt
script:
  - pytest -q
  - flake8 src tests
deploy:
  provider: script
  script: ./deploy.sh
  on:
    tags: true
```
