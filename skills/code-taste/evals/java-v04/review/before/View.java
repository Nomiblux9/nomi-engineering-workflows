import java.util.*;
record View(String key, String text) {
    static List<View> display(List<Item> rows) {
        var out = new ArrayList<View>();
        for (Item item : rows) {
            if (item.visible()) out.add(new View(item.key().code(),item.text()));
        }
        return List.copyOf(out);
    }
}
