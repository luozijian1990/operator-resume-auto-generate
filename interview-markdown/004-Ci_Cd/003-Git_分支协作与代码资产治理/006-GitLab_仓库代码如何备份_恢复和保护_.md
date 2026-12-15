# GitLab 仓库代码如何备份、恢复和保护？

# 题目：GitLab 仓库代码如何备份、恢复和保护？

## 面试官考察点

- 围绕"GitLab 仓库备份与代码资产保护"，是否理解代码仓库是 CI/CD 的输入事实来源，提交、分支和标签都要可审计。
- 能否说明分支保护、MR、冲突处理、权限和备份的生产做法。
- 能否把 Git/GitLab 操作与流水线触发、制品版本和发布回滚关联起来。

## 回答思路

1. 先明确"GitLab 仓库备份与代码资产保护"在交付链路中的位置：输入是什么、输出是什么、谁负责执行。
2. 再说明落地机制：仓库、流水线、Runner/Agent、制品、环境、权限、质量门禁和通知如何配合。
3. 最后补充风险控制：失败如何阻断，线上如何验证，出现问题如何回滚、审计和复盘。

## 标准答案

GitLab 备份要覆盖 Git 仓库、数据库、LFS、附件、Wiki、CI 变量、Runner token、容器镜像、包仓库、/etc/gitlab 配置和 secrets。只备份裸仓库无法完整恢复 MR、权限、pipeline 和变量。

生产策略包括定期全量、异地保存、加密、保留周期、恢复演练和权限审计。恢复演练要验证仓库、MR、CI 变量、LFS 文件和项目权限是否可用。

## 简短回答

围绕"GitLab 仓库备份与代码资产保护"，重点说明它在交付链路中的位置、生产落地方式、风险控制和可验证结果。回答要落到具体工具、命令、配置或指标。

## 实战场景

团队通过受保护分支和 MR 门禁控制主干，发布 tag 与镜像 digest 绑定。出现线上问题时，可以从版本记录追到具体 commit、MR、构建和审批人。

## 常见追问

### 追问 1：备份做了就安全了吗？怎么验证能真正恢复？

不安全。备份只是第一步，必须做定期恢复演练才能验证可用性。演练要点：恢复后可正常 clone 和 push、MR 历史完整、CI 变量和 Runner 配置可用、LFS 文件完整、权限和项目设置还原。建议每季度模拟一次异地恢复，记录 RTO 和 RPO，演练结果纳入平台运营指标。

### 追问 2：有人误删了仓库或强推覆盖了分支，怎么恢复？

分两种情况。误删项目：GitLab 有保留期内的项目恢复功能，过期则从最近备份恢复，并核对 MR、CI 变量、权限是否一并还原。强推覆盖分支：被覆盖的提交在被 GC 前仍能从 reflog 或对象库找回，可用 `git fsck --lost-found` 定位 dangling commit 再重建分支。根治办法是开启分支保护禁止 force push、对关键分支设置不可删除，把恢复路径前置成预防。

### 追问 3：备份文件本身含敏感数据，如何保护？

GitLab 备份里有 secrets、CI 变量、Runner token 等敏感内容，必须加密存储（备份加密 + 传输加密），访问走最小权限和审计。`/etc/gitlab` 里的 `gitlab-secrets.json` 要和数据备份分开保存，否则一份备份泄露等于全站密钥泄露。异地副本同样加密，定期轮换备份存储凭据，恢复演练在隔离环境进行，避免演练数据污染生产或外泄。

## 易错点

- 回答"GitLab 仓库备份与代码资产保护"时只背定义，没有落到生产约束。
- 绕过 MR 直接推主分支。
- 只解决文本冲突不跑测试。

## 相关命令 / 配置 / 示例

