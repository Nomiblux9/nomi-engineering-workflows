import java.time.Instant;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.NavigableMap;
import java.util.TreeMap;

final class Registry {
    private final Map<Order, Ticket> history = new HashMap<>();
    private final Map<Order, Ticket> open = new HashMap<>();
    private final NavigableMap<Instant, Map<Order, Ticket>> deadlines = new TreeMap<>();

    Ticket find(Order order) {
        return history.get(order);
    }

    void add(Ticket ticket) {
        history.put(ticket.order(), ticket);
        open.put(ticket.order(), ticket);
        deadlines.computeIfAbsent(ticket.deadline(), ignored -> new HashMap<>()).put(ticket.order(), ticket);
    }

    Ticket close(Order order) {
        Ticket ticket = open.remove(order);
        if (ticket != null) {
            var bucket = deadlines.get(ticket.deadline());
            bucket.remove(order);
            if (bucket.isEmpty()) deadlines.remove(ticket.deadline());
        }
        return ticket;
    }

    List<Ticket> due(Instant now) {
        return deadlines.headMap(now, true).values().stream()
                .flatMap(bucket -> bucket.values().stream())
                .toList();
    }
}
