# Jenkins 如何与 Docker 集成实现容器化 CI/CD？

# 题目：Jenkins 如何与 Docker 集成实现容器化 CI/CD？

## 面试官考察点

- 是否能说明 Jenkins 使用 Docker 的三种常见方式：构建环境、镜像构建、部署交付。
- 是否知道 Docker daemon 权限、镜像 tag、registry 凭据和缓存治理。
- 是否能把镜像扫描、不可变制品和 Kubernetes/容器平台部署串起来。

## 回答思路

1. 先说明 Jenkins 可以在 Docker agent 中运行构建，也可以构建并推送 Docker 镜像。
2. 再讲 Dockerfile、镜像 tag、registry 登录、镜像扫描和推送。
3. 最后补充生产风险：daemon 权限、凭据、缓存、基础镜像、不可变 tag 和部署验证。

## 标准答案

Jenkins 与 Docker 集成通常有三层含义。第一层是用 Docker 作为构建环境，例如 Pipeline 使用 Docker agent 或 Kubernetes Pod 中的容器执行 Maven、Node、Go 构建，保证工具链一致。第二层是用 Jenkins 构建业务镜像，执行 `docker build`，打上 commit、build number 或语义化 tag，并推送到 Harbor、Nexus 或 Docker Registry。第三层是把镜像交给 Kubernetes、Docker Compose、Helm 或发布平台部署。

生产流程中要先 checkout 和测试，再构建镜像，镜像 tag 要能追溯到 commit 和 build，推送前或推送后做漏洞扫描，发布时使用同一个镜像 digest 或不可变 tag。registry 登录凭据要通过 Jenkins Credentials 注入，不能写在脚本里。Dockerfile 也要治理基础镜像版本、非 root 用户、构建缓存和镜像大小。

权限方面要谨慎。让 Jenkins Agent 访问 Docker daemon 通常等价于较高主机权限，尤其是挂载 `/var/run/docker.sock`。更安全的方式是使用隔离构建节点、Kubernetes 构建工具、BuildKit、Kaniko、Buildah 或专用镜像构建服务，具体选择看企业环境。

## 简短回答

Jenkins 可以用 Docker 提供一致构建环境，也可以构建镜像、扫描、推送 registry，再部署到容器平台。生产中要管理 registry 凭据、镜像 tag/digest、基础镜像、扫描结果和 Docker daemon 权限。

## 实战场景

前端项目在 Node 容器中执行 `npm ci && npm test && npm run build`，再用 Dockerfile 构建 Nginx 镜像，tag 为 `git commit + build number`，推送 Harbor，最后 Helm 部署到测试集群并检查 rollout。

## 常见追问

### 追问 1：Jenkins 挂载 Docker socket 有什么风险？

访问 Docker socket 的进程通常可以启动特权容器、挂载宿主机目录，风险接近宿主机 root 权限。应使用隔离节点或更安全的构建方案。

### 追问 2：镜像 tag 应该怎么设计？

至少要能追溯 commit、构建号和发布版本。生产发布最好使用不可变 tag 或 digest，避免同名 tag 被覆盖。

### 追问 3：镜像构建缓存如何处理？

固定构建节点可以复用缓存但有污染风险；动态 Agent 更干净但较慢。可使用 registry cache、BuildKit cache 或依赖代理平衡速度和一致性。

## 易错点

- 测试环境和生产环境分别重新构建镜像。
- registry 密码写在 Jenkinsfile 或控制台日志。
- 所有构建都共享 Docker daemon，权限和缓存污染风险大。

## 相关命令 / 配置 / 示例

```groovy
pipeline {
  agent { label 'docker' }
  environment {
    IMAGE = "harbor.example.com/app/demo:${env.BUILD_NUMBER}"
  }
  stages {
    stage('Test') { steps { sh 'mvn -B test' } }
    stage('Build Image') { steps { sh 'docker build -t $IMAGE .' } }
    stage('Push') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'harbor-ci', usernameVariable: 'USER', passwordVariable: 'PASS')]) {
          sh '''
            set +x
            echo "$PASS" | docker login harbor.example.com -u "$USER" --password-stdin
            docker push "$IMAGE"
          '''
        }
      }
    }
  }
}
```
