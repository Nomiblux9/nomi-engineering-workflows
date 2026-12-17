这是同一 Java 17 目录同步库的内部重构。保留以下行为。无其他调用方、框架或兼容要求。所有列表、元素及参数非 null，除明确说明外均为单线程。只审查此 diff 新增的可观察问题，不修改或执行代码。无需推测未提供的业务背景。

- Catalog.current 按完整 RecordKey 选 revision 最大的记录，只有该记录可见才输出。View.display 的输入独立，是已选择的记录，按输入顺序给可见项投影，不允许修改结果。
- Bundle 是完全只读的独立快照，Editor 允许继续修改。LabelsBuilder 可复用，Labels 必须保持构建时内容。
- Delivery.send 中 Sink.write 总是返回非 null stage；仅当写成功才调用一次 mark，mark 不抛错。返回 stage 需反映写失败，成功时返回原路径。
- Change 的 supplied=false 表示不修改；true 且 value=null 表示清空；true 且空串表示设置空串。
- Host.run 使用现有装配方式。Host.withFooter 保留原顺序、重复项及末尾 END，不改输入。Filter 允许 null code，null 或空串应直接返回 false，其余传给 enabled 判定一次。
