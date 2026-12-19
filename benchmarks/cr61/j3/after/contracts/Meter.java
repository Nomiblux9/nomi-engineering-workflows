package contracts;
import java.time.*;

public record Meter(String site, String account, ZoneId zone) {
    public record Event(Meter meter, Instant observed, long units) {}
    public LocalDate day(Instant when) {
        return when.atZone(zone).toLocalDate();
    }
}
