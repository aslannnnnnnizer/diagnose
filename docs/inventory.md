# DSH 源码裁剪清单

5cbf6b8d614020bb10f4c1343b0f26c61a40767f · 共 476 个工作区包。依赖两栏记录上游工作区内的声明，实际打包由源码导入图决定。隔离目录无生产入口。

| 包 | 目录 | 处理 | 原因 | 运行及可选依赖 | peer |
|---|---|---|---|---|---|
| @deepseek-ai/cordis | vendor/cordis | 保留 | 打包入口或其源码依赖 | @deepseek-ai/cosmokit | @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader |
| @deepseek-ai/cordis-element | vendor/element | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit |  |
| @deepseek-ai/cordis-fetch-file | vendor/fetch-file | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit |  |
| @deepseek-ai/cordis-plugin-group | vendor/group | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader |
| @deepseek-ai/cordis-plugin-hmr | vendor/hmr | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit, @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-timer |
| @deepseek-ai/cordis-plugin-http | vendor/http | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-fetch-file, @deepseek-ai/cosmokit, @deepseek-ai/schemastery | @deepseek-ai/cordis |
| @deepseek-ai/cordis-plugin-im-adapter-lark | vendor/im/adapter-lark | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-plugin-im-markdown, @deepseek-ai/schemastery | @deepseek-ai/cordis-plugin-http, @deepseek-ai/cordis-plugin-im-core, @deepseek-ai/satori-element |
| @deepseek-ai/cordis-plugin-im-adapter-qq | vendor/im/adapter-qq | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis-plugin-http, @deepseek-ai/cordis-plugin-im-core, @deepseek-ai/satori-element |
| @deepseek-ai/cordis-plugin-im-adapter-telegram | vendor/im/adapter-telegram | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis-plugin-http, @deepseek-ai/cordis-plugin-im-core, @deepseek-ai/satori-element |
| @deepseek-ai/cordis-plugin-im-core | vendor/im/core | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis, @deepseek-ai/cosmokit, @deepseek-ai/satori-element, @deepseek-ai/schemastery | @deepseek-ai/cordis |
| @deepseek-ai/cordis-plugin-im-markdown | vendor/im/markdown | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-im-core, @deepseek-ai/satori-element |
| @deepseek-ai/cordis-plugin-include | vendor/include | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader |
| @deepseek-ai/cordis-plugin-loader | vendor/loader | 保留 | 打包入口或其源码依赖 | @deepseek-ai/cosmokit, @deepseek-ai/schemastery | @deepseek-ai/cordis |
| @deepseek-ai/cordis-plugin-logger-console | vendor/logger-console | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit, @deepseek-ai/schemastery | @deepseek-ai/cordis |
| @deepseek-ai/cordis-plugin-timer | vendor/timer | 保留 | 打包入口或其源码依赖 | @deepseek-ai/cosmokit | @deepseek-ai/cordis |
| @deepseek-ai/cosmokit | vendor/cosmokit | 保留 | 打包入口或其源码依赖 |  |  |
| @deepseek-ai/dsh | apps/cli | 修改 | 用专用入口代替通用 CLI | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, @deepseek-ai/cordis-plugin-timer, @deepseek-ai/schemastery, acp-app, agent-instructions, agent-preset, agent-tool-presentation, app-boot, atomic-write, base, client-ui-agent-preset, client-ui-connectors, client-ui-cordis, client-ui-exec-host, cmdline, command-compact, command-goal, compaction-basic, compaction-tool-result-pruner, cordis-client-runner, cua-mcp, experimental-auto-review, experimental-badge-skill-bundle, experimental-cot-translation-bundle, experimental-forge-bundle, experimental-inspector-profile, experimental-liveshare, experimental-plugin-market-bundle, experimental-ralph-bundle, experimental-session-search, experimental-session-titles-bundle, experimental-terminal-bundle, experimental-tool-worktree, experimental-voice-input-bundle, fs-local, goal, goal-round-driver, headless, hmr, home-paths, http-proxy, jobs-local, latest-reminder, launch-environment, mcp-client, mcp-resources, office-frame-forwarding-bundle, official-bundles, persona, plan-mode, plugin-manager, pwsh-local, pwsh-sandbox, read-aloud-bundle, schedule, sdk-app, sdk-minimal, sdk-preset, session-auto-resume, session-persistence-sqlite, session-projection, session-reference, skill, skill-filesystem, skill-office, terminal, terminal-bash, time-context, timeline, tmux-context, token-meter, tool-ask-user, tool-bash, tool-bash-persistent, tool-cordis, tool-fs, tool-fs-search, tool-goal, tool-jobs, tool-present, tool-pwsh, tool-pwsh-persistent, tool-schedule, tool-skill, tool-str-replace-editor, tool-subagent, tool-subagent-control, tool-todo, tool-web, tool-workflow, tool-workspace-dependencies, web-app, workflow-ptc |  |
| acp | packages/acp/acp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, attachment, llm, mcp-client, session, session-persistence, token-meter, user-approval |
| acp-app | packages/bundle/acp-app | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | acp, cmdline | @deepseek-ai/cordis |
| action-cards | packages/interaction/action-cards | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, llm, session, session-store, typert-protocol |
| agent | packages/core/agent | 保留 | 打包入口或其源码依赖 | brand | @deepseek-ai/cordis, llm, scope, session, session-data, session-projection, system-prompt, typert-protocol, util-values, workspace |
| agent-default-model | packages/core/agent-default-model | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand, config-editor | @deepseek-ai/cordis, agent, llm |
| agent-instructions | packages/context/agent-instructions | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, agent, fs, home-paths, llm, session, tools, working-directory |
| agent-loop | packages/core/agent-loop | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, agent, llm, scope, session, session-data, session-projection, session-store, system-prompt, tools |
| agent-loop-testkit | packages/test-support/agent-loop-testkit | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | session-data-persisted, tool-registry-native, tool-registry-ptc | @deepseek-ai/cordis, agent, agent-loop, fs-local, llm, session, session-data, session-persistence, session-projection, session-store, system-prompt, tools, working-directory, working-directory-context |
| agent-preset | packages/preset/agent-preset | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent-preset-registry |
| agent-preset-registry | packages/preset/agent-preset-registry | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, app-boot | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, agent, scope, session, session-projection, settings, system-prompt, tools, typert-protocol |
| agent-team | packages/team/agent-team | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, session, session-persistence, session-projection, subagent, typert-protocol |
| agent-tool-presentation | packages/core/agent-tool-presentation | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, tool-registry-native, tool-registry-ptc | @deepseek-ai/cordis, tools |
| anonymous-user-id | packages/identity/anonymous-user-id | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, brand, home-paths |
| api-gateway | packages/api/gateway | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, deque, timeout, typert-protocol, util-values | @deepseek-ai/cordis |
| api-job-controller | packages/api/job-controller | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, typert-protocol | @deepseek-ai/cordis |
| api-remote-access | packages/api/remote-access | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | typert-protocol | @deepseek-ai/cordis |
| api-remotes | packages/api/remotes | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | deque, util-values | @deepseek-ai/cordis, scope |
| api-session-controller | packages/api/session-controller | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, deque, timeout | @deepseek-ai/cordis, agent, agent-default-model, agent-preset-registry, api-gateway, attachment, client-connection, client-file-upload, commands, fs, llm, scope, session, session-persistence, session-projection, session-query, session-title, skill, subagent, typert-protocol, typert-registry, util-time, util-values, util-workspace-path, working-directory, workspace |
| api-settings-controller | packages/api/settings-controller | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent-default-model, agent-preset-registry, credentials, llm, native-command, session, settings, typert-protocol |
| api-terminal-controller | packages/api/terminal-controller | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, deque, lazy-require, typert-protocol, util-values | @deepseek-ai/cordis, subprocess |
| api-workspace-controller | packages/api/workspace-controller | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, deque, native-command | @deepseek-ai/cordis, api-gateway, client-connection, error, host-directory-picker, session, storage-domain, typert-protocol, workspace |
| api-workspace-files | packages/api/workspace-files | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, deque, typert-protocol, util-ripgrep | @deepseek-ai/cordis, native-command |
| app-boot | packages/boot/app-boot | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | atomic-write, native-command, official-bundles, package-manifest | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-group, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, home-paths, launch-environment |
| app-cast | packages/computer-use/app-cast | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol | @deepseek-ai/cordis, error |
| atomic-write | packages/util/atomic-write | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, error |
| attachment | packages/attachment/attachment | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, error |
| attachment-local | packages/attachment/attachment-local | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand, lazy-require | @deepseek-ai/cordis, attachment, home-paths |
| authorization | packages/credentials/authorization | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, credentials, error |
| base | packages/bundle/base | 修改 | 收窄 profile，保留原生任务执行器 | @deepseek-ai/cordis-plugin-timer, agent, agent-default-model, agent-instructions, agent-loop, agent-preset-registry, agent-team, api-gateway, api-remote-access, attachment-local, authorization, bash-sandbox, cli-account, command-compact, command-feedback, command-goal, commands, compaction-basic, compaction-image-offload, compaction-tool-result-pruner, config-editor, credentials-local, deepseek-account, deepseek-auth, deepseek-llm-api-extensions, fs-local, fs-observation-policy, fs-sandbox, goal, goal-round-driver, hmr, jobs-local, llm, llm-deepseek-account, llm-deepseek-api-key, llm-pi-ai, llm-retry, mcp-resources, otel, permission-presets, plan-mode, plugin-manager, plugin-package-inventory-deepseek, ptc-runtime-node, pwsh-sandbox, repeat-tool-reminder, sandbox-local, sandbox-policy, session-checkpoint-policy, session-data-persisted, session-log-deepseek, session-persistence-jsonl, session-projection, session-projection-cache, session-query-sqlite, session-store, session-telemetry-otel, session-title, session-title-first-prompt-llm, settings, shell-env, skill, skill-filesystem, spill-local, spill-policy, storage, storage-domain, storage-json, subagent, subagent-fork-in-process, subagent-spawn-in-process, subprocess-local, system-prompt, token-meter, tool-agent-team, tool-bash, tool-call-timeout-policy, tool-fs, tool-fs-search, tool-goal, tool-jobs, tool-present, tool-pwsh, tool-registry-native, tool-registry-ptc, tool-skill, tool-subagent, tool-subagent-control, tool-todo, tool-web, tool-workflow, tools, typert-loader, typert-registry, upstream-skills, user-approval, user-questions, web, web-deepseek-api, web-fetch-http, web-search-deepseek, workflow-ptc, working-directory, working-directory-context | @deepseek-ai/cordis |
| bash-local | packages/shell/bash-local | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, shell, subprocess, timeout |
| bash-sandbox | packages/shell/bash-sandbox | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, bash-local, sandbox, sandbox-policy, shell |
| benchmarks | benchmarks | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| brand | packages/util/brand | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| browser-use | packages/browser-use/browser-use | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| chunked-list | packages/util/chunked-list | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| cli-account | packages/connector/cli-account | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, timeout | @deepseek-ai/cordis, subprocess, system-prompt |
| client-config | packages/client/config | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-connection | packages/client/connection | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, scope |
| client-file-upload | packages/client/file-upload | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand, typert-protocol | @deepseek-ai/cordis |
| client-hmr | packages/client/hmr | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, deque, typert-protocol | @deepseek-ai/cordis |
| client-locale | packages/client/locale | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-modules | packages/client/modules | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-product-analytics | packages/client/product-analytics | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, host-environment, typert-protocol | @deepseek-ai/cordis |
| client-remote-connection | packages/client/remote-connection | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol | @deepseek-ai/cordis, credentials, device-hub, error, host-webserver |
| client-resources | packages/client/resources | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-script-realm | packages/client/script-realm | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-script-realm-iframe | packages/client/script-realm-iframe | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-shortcuts | packages/client/shortcuts | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-crypto, util-values | @deepseek-ai/cordis |
| client-store | packages/client/store | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-test-runtime | packages/test-support/client-runtime | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, api-gateway, api-session-controller, api-workspace-controller, attachment, client-connection, client-hmr, client-modules, client-store, client-ui-chat, client-ui-context-menu, client-ui-conversation, client-ui-renderer, client-ui-session, client-ui-session-status, client-ui-settings, client-ui-slots, client-web, remote-mock, session, subagent, typert-protocol |
| client-ui-account-notifications | packages/client/ui-account-notifications | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-action-cards | packages/client/ui-action-cards | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-agent-preset | packages/client/ui-agent-preset | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-agent-team | packages/client/ui-agent-team | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-approval | packages/client/ui-approval | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-attachment | packages/client/ui-attachment | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-brand-official | packages/client/ui-brand-official | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-chat | packages/client/ui-chat | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-commands | packages/client/ui-commands | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-connector-account | packages/client/ui-connector-account | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | typert-protocol | @deepseek-ai/cordis |
| client-ui-connectors | packages/experimental/client-ui-connectors | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol, util-values | @deepseek-ai/cordis, credentials, mcp-manager |
| client-ui-context-menu | packages/client/ui-context-menu | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-conversation | packages/client/ui-conversation | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-cordis | packages/extensions/ui-cordis | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-creation-recommendations | packages/client/ui-creation-recommendations | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-deliverables | packages/client/ui-deliverables | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | typert-protocol | @deepseek-ai/cordis |
| client-ui-device-info | packages/client/ui-device-info | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-directory-picker-browse | packages/client/ui-directory-picker-browse | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-directory-picker-native | packages/client/ui-directory-picker-native | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-dockkit | packages/client/ui-dockkit | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-entry-customization | packages/client/ui-entry-customization | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-exec-host | packages/experimental/client-ui-exec-host | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | exec-host, exec-host-ssh, exec-host-ssh-config, fs-exec-host, tool-exec-host, typert-protocol | @deepseek-ai/cordis, error |
| client-ui-file-actions | packages/client/ui-file-actions | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-file-drag | packages/client/ui-file-drag | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-goal | packages/client/ui-goal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-im-connector | packages/experimental/client-ui-im-connector | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, typert-protocol | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-im-core, im-connector |
| client-ui-input-trigger | packages/client/ui-input-trigger | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-jobs | packages/client/ui-jobs | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-layout | packages/client/ui-layout | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-message-feedback | packages/client/ui-message-feedback | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-model-selection | packages/client/ui-model-selection | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-office-frame-forwarding | packages/experimental/client-ui-office-frame-forwarding | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol, util-values | @deepseek-ai/cordis |
| client-ui-open-in-app | packages/client/ui-open-in-app | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-permission-presets | packages/client/ui-permission-presets | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-plan | packages/client/ui-plan | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-plugin-manager | packages/client/ui-plugin-manager | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout, typert-protocol | @deepseek-ai/cordis |
| client-ui-plugin-market | packages/client/ui-plugin-market | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-plugin-recommendations | packages/client/ui-plugin-recommendations | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-primitives | packages/client/ui-primitives | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-react | packages/client/ui-react | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-read-aloud | packages/experimental/client-ui-read-aloud | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-reference | packages/client/ui-reference | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-renderer | packages/client/ui-renderer | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-responsive | packages/client/ui-responsive | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-schedule | packages/client/ui-schedule | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-secret-mask | packages/client/ui-secret-mask | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-session | packages/client/ui-session | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-session-panel | packages/client/ui-session-panel | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-session-status | packages/client/ui-session-status | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | deque, typert-protocol | @deepseek-ai/cordis |
| client-ui-settings | packages/client/ui-settings | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-settings-account | packages/client/ui-settings-account | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-settings-agent-loop | packages/client/ui-settings-agent-loop | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-settings-general | packages/client/ui-settings-general | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-settings-models | packages/client/ui-settings-models | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-settings-session-log | packages/client/ui-settings-session-log | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-settings-shell | packages/client/ui-settings-shell | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-settings-subagent | packages/client/ui-settings-subagent | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-settings-web-search | packages/client/ui-settings-web-search | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-shortcuts | packages/client/ui-shortcuts | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-sidebar | packages/client/ui-sidebar | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-sidebar-browser | packages/client/ui-sidebar-browser | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-sidebar-documentpreview | packages/client/ui-sidebar-documentpreview | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-sidebar-files | packages/client/ui-sidebar-files | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-sidebar-right | packages/client/ui-sidebar-right | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-sidebar-terminal | packages/client/ui-sidebar-terminal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-sidechat | packages/experimental/client-ui-sidechat | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand, typert-protocol | @deepseek-ai/cordis, agent, session, session-query, session-store |
| client-ui-skill | packages/client/ui-skill | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-slot-inspector | packages/experimental/client-ui-slot-inspector | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-slots | packages/client/ui-slots | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-subagent | packages/client/ui-subagent | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-theme | packages/client/ui-theme | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-ui-tool | packages/client/ui-tool | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-trajectory | packages/client/ui-trajectory | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, typert-protocol | @deepseek-ai/cordis |
| client-ui-user-questions | packages/client/ui-user-questions | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-workflow-run | packages/client/ui-workflow-run | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| client-ui-workspace | packages/client/ui-workspace | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| client-web | packages/client/web | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| cmdline | packages/boot/cmdline | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader |
| command-compact | packages/compaction/command-compact | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis, commands, compaction |
| command-feedback | packages/feedback/command-feedback | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis, anonymous-user-id, commands, session, typert-protocol |
| command-goal | packages/goal/command-goal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis, commands, goal, llm |
| commands | packages/interaction/commands | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand, util-crypto | @deepseek-ai/cordis, agent, attachment, llm, scope, session, typert-protocol |
| compaction | packages/compaction/compaction | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, commands, llm, session |
| compaction-basic | packages/compaction/compaction-basic | 保留 | 原生上下文压力管理 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, agent, commands, compaction, compaction-tool-result-pruner, llm, session, session-projection, token-meter |
| compaction-image-offload | packages/compaction/compaction-image-offload | 保留 | 打包入口或其源码依赖 | util-values | @deepseek-ai/cordis, agent, compaction, llm, session |
| compaction-tool-result-pruner | packages/compaction/compaction-tool-result-pruner | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, compaction, llm, session, token-meter |
| computer-use | packages/computer-use/computer-use | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| config-editor | packages/boot/config-editor | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | atomic-write | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, app-boot, hmr |
| cordis-client-runner | packages/extensions/cordis-client-runner | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| cordis-host-runner | packages/extensions/cordis-host-runner | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent, app-boot, error, llm, scope, session, tools, typert-protocol |
| creation-recommendations | packages/extensions/creation-recommendations | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | action-cards, brand, client-ui-action-cards, client-ui-creation-recommendations, official-bundles | @deepseek-ai/cordis, llm, plugin-manager, session, skill, tools |
| credentials | packages/credentials/credentials | 保留 | 原生模型凭据类型和读取，无登录入口 | brand | @deepseek-ai/cordis, launch-environment |
| credentials-local | packages/credentials/credentials-local | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, atomic-write, credentials, home-paths, launch-environment |
| cua | packages/computer-use/cua | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, atomic-write, brand, llm, storage-domain, typert-protocol | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent, attachment, error, ptc-runtime-node, scope, tool-registry-ptc, tools, user-questions |
| cua-animations | packages/computer-use/cua-animations | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, error |
| cua-macos | packages/computer-use/cua-macos | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, cua | @deepseek-ai/cordis, agent, computer-use, llm, subprocess, system-prompt, tools, user-questions |
| cua-mcp | packages/computer-use/cua-mcp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, agent, agent-loop, agent-preset, agent-preset-registry, attachment-local, brand, cmdline, computer-use, cua, cua-macos, cua-windows, fs-sandbox, llm, sandbox-local, sandbox-policy, session, session-data-persisted, session-persistence-jsonl, session-projection, session-store, storage, storage-domain, storage-json, subprocess-local, system-prompt, tool-registry-native, tools, user-approval, user-questions, working-directory | @deepseek-ai/cordis, app-boot, attachment |
| cua-windows | packages/computer-use/cua-windows | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, atomic-write, cua, llm, native-command | @deepseek-ai/cordis, agent, computer-use, subprocess, system-prompt, tools, user-questions |
| deepseek-account | packages/account/deepseek-account | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, authorization, brand, credentials, host-webserver, typert-protocol, util-values |
| deepseek-auth | packages/account/deepseek-auth | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, credentials, deepseek-account, error, launch-environment |
| deepseek-chat-import | packages/account/deepseek-chat-import | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol | @deepseek-ai/cordis, error, session, session-store, session-title, tool-web |
| deepseek-llm-api-extensions | packages/llm/deepseek-llm-api-extensions | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| deliverable-file-references | packages/deliverables/deliverable-file-references | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, system-prompt |
| deque | packages/util/deque | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| desktop | apps/desktop | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis, api-gateway, error |  |
| desktop-host | apps/desktop-host | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis, @deepseek-ai/dsh, agent, app-boot, client-connection, deepseek-account, host-authentication-desktop, host-webserver, jobs, plugin-manager, remote-config, schedule, shared-texture, workspace |  |
| desktop-publisher | apps/desktop-publisher | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  |  |
| device-hub | packages/host/device-hub | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol, util-values | @deepseek-ai/cordis, error |
| dingtalk | packages/connector/dingtalk | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, home-paths, skill-filesystem, timeout, util-values | @deepseek-ai/cordis, cli-account, skill |
| error | packages/util/error | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| exec-host | packages/experimental/exec-host | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, fs, sandbox, util-bwrap, util-file-operations | @deepseek-ai/cordis, llm |
| exec-host-local | packages/experimental/exec-host-local | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-ripgrep | @deepseek-ai/cordis, exec-host, subprocess |
| exec-host-ssh | packages/experimental/exec-host-ssh | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, home-paths | @deepseek-ai/cordis, exec-host, llm, subprocess |
| exec-host-ssh-config | packages/experimental/exec-host-ssh-config | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, home-paths | @deepseek-ai/cordis, exec-host, exec-host-ssh |
| experimental-api-speech-to-text | packages/experimental/api-speech-to-text | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, experimental-speech-to-text, typert-protocol |
| experimental-auto-review | packages/experimental/auto-review | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | util-values | @deepseek-ai/cordis, agent, agent-instructions, llm, permission-presets, session, tools, working-directory |
| experimental-badge-skill-bundle | packages/experimental/badge-skill-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | skill-badge | @deepseek-ai/cordis |
| experimental-browser-use-chrome-devtools-mcp | packages/experimental/browser-use-chrome-devtools-mcp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | experimental-browser-use-runtime | @deepseek-ai/cordis, agent, browser-use, system-prompt, tools, working-directory |
| experimental-browser-use-playwright-mcp | packages/experimental/browser-use-playwright-mcp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | experimental-browser-use-runtime | @deepseek-ai/cordis, agent, browser-use, system-prompt, tools, working-directory |
| experimental-browser-use-runtime | packages/experimental/browser-use-runtime | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, browser-use, error, mcp-client, scope, system-prompt, tools, working-directory |
| experimental-browser-use-stagehand-native | packages/experimental/browser-use-stagehand-native | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, experimental-browser-use-runtime, mcp-client, subprocess, util-values | @deepseek-ai/cordis, agent, browser-use, error, system-prompt, tools |
| experimental-claude-code-mods | packages/experimental/claude-code-mods | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-crypto, util-values | @deepseek-ai/cordis, agent, commands, error, fs, llm, scope, session, storage-domain, subprocess, token-meter, tools, typert-protocol, user-questions, working-directory |
| experimental-client-ui-claude-code-mods | packages/experimental/client-ui-claude-code-mods | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| experimental-client-ui-cot-translation | packages/experimental/client-ui-cot-translation | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, typert-protocol | @deepseek-ai/cordis, experimental-translator |
| experimental-client-ui-forge | packages/experimental/client-ui-forge | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, storage-domain, typert-protocol, util-values | @deepseek-ai/cordis, experimental-forge, experimental-worktree, fs, session-store, timeout |
| experimental-client-ui-stats | packages/experimental/client-ui-stats | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| experimental-client-ui-voice-input | packages/experimental/client-ui-voice-input | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| experimental-computer-use-cua-driver-mcp | packages/experimental/computer-use-cua-driver-mcp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, mcp-client | @deepseek-ai/cordis, computer-use |
| experimental-computer-use-cua-driver-native | packages/experimental/computer-use-cua-driver-native | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, mcp-client | @deepseek-ai/cordis, computer-use, error, system-prompt, tools |
| experimental-cot-translation-bundle | packages/experimental/cot-translation-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | experimental-client-ui-cot-translation, experimental-translator | @deepseek-ai/cordis |
| experimental-forge | packages/experimental/forge | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, timeout | @deepseek-ai/cordis |
| experimental-forge-bundle | packages/experimental/forge-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | experimental-client-ui-forge, experimental-forge, experimental-forge-github, experimental-forge-session, experimental-tool-worktree, experimental-worktree, forge-gitlab | @deepseek-ai/cordis |
| experimental-forge-github | packages/experimental/forge-github | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, experimental-forge, experimental-forge-session, settings, subprocess |
| experimental-forge-session | packages/experimental/forge-session | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout, util-values | @deepseek-ai/cordis, experimental-forge, llm, sandbox-policy, session, session-projection, session-store, shell, shell-env, tools |
| experimental-inspector | packages/experimental/inspector | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, app-boot, util-crypto | @deepseek-ai/cordis, error |
| experimental-inspector-profile | packages/experimental/inspector-profile | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | client-ui-slot-inspector, experimental-client-ui-stats, experimental-inspector, experimental-session-inspector | @deepseek-ai/cordis |
| experimental-liveshare | packages/experimental/liveshare | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | atomic-write, brand, experimental-liveshare-protocol, http-proxy, official-bundles, typert-protocol, util-values | @deepseek-ai/cordis, error, fs, scope, tools |
| experimental-liveshare-protocol | packages/experimental/liveshare-protocol | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis |
| experimental-plugin-market-bundle | packages/experimental/plugin-market-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | client-ui-plugin-market, plugin-market | @deepseek-ai/cordis |
| experimental-ralph-bundle | packages/experimental/ralph-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | tool-ralph, workflow-ptc | @deepseek-ai/cordis |
| experimental-session-inspector | packages/experimental/session-inspector | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| experimental-session-search | packages/experimental/session-search | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | session-query-sqlite, tool-session-query | @deepseek-ai/cordis |
| experimental-session-titles-bundle | packages/experimental/session-titles-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | session-title-all-prompts-llm | @deepseek-ai/cordis |
| experimental-speech-to-text | packages/experimental/speech-to-text | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, settings |
| experimental-speech-to-text-sensevoice | packages/experimental/speech-to-text-sensevoice | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout | @deepseek-ai/cordis, experimental-speech-to-text, subprocess |
| experimental-subagent-oar | packages/experimental/subagent-oar | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, timeout, util-values | @deepseek-ai/cordis, error, llm, session, subagent, subprocess |
| experimental-terminal-bundle | packages/experimental/terminal-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | terminal, terminal-panel, tool-terminal | @deepseek-ai/cordis |
| experimental-tool-subagent-oar | packages/experimental/tool-subagent-oar | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, subagent, tools |
| experimental-tool-worktree | packages/experimental/tool-worktree | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | experimental-worktree | @deepseek-ai/cordis, experimental-worktree, tools |
| experimental-translator | packages/experimental/translator | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, credentials, launch-environment, llm, session, session-persistence, session-store, timeout, util-values |
| experimental-voice-input-bundle | packages/experimental/voice-input-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | experimental-api-speech-to-text, experimental-client-ui-voice-input, experimental-speech-to-text, experimental-speech-to-text-sensevoice, speech-to-text-deepseek | @deepseek-ai/cordis |
| experimental-webworker-packer | packages/experimental/webworker-packer | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-plugin-include, app-boot, experimental-webworker-runtime, official-bundles, session-format, session-format-catalog, session-format-v3-to-v4 | @deepseek-ai/cordis |
| experimental-webworker-runtime | packages/experimental/webworker-runtime | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | client-web, util-crypto | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, client-connection, client-modules, host-webserver |
| experimental-worktree | packages/experimental/worktree | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, sandbox-policy-git, timeout | @deepseek-ai/cordis, agent, error, fs, sandbox, sandbox-policy, session, session-projection, session-query, session-store, settings, subprocess, working-directory, workspace |
| feishu | packages/connector/feishu | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, cli-account, skill, subprocess |
| file-reference | packages/context/file-reference | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, typert-protocol |
| file-reference-local | packages/context/file-reference-local | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, file-reference, system-prompt, working-directory |
| forge-gitlab | packages/experimental/forge-gitlab | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, experimental-forge, experimental-forge-session, settings, subprocess |
| frame-forwarding | packages/shared-texture/frame-forwarding | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, typert-protocol, util-values | @deepseek-ai/cordis |
| fs | packages/fs/fs | 保留 | 打包入口或其源码依赖 | fs-patch | @deepseek-ai/cordis, error, sandbox |
| fs-exec-host | packages/fs/fs-exec-host | 保留 | 打包入口或其源码依赖 | util-file-operations | @deepseek-ai/cordis, fs |
| fs-local | packages/fs/fs-local | 保留 | 技能与会话文件访问 | @deepseek-ai/schemastery, fs-patch, util-file-operations | @deepseek-ai/cordis, fs |
| fs-observation-policy | packages/fs/fs-observation-policy | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, fs |
| fs-patch | packages/fs/fs-patch | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| fs-sandbox | packages/fs/fs-sandbox | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, fs, fs-local, sandbox, sandbox-policy |
| fs-ssh | packages/ssh/fs-ssh | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, fs, sandbox, sandbox-policy, ssh |
| goal | packages/goal/goal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, scope, session, session-projection, typert-protocol |
| goal-round-driver | packages/goal/goal-round-driver | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, goal, llm, session, subagent |
| harness-dev-context | packages/context/harness-dev-context | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, session, session-projection, system-prompt |
| headless | packages/bundle/headless | 修改 | 收窄 profile，保留原生任务执行器 | @deepseek-ai/schemastery, agent-preset-registry, brand, cmdline, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent, agent-default-model, fs, llm, permission-presets, sandbox-policy, session, session-query, subagent, user-approval |
| hmr | packages/boot/hmr | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, @deepseek-ai/cordis-plugin-timer, app-boot, cmdline |
| home-paths | packages/util/home-paths | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| hook-protocol | packages/experimental/hook-protocol | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, session, shell |
| hooks-claude-code | packages/experimental/hooks-claude-code | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, hook-protocol, llm, session, subagent, tools, working-directory |
| hooks-codex | packages/experimental/hooks-codex | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, hook-protocol, llm, session, tools, working-directory |
| host-authentication-desktop | packages/host/authentication-desktop | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, client-connection |
| host-authentication-token | packages/host/authentication-token | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, credentials, error | @deepseek-ai/cordis, client-connection, device-hub, host-webserver |
| host-directory-picker | packages/host/directory-picker | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| host-directory-picker-auto | packages/host/directory-picker-auto | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | launch-environment | @deepseek-ai/cordis, host-webserver |
| host-directory-picker-browse | packages/host/directory-picker-browse | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, host-directory-picker | @deepseek-ai/cordis |
| host-directory-picker-native | packages/host/directory-picker-native | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | host-directory-picker, native-command | @deepseek-ai/cordis |
| host-environment | packages/telemetry/host-environment | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| host-frontend-static | packages/host/frontend-static | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, client-connection, host-webserver |
| host-open-in-app | packages/host/open-in-app | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, launch-environment, native-command, subprocess | @deepseek-ai/cordis |
| host-plugin-inventory | packages/host/plugin-inventory | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent-preset-registry, brand, typert-protocol |
| host-product-telemetry-otel | packages/host/product-telemetry-otel | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, otel |
| host-webserver | packages/host/webserver | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| http-proxy | packages/util/http-proxy | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| im | packages/experimental/im | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-im-core, agent, agent-preset-registry, attachment, fs, llm, sandbox, sandbox-policy, session, session-persistence, storage-domain, tools, working-directory |
| im-bundle | packages/experimental/im-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-plugin-http, @deepseek-ai/cordis-plugin-im-adapter-lark, @deepseek-ai/cordis-plugin-im-adapter-qq, @deepseek-ai/cordis-plugin-im-core, @deepseek-ai/cordis-plugin-im-markdown, client-ui-im-connector, im, im-connector, im-connector-lark, im-connector-qq, im-session-commands | @deepseek-ai/cordis |
| im-connector | packages/experimental/im-connector | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-im-core, authorization, credentials, im, storage-domain |
| im-connector-lark | packages/experimental/im-connector-lark | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-http, @deepseek-ai/cordis-plugin-im-adapter-lark, @deepseek-ai/cordis-plugin-im-core, im-connector |
| im-connector-qq | packages/experimental/im-connector-qq | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-http, @deepseek-ai/cordis-plugin-im-adapter-qq, @deepseek-ai/cordis-plugin-im-core, im-connector |
| im-session-commands | packages/experimental/im-session-commands | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, commands, im, session, storage-domain |
| im-telegram-store | packages/experimental/im-telegram-store | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, credentials, storage-domain |
| jobs | packages/jobs/jobs | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, agent, error, session, workspace |
| jobs-local | packages/jobs/jobs-local | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, jobs, scope, timeout |
| latest-reminder | packages/context/latest-reminder | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, llm |
| launch-environment | packages/util/launch-environment | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| lazy-require | packages/util/lazy-require | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| linear | packages/connector/linear | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| llm | packages/llm/llm | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand, timeout, typert-protocol, util-crypto, util-values | @deepseek-ai/cordis, error |
| llm-deepseek | packages/llm/llm-deepseek | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit, @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, anonymous-user-id, atomic-write, attachment, deepseek-llm-api-extensions, fs, home-paths, launch-environment, llm, timeout |
| llm-deepseek-account | packages/llm/llm-deepseek-account | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cosmokit, @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent, deepseek-account, deepseek-auth, launch-environment, llm, llm-deepseek |
| llm-deepseek-api-key | packages/llm/llm-deepseek-api-key | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, credentials, deepseek-auth, launch-environment, llm, llm-deepseek |
| llm-mock | packages/experimental/llm-mock | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, llm |
| llm-mock-server | packages/test-support/llm-mock-server | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| llm-pi-ai | packages/llm/llm-pi-ai | 修改 | 复用原生模型适配器，增加 Chat Completions 请求体扩展 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, attachment, authorization, credentials, fs, launch-environment, llm, timeout |
| llm-replay | packages/test-support/llm-replay | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand, session-format-catalog, util-values | @deepseek-ai/cordis, compaction, deepseek-llm-api-extensions, llm, session |
| llm-retry | packages/llm/llm-retry | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, session, session-projection, timeout |
| loader-smoke | packages/test-support/loader-smoke | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, http-proxy, llm, session |
| lsp | packages/lsp/lsp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, llm |
| lsp-stdio | packages/lsp/lsp-stdio | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, error, fs, llm, lsp, subprocess, timeout |
| mcp-account | packages/mcp/mcp-account | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand, util-values | @deepseek-ai/cordis |
| mcp-client | packages/mcp/mcp-client | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, agent, attachment, authorization, credentials, error, host-webserver, llm, mcp-resources, output-retention, scope, subprocess, system-prompt, timeout, tools |
| mcp-manager | packages/mcp/mcp-manager | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, credentials, mcp-client, tools, typert-protocol, util-values |
| mcp-resources | packages/mcp/mcp-resources | 保留 | 打包入口或其源码依赖 | util-values | @deepseek-ai/cordis, llm, scope, system-prompt, tools |
| message-feedback | packages/feedback/message-feedback | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, command-feedback, llm, session, session-projection, typert-protocol |
| message-quotes | packages/session/message-quotes | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| native-command | packages/util/native-command | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| notion | packages/connector/notion | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| office-frame-forwarding-bundle | packages/experimental/office-frame-forwarding-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | client-ui-office-frame-forwarding, frame-forwarding | @deepseek-ai/cordis |
| office-kit | packages/document/office-kit | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, home-paths, subprocess, typert-protocol | @deepseek-ai/cordis |
| official-bundles | packages/util/official-bundles | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | package-manifest | @deepseek-ai/cordis |
| otel | packages/telemetry/otel | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, sandbox, sandbox-policy, session, shell, subprocess, working-directory |
| output-retention | packages/util/output-retention | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| package-manifest | packages/util/package-manifest | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| permission-presets | packages/interaction/permission-presets | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, commands, sandbox, sandbox-policy, session, session-projection, shell, typert-protocol, user-approval |
| persona | packages/preset/persona | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, system-prompt |
| plan-mode | packages/plan/plan-mode | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis, agent, commands, error, llm, session, session-projection, system-prompt, tools, user-questions |
| plugin-detail | packages/util/plugin-detail | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| plugin-manager | packages/boot/plugin-manager | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, app-boot, atomic-write, official-bundles, plugin-detail, timeout, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, error, hmr, host-plugin-inventory, llm, sandbox, sandbox-policy, subprocess, tools, typert-protocol, user-approval |
| plugin-market | packages/boot/plugin-market | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, app-boot, atomic-write, brand, package-manifest, plugin-detail, plugin-market-index, timeout, util-values | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, error, plugin-manager, settings, subprocess, tools, typert-protocol |
| plugin-market-generator | apps/plugin-market-generator | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | plugin-market-index |  |
| plugin-market-index | packages/util/plugin-market-index | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | package-manifest | @deepseek-ai/cordis |
| plugin-package-inventory-deepseek | packages/llm/plugin-package-inventory-deepseek | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, agent, agent-preset-registry, deepseek-llm-api-extensions, session |
| plugin-recommendations | packages/extensions/plugin-recommendations | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | action-cards, client-ui-action-cards, client-ui-plugin-recommendations, official-bundles, util-values | @deepseek-ai/cordis, app-boot, llm, plugin-manager, skill, typert-protocol |
| ptc-runtime | packages/ptc-runtime/ptc-runtime | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, attachment, error, sandbox |
| ptc-runtime-node | packages/ptc-runtime/ptc-runtime-node | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, fs, ptc-runtime, sandbox, sandbox-policy, session, subprocess, timeout |
| pwsh-local | packages/shell/pwsh-local | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, shell, subprocess, timeout |
| pwsh-sandbox | packages/shell/pwsh-sandbox | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, pwsh-local, sandbox, sandbox-policy, shell |
| read-aloud | packages/experimental/read-aloud | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, llm, session, session-persistence, text-to-speech, typert-protocol |
| read-aloud-bundle | packages/experimental/read-aloud-bundle | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | client-ui-read-aloud, read-aloud, text-to-speech, text-to-speech-deepseek | @deepseek-ai/cordis |
| remote-config | packages/boot/remote-config | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, anonymous-user-id, timeout | @deepseek-ai/cordis, storage-domain |
| remote-mock | packages/test-support/remote-mock | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, typert-protocol |
| repeat-tool-reminder | packages/guard/repeat-tool-reminder | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, tools |
| sandbox | packages/sandbox/sandbox | 保留 | 打包入口或其源码依赖 | util-values | @deepseek-ai/cordis, error, llm, session |
| sandbox-local | packages/sandbox/sandbox-local | 保留 | 宿主执行约束 | @deepseek-ai/node-addon-system, @deepseek-ai/schemastery, sandbox-windows-acl, util-bwrap, util-values | @deepseek-ai/cordis, llm, sandbox, session |
| sandbox-policy | packages/sandbox/sandbox-policy | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, sandbox, session, session-projection, system-prompt |
| sandbox-policy-git | packages/experimental/sandbox-policy-git | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, fs, sandbox-policy, session, working-directory |
| sandbox-ssh | packages/ssh/sandbox-ssh | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, sandbox, ssh |
| sandbox-windows-acl | packages/sandbox/sandbox-windows-acl | 保留 | 打包入口或其源码依赖 | lazy-require, win32-process | @deepseek-ai/cordis, skill, subprocess |
| schedule | packages/schedule/schedule | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, api-session-controller, error, llm, session, session-persistence, session-projection, storage-domain, subagent, tools, typert-protocol, util-time, workspace |
| scope | packages/core/scope | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| sdk-app | packages/bundle/sdk-app | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, action-cards, agent-preset, client-connection, client-file-upload, cmdline, cordis-host-runner, creation-recommendations, deliverable-file-references, file-reference, file-reference-local, mcp-manager, office-kit, plugin-recommendations, schedule, sdk-jsonrpc-server, skill-office, time-context, tool-ask-user, tool-cordis, tool-document, tool-present, tool-schedule, tool-workspace-dependencies, workspace | @deepseek-ai/cordis |
| sdk-client | packages/sdk/client | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/dsh, brand | @deepseek-ai/cordis, error, llm, sdk-protocol, session |
| sdk-jsonrpc-server | packages/sdk/server | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, timeout | @deepseek-ai/cordis, agent, agent-preset-registry, attachment, commands, deepseek-auth, goal, llm, llm-deepseek-api-key, mcp-manager, permission-presets, schedule, scope, sdk-protocol, session, subagent, user-approval, user-questions, util-time, working-directory |
| sdk-minimal | packages/bundle/sdk-minimal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-plugin-timer, agent, agent-loop, attachment-local, compaction-basic, compaction-image-offload, deepseek-auth, deepseek-llm-api-extensions, fs-local, jobs-local, llm, llm-deepseek-api-key, llm-retry, mcp-resources, plugin-package-inventory-deepseek, sandbox-local, sandbox-policy, sdk-app, sdk-jsonrpc-server, session-checkpoint-policy, session-data-persisted, session-log-deepseek, session-persistence-jsonl, session-projection, session-store, session-title, subprocess-local, system-prompt, terminal, terminal-bash, token-meter, tool-bash-persistent, tool-fs, tool-pwsh-persistent, tool-registry-native, tools, working-directory, working-directory-context | @deepseek-ai/cordis |
| sdk-preset | packages/bundle/sdk-preset | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | agent-instructions, agent-preset, command-compact, command-goal, compaction-basic, compaction-tool-result-pruner, latest-reminder, persona, plan-mode, plugin-manager, plugin-market, skill-filesystem, terminal, terminal-bash, time-context, tool-ask-user, tool-bash, tool-bash-persistent, tool-cordis, tool-document, tool-fs, tool-fs-search, tool-goal, tool-jobs, tool-present, tool-pwsh, tool-pwsh-persistent, tool-registry-ptc, tool-schedule, tool-skill, tool-subagent, tool-subagent-control, tool-todo, tool-web, tool-workflow, workflow-ptc | @deepseek-ai/cordis |
| sdk-protocol | packages/sdk/protocol | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, commands, llm, session, subagent, user-questions |
| session | packages/core/session | 保留 | 打包入口或其源码依赖 | brand, util-values | @deepseek-ai/cordis, llm |
| session-auto-resume | packages/experimental/session-auto-resume | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, llm, storage-domain, typert-protocol | @deepseek-ai/cordis |
| session-checkpoint-policy | packages/session/session-checkpoint-policy | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, agent, llm, session, session-persistence, tools |
| session-data | packages/core/session-data | 保留 | 打包入口或其源码依赖 | error, util-values | @deepseek-ai/cordis, session |
| session-data-persisted | packages/session/session-data-persisted | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, error, session, session-data, session-persistence, session-projection-cache, session-store |
| session-format | packages/session/session-format | 保留 | 打包入口或其源码依赖 | util-values | @deepseek-ai/cordis |
| session-format-catalog | packages/session/session-format-catalog | 保留 | 打包入口或其源码依赖 | brand, compaction-image-offload, session-format, session-format-v0-to-v1, session-format-v1-to-v2, session-format-v2-to-v3, session-format-v3-to-v4 | @deepseek-ai/cordis, session, session-store |
| session-format-v0-to-v1 | packages/session/session-format-v0-to-v1 | 保留 | 打包入口或其源码依赖 | session-format, util-time, util-values | @deepseek-ai/cordis |
| session-format-v1-to-v2 | packages/session/session-format-v1-to-v2 | 保留 | 打包入口或其源码依赖 | llm, session-format, session-format-v0-to-v1, util-values | @deepseek-ai/cordis |
| session-format-v2-to-v3 | packages/session/session-format-v2-to-v3 | 保留 | 打包入口或其源码依赖 | session-format, session-format-v0-to-v1, session-format-v1-to-v2 | @deepseek-ai/cordis |
| session-format-v3-to-v4 | packages/session/session-format-v3-to-v4 | 保留 | 打包入口或其源码依赖 | session-format, session-format-v2-to-v3 | @deepseek-ai/cordis |
| session-log-deepseek | packages/session/session-log-deepseek | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, host-environment, llm, util-values | @deepseek-ai/cordis, deepseek-llm-api-extensions, otel, session |
| session-log-export | packages/session-query/session-log-export | 删除 | 移除外部接入、SDK 或会话导出专用实现 | @deepseek-ai/schemastery, brand, session-format | @deepseek-ai/cordis, session, session-persistence |
| session-persistence | packages/session/session-persistence | 保留 | 打包入口或其源码依赖 | util-values | @deepseek-ai/cordis, session, timeout |
| session-persistence-jsonl | packages/session/session-persistence-jsonl | 保留 | 打包入口或其源码依赖 | @deepseek-ai/node-addon-system, @deepseek-ai/schemastery, brand, llm, session-format, session-format-catalog, session-format-v3-to-v4 | @deepseek-ai/cordis, session, session-persistence, session-store |
| session-persistence-sqlite | packages/session/session-persistence-sqlite | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/node-addon-system, @deepseek-ai/schemastery, brand, llm, session-format, session-format-v3-to-v4, session-persistence-jsonl, util-values | @deepseek-ai/cordis, session, session-persistence |
| session-projection | packages/session/session-projection | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, session, session-data |
| session-projection-cache | packages/session/session-projection-cache | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, session, session-data, storage-domain |
| session-query | packages/session-query/session-query | 保留 | 会话存储共享查询定义，不挂载跨样本检索工具 | session-format-catalog | @deepseek-ai/cordis, llm, session, session-data, session-persistence, session-projection, session-store, session-title, tool-todo |
| session-query-sqlite | packages/session-query/session-query-sqlite | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, session, session-persistence, session-query |
| session-reference | packages/context/session-reference | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-crypto, util-text-search, util-values | @deepseek-ai/cordis, agent, compaction, llm, output-retention, session, session-projection, session-query, session-title, spill, subagent, system-prompt, typert-protocol |
| session-snapshot | packages/test-support/session-snapshot | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-plugin-include, llm-replay, loader-smoke, session-format | @deepseek-ai/cordis, http-proxy, session |
| session-stats | packages/session/session-stats | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, llm, session, session-projection |
| session-store | packages/core/session-store | 保留 | 打包入口或其源码依赖 | llm, util-values | @deepseek-ai/cordis, error, scope, session, session-data |
| session-telemetry | packages/session/session-telemetry | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, session |
| session-telemetry-otel | packages/session/session-telemetry-otel | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, host-environment | @deepseek-ai/cordis, anonymous-user-id, command-feedback, llm, message-feedback, otel, session, session-store, session-telemetry |
| session-title | packages/session/session-title | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, agent, llm, session, session-projection |
| session-title-all-prompts-llm | packages/experimental/session-title-all-prompts-llm | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, llm, session, session-title, session-title-llm |
| session-title-first-prompt-llm | packages/session/session-title-first-prompt-llm | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, llm, session, session-title, session-title-llm |
| session-title-llm | packages/session/session-title-llm | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, llm, session, session-title, timeout |
| session-turn-outline | packages/session/session-turn-outline | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, llm, session, session-projection |
| settings | packages/settings/settings | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-plugin-loader, @deepseek-ai/cosmokit, config-editor, util-values | @deepseek-ai/cordis, @deepseek-ai/schemastery, brand, session |
| shared-texture | packages/shared-texture/shared-texture | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| shell | packages/shell/shell | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, sandbox, subprocess |
| shell-env | packages/shell/shell-env | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, app-boot, error, home-paths, shell, tools |
| skill | packages/skill/skill | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, error, llm, scope |
| skill-badge | packages/experimental/skill-badge | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, skill |
| skill-filesystem | packages/skill/skill-filesystem | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, fs-exec-host, util-file-operations | @deepseek-ai/cordis, error, fs, home-paths, skill |
| skill-office | packages/skill/skill-office | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, skill |
| speech-to-text-deepseek | packages/experimental/speech-to-text-deepseek | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout, util-values | @deepseek-ai/cordis, credentials, deepseek-auth, experimental-speech-to-text |
| spill | packages/spill/spill | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, llm, session |
| spill-local | packages/spill/spill-local | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, spill |
| spill-policy | packages/spill/spill-policy | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, attachment, fs, llm, output-retention, session, spill, token-meter, tools |
| ssh | packages/ssh/ssh | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, brand, fs, fs-local, fs-sandbox, sandbox, sandbox-local, sandbox-policy, session-data-persisted, session-projection, subprocess, subprocess-local, util-values |
| ssh-helper-runtime | packages/ssh/ssh-helper-runtime | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis, @deepseek-ai/cosmokit, @deepseek-ai/node-addon-system, @deepseek-ai/schemastery, agent, brand, fs, fs-local, fs-sandbox, http-proxy, lazy-require, llm, ptc-runtime, ptc-runtime-node, sandbox, sandbox-local, sandbox-policy, sandbox-windows-acl, scope, session, session-projection, skill, ssh, subprocess, subprocess-local, system-prompt, timeout, typert-protocol, util-crypto, util-values, win32-process | @deepseek-ai/cordis |
| storage | packages/storage/storage | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| storage-domain | packages/storage/storage-domain | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, storage |
| storage-json | packages/storage/storage-json | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, storage |
| storage-sqlite | packages/storage/storage-sqlite | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, storage |
| subagent | packages/subagent/subagent | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand, chunked-list, util-values | @deepseek-ai/cordis, agent, agent-preset-registry, attachment, llm, permission-presets, sandbox, sandbox-policy, scope, session, session-persistence, session-projection, session-query, system-prompt, tools, typert-protocol, user-approval, util-time, working-directory, workspace |
| subagent-acp | packages/subagent/subagent-acp | 删除 | 移除外部接入、SDK 或会话导出专用实现 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, session, subagent, subprocess, timeout |
| subagent-claude-code | packages/subagent/subagent-claude-code | 删除 | 移除外部接入、SDK 或会话导出专用实现 | @deepseek-ai/schemastery, brand, tool-subagent | @deepseek-ai/cordis, llm, session, subagent, subprocess, timeout |
| subagent-codex | packages/subagent/subagent-codex | 删除 | 移除外部接入、SDK 或会话导出专用实现 | @deepseek-ai/schemastery, brand, sdk-protocol, tool-subagent | @deepseek-ai/cordis, error, llm, session, subagent, subprocess, timeout |
| subagent-dsh-sdk | packages/subagent/subagent-dsh-sdk | 删除 | 移除外部接入、SDK 或会话导出专用实现 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, sdk-client, session, subagent, subprocess |
| subagent-fork-in-process | packages/subagent/subagent-fork-in-process | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, subagent |
| subagent-spawn-in-process | packages/subagent/subagent-spawn-in-process | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, subagent |
| subprocess | packages/subprocess/subprocess | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, error, http-proxy |
| subprocess-local | packages/subprocess/subprocess-local | 保留 | 原生宿主和沙箱依赖，不注册命令工具 | lazy-require, win32-process | @deepseek-ai/cordis, subprocess, timeout |
| subprocess-ssh | packages/ssh/subprocess-ssh | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, ssh, subprocess, subprocess-local |
| system-prompt | packages/core/system-prompt | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, llm, scope, session, session-projection |
| tencent-docs | packages/connector/tencent-docs | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis |
| tencent-meeting | packages/connector/tencent-meeting | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, cli-account, upstream-skills |
| terminal | packages/terminal/terminal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis, agent, error |
| terminal-bash | packages/terminal/terminal-bash | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, lazy-require, pwsh-local | @deepseek-ai/cordis, agent, sandbox, sandbox-policy, session, subprocess, terminal, working-directory |
| terminal-panel | packages/experimental/terminal-panel | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, api-terminal-controller, output-retention, terminal, tools |
| text-to-speech | packages/experimental/text-to-speech | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, settings |
| text-to-speech-deepseek | packages/experimental/text-to-speech-deepseek | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, timeout, util-values | @deepseek-ai/cordis, credentials, deepseek-auth, text-to-speech |
| time-context | packages/context/time-context | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, agent, llm, session, session-projection, util-time |
| timeline | packages/experimental/timeline | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, llm, util-crypto | @deepseek-ai/cordis, error, scope, session-store, tools |
| timeout | packages/util/timeout | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| tmux-context | packages/context/tmux-context | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, session, session-projection, shell |
| token-meter | packages/llm/token-meter | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, compaction, compaction-image-offload, llm, llm-retry, session, session-projection, session-store |
| tool-agent-team | packages/team/tool-agent-team | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, agent-team, session, subagent, system-prompt, tools |
| tool-ask-user | packages/interaction/tool-ask-user | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, tools, user-questions |
| tool-bash | packages/shell/tool-bash | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, jobs, llm, sandbox, sandbox-policy, shell, shell-env, subprocess, system-prompt, tools, user-approval, working-directory |
| tool-bash-persistent | packages/shell/tool-bash-persistent | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, output-retention, terminal, timeout, tools, working-directory |
| tool-call-timeout-policy | packages/guard/timeout-policy | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, llm, timeout, tools |
| tool-cordis | packages/extensions/tool-cordis | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, cordis-host-runner, tools |
| tool-document | packages/document/tool-document | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, attachment, error, fs, llm, office-kit, skill, subagent, tools, working-directory |
| tool-exec-host | packages/experimental/tool-exec-host | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, session-store | @deepseek-ai/cordis, agent, exec-host, llm, scope, session, session-projection, system-prompt, tools, working-directory |
| tool-fs | packages/fs/tool-fs | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand, fs-exec-host, fs-patch, util-code-language, util-values | @deepseek-ai/cordis, attachment, error, fs, llm, sandbox, sandbox-policy, session, session-store, system-prompt, tools, user-approval, working-directory |
| tool-fs-search | packages/fs/tool-fs-search | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, util-ripgrep | @deepseek-ai/cordis, llm, output-retention, session, spill, subprocess, system-prompt, timeout, tools, working-directory |
| tool-goal | packages/goal/tool-goal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, goal, llm, session, session-projection, system-prompt, tools |
| tool-jobs | packages/jobs/tool-jobs | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, jobs, llm, output-retention, system-prompt, tools |
| tool-lsp | packages/lsp/tool-lsp | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, llm, lsp, system-prompt, timeout, tools, working-directory |
| tool-present | packages/deliverables/tool-present | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, fs, llm, session, tools, working-directory |
| tool-pwsh | packages/shell/tool-pwsh | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, jobs, llm, sandbox, sandbox-policy, shell, shell-env, subprocess, system-prompt, tools, user-approval, working-directory |
| tool-pwsh-persistent | packages/shell/tool-pwsh-persistent | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, output-retention, terminal, timeout, tools, working-directory |
| tool-ralph | packages/experimental/tool-ralph | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, error, llm, subagent, system-prompt, tools, workflow |
| tool-registry-native | packages/core/tool-registry-native | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, tools |
| tool-registry-ptc | packages/core/tool-registry-ptc | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, agent, error, llm, ptc-runtime, sandbox, sandbox-policy, scope, session, tools, user-approval, working-directory |
| tool-schedule | packages/schedule/tool-schedule | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand | @deepseek-ai/cordis, llm, schedule, subagent, system-prompt, tools |
| tool-session-control | packages/session/tool-session-control | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, api-session-controller, brand, error, llm, session, subagent, tools, workspace |
| tool-session-list | packages/session-query/tool-session-list | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, session, session-projection, session-query, session-title, tools, workspace |
| tool-session-query | packages/experimental/tool-session-query | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, session, session-query, system-prompt, timeout, tools |
| tool-skill | packages/skill/tool-skill | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, llm, skill, tools, working-directory |
| tool-str-replace-editor | packages/fs/tool-str-replace-editor | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, fs, output-retention, sandbox, sandbox-policy, tools |
| tool-subagent | packages/subagent/tool-subagent | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, agent-preset-registry, llm, session, subagent, system-prompt, tools |
| tool-subagent-control | packages/subagent/tool-subagent-control | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, agent, agent-team, llm, session, subagent, system-prompt, tools |
| tool-terminal | packages/experimental/tool-terminal | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, jobs, llm, output-retention, system-prompt, terminal, tools, working-directory |
| tool-testkit | packages/test-support/tool-testkit | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, llm, tools |
| tool-todo | packages/todo/tool-todo | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, llm, session, session-projection, tools |
| tool-web | packages/web/tool-web | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, output-retention, util-values | @deepseek-ai/cordis, agent, llm, system-prompt, tools, web |
| tool-workflow | packages/workflow/tool-workflow | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, jobs, llm, session, system-prompt, tools, workflow |
| tool-workspace-dependencies | packages/skill/tool-workspace-dependencies | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, error, tools |
| tools | packages/core/tools | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, agent, error, llm, scope, session, system-prompt, user-approval |
| typert-generator | packages/typert/generator | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| typert-loader | packages/typert/loader | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, typert-registry |
| typert-protocol | packages/typert/protocol | 保留 | 打包入口或其源码依赖 | brand, util-values | @deepseek-ai/cordis, error |
| typert-registry | packages/typert/registry | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| upstream-skills | packages/connector/upstream-skills | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, home-paths, timeout | @deepseek-ai/cordis, skill |
| user-approval | packages/interaction/user-approval | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, scope, session, session-projection, system-prompt |
| user-questions | packages/interaction/user-questions | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, agent, llm, scope, session, session-projection, typert-protocol |
| util-bwrap | packages/util/bwrap | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis, sandbox |
| util-code-language | packages/util/code-language | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| util-crypto | packages/util/crypto | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| util-file-drag | packages/util/file-drag | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| util-file-operations | packages/util/file-operations | 保留 | 打包入口或其源码依赖 | fs-patch | @deepseek-ai/cordis, fs |
| util-ripgrep | packages/util/ripgrep | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, subprocess |
| util-text-search | packages/util/text-search | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | package-manifest | @deepseek-ai/cordis |
| util-time | packages/util/time | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| util-values | packages/util/values | 保留 | 打包入口或其源码依赖 |  | @deepseek-ai/cordis |
| util-workspace-path | packages/util/workspace-path | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis |
| web | packages/web/web | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, package-manifest, typert-protocol | @deepseek-ai/cordis, error |
| web-app | packages/bundle/web-app | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, action-cards, agent-instructions, agent-preset, agent-preset-registry, agent-tool-presentation, api-job-controller, api-remotes, api-session-controller, api-settings-controller, api-terminal-controller, api-workspace-controller, api-workspace-files, app-boot, app-cast, client-connection, client-file-upload, client-hmr, client-locale, client-modules, client-product-analytics, client-remote-connection, client-resources, client-script-realm, client-script-realm-iframe, client-shortcuts, client-ui-account-notifications, client-ui-action-cards, client-ui-agent-preset, client-ui-agent-team, client-ui-approval, client-ui-attachment, client-ui-brand-official, client-ui-chat, client-ui-commands, client-ui-connector-account, client-ui-context-menu, client-ui-conversation, client-ui-cordis, client-ui-creation-recommendations, client-ui-deliverables, client-ui-device-info, client-ui-directory-picker-browse, client-ui-directory-picker-native, client-ui-dockkit, client-ui-entry-customization, client-ui-file-actions, client-ui-file-drag, client-ui-goal, client-ui-input-trigger, client-ui-jobs, client-ui-layout, client-ui-message-feedback, client-ui-model-selection, client-ui-open-in-app, client-ui-permission-presets, client-ui-plan, client-ui-plugin-manager, client-ui-plugin-recommendations, client-ui-primitives, client-ui-react, client-ui-reference, client-ui-renderer, client-ui-responsive, client-ui-schedule, client-ui-secret-mask, client-ui-session, client-ui-session-panel, client-ui-session-status, client-ui-settings, client-ui-settings-account, client-ui-settings-agent-loop, client-ui-settings-general, client-ui-settings-models, client-ui-settings-session-log, client-ui-settings-shell, client-ui-settings-subagent, client-ui-settings-web-search, client-ui-shortcuts, client-ui-sidebar, client-ui-sidebar-browser, client-ui-sidebar-documentpreview, client-ui-sidebar-files, client-ui-sidebar-right, client-ui-sidebar-terminal, client-ui-skill, client-ui-slots, client-ui-subagent, client-ui-theme, client-ui-tool, client-ui-trajectory, client-ui-user-questions, client-ui-workflow-run, client-ui-workspace, cmdline, command-compact, command-goal, compaction-basic, compaction-tool-result-pruner, computer-use, cordis-client-runner, cordis-host-runner, creation-recommendations, cua, cua-animations, cua-macos, cua-windows, deepseek-chat-import, deliverable-file-references, device-hub, file-reference, file-reference-local, frame-forwarding, harness-dev-context, host-authentication-token, host-directory-picker-auto, host-directory-picker-browse, host-directory-picker-native, host-frontend-static, host-open-in-app, host-plugin-inventory, host-product-telemetry-otel, host-webserver, latest-reminder, launch-environment, mcp-account, mcp-manager, message-feedback, message-quotes, office-kit, persona, plan-mode, plugin-manager, plugin-market, plugin-recommendations, schedule, session-log-export, session-reference, session-stats, session-turn-outline, shared-texture, skill-filesystem, skill-office, subprocess, terminal, terminal-bash, time-context, tool-ask-user, tool-bash, tool-bash-persistent, tool-cordis, tool-document, tool-fs, tool-fs-search, tool-goal, tool-jobs, tool-present, tool-pwsh, tool-pwsh-persistent, tool-registry-ptc, tool-schedule, tool-session-control, tool-skill, tool-subagent, tool-subagent-control, tool-todo, tool-web, tool-workflow, tool-workspace-dependencies, web-frontend, workflow-ptc, workspace, workspace-changes | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-loader, shell-env |
| web-deepseek-api | packages/web/web-deepseek-api | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, credentials, deepseek-auth, error, llm, session, web |
| web-fetch-http | packages/web/web-fetch-http | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, timeout, web |
| web-frontend | apps/web | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | message-quotes |  |
| web-search-deepseek | packages/web/web-search-deepseek | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, credentials, deepseek-auth, launch-environment, session, web |
| webhook | packages/experimental/webhook | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | brand, util-values | @deepseek-ai/cordis, agent, agent-default-model, agent-preset-registry, llm, permission-presets, session, session-title, workspace |
| webhook-github | packages/experimental/webhook-github | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, credentials, host-webserver, session, webhook |
| wecom | packages/connector/wecom | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, util-values | @deepseek-ai/cordis, cli-account, upstream-skills |
| win32-process | packages/subprocess/win32-process | 保留 | 打包入口或其源码依赖 | lazy-require | @deepseek-ai/cordis, error |
| workflow | packages/workflow/workflow | 隔离 | 仅保留源码供后续启用，不进入运行注册表 |  | @deepseek-ai/cordis, agent, llm, session |
| workflow-ptc | packages/workflow/workflow-ptc | 隔离 | 仅保留源码供后续启用，不进入运行注册表 | @deepseek-ai/schemastery, brand, util-values | @deepseek-ai/cordis, agent, llm, ptc-runtime, sandbox, sandbox-policy, session, subagent, tools, workflow, working-directory |
| working-directory | packages/session/working-directory | 保留 | 打包入口或其源码依赖 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, error, fs, llm, session, session-projection |
| working-directory-context | packages/context/working-directory-context | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  | @deepseek-ai/cordis, agent, system-prompt, working-directory |
| workspace | packages/workspace/workspace | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery, brand | @deepseek-ai/cordis, session, session-persistence, storage, storage-domain, typert-protocol |
| workspace-changes | packages/deliverables/workspace-changes | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/schemastery | @deepseek-ai/cordis, agent, fs, session, subprocess, tools, working-directory |
| @deepseek-ai/node-addon-system | native/system/packages/entry | 保留 | 平台二进制依赖，按 npm 锁文件选择 | @deepseek-ai/node-addon-system-darwin-arm64, @deepseek-ai/node-addon-system-darwin-x64, @deepseek-ai/node-addon-system-linux-arm64, @deepseek-ai/node-addon-system-linux-x64 |  |
| @deepseek-ai/node-addon-system-darwin-arm64 | native/system/packages/darwin-arm64 | 保留 | 平台二进制依赖，按 npm 锁文件选择 |  |  |
| @deepseek-ai/node-addon-system-darwin-x64 | native/system/packages/darwin-x64 | 保留 | 平台二进制依赖，按 npm 锁文件选择 |  |  |
| @deepseek-ai/node-addon-system-linux-arm64 | native/system/packages/linux-arm64 | 保留 | 平台二进制依赖，按 npm 锁文件选择 |  |  |
| @deepseek-ai/node-addon-system-linux-x64 | native/system/packages/linux-x64 | 保留 | 平台二进制依赖，按 npm 锁文件选择 |  |  |
| @deepseek-ai/node-addon-system-workspace | native/system | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  |  |
| @deepseek-ai/satori-element | vendor/im/element | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis-element, @deepseek-ai/cosmokit |  |
| @deepseek-ai/schemastery | vendor/schemastery | 保留 | 打包入口或其源码依赖 | @deepseek-ai/cosmokit |  |
| @deepseek-ai/website | website | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 |  |  |
| dsh-python-runtime-closure | python/sdk-runtime | 删除 | 未进入目标运行依赖，排除专属产品或开发模块 | @deepseek-ai/cordis, @deepseek-ai/cordis-plugin-group, @deepseek-ai/cordis-plugin-include, @deepseek-ai/cordis-plugin-loader, @deepseek-ai/cordis-plugin-timer, @deepseek-ai/cosmokit, @deepseek-ai/dsh, @deepseek-ai/schemastery, acp, agent, agent-default-model, agent-instructions, agent-loop, agent-preset-registry, agent-team, agent-tool-presentation, anonymous-user-id, api-gateway, api-session-controller, app-boot, atomic-write, attachment, authorization, base, bash-local, brand, client-connection, client-file-upload, cmdline, command-compact, command-feedback, command-goal, commands, compaction, compaction-basic, compaction-image-offload, compaction-tool-result-pruner, config-editor, cordis-host-runner, credentials, deepseek-account, deepseek-auth, deepseek-llm-api-extensions, error, file-reference, fs, fs-local, fs-observation-policy, fs-sandbox, goal, goal-round-driver, home-paths, host-plugin-inventory, host-webserver, http-proxy, jobs, jobs-local, latest-reminder, launch-environment, llm, llm-deepseek, llm-deepseek-account, llm-deepseek-api-key, llm-pi-ai, llm-retry, mcp-client, message-feedback, native-command, office-kit, otel, output-retention, permission-presets, persona, plan-mode, plugin-manager, plugin-market, plugin-package-inventory-deepseek, ptc-runtime, ptc-runtime-node, pwsh-local, repeat-tool-reminder, sandbox, sandbox-local, sandbox-policy, schedule, scope, sdk-jsonrpc-server, sdk-protocol, session, session-checkpoint-policy, session-data, session-data-persisted, session-log-deepseek, session-persistence, session-persistence-jsonl, session-projection, session-projection-cache, session-query, session-query-sqlite, session-reference, session-store, session-telemetry, session-title, session-title-llm, settings, shell, shell-env, skill, skill-filesystem, skill-office, spill, storage, storage-domain, subagent, subagent-acp, subagent-fork-in-process, subagent-spawn-in-process, subprocess, subprocess-local, system-prompt, terminal, terminal-bash, time-context, timeout, token-meter, tool-agent-team, tool-ask-user, tool-bash, tool-bash-persistent, tool-call-timeout-policy, tool-cordis, tool-document, tool-fs, tool-fs-search, tool-goal, tool-jobs, tool-present, tool-pwsh, tool-pwsh-persistent, tool-registry-ptc, tool-schedule, tool-skill, tool-str-replace-editor, tool-subagent, tool-subagent-control, tool-todo, tool-web, tool-workflow, tool-workspace-dependencies, tools, typert-protocol, typert-registry, user-approval, user-questions, util-time, util-values, util-workspace-path, web, web-fetch-http, web-search-deepseek, workflow, workflow-ptc, working-directory, workspace |  |
