package tariffs;
import java.math.BigDecimal;
import contracts.Meter.Event;

public final class Pricing {
    private final Tariff tariff;
    public Pricing(Tariff tariff) { this.tariff = tariff; }

    public BigDecimal price(Event row) {
        var meter = row.meter();
        var day = meter.day(row.observed());
        return tariff.lookup(meter.site(), day).multiply(BigDecimal.valueOf(row.units()));
    }
}
