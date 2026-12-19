import java.time.Instant;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.NavigableMap;
import java.util.TreeMap;

final class Registry {
    private final Map<String, Ticket> history = new HashMap<>();
    private final Map<Order, Ticket> open = new HashMap<>();
    private final NavigableMap<Instant, Ticket> deadlines = new TreeMap<>();

    Ticket find(Order order) {
        return history.get(order.number());
    }

    void add(Ticket ticket) {
        history.put(ticket.order().number(), ticket);
        open.put(ticket.order(), ticket);
        deadlines.put(ticket.deadline(), ticket);
    }

    Ticket close(Order order) {
        Ticket ticket = open.remove(order);
        if (ticket != null) deadlines.remove(ticket.deadline(), ticket);
        return ticket;
    }

    List<Ticket> due(Instant now) {
        return List.copyOf(deadlines.headMap(now, true).values());
    }
}
