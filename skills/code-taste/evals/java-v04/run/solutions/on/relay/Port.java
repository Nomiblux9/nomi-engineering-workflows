import java.util.concurrent.CompletionStage;

@FunctionalInterface
public interface Port {
    // Production binding is supplied by the host. A normal return is non-null.
    CompletionStage<Void> send(String id);
}
