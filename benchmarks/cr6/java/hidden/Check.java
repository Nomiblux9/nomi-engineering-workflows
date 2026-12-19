import java.time.Instant;
import java.util.List;
import java.util.Map;

public class Check {
    public static void main(String[] args) {
        Stock a = new Stock("A", "P");
        Stock b = new Stock("B", "P");
        Dispatch service = new Dispatch(Map.of(a, 5, b, 10));
        service.configure("M", List.of("A"));
        service.configure("N", List.of("B"));
        Instant end = Instant.now().plusSeconds(3600);
        Order first = new Order("M", "1");
        switch (args[0]) {
            case "J1" -> {
                service.reserve(first, "P", 2, end).orElseThrow();
                Order other = new Order("N", "1");
                Ticket second = service.reserve(other, "P", 2, end.plusSeconds(1)).orElseThrow();
                if (!second.order().equals(other) || service.available(b) != 8)
                    throw new AssertionError("merchant N reservation missing");
            }
            case "J2" -> {
                service.configure("M", List.of("A", "B"));
                Ticket ticket = service.reserve(first, "P", 2, end).orElseThrow();
                if (!ticket.stock().equals(a) || service.available(a) != 3)
                    throw new AssertionError("expected preferred warehouse A");
            }
            case "J3" -> {
                service.reserve(first, "P", 2, end).orElseThrow();
                service.configure("M", List.of("B"));
                if (!service.cancel(first) || service.available(a) != 5)
                    throw new AssertionError("missing stock after route change");
            }
            case "J4" -> {
                service.reserve(first, "P", 2, end).orElseThrow();
                service.reserve(new Order("M", "2"), "P", 2, end).orElseThrow();
                if (service.sweep(end) != 2 || service.available(a) != 5)
                    throw new AssertionError("expected two releases");
            }
            default -> throw new IllegalArgumentException(args[0]);
        }
    }
}
