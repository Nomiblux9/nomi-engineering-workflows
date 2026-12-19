import java.util.Optional;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

final class Routing {
    private final Map<String, List<String>> routes = new HashMap<>();

    void configure(String merchant, List<String> warehouses) {
        routes.put(merchant, List.copyOf(warehouses));
    }

    List<Stock> candidates(String merchant, String sku) {
        return routes.getOrDefault(merchant, List.of()).stream()
                .map(warehouse -> new Stock(warehouse, sku))
                .toList();
    }

    Optional<Stock> returnLocation(Ticket ticket) {
        return candidates(ticket.order().merchant(), ticket.stock().sku()).stream()
                .filter(ticket.stock()::equals)
                .findFirst();
    }
}
