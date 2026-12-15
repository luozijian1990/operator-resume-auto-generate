# Ansible 过滤器和自定义 filter plugin 如何使用和开发？

# 题目：Ansible 过滤器和自定义 filter plugin 如何使用和开发？

## 面试官考察点

- 是否理解过滤器用于变量转换、数据整理和模板渲染。
- 是否会使用内置过滤器以及自定义 filter plugin 的目录结构。
- 是否能写出简单过滤器并说明测试和命名空间管理。

## 回答思路

1. 先说明 filter 是 Jinja2/Ansible 表达式中的数据转换函数。
2. 再举常见过滤器：default、bool、int、to_json、combine、map、selectattr。
3. 最后说明自定义过滤器放在 `filter_plugins/` 或 collection 中。

## 标准答案

过滤器用于在变量使用前做转换和整理，例如 `{{ port | int }}`、`{{ enabled | bool }}`、`{{ my_var | default('x') }}`、`{{ data | to_nice_yaml }}`。在模板、when、set_fact、debug 等位置都很常见。过滤器能让 Playbook 少写中间任务，也能避免把数据处理逻辑塞进 shell。

自定义 filter plugin 通常放在项目或 Role 的 `filter_plugins/` 目录中，也可以打包进 Collection。插件文件是 Python，提供 `FilterModule` 类，并在 `filters()` 方法中返回过滤器名称到函数的映射。比如实现一个把字符串转大写的 `upper_string`，函数接收 value 并返回 `str(value).upper()`。

生产中自定义过滤器要克制。适合封装重复的数据转换、CMDB 字段规整、配置结构合并等逻辑；不适合把复杂业务流程藏进过滤器。应配单元测试，处理 None、非字符串、空列表等边界，并避免和内置过滤器重名。

## 简短回答

过滤器用于在 Jinja2 表达式中转换变量。内置过滤器处理默认值、类型转换和结构整理；自定义过滤器放在 `filter_plugins/` 或 Collection 中，通过 Python `FilterModule.filters()` 暴露函数。

## 实战场景

CMDB 返回的服务标签大小写不统一，可以写自定义过滤器统一规范成小写 slug，再用于生成配置文件路径和 systemd unit 名称。

## 常见追问

### 追问 1：过滤器和 lookup 有什么区别？

过滤器处理已有变量，lookup 从外部来源读取数据，例如环境变量、文件、密码库或外部插件。

### 追问 2：自定义过滤器放 Role 里还是项目根目录？

Role 专用逻辑可放 Role 的 `filter_plugins/`，跨项目复用的逻辑更适合打包到 Collection。

### 追问 3：过滤器里能访问远端主机吗？

过滤器在控制节点执行，主要做数据转换，不应承担远端操作。

## 易错点

- 把复杂业务流程塞进过滤器，导致 Playbook 行为不透明。
- 自定义过滤器缺少边界处理，遇到 None 或非预期类型报错。
- 和内置过滤器命名冲突。

## 相关命令 / 配置 / 示例

```python
# filter_plugins/string_filters.py
class FilterModule(object):
    def filters(self):
        return {"upper_string": self.upper_string}

    def upper_string(self, value):
        return str(value).upper()
```

```yaml
- debug:
    msg: "{{ app_name | upper_string }}"
```
