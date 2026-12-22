# ComfyUI Seedance 预算节点

[English](README.md)

支持 Seedance 2.0、2.5 和 2.6 的两个节点：一个把重抽也算进去，告诉你一组镜头要花多少钱；另一个生成视频，到预算上限就停。

| 节点 | 作用 | 是否收费 |
| --- | --- | --- |
| **Seedance Cost (free)** | 按镜头数 × 秒数 × 抽卡次数算价格 | 否，不需要密钥 |
| **Seedance Video (PxRouter, paid)** | 生成一条视频，输出 `VIDEO`，可接 Save Video 等视频节点 | 是 |

## 安装

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/Aboo815/comfyui-seedance-budget
```

重启 ComfyUI 就能用，不用装其他东西。节点在 **video/seedance** 分类下。

要生成视频，请在启动 ComfyUI 之前设置密钥：

```bash
export PXROUTER_API_KEY="你的密钥"      # Windows：set PXROUTER_API_KEY=你的密钥
```

密钥不会出现在节点里，所以分享工作流时不会泄露。

## 花费怎么控制

- 提交前会检查 `max_usd_this_clip`（单条上限）和 `total_budget_usd`（总预算）。总花费按 `output/seedance/ledger.json` 里的记录计算。
- ComfyUI 没关的时候，用同样的设置再次运行会直接用已有视频，不重复收费。想再抽一次，把 `take` 调大。
- 重启 ComfyUI 后，同样的设置会重新生成并收费。要取回之前的视频，把任务 ID 填进 `resume_task_id`。
- 点取消只会停止等待，已经付费的任务还在继续。任务 ID 在日志和账本里，24 小时内可以取回。
- 提交失败不会自动重试，因为任务可能已经创建并计费。

金额按 `seedance.py` 里的价格表估算，核对于 2026 年 12 月 22 日。

## 使用前请了解

- 视频通过 [PxRouter](https://pricing.pxrouter.com/zh/?utm_source=github&utm_medium=readme&utm_campaign=comfyui_node) 低价线路生成，属于第三方渠道，不是官方直连。建议先小额充值（最低 $3），用自己的提示词测试。
- `first_frame_url` 必须是公开的 https 图片链接，这一版还不能上传本地图片。
- 0.1.0 版在 ComfyUI 里通过了模拟接口测试，还没有用本节点做过付费生成。
- 本项目由与 PxRouter 合作的人制作。

更多免费工具：[pricing.pxrouter.com/zh/tools](https://pricing.pxrouter.com/zh/tools/)

MIT 许可证。
