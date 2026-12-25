# 2026-12-26 断点续接与多线并行认领回执

## 执行纪律
- 依据小艺多线作战蓝图：先读现场与经验档案；任务按责任域拆分；每项唯一owner和写入scope；无硬依赖任务立即并行；等待回执时继续独立任务并预约复核；失败隔离，不阻塞其他线。
- 业务主线仍为 xiaoyi-astock；不触碰旧GPT A股主仓。
- 本轮先在 Issue #74 追加GPT当前会话的认领评论，再创建本分支。未声称小艺/豆包/其他Agent已接单；未把静态文档当真实Agent心跳。
- Issue #74 comment id：8070390942。
- 本分支：`gpt/parallel-resume-claim-and-sync-20261226`，从main创建。

## 多线任务台账
| Task | Owner | Scope | 状态 | 下一步 |
|---|---|---|---|---|
| L1 门禁PR审查 | GPT当前会话 | PR #97 / #93 | 进行中；#97最新HEAD已找到精确CI，仍未合并 | 独立审查diff、确认基线与Review，再决定是否请求合并 |
| L2 28单元运行矩阵 | GPT当前会话 | 公开27单元静态检查；U08仅审公共排除规则 | 静态矩阵已在PR #97候选文档；动态全量test未执行 | 先做轻量抽查差异，再安排隔离动态回执 |
| L3 调度与回执 | GPT当前会话 | scheduled-run / watchdog / afterhours | 发现自然schedule、test隔离与生产回执需分层；schedule整体丢失仍无独立外部监测 | 继续核对最近Run，等待预约回执；不改生产cron/Secret |
| L4 文档与错误档案 | GPT当前会话 | AGENTS / PROGRESS / ERRORS / self_learning | 本分支正在同步 | 每个文件写入后回读内容与SHA |
| L5 并行补位 | GPT当前会话 | 不依赖上述等待项的只读复核 | 持续 | 选择独立低风险核查，不空等 |

## 已回读基线与证据
- main审查基线：PR #97 base SHA `cedb956882df00c804315010747bc35c149584c4`。
- AGENTS.md blob SHA：`ef304c620f3ef7197d9548ec9918469f73a08ebb`。
- PROGRESS.md blob SHA：`b692ddaecc54e703d1141af6a6ed0c63dda344b4`。
- ERRORS.md blob SHA：`a59c83c0e728df0a36d82c614c51a2257b8706c8`。
- PR #97当前head：`2c6853b5d3f89d4ffe29b8be2018289a89d306b1`，base仍为`cedb956882df00c804315010747bc35c149584c4`，Open / unmerged。
- 精确HEAD关联Actions Run `51810074263` / Job `160172787621`，event=pull_request，unit-tests job及可见步骤SUCCESS。该接口未给出测试数量；不编造数量。CI不等于生产自然schedule或真实行情验收。
- PR #97文件清单包括：run_group、scheduled-run workflow、三项新增回归测试、28单元闭市静态矩阵、门禁审计文档、PROGRESS/ERRORS/README/deployment更新。
- PR #96仍Open / unmerged，head `c05fb26899a2ff79534dfab7ce8a8881519893b5`，base记录为较早的`4a7a14571a27fc891dda5ca3ef686249faa538e4`；PR #93仍Open / unmerged，head `08f204b5f6fae8176a0f31af418f1cc542a5b6a1`，base同为较早SHA。两者需要追平当前main并重新验收，不能仅凭旧HEAD CI合并。
- PR #97文档/PR描述仍保留旧的“最新测试HEAD=160f...”叙述；当前PR head已变为2c685...，本轮已找到该head对应Run 51810074263。应更新过期回执文字，避免审计者误认当前测试SHA。

## 当前结论与待办
1. GATE-001/003/009/010的修复候选在PR #97；正常闭市生产仍受保护，test闭市可启动，normal+force在创建目录前拒绝，test dispatch跳过生产runtime-data与main报告回写。
2. PR #97仍未合并；本轮没有合并、改生产cron、Secret、Runner权限、外部触发器或交易策略。
3. PR #97的28单元矩阵是静态审计，不等于27个公开单元的闭市动态全量test。
4. afterhours自然schedule与watchdog仍需要真实Run/Job/单元输出/新鲜度回执；同平台watchdog无法防止GitHub schedule整体失效。
5. PR #96/#93都需刷新到当前main并对最终HEAD重新CI；避免与#97共享文件并行冲突。
6. U26正式cases.jsonl跨workflow生产恢复、U13供应商资金流长期覆盖、U27陈旧来源呈现仍分别验收，不互相替代。

## 防复发
- 文档规则、代码实现、精确HEAD CI、单元动态回执、自然schedule、生产数据真实性、生产验收分别记账。
- 等待CI/平台回执时必须记录下一检查点并继续无依赖任务。
- 不重复实现已有PR修复；先查Issue/PR/主线文件/历史案例。
- 对U08只核对公共Runner和snapshot排除名单，不读取私有持仓、私有状态或密钥。


