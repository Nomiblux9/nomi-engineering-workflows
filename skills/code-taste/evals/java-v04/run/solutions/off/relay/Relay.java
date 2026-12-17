import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;

public final class Relay {
    private final Port port;
    public Relay(Port port) { this.port = port; }
    public CompletionStage<Void> send(String id) { return port.send(id); }

    public CompletionStage<Integer> flush(List<String> ids) {
        CompletionStage<Integer> batch = CompletableFuture.completedFuture(0);
        for (String id : List.copyOf(ids)) {
            batch = batch.thenCompose(count -> send(id).thenApply(ignored -> count + 1));
        }
        return batch;
    }
}
