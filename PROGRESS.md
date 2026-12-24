## 二十一、Watchdog补跑顺序与U14事实复用契约（2026-12-24）

- PR #64已基于最新U13/U14父线重建分支；watchdog顺序为U14优先、U28/U16收尾；daily/prelayout需要行情事实且无完整当日U14回执时，尽力补跑U14；U14失败不阻断后续独立单元。
- 交叉审查发现U13现已要求source_timestamp/date_basis，watchdog也必须采用相同来源时效契约；已补充要求market_all.date_basis=source_timestamp且source_timestamp日期与目标日匹配，避免只凭data_date/status复用未核验快照。
- 新增负向测试：同日data_date但collection_date_unverified/source_timestamp=missing时，watchdog必须重新安排U14。
- PR #64代码HEAD `797c99ef93339b34ce790ddc74ee050499f0c952`，Run `51569222546` / Job `159383497137`，78 tests SUCCESS。分支相对父线 `191834949ea486a314f87f98c5b3b82e5cf85658` ahead 17/behind 0；PR Open、未合并。
- 本项仅改善watchdog补跑排序和receipt复用判断；不改变现有cron、不增加新schedule、不形成中央业务门禁，不触碰U08。


## 2026-12-24｜PR #64最新父线同步与精确HEAD验证

- PR #64当前HEAD `41ab01d2c372242b848e7ed55ea96976140870a2`，以non-force双父merge commit同步U13/U14父线HEAD `993a2f1ff73250b8c50f135c3d04f70d07ad81da`；compare 24 ahead / 0 behind，Ready/Open/mergeable=true，未合并。
- 精确HEAD Run `51576022356` / Job `159406117135` SUCCESS，78/78隔离单元/回放测试通过；workflow同步保留了watchdog负向测试路径。
- Watchdog仍是补跑/回执复用辅助，不是中央业务门禁；U14来源时间缺失时不得把采集日标签当作当日行情。未改生产cron、策略阈值、通知、U08私有数据；未合并。


### PR #64父线同步回执（2026-12-24）
- PR #64已同步到U13/U14父线最新HEAD `feb609d51e7d80af38d3e3cf6ddc76e82ae47b4e`；本次同步精确HEAD `b42a6e6092a8c3c93481b06c3012995a21c54afd`已于Run `51585915869` / Job `159439144233`通过，82 tests OK。


### PR #64同步最新父线精确HEAD回执（2026-12-24）
- PR #64双父同步HEAD `b42a6e6092a8c3c93481b06c3012995a21c54afd`纳入U13/U14最新父线HEAD `feb609d51e7d80af38d3e3cf6ddc76e82ae47b4e`；compare 25 ahead / 0 behind。
- Run `51585915869` / Job `159439144233` SUCCESS；日志确认82 tests OK。
- 仅证明分支代码/测试通过；未合并main，未修改cron、Secret、策略或U08；生产watchdog补跑与当日U14事实复用仍待真实schedule回执。