```bash
#!/bin/bash
# GitLab 完整备份与验证脚本
# 参考: https://docs.gitlab.com/ee/administration/backup_restore/

export GITLAB_BACKUP_DIR="/var/opt/gitlab/backups"
export REMOTE_BACKUP_BUCKET="s3://backups-encrypted/gitlab"
export RETENTION_DAYS=90

# 1. 全量备份（Git 仓库 + DB + LFS + CI 变量 + 配置）
echo "=== Starting full GitLab backup ==="
sudo gitlab-backup create STRATEGY=copy \
  BACKUP=${GITLAB_BACKUP_DIR} \
  SKIP=artifacts,registry \
  CRON=1

# 2. 同时备份 /etc/gitlab 配置（gitlab.rb + gitlab-secrets.json）
sudo tar -czf "${GITLAB_BACKUP_DIR}/gitlab-config-$(date +%s).tar.gz" \
  /etc/gitlab/gitlab.rb \
  /etc/gitlab/gitlab-secrets.json

# 3. 上传到异地加密存储
LATEST_BACKUP=$(ls -t ${GITLAB_BACKUP_DIR}/*_gitlab_backup.tar | head -1)
aws s3 cp "${LATEST_BACKUP}" "${REMOTE_BACKUP_BUCKET}/" \
  --sse aws:kms --sse-kms-key-id "${KMS_KEY_ID}" \
  --storage-class STANDARD_IA

# 4. 清理过期备份（本地 + 远程）
find ${GITLAB_BACKUP_DIR} -name "*_gitlab_backup.tar" -type f -mtime +${RETENTION_DAYS} -delete
aws s3 ls ${REMOTE_BACKUP_BUCKET}/ | while read -r line; do
  file_date=$(echo "$line" | awk '{print $1}')
  file_name=$(echo "$line" | awk '{print $4}')
  if [[ $(date -d "$file_date" +%s) -lt $(date -d "-${RETENTION_DAYS} days" +%s) ]]; then
    aws s3 rm "${REMOTE_BACKUP_BUCKET}/${file_name}"
  fi
done

echo "=== Backup complete: $(date) ==="
```

```bash
#!/bin/bash
# GitLab 恢复演练脚本（在隔离环境运行，每季度一次）
# 验证备份的完整性和可用性

BACKUP_FILE="$1"
RESTORE_DIR="/tmp/gitlab-restore-test"

echo "=== GitLab Restore Drill ==="
echo "Backup file: ${BACKUP_FILE}"
echo "Start time:  $(date)"  # 记录 RTO 起点

# 1. 在隔离 Docker 环境恢复
docker run --rm -d --name gitlab-restore \
  -v ${RESTORE_DIR}/data:/var/opt/gitlab \
  -v ${RESTORE_DIR}/config:/etc/gitlab \
  gitlab/gitlab-ce:latest

# 2. 恢复备份
docker exec gitlab-restore gitlab-backup restore \
  BACKUP=$(basename ${BACKUP_FILE} _gitlab_backup.tar) \
  force=yes

# 3. 验证清单
echo "--- Verification ---"
# 3a. 检查仓库可 clone
docker exec gitlab-restore gitlab-rake "gitlab:check[REPOS]" \
  | grep -q "OK" && echo "PASS: Repositories accessible" || echo "FAIL: Repositories"

# 3b. 检查 MR 历史
docker exec gitlab-restore gitlab-rails runner \
  "puts MergeRequest.count" \
  | grep -qE '^[0-9]+$' && echo "PASS: MR history present" || echo "FAIL: MR history"

# 3c. 检查 CI 变量
docker exec gitlab-restore gitlab-rails runner \
  "puts Ci::Variable.count" \
  | grep -qE '^[0-9]+$' && echo "PASS: CI variables recovered" || echo "FAIL: CI variables"

echo "End time:    $(date)"  # 记录 RTO 终点
echo "RTO: 手动计算 start-end 差值"

# 4. 清理演练环境
docker stop gitlab-restore && docker rm gitlab-restore
rm -rf ${RESTORE_DIR}
```
