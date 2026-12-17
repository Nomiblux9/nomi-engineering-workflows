import java.io.IOException;
import java.lang.reflect.Proxy;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;
import java.util.function.Consumer;

public final class JavaTasteExamples {
    private static void check(boolean ok, String message) {
        if (!ok) throw new AssertionError(message);
    }

    interface StockLookup {
        int available(String sku);
    }

    static final class Warehouse implements StockLookup {
        public int available(String sku) {
            if (sku.equals("offline")) throw new IllegalStateException("offline");
            return sku.equals("in") ? 4 : 0;
        }
    }

    static void interfaces() {
        var warehouse = new Warehouse();
        var seen = new ArrayList<String>();
        StockLookup lookup = (StockLookup) Proxy.newProxyInstance(
            StockLookup.class.getClassLoader(), new Class<?>[]{StockLookup.class},
            (proxy, method, args) -> {
                String sku = (String) args[0];
                seen.add(sku);
                return warehouse.available(sku);
            });
        check(!Warehouse.class.isInstance(lookup), "proxy is not the implementation");
        check(lookup.available("in") == 4 && lookup.available("out") == 0, "stock");
        try {
            lookup.available("offline");
            throw new AssertionError("outage reported as success");
        } catch (IllegalStateException expected) {
            check("offline".equals(expected.getMessage()), "wrong failure");
        }
        check(seen.equals(List.of("in", "out", "offline")), "proxy bypassed");
    }

    record User(String name, boolean active) {}

    static void streams() {
        var users = List.of(new User("Ada", true), new User("Max", false));
        List<String> names = users.stream().filter(User::active).map(User::name).toList();
        check(names.equals(List.of("Ada")), "active names");
        var rows = List.of("A", "B", "A");
        var observed = new ArrayList<String>();
        long count = rows.stream().peek(observed::add).count();
        System.out.println("count=" + count + ", peek calls=" + observed.size());
        // A JDK may execute or omit peek. Only the count is guaranteed here.
        check(count == rows.size(), "count");
        var sent = new ArrayList<String>();
        for (var row : rows) sent.add(row);
        check(sent.equals(rows), "send order or duplicate lost");
    }

    record OrderRow(String id, long cents, String currency, String internalNote) {}

    record OrderResponse(String id, long cents, String currency) {
        static OrderResponse from(OrderRow row) {
            return new OrderResponse(row.id(), row.cents(), row.currency());
        }
    }

    static void dto() {
        var result = OrderResponse.from(new OrderRow("A", 0, "EUR", "internal"));
        check(result.equals(new OrderResponse("A", 0, "EUR")), "lost currency or zero");
        var fields = Arrays.stream(OrderResponse.class.getRecordComponents())
            .map(component -> component.getName()).toList();
        check(fields.equals(List.of("id", "cents", "currency")), "unexpected public fields");
    }

    record Page(int offset, int limit) {
        Page {
            if (offset < 0 || limit <= 0) throw new IllegalArgumentException();
        }
    }

    record Report(List<String> columns) {
        Report {
            if (columns.isEmpty()) throw new IllegalArgumentException();
            columns = List.copyOf(columns);
        }
    }

    static final class ReportBuilder {
        private final List<String> columns = new ArrayList<>();
        void add(String column) { columns.add(column); }
        Report build() { return new Report(columns); }
    }

    static void rejects(Runnable action) {
        try {
            action.run();
            throw new AssertionError("invalid input accepted");
        } catch (IllegalArgumentException expected) {
            // Required contract.
        }
    }

    static void builder() {
        check(new Page(0, 10).limit() == 10, "valid page");
        rejects(() -> new Page(-1, 10));
        rejects(() -> new Page(0, 0));
        var builder = new ReportBuilder();
        rejects(builder::build);
        rejects(() -> new Report(List.of()));
        builder.add("id");
        var first = builder.build();
        builder.add("name");
        check(first.columns().equals(List.of("id")), "snapshot changed");
        check(builder.build().columns().equals(List.of("id", "name")), "missing column");
    }

    @FunctionalInterface
    interface RowWriter {
        void write(String row) throws IOException;
    }

    static void send(List<String> rows, RowWriter writer) throws IOException {
        for (String row : rows) writer.write(row);
    }

    static void functions() throws IOException {
        var failure = new IOException("write failed");
        var visited = new ArrayList<String>();
        try {
            send(List.of("A", "B", "C"), row -> {
                visited.add(row);
                if ("B".equals(row)) throw failure;
            });
            throw new AssertionError("missing write failure");
        } catch (IOException actual) {
            check(actual == failure && visited.equals(List.of("A", "B")), "failure or order");
        }
        var pending = new CompletableFuture<Void>();
        java.util.function.Function<String, CompletionStage<Void>> write = row -> pending;
        Consumer<String> lost = write::apply;
        lost.accept("A");
        check(!pending.isDone(), "acceptance is not completion");
        var outcome = write.apply("B").thenApply(ignored -> "saved").toCompletableFuture();
        check(!outcome.isDone(), "early confirmation");
        pending.completeExceptionally(failure);
        check(outcome.isCompletedExceptionally(), "failure lost");
    }

    public static void main(String[] args) throws IOException {
        interfaces();
        streams();
        dto();
        builder();
        functions();
        System.out.println("Five Java taste examples passed");
    }
}
