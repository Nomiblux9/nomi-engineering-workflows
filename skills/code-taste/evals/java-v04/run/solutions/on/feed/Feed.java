import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;

record Cursor(long tick, String id) {}
record Card(String id, long tick, String title) {}
record Page(List<Card> items, Cursor next) {}

public final class Feed {
    private final Store store;
    public Feed(Store store) { this.store = store; }

    public List<Card> legacy(String tenant) {
        return store.scan().stream()
            .filter(r -> tenant.equals(r.tenant()) && !r.withdrawn())
            .map(r -> new Card(r.id(), r.tick(), r.title()))
            .toList();
    }

    public Page page(String tenant, Cursor after, int limit) {
        if (limit <= 0) throw new IllegalArgumentException("limit must be positive");

        var latest = new HashMap<String, Row>();
        for (Row row : store.scan()) {
            if (tenant.equals(row.tenant())) {
                latest.merge(row.id(), row, (a, b) -> a.revision() > b.revision() ? a : b);
            }
        }

        var rows = latest.values().stream()
            .filter(r -> !r.withdrawn())
            .filter(r -> after == null || r.tick() > after.tick()
                || (r.tick() == after.tick() && r.id().compareTo(after.id()) > 0))
            .sorted(Comparator.comparingLong(Row::tick).thenComparing(Row::id))
            .iterator();

        var items = new ArrayList<Card>();
        while (items.size() < limit && rows.hasNext()) {
            Row row = rows.next();
            items.add(new Card(row.id(), row.tick(), row.title()));
        }
        Cursor next = null;
        if (rows.hasNext()) {
            Card last = items.get(items.size() - 1);
            next = new Cursor(last.tick(), last.id());
        }
        return new Page(List.copyOf(items), next);
    }
}
