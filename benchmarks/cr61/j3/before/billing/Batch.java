package billing;
import java.math.BigDecimal;
import java.util.*;
import contracts.Meter.Event;
import posting.Receipt;
import tariffs.Pricing;

public final class Batch {
    private final Pricing pricing;
    public Batch(Pricing pricing) { this.pricing = pricing; }

    public Map<String, BigDecimal> totals(List<Event> rows) {
        Map<String, BigDecimal> totals = new HashMap<>();
        for (var row : rows)
            totals.merge(row.meter().account(), pricing.price(row), BigDecimal::add);
        return totals;
    }

    public List<Receipt> preview(List<Event> rows) {
        return totals(rows).entrySet().stream()
                .map(e -> new Receipt(e.getKey(), e.getValue())).toList();
    }
}
