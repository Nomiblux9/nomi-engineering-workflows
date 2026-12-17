import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

record Cursor(long tick, String id) implements Comparable<Cursor> {
    @Override
    public int compareTo(Cursor other) {
        int byTick = Long.compare(tick, other.tick);
        return byTick != 0 ? byTick : id.compareTo(other.id);
    }
}
record Card(String id, long tick, String title) {
    Cursor position() { return new Cursor(tick, id); }
}
record Page(List<Card> items, Cursor next) {}

public final class Feed {
    private final Store store;
    public Feed(Store store) { this.store = store; }

    public Page page(String tenant, Cursor after, int limit) {
        if (limit <= 0) throw new IllegalArgumentException("limit must be positive");

        Map<String, Row> latest = new HashMap<>();
        for (Row row : store.scan()) {
            if (tenant.equals(row.tenant())) {
                latest.merge(row.id(), row, (a, b) -> a.revision() > b.revision() ? a : b);
            }
        }

        List<Card> cards = latest.values().stream()
            .filter(r -> !r.withdrawn())
            .map(r -> new Card(r.id(), r.tick(), r.title()))
            .filter(card -> after == null || card.position().compareTo(after) > 0)
            .sorted(Comparator.comparing(Card::position))
            .limit((long) limit + 1)
            .toList();
        if (cards.size() <= limit) return new Page(cards, null);
        return new Page(cards.subList(0, limit), cards.get(limit - 1).position());
    }

    public List<Card> legacy(String tenant) {
        return store.scan().stream()
            .filter(r -> tenant.equals(r.tenant()) && !r.withdrawn())
            .map(r -> new Card(r.id(), r.tick(), r.title()))
            .toList();
    }
}
