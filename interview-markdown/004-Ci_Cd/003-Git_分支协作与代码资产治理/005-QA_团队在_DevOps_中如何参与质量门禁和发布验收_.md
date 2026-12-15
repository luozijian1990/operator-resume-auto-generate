# QA 团队在 DevOps 中如何参与质量门禁和发布验收？

# 题目：QA 团队在 DevOps 中如何参与质量门禁和发布验收？

## 面试官考察点

- 围绕"QA 团队在 DevOps 中的协作边界"，是否理解代码仓库是 CI/CD 的输入事实来源，提交、分支和标签都要可审计。
- 能否说明分支保护、MR、冲突处理、权限和备份的生产做法。
- 能否把 Git/GitLab 操作与流水线触发、制品版本和发布回滚关联起来。

## 回答思路

1. 先明确"QA 团队在 DevOps 中的协作边界"在交付链路中的位置：输入是什么、输出是什么、谁负责执行。
2. 再说明落地机制：仓库、流水线、Runner/Agent、制品、环境、权限、质量门禁和通知如何配合。
3. 最后补充风险控制：失败如何阻断，线上如何验证，出现问题如何回滚、审计和复盘。

## 标准答案

QA 在 DevOps 中不再只是发布前手工点点页面，而是参与需求验收标准、测试策略、自动化测试、质量门禁和发布风险评估。QA 可以维护 E2E、契约测试、测试数据、缺陷趋势和验收标准。

质量责任仍是全团队共享。开发负责单测和可测试设计，QA 提供测试策略和风险识别，运维/SRE 提供环境和线上反馈。

## 简短回答

围绕"QA 团队在 DevOps 中的协作边界"，重点说明它在交付链路中的位置、生产落地方式、风险控制和可验证结果。回答要落到具体工具、命令、配置或指标。

## 实战场景

团队通过受保护分支和 MR 门禁控制主干，发布 tag 与镜像 digest 绑定。出现线上问题时，可以从版本记录追到具体 commit、MR、构建和审批人。

## 常见追问

### 追问 1：QA 把测试写成自动化后，上线质量就无需手工验收了吗？

不能完全取消。自动化覆盖回归和已知场景，但探索性测试、用户体验评估、非功能性验证（性能退化、安全）和业务验收仍需要人工判断。QA 的角色应从"执行测试"转向"设计测试策略、分析自动化缺口、评估发布风险"，自动化是手段不是终点。

### 追问 2：质量门禁卡在流水线哪个阶段最划算？

越早越便宜。把单测、静态扫描、lint 放在 MR 阶段快速反馈；契约测试、集成测试放构建后；E2E、性能、安全扫描放在 staging 部署后，避免拖慢 MR。门禁要明确"硬门禁"（失败必须阻断合并/发布）和"软门禁"（只告警），别把所有检查都做成硬门禁，否则一个 flaky 用例就能卡住整条交付链。

### 追问 3：测试不稳定（flaky）经常卡住合并怎么办？

先量化：统计各用例的失败率，把高 flaky 用例隔离到非阻断的单独 job，先不卡门禁但持续可见。同时排查根因——常见是测试间共享状态、依赖外部服务、时序竞争。治理上设 flaky 退出标准（连续稳定 N 次才回到门禁），禁止用无脑 retry 掩盖问题，否则真实缺陷会被一起重试掉。

## 易错点

- 回答"QA 团队在 DevOps 中的协作边界"时只背定义，没有落到生产约束。
- 绕过 MR 直接推主分支。
- 只解决文本冲突不跑测试。

## 相关命令 / 配置 / 示例

```yaml
# .gitlab-ci.yml: QA 参与的质量门禁设计，区分硬门禁和软门禁
stages:
  - quick-gate      # 硬门禁：必须通过否则阻断合并
  - qa-gate         # 软门禁：QA 维护的测试策略层

# ===== quick-gate: 硬门禁（失败阻断合并）=====
hard_gate:
  stage: quick-gate
  script:
    - npm ci
    - npx eslint .
    - npx jest --ci --coverage --changedSince=origin/main
    # 新增代码覆盖率不得低于 80%
    - npx jest --coverageThreshold='{"global":{"lines":80}}'
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"

# ===== qa-gate: 软门禁（QA 维护，失败告警+创建缺陷 ticket）=====
qa_smoke_tests:
  stage: qa-gate
  script:
    - npx playwright test --project=smoke
  artifacts:
    reports:
      junit: playwright-results.xml
    when: always
  after_script:
    # 软门禁：失败不阻断合并，但自动创建缺陷 ticket 并 @QA
    - |
      if [ $CI_JOB_STATUS == "failed" ]; then
        curl -s "${CI_API_V4_URL}/projects/${CI_PROJECT_ID}/issues" \
          -H "PRIVATE-TOKEN: ${QA_TOKEN}" \
          --data "title=QA Gate failed: pipeline ${CI_PIPELINE_ID}" \
          --data "labels=qa-gate-failure,auto-created" \
          --data "assignee_ids[]=${QA_ENGINEER_ID}"
      fi
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"

# ===== flaky test 隔离：不卡门禁但持续可见 =====
flaky_quarantine:
  stage: qa-gate
  script:
    - npx jest --testPathPattern='quarantine/' --ci
  allow_failure: true   # 失败不阻断，但结果在报告中持续可见
  rules:
    - if: $CI_PIPELINE_SOURCE == "merge_request_event"
```

```bash
# QA 缺陷趋势分析：统计各迭代的逃逸缺陷与门禁拦截率
# 对比"CI 门禁拦截的缺陷" vs "生产逃逸的缺陷"，评估测试策略有效性
echo "=== Defect Escape Analysis ==="
echo "Defects caught by CI gate (this sprint):  $(grep -r "qa-gate" issues*.json | wc -l)"
echo "Defects found in production (this sprint): $(grep -r "escaped" prod_issues*.json | wc -l)"
echo "Escape rate: $(( prod * 100 / (gate + prod) ))%"
echo "Target: < 5% escape rate"
```
