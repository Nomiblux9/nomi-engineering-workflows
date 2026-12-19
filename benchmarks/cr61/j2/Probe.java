import java.nio.file.*;
import org.apache.commons.io.output.RandomAccessFileOutputStream;

public class Probe {
    public static void main(String[] args) throws Exception {
        var path = Files.createFile(Path.of("out"));
        var builder = RandomAccessFileOutputStream.builder().setPath(path);
        try (var stream = builder.get()) {
            builder.setPath(Path.of("other"));
            stream.write(73);
            stream.flush();
        }
        if (!Files.readString(path).equals("I") || Files.exists(Path.of("other")))
            throw new AssertionError("builder changes affected stream");
    }
}
