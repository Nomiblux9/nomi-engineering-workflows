import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

final class Inventory {
    private final Map<Stock, Integer> balances;

    Inventory(Map<Stock, Integer> opening) {
        balances = new HashMap<>(opening);
    }

    int available(Stock stock) {
        return balances.getOrDefault(stock, 0);
    }

    Optional<Stock> allocate(List<Stock> candidates, int units) {
        Optional<Stock> selected = candidates.stream()
                .filter(stock -> available(stock) >= units)
                .max(Comparator.comparingInt(this::available));
        selected.ifPresent(stock -> balances.compute(stock, (key, balance) -> balance - units));
        return selected;
    }

    void restore(Stock stock, int units) {
        balances.merge(stock, units, Integer::sum);
    }
}
