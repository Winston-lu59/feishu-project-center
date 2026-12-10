---
name: feishu-capture
description: 用户要求把 Codex 会话或 /fork 中的灵感保存到飞书项目中心、给当前项目追加迭代需求或新建独立项目时使用。
---

保持当前工作目录，用绝对路径运行 由安装配置记录的 scripts/capture.py（路径见用户级 Skill 的「本机安装路径」一节）。仅在用户要求保存时写入。归属含糊时询问是当前项目的需求还是独立项目。

每次新的提交先单独运行 uuidgen，记录其结果，再调用 python3。重试沿用原 UUID、归属和参数。收到不确定回执时，先使用同目录 projects.py 的 list 或 show 检查，向用户说明状态；禁止更换 UUID 重新发送同一提交。

- 独立项目使用 project --name 名称 --description 描述 --request-id UUID。默认待完善、不急，明确指定时传 --state 或 --priority。
- 当前项目需求使用 task --description 描述 --request-id UUID。默认待完成，亦可指定已上线。自动从当前目录解析绑定。若未绑定，使用 projects.py list 和用户提供的归属确认唯一记录，再传 --project 记录ID。
- 把用户文本作为独立参数安全传入。独立项目成功后返回项目记录与项目文档两个链接。若脚本提示项目已建但文档未确认，沿用原 UUID；仅在确认文档属于该项目且包含正确回链时才通过 --document-url 补写。需求归档成功后返回记录链接和归属。创建独立项目不会切换目录绑定。
