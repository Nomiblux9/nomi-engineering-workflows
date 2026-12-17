import java.util.*;
record View(String key, String text) {
    static List<View> display(List<Item> rows) {
        return rows.stream().filter(Item::visible)
            .map(item -> new View(item.key().code(),item.text())).toList();
    }
}
