import java.util.HashMap;
import java.util.Map;

final class Inventory {
    private final Map<Stock, Integer> balances;

    Inventory(Map<Stock, Integer> opening) {
        balances = new HashMap<>(opening);
    }

    int available(Stock stock) {
        return balances.getOrDefault(stock, 0);
    }

    void adjust(Stock stock, int delta) {
        balances.merge(stock, delta, Integer::sum);
    }
}
