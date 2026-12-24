## 27. Watchdog作为数据供给补跑器的边界（2026-12-24）

- watchdog按既有schedule回执判断数据供给是否缺失；daily/prelayout需要行情事实且无完整当日U14回执时，U14可被best-effort提前补跑，U28/U16按既定顺序收尾。
- 可复用U14回执必须同时具备当日data_date、market_all.status=ok、date_basis=source_timestamp、同日source_timestamp及正数覆盖量；collection_date_unverified不得视为已验证新鲜度。
- U14失败不阻断其他独立单元；watchdog不是中央调度器/中央业务门禁，不修改单元策略结论或阈值，也不改变现有cron。
- PR #64精确代码HEAD `797c99ef93339b34ce790ddc74ee050499f0c952`，78 tests SUCCESS（Run 51569222546 / Job 159383497137）；尚未合并main。


## PR #64父线同步后的验证边界（2026-12-24）
- 当前watchdog代码HEAD `b42a6e6092a8c3c93481b06c3012995a21c54afd`，精确Run `51585915869` / Job `159439144233`，82 tests SUCCESS。
- 此CI只验证分支代码契约；真实schedule事件、U14当日来源时间与补跑输出仍需生产回执。
