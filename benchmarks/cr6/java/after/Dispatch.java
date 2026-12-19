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

        List<Stock> candidates = routing.candidates(order.merchant(), sku);
        return inventory.allocate(candidates, units).map(stock -> {
            Ticket ticket = new Ticket(order, stock, units, deadline);
            registry.add(ticket);
            return ticket;
        });
    }

    public boolean cancel(Order order) {
        Ticket ticket = registry.close(order);
        if (ticket == null) return false;
        routing.returnLocation(ticket).ifPresent(stock -> inventory.restore(stock, ticket.units()));
        return true;
    }

    public int sweep(Instant now) {
        return Math.toIntExact(registry.due(now).stream()
                .map(Ticket::order)
                .filter(this::cancel)
                .count());
    }
}
