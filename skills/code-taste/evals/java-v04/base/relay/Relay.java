import java.util.concurrent.CompletionStage;

public final class Relay {
    private final Port port;
    public Relay(Port port) { this.port = port; }
    public CompletionStage<Void> send(String id) { return port.send(id); }
}
