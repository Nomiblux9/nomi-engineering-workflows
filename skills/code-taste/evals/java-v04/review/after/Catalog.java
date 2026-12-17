import java.util.*;
record RecordKey(String namespace, String code) {}
record Item(RecordKey key, long revision, boolean visible, String text) {}
class Catalog {
    // Rows in arrival order. Revisions unique per key, may arrive out of order.
    static Map<RecordKey,Item> current(List<Item> rows) {
        return rows.stream().filter(Item::visible).collect(
            java.util.stream.Collectors.toMap(Item::key, item -> item,
                (a,b) -> a.revision() > b.revision() ? a : b));
    }
}
