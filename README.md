# Wechat Manager Community Edition

一个本地优先的内容工作流参考项目，用于演示草稿管理、写接口安全门与发布前检查。它不采集真实账号数据，不包含后台侦察能力，也不是微信官方产品。

在线教程：[aierlanjiu.github.io/wechat-manager-community](https://aierlanjiu.github.io/wechat-manager-community/)

## 这版能做什么

- 在本机保存内容草稿
- 用合成示例数据完成安装验证
- 通过管理令牌、CSRF 令牌和来源校验保护写操作
- 将“发布”固定为 `dry-run`，只做发布前检查，不向任何平台发送内容
- 清除应用内本地登录态

## 安全默认值

- 只监听 `127.0.0.1`
- 不允许 CORS 通配符
- 两个本地令牌均来自环境变量，不写入代码、数据库、响应或日志
- 数据目录权限为 `0700`，数据库为 `0600`
- Community Edition 不接受真实账号 cookie，不提供真实后台接口

## 三分钟启动

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e '.[test]'
export WM_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
export WM_CSRF_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
wechat-manager-community
```

健康检查：

```bash
curl http://127.0.0.1:8088/health
```

完整安装、Agent 配置与动手教程见 [docs/INSTALL.md](docs/INSTALL.md)、[docs/AGENT_SETUP.md](docs/AGENT_SETUP.md) 和 [docs/TUTORIAL.md](docs/TUTORIAL.md)。

## 明确边界

这个仓库只提供可审计的本地参考实现。没有授权用户绕过平台权限、抓取受限后台、保存他人凭据或自动发布。真实平台集成应使用平台公开文档、最小权限凭据与独立安全评审。

## 开发验证

```bash
pytest
```

安全问题请按 [SECURITY.md](SECURITY.md) 私下报告。隐私与数据边界见 [PRIVACY.md](PRIVACY.md)。

## License

MIT。第三方平台名称和商标归各自权利人所有。
