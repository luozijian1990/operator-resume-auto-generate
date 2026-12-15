# include_tasks 和 import_tasks 有什么区别，什么时候分别使用？

# 题目：include_tasks 和 import_tasks 有什么区别，什么时候分别使用？

## 面试官考察点

- 是否理解静态导入和动态包含的解析时机。
- 是否知道 tags、when、loop 在 import/include 上的差异。
- 是否能按条件分支和可预期性选择写法。

## 回答思路

1. 先说明 `import_tasks` 是静态导入，解析 Playbook 时展开。
2. 再说明 `include_tasks` 是动态包含，运行到该任务时加载。
3. 最后结合循环、条件、tags 和可维护性给选择建议。

## 标准答案

`import_tasks` 是静态导入，Ansible 在解析 Playbook 时就把目标任务文件展开进来。因此它更可预测，`--list-tasks` 和 `--list-tags` 能看到导入任务，适合固定流程、通用任务片段和希望提前检查结构的场景。

`include_tasks` 是动态包含，运行到该任务时才加载任务文件。它适合根据变量、Facts、条件或循环动态选择任务文件，例如不同发行版 include 不同安装步骤。`include_tasks` 本身可以 loop，`import_tasks` 通常不适合这种动态循环包含。

差异也体现在条件和 tags 继承上。对 `import_tasks` 加 when，条件会应用到导入文件中的每个任务；对 `include_tasks` 加 when，条件先决定是否执行这个 include 动作。生产中固定结构优先 import，运行期动态分支用 include，避免为了灵活性牺牲可读性。

## 简短回答

`import_tasks` 是解析期静态导入，适合固定任务片段；`include_tasks` 是运行期动态包含，适合按变量、Facts、循环选择任务文件。固定流程用 import，动态分支用 include。

## 实战场景

系统初始化固定包含用户、时间同步、审计配置，可以用 `import_tasks`。不同发行版安装 Docker 的步骤不同，可以根据 `ansible_os_family` 用 `include_tasks` 选择 `redhat.yml` 或 `debian.yml`。

## 常见追问

### 追问 1：哪个能在 --list-tasks 中完整展示？

`import_tasks` 更容易完整展示，因为它在解析期展开；动态 include 只有运行到时才知道具体内容。

### 追问 2：include_tasks 能 loop 吗？

可以。它常用于按列表动态包含任务文件，但要控制复杂度，避免执行路径难以预测。

### 追问 3：为什么题面里有 include_task？

常用模块名是 `include_tasks` 和 `import_tasks`，面试回答时应纠正单复数写法。

## 易错点

- 不理解解析时机，导致 tags 或 when 行为和预期不一致。
- 所有任务都动态 include，Playbook 难审计。
- 忘记 `include_tasks` 是运行期行为，`--list-tasks` 不一定完整。

## 相关命令 / 配置 / 示例

```yaml
- import_tasks: common.yml

- include_tasks: "{{ ansible_facts.os_family | lower }}.yml"
  when: ansible_facts.os_family in ['RedHat', 'Debian']
```