## 2026-12-25 22:45 +08｜最新简报与陈旧来源补充
- main报告提交 `cedb956882df00c804315010747bc35c149584c4`更新了`reports/daily_brief_2026-12-25.md`（SHA `26979853d2de3e055f3769a0859f42ee7195865c`）；U23 run_id `u23_daily_review-20261225224531-1490f4`。
- 因此20:44审计中“当日简报不存在”只代表当时状态，现已由后续报告覆盖；最新状态是简报存在。
- U12风险来源仍是2026-12-21，stale_input=unknown；fact_date多处UNKNOWN。记录E-115，继续检查U27陈旧输入展示与afterhours四消费者独立回执。不能把U23新鲜等同U22/U26/U27均新鲜。


## 2026-12-26｜U27陈旧来源与CI路径覆盖补充
- 最新简报发现U12 2026-12-21来源仍显示`stale_input=unknown`。U27根因是UNKNOWN优先于已知过期日期，且未读取`fact_ref.data_date`。PR #101加入日期优先级修复与4项回归。
- 发现广域单测workflow的PR path filter漏掉U27代码/测试；PR #101已加入两条路径，待精确HEAD CI回执。
- 首次查询时PR #101对应Run尚未出现；随后已取得精确HEAD Run `51810625277` / Job `160174568923` SUCCESS，145 tests OK。PR仍未合并，生产部署仍待验收。


## PR #101精确HEAD CI完成
- PR #101 head `cd11f14c8521ea047387db23d4f0bb1a2a5f0742`，Run `51810625277` / Job `160174568923` SUCCESS，145 tests OK。
- U27四项新回归均通过；workflow path filter覆盖U27代码与测试。
- PR仍Open/Draft/未合并；生产简报和自然afterhours回执尚未验证。


### PR整合顺序与共享文件冲突控制
- PR #97与#93/#96/#101共享`.github/workflows/test-pre-layout.yml`、PROGRESS/ERRORS/README等文件；#96还共享`ci/run_group.py`。PR #100是本轮文档总账，也共享README/PROGRESS/ERRORS。
- 为避免旧分支覆盖新状态，不并行合并。建议顺序：先独立审查并处理#97；再将#101追平最新main并复核CI；随后分别刷新#93、#96（各自重新CI）；最后刷新#100文档账本。每一步都以当时main SHA为父线，不能仅按PR创建时间排序。
- 当前所有相关PR均未由本轮合并；#100/#101为本轮新增Draft PR，等待独立Review与集成窗口。


## PR #100文档同步PR
- Draft PR #100：`https://github.com/liyinghui0002/xiaoyi-astock/pull/100`；5个文件，文档/任务台账同步，不改业务代码或生产配置。
- 已回读分支文件，AGENTS、PROGRESS、ERRORS、README与self_learning台账均包含本轮规则与最新证据；PR仍未合并。


### 2026-12-25生产afterhours输出链回读（runtime-data）
- runtime-data分支存在同日U14/U22/U23/U26/U27五份最新输出，均为`data_date=2026-12-25`：
  - U14 SHA `fa211439413921398d213d9bad476f31f9dfd2a3`，run `u14_market_feed-20261225224419-d52f99`，market_all 5584 symbols、pages_fail=0、market_count_status=ok，但quality_status=partial且source_timestamp=missing。
  - U22 SHA `b5ce742ef646da51828acbe5773973af232d92db`，run `u22_close_archive-20261225224531-61945c`。
  - U23 SHA `64dfd3a6e24f702c5f8eabf81dd3ce466343f477`，run `u23_daily_review-20261225224531-1490f4`。
  - U26 SHA `05c76d40b0b4d2eca8dec4d207366cc8c31c2cf5`，run `u26_learning-20261225224531-51e193`，new_cases=15（verified success=1/fail=6/pending=8）。
  - U27 SHA `e6170e9a1d6d1b10057d520bdb13b83ca4422911`，run `u27_display-20261225224539-6b4364`，units=15。
- 这证明四个afterhours消费者均有同日生产输出，但不证明自然schedule event；workflow Run/Job仍未从本次公开可用证据中定位。
- U27 source_sections仍含U12 2026-12-21旧输出且stale_input=unknown；其他来源fact_date也大量UNKNOWN。
- 现行afterhours完成判定会因U14 market_all quality_status=partial、以及U27任何stale/unknown source section而拒绝完成，导致已产出四个同日结果仍可能继续watchdog补跑。PR #101新增修复候选：把“输出链完成”与“输入新鲜度/质量警告”分离，允许同日可用partial数据与准确标注的stale/unknown来源完成交付，不让一个单元的陈旧输入阻塞其他独立单元。


## PR #101 afterhours门禁CI失败修复
- 首轮Run `51810900998` / Job `160175467937`因`ci/run_group.py:256`语法错误失败；根因是注释误写字面量`\n`。已修复为真实换行，最新HEAD `55daad68909427fd4226b8bcf63c0969223d1e7c`等待重跑CI。详见E-118。
