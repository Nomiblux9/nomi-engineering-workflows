package posting;
import java.math.BigDecimal;
import java.util.*;

public final class Journal {
    private final Map<String, BigDecimal> amounts = new HashMap<>();

    public void append(List<Receipt> items) {
        for (var item : items)
            amounts.merge(item.account(), item.amount(), BigDecimal::add);
    }

    public List<Receipt> close() {
        return amounts.entrySet().stream()
                .map(entry -> new Receipt(entry.getKey(), entry.getValue())).toList();
    }
}
