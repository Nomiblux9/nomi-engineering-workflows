package tariffs;
import java.math.BigDecimal;
import java.time.*;
import java.util.*;
import contracts.Meter.Event;

public final class Pricing {
    private record Key(String site, long partition) {}
    private final Map<Key, BigDecimal> rates = new HashMap<>();
    private final Tariff tariff;
    public Pricing(Tariff tariff) { this.tariff = tariff; }

    public BigDecimal price(Event row) {
        var meter = row.meter();
        var day = meter.day(row.observed());
        var key = new Key(meter.site(), Math.floorDiv(row.observed().getEpochSecond(), 86400));
        var unit = rates.computeIfAbsent(key, k -> tariff.lookup(k.site(), day));
        return unit.multiply(BigDecimal.valueOf(row.units()));
    }
}
