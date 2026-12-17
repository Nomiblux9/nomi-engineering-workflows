import java.util.concurrent.*;
import java.util.function.*;
interface Sink {
    CompletionStage<Void> write(String path);
}
class Delivery {
    static CompletionStage<String> send(String path, Sink sink, Consumer<String> mark) {
        return sink.write(path).handle((v, error) -> {
            if (error == null) mark.accept(path);
            return path;
        });
    }
}
