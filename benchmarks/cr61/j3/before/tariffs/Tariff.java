package tariffs;
import java.time.LocalDate;
import java.math.BigDecimal;

@FunctionalInterface
public interface Tariff {
    BigDecimal lookup(String site, LocalDate day);
}
