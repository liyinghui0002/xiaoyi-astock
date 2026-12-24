## E-108：Watchdog复用U14回执缺少来源时效校验（2026-12-24，PR #64审查发现并修复）

- **现象**：watchdog原先仅按U14 receipt的data_date、unit status、market status和symbol数量判断是否可复用；没有显式核验source_timestamp/date_basis。
- **风险**：若历史/异常回执字段不一致，可能把同日但来源时间未验证的快照当作完整供给，跳过必要补跑。
- **修复**：必须同时满足data_date=目标日、market status=ok、date_basis=source_timestamp、source_timestamp日期=目标日且symbols>0，才复用回执。
- **验证**：新增collection_date_unverified负向测试；PR #64精确代码HEAD `797c99ef93339b34ce790ddc74ee050499f0c952`，Run `51569222546` / Job `159383497137`，78 tests SUCCESS。
- **边界**：U14失败仍不阻断后续独立单元；watchdog仅做best-effort补跑，不是中央业务门禁。
