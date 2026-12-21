import java.util.*;

public final class Catalog {
    private Catalog() {}
    public record Edition(String code, long version, boolean listed) {}
    public record Entry(String code, int score) {}
    public record Label(String code, String text) {}

    public static Optional<Edition> display(List<Edition> history) {
        return Editions.resolve(history);
    }

    public static List<Entry> section(List<Entry> items, int size) {
        return Ranking.first(items, size);
    }

    public static List<String> badges(List<Label> labels) {
        return Labels.render(labels);
    }

    public static List<String> digest(List<List<String>> contributions) {
        return Digest.collect(contributions);
    }
}
