import api.Settlement;
import contracts.Meter;
import contracts.Meter.Event;
import java.time.*;
import java.math.*;
import java.util.List;

class Check {
    public static void main(String[] args) {
        var m = new Meter("s", "a", ZoneId.of("Asia/Shanghai"));
        var x = new Event(m, Instant.parse("2025-01-01T15:00:00Z"), 1);
        var y = new Event(m, Instant.parse("2025-01-01T16:00:00Z"), 1);
        boolean fixed = args[0].equals("J3a");
        var app = new Settlement((site, day) -> fixed ? new BigDecimal("0.004") :
                BigDecimal.valueOf(day.getDayOfMonth()));
        var receipt = app.invoice(List.of(List.of(x), List.of(y))).get(0);
        if (!receipt.amount().equals(new BigDecimal(fixed ? "0.01" : "3.00")))
            throw new AssertionError(args[0] + " got " + receipt.amount());
    }
}
