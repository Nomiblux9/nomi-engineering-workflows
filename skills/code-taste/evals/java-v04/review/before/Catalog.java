import java.util.*;
record RecordKey(String namespace, String code) {}
record Item(RecordKey key, long revision, boolean visible, String text) {}
class Catalog {
    // Rows in arrival order. Revisions unique per key, may arrive out of order.
    static Map<RecordKey,Item> current(List<Item> rows) {
        Map<RecordKey,Item> latest = new HashMap<>();
        for (Item item : rows) {
            latest.merge(item.key(), item, (a,b) -> a.revision() > b.revision() ? a : b);
        }
        latest.values().removeIf(item -> !item.visible());
        return latest;
    }
}
