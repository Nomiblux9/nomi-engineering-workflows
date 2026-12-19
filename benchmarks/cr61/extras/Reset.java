import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import org.apache.commons.io.output.FileWriterWithEncoding;

public class Reset {
    public static void main(String[] args) throws Exception {
        var path = Path.of("out");
        try (var writer = FileWriterWithEncoding.builder().setPath(path)
                .setCharset(StandardCharsets.UTF_8)
                .setCharsetEncoder(StandardCharsets.UTF_16LE.newEncoder())
                .setCharsetEncoder(null).get()) {
            writer.write("A");
        }
        System.out.println(java.util.HexFormat.of().formatHex(Files.readAllBytes(path)));
    }
}
