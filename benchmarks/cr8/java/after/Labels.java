import java.util.*;

final class Labels {
    static List<String> render(List<Catalog.Label> labels) {
        return labels.stream().map(Catalog.Label::text).distinct().toList();
    }
}
