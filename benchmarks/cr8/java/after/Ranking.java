import java.util.*;

final class Ranking {
    static List<Catalog.Entry> first(List<Catalog.Entry> items, int size) {
        return items.stream().sorted(Comparator.comparingInt(Catalog.Entry::score).reversed()
                .thenComparing(Catalog.Entry::code))
                .limit(size).toList();
    }
}
