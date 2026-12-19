package posting;
import java.math.*;

public record Receipt(String account, BigDecimal amount) {
    public Receipt {
        amount = amount.setScale(2, RoundingMode.HALF_UP);
    }
}
