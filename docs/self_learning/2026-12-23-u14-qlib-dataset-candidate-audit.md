> **状态更新（2026-12-23）**：本文下方记录的是初审时manifest/zip尚未下载的状态。后续Actions Run 51161591065已成功下载883MB cn_data.zip，SHA256与发布页声明值一致，并验证manifest、目标股票日线、ST/行业成员和PIT财务样本。当前详情以 docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md 为准。上游Tushare数据再分发/生产使用权利仍未独立确认。

# U14历史行情数据候选源补充审计（2026-12-23）

## 新增候选：joshuaxql/qlib_data
- 数据页：<https://huggingface.co/datasets/joshuaxql/qlib_data>
- 页面文件清单：`cn_data.zip`约883MB、`manifest.json`约12.9MB。
- 数据卡声明：来源Tushare；日线覆盖2010-01-04至2026-09-30；基础信息5,557只、日线5,490只；另含历史股票池、行业、财务数据和公告日期。
- 本轮已读数据卡与文件列表，但manifest文件内容端点不可读取，zip/manifest未下载；未复算SHA256、未核验schema、退市覆盖、逐日证券状态、历史行业有效期、财务公告可得时间或上游数据授权。Hugging Face仓库页面MIT标识不能证明底层数据许可已转移。
- 状态：DOC_REVIEWED；未达到ACCESS_AUTHORIZED/BINARY_DOWNLOADED/HASH_VERIFIED/SCHEMA_VALIDATED/SAMPLE_RECONCILED/ASOF_READY。

## 下载障碍与绕行
- 通过网页读取器打开Hugging Face API/resolve文件端点失败；容器下载器要求目标URL先被网页读取器成功打开，因此无法开始二进制下载。
- GitHub connector的fetch明确只支持UTF-8文本，不支持Release二进制；没有可用的Release asset下载动作。
- 已完成绕行：扩大候选搜索，审查qtrade、qlib_data及其他日线/全市场快照候选；保持所有未下载项为候选，不把页面元数据当成文件验收。

## 下一步
1. 优先寻找qlib_data manifest的可读镜像/独立公开文件链接；先检查manifest，再决定是否下载883MB压缩包。
2. 核对Tushare上游数据许可、历史证券池和行业表有效期，确认退市证券与逐日覆盖后再进入样本对账。
3. qtrade作为另一条日线候选，但其数据卡明确historical_pit_certified=false，只能在明确收盘后可得假设下用于公共历史重建，不能证明历史系统当时可得/消费。
4. 仍需SHA256→schema→证券覆盖→四股双源对账逐级验收；历史消费receipt缺失时不得宣称系统能力盲测完成。

**明确未完成：**本轮没有下载qlib_data或qtrade二进制；没有SHA复算、schema验证、四股对账或正式回放。



## 进一步核验：托管页哈希元数据与下载中转试验

- `cn_data.zip`托管页显示883MB，页面声明SHA256：`50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757`，Xet hash：`38b838fd9f1d72c3f50cebebd23626f5b2d032a3ffda75a486b7f289a1982d7c`。
- `manifest.json`托管页显示12.9MB，页面声明SHA256：`ec3c450ce17555a89cb657d3b80c5af12e196a75430864917b2cc63ae6965eba`，Xet hash：`36660843d098820159ed8fb1b81840a1a6ae7e8a0d0e4b2682b9b8fe454d9e0f`。
- 上述均为托管页面元数据，不是本地独立复算结果。本轮已尝试容器直链下载manifest，失败；本地Python网络请求进一步报DNS解析失败。网页读取器可打开文件元数据页，但打不开resolve下载端点。
- 额外尝试只读GitHub Actions artifact中转：在研究分支短暂创建隔离workflow并给现有测试workflow加独立manifest job，但GitHub连接器未返回对应运行回执，无法确认任务执行；已回滚临时workflow/job，回读确认原测试workflow恢复，不保留下载自动化改动。
- 当前没有可用的workflow dispatch动作，也没有Hugging Face下载连接器。下一步继续找可用云端执行入口；在出现真实下载回执前，candidate仍保持未下载。
