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
}
