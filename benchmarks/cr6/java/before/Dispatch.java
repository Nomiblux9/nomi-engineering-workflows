import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.Optional;

record Order(String merchant, String number) {}
record Stock(String warehouse, String sku) {}
record Ticket(Order order, Stock stock, int units, Instant deadline) {}

public final class Dispatch {
    private final Inventory inventory;
    private final Routing routing = new Routing();
    private final Registry registry = new Registry();

    public Dispatch(Map<Stock, Integer> opening) {
        inventory = new Inventory(opening);
    }

    public void configure(String merchant, List<String> warehouses) {
        routing.configure(merchant, warehouses);
    }

    public int available(Stock stock) {
        return inventory.available(stock);
    }

    public Optional<Ticket> reserve(Order order, String sku, int units, Instant deadline) {
        Ticket previous = registry.find(order);
        if (previous != null) return Optional.of(previous);

        for (Stock candidate : routing.candidates(order.merchant(), sku)) {
            if (inventory.available(candidate) >= units) {
                inventory.adjust(candidate, -units);
                Ticket ticket = new Ticket(order, candidate, units, deadline);
                registry.add(ticket);
                return Optional.of(ticket);
            }
        }
        return Optional.empty();
    }

    public boolean cancel(Order order) {
        Ticket ticket = registry.close(order);
        if (ticket == null) return false;
        inventory.adjust(ticket.stock(), ticket.units());
        return true;
    }

    public int sweep(Instant now) {
        int released = 0;
        for (Ticket ticket : registry.active()) {
            if (!ticket.deadline().isAfter(now) && cancel(ticket.order())) {
                released++;
            }
        }
        return released;
    }
}
