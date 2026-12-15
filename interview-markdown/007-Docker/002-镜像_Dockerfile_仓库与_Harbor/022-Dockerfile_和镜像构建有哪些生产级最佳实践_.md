# Dockerfile 和镜像构建有哪些生产级最佳实践？

# 题目：Dockerfile 和镜像构建有哪些生产级最佳实践？

## 面试官考察点

- 能否给出一套可落地的生产规范：锁基础镜像、非 root、最小依赖、清缓存、健康检查。
- 是否知道用 hadolint 把 Dockerfile 规范变成 CI 门禁。
- 能否说清镜像扫描放在构建后和上线前各自的侧重。

## 回答思路

1. 列出生产 Dockerfile 的硬性基线条目。
2. 引入自动化治理：hadolint 静态检查 + 扫描门禁。
3. 说明构建后扫描和仓库侧扫描为何要双层。

## 标准答案

生产级 Dockerfile 有一组该当成基线的硬性要求：基础镜像固定版本或锁 digest（不用 `latest`）；用 `USER` 指定非 root 运行，配合 `--cap-drop`、`no-new-privileges` 收窄权限；最小化依赖只装运行必需；同层清理包缓存；声明 `HEALTHCHECK` 让编排能感知健康；以及绝不把密钥打进任何层（走 secret mount 或运行期注入）。强调非 root 是因为容器内 root 一旦遇到逃逸或挂了敏感路径，影响面会大得多。

光靠 code review 守不住规范，要把它自动化。hadolint 这类 Dockerfile linter 能在 CI 里静态拦截常见反模式：没固定基础镜像版本、用了 `latest`、`apt-get` 没清缓存、以 root 运行、ADD 滥用等，把"靠人盯"变成"自动门禁"。再配 CI 构建记录（谁、何时、什么源码构建了什么镜像）保证可追溯。

镜像扫描要做两道，侧重不同。构建后在 CI 里扫描，能尽早拦住带高危 CVE 的镜像、在推送前就阻断；上线前或仓库侧（如 Harbor 集成扫描 + 拉取策略）再扫一道，覆盖基础镜像随时间新爆出的漏洞——这些漏洞在构建当时还不存在。两道结合才完整，只做一道会留时间窗漏洞。

## 简短回答

生产基线：锁基础镜像版本/digest、非 root 运行配 cap-drop、最小依赖、同层清缓存、声明 HEALTHCHECK、密钥不进层。用 hadolint 把规范变成 CI 门禁。镜像扫描做两道——构建后 CI 扫拦高危 CVE，仓库侧再扫覆盖随时间新爆的漏洞，两道结合才不留时间窗。

## 实战场景

安全团队推规范落地。先在 CI 里加 hadolint，一次性扫出十几个 Dockerfile 用了 `latest`、以 root 运行、ADD 拉 URL。逐个修：基础镜像锁 digest、加 `USER`、改 COPY。再接 Trivy 在构建后扫 CVE 并设阈值阻断，Harbor 侧也开了定时扫描和"高危禁止拉取"策略，形成双层防护。

## 常见追问

### 追问 1：为什么生产 Dockerfile 强调用非 root 用户运行？

默认容器内 root 一旦遇到逃逸或挂载敏感路径，影响面更大；用 `USER` 指定非 root（并配 `--cap-drop`、`no-new-privileges`）能显著收窄被攻破后的权限，是最小权限基线的一部分。

### 追问 2：hadolint 这类 Dockerfile linter 主要能帮你拦住什么？

能在 CI 里静态检查常见反模式：未固定基础镜像版本、用了 `latest`、`apt-get` 没清缓存、以 root 运行、ADD 滥用等，把规范从"靠 review"变成自动门禁。

### 追问 3：镜像扫描放在构建后还是上线前？两者有什么不同侧重？

构建后在 CI 扫描能尽早拦住带高危 CVE 的镜像、阻断推送；上线前/仓库侧（如 Harbor 扫描+策略）再做一道，覆盖基础镜像随时间新爆出的漏洞。两道结合才完整，缺一会有时间窗漏洞。

## 易错点

- 基础镜像用 `latest` 又不锁 digest，构建结果随上游变化不可控。
- 容器默认以 root 运行，被攻破后权限过大、影响面不可控。
- 只在构建时扫一次镜像，基础镜像后续新爆的 CVE 无人发现。

## 相关命令 / 配置 / 示例

```dockerfile
FROM golang:1.22@sha256:<digest> AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12
COPY --from=build /out/app /app
USER 65532:65532
HEALTHCHECK CMD ["/app", "healthcheck"]
ENTRYPOINT ["/app"]
```

```bash
hadolint Dockerfile
trivy image registry.example.com/app/api:1.4.2
```
