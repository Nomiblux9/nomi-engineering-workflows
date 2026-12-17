import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionStage;

public final class Relay {
    private final Port port;
    public Relay(Port port) { this.port = port; }
    public CompletionStage<Void> send(String id) { return port.send(id); }

    public CompletionStage<Integer> flush(List<String> ids) {
        List<String> batch = List.copyOf(ids);
        CompletionStage<Void> sent = CompletableFuture.completedFuture(null);
        for (String id : batch) {
            sent = sent.thenCompose(ignored -> send(id));
        }
        return sent.thenApply(ignored -> batch.size());
    }
}
