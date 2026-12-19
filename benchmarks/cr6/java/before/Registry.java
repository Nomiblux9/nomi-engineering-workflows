import java.util.HashMap;
import java.util.List;
import java.util.Map;

final class Registry {
    private final Map<Order, Ticket> history = new HashMap<>();
    private final Map<Order, Ticket> open = new HashMap<>();

    Ticket find(Order order) {
        return history.get(order);
    }

    void add(Ticket ticket) {
        history.put(ticket.order(), ticket);
        open.put(ticket.order(), ticket);
    }

    Ticket close(Order order) {
        return open.remove(order);
    }

    List<Ticket> active() {
        return List.copyOf(open.values());
    }
}
