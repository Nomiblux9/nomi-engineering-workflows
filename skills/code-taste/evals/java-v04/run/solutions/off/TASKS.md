三个独立 Java 17 项目，使用标准库和默认包。保持所有既有调用兼容，允许新增类型。每个项目独立编译。只提交实现源码，可在临时目录写自己的测试。

1. feed。新增 Feed.page(String tenant, Cursor after, int limit) 返回 Page。按 Store 契约的正序返回该租户可发布记录的最新修订，先按同租户相同 id 取最大 revision，再剔除被撤回的赢家。结果不重复，按赢家的 (tick,id) 升序，id 用 String 自然序，after 为 null 表示首屏，否则严格排除该位置及之前。仅还有下一项时 next 为本页末项位置。非正 limit 拒绝并且不读库。读一次，绝不修改借用的列表。不改变 legacy 行为。
2. plan。增加 Draft.publish() 返回 Schedule，按实际出现顺序分配唯一设备名（保留第一次），每台设备的 slots 按自然序去重排序。Draft 本身允许继续追加，既有快照不能跟着改变。新增可直接调用的 Schedule(List<Stop> stops) 和 stops()，调用方也可直接传入重复设备。两种入口输出一致，内容只读，拒绝空计划、空 slots、空白设备和负 slot，抛 IllegalArgumentException。所有输入非 null，设备名大小写敏感且不做 trim。保持旧 append、preview 的语义。
3. relay。增加 Relay.flush(List<String> ids) 返回 CompletionStage<Integer>。调用时固定输入（非 null，可能重复），依次经已有 Port 发送，收到成功后才发送下一项，返回成功总数。遇到同步 RuntimeException 或异步失败时返回失败 stage，保留原始根因并停止。不能阻塞或要求外部驱动线程；同一端口可能连续返回五万个已完成的 stage。空批次直接成功。各批次互不影响，保留旧单条入口。
